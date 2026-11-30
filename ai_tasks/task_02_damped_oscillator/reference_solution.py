"""Reference solution for Task 2: damped oscillator with solve_ivp."""

import numpy as np
from scipy.integrate import solve_ivp

OMEGA0 = 2 * np.pi  # rad/s
ZETA = 0.1          # dimensionless damping ratio
X0, V0 = 0.05, 0.0  # m, m/s


def rhs(t: float, y: np.ndarray) -> np.ndarray:
    """y = [x, v]. The damping force opposes velocity, hence the minus sign."""
    x, v = y
    return np.array([v, -2 * ZETA * OMEGA0 * v - OMEGA0**2 * x])


def simulate(t: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    # Tight tolerances: the default rtol=1e-3 would miss the 1e-6 m requirement.
    sol = solve_ivp(rhs, (t[0], t[-1]), [X0, V0], t_eval=t, rtol=1e-10, atol=1e-12)
    return sol.y[0], sol.y[1]


if __name__ == "__main__":
    t = np.linspace(0, 10, 11)
    print(simulate(t)[0])
