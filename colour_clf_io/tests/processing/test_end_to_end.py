"""Define the end-to-end unit tests for executing complete *CLF* files."""

__author__ = "Colour Developers"
__copyright__ = "Copyright 2013 Colour Developers"
__license__ = "BSD-3-Clause - https://opensource.org/licenses/BSD-3-Clause"
__maintainer__ = "Colour Developers"
__email__ = "colour-developers@colour-science.org"
__status__ = "Production"

import os

import numpy as np

from colour_clf_io.tests.processing.test_common import (
    RESOURCES_ROOT,
    assert_ocio_consistency_for_file,
    rgb_sample_iter,
)


class TestEndToEnd:
    """
    Define test for applying complete CLF files.
    """

    def test_ocio_consistency_kodak_2383(self) -> None:
        """
        Test that the execution is consistent with the OCIO reference.
        """

        path = os.path.join(RESOURCES_ROOT, "LMT Kodak 2383 Print Emulation.xml")
        for rgb in rgb_sample_iter():
            # OCIO requires 32-bit floats for array inputs.
            assert_ocio_consistency_for_file(np.array(rgb, dtype=np.float32), path)
