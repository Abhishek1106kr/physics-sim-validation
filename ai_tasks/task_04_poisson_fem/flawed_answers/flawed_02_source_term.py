"""Plausible but WRONG answer to Task 4 (planted error: source term). See ../critique.md."""

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

L, V0 = 0.5, 1.0


def solve_poisson(n):
    x = np.linspace(0, L, n + 1)
    y = np.linspace(0, L, n + 1)
    h = L / n
    m = n - 1

    # d^2/dx^2 of sin(pi x / L) gives -(pi/L)^2, so the source is
    # s = (pi^2 / L^2) V0 sin(pi x/L) sin(pi y/L).
    X, Y = np.meshgrid(x[1:-1], y[1:-1], indexing="ij")
    s = np.pi**2 / L**2 * V0 * np.sin(np.pi * X / L) * np.sin(np.pi * Y / L)

    T = sp.diags([-1, 2, -1], [-1, 0, 1], shape=(m, m))
    A = (sp.kron(T, sp.identity(m)) + sp.kron(sp.identity(m), T)) / h**2
    phi = np.zeros((n + 1, n + 1))
    phi[1:-1, 1:-1] = spla.spsolve(A.tocsc(), s.ravel()).reshape(m, m)
    return x, y, phi
