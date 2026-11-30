"""Generic fixed-step ODE integrators.

All integrators solve a first-order system dy/dt = f(t, y), except velocity
Verlet, which needs the second-order form x'' = a(x) (positions and
velocities kept separately).
"""

from typing import Callable

import numpy as np

# f(t, y) -> dy/dt
Rhs = Callable[[float, np.ndarray], np.ndarray]
# a(x) -> acceleration
Accel = Callable[[np.ndarray], np.ndarray]


def euler_step(f: Rhs, t: float, y: np.ndarray, dt: float) -> np.ndarray:
    """One forward-Euler step. Global error is O(dt) (first order)."""
    return y + dt * f(t, y)


def rk4_step(f: Rhs, t: float, y: np.ndarray, dt: float) -> np.ndarray:
    """One classical Runge-Kutta step. Global error is O(dt^4)."""
    k1 = f(t, y)
    k2 = f(t + dt / 2, y + dt / 2 * k1)
    k3 = f(t + dt / 2, y + dt / 2 * k2)
    k4 = f(t + dt, y + dt * k3)
    return y + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)


def integrate(step, f: Rhs, y0: np.ndarray, dt: float, n_steps: int) -> np.ndarray:
    """Apply `step` (euler_step or rk4_step) n_steps times.

    Returns an array of shape (n_steps + 1, len(y0)); row k is y at t = k*dt.
    """
    ys = np.empty((n_steps + 1, len(y0)))
    ys[0] = y0
    for k in range(n_steps):
        ys[k + 1] = step(f, k * dt, ys[k], dt)
    return ys


def integrate_verlet(
    accel: Accel, x0: np.ndarray, v0: np.ndarray, dt: float, n_steps: int
) -> tuple[np.ndarray, np.ndarray]:
    """Velocity Verlet for x'' = a(x). Global error is O(dt^2).

    Verlet is symplectic: it does not conserve energy exactly, but the energy
    error stays bounded and oscillates instead of drifting, which is why it is
    the standard choice for long orbital and molecular-dynamics runs.

    Returns (xs, vs), each of shape (n_steps + 1, len(x0)).
    """
    xs = np.empty((n_steps + 1, len(x0)))
    vs = np.empty((n_steps + 1, len(v0)))
    xs[0], vs[0] = x0, v0
    a = accel(x0)
    for k in range(n_steps):
        v_half = vs[k] + dt / 2 * a
        xs[k + 1] = xs[k] + dt * v_half
        a = accel(xs[k + 1])  # one force evaluation per step, reused next step
        vs[k + 1] = v_half + dt / 2 * a
    return xs, vs
