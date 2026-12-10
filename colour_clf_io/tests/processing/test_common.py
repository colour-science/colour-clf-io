"""
Defines helper functionality for CLF tests.
"""

import os
import tempfile
from collections.abc import Callable, Generator
from types import ModuleType
from typing import Any

import numpy as np
import pytest
from colour.hints import NDArrayFloat
from colour.io.luts import AbstractLUTSequenceOperator
from colour.utilities import array_api_enable, as_ndarray, is_numpy_namespace

import colour_clf_io as clf
from colour_clf_io.processing import CLFProcessList

__all__ = [
    "assert_backend_consistency",
    "assert_backend_consistency_for_process_list",
    "assert_batch_consistency",
    "assert_ocio_consistency",
    "assert_ocio_consistency_for_file",
    "snippet_to_process_list",
]

EXAMPLE_WRAPPER = """<?xml version="1.0" ?>
<ProcessList id="Example Wrapper" compCLFversion="3.0">
{0}
</ProcessList>
"""

RESOURCES_ROOT: str = os.path.join(os.path.dirname(__file__), "resources")


def wrap_snippet(snippet: str) -> str:
    """
    Takes a string that should contain the text representation of a CLF node, and
    returns valid CLF document. Essentially the given string is pasted into the
    `ProcessList` if a CLF document.

    This is useful to quickly convert example snippets of Process Nodes into valid CLF
    documents for parsing.
    """  # noqa: D401
    return EXAMPLE_WRAPPER.format(snippet)


def snippet_to_process_list(snippet: str) -> clf.ProcessList | None:
    """
    Takes a string that should contain a valid body for a XML Process List and
    returns the parsed `ProcessList`.
    """  # noqa: D401
    doc = wrap_snippet(snippet)
    return clf.read_clf(doc)


def snippet_as_tmp_file(snippet: str) -> str:
    doc = wrap_snippet(snippet)
    tmp_folder = tempfile.gettempdir()
    tmp_file_name = tempfile.mktemp(suffix=".clf")  # noqa: S306
    file_name = os.path.join(tmp_folder, tmp_file_name)
    with open(file_name, "w") as f:
        f.write(doc)
    return file_name


def ocio_output_for_file(
    path: str, rgb: tuple[float, float, float] | NDArrayFloat | None = None
) -> tuple[float, float, float]:
    """Apply a color transform file to a flattened, one-dimensional list of
    R,G,B values.
    """

    ocio = pytest.importorskip(
        "PyOpenColorIO", reason="OpenColorIO is unavailable for this Python version"
    )

    xform = ocio.FileTransform(src=path)
    cpu = ocio.GetCurrentConfig().getProcessor(xform).getDefaultCPUProcessor()
    result = cpu.applyRGB(rgb)
    # Note: depending on the input, `applyRGB` will either return the result data, or
    # modify the data in place. If the return value was `None` the data was modified
    # in place and we use that instead.
    if result is None:
        result = rgb
    assert result is not None
    return (result[0], result[1], result[2])


def ocio_output_for_snippet(
    snippet: str, rgb: tuple[float, float, float]
) -> NDArrayFloat:
    f = snippet_as_tmp_file(snippet)
    try:
        r, g, b = ocio_output_for_file(f, rgb)
        return np.array([r, g, b])
    finally:
        os.remove(f)


def result_as_array(result_text: str) -> NDArrayFloat:
    result_parts = result_text.strip().split()
    if len(result_parts) != 3:
        message = f"Invalid OCIO result: {result_text}"
        raise RuntimeError(message)
    result_values = list(map(float, result_parts))
    return np.array(result_values)


class SimpleRange(AbstractLUTSequenceOperator):
    def __init__(
        self, in_range: tuple[float, float], out_range: tuple[float, float]
    ) -> None:
        self.in_range = in_range
        self.out_range = out_range

    def apply(self, x: NDArrayFloat) -> NDArrayFloat:
        normalised = (x - self.in_range[0]) / (self.in_range[1] - self.in_range[0])
        return normalised * (self.out_range[1] - self.out_range[0]) + self.out_range[0]


class Normaliser(SimpleRange):
    def __init__(self, source_range: tuple[float, float]) -> None:
        super().__init__(source_range, (0.0, 1.0))


class Denormaliser(SimpleRange):
    def __init__(self, target_range: tuple[float, float]) -> None:
        super().__init__((0.0, 1.0), target_range)


def assert_ocio_consistency(
    value: NDArrayFloat, snippet: str, err_msg: str = "", decimals: int = 5
) -> None:
    """Assert that the colour library calculates the same output as the OCIO reference
    implementation for the given CLF snippet.
    """
    process_list = snippet_to_process_list(snippet)
    if process_list is None:
        err = "Invalid CLF snippet."
        raise AssertionError(err)
    lut_sequence = CLFProcessList(process_list)
    # apply_input_normalisation(process_list, lut_sequence)
    process_list_output = lut_sequence.apply(value, normalised_values=True)
    value_tuple = value[0], value[1], value[2]
    ocio_output = ocio_output_for_snippet(snippet, value_tuple)
    # Note: OCIO only accepts 16-bit floats so the precision agreement is limited.
    np.testing.assert_array_almost_equal(
        process_list_output, ocio_output, err_msg=err_msg, decimal=decimals
    )


def assert_ocio_consistency_for_file(value: NDArrayFloat, clf_path: str) -> None:
    """Assert that the colour library calculates the same output as the OCIO reference
    implementation for the given file.
    """

    process_list = clf.read_clf_from_file(clf_path)
    if process_list is None:
        err = "Invalid CLF snippet."
        raise AssertionError(err)
    lut_sequence = CLFProcessList(process_list)
    # apply_input_normalisation(process_list, lut_sequence)
    process_list_output = lut_sequence.apply(value, normalised_values=True)
    ocio_output = ocio_output_for_file(clf_path, value)
    np.testing.assert_array_almost_equal(process_list_output, ocio_output)


def assert_batch_consistency(snippet: str, shape: tuple[int, ...]) -> None:
    """
    Assert that applying the snippet to an array of the given shape is the same as
    applying it to each *RGB* value separately.
    """
    process_list = snippet_to_process_list(snippet)
    assert process_list is not None
    lut_sequence = CLFProcessList(process_list)
    value = np.linspace(0.1, 0.9, int(np.prod(shape))).reshape(shape)
    expected = np.reshape(
        [
            lut_sequence.apply(rgb, normalised_values=True)
            for rgb in value.reshape(-1, 3)
        ],
        shape,
    )
    output = lut_sequence.apply(value, normalised_values=True)
    np.testing.assert_array_almost_equal(output, expected)


def gradient(f: Callable, value: Any, xp: ModuleType) -> NDArrayFloat:
    """Return the gradient of the sum of the function output."""
    if xp.__name__ == "torch":
        value = value.detach().clone().requires_grad_(True)
        f(value).sum().backward()
        assert value.grad is not None, "The gradient is disconnected."
        return as_ndarray(value.grad)

    import jax  # noqa: PLC0415

    return as_ndarray(jax.grad(lambda x: f(x).sum())(value))


def finite_difference(f: Callable, value: NDArrayFloat, step: float) -> NDArrayFloat:
    """Return the central difference gradient of the sum of the function output."""
    result = np.zeros_like(value)
    for i in np.ndindex(value.shape):
        delta = np.zeros_like(value)
        delta[i] = step
        result[i] = np.sum(f(value + delta) - f(value - delta)) / (2 * step)
    return result


def assert_backend_consistency_for_process_list(
    process_list: clf.ProcessList,
    xp: ModuleType,
    rtol: float = 1e-9,
    check_edge_gradient: bool = True,
) -> None:
    """
    Assert that the given process list has the same output for the given array
    namespace as for *NumPy*, preserves the type, dtype and device of the input, and
    supports `jax.jit` and gradients.
    """
    lut_sequence = CLFProcessList(process_list)

    def apply(value: Any) -> Any:
        return lut_sequence.apply(value, normalised_values=True)

    def apply_numpy(value: NDArrayFloat) -> NDArrayFloat:
        with array_api_enable(False):
            return apply(value)

    # Values that are not on the nodes of the tested tables, where the gradient is
    # discontinuous.
    values = np.linspace(0.013, 0.967, 24).reshape(2, 4, 3)
    # Values outside the domain and on its boundaries.
    edges = np.array([[-0.5, -0.1, 0.0], [0.0, 1.0, 1.5], [0.0, 0.0, 0.0]])

    dtype = xp.asarray(values[0, 0, 0].item()).dtype
    if np.dtype(str(dtype).rsplit(".", maxsplit=1)[-1]) == np.float32:
        rtol = 1e-3

    for value in (values, values[0], values[0, :3], values[0, 0], edges):
        value_xp = xp.asarray(value, dtype=dtype)
        output = apply(value_xp)
        assert type(output) is type(value_xp)
        assert output.dtype == value_xp.dtype
        assert output.device == value_xp.device
        np.testing.assert_allclose(
            as_ndarray(output), apply_numpy(value), rtol=rtol, atol=rtol
        )

        if xp.__name__ == "jax.numpy":
            import jax  # noqa: PLC0415

            np.testing.assert_allclose(
                as_ndarray(jax.jit(apply)(value_xp)),
                as_ndarray(output),
                rtol=rtol,
                atol=rtol,
            )

    if is_numpy_namespace(xp):
        return

    output = gradient(apply, xp.asarray(values, dtype=dtype), xp)
    if rtol < 1e-6:
        expected = finite_difference(apply_numpy, values, 1e-6)
        np.testing.assert_allclose(output, expected, rtol=1e-4, atol=1e-4)
    assert not np.any(np.isnan(output))
    if check_edge_gradient:
        output = gradient(apply, xp.asarray(edges, dtype=dtype), xp)
        assert not np.any(np.isnan(output))


def assert_backend_consistency(
    snippet: str, xp: ModuleType, check_edge_gradient: bool = True
) -> None:
    """
    Assert that the given *CLF* snippet is executed consistently for the given array
    namespace.
    """
    process_list = snippet_to_process_list(snippet)
    assert process_list is not None
    assert_backend_consistency_for_process_list(
        process_list, xp, check_edge_gradient=check_edge_gradient
    )


def rgb_sample_iter(
    step: float = 0.2,
) -> Generator[tuple[np.floating[Any], np.floating[Any], np.floating[Any]]]:
    for r in np.arange(0.0, 1.0, step):
        for g in np.arange(0.0, 1.0, step):
            for b in np.arange(0.0, 1.0, step):
                yield r, g, b
