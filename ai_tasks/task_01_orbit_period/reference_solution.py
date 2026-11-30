"""Reference solution for Task 1: Earth satellite period, everything in SI units."""

import numpy as np

GM = 3.986004418e14  # m^3/s^2, Earth's gravitational parameter
R0 = 7000e3          # m   (7000 km converted to metres)
V0 = 8.0e3           # m/s (8.0 km/s converted to metres per second)
T_END = 10_000.0     # s
DT = 1.0             # s; ~7100 steps per orbit is plenty for 4th-order RK4


def rhs(y: np.ndarray) -> np.ndarray:
    """y = [x, y, vx, vy] in m and m/s; returns dy/dt under point-mass gravity."""
    r = np.hypot(y[0], y[1])
    return np.array([y[2], y[3], -GM * y[0] / r**3, -GM * y[1] / r**3])


def rk4_step(y: np.ndarray, dt: float) -> np.ndarray:
    k1 = rhs(y)
    k2 = rhs(y + dt / 2 * k1)
    k3 = rhs(y + dt / 2 * k2)
    k4 = rhs(y + dt * k3)
    return y + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)


def simulate_orbit() -> dict:
    n_steps = int(round(T_END / DT))
    ys = np.empty((n_steps + 1, 4))
    # Periapsis on the +x axis; velocity perpendicular to the radius, in +y.
    ys[0] = [R0, 0.0, 0.0, V0]
    for k in range(n_steps):
        ys[k + 1] = rk4_step(ys[k], DT)

    # Period: the first time y crosses zero from below = one full revolution.
    # Linear interpolation between samples gives sub-step accuracy.
    y = ys[:, 1]
    period = None
    for k in range(1, n_steps):
        if y[k] < 0 <= y[k + 1]:
            period = (k + (-y[k]) / (y[k + 1] - y[k])) * DT
            break

    r = np.hypot(ys[:, 0], ys[:, 1])
    energy = 0.5 * (ys[:, 2] ** 2 + ys[:, 3] ** 2) - GM / r  # J/kg
    return {
        "period_s": period,
        "semi_major_axis_m": (r.min() + r.max()) / 2,
        "energy_drift": float(np.max(np.abs(energy - energy[0]) / abs(energy[0]))),
    }


if __name__ == "__main__":
    print(simulate_orbit())
