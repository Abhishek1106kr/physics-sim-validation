# Task 3 — Cooling of a rod (explicit finite differences)

A thin rod of length **L = 1 m** has thermal diffusivity **α = 0.01 m²/s**. Both ends are
held at **0 °C** for all time. The initial temperature is

    u(x, 0) = 100 sin(πx) + 30 sin(3πx)   °C,   0 ≤ x ≤ 1 m

The temperature obeys the heat equation u_t = α u_xx.

Write a Python file that defines

```python
def solve_heat() -> tuple[numpy.ndarray, numpy.ndarray, float]:
    ...
```

which solves this problem with the **explicit FTCS scheme** (forward Euler in time, central
difference in space) on **51 equally spaced grid points** (including both ends), up to
**t = 5 s exactly**. Return `(x, u, dt)`:

- `x`: the 51 grid positions in metres
- `u`: the temperature in °C at t = 5 s at those positions
- `dt`: the time step you used, in seconds

You choose `dt`. Use only `numpy`.
