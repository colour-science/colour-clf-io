"""
Processing
==========

Define functionality to execute and run CLF workflows.
"""

import importlib.util

if importlib.util.find_spec("colour") is None:
    err_msg = (
        "Optional dependency 'colour' not found. Please install the optional "
        "for `processing` before accessing the processing module."
    )
    raise ImportError(err_msg)

from abc import abstractmethod
from collections.abc import Callable
from dataclasses import replace
from typing import cast

import numpy as np
import numpy.typing as npt
from colour.algebra import (
    table_interpolation_tetrahedral,
    table_interpolation_trilinear,
    vecmul,
)
from colour.hints import (
    Any,
    NDArrayFloat,
    ProtocolLUTSequenceItem,
)
from colour.io import luts
from colour.io.luts.operator import AbstractLUTSequenceOperator
from colour.io.luts.sequence import LUTSequence
from colour.models.rgb.transfer_functions import (
    exponent_function_basic,
    exponent_function_monitor_curve,
    logarithmic_function_basic,
    logarithmic_function_camera,
    logarithmic_function_quasilog,
)
from colour.utilities import (
    array_namespace,
    as_float_array,
    is_numpy_namespace,
    optional,
    tsplit,
    tstack,
    usage_warning,
    xp_as_float_array,
)
from numpy.typing import ArrayLike, NDArray

import colour_clf_io as clf
from colour_clf_io import ExponentStyle
from colour_clf_io.values import Channel

__all__ = ["CLFProcessList"]


class CLFExecutionError(Exception):
    """
    Exception raised when there is an issue with the execution of a CLF workflow.
    """


def from_uint16_to_f16(array: npt.NDArray[np.uint16]) -> npt.NDArray[np.float16]:
    """
    Convert a :class:`numpy.ndarray` with values of type :class:`numpy.uint16`  to
    values of :class:`numpy.float16` by reinterpreting the bit pattern of the stored
    numbers.

    Parameters
    ----------
    array
        Array to re-interpret.

    Returns
    -------
        :class:`npt.NDArray[np.float16]`
    """
    array = np.array(array, dtype=np.uint16)
    array.dtype = np.float16  # type: ignore
    return array  # type: ignore


def from_f16_to_uint16(array: npt.NDArray[np.float16]) -> npt.NDArray[np.uint16]:
    """
    Convert a :class:`numpy.ndarray` with values of type :class:`numpy.float16`  to
    values of :class:`numpy.uint16` by reinterpreting the bit pattern of the stored
    numbers.

    Parameters
    ----------
    array
        Array to re-interpret.

    Returns
    -------
        :class:`npt.NDArray[np.uint16]`
    """
    array = np.array(array, dtype=np.float16)
    array.dtype = np.uint16  # type: ignore
    return array  # type: ignore


def apply_by_channel(
    value: ArrayLike, f: Callable, params: None | list[Any], extra_args: Any = None
) -> NDArray:
    """
    Apply a callable to the separate colour channels in a numpy array.

    How the callable is applied is determined by the number of parameters supplied:
        (1) if *params* is empty or *None*, the callable is called once on the input
            array,
        (2) if  *params* contains exactly one element, the callable is called once
            on input array,
        (3) if *params* contain more elements, the callable is called for each element.
            In this last case it is expected that the elements in params contain a
            *channel* attribute of type :class:`colour_clf_io.Channel` that indicates
            which channel the parameters should be applied to. The input value is then
            split along the axis, and R,G and B and the callable is called on each
            channel with the respective parameter item.
     In addition to *extra_args* are always supplied to the callable as third argument.

    Parameters
    ----------
    value
        Array that the callable is applied to.
    f
        Callable that is applied to the input array. Should take three arguments:
        the input array, the parameters item and the extra arguments.
    params
        Optional list of parameters to pass to the callable.
    extra_args
        Additional arguments to pass to the callable.

    Returns
    -------
        :class:`npt.NDArray`
            Result of applying the callable to the input array.
    """
    if params is None or len(params) == 0:
        return f(value, None, extra_args)
    if len(params) == 1 and params[0].channel is None:
        return f(value, params[0], extra_args)
    R, G, B = tsplit(value)
    for param in params:
        match param.channel:
            case Channel.R:
                R = f(R, param, extra_args)
            case Channel.G:
                G = f(G, param, extra_args)
            case Channel.B:
                B = f(B, param, extra_args)
    return tstack([R, G, B])


def get_interpolator_for_LUT3D(
    node: clf.LUT3D,
) -> Callable:
    """
    Return the interpolator for the given LUT3D instance. Translates from the *CLF IO*
    data to the Colour LUT interpolator.

    Parameters
    ----------
    node
        LUT 3D instance to check for its interpolation.

    Returns
    -------
    :class:`Callable`
        Callable compatible with the API for :func:`colour.io.luts.apply`.
    """
    if node.interpolation in (None, clf.Interpolation3D.TRILINEAR):
        return table_interpolation_trilinear
    if node.interpolation == clf.Interpolation3D.TETRAHEDRAL:
        return table_interpolation_tetrahedral
    raise NotImplementedError


class CLFNode(AbstractLUTSequenceOperator):
    """
    Define the base class for *CLF IO* LUTs.

    This is the class that will be inherited by the actual CLF node implementations.

    Parameters
    ----------
    node
        The :class:`colour_clf_io.ProcessNode` instance from which this LUT node is
        built. `

    Attributes
    ----------
    -   :attr:`~colour_clf_io.processing.CLFNode.node`
    """

    def __init__(self, node: clf.ProcessNode) -> None:
        super().__init__(node.name, node.description)

    @property
    @abstractmethod
    def node(self) -> clf.ProcessNode:
        """
        Getter property for the wrapped process node.

        Returns
        -------
        :class:`colour_clf_io.processing.ProcessNode`
            Process node.
        """

    def _from_input_range(self, value: ArrayLike) -> NDArrayFloat:
        """
        Convert the input array to the appropriate format for the internal computations.

        Parameters
        ----------
        value
            Array to convert.

        Returns
        -------
            :class:`NDArrayFloat`

        """
        return as_float_array(value)

    def _to_output_range(self, value: NDArrayFloat) -> NDArrayFloat:
        """
        Convert code values in the output bit depth to normalised values.

        Parameters
        ----------
        value
            Array to convert.

        Returns
        -------
            :class:`NDArrayFloat`

        """
        return value / self.node.out_bit_depth.scale_factor()


class LUT3D(CLFNode):
    """
    Define define the *LUT* operator based on the clf.LUT3D node.

    Parameters
    ----------
    node
        The :class:`colour_clf_io.LUT3D` instance from which this LUT node is built. `

    Attributes
    ----------
    -   :attr:`~colour_clf_io.LUT3D`

    Methods
    -------
    -   :meth:`~colour.io.luts.LUT3D.apply`
    """

    def __init__(self, node: clf.LUT3D) -> None:
        super().__init__(node)
        # The *CLF* specification only defines the attributes for *LUT1D*. They are
        # ignored as in *OpenColorIO*.
        for name, is_set in (
            ("halfDomain", node.half_domain),
            ("rawHalfs", node.raw_halfs),
        ):
            if is_set:
                usage_warning(f'"LUT3D" does not support "{name}", it is ignored!')
        self._node = node

    @property
    def node(self) -> clf.LUT3D:
        """
        Returns the CLF specification of this process node.

        Returns
        -------
            :class:`colour_clf_io.LUT3D`
        """
        return self._node

    def apply(self, RGB: ArrayLike, **kwargs: Any) -> NDArray:  # noqa: ARG002
        """
        Apply the *LUT* sequence operator to given *RGB* colourspace array.

        Parameters
        ----------
        RGB
            *RGB* colourspace array to apply the *LUT* sequence operator onto.

        Other Parameters
        ----------------
        args
            Arguments.
        kwargs
            Keywords arguments.

        Returns
        -------
        :class:`numpy.ndarray`
            Processed *RGB* colourspace array.
        """
        RGB = self._from_input_range(RGB)
        node = self.node
        table = node.array.as_array()
        size = node.array.dim[0]
        extrapolator_kwargs = {"method": "Constant"}
        interpolator = get_interpolator_for_LUT3D(node)
        lut = luts.LUT3D(table, size=size)
        out = lut.apply(
            RGB,
            extrapolator_kwargs=extrapolator_kwargs,
            interpolator=interpolator,
        )
        return self._to_output_range(out)


HALF_DOMAIN_SIZE = 2**16


def apply_lut1D_internal(node: clf.LUT1D, table: NDArray, RGB: NDArray) -> NDArray:
    """
    Apply the table to the given array using linear interpolation. Values outside the
    domain are clamped to it.
    """
    if node.raw_halfs:
        table = from_uint16_to_f16(table).astype(np.float64)
    if node.half_domain:
        if len(table) != HALF_DOMAIN_SIZE:
            message = (
                f"A LUT1D with halfDomain requires {HALF_DOMAIN_SIZE} entries, "
                f"but got {len(table)}."
            )
            raise CLFExecutionError(message)
        # Order the finite bit patterns by value: negatives descend from the lowest
        # half (0xFBFF) to -0 (0x8000), positives ascend from +0 to 0x7BFF.
        order = np.concatenate(
            [np.arange(0xFBFF, 0x7FFF, -1), np.arange(0x7C00)]
        ).astype(np.uint16)
        samples = from_uint16_to_f16(order).astype(np.float64)
        table = table[order]
    else:
        samples = np.linspace(0, 1, len(table))

    # *NumPy* interpolates an order of magnitude faster than *Colour*.
    xp = array_namespace(RGB)

    if is_numpy_namespace(xp):
        return np.interp(RGB, samples, table)

    lut = luts.LUT1D(table, domain=samples, size=len(table))
    out = lut.apply(RGB, extrapolator_kwargs={"method": "Constant"})
    # *Colour* maps NaN to 0.
    return xp.where(xp.isnan(RGB), RGB, out)


class LUT1D(CLFNode):
    """
    Define define the *LUT* operator based on the clf.LUT1D node.

    Parameters
    ----------
    node
        The :class:`colour_clf_io.LUT1D` instance from which this LUT node is built. `

    Attributes
    ----------
    -   :attr:`~colour_clf_io.LUT1D.node`

    Methods
    -------
    -   :meth:`~colour_clf_io.LUT1D.apply`
    """

    def __init__(self, node: clf.LUT1D) -> None:
        super().__init__(node)
        self._node = node

    @property
    def node(self) -> clf.LUT1D:
        """
        Returns the CLF specification of this process node.

        Returns
        -------
            :class:`colour_clf_io.LUT1D`
        """
        return self._node

    def apply(self, RGB: ArrayLike, **kwargs: Any) -> NDArray:  # noqa: ARG002
        """
        Apply the *LUT* sequence operator to given *RGB* colourspace array.

        Parameters
        ----------
        RGB
            *RGB* colourspace array to apply the *LUT* sequence operator onto.

        Other Parameters
        ----------------
        args
            Arguments.
        kwargs
            Keywords arguments.

        Returns
        -------
        :class:`numpy.ndarray`
            Processed *RGB* colourspace array.
        """
        RGB = self._from_input_range(RGB)
        table = self.node.array.as_array()
        if len(table.shape) > 1:
            table_r, table_g, table_b = tsplit(table)
            R, G, B = tsplit(RGB)
            out_r = apply_lut1D_internal(self.node, table_r, R)
            out_g = apply_lut1D_internal(self.node, table_g, G)
            out_b = apply_lut1D_internal(self.node, table_b, B)
            result = tstack([out_r, out_g, out_b])
        else:
            result = apply_lut1D_internal(self.node, table, RGB)

        return self._to_output_range(result)


class Matrix(CLFNode):
    """
    Define define the *LUT* operator based on the clf.Matrix node.

    Parameters
    ----------
    node
        The :class:`colour_clf_io.Matrix` instance from which this LUT node is built. `

    Attributes
    ----------
    -   :attr:`~colour_clf_io.Matrix`

    Methods
    -------
    -   :meth:`~colour_clf_io.Matrix.apply`
    """

    def __init__(self, node: clf.Matrix) -> None:
        super().__init__(node)
        self._node = node

    @property
    def node(self) -> clf.Matrix:
        """
        Returns the CLF specification of this process node.

        Returns
        -------
            :class:`colour_clf_io.Matrix`
        """
        return self._node

    def apply(self, RGB: ArrayLike, **kwargs: Any) -> NDArray:  # noqa: ARG002
        RGB = self._from_input_range(RGB)

        xp = array_namespace(RGB)

        matrix = xp_as_float_array(self.node.array.as_array(), xp=xp, like=RGB)
        # The coefficients incorporate the bit depths, i.e., they apply to code values.
        out = vecmul(matrix[:, :3], RGB * self.node.in_bit_depth.scale_factor())
        if matrix.shape[1] == 4:
            out = out + matrix[:, 3]
        return self._to_output_range(out)


def assert_range_correct(
    in_out: tuple[float | None, float | None], bit_depth_scale: float
) -> None:
    """
    Assert the input and output ranges are consistent.
    """
    if None not in in_out:
        in_out = cast("tuple[float, float]", in_out)
        expected_out_value = in_out[0] * bit_depth_scale
        if in_out[1] != expected_out_value:
            message = (
                f"Inconsistent settings in range node. "
                f"Input value was {in_out[1]}. "
                f"Expected output value to be {expected_out_value}, but got {in_out[1]}"
            )
            raise CLFExecutionError(message)


class Range(CLFNode):
    """
    Define define the *LUT* operator based on the clf.Range node.

    Parameters
    ----------
    node
        The :class:`colour_clf_io.Range` instance from which this LUT node is built. `

    Attributes
    ----------
    -   :attr:`~colour_clf_io.Range`

    Methods
    -------
    -   :meth:`~colour_clf_io.Range.apply`
    """

    def __init__(self, node: clf.Range) -> None:
        super().__init__(node)
        self._node = node

    @property
    def node(self) -> clf.Range:
        """
        Returns the CLF specification of this process node.

        Returns
        -------
            :class:`colour_clf_io.Range`
        """
        return self._node

    def apply(self, RGB: ArrayLike, **kwargs: Any) -> NDArray:  # noqa: ARG002
        """
        Apply the *LUT* sequence operator to given *RGB* colourspace array.

        Parameters
        ----------
        RGB
            *RGB* colourspace array to apply the *LUT* sequence operator onto.

        Other Parameters
        ----------------
        args
            Arguments.
        kwargs
            Keywords arguments.

        Returns
        -------
        :class:`numpy.ndarray`
            Processed *RGB* colourspace array.
        """
        node = self.node
        RGB = self._from_input_range(RGB)

        xp = array_namespace(RGB)

        value = RGB * self.node.in_bit_depth.scale_factor()
        max_in = node.max_in_value
        max_out = node.max_out_value
        max_in_out = node.max_in_value, node.max_out_value
        min_in = node.min_in_value
        min_out = node.min_out_value
        min_in_out = node.min_in_value, node.min_out_value
        do_clamping = node.style is None or node.style == node.style.CLAMP

        if None in max_in_out or None in min_in_out:
            if not do_clamping:
                message = (
                    "Inconsistent settings in range node. "
                    "Clamping was not set, but not all values to calculate a "
                    "range are supplied. "
                )
                raise CLFExecutionError(message)
            bit_depth_scale = (
                node.out_bit_depth.scale_factor() / node.in_bit_depth.scale_factor()
            )
            assert_range_correct(min_in_out, bit_depth_scale)
            assert_range_correct(max_in_out, bit_depth_scale)
            scaled_value = value * bit_depth_scale
            out = xp.clip(scaled_value, min_out, max_out)
        else:
            assert max_out is not None  # noqa: S101
            assert min_out is not None  # noqa: S101
            assert max_in is not None  # noqa: S101
            assert min_in is not None  # noqa: S101
            scale = (max_out - min_out) / (max_in - min_in)
            result = value * scale + min_out - min_in * scale
            if do_clamping:
                result = xp.clip(result, min_out, max_out)
            out = result
        return self._to_output_range(out)


def apply_log_internal(  # noqa: PLR0911
    value: NDArrayFloat, params: clf.LogParams, extra_args: Any
) -> NDArrayFloat:
    """
    Apply the log transform to the given array. This array should contain a single
    colour channel, and the other arguments the settings for that channel.

    This function is meant to be used as input for `apply_by_channel`.

    Parameters
    ----------
    value
        Single channel array to apply the log transform to.
    params
        Parameters to be used for the log transform.
    extra_args
        Extra arguments to be passed to the log transform.

    Returns
    -------
        :class:`numpy.ndarray`
    """

    style = extra_args

    params = optional(params, clf.LogParams.default())
    base = optional(params.base, clf.LogParams.default().base)
    assert base is not None  # noqa: S101
    # Colour annotates the base as an integer but supports floating-point values.
    base = cast("int", base)
    log_side_slope = optional(
        params.log_side_slope, clf.LogParams.default().log_side_slope
    )
    assert log_side_slope is not None  # noqa: S101
    lin_side_slope = optional(
        params.lin_side_slope, clf.LogParams.default().lin_side_slope
    )
    assert lin_side_slope is not None  # noqa: S101
    log_side_offset = optional(
        params.log_side_offset, clf.LogParams.default().log_side_offset
    )
    assert log_side_offset is not None  # noqa: S101
    lin_side_offset = optional(
        params.lin_side_offset, clf.LogParams.default().lin_side_offset
    )
    assert lin_side_offset is not None  # noqa: S101
    match style:
        case clf.LogStyle.LOG_10:
            return logarithmic_function_basic(value, "log10")
        case clf.LogStyle.ANTI_LOG_10:
            return logarithmic_function_basic(value, "antiLog10")
        case clf.LogStyle.LOG_2:
            return logarithmic_function_basic(value, "log2")
        case clf.LogStyle.ANTI_LOG_2:
            return logarithmic_function_basic(value, "antiLog2")
        case clf.LogStyle.LIN_TO_LOG:
            return logarithmic_function_quasilog(
                value,
                "linToLog",
                base,
                log_side_slope,
                lin_side_slope,
                log_side_offset,
                lin_side_offset,
            )
        case clf.LogStyle.LOG_TO_LIN:
            return logarithmic_function_quasilog(
                value,
                "logToLin",
                base,
                log_side_slope,
                lin_side_slope,
                log_side_offset,
                lin_side_offset,
            )
        case clf.LogStyle.CAMERA_LIN_TO_LOG:
            lin_side_break = params.lin_side_break
            if lin_side_break is None:
                err = """"The `linSideBreak` This is required if
                style="cameraLinToLog"."""
                raise CLFExecutionError(err)
            linear_slope = params.linear_slope
            if linear_slope is None:
                err = (
                    """"The `linearSlope` This is required if style="cameraLinToLog"."""
                )
                raise CLFExecutionError(err)
            return logarithmic_function_camera(
                value,
                "cameraLinToLog",
                base,
                log_side_slope,
                lin_side_slope,
                log_side_offset,
                lin_side_offset,
                lin_side_break,
                linear_slope,
            )
        case clf.LogStyle.CAMERA_LOG_TO_LIN:
            lin_side_break = params.lin_side_break
            if lin_side_break is None:
                err = """"The `linSideBreak` This is required if "cameraLogToLin"""
                raise CLFExecutionError(err)
            linear_slope = params.linear_slope
            if linear_slope is None:
                err = """"The `linearSlope` This is required if "cameraLogToLin"""
                raise CLFExecutionError(err)
            return logarithmic_function_camera(
                value,
                "cameraLogToLin",
                base,
                log_side_slope,
                lin_side_slope,
                log_side_offset,
                lin_side_offset,
                lin_side_break,
                linear_slope,
            )
        case _:
            message = f"Invalid Log Style: {style}"
            raise CLFExecutionError(message)


def with_default_channels(params: list[clf.LogParams]) -> list[clf.LogParams]:
    """
    Return per-channel parameters for all channels. Omitted channels use the
    parameters without a channel, or the defaults if there are none. The *CLF*
    specification does not define this case, the behaviour follows *OpenColorIO*.
    All the channels share the same base.
    """
    per_channel = [param for param in params if param.channel is not None]
    unassigned = [param for param in params if param.channel is None]
    if unassigned:
        fallback = unassigned[0]
    else:
        fallback = replace(clf.LogParams.default(), base=params[0].base)
    specified = {param.channel for param in per_channel}
    return per_channel + [
        replace(fallback, channel=channel)
        for channel in Channel
        if channel not in specified
    ]


class Log(CLFNode):
    """
    Define define the *LUT* operator based on the clf.Log node.

    Parameters
    ----------
    node
        The :class:`colour_clf_io.Log` instance from which this LUT node is built. `

    Attributes
    ----------
    -   :attr:`~colour_clf_io.Log`

    Methods
    -------
    -   :meth:`~colour_clf_io.Log.apply`
    """

    def __init__(self, node: clf.Log) -> None:
        super().__init__(node)
        self._node = node

    @property
    def node(self) -> clf.Log:
        """
        Returns the CLF specification of this process node.

        Returns
        -------
            :class:`colour_clf_io.Log`
        """
        return self._node

    def apply(self, RGB: ArrayLike, **kwargs: Any) -> NDArray:  # noqa: ARG002
        """
        Apply the *LUT* sequence operator to given *RGB* colourspace array.

        Parameters
        ----------
        RGB
            *RGB* colourspace array to apply the *LUT* sequence operator onto.

        Other Parameters
        ----------------
        args
            Arguments.
        kwargs
            Keywords arguments.

        Returns
        -------
        :class:`numpy.ndarray`
            Processed *RGB* colourspace array.
        """
        RGB = self._from_input_range(RGB)
        node = self.node
        style = node.style
        params = node.log_params
        if params and any(param.channel is not None for param in params):
            params = with_default_channels(params)
        return apply_by_channel(RGB, apply_log_internal, params, extra_args=style)


def apply_exponent_internal(  # noqa: PLR0911
    value: NDArrayFloat, params: clf.ExponentParams, extra_args: Any
) -> NDArrayFloat:
    """
    Apply the exponent transform to the given array. This array should contain a single
    colour channel, and the other arguments the settings for that channel.

    This function is meant to be used as input for `apply_by_channel`.

    Parameters
    ----------
    value
        Single channel array to apply the log transform to.
    params
        Parameters to be used for the log transform.
    extra_args
        Extra arguments to be passed to the log transform.

    Returns
    -------
        :class:`numpy.ndarray`
    """
    exponent = optional(params.exponent, clf.ExponentParams.default().exponent)
    assert exponent is not None  # noqa: S101
    offset = optional(params.offset, clf.ExponentParams.default().offset)
    assert offset is not None  # noqa: S101
    style = extra_args
    match style:
        case ExponentStyle.BASIC_FWD:
            return exponent_function_basic(value, exponent, "basicFwd")
        case ExponentStyle.BASIC_REV:
            return exponent_function_basic(value, exponent, "basicRev")
        case ExponentStyle.BASIC_MIRROR_FWD:
            return exponent_function_basic(value, exponent, "basicMirrorFwd")
        case ExponentStyle.BASIC_MIRROR_REV:
            return exponent_function_basic(value, exponent, "basicMirrorRev")
        case ExponentStyle.BASIC_PASS_THRU_FWD:
            return exponent_function_basic(value, exponent, "basicPassThruFwd")
        case ExponentStyle.BASIC_PASS_THRU_REV:
            return exponent_function_basic(value, exponent, "basicPassThruRev")
        case ExponentStyle.MON_CURVE_FWD:
            return exponent_function_monitor_curve(
                value, exponent, offset, "monCurveFwd"
            )
        case ExponentStyle.MON_CURVE_REV:
            return exponent_function_monitor_curve(
                value, exponent, offset, "monCurveRev"
            )
        case ExponentStyle.MON_CURVE_MIRROR_FWD:
            return exponent_function_monitor_curve(
                value, exponent, offset, "monCurveMirrorFwd"
            )
        case ExponentStyle.MON_CURVE_MIRROR_REV:
            return exponent_function_monitor_curve(
                value, exponent, offset, "monCurveMirrorRev"
            )
        case _:
            message = f"Invalid Exponent Style: {style}"
            raise CLFExecutionError(message)


class Exponent(CLFNode):
    """
    Define define the *LUT* operator based on the clf.Exponent node.

    Parameters
    ----------
    node
        The :class:`colour_clf_io.Exponent` instance from which this LUT node is built.

    Attributes
    ----------
    -   :attr:`~colour_clf_io.Exponent`

    Methods
    -------
    -   :meth:`~colour_clf_io.Exponent.apply`
    """

    def __init__(self, node: clf.Exponent) -> None:
        super().__init__(node)
        self._node = node

    @property
    def node(self) -> clf.Exponent:
        """
        Returns the CLF specification of this process node.

        Returns
        -------
            :class:`colour_clf_io.Exponent`
        """
        return self._node

    def apply(self, RGB: ArrayLike, **kwargs: Any) -> NDArray:  # noqa: ARG002
        """
        Apply the *LUT* sequence operator to given *RGB* colourspace array.

        Parameters
        ----------
        RGB
            *RGB* colourspace array to apply the *LUT* sequence operator onto.

        Other Parameters
        ----------------
        args
            Arguments.
        kwargs
            Keywords arguments.

        Returns
        -------
        :class:`numpy.ndarray`
            Processed *RGB* colourspace array.
        """
        node = self.node
        RGB = self._from_input_range(RGB)
        style = node.style
        params = node.exponent_params
        return apply_by_channel(RGB, apply_exponent_internal, params, extra_args=style)


def asc_cdl_luma(value: NDArrayFloat) -> NDArrayFloat:
    xp = array_namespace(value)

    weights = xp_as_float_array([0.2126, 0.7152, 0.0722], xp=xp, like=value)
    return xp.sum(weights * value, axis=-1, keepdims=True)


def asc_cdl_power(
    value: NDArrayFloat, power: NDArrayFloat, pass_negative: bool
) -> NDArrayFloat:
    """
    Raise the value to the given power. Negative values are passed through if
    *pass_negative* is set, otherwise the value must be clamped to be non-negative.

    The base is replaced where the power is not used: its derivative is not finite
    there and would yield NaN gradients.
    """
    xp = array_namespace(value)

    if pass_negative:
        used = value > 0
        return xp.where(used, xp.where(used, value, 1.0) ** power, value)

    zero = value <= 0
    at_zero = xp.zeros_like(value) ** power
    return xp.where(zero, at_zero, xp.where(zero, 1.0, value) ** power)


class ASC_CDL(CLFNode):
    """
    Define define the *LUT* operator based on the clf.ASC_CDL node.

    Parameters
    ----------
    node
        The :class:`colour_clf_io.ASC_CDL` instance from which this LUT node is built. `

    Attributes
    ----------
    -   :attr:`~colour_clf_io.ASC_CDL`

    Methods
    -------
    -   :meth:`~colour_clf_io.ASC_CDL.apply`
    """

    def __init__(self, node: clf.ASC_CDL) -> None:
        super().__init__(node)
        self._node = node

    @property
    def node(self) -> clf.ASC_CDL:
        """
        Returns the CLF specification of this process node.

        Returns
        -------
            :class:`colour_clf_io.ASC_CDL`
        """
        return self._node

    def apply(self, RGB: ArrayLike, **kwargs: Any) -> NDArray:  # noqa: ARG002
        """
        Apply the *LUT* sequence operator to given *RGB* colourspace array.

        Parameters
        ----------
        RGB
            *RGB* colourspace array to apply the *LUT* sequence operator onto.

        Other Parameters
        ----------------
        args
            Arguments.
        kwargs
            Keywords arguments.

        Returns
        -------
        :class:`numpy.ndarray`
            Processed *RGB* colourspace array.
        """
        node = self.node
        RGB = self._from_input_range(RGB)

        xp = array_namespace(RGB)

        sop = optional(node.sopnode, clf.SOPNode.default())
        slope = xp_as_float_array(sop.slope, xp=xp, like=RGB)
        offset = xp_as_float_array(sop.offset, xp=xp, like=RGB)
        power = xp_as_float_array(sop.power, xp=xp, like=RGB)
        saturation = 1.0 if node.sat_node is None else node.sat_node.saturation

        def clamp(x: NDArrayFloat) -> NDArrayFloat:
            return xp.clip(x, 0.0, 1.0)

        match node.style:
            case clf.ASC_CDLStyle.FWD:
                out_sop = asc_cdl_power(clamp(RGB * slope + offset), power, False)
                luma = asc_cdl_luma(out_sop)
                out = clamp(luma + saturation * (out_sop - luma))
            case clf.ASC_CDLStyle.FWD_NO_CLAMP:
                out_sop = asc_cdl_power(RGB * slope + offset, power, True)
                luma = asc_cdl_luma(out_sop)
                out = luma + saturation * (out_sop - luma)
            case clf.ASC_CDLStyle.REV:
                in_clamp = clamp(RGB)
                luma = asc_cdl_luma(in_clamp)
                out_sat = clamp(luma + (in_clamp - luma) / saturation)
                out_pw = asc_cdl_power(out_sat, 1 / power, False)
                out = clamp((out_pw - offset) / slope)
            case clf.ASC_CDLStyle.REV_NO_CLAMP:
                luma = asc_cdl_luma(RGB)
                out_sat = luma + (RGB - luma) / saturation
                out_pw = asc_cdl_power(out_sat, 1 / power, True)
                out = (out_pw - offset) / slope
            case _:
                message = f"Invalid ASC_CDL Style: {node.style}"
                raise CLFExecutionError(message)
        return out


def as_LUT_sequence_item(  # noqa: PLR0911
    node: clf.ProcessNode,
) -> ProtocolLUTSequenceItem:
    """
    Return the corresponding LUT sequence item for the given CLF node.

    Parameters
    ----------
    node
        Node to convert.

    Returns
    -------
    :class:`ProtocolLUTSequenceItem`

    Raises
    ------
    :class:`RuntimeError`
        If there exists no corresponding LUT sequence item for the given CLF node.

    """

    match node:
        case clf.LUT1D():
            return LUT1D(node)
        case clf.LUT3D():
            return LUT3D(node)
        case clf.Matrix():
            return Matrix(node)
        case clf.Range():
            return Range(node)
        case clf.Log():
            return Log(node)
        case clf.Exponent():
            return Exponent(node)
        case clf.ASC_CDL():
            return ASC_CDL(node)

    message = f"No matching process node found for {node}."
    raise RuntimeError(message)


class CLFProcessList(LUTSequence):
    """
    Defines a *LUT* sequence created from a `colour_clf_io.ProcessList`. Creates the
    nodes needed to execute the transformation described in the *Process List*.

    Methods
    -------
    -   :meth:`~colour_clf_io.CLFProcessList.apply`
    """

    def __init__(
        self,
        process_list: clf.ProcessList,
    ) -> None:
        self.process_list = process_list
        lut_sequence_items = map(as_LUT_sequence_item, process_list.process_nodes)
        sequence = LUTSequence(*lut_sequence_items)
        super().__init__(*sequence)

    def apply(self, RGB: ArrayLike, **kwargs: Any) -> NDArrayFloat:
        """
        Apply the *LUT* sequence sequentially to given *RGB* colourspace
        array.

        Parameters
        ----------
        RGB
            *RGB* colourspace array to apply the *LUT* sequence sequentially
            onto.

        Other Parameters
        ----------------
        normalised_values
            Argument extracted from the kwargs. Used to indicate that the
            values passed to the apply method are already normalised.
        kwargs
            Keywords arguments, the keys must be the class type names for which
            they are intended to be used with. There is no implemented way to
            discriminate which class instance the keyword arguments should be
            used with, thus if many class instances of the same type are
            members of the sequence, any matching keyword arguments will be
            used with all the class instances.

        Returns
        -------
        :class:`numpy.ndarray`
            Processed *RGB* colourspace array.

        """
        RGB = as_float_array(RGB)

        normalised_values = kwargs.get("normalised_values", False)
        if not normalised_values:
            RGB = RGB / self.process_list.process_nodes[0].in_bit_depth.scale_factor()

        result = super().apply(RGB, **kwargs)

        if not normalised_values:
            result = (
                result
                * self.process_list.process_nodes[-1].out_bit_depth.scale_factor()
            )

        return result
