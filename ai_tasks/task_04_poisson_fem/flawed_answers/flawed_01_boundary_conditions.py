"""Plausible but WRONG answer to Task 4 (planted error: boundary conditions). See ../critique.md."""

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

L, V0 = 0.5, 1.0


def solve_poisson(n):
    x = np.linspace(0, L, n + 1)
    y = np.linspace(0, L, n + 1)
    h = L / n
    X, Y = np.meshgrid(x, y, indexing="ij")
    s = 2 * np.pi**2 / L**2 * V0 * np.sin(np.pi * X / L) * np.sin(np.pi * Y / L)

    # x-direction: grounded walls, interior nodes only.
    Tx = sp.diags([-1, 2, -1], [-1, 0, 1], shape=(n - 1, n - 1))
    # y-direction: keep the edge nodes and use mirror ghost points so the stencil
    # works there too (ghost value phi_{-1} = phi_{1}).
    Ty = sp.diags([-1, 2, -1], [-1, 0, 1], shape=(n + 1, n + 1)).tolil()
    Ty[0, 1] = -2
    Ty[n, n - 1] = -2
    A = (sp.kron(Tx, sp.identity(n + 1)) + sp.kron(sp.identity(n - 1), Ty.tocsr())) / h**2

    phi = np.zeros((n + 1, n + 1))
    phi[1:-1, :] = spla.spsolve(A.tocsc(), s[1:-1, :].ravel()).reshape(n - 1, n + 1)
    return x, y, phi
