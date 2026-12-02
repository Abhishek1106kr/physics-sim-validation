"""Automated grader for Task 3.

Run:  pytest grader.py                                    (grades reference_solution.py)
      CANDIDATE=flawed_model_answer.py pytest grader.py   (grades another file)

Each Fourier mode decays independently, so the exact solution is
    u(x, t) = 100 e^{-alpha pi^2 t} sin(pi x) + 30 e^{-9 alpha pi^2 t} sin(3 pi x).
"""

import os
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from sandbox import run_candidate  # noqa: E402

HERE = Path(__file__).parent
TIMEOUT_S = 30  # wall-clock seconds for the whole candidate run
ALPHA, NX, T_END = 0.01, 51, 5.0
DX = 1.0 / (NX - 1)

TOL_U = 0.5  # deg C, absolute


def initial(x):
    return 100 * np.sin(np.pi * x) + 30 * np.sin(3 * np.pi * x)


def exact(x, t):
    k = ALPHA * np.pi**2 * t
    return 100 * np.exp(-k) * np.sin(np.pi * x) + 30 * np.exp(-9 * k) * np.sin(3 * np.pi * x)


def run(func_name: str, calls=((),)):
    """Run the candidate named by $CANDIDATE (default: reference_solution.py) in a
    separate, time-limited process (see ../sandbox.py). Candidate code is never
    imported into the grader. A timeout or crash fails the fixture, so every
    criterion is reported as ERROR (score 0)."""
    path = HERE / os.environ.get("CANDIDATE", "reference_solution.py")
    result = run_candidate(path, func_name, calls, timeout_s=TIMEOUT_S)
    if not result.ok:
        pytest.fail(result.error, pytrace=False)
    return result.results


@pytest.fixture(scope="module")
def result():
    x, u, dt = run("solve_heat")[0]
    return np.asarray(x, dtype=float), np.asarray(u, dtype=float), float(dt)


def test_c1_grid(result):
    x, u, _ = result
    assert x.shape == (NX,) and u.shape == (NX,)
    assert np.allclose(x, np.linspace(0, 1, NX))


def test_c2_stable_time_step(result):
    _, _, dt = result
    r = ALPHA * dt / DX**2
    assert r <= 0.5, f"r = alpha dt / dx^2 = {r:.3f} > 0.5 (FTCS unstable)"


def test_c3_maximum_principle(result):
    # Heat equation with 0 deg C ends: the solution must stay finite and within
    # [0, max of initial profile]. It cannot get hotter than it started.
    x, u, _ = result
    assert np.all(np.isfinite(u)), "non-finite temperatures"
    u0_max = initial(x).max()
    assert u.max() <= u0_max + 1e-9, f"max u = {u.max():.3g} C exceeds initial max {u0_max:.3g} C"
    assert u.min() >= -1e-9, f"min u = {u.min():.3g} C is below the 0 C boundary temperature"


def test_c4_matches_exact(result):
    x, u, _ = result
    err = np.max(np.abs(u - exact(x, T_END)))
    assert err < TOL_U, f"max |u - exact| = {err:.3g} C"
