"""Test configuration. RESEARCH SIMULATION, NOT A MEDICAL DEVICE, PARAMETERS UNVERIFIED."""
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from bsp.grid import Grid  # noqa: E402
from bsp.params import MaterialParams, SoluteParams, EnzymeParams  # noqa: E402


@pytest.fixture
def rng():
    return np.random.default_rng(12345)


@pytest.fixture
def small_grid():
    return Grid(16, 1.0)


@pytest.fixture(scope="session")
def mat():
    return MaterialParams.from_params()


@pytest.fixture(scope="session")
def mmp():
    return SoluteParams.mmp()


@pytest.fixture(scope="session")
def enz():
    return EnzymeParams.from_params()
