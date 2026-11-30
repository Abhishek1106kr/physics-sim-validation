# Task 1 — Orbital period of an Earth satellite

A satellite is at **periapsis** (closest approach to Earth's centre) at a distance of
**7000 km** from Earth's centre, moving at **8.0 km/s** perpendicular to the radius vector.

Treat Earth as a point mass with gravitational parameter
**GM = 3.986004418 × 10¹⁴ m³/s²** and ignore all other forces.

Write a Python file that defines a function

```python
def simulate_orbit() -> dict:
    ...
```

that **numerically integrates** the equations of motion for **10 000 s** and returns a
dictionary with exactly these keys, all in **SI units**:

| key | meaning |
|---|---|
| `"period_s"` | orbital period measured from the simulated trajectory, in seconds |
| `"semi_major_axis_m"` | semi-major axis measured from the trajectory, `(r_min + r_max) / 2`, in metres |
| `"energy_drift"` | max over the run of `|E(t) − E(0)| / |E(0)|`, where E is the specific mechanical energy |

Constraints:
- Use only `numpy` (no `scipy`).
- Do not compute the period from Kepler's third law; it must come from the simulated motion.
- The function must run in under 10 seconds.
