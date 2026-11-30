"""A plausible but WRONG model answer to Task 3 (planted error; see critique.md)."""

import numpy as np


def solve_heat():
    alpha = 0.01
    L = 1.0
    nx = 51
    t_end = 5.0

    x = np.linspace(0, L, nx)
    dx = L / (nx - 1)
    # Heat diffuses slowly (alpha is small), so a moderate time step is fine.
    dt = 0.03
    n_steps = round(t_end / dt)
    dt = t_end / n_steps  # land exactly on t_end

    u = 100 * np.sin(np.pi * x) + 30 * np.sin(3 * np.pi * x)
    for _ in range(n_steps):
        u_new = u.copy()
        for i in range(1, nx - 1):
            u_new[i] = u[i] + alpha * dt / dx**2 * (u[i + 1] - 2 * u[i] + u[i - 1])
        u_new[0] = 0.0
        u_new[-1] = 0.0
        u = u_new
    return x, u, dt
