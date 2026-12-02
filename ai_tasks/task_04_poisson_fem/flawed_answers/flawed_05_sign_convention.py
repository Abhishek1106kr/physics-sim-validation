"""Plausible but WRONG answer to Task 4 (planted error: sign convention). See ../critique.md."""

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

L, V0 = 0.5, 1.0


def solve_poisson(n):
    x = np.linspace(0, L, n + 1)
    y = np.linspace(0, L, n + 1)
    h = L / n
    m = n - 1
    X, Y = np.meshgrid(x[1:-1], y[1:-1], indexing="ij")
    s = 2 * np.pi**2 / L**2 * V0 * np.sin(np.pi * X / L) * np.sin(np.pi * Y / L)

    # Poisson's equation: laplacian(phi) = s. Standard 5-point Laplacian:
    # (phi_E + phi_W + phi_N + phi_S - 4 phi_C) / h^2.
    T = sp.diags([1, -2, 1], [-1, 0, 1], shape=(m, m))
    lap = (sp.kron(T, sp.identity(m)) + sp.kron(sp.identity(m), T)) / h**2
    phi = np.zeros((n + 1, n + 1))
    phi[1:-1, 1:-1] = spla.spsolve(lap.tocsc(), s.ravel()).reshape(m, m)
    return x, y, phi
