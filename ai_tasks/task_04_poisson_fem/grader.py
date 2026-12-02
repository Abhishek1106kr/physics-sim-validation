"""Automated grader for Task 4 (2D Poisson / electrostatics).

Run:  pytest grader.py                                                  (grades reference_solution.py)
      CANDIDATE=flawed_answers/flawed_03_units.py pytest grader.py       (grades another file)

The candidate is run in a separate time-limited process (../sandbox.py) for
n = 16, 32, 64. Ground truth is the closed form phi = V0 sin(pi x/L) sin(pi y/L),
written out here independently of any candidate code.
"""

import os
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from sandbox import run_candidate  # noqa: E402

HERE = Path(__file__).parent
TIMEOUT_S = 60  # all three calls together, from the prompt

L, V0 = 0.5, 1.0
NS = (16, 32, 64)

TOL_BOUNDARY = 1e-9       # V: grounded edges must be 0 V to roundoff
TOL_ACCURACY = 5e-3       # V: max nodal error at n = 32 (measured: FD 8.0e-4, P1 FEM 2.4e-3)
ORDER_RANGE = (1.7, 2.3)  # observed order of the max nodal error, n = 16 -> 64
TOL_SYMMETRY = 1e-8       # V: phi(x, y) = phi(y, x) because s is symmetric
# Maximum principle (comparison function w = (max s / 2) x (L - x) >= phi):
#   0 <= phi <= max(s) L^2 / 8 = (2 pi^2 V0 / L^2) L^2 / 8 = pi^2 V0 / 4 ~ 2.47 V
PHI_UPPER = np.pi**2 * V0 / 4
SLACK = 1e-9  # V


def exact_phi(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    X, Y = np.meshgrid(x, y, indexing="ij")
    return V0 * np.sin(np.pi * X / L) * np.sin(np.pi * Y / L)


@pytest.fixture(scope="module")
def runs():
    """{n: (x, y, phi)} for every n, as float arrays (NaN/inf preserved)."""
    path = HERE / os.environ.get("CANDIDATE", "reference_solution.py")
    result = run_candidate(path, "solve_poisson", [(n,) for n in NS], timeout_s=TIMEOUT_S)
    if not result.ok:
        pytest.fail(result.error, pytrace=False)
    out = {}
    for n, triple in zip(NS, result.results):
        x, y, phi = (np.asarray(a, dtype=float) for a in triple)
        out[n] = (x, y, phi)
    return out


def max_error(x, y, phi) -> float:
    return float(np.max(np.abs(phi - exact_phi(x, y))))


def test_c1_interface(runs):
    for n, (x, y, phi) in runs.items():
        assert x.shape == (n + 1,) and y.shape == (n + 1,), f"n={n}: x/y must have n+1 entries"
        assert phi.shape == (n + 1, n + 1), f"n={n}: phi has shape {phi.shape}"
        grid = np.linspace(0, L, n + 1)
        assert np.allclose(x, grid) and np.allclose(y, grid), f"n={n}: x/y must span 0..{L} m"


def test_c2_boundary_conditions(runs):
    for n, (_, _, phi) in runs.items():
        edges = np.concatenate([phi[0, :], phi[-1, :], phi[:, 0], phi[:, -1]])
        worst = float(np.max(np.abs(edges)))
        assert worst <= TOL_BOUNDARY, f"n={n}: |phi| on grounded boundary reaches {worst:.3g} V"


def test_c3_accuracy(runs):
    err = max_error(*runs[32])
    assert err < TOL_ACCURACY, f"n=32: max |phi - phi_exact| = {err:.3g} V (limit {TOL_ACCURACY} V)"


def test_c4_convergence_order(runs):
    h = np.array([L / n for n in NS])
    errs = np.array([max_error(*runs[n]) for n in NS])
    assert np.all(np.isfinite(errs)) and np.all(errs > 0), f"errors not usable: {errs}"
    order = np.polyfit(np.log(h), np.log(errs), 1)[0]
    lo, hi = ORDER_RANGE
    assert lo <= order <= hi, f"observed order {order:.2f} not in [{lo}, {hi}] (errors {errs})"


def test_c5_physical_constraints(runs):
    for n, (_, _, phi) in runs.items():
        assert np.all(np.isfinite(phi)), f"n={n}: non-finite potential"
        assert phi.min() >= -SLACK, f"n={n}: min phi = {phi.min():.3g} V < 0 (positive source)"
        assert phi.max() <= PHI_UPPER + SLACK, (
            f"n={n}: max phi = {phi.max():.3g} V exceeds maximum-principle bound {PHI_UPPER:.3f} V"
        )
        asym = float(np.max(np.abs(phi - phi.T)))
        assert asym <= TOL_SYMMETRY, f"n={n}: phi(x,y) != phi(y,x) by {asym:.3g} V"
