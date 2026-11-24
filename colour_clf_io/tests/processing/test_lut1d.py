"""Define the unit tests for the :mod:`colour.io.clf` module."""

import os
from types import ModuleType

__author__ = "Colour Developers"
__copyright__ = "Copyright 2013 Colour Developers"
__license__ = "BSD-3-Clause - https://opensource.org/licenses/BSD-3-Clause"
__maintainer__ = "Colour Developers"
__email__ = "colour-developers@colour-science.org"
__status__ = "Production"

import numpy as np
import pytest
from colour.hints import NDArrayFloat
from colour.utilities import as_ndarray

from colour_clf_io.processing import (
    CLFExecutionError,
    CLFProcessList,
    from_f16_to_uint16,
    from_uint16_to_f16,
)
from colour_clf_io.tests.processing.test_common import (
    RESOURCES_ROOT,
    assert_backend_consistency,
    assert_ocio_consistency,
    assert_ocio_consistency_for_file,
    snippet_to_process_list,
)
from colour_clf_io.values import BitDepth


class TestHelpers:
    """
    Define :func:`colour.io.luts.clf.from_uint16_to_f16` and
    :func:`colour.io.luts.clf.from_f16_to_uint16` unit tests methods.
    """

    def test_uint16_to_f16(self) -> None:
        """
        Test :func:`colour.io.luts.clf.from_uint16_to_f16` method.
        """
        value = np.array([0, 15360])
        output = from_uint16_to_f16(value)
        expected = np.array([0, 1.0])
        np.testing.assert_almost_equal(output, expected)

    def test_f16_to_uint16(self) -> None:
        """
        Test :func:`colour.io.luts.clf.from_f16_to_uint16` method.
        """
        value = np.array([0, 1.0])
        output = from_f16_to_uint16(value)
        expected = np.array([0, 15360])
        np.testing.assert_almost_equal(output, expected)

    def test_conversion_reversible(self) -> None:
        """
        Test :func:`colour.io.luts.clf.from_uint16_to_f16` method with
        :func:`colour.io.luts.clf.from_f16_to_uint16`.

        """
        for i in range(2**16):
            value = np.array([i])
            float_value = from_uint16_to_f16(value)
            int_value = from_f16_to_uint16(float_value)
            np.testing.assert_almost_equal(value, int_value)


@pytest.mark.parametrize("bit_depth", BitDepth.all())
class TestLUT1DWithBitDepth:
    """
    Define test for applying 1D LUTSs from a CLF file. Tests are parametrised with
    `bit_depth` and the CLF will be executed with each bit depht value.
    """

    EXAMPLE_SIMPLE = """
        <LUT1D
            id="lut-23"
            name="4 Value Lut"
            inBitDepth="{bit_depth}"
            outBitDepth="{bit_depth}"
        >
            <Description>
                1D LUT - Turn 4 grey levels into 4 inverted codes
            </Description>
            <Array dim="4 1">
                3
                2
                1
                0
            </Array>
        </LUT1D>
    """

    def test_ocio_consistency_simple(self, bit_depth: str) -> None:
        """
        Test that the execution of a simple 1D LUT is consistent with `ociochecklut`.
        """
        value_rgb = np.array([1.0, 0.5, 0.0])
        assert_ocio_consistency(
            value_rgb, self.EXAMPLE_SIMPLE.format(bit_depth=bit_depth)
        )

    EXAMPLE_MULTI_TABLE = """
        <LUT1D
            id="lut-23"
            name="4 Value Lut"
            inBitDepth="{bit_depth}"
            outBitDepth="{bit_depth}"
        >
            <Array dim="4 1">
                3
                2
                1
                0
            </Array>
        </LUT1D>
        <LUT1D
            id="lut-23"
            name="4 Value Lut"
            inBitDepth="{bit_depth}"
            outBitDepth="{bit_depth}"
        >
            <Array dim="4 1">
                0
                1
                2
                3
            </Array>
        </LUT1D>
    """

    def test_ocio_consistency_multi_table(self, bit_depth: str) -> None:
        """
        Test that the execution of multiple 1D LUTs is consistent with `ociochecklut`.
        """
        value_rgb = np.array([1.0, 0.5, 0.0])
        assert_ocio_consistency(
            value_rgb, self.EXAMPLE_MULTI_TABLE.format(bit_depth=bit_depth)
        )

    EXAMPLE_RAW_HALFS = """
        <LUT1D rawHalfs="true" inBitDepth="{bit_depth}" outBitDepth="{bit_depth}">
            <Array dim="2 1">
                15360
                0
            </Array>
        </LUT1D>
    """

    def test_ocio_consistency_raw_halfs(self, bit_depth: str) -> None:
        """
        Test that the execution of a 1D LUT with the `raw_halfs` attribute is
        consistent with `ociochecklut`.
        """
        value_rgb = np.array([1.0, 0.5, 0.0])
        assert_ocio_consistency(
            value_rgb, self.EXAMPLE_RAW_HALFS.format(bit_depth=bit_depth)
        )


class TestLUT1D:
    """
    Define test for applying 1D LUTSs from a CLF file.
    """

    def test_ocio_consistency_half_domain(self) -> None:
        """
        Test that the execution of a 1D LUT with the `half_domain` attribute is
        consistent with `ociochecklut`.
        """
        value_rgb = np.array([1.0, 0.5, 0.0], dtype=np.float32)
        path = os.path.join(RESOURCES_ROOT, "lut1_with_half_domain_sample.xml")
        assert_ocio_consistency_for_file(value_rgb, path)

    def test_ocio_consistency_identity(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <LUT1D inBitDepth="32f" outBitDepth="32f">
            <Array dim="5 1">
                0.0
                0.25
                0.5
                0.75
                1.0
            </Array>
        </LUT1D>
        """
        assert_ocio_consistency(np.array([0.18, 0.45, 0.83]), example)

    def test_ocio_consistency_non_linear(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <LUT1D inBitDepth="32f" outBitDepth="32f">
            <Array dim="5 1">
                0.0
                0.1
                0.3
                0.6
                1.0
            </Array>
        </LUT1D>
        """
        assert_ocio_consistency(np.array([0.18, 0.45, 0.83]), example)

    def test_ocio_consistency_table_range(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <LUT1D inBitDepth="32f" outBitDepth="32f">
            <Array dim="5 1">
                0.1
                0.2
                0.3
                0.6
                2.0
            </Array>
        </LUT1D>
        """
        assert_ocio_consistency(np.array([0.18, 0.45, 0.83]), example)

    def test_ocio_consistency_three_channels(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <LUT1D inBitDepth="32f" outBitDepth="32f">
            <Array dim="3 3">
                0.0 0.0 0.0
                0.3 0.4 0.5
                1.0 1.0 1.0
            </Array>
        </LUT1D>
        """
        assert_ocio_consistency(np.array([0.18, 0.45, 0.83]), example)

    def test_ocio_consistency_integer_bit_depth(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <LUT1D inBitDepth="10i" outBitDepth="10i">
            <Array dim="4 1">
                0
                200
                500
                1023
            </Array>
        </LUT1D>
        """
        assert_ocio_consistency(np.array([0.18, 0.45, 0.83]), example)

    def test_ocio_consistency_raw_halfs_three_entries(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <LUT1D rawHalfs="true" inBitDepth="16f" outBitDepth="16f">
            <Array dim="3 1">
                0
                14336
                15360
            </Array>
        </LUT1D>
        """
        assert_ocio_consistency(np.array([0.18, 0.45, 0.83]), example)

    def test_ocio_consistency_half_domain_identity(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        halves = np.arange(2**16, dtype=np.uint16).view(np.float16).astype(np.float64)
        table = "\n".join(map(str, np.nan_to_num(halves, posinf=65504, neginf=-65504)))
        example = f"""
        <LUT1D halfDomain="true" inBitDepth="16f" outBitDepth="16f">
            <Array dim="65536 1">{table}</Array>
        </LUT1D>
        """
        # These values are exactly representable as half floats.
        assert_ocio_consistency(np.array([0.25, 0.5, 0.75]), example)

    def test_half_domain_invalid_size(self) -> None:
        """
        Test that a half domain table without an entry for each half float raises an
        error.
        """

        example = """
        <LUT1D halfDomain="true" inBitDepth="16f" outBitDepth="16f">
            <Array dim="3 1">0.0 0.5 1.0</Array>
        </LUT1D>
        """
        process_list = snippet_to_process_list(example)
        assert process_list is not None
        lut = CLFProcessList(process_list)
        with pytest.raises(CLFExecutionError, match="65536"):
            lut.apply(np.array([0.25, 0.5, 0.75]), normalised_values=True)

    @pytest.mark.parametrize(
        ("bit_depth", "dim", "values", "attributes"),
        [
            ("32f", "5 1", "0.1 0.2 0.3 0.6 2.0", ""),
            ("10i", "4 1", "0 200 500 1023", ""),
            ("32f", "3 3", "0.0 0.0 0.0 0.3 0.4 0.5 1.0 1.0 1.0", ""),
            ("16f", "3 1", "0 14336 15360", 'rawHalfs="true"'),
        ],
    )
    def test_array_api(
        self,
        xp: ModuleType,
        bit_depth: str,
        dim: str,
        values: str,
        attributes: str,
    ) -> None:
        """
        Test that the execution is consistent across array backends.
        """

        example = f"""
        <LUT1D inBitDepth="{bit_depth}" outBitDepth="{bit_depth}" {attributes}>
            <Array dim="{dim}">{values}</Array>
        </LUT1D>
        """
        assert_backend_consistency(example, xp)

    def test_array_api_half_domain(self, xp: ModuleType) -> None:
        """
        Test that the execution of a 1D LUT with the `half_domain` attribute is
        consistent across array backends.
        """

        halves = np.arange(2**16, dtype=np.uint16).view(np.float16).astype(np.float64)
        table = np.nan_to_num(halves, posinf=65504, neginf=-65504) * 0.5 + 0.1
        example = f"""
        <LUT1D halfDomain="true" inBitDepth="16f" outBitDepth="16f">
            <Array dim="65536 1">{" ".join(map(str, table))}</Array>
        </LUT1D>
        """
        assert_backend_consistency(example, xp)

        process_list = snippet_to_process_list(example)
        assert process_list is not None
        lut_sequence = CLFProcessList(process_list)

        def assert_output(value: NDArrayFloat, expected: NDArrayFloat) -> None:
            dtype = xp.asarray(0.0).dtype
            output = lut_sequence.apply(
                xp.asarray(value, dtype=dtype), normalised_values=True
            )
            rtol = 1e-3 if str(dtype).endswith("float32") else 1e-9
            np.testing.assert_allclose(as_ndarray(output), expected, rtol=rtol)

        finite = np.isfinite(halves)
        assert_output(halves[finite], table[finite])

        edges = np.array([-np.inf, np.inf, -1e6, 1e6, -0.0, np.nan])
        limit = 65504 * 0.5
        assert_output(
            edges,
            np.array([0.1 - limit, 0.1 + limit, 0.1 - limit, 0.1 + limit, 0.1, np.nan]),
        )
