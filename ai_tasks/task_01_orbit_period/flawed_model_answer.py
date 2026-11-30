"""A plausible but WRONG model answer to Task 1 (planted errors; see critique.md).

Working in km is a perfectly reasonable choice. The mistakes are elsewhere.
"""

import numpy as np

GM = 398600.4418  # km^3/s^2 -- the correct value in km units
R0 = 7000.0       # km
V0 = 8.0          # km/s
T_END = 10_000.0  # s
DT = 1.0          # s


def simulate_orbit() -> dict:
    n_steps = int(T_END / DT)
    pos = np.array([R0, 0.0])
    vel = np.array([0.0, V0])
    xs, ys, rs, es = [pos[0]], [pos[1]], [R0], [0.5 * V0**2 - GM / R0]

    for _ in range(n_steps):
        r = np.linalg.norm(pos)
        acc = -GM * pos / r**3
        # Simple explicit update
        pos = pos + DT * vel
        vel = vel + DT * acc
        r = np.linalg.norm(pos)
        xs.append(pos[0])
        ys.append(pos[1])
        rs.append(r)
        es.append(0.5 * vel @ vel - GM / r)

    ys = np.array(ys)
    period = None
    for k in range(1, n_steps):
        if ys[k] < 0 <= ys[k + 1]:
            period = (k + (-ys[k]) / (ys[k + 1] - ys[k])) * DT
            break

    es = np.array(es)
    return {
        "period_s": period,
        "semi_major_axis_m": (min(rs) + max(rs)) / 2,
        "energy_drift": float(np.max(np.abs(es - es[0]) / abs(es[0]))),
    }


if __name__ == "__main__":
    print(simulate_orbit())
