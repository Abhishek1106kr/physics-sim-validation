"""Two-body problem in reduced (one-body) form.

Units are nondimensional with G*M = 1. A test mass moves in the plane around
a fixed central mass at the origin. State vector y = [x, y, vx, vy].

Analytical results used for validation:
  - specific energy      E = v^2/2 - 1/r                (conserved)
  - angular momentum     L = x*vy - y*vx                 (conserved)
  - Kepler's third law   T = 2*pi * a^(3/2)

Scope: bound (elliptical, 0 <= e < 1) orbits only. Parabolic and hyperbolic
orbits have no period and are rejected by initial_state.
"""

import numpy as np

from src.checks import require_finite_real, require_int_at_least, require_positive
from src.integrators import euler_step, integrate, integrate_verlet, rk4_step

METHODS = ("euler", "rk4", "verlet")


def acceleration(pos: np.ndarray) -> np.ndarray:
    """Gravitational acceleration -r_vec / |r|^3 (G*M = 1).

    The point-mass force is singular at r = 0 (a collision); we raise instead
    of returning inf so the failure is reported, not propagated.
    """
    r = np.linalg.norm(pos)
    if r == 0.0:
        raise ZeroDivisionError("body reached r = 0 (collision with the central mass)")
    return -pos / r**3


def rhs(t: float, y: np.ndarray) -> np.ndarray:
    """First-order form dy/dt for the Euler and RK4 integrators."""
    return np.concatenate([y[2:], acceleration(y[:2])])


def initial_state(a: float, e: float) -> np.ndarray:
    """Start at periapsis of an orbit with semi-major axis a, eccentricity e.

    Periapsis distance r_p = a(1 - e); the speed there follows from the
    vis-viva equation v^2 = 2/r - 1/a, which gives v_p = sqrt((1+e)/(a(1-e))).
    The body starts on the +x axis moving in +y (counter-clockwise orbit).
    Requires a > 0 and 0 <= e < 1 (bound orbit).
    """
    require_positive("a", a)
    require_finite_real("e", e)
    if not 0.0 <= e < 1.0:
        raise ValueError(f"eccentricity must satisfy 0 <= e < 1 for a bound orbit, got {e}")
    r_p = a * (1 - e)
    v_p = np.sqrt((1 + e) / (a * (1 - e)))
    return np.array([r_p, 0.0, 0.0, v_p])


def kepler_period(a: float) -> float:
    """Exact orbital period from Kepler's third law (G*M = 1). Requires a > 0."""
    require_positive("a", a)
    return 2 * np.pi * a**1.5


def simulate(method: str, a: float, e: float, dt: float, n_steps: int) -> np.ndarray:
    """Integrate the orbit. method is 'euler', 'rk4' or 'verlet'.

    Returns states of shape (n_steps + 1, 4) with columns [x, y, vx, vy].
    """
    if method not in METHODS:
        raise ValueError(f"unknown method {method!r}; choose one of {METHODS}")
    y0 = initial_state(a, e)
    if method == "euler":
        return integrate(euler_step, rhs, y0, dt, n_steps)
    if method == "rk4":
        return integrate(rk4_step, rhs, y0, dt, n_steps)
    # method == "verlet" (validated above)
    xs, vs = integrate_verlet(acceleration, y0[:2], y0[2:], dt, n_steps)
    return np.hstack([xs, vs])


def energy(states: np.ndarray) -> np.ndarray:
    """Specific mechanical energy E = v^2/2 - 1/r for every row of states."""
    r = np.linalg.norm(states[:, :2], axis=1)
    v2 = np.sum(states[:, 2:] ** 2, axis=1)
    return 0.5 * v2 - 1.0 / r


def angular_momentum(states: np.ndarray) -> np.ndarray:
    """Specific angular momentum L_z = x*vy - y*vx for every row."""
    return states[:, 0] * states[:, 3] - states[:, 1] * states[:, 2]


def relative_drift(q: np.ndarray) -> float:
    """Largest relative deviation of a conserved quantity from its initial value.

    Undefined when q[0] == 0 (e.g. L for a radial orbit), so that case raises.
    """
    if q[0] == 0:
        raise ValueError("relative drift is undefined when the initial value is 0")
    return float(np.max(np.abs((q - q[0]) / q[0])))


def measure_period(states: np.ndarray, dt: float) -> float:
    """Measure the orbital period from the trajectory.

    The orbit starts on the +x axis (y = 0) moving into y > 0. One full
    revolution is complete when y next crosses zero going from negative to
    positive. Linear interpolation between the two samples around the
    crossing makes the estimate much finer than dt.
    """
    y = states[:, 1]
    for k in range(1, len(y) - 1):
        if y[k] < 0 <= y[k + 1]:
            frac = -y[k] / (y[k + 1] - y[k])
            return (k + frac) * dt
    raise ValueError("trajectory does not complete one orbit")


def endpoint_error(method: str, a: float, e: float, n_steps: int) -> float:
    """Position error after exactly one period, used for convergence studies.

    After one exact period the body must be back at its starting point, so
    |r(T) - r(0)| is a clean measure of global error with no reference
    solution needed. dt is chosen so that n_steps * dt = T exactly.
    """
    require_int_at_least("n_steps", n_steps, 1)
    dt = kepler_period(a) / n_steps
    states = simulate(method, a, e, dt, n_steps)
    return float(np.linalg.norm(states[-1, :2] - states[0, :2]))


def convergence_slope(dts: np.ndarray, errors: np.ndarray) -> float:
    """Slope of a straight-line fit to log(error) vs log(dt) = order of accuracy.

    Thin wrapper kept for backwards compatibility; see
    src.verification.observed_order for the general version.
    """
    from src.verification import observed_order

    return observed_order(dts, errors).fitted
