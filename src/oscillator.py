"""Damped harmonic oscillator  x'' + 2*zeta*omega0*x' + omega0^2*x = 0.

zeta < 1 is underdamped (decaying oscillation), zeta = 1 is critically damped
(fastest return to zero without overshoot). Units are arbitrary but
consistent: omega0 in rad per unit time, x in units of length.
"""

import numpy as np
from scipy.integrate import solve_ivp

from src.integrators import integrate, rk4_step


def rhs(t: float, y: np.ndarray, omega0: float, zeta: float) -> np.ndarray:
    """First-order form: y = [x, v], dy/dt = [v, -2*zeta*omega0*v - omega0^2*x]."""
    x, v = y
    return np.array([v, -2 * zeta * omega0 * v - omega0**2 * x])


def exact(t: np.ndarray, x0: float, v0: float, omega0: float, zeta: float) -> np.ndarray:
    """Closed-form x(t) for the underdamped (zeta < 1) or critical (zeta = 1) case."""
    if zeta < 1:
        # Damped frequency: the oscillation is slower than omega0.
        omega_d = omega0 * np.sqrt(1 - zeta**2)
        b = (v0 + zeta * omega0 * x0) / omega_d  # fixed by x'(0) = v0
        return np.exp(-zeta * omega0 * t) * (x0 * np.cos(omega_d * t) + b * np.sin(omega_d * t))
    if zeta == 1:
        # Repeated root -omega0 gives the (A + B t) e^{-omega0 t} form.
        return (x0 + (v0 + omega0 * x0) * t) * np.exp(-omega0 * t)
    raise ValueError("only zeta <= 1 is implemented")


def solve_scipy(t: np.ndarray, x0: float, v0: float, omega0: float, zeta: float) -> np.ndarray:
    """Solve with scipy's adaptive RK45 at tight tolerances; returns x at times t."""
    sol = solve_ivp(
        rhs, (t[0], t[-1]), [x0, v0], t_eval=t, args=(omega0, zeta), rtol=1e-10, atol=1e-12
    )
    return sol.y[0]


def solve_rk4(t_end: float, n_steps: int, x0: float, v0: float, omega0: float, zeta: float):
    """Solve with our fixed-step RK4. Returns (t, x)."""
    dt = t_end / n_steps
    ys = integrate(rk4_step, lambda t, y: rhs(t, y, omega0, zeta), np.array([x0, v0]), dt, n_steps)
    return np.linspace(0, t_end, n_steps + 1), ys[:, 0]


def max_abs_error(x_num: np.ndarray, x_exact: np.ndarray) -> float:
    """Largest pointwise |numerical - exact| over the whole time series."""
    return float(np.max(np.abs(x_num - x_exact)))
