"""1D heat equation  u_t = alpha * u_xx  on x in [0, 1].

Boundary conditions: u(0, t) = u(1, t) = 0 (Dirichlet).
Initial condition:   u(x, 0) = sin(pi x).
Exact solution:      u(x, t) = exp(-alpha pi^2 t) sin(pi x).

Scheme: FTCS (forward in time, centred in space)
    u_i^{n+1} = u_i^n + r (u_{i+1}^n - 2 u_i^n + u_{i-1}^n),   r = alpha dt / dx^2.
Von Neumann analysis: the highest grid mode is multiplied by (1 - 4r) each
step, so FTCS is stable only for r <= 1/2.
"""

import numpy as np


def exact(x: np.ndarray, t: float, alpha: float) -> np.ndarray:
    """Exact solution for the sin(pi x) initial condition."""
    return np.exp(-alpha * np.pi**2 * t) * np.sin(np.pi * x)


def ftcs(nx: int, r: float, alpha: float, t_end: float):
    """Run FTCS with nx grid points (including both boundaries) at stability number r.

    dt is derived from r so the caller controls stability directly.
    The number of steps is rounded, so the actual final time t is returned too.
    Returns (x, u, t).
    """
    x = np.linspace(0.0, 1.0, nx)
    dx = x[1] - x[0]
    dt = r * dx**2 / alpha
    n_steps = int(round(t_end / dt))

    u = np.sin(np.pi * x)
    u[0] = u[-1] = 0.0  # sin(pi) is ~1e-16, not exactly zero
    for _ in range(n_steps):
        # Update interior points only; boundaries stay at zero.
        u[1:-1] = u[1:-1] + r * (u[2:] - 2 * u[1:-1] + u[:-2])
    return x, u, n_steps * dt
