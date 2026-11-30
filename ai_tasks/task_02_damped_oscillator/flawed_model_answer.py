"""A plausible but WRONG model answer to Task 2 (planted error; see critique.md)."""

import numpy as np
from scipy.integrate import solve_ivp

omega0 = 2 * np.pi
zeta = 0.1
x0, v0 = 0.05, 0.0


def simulate(t):
    # Rewrite as a first-order system: x' = v, v' = -omega0^2 x + 2 zeta omega0 v
    def f(t, y):
        x, v = y
        return [v, -omega0**2 * x + 2 * zeta * omega0 * v]

    sol = solve_ivp(f, (t[0], t[-1]), [x0, v0], t_eval=t, rtol=1e-10, atol=1e-12)
    return sol.y[0], sol.y[1]
