"""Validate FTCS for the 1D heat equation and its r <= 1/2 stability limit.

The instability tests use a deterministic perturbation (amplitude EPS of the
highest grid mode) instead of relying on roundoff, so the predicted growth
EPS * G^n can be checked to many digits on any machine.
"""

import numpy as np
import pytest

from src import heat1d
from src.checks import NonFiniteResultError

NX, ALPHA, T_END = 51, 1.0, 0.1
M_HIGH = NX - 2  # highest interior mode on 51 points (m = 49)
EPS = 1e-6


def test_stable_run_matches_exact():
    # r = 0.4 is inside the stability limit. Error is O(dt + dx^2) ~ 2e-4 here.
    x, u, t = heat1d.ftcs(NX, 0.4, ALPHA, T_END)
    assert np.max(np.abs(u - heat1d.exact(x, t, ALPHA))) < 1e-3


def test_stable_run_damps_a_high_frequency_perturbation():
    # Same run with a 1e-3 sawtooth-like perturbation: |G| < 1, so it must decay
    # and the solution must still match the exact one.
    x, u, t = heat1d.ftcs(NX, 0.4, ALPHA, T_END, perturbation=1e-3)
    assert abs(heat1d.amplification_factor(0.4, M_HIGH, NX)) < 1
    assert np.max(np.abs(u - heat1d.exact(x, t, ALPHA))) < 1e-3


@pytest.mark.parametrize("r", [0.4, 0.6])
def test_mode_growth_matches_von_neumann_prediction(r):
    # The perturbation is an exact eigenvector of FTCS, so after n steps its
    # amplitude must equal eps * G^n. This is a deterministic check of the
    # stability analysis itself, for both a stable and an unstable r.
    # 20 steps and eps = 1e-3 keep the amplitude >= ~1e-8 even when it decays,
    # far above roundoff (~1e-16), so the relative comparison is meaningful.
    # abs=0: pytest.approx otherwise adds abs=1e-12, which would make a tiny
    # predicted value pass trivially.
    eps, n = 1e-3, 20
    dt = r * (1.0 / (NX - 1)) ** 2 / ALPHA
    x, u, t = heat1d.ftcs(NX, r, ALPHA, n * dt, perturbation=eps)
    assert round(t / dt) == n
    predicted = eps * heat1d.amplification_factor(r, M_HIGH, NX) ** n
    assert heat1d.mode_amplitude(u, M_HIGH) == pytest.approx(predicted, rel=1e-6, abs=0)


def test_unstable_run_blows_up():
    # r = 0.6 > 0.5: G = 1 - 2.4 sin^2(49 pi/100) = -1.398. Starting from 1e-6 the
    # perturbation reaches ~1e54 after 417 steps; the true solution is < 1.
    x, u, t = heat1d.ftcs(NX, 0.6, ALPHA, T_END, perturbation=EPS)
    assert np.max(np.abs(u)) > 1e6


def test_unstable_growth_is_unbounded():
    # Growth is geometric, not saturating: doubling the run time multiplies the
    # amplitude by |G|^(extra steps), which here is > 1e10.
    _, u_short, _ = heat1d.ftcs(NX, 0.6, ALPHA, 0.05, perturbation=EPS)
    _, u_long, _ = heat1d.ftcs(NX, 0.6, ALPHA, 0.1, perturbation=EPS)
    assert np.max(np.abs(u_long)) > 1e10 * np.max(np.abs(u_short))


def test_overflow_is_reported_not_returned():
    # Run long enough that the unstable mode overflows float64: the solver must
    # raise rather than hand back inf/NaN as if it were a result.
    # errstate: the overflow warnings are the expected behaviour here.
    with pytest.raises(NonFiniteResultError), np.errstate(over="ignore", invalid="ignore"):
        heat1d.ftcs(NX, 0.6, ALPHA, 1.0, perturbation=EPS)


def test_amplification_factor_limits():
    # Highest mode: |G| crosses 1 near r = 1/2 (exactly at r = 1/(2 sin^2(...)) ).
    assert abs(heat1d.amplification_factor(0.5, M_HIGH, NX)) <= 1
    assert abs(heat1d.amplification_factor(0.51, M_HIGH, NX)) > 1


@pytest.mark.parametrize(
    "kwargs",
    [
        dict(nx=2, r=0.4, alpha=1.0, t_end=0.1),
        dict(nx=51, r=-0.1, alpha=1.0, t_end=0.1),
        dict(nx=51, r=0.4, alpha=0.0, t_end=0.1),
        dict(nx=51, r=0.4, alpha=1.0, t_end=-1.0),
        dict(nx=51, r=float("nan"), alpha=1.0, t_end=0.1),
        dict(nx=51.0, r=0.4, alpha=1.0, t_end=0.1),
    ],
)
def test_invalid_parameters_rejected(kwargs):
    with pytest.raises((ValueError, TypeError)):
        heat1d.ftcs(**kwargs)
