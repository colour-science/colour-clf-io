"""
Pytest Configuration
====================

Configure *pytest* with an array backend fixture.
"""

from __future__ import annotations

import os
import typing

import numpy as np
import pytest
from colour.utilities import array_api_enable, set_default_float_dtype

if typing.TYPE_CHECKING:
    from collections.abc import Generator
    from types import ModuleType

__author__ = "Colour Developers"
__copyright__ = "Copyright 2013 Colour Developers"
__license__ = "BSD-3-Clause - https://opensource.org/licenses/BSD-3-Clause"
__maintainer__ = "Colour Developers"
__email__ = "colour-developers@colour-science.org"
__status__ = "Production"

__all__ = [
    "xp",
]

try:
    import jax

    jax.config.update("jax_enable_x64", True)
    import jax.numpy as jnp
except ImportError:
    jnp = None

try:
    import torch

    torch.set_default_dtype(torch.float64)
except ImportError:
    torch = None


_TEST_BACKENDS: str | None = os.environ.get("COLOUR_SCIENCE__TEST_BACKENDS")
"""
Optional comma-separated list of backends (``numpy``, ``jax``, ``torch``,
``torch-mps``) for the :func:`xp` fixture. Unset yields every installed backend.
"""


def _make_backend_parameters() -> list:
    """Build the parametrised backend list."""

    available = {"numpy": np}
    if jnp is not None:
        available["jax"] = jnp
    if torch is not None:
        available["torch"] = torch
        if torch.backends.mps.is_available():
            available["torch-mps"] = torch

    requested = list(available)
    if _TEST_BACKENDS is not None:
        requested = [name.strip() for name in _TEST_BACKENDS.split(",") if name.strip()]

    missing = [name for name in requested if name not in available]
    if missing:
        pytest.exit(
            f"COLOUR_SCIENCE__TEST_BACKENDS requests unavailable backend(s): "
            f"{', '.join(missing)}; available: {', '.join(available)}.",
            returncode=1,
        )

    return [pytest.param((available[name], name), id=name) for name in requested]


@pytest.fixture(params=_make_backend_parameters())
def xp(request: pytest.FixtureRequest) -> Generator[ModuleType]:
    """
    Parametrised array namespace fixture. *Array API* dispatch is enabled for the
    backends other than *NumPy*. The ``torch-mps`` backend uses *float32*.
    """

    namespace, name = request.param

    if name == "numpy":
        yield namespace
        return

    with array_api_enable(True):
        if name != "torch-mps":
            yield namespace
            return

        dtype = torch.get_default_dtype()  # pyright: ignore
        torch.set_default_dtype(torch.float32)  # pyright: ignore
        torch.set_default_device("mps")  # pyright: ignore
        set_default_float_dtype(np.float32)
        try:
            yield namespace
        finally:
            torch.set_default_device("cpu")  # pyright: ignore
            torch.set_default_dtype(dtype)  # pyright: ignore
            set_default_float_dtype(np.float64)
