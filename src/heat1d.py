"""1D heat equation  u_t = alpha * u_xx  on x in [0, 1].

Boundary conditions: u(0, t) = u(1, t) = 0 (Dirichlet).
Initial condition:   u(x, 0) = sin(pi x)  [+ optional high-frequency perturbation]
Exact solution:      u(x, t) = exp(-alpha pi^2 t) sin(pi x).

Scheme: FTCS (forward in time, centred in space)
    u_i^{n+1} = u_i^n + r (u_{i+1}^n - 2 u_i^n + u_{i-1}^n),   r = alpha dt / dx^2.

Stability (von Neumann / discrete eigenmodes). With N = nx - 1 intervals and
Dirichlet ends, the grid functions sin(m pi x_i), m = 1 .. N-1, are exact
eigenvectors of the FTCS update. Each is multiplied every step by
    G_m = 1 - 4 r sin^2(m pi / (2N)).
The highest mode (m = N-1, an almost-sawtooth) has sin^2 close to 1, so
|G| <= 1 for all m requires r <= 1/2 (in the limit of a fine grid).

Instead of relying on roundoff to seed the unstable mode (which makes the
blow-up time machine-dependent), the tests add a known amplitude `eps` of
mode m = N-1. Its amplitude after n steps is then exactly eps * G^n, which
can be checked to many digits.
"""

import numpy as np

from src.checks import (
    require_finite_real,
    require_int_at_least,
    require_nonnegative,
    require_positive,
    require_finite_array,
)


def exact(x: np.ndarray, t: float, alpha: float) -> np.ndarray:
    """Exact continuum solution for the sin(pi x) initial condition."""
    require_nonnegative("t", t)
    require_positive("alpha", alpha)
    return np.exp(-alpha * np.pi**2 * t) * np.sin(np.pi * x)


def amplification_factor(r: float, m: int, nx: int) -> float:
    """FTCS growth factor per step of the discrete mode sin(m pi x) on nx points."""
    require_int_at_least("nx", nx, 3)
    require_int_at_least("m", m, 1)
    n_int = nx - 1
    if m > n_int - 1:
        raise ValueError(f"mode m must be in 1..{n_int - 1} for nx = {nx}, got {m}")
    return float(1 - 4 * r * np.sin(m * np.pi / (2 * n_int)) ** 2)


def mode_amplitude(u: np.ndarray, m: int) -> float:
    """Coefficient of sin(m pi x_i) in a grid function u on a uniform [0, 1] grid.

    Uses discrete orthogonality: sum_{i=1}^{N-1} sin(m pi i/N) sin(k pi i/N) = (N/2) delta_mk,
    so the projection is exact (up to roundoff), not an approximation.
    """
    n_int = len(u) - 1
    i = np.arange(1, n_int)
    return float(2.0 / n_int * np.sum(u[1:-1] * np.sin(m * np.pi * i / n_int)))


def ftcs(nx: int, r: float, alpha: float, t_end: float, perturbation: float = 0.0):
    """Run FTCS with nx grid points (including both boundaries) at stability number r.

    dt is derived from r so the caller controls stability directly; r > 1/2
    is allowed on purpose, for instability experiments.
    `perturbation` is the amplitude eps of the highest grid mode
    sin((nx-2) pi x) added to the initial condition (0 = clean sine).
    The number of steps is rounded, so the actual final time t is returned too.

    Returns (x, u, t). Raises NonFiniteResultError if u overflows.
    """
    require_int_at_least("nx", nx, 3)
    require_positive("r", r)
    require_positive("alpha", alpha)
    require_nonnegative("t_end", t_end)
    require_finite_real("perturbation", perturbation)

    x = np.linspace(0.0, 1.0, nx)
    dx = x[1] - x[0]
    dt = r * dx**2 / alpha
    n_steps = int(round(t_end / dt))

    u = np.sin(np.pi * x) + perturbation * np.sin((nx - 2) * np.pi * x)
    u[0] = u[-1] = 0.0  # sin(k pi) is ~1e-16, not exactly zero
    for _ in range(n_steps):
        # Update interior points only; boundaries stay at zero.
        u[1:-1] = u[1:-1] + r * (u[2:] - 2 * u[1:-1] + u[:-2])
    require_finite_array("FTCS solution", u)
    return x, u, n_steps * dt
