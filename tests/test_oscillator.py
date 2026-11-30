"""Validate the damped oscillator solvers against the closed-form solution.

Tolerances (documented here and in the README):
  - scipy solve_ivp at rtol=1e-10, atol=1e-12:  max |error| < 1e-8
  - our RK4 with 1000 steps over 10 time units: max |error| < 1e-5
Measured errors are ~5e-11 and ~5e-7 respectively, so both have margin.
"""

import numpy as np
import pytest

from src import oscillator

OMEGA0 = 2 * np.pi  # natural period of 1 time unit
X0, V0 = 1.0, 0.0
T_END = 10.0
CASES = [0.1, 1.0]  # underdamped, critically damped


@pytest.mark.parametrize("zeta", CASES)
def test_scipy_matches_exact(zeta):
    t = np.linspace(0, T_END, 1001)
    x_num = oscillator.solve_scipy(t, X0, V0, OMEGA0, zeta)
    x_ref = oscillator.exact(t, X0, V0, OMEGA0, zeta)
    assert oscillator.max_abs_error(x_num, x_ref) < 1e-8


@pytest.mark.parametrize("zeta", CASES)
def test_rk4_matches_exact(zeta):
    t, x_num = oscillator.solve_rk4(T_END, 1000, X0, V0, OMEGA0, zeta)
    x_ref = oscillator.exact(t, X0, V0, OMEGA0, zeta)
    assert oscillator.max_abs_error(x_num, x_ref) < 1e-5


def test_exact_solution_satisfies_initial_conditions():
    # Sanity check on the closed form itself: x(0) = x0 and x'(0) = v0.
    for zeta in CASES:
        h = 1e-7
        x = oscillator.exact(np.array([0.0, h]), 0.3, -0.7, OMEGA0, zeta)
        assert x[0] == pytest.approx(0.3)
        assert (x[1] - x[0]) / h == pytest.approx(-0.7, abs=1e-5)
