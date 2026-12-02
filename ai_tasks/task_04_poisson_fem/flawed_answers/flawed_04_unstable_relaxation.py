"""Plausible but WRONG answer to Task 4 (planted error: unstable iteration). See ../critique.md."""

import numpy as np

L, V0 = 0.5, 1.0


def solve_poisson(n):
    x = np.linspace(0, L, n + 1)
    y = np.linspace(0, L, n + 1)
    h = L / n
    X, Y = np.meshgrid(x, y, indexing="ij")
    s = 2 * np.pi**2 / L**2 * V0 * np.sin(np.pi * X / L) * np.sin(np.pi * Y / L)

    # Avoid building a matrix: march the diffusion equation phi_t = lap(phi) + s
    # to steady state with explicit FTCS. FTCS is stable for r = dt/h^2 <= 1/2.
    dt = 0.5 * h**2
    phi = np.zeros((n + 1, n + 1))
    for _ in range(5000):
        lap = np.zeros_like(phi)
        lap[1:-1, 1:-1] = (
            phi[2:, 1:-1] + phi[:-2, 1:-1] + phi[1:-1, 2:] + phi[1:-1, :-2] - 4 * phi[1:-1, 1:-1]
        ) / h**2
        update = dt * (lap + s)
        update[0, :] = update[-1, :] = update[:, 0] = update[:, -1] = 0.0  # grounded edges
        phi = phi + update
        if np.max(np.abs(update)) < 1e-12:
            break
    return x, y, phi
