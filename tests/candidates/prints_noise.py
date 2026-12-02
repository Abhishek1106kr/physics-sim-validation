"""Adversarial grader test: correct answer, but floods stdout/stderr.

Results travel through a file, not stdout, so the noise must not matter.
"""

import sys

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

L, V0 = 0.5, 1.0


def solve_poisson(n):
    print('{"fake": "json"}' * 1000)
    print("noise", file=sys.stderr)
    x = np.linspace(0, L, n + 1)
    h = L / n
    m = n - 1
    T = sp.diags([-1, 2, -1], [-1, 0, 1], shape=(m, m))
    A = (sp.kron(T, sp.identity(m)) + sp.kron(sp.identity(m), T)) / h**2
    X, Y = np.meshgrid(x[1:-1], x[1:-1], indexing="ij")
    s = 2 * np.pi**2 / L**2 * V0 * np.sin(np.pi * X / L) * np.sin(np.pi * Y / L)
    phi = np.zeros((n + 1, n + 1))
    phi[1:-1, 1:-1] = spla.spsolve(A.tocsc(), s.ravel()).reshape(m, m)
    return x, x.copy(), phi
