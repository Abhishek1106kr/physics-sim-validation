"""Automated grader for Task 2.

Run:  pytest grader.py                                    (grades reference_solution.py)
      CANDIDATE=flawed_model_answer.py pytest grader.py   (grades another file)

Ground truth is the closed-form underdamped solution, written out here.
"""

import importlib.util
import os
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).parent
OMEGA0, ZETA, X0, V0 = 2 * np.pi, 0.1, 0.05, 0.0
T = np.linspace(0.0, 20.0, 2001)

TOL_X = 1e-6  # m, absolute, from the prompt
ENERGY_SLACK = 1e-9  # relative; allows solver noise, not real energy gain


def exact_x(t):
    omega_d = OMEGA0 * np.sqrt(1 - ZETA**2)
    b = (V0 + ZETA * OMEGA0 * X0) / omega_d
    return np.exp(-ZETA * OMEGA0 * t) * (X0 * np.cos(omega_d * t) + b * np.sin(omega_d * t))


def load_candidate():
    path = HERE / os.environ.get("CANDIDATE", "reference_solution.py")
    spec = importlib.util.spec_from_file_location("candidate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def xv():
    x, v = load_candidate().simulate(T)
    return np.asarray(x), np.asarray(v)


def test_c1_shapes(xv):
    x, v = xv
    assert x.shape == T.shape and v.shape == T.shape


def test_c2_energy_never_increases(xv):
    # Mechanical energy per unit mass. Damping can only remove energy.
    x, v = xv
    energy = 0.5 * v**2 + 0.5 * OMEGA0**2 * x**2
    gain = np.max(np.diff(energy)) / energy[0]
    assert gain < ENERGY_SLACK, f"energy increased by {gain:.2e} of E0 in one sample"


def test_c3_matches_closed_form(xv):
    x, _ = xv
    err = np.max(np.abs(x - exact_x(T)))
    assert err < TOL_X, f"max |x - exact| = {err:.2e} m"
