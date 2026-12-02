"""Plausible but WRONG answer to Task 4 (planted error: mixed units). See ../critique.md."""

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

L_M = 0.5          # side length, m
L_CM = 50.0        # same side length in cm: a nicer grid to work with
V0 = 1.0           # V


def solve_poisson(n):
    # Build the grid in centimetres and convert the coordinates back to metres at the end.
    x_cm = np.linspace(0, L_CM, n + 1)
    y_cm = np.linspace(0, L_CM, n + 1)
    h = x_cm[1] - x_cm[0]
    m = n - 1

    X, Y = np.meshgrid(x_cm[1:-1], y_cm[1:-1], indexing="ij")
    s = 2 * np.pi**2 / L_M**2 * V0 * np.sin(np.pi * X / L_CM) * np.sin(np.pi * Y / L_CM)  # V/m^2

    T = sp.diags([-1, 2, -1], [-1, 0, 1], shape=(m, m))
    A = (sp.kron(T, sp.identity(m)) + sp.kron(sp.identity(m), T)) / h**2
    phi = np.zeros((n + 1, n + 1))
    phi[1:-1, 1:-1] = spla.spsolve(A.tocsc(), s.ravel()).reshape(m, m)
    return x_cm / 100, y_cm / 100, phi
