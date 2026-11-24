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


class TestMatrix:
    """
    Define test for applying Matrix nodes from a CLF file.
    """

    def test_ocio_consistency_simple(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Matrix id="lut-28" name="AP0 to AP1" inBitDepth="16f" outBitDepth="16f" >
            <Description>3x3 color space conversion from AP0 to AP1</Description>
            <Array dim="3 3">
                 1.45143931614567     -0.236510746893740    -0.214928569251925
                -0.0765537733960204    1.17622969983357     -0.0996759264375522
                 0.00831614842569772  -0.00603244979102103   0.997716301365324
            </Array>
        </Matrix>
        """
        for rgb in rgb_sample_iter():
            value_rgb = np.array(rgb)
            assert_ocio_consistency(value_rgb, example)

    def test_ocio_consistency_offset(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Matrix inBitDepth="32f" outBitDepth="32f">
            <Array dim="3 4">
                1.0 0.0 0.0 0.1
                0.0 1.0 0.0 0.2
                0.0 0.0 1.0 0.3
            </Array>
        </Matrix>
        """
        for rgb in rgb_sample_iter():
            assert_ocio_consistency(np.array(rgb), example)

    def test_ocio_consistency_mixed_bit_depth(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <Matrix inBitDepth="10i" outBitDepth="16f">
            <Array dim="3 3">
                1.4 -0.2 -0.2
                0.0 1.0 0.0
                0.0 0.1 0.9
            </Array>
        </Matrix>
        """
        for rgb in rgb_sample_iter():
            assert_ocio_consistency(np.array(rgb), example, decimals=2)

    @pytest.mark.parametrize("shape", [(3, 3), (4, 3), (2, 4, 3)])
    def test_batch(self, shape: tuple[int, ...]) -> None:
        """
        Test that the execution is consistent for batches of *RGB* values.
        """

        example = """
        <Matrix inBitDepth="32f" outBitDepth="32f">
            <Array dim="3 3">
                1.4 -0.2 -0.2
                0.0 1.0 0.0
                0.0 0.1 0.9
            </Array>
        </Matrix>
        """
        assert_batch_consistency(example, shape)

    @pytest.mark.parametrize(
        ("dim", "values"),
        [
            ("3 3", "1.4 -0.2 -0.2 0.0 1.0 0.0 0.0 0.1 0.9"),
            ("3 4", "1.4 -0.2 -0.2 8.0 0.0 1.0 0.0 16.0 0.0 0.1 0.9 32.0"),
        ],
    )
    def test_array_api(self, xp: ModuleType, dim: str, values: str) -> None:
        """
        Test that the execution is consistent across array backends.
        """

        example = f"""
        <Matrix inBitDepth="10i" outBitDepth="12i">
            <Array dim="{dim}">
                {values}
            </Array>
        </Matrix>
        """
        assert_backend_consistency(example, xp)
