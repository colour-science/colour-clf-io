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
    assert_batch_consistency,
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


class TestASC_CDL:
    """
    Define test for applying Exponent nodes from a CLF file.
    """

    def test_ocio_consistency_fwd(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <ASC_CDL id="cc01234" inBitDepth="16f" outBitDepth="16f" style="Fwd">
            <SOPNode>
                <Slope>1.000000 1.000000 0.900000</Slope>
                <Offset>-0.030000 -0.020000 0.000000</Offset>
                <Power>1.2500000 1.000000 1.000000</Power>
            </SOPNode>
            <SatNode>
                <Saturation>1.700000</Saturation>
            </SatNode>
        </ASC_CDL>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_rev(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <ASC_CDL id="cc01234" inBitDepth="16f" outBitDepth="16f" style="Rev">
            <SOPNode>
                <Slope>1.000000 1.000000 0.900000</Slope>
                <Offset>-0.030000 -0.020000 0.000000</Offset>
                <Power>1.2500000 1.000000 1.000000</Power>
            </SOPNode>
            <SatNode>
                <Saturation>1.700000</Saturation>
            </SatNode>
        </ASC_CDL>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_fwd_no_clamp(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <ASC_CDL id="cc01234" inBitDepth="16f" outBitDepth="16f" style="FwdNoClamp">
            <SOPNode>
                <Slope>1.000000 1.000000 0.900000</Slope>
                <Offset>-0.030000 -0.020000 0.000000</Offset>
                <Power>1.2500000 1.000000 1.000000</Power>
            </SOPNode>
            <SatNode>
                <Saturation>1.700000</Saturation>
            </SatNode>
        </ASC_CDL>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_rev_no_clamp(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <ASC_CDL id="cc01234" inBitDepth="16f" outBitDepth="16f" style="RevNoClamp">
            <SOPNode>
                <Slope>1.000000 1.000000 0.900000</Slope>
                <Offset>-0.030000 -0.020000 0.000000</Offset>
                <Power>1.2500000 1.000000 1.000000</Power>
            </SOPNode>
            <SatNode>
                <Saturation>1.700000</Saturation>
            </SatNode>
        </ASC_CDL>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_default_args(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <ASC_CDL id="cc01234" inBitDepth="16f" outBitDepth="16f" style="Fwd">
        </ASC_CDL>
        """
        assert_snippet_consistency(example)

    def test_ocio_consistency_integer_bit_depth(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <ASC_CDL inBitDepth="10i" outBitDepth="10i" style="FwdNoClamp">
            <SOPNode>
                <Slope>1.0 1.0 0.9</Slope>
                <Offset>-0.03 -0.02 0.0</Offset>
                <Power>1.25 1.0 1.0</Power>
            </SOPNode>
            <SatNode>
                <Saturation>1.7</Saturation>
            </SatNode>
        </ASC_CDL>
        """
        assert_snippet_consistency(example)

    @pytest.mark.parametrize("shape", [(3, 3), (4, 3), (2, 4, 3)])
    @pytest.mark.parametrize("style", ["Fwd", "Rev", "FwdNoClamp", "RevNoClamp"])
    def test_batch(self, shape: tuple[int, ...], style: str) -> None:
        """
        Test that the execution is consistent for batches of *RGB* values.
        """

        example = """
        <ASC_CDL inBitDepth="16f" outBitDepth="16f" style="{style}">
            <SOPNode>
                <Slope>1.0 1.0 0.9</Slope>
                <Offset>-0.03 -0.02 0.0</Offset>
                <Power>1.25 1.0 1.0</Power>
            </SOPNode>
            <SatNode>
                <Saturation>1.7</Saturation>
            </SatNode>
        </ASC_CDL>
        """
        assert_batch_consistency(example.format(style=style), shape)

    def test_ocio_consistency_sat_node_spelling(self) -> None:
        """
        Test that the *SATNode* spelling is consistent with the OCIO reference.
        """

        example = """
        <ASC_CDL inBitDepth="16f" outBitDepth="16f" style="FwdNoClamp">
            <SATNode>
                <Saturation>1.1</Saturation>
            </SATNode>
        </ASC_CDL>
        """
        assert_snippet_consistency(example)

    @pytest.mark.parametrize("style", ["Fwd", "Rev", "FwdNoClamp", "RevNoClamp"])
    def test_array_api(self, xp: ModuleType, style: str) -> None:
        """
        Test that the execution is consistent across array backends.
        """

        example = f"""
        <ASC_CDL inBitDepth="16f" outBitDepth="16f" style="{style}">
            <SOPNode>
                <Slope>1.0 1.0 0.9</Slope>
                <Offset>-0.03 -0.02 0.0</Offset>
                <Power>1.25 1.0 0.8</Power>
            </SOPNode>
            <SatNode>
                <Saturation>1.7</Saturation>
            </SatNode>
        </ASC_CDL>
        """
        assert_backend_consistency(example, xp)
