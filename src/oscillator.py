"""Damped harmonic oscillator  x'' + 2*zeta*omega0*x' + omega0^2*x = 0.

The characteristic equation s^2 + 2*zeta*omega0*s + omega0^2 = 0 has roots
    s = -omega0 * (zeta -/+ sqrt(zeta^2 - 1)),
which gives three regimes:
    0 <= zeta < 1   underdamped        complex roots   -> decaying oscillation
    zeta == 1       critically damped  repeated root   -> fastest return, no overshoot
    zeta > 1        overdamped         two real roots  -> slow non-oscillatory decay

Units are arbitrary but consistent: omega0 in rad per unit time, x in units of
length, v in length per unit time. zeta is dimensionless. Negative zeta
(energy injection) is rejected: it is not a damped oscillator.
"""

import numpy as np
from scipy.integrate import solve_ivp

from src.checks import (
    SolverFailureError,
    require_finite_array,
    require_finite_real,
    require_int_at_least,
    require_nonnegative,
    require_positive,
)
from src.integrators import integrate, rk4_step


def _validate(x0: float, v0: float, omega0: float, zeta: float) -> None:
    require_finite_real("x0", x0)
    require_finite_real("v0", v0)
    require_positive("omega0", omega0)
    require_nonnegative("zeta", zeta)


def rhs(t: float, y: np.ndarray, omega0: float, zeta: float) -> np.ndarray:
    """First-order form: y = [x, v], dy/dt = [v, -2*zeta*omega0*v - omega0^2*x]."""
    x, v = y
    return np.array([v, -2 * zeta * omega0 * v - omega0**2 * x])


def exact(t: np.ndarray, x0: float, v0: float, omega0: float, zeta: float) -> np.ndarray:
    """Closed-form x(t) for any zeta >= 0 (under-, critically or overdamped).

    Constants are fixed by x(0) = x0 and x'(0) = v0 in every branch.
    """
    _validate(x0, v0, omega0, zeta)
    t = np.asarray(t, dtype=float)
    if zeta < 1:
        # Damped frequency: the oscillation is slower than omega0.
        omega_d = omega0 * np.sqrt(1 - zeta**2)
        b = (v0 + zeta * omega0 * x0) / omega_d  # fixed by x'(0) = v0
        return np.exp(-zeta * omega0 * t) * (x0 * np.cos(omega_d * t) + b * np.sin(omega_d * t))
    if zeta == 1:
        # Repeated root -omega0 gives the (A + B t) e^{-omega0 t} form.
        return (x0 + (v0 + omega0 * x0) * t) * np.exp(-omega0 * t)
    # Overdamped: x = A e^{s1 t} + B e^{s2 t} with two distinct negative real roots.
    # Solving A + B = x0 and s1 A + s2 B = v0 gives the coefficients below.
    root = np.sqrt(zeta**2 - 1)
    s1 = -omega0 * (zeta - root)  # slow root (closer to zero): dominates at late times
    s2 = -omega0 * (zeta + root)  # fast root
    A = (v0 - s2 * x0) / (s1 - s2)
    B = (s1 * x0 - v0) / (s1 - s2)
    return A * np.exp(s1 * t) + B * np.exp(s2 * t)


def solve_scipy(t: np.ndarray, x0: float, v0: float, omega0: float, zeta: float) -> np.ndarray:
    """Solve with scipy's adaptive RK45 at tight tolerances; returns x at times t.

    t must be a strictly increasing array of finite times. Raises
    SolverFailureError if solve_ivp reports failure, rather than returning a
    partial solution.
    """
    _validate(x0, v0, omega0, zeta)
    t = np.asarray(t, dtype=float)
    require_finite_array("t", t)
    if t.ndim != 1 or t.size < 2 or np.any(np.diff(t) <= 0):
        raise ValueError("t must be a 1D, strictly increasing array with at least 2 entries")
    sol = solve_ivp(
        rhs, (t[0], t[-1]), [x0, v0], t_eval=t, args=(omega0, zeta), rtol=1e-10, atol=1e-12
    )
    if not sol.success:
        raise SolverFailureError(f"solve_ivp failed: {sol.message}")
    require_finite_array("solve_ivp solution", sol.y)
    return sol.y[0]


def solve_rk4(t_end: float, n_steps: int, x0: float, v0: float, omega0: float, zeta: float):
    """Solve with our fixed-step RK4. Returns (t, x).

    Explicit RK4 is only stable when dt * |s| is below about 2.8 for every
    root s, so very stiff (large zeta * omega0) problems need small steps.
    """
    _validate(x0, v0, omega0, zeta)
    require_positive("t_end", t_end)
    require_int_at_least("n_steps", n_steps, 1)
    dt = t_end / n_steps
    ys = integrate(rk4_step, lambda t, y: rhs(t, y, omega0, zeta), np.array([x0, v0]), dt, n_steps)
    return np.linspace(0, t_end, n_steps + 1), ys[:, 0]


def max_abs_error(x_num: np.ndarray, x_exact: np.ndarray) -> float:
    """Largest pointwise |numerical - exact| over the whole time series."""
    x_num, x_exact = np.asarray(x_num), np.asarray(x_exact)
    if x_num.shape != x_exact.shape:
        raise ValueError(f"shape mismatch: {x_num.shape} vs {x_exact.shape}")
    return float(np.max(np.abs(x_num - x_exact)))
