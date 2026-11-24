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


class TestRange:
    """
    Define test for applying Range nodes from a CLF file.
    """

    def test_ocio_consistency_simple(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Range inBitDepth="10i" outBitDepth="10i">
            <Description>10-bit full range to SMPTE range</Description>
            <minInValue>0</minInValue>
            <maxInValue>1023</maxInValue>
            <minOutValue>64</minOutValue>
            <maxOutValue>940</maxOutValue>
        </Range>
        """
        for rgb in rgb_sample_iter():
            value_rgb = np.array(rgb)
            assert_ocio_consistency(value_rgb, example, f"Input value was {rgb}")

    def test_ocio_consistency_no_clamp(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Range inBitDepth="10i" outBitDepth="10i" style="noClamp">
            <minInValue>0</minInValue>
            <maxInValue>1023</maxInValue>
            <minOutValue>64</minOutValue>
            <maxOutValue>940</maxOutValue>
        </Range>
        """
        for rgb in rgb_sample_iter():
            value_rgb = np.array(rgb)
            assert_ocio_consistency(value_rgb, example, f"Input value was {rgb}")

    def test_ocio_consistency_only_max_values(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Range inBitDepth="8i" outBitDepth="12i">
            <maxInValue>940</maxInValue>
            <maxOutValue>15095.29411764706</maxOutValue>
        </Range>
        """
        for rgb in rgb_sample_iter():
            value_rgb = np.array(rgb)
            assert_ocio_consistency(value_rgb, example, f"Input value was {rgb}")

    def test_ocio_consistency_only_min_values(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Range inBitDepth="12i" outBitDepth="10i">
            <minInValue>64</minInValue>
            <minOutValue>15.988278388278388</minOutValue>
        </Range>
        """
        for rgb in rgb_sample_iter():
            value_rgb = np.array(rgb)
            assert_ocio_consistency(value_rgb, example, f"Input value was {rgb}")

    @pytest.mark.parametrize("style", ["", ' style="noClamp"'])
    def test_array_api(self, xp: ModuleType, style: str) -> None:
        """
        Test that the execution is consistent across array backends.
        """

        example = f"""
        <Range inBitDepth="32f" outBitDepth="32f"{style}>
            <minInValue>0.1</minInValue>
            <maxInValue>0.9</maxInValue>
            <minOutValue>0.0</minOutValue>
            <maxOutValue>1.5</maxOutValue>
        </Range>
        """
        assert_backend_consistency(example, xp)

    @pytest.mark.parametrize("bound", ["min", "max"])
    def test_array_api_open_bound(self, xp: ModuleType, bound: str) -> None:
        """
        Test that the execution is consistent across array backends.
        """

        example = f"""
        <Range inBitDepth="32f" outBitDepth="32f">
            <{bound}InValue>0.4</{bound}InValue>
            <{bound}OutValue>0.4</{bound}OutValue>
        </Range>
        """
        assert_backend_consistency(example, xp)
