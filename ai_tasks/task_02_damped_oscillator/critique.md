# Critique — `flawed_model_answer.py` (Task 2)

**Grader result: 1 / 10 (C1 only). Fails C2 and C3.**

| Quantity | Model answer | Correct |
|---|---|---|
| max \|x\| over 20 s | 12 435 m | 0.05 m (the initial value) |
| E(20 s) / E(0) | 9.1 × 10¹⁰ | 1.1 × 10⁻¹¹ |
| max \|x − x_exact\| | 1.2 × 10⁴ m | < 10⁻⁶ m required |

## The error — sign of the damping term

```python
# Rewrite as a first-order system: x' = v, v' = -omega0^2 x + 2 zeta omega0 v
return [v, -omega0**2 * x + 2 * zeta * omega0 * v]
```

Moving `2ζω₀x'` from the left-hand side of x'' + 2ζω₀x' + ω₀²x = 0 to the right-hand side
must flip its sign: x'' = −ω₀²x **−** 2ζω₀x'. The model flipped the sign of the spring term
but not the damping term. The comment repeats the same mistake, so the error looks
deliberate and is easy to miss in review.

The code is otherwise good: tight solver tolerances, the right initial conditions,
`t_eval` used correctly. The solver accurately solves the **wrong equation**.

## Why it is wrong physically

With +2ζω₀v the "damping" force pushes in the direction of motion. It is negative damping,
which puts energy in:

    dE/dt = +2ζω₀ v² ≥ 0

The amplitude then grows like e^{+ζω₀t} = e^{0.628 t}. Over 20 s that is a factor of
e^{12.6} ≈ 2.9 × 10⁵, taking 5 cm to 12 km. A passive mass-spring-damper has no energy
source, so this violates energy conservation outright. The prompt calls the system
"damped", which also rules it out.

Quick checks a model should apply to its own output:
- Does |x| stay ≤ x₀ for a released, damped oscillator? (No: it reaches 12 km.)
- Is the envelope decaying? The ratio of successive peaks should be
  e^{−2πζ/√(1−ζ²)} ≈ 0.53. Here it is ≈ 1.88, which is the reciprocal.

## How the rubric catches it

- **C2 (physics)** checks for any increase in E between samples. This catches the error
  without needing the exact solution. It would flag *any* sign error in the damping, for
  any parameter values.
- **C3 (accuracy)** compares against the closed form. The error is 10¹⁰ × over tolerance.
- C1 passes, correctly: the interface is fine. The score shows the bug is in the physics,
  not the plumbing.
