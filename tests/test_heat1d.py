"""Validate FTCS for the 1D heat equation and its r <= 1/2 stability limit."""

import numpy as np

from src import heat1d

NX, ALPHA, T_END = 51, 1.0, 0.1


def test_stable_run_matches_exact():
    # r = 0.4 is inside the stability limit. Error is O(dt + dx^2) ~ 2e-4 here.
    x, u, t = heat1d.ftcs(NX, 0.4, ALPHA, T_END)
    assert np.max(np.abs(u - heat1d.exact(x, t, ALPHA))) < 1e-3


def test_unstable_run_blows_up():
    # r = 0.6 > 0.5: the sawtooth mode grows by |1 - 4r| = 1.4 per step, starting
    # from roundoff (~1e-16), until it swamps the true solution.
    x, u, t = heat1d.ftcs(NX, 0.6, ALPHA, T_END)
    assert np.max(np.abs(u)) > 1e6  # true solution is < 1 for all t


def test_unstable_growth_is_unbounded():
    # Running longer makes it worse: the error grows without bound, not saturating.
    _, u_short, _ = heat1d.ftcs(NX, 0.6, ALPHA, 0.05)
    _, u_long, _ = heat1d.ftcs(NX, 0.6, ALPHA, 0.1)
    assert np.max(np.abs(u_long)) > 1e10 * np.max(np.abs(u_short))
