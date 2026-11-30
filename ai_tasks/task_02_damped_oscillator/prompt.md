# Task 2 — Damped mass-spring oscillator

A mass on a spring obeys

    x'' + 2 ζ ω₀ x' + ω₀² x = 0

with natural angular frequency **ω₀ = 2π rad/s**, damping ratio **ζ = 0.1**, initial
displacement **x(0) = 0.05 m** and initial velocity **x'(0) = 0 m/s**.

Write a Python file that defines

```python
def simulate(t: numpy.ndarray) -> tuple[numpy.ndarray, numpy.ndarray]:
    ...
```

which takes an increasing array of times `t` (seconds, starting at 0, ending at most at 20 s)
and returns `(x, v)`: displacement in metres and velocity in m/s at exactly those times,
obtained by **numerically integrating** the ODE with `scipy.integrate.solve_ivp`.

Requirements:
- Absolute error in `x` must be below 1 × 10⁻⁶ m at every requested time.
- Do not return the closed-form solution; the result must come from `solve_ivp`.
