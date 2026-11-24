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
from colour.utilities import ColourUsageWarning

from colour_clf_io.tests.processing.test_common import (
    assert_backend_consistency,
    assert_ocio_consistency,
    rgb_sample_iter,
)


class TestLUT3D:
    """
    Define test for applying 3D LUTSs from a CLF file.
    """

    EXAMPLE_SIMPLE = """
    <LUT3D
        id="lut-24"
        name="green look"
        interpolation="trilinear"
        inBitDepth="12i"
        outBitDepth="16f"
    >
        <Description>3D LUT</Description>
        <Array dim="2 2 2 3">
            0.0 0.0 0.0
            0.0 0.0 1.0
            0.0 1.0 0.0
            0.0 1.0 1.0
            1.0 0.0 0.0
            1.0 0.0 1.0
            1.0 1.0 0.0
            1.0 1.0 1.0
        </Array>
    </LUT3D>
    """

    def test_ocio_consistency_simple(self) -> None:
        """
        Test that the execution of a simple 1D LUT is consistent with `ociochecklut`.
        """
        value_rgb = np.array([1.0, 0.5, 0.0])
        assert_ocio_consistency(value_rgb, self.EXAMPLE_SIMPLE)

    def test_ocio_consistency_tetrahedral_interpolation(self) -> None:
        """
        Test that the execution of a 1D LUT with tetrahedral interpolation is
        consistent with `ociochecklut`.
        """
        example = """
            <LUT3D
                id="lut-24"
                name="green look"
                interpolation="tetrahedral"
                inBitDepth="32f"
                outBitDepth="32f"
            >
                <Description>3D LUT</Description>
                <Array dim="2 2 2 3">
                    0.0 0.0 0.0
                    0.0 0.0 1.0
                    0.0 1.0 0.0
                    0.0 1.0 1.0
                    1.0 0.0 0.0
                    1.0 0.0 1.0
                    1.0 1.0 0.0
                    1.0 1.0 1.0
                </Array>
            </LUT3D>
            """
        for rgb in rgb_sample_iter():
            value_rgb = np.array(rgb)
            assert_ocio_consistency(value_rgb, example)

    @pytest.mark.parametrize("interpolation", ["trilinear", "tetrahedral"])
    def test_ocio_consistency_three_entries(self, interpolation: str) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        example = """
        <LUT3D interpolation="{interpolation}" inBitDepth="32f" outBitDepth="32f">
            <Array dim="3 3 3 3">
                0.0 0.0 0.0
                0.0 0.0 0.5
                0.0 0.0 1.0
                0.0 0.5 0.0
                0.0 0.5 0.5
                0.0 0.5 1.0
                0.0 1.0 0.0
                0.0 1.0 0.5
                0.0 1.0 1.0
                0.5 0.0 0.0
                0.5 0.0 0.5
                0.5 0.0 1.0
                0.5 0.5 0.0
                0.5 0.5 0.5
                0.5 0.5 1.0
                0.5 1.0 0.0
                0.5 1.0 0.5
                0.5 1.0 1.0
                1.0 0.0 0.0
                1.0 0.0 0.5
                1.0 0.0 1.0
                1.0 0.5 0.0
                1.0 0.5 0.5
                1.0 0.5 1.0
                1.0 1.0 0.0
                1.0 1.0 0.5
                1.0 1.0 1.0
            </Array>
        </LUT3D>
        """
        example = example.format(interpolation=interpolation)
        for rgb in rgb_sample_iter():
            assert_ocio_consistency(np.array(rgb), example)

    def test_ocio_consistency_default_interpolation(self) -> None:
        """
        Test that the execution of a 3D LUT without the `interpolation` attribute is
        consistent with the OCIO reference.
        """

        # Trilinear and tetrahedral interpolation differ for this table.
        example = """
        <LUT3D inBitDepth="32f" outBitDepth="32f">
            <Array dim="2 2 2 3">
                0.0 0.0 0.0
                0.0 0.0 1.0
                0.0 1.0 0.0
                0.0 0.2 0.4
                1.0 0.0 0.0
                0.7 0.1 0.3
                0.9 0.8 0.0
                1.0 1.0 1.0
            </Array>
        </LUT3D>
        """
        for rgb in rgb_sample_iter():
            assert_ocio_consistency(np.array(rgb), example)

    @pytest.mark.parametrize("interpolation", ["trilinear", "tetrahedral"])
    def test_array_api(self, xp: ModuleType, interpolation: str) -> None:
        """
        Test that the execution is consistent across array backends.
        """

        example = f"""
        <LUT3D interpolation="{interpolation}" inBitDepth="10i" outBitDepth="16f">
            <Array dim="3 3 3 3">
                0.0 0.0 0.0
                0.0 0.0 0.7
                0.0 0.0 1.0
                0.0 0.4 0.0
                0.0 0.4 0.7
                0.0 0.4 1.0
                0.0 0.8 0.0
                0.0 0.8 0.7
                0.0 0.8 1.0
                0.4 0.0 0.0
                0.4 0.0 0.7
                0.4 0.0 1.0
                0.4 0.4 0.0
                0.4 0.4 0.7
                0.4 0.4 1.0
                0.4 0.8 0.0
                0.4 0.8 0.7
                0.4 0.8 1.0
                1.0 0.0 0.0
                1.0 0.0 0.7
                1.0 0.0 1.0
                1.0 0.4 0.0
                1.0 0.4 0.7
                1.0 0.4 1.0
                1.0 0.8 0.0
                1.0 0.8 0.7
                1.0 0.8 1.0
            </Array>
        </LUT3D>
        """
        assert_backend_consistency(example, xp)

    @pytest.mark.parametrize("attribute", ["halfDomain", "rawHalfs"])
    def test_ocio_consistency_unsupported_attribute(self, attribute: str) -> None:
        """
        Test that the attributes that are only defined for 1D LUTs are ignored with a
        warning, consistent with the OCIO reference.
        """

        example = self.EXAMPLE_SIMPLE.replace("<LUT3D", f'<LUT3D {attribute}="true"')
        with pytest.warns(ColourUsageWarning, match=attribute):
            assert_ocio_consistency(np.array([0.1, 0.2, 0.3]), example)
