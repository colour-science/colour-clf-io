"""Define the end-to-end unit tests for executing complete *CLF* files."""

__author__ = "Colour Developers"
__copyright__ = "Copyright 2013 Colour Developers"
__license__ = "BSD-3-Clause - https://opensource.org/licenses/BSD-3-Clause"
__maintainer__ = "Colour Developers"
__email__ = "colour-developers@colour-science.org"
__status__ = "Production"

import os
from types import ModuleType

import numpy as np

import colour_clf_io as clf
from colour_clf_io.tests.processing.test_common import (
    RESOURCES_ROOT,
    assert_backend_consistency_for_process_list,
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

    def test_array_api_kodak_2383(self, xp: ModuleType) -> None:
        """
        Test that the execution is consistent across array backends.
        """

        path = os.path.join(RESOURCES_ROOT, "LMT Kodak 2383 Print Emulation.xml")
        process_list = clf.read_clf_from_file(path)
        assert_backend_consistency_for_process_list(process_list, xp)
