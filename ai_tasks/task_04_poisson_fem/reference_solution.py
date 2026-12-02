"""Reference solution for Task 4: 5-point finite differences, sparse direct solve, SI units."""

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

L = 0.5    # m, side of the square
V0 = 1.0   # V, amplitude of the potential


def source(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """s = -laplacian(phi) in V/m^2."""
    return 2 * np.pi**2 / L**2 * V0 * np.sin(np.pi * x / L) * np.sin(np.pi * y / L)


def solve_poisson(n: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    x = np.linspace(0.0, L, n + 1)  # m
    y = np.linspace(0.0, L, n + 1)  # m
    h = x[1] - x[0]                  # m, same spacing in x and y

    # Unknowns are the (n-1)^2 interior nodes; grounded boundary nodes are 0 V
    # and drop out of the stencil. A = (T kron I + I kron T) / h^2 has units 1/m^2.
    m = n - 1
    T = sp.diags([-np.ones(m - 1), 2 * np.ones(m), -np.ones(m - 1)], [-1, 0, 1])
    eye = sp.identity(m)
    A = ((sp.kron(T, eye) + sp.kron(eye, T)) / h**2).tocsc()

    X, Y = np.meshgrid(x[1:-1], y[1:-1], indexing="ij")
    phi_interior = spla.spsolve(A, source(X, Y).ravel())  # (1/m^2)^-1 * V/m^2 = V

    phi = np.zeros((n + 1, n + 1))
    phi[1:-1, 1:-1] = phi_interior.reshape(m, m)
    return x, y, phi


if __name__ == "__main__":
    x, y, phi = solve_poisson(32)
    print(f"max phi = {phi.max():.6f} V (exact peak 1 V)")
