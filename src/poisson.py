"""2D Poisson benchmark on the unit square: manufactured solution + finite differences.

Problem
    -(u_xx + u_yy) = f   on  Omega = (0, 1) x (0, 1)
                 u = 0   on  the boundary (homogeneous Dirichlet)

Manufactured solution (chosen first; f is derived from it)
    u(x, y) = sin(pi x) sin(pi y)
    u_xx = u_yy = -pi^2 u   =>   f(x, y) = 2 pi^2 sin(pi x) sin(pi y)
u vanishes on all four edges, so the boundary condition holds exactly.

Finite-difference discretisation (5-point stencil, uniform grid, h = 1/n)
    (4 U_ij - U_{i-1,j} - U_{i+1,j} - U_{i,j-1} - U_{i,j+1}) / h^2 = f_ij
for the (n-1)^2 interior nodes. Boundary values are 0, so they drop out.
Truncation error: tau = -(h^2/12)(u_xxxx + u_yyyy) + O(h^4)  -> second order.

For this particular u the discrete problem can be solved exactly:
sin(pi x_i) sin(pi y_j) is an eigenvector of the 5-point operator with
eigenvalue lambda_h = (8 / h^2) sin^2(pi h / 2), so
    U_ij = (2 pi^2 / lambda_h) u(x_i, y_j).
That gives an independent check of the linear-algebra part of the solver
(see tests/test_poisson.py), separate from the discretisation error.

All quantities are dimensionless.
"""

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

from src.checks import require_finite_array, require_int_at_least


def exact_solution(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """u(x, y) = sin(pi x) sin(pi y). Broadcasts over x and y."""
    return np.sin(np.pi * x) * np.sin(np.pi * y)


def forcing(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """f = -laplacian(u) = 2 pi^2 sin(pi x) sin(pi y)."""
    return 2 * np.pi**2 * np.sin(np.pi * x) * np.sin(np.pi * y)


def laplacian_matrix(n: int) -> sp.csr_matrix:
    """Sparse 5-point matrix for -laplacian on the (n-1)^2 interior nodes, h = 1/n.

    Built as a Kronecker sum: A = (I kron T + T kron I) / h^2, where
    T = tridiag(-1, 2, -1) is the 1D second-difference matrix. Unknowns are
    ordered with the y-index fastest: k = (i-1)*(n-1) + (j-1).
    A is symmetric positive definite, so the system has a unique solution.
    """
    require_int_at_least("n", n, 2)
    m = n - 1
    h = 1.0 / n
    T = sp.diags([-np.ones(m - 1), 2 * np.ones(m), -np.ones(m - 1)], [-1, 0, 1])
    eye = sp.identity(m)
    return ((sp.kron(T, eye) + sp.kron(eye, T)) / h**2).tocsr()


def solve_fd(n: int):
    """Solve the benchmark with the 5-point scheme on an (n+1) x (n+1) grid.

    Returns (x, y, U, residual) where U[i, j] approximates u(x[i], y[j])
    (boundary rows/columns included, all zero) and residual is the relative
    linear-algebra residual ||A U_int - F|| / ||F||, which should be at
    roundoff level for a direct solver.
    Raises NonFiniteResultError if the solve produces NaN/inf.
    """
    require_int_at_least("n", n, 2)
    x = np.linspace(0.0, 1.0, n + 1)
    y = np.linspace(0.0, 1.0, n + 1)
    X, Y = np.meshgrid(x[1:-1], y[1:-1], indexing="ij")
    A = laplacian_matrix(n)
    F = forcing(X, Y).ravel()

    # Sparse direct solve (SuperLU). For (n-1)^2 ~ 10^4-10^5 unknowns this is fast
    # and leaves no iteration-tolerance error to separate from discretisation error.
    U_int = spla.spsolve(A.tocsc(), F)
    require_finite_array("FD solution", U_int)
    residual = float(np.linalg.norm(A @ U_int - F) / np.linalg.norm(F))

    U = np.zeros((n + 1, n + 1))
    U[1:-1, 1:-1] = U_int.reshape(n - 1, n - 1)
    return x, y, U, residual


def discrete_exact_fd(n: int) -> np.ndarray:
    """The exact solution of the *discrete* 5-point system (see module docstring)."""
    h = 1.0 / n
    lam_h = 8.0 / h**2 * np.sin(np.pi * h / 2) ** 2
    x = np.linspace(0.0, 1.0, n + 1)
    X, Y = np.meshgrid(x, x, indexing="ij")
    return (2 * np.pi**2 / lam_h) * exact_solution(X, Y)


def grid_errors(x: np.ndarray, y: np.ndarray, U: np.ndarray) -> dict[str, float]:
    """Error norms of a nodal grid solution against the exact solution.

    e_ij = U_ij - u(x_i, y_j), on a uniform grid with spacing h.
      max     = max |e_ij|                                         (nodal max norm)
      l2      = sqrt( h^2 * sum e_ij^2 )                            (approximates ||e||_L2)
      energy  = sqrt( sum over grid edges of (difference of e)^2 )  (approximates |e|_H1)
    The energy norm uses |e|_H1^2 = int |grad e|^2 ~ sum_edges h^2 (de/h)^2 = sum_edges (de)^2.
    These are *grid* norms: they measure error at the nodes only and do not
    include interpolation error between nodes.
    """
    h = x[1] - x[0]
    X, Y = np.meshgrid(x, y, indexing="ij")
    e = U - exact_solution(X, Y)
    dex = np.diff(e, axis=0)  # differences along x-edges
    dey = np.diff(e, axis=1)  # differences along y-edges
    return {
        "max": float(np.max(np.abs(e))),
        "l2": float(np.sqrt(h**2 * np.sum(e**2))),
        "energy": float(np.sqrt(np.sum(dex**2) + np.sum(dey**2))),
    }
