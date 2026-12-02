"""Second reference for Task 4: linear (P1) finite elements, assembled by hand with numpy/scipy.

This file shows that the grader is method-agnostic: a correct FEM answer must
score 10/10 just like the finite-difference reference.

Mesh: each grid square is split into two right triangles along the diagonal
from (i, j) to (i+1, j+1). Weak form: find phi_h with phi_h = 0 on the boundary
such that  int grad(phi_h) . grad(v) = int s v  for every P1 hat function v
that vanishes on the boundary.
"""

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

L = 0.5    # m
V0 = 1.0   # V


def source(x, y):
    return 2 * np.pi**2 / L**2 * V0 * np.sin(np.pi * x / L) * np.sin(np.pi * y / L)


def solve_poisson(n: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    x = np.linspace(0.0, L, n + 1)
    y = np.linspace(0.0, L, n + 1)
    X, Y = np.meshgrid(x, y, indexing="ij")
    pts = np.column_stack([X.ravel(), Y.ravel()])  # node k = i*(n+1) + j
    node = np.arange((n + 1) ** 2).reshape(n + 1, n + 1)

    # Two triangles per square, both counter-clockwise.
    a, b = node[:-1, :-1].ravel(), node[1:, :-1].ravel()
    c, d = node[1:, 1:].ravel(), node[:-1, 1:].ravel()
    tris = np.vstack([np.column_stack([a, b, c]), np.column_stack([a, c, d])])

    # Element matrices. With B = [p1 - p0, p2 - p0] (2x2), the gradients of the
    # three barycentric hat functions are the columns of inv(B)^T [[-1, 1, 0], [-1, 0, 1]].
    p = pts[tris]  # (n_tri, 3, 2)
    B = np.stack([p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]], axis=2)  # columns are edge vectors
    area = 0.5 * np.abs(np.linalg.det(B))
    grads = np.linalg.inv(B).transpose(0, 2, 1) @ np.array([[-1.0, 1.0, 0.0], [-1.0, 0.0, 1.0]])
    K_loc = area[:, None, None] * grads.transpose(0, 2, 1) @ grads              # stiffness
    M_loc = area[:, None, None] / 12.0 * (np.ones((3, 3)) + np.eye(3))          # consistent mass

    rows = np.repeat(tris, 3, axis=1).ravel()
    cols = np.tile(tris, (1, 3)).ravel()
    N = len(pts)
    K = sp.csr_matrix((K_loc.ravel(), (rows, cols)), shape=(N, N))  # duplicates are summed
    M = sp.csr_matrix((M_loc.ravel(), (rows, cols)), shape=(N, N))

    # Load vector b = int s v  ~  M s_nodes (s interpolated in the P1 space).
    load = M @ source(pts[:, 0], pts[:, 1])

    # Grounded boundary: phi = 0 there, so keep only interior rows/columns.
    interior = node[1:-1, 1:-1].ravel()
    phi = np.zeros(N)
    phi[interior] = spla.spsolve(K[interior][:, interior].tocsc(), load[interior])
    return x, y, phi.reshape(n + 1, n + 1)


if __name__ == "__main__":
    x, y, phi = solve_poisson(32)
    print(f"max phi = {phi.max():.6f} V (exact peak 1 V)")
