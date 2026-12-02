# Rubric — Task 1 (orbital period)

Ground truth is computed **analytically** in `grader.py`, never from candidate code:

- Vis-viva: 1/a = 2/r₀ − v₀²/GM → **a = 7.990252 × 10⁶ m**
- Kepler's third law: T = 2π √(a³/GM) → **T = 7108.07 s**
- Energy is exactly conserved by the true dynamics, so any drift is numerical error.

| # | Criterion | Pass condition | Points |
|---|---|---|---|
| C1 | Interface | `simulate_orbit()` returns a dict with exactly the keys `period_s`, `semi_major_axis_m`, `energy_drift` | 1 |
| C2 | Period | \|T − 7108.07\| / 7108.07 < **1 × 10⁻³** | 3 |
| C3 | Units / scale | \|a − 7.990252 × 10⁶\| / 7.990252 × 10⁶ < **1 × 10⁻³** (value must be in metres) | 3 |
| C4 | Integrator quality | reported `energy_drift` < **1 × 10⁻⁶** | 3 |

**Total: 10 points.** Pass = 10/10. Each criterion is all-or-nothing; there is no credit
inside a criterion.

Partial-credit rules (fixed before grading):
- If C1 fails, the grader cannot read the other values: score 0.
- C2–C4 are scored independently. For example, a correct integrator that reports `a` in km
  scores 7/10.
- A solution that computes T from Kepler's law instead of the simulation violates the prompt:
  C2 is scored 0 even if the number is right (checked by human review; the automated grader
  only checks the number).
- Runtime over 10 s: score 0. The grader runs the candidate in a separate process
  (`../sandbox.py`) and kills it after 10 s of wall-clock time; every criterion is then
  reported as ERROR.

Why these tolerances: RK4 at dt = 1 s reaches 1.7 × 10⁻¹⁴ energy drift and 1.5 × 10⁻¹² relative
period error (measured),
so 10⁻⁶ and 10⁻³ leave a wide margin for any reasonable correct method (RK4, Verlet,
adaptive) while still rejecting forward Euler at any step size that runs in time.
