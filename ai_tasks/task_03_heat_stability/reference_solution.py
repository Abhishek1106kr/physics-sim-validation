"""Reference solution for Task 3: FTCS for the heat equation, with a stable time step."""

import math

import numpy as np

ALPHA = 0.01  # m^2/s
NX = 51
T_END = 5.0   # s


def solve_heat() -> tuple[np.ndarray, np.ndarray, float]:
    x = np.linspace(0.0, 1.0, NX)
    dx = x[1] - x[0]  # 0.02 m

    # FTCS is stable only if r = alpha dt / dx^2 <= 1/2 (von Neumann analysis).
    # Aim for r = 0.4 to stay safely inside the limit, then shrink dt slightly
    # so that a whole number of steps lands exactly on T_END.
    dt_max = 0.4 * dx**2 / ALPHA
    n_steps = math.ceil(T_END / dt_max)
    dt = T_END / n_steps
    r = ALPHA * dt / dx**2

    u = 100 * np.sin(np.pi * x) + 30 * np.sin(3 * np.pi * x)
    u[0] = u[-1] = 0.0  # Dirichlet ends (sin(pi) is ~1e-14, not exactly 0)
    for _ in range(n_steps):
        u[1:-1] = u[1:-1] + r * (u[2:] - 2 * u[1:-1] + u[:-2])
    return x, u, dt


if __name__ == "__main__":
    x, u, dt = solve_heat()
    print(f"dt = {dt:.5f} s, max u = {u.max():.3f} C")
