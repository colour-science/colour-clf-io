"""Define the unit tests for the :mod:`colour.io.clf` module."""

__author__ = "Colour Developers"
__copyright__ = "Copyright 2013 Colour Developers"
__license__ = "BSD-3-Clause - https://opensource.org/licenses/BSD-3-Clause"
__maintainer__ = "Colour Developers"
__email__ = "colour-developers@colour-science.org"
__status__ = "Production"

from types import ModuleType

import numpy as np
import pytest

from colour_clf_io.tests.processing.test_common import (
    assert_backend_consistency,
    assert_ocio_consistency,
    rgb_sample_iter,
)


def assert_snippet_consistency(snippet: str, decimals: int = 5) -> None:
    """
    Evaluate the snippet with multiple values and check that they are the same as the
    `ociochecklut` tools output.
    """
    for rgb in rgb_sample_iter():
        value_rgb = np.array(rgb)
        assert_ocio_consistency(
            value_rgb,
            snippet,
            f"Failed to assert consistency for {rgb}",
            decimals=decimals,
        )


class TestLog:
    """
    Define test for applying Log nodes from a CLF file.
    """

    def test_ocio_consistency_log_10(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Log inBitDepth="16f" outBitDepth="16f" style="log10">
        </Log>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_anti_log_10(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Log inBitDepth="16f" outBitDepth="16f" style="antiLog10">
        </Log>
        """
        assert_snippet_consistency(example, decimals=4)

    def test_ocio_consistency_log_2(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Log inBitDepth="16f" outBitDepth="16f" style="log2">
        </Log>
        """
        assert_snippet_consistency(example, decimals=4)

    def test_ocio_consistency_anti_log_2(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Log inBitDepth="16f" outBitDepth="16f" style="antiLog2">
        </Log>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_lin_to_log(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Log inBitDepth="32f" outBitDepth="32f" style="linToLog">
            <LogParams base="10" logSideSlope="0.256663" logSideOffset="0.584555"
                linSideSlope="0.9892" linSideOffset="0.0108"
            />
        </Log>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_log_to_lin(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Log inBitDepth="32f" outBitDepth="32f" style="logToLin">
            <LogParams base="10" logSideSlope="0.256663" logSideOffset="0.584555"
                linSideSlope="0.9892" linSideOffset="0.0108"
            />
        </Log>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_camera_lin_to_log(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Log inBitDepth="32f" outBitDepth="32f" style="cameraLinToLog">
            <Description>Linear to DJI D-Log</Description>
            <LogParams base="10" logSideSlope="0.256663" logSideOffset="0.584555"
                linSideSlope="0.9892" linSideOffset="0.0108" linSideBreak="0.0078"
                linearSlope="6.025"/>
        </Log>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_camera_log_to_lin(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Log inBitDepth="32f" outBitDepth="32f" style="cameraLinToLog">
            <Description>Linear to DJI D-Log</Description>
            <LogParams base="10" logSideSlope="0.256663" logSideOffset="0.584555"
                linSideSlope="0.9892" linSideOffset="0.0108" linSideBreak="0.0078"
                linearSlope="6.025"/>
        </Log>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_log_10_integer_bit_depth(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Log inBitDepth="10i" outBitDepth="10i" style="log10">
        </Log>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_lin_to_log_integer_bit_depth(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Log inBitDepth="10i" outBitDepth="10i" style="linToLog">
            <LogParams base="10" logSideSlope="0.2" logSideOffset="0.6"
                linSideSlope="1.1" linSideOffset="0.05"
            />
        </Log>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_lin_to_log_non_integer_base(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Log inBitDepth="32f" outBitDepth="32f" style="linToLog">
            <LogParams base="2.718281828" logSideSlope="0.2" logSideOffset="0.6"
                linSideSlope="1.1" linSideOffset="0.05"
            />
        </Log>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_lin_to_log_omitted_channel(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Log inBitDepth="32f" outBitDepth="32f" style="linToLog">
            <LogParams channel="R" logSideSlope="0.2"/>
            <LogParams channel="G" logSideSlope="0.3"/>
        </Log>
        """
        assert_ocio_consistency(np.array([0.18, 0.45, 0.83]), example)

    def test_ocio_consistency_lin_to_log_mixed_channel(self) -> None:
        """
        Test that parameters without a channel apply to the omitted channels,
        consistent with the OCIO reference.
        """

        example = """
        <Log inBitDepth="32f" outBitDepth="32f" style="linToLog">
            <LogParams logSideSlope="0.2"/>
            <LogParams channel="R" logSideSlope="0.3"/>
        </Log>
        """
        assert_ocio_consistency(np.array([0.18, 0.45, 0.83]), example)

    @pytest.mark.parametrize("style", ["antiLog10", "antiLog2"])
    def test_ocio_consistency_anti_log_negative_values(self, style: str) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = f"""
        <Log inBitDepth="16f" outBitDepth="16f" style="{style}">
        </Log>
        """
        assert_ocio_consistency(np.array([-1.0, -0.5, -0.1]), example)

    @pytest.mark.parametrize("style", ["log10", "log2", "antiLog10", "antiLog2"])
    def test_array_api(self, xp: ModuleType, style: str) -> None:
        """
        Test that the execution is consistent across array backends.
        """

        example = f"""
        <Log inBitDepth="10i" outBitDepth="10i" style="{style}"/>
        """
        assert_backend_consistency(example, xp)

    @pytest.mark.parametrize(
        "style", ["linToLog", "logToLin", "cameraLinToLog", "cameraLogToLin"]
    )
    @pytest.mark.parametrize("channel", ["", 'channel="G"'])
    def test_array_api_params(self, xp: ModuleType, style: str, channel: str) -> None:
        """
        Test that the execution is consistent across array backends.
        """

        if style.startswith("camera") and channel:
            pytest.skip("The camera styles require parameters for all the channels.")

        camera = (
            'linSideBreak="0.0078" linearSlope="6.025"'
            if style.startswith("camera")
            else ""
        )
        example = f"""
        <Log inBitDepth="32f" outBitDepth="32f" style="{style}">
            <LogParams base="10" logSideSlope="0.256663" logSideOffset="0.584555"
                linSideSlope="0.9892" linSideOffset="0.0108" {camera} {channel}
            />
        </Log>
        """
        assert_backend_consistency(example, xp)
