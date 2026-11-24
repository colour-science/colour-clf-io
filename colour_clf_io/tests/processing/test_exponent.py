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


def assert_snippet_consistency(snippet: str) -> None:
    """
    Evaluate the snippet with multiple values and check that they are the same as the
    `ociochecklut` tools output.
    """
    for rgb in rgb_sample_iter():
        value_rgb = np.array(rgb)
        assert_ocio_consistency(
            value_rgb, snippet, f"Failed to assert consistency for {rgb}"
        )


# TODO assert correct ranges for exponents and offsets


class TestExponent:
    """
    Define test for applying Exponent nodes from a CLF file.
    """

    def test_ocio_consistency_fwd(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Exponent inBitDepth="32f" outBitDepth="32f" style="basicFwd">
            <ExponentParams exponent="2.2"/>
        </Exponent>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_rev(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Exponent inBitDepth="32f" outBitDepth="32f" style="basicRev">
            <ExponentParams exponent="2.2"/>
        </Exponent>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_mirror_fwd(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Exponent inBitDepth="32f" outBitDepth="32f" style="basicMirrorFwd">
            <ExponentParams exponent="2.2"/>
        </Exponent>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_basic_mirror_rev(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Exponent inBitDepth="32f" outBitDepth="32f" style="basicMirrorRev">
            <ExponentParams exponent="2.2"/>
        </Exponent>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_basic_pass_thru_fwd(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Exponent inBitDepth="32f" outBitDepth="32f" style="basicPassThruFwd">
            <ExponentParams exponent="2.2"/>
        </Exponent>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_basic_pass_thru_rev(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Exponent inBitDepth="32f" outBitDepth="32f" style="basicPassThruRev">
            <ExponentParams exponent="2.2"/>
        </Exponent>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_mon_curve_fwd(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Exponent inBitDepth="32f" outBitDepth="32f" style="monCurveFwd">
            <ExponentParams exponent="3.0" offset="0.16" />
        </Exponent>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_mon_curve_rev(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Exponent inBitDepth="32f" outBitDepth="32f" style="monCurveRev">
            <ExponentParams exponent="3.0" offset="0.16" />
        </Exponent>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_mon_curve_rev_2(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Exponent inBitDepth="32f" outBitDepth="32f" style="monCurveRev">
            <ExponentParams exponent="2.2222222222222222" offset="0.099" />
        </Exponent>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_mon_curve_mirror_fwd(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Exponent inBitDepth="32f" outBitDepth="32f" style="monCurveMirrorFwd">
            <ExponentParams exponent="3.0" offset="0.16" />
        </Exponent>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_mon_curve_mirror_rev(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Exponent inBitDepth="32f" outBitDepth="32f" style="monCurveMirrorRev">
            <ExponentParams exponent="3.0" offset="0.16" />
        </Exponent>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_single_channel_application(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Exponent inBitDepth="32f" outBitDepth="32f" style="monCurveMirrorRev">
            <ExponentParams exponent="3.0" offset="0.16" channel="G" />
        </Exponent>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_multi_channel_application(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Exponent inBitDepth="32f" outBitDepth="32f" style="monCurveMirrorRev">
            <ExponentParams exponent="3.0" offset="0.16" channel="G" />
            <ExponentParams exponent="4.0" offset="0.21" channel="B" />
        </Exponent>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_integer_bit_depth(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Exponent inBitDepth="10i" outBitDepth="10i" style="basicFwd">
            <ExponentParams exponent="2.2"/>
        </Exponent>
        """
        assert_snippet_consistency(example)

    @pytest.mark.parametrize(
        "style",
        [
            "basicFwd",
            "basicRev",
            "basicMirrorFwd",
            "basicMirrorRev",
            "basicPassThruFwd",
            "basicPassThruRev",
            "monCurveFwd",
            "monCurveRev",
            "monCurveMirrorFwd",
            "monCurveMirrorRev",
        ],
    )
    @pytest.mark.parametrize("channel", ["", 'channel="G"'])
    def test_array_api(self, xp: ModuleType, style: str, channel: str) -> None:
        """
        Test that the execution is consistent across array backends.
        """

        offset = 'offset="0.16"' if style.startswith("monCurve") else ""
        example = f"""
        <Exponent inBitDepth="10i" outBitDepth="10i" style="{style}">
            <ExponentParams exponent="3.0" {offset} {channel}/>
        </Exponent>
        """
        # The gradient of *basicMirrorRev* is NaN at 0 in *Colour*.
        assert_backend_consistency(
            example, xp, check_edge_gradient=style != "basicMirrorRev"
        )
