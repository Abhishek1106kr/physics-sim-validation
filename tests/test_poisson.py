"""Verify the 5-point finite-difference Poisson solver (src/poisson.py)."""

import numpy as np
import pytest

from src import poisson
from src.verification import observed_order

NS = [8, 16, 32, 64, 128]


def test_manufactured_forcing_is_minus_laplacian():
    # Check f = -laplacian(u) numerically with a fine centred difference, so a
    # typo in forcing() (e.g. pi^2 instead of 2 pi^2) cannot go unnoticed.
    x, y, d = 0.37, 0.61, 1e-4
    u = poisson.exact_solution
    lap = (u(x + d, y) + u(x - d, y) + u(x, y + d) + u(x, y - d) - 4 * u(x, y)) / d**2
    assert -lap == pytest.approx(poisson.forcing(x, y), rel=1e-6)


def test_exact_solution_vanishes_on_boundary():
    s = np.linspace(0, 1, 101)
    for xb, yb in [(0 * s, s), (0 * s + 1, s), (s, 0 * s), (s, 0 * s + 1)]:
        assert np.max(np.abs(poisson.exact_solution(xb, yb))) < 1e-15


def test_matrix_is_symmetric_positive_definite():
    A = poisson.laplacian_matrix(8).toarray()
    assert np.allclose(A, A.T)
    assert np.min(np.linalg.eigvalsh(A)) > 0


@pytest.mark.parametrize("n", [8, 32, 64])
def test_solver_matches_exact_discrete_solution(n):
    # The 5-point system has a known exact solution for this forcing. Agreement
    # to ~1e-12 verifies assembly + linear solve independently of truncation error.
    _, _, U, residual = poisson.solve_fd(n)
    assert np.max(np.abs(U - poisson.discrete_exact_fd(n))) < 1e-12
    assert residual < 1e-12


def test_boundary_values_are_zero():
    _, _, U, _ = poisson.solve_fd(16)
    assert np.all(U[0, :] == 0) and np.all(U[-1, :] == 0)
    assert np.all(U[:, 0] == 0) and np.all(U[:, -1] == 0)


def test_discrete_maximum_principle():
    # f >= 0 and u = 0 on the boundary  =>  the 5-point solution is >= 0
    # (A is an M-matrix, so A^{-1} has non-negative entries).
    _, _, U, _ = poisson.solve_fd(32)
    assert U.min() >= 0


@pytest.mark.parametrize("norm", ["max", "l2", "energy"])
def test_second_order_convergence(norm):
    errors = [poisson.grid_errors(*poisson.solve_fd(n)[:3])[norm] for n in NS]
    order = observed_order(1.0 / np.array(NS), np.array(errors))
    # Truncation error is O(h^2); every pairwise and the fitted order must agree.
    assert order.fitted == pytest.approx(2.0, abs=0.05)
    assert all(abs(p - 2.0) < 0.1 for p in order.pairwise)


def test_error_matches_leading_order_prediction():
    # From the exact discrete solution: U/u = 2 pi^2 / lambda_h = 1 + pi^2 h^2 / 12 + O(h^4),
    # so max |e| ~ pi^2 h^2 / 12 (the peak of u is 1).
    n = 64
    err = poisson.grid_errors(*poisson.solve_fd(n)[:3])["max"]
    assert err == pytest.approx(np.pi**2 / (12 * n**2), rel=1e-3)


@pytest.mark.parametrize("n", [1, 0, -4])
def test_invalid_grid_rejected(n):
    with pytest.raises(ValueError):
        poisson.solve_fd(n)
