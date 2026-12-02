"""Validate the damped oscillator solvers against the closed-form solution.

Tolerances (documented here and in the README):
  - scipy solve_ivp at rtol=1e-10, atol=1e-12:  max |error| < 1e-8
  - our RK4 with 1000 steps over 10 time units: max |error| < 1e-5
The README quotes the measured errors (printed by scripts/make_plots.py).
"""

import numpy as np
import pytest

from src import oscillator

OMEGA0 = 2 * np.pi  # natural period of 1 time unit
X0, V0 = 1.0, 0.0
T_END = 10.0
# underdamped, critically damped, two overdamped cases
CASES = [0.1, 1.0, 1.5, 4.0]


@pytest.mark.parametrize("zeta", CASES)
def test_scipy_matches_exact(zeta):
    t = np.linspace(0, T_END, 1001)
    x_num = oscillator.solve_scipy(t, X0, V0, OMEGA0, zeta)
    x_ref = oscillator.exact(t, X0, V0, OMEGA0, zeta)
    assert oscillator.max_abs_error(x_num, x_ref) < 1e-8


@pytest.mark.parametrize("zeta", CASES)
def test_rk4_matches_exact(zeta):
    # dt = 0.01: the fastest root for zeta = 4 is |s2| = omega0 (4 + sqrt 15) ~ 49,
    # so dt*|s2| ~ 0.49, well inside RK4's stability region (~2.8 on the real axis).
    t, x_num = oscillator.solve_rk4(T_END, 1000, X0, V0, OMEGA0, zeta)
    x_ref = oscillator.exact(t, X0, V0, OMEGA0, zeta)
    assert oscillator.max_abs_error(x_num, x_ref) < 1e-5


@pytest.mark.parametrize("zeta", CASES)
def test_exact_solution_satisfies_initial_conditions(zeta):
    # Sanity check on the closed form itself: x(0) = x0 and x'(0) = v0.
    h = 1e-7
    x = oscillator.exact(np.array([0.0, h]), 0.3, -0.7, OMEGA0, zeta)
    assert x[0] == pytest.approx(0.3)
    assert (x[1] - x[0]) / h == pytest.approx(-0.7, abs=1e-5)


@pytest.mark.parametrize("zeta", CASES)
def test_exact_solution_satisfies_the_ode(zeta):
    # Plug the closed form into x'' + 2 zeta omega0 x' + omega0^2 x using centred
    # differences (error O(h^2) ~ 1e-6 relative to omega0^2 ~ 40).
    t = np.linspace(0.1, 3.0, 50)
    h = 1e-4
    x = lambda s: oscillator.exact(s, X0, V0, OMEGA0, zeta)
    xdd = (x(t + h) - 2 * x(t) + x(t - h)) / h**2
    xd = (x(t + h) - x(t - h)) / (2 * h)
    residual = xdd + 2 * zeta * OMEGA0 * xd + OMEGA0**2 * x(t)
    assert np.max(np.abs(residual)) < 1e-3


def test_overdamped_never_crosses_zero_from_rest():
    # Physics: released from rest, an overdamped oscillator returns to 0 without
    # overshoot, so x keeps the sign of x0 for all time.
    t = np.linspace(0, T_END, 2001)
    x = oscillator.exact(t, X0, 0.0, OMEGA0, 2.0)
    assert np.all(x > 0)
    assert np.all(np.diff(x) <= 0)


def test_overdamped_decays_slower_than_critical():
    # The slow root -omega0 (zeta - sqrt(zeta^2 - 1)) is closer to 0 than -omega0,
    # so at late times overdamped motion is further from equilibrium.
    t = np.array([3.0])
    crit = oscillator.exact(t, X0, 0.0, OMEGA0, 1.0)
    over = oscillator.exact(t, X0, 0.0, OMEGA0, 2.0)
    assert over[0] > crit[0] > 0


def test_zeta_branches_are_continuous():
    # The three closed forms must agree in the limit zeta -> 1 from both sides.
    t = np.linspace(0, 2, 41)
    crit = oscillator.exact(t, X0, V0, OMEGA0, 1.0)
    for zeta in (1 - 1e-7, 1 + 1e-7):
        assert np.max(np.abs(oscillator.exact(t, X0, V0, OMEGA0, zeta) - crit)) < 1e-5


@pytest.mark.parametrize(
    "args",
    [
        (1.0, 0.0, 0.0, 0.1),           # omega0 = 0
        (1.0, 0.0, -1.0, 0.1),          # omega0 < 0
        (1.0, 0.0, OMEGA0, -0.1),       # negative damping (energy injection)
        (float("nan"), 0.0, OMEGA0, 0.1),
        (1.0, float("inf"), OMEGA0, 0.1),
    ],
)
def test_invalid_parameters_rejected(args):
    with pytest.raises(ValueError):
        oscillator.exact(np.linspace(0, 1, 5), *args)


def test_non_increasing_time_grid_rejected():
    with pytest.raises(ValueError):
        oscillator.solve_scipy(np.array([0.0, 1.0, 0.5]), X0, V0, OMEGA0, 0.1)
