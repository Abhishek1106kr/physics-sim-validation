# Rubric — Task 2 (damped oscillator)

Ground truth (closed form, underdamped, ζ < 1), written out independently in `grader.py`:

    ω_d = ω₀ √(1 − ζ²)
    x(t) = e^{−ζω₀t} [ x₀ cos(ω_d t) + (v₀ + ζω₀x₀)/ω_d · sin(ω_d t) ]

Physical invariant: the energy per unit mass, E = v²/2 + ω₀²x²/2, satisfies
dE/dt = −2ζω₀v² ≤ 0, so **E can never increase**.

The grader evaluates the candidate on 2001 equally spaced times in [0, 20] s.

| # | Criterion | Pass condition | Points |
|---|---|---|---|
| C1 | Interface | `simulate(t)` returns `(x, v)`, each with the same shape as `t` | 1 |
| C2 | Physics: dissipation | For every pair of consecutive samples, E(tₖ₊₁) − E(tₖ) < **10⁻⁹ · E(0)** | 4 |
| C3 | Accuracy | max over t of \|x − x_exact\| < **1 × 10⁻⁶ m** | 5 |

**Total: 10 points.** Pass = 10/10. Each criterion is all-or-nothing.

Partial-credit rules (fixed before grading):
- If C1 fails, score 0.
- C2 and C3 are scored independently. A physically correct model integrated with the
  default `solve_ivp` tolerances (rtol = 10⁻³) passes C2 but fails C3: **5/10**.
  That is a numerics mistake, not a physics mistake.
- Returning the closed form instead of using `solve_ivp` violates the prompt: score 0
  (human review).

Why these tolerances: `solve_ivp` (RK45) at rtol = 10⁻¹⁰ reaches ~5 × 10⁻¹¹ m, so 10⁻⁶ m is
generous. The 10⁻⁹ energy slack is far above roundoff (~10⁻¹⁶) but many orders of magnitude
below any real energy gain from a wrong equation.
