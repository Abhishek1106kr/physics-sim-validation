# Rubric — Task 4 (2D Poisson, grounded square)

## Ground truth (computed in `grader.py`, never from candidate code)

Manufactured solution: φ(x, y) = V₀ sin(πx/L) sin(πy/L), with L = 0.5 m and V₀ = 1 V.
Then ∂²φ/∂x² = ∂²φ/∂y² = −(π/L)² φ, so −∇²φ = (2π²/L²) φ = s exactly, and φ = 0 on all four
edges. The peak potential is 1 V, at the centre.

Physical invariants that need **no** exact solution:
- **Positivity / maximum principle.** s ≥ 0 and φ = 0 on the boundary ⇒ φ ≥ 0 everywhere.
- **A-priori upper bound.** w(x) = (max s / 2)·x(L − x) satisfies −∇²w = max s ≥ s and w ≥ 0 on
  the boundary, so φ ≤ w ≤ max s · L²/8 = **π²V₀/4 ≈ 2.47 V**.
- **Symmetry.** s(x, y) = s(y, x) and the domain is symmetric ⇒ φ(x, y) = φ(y, x).

The grader calls `solve_poisson(n)` for n = 16, 32, 64 in one sandboxed process
(60 s wall-clock limit).

## Criteria

| # | Criterion | Pass condition | Points |
|---|---|---|---|
| C1 | Interface | for every n: `x`, `y` have shape (n+1,) and equal `linspace(0, 0.5, n+1)` (metres); `phi` has shape (n+1, n+1) | 1 |
| C2 | Boundary conditions | for every n: max \|φ\| over the four edges ≤ **10⁻⁹ V** | 2 |
| C3 | Accuracy | n = 32: max over nodes \|φ − φ_exact\| < **5 × 10⁻³ V** | 3 |
| C4 | Convergence | observed order p of the max nodal error (least-squares fit of log e vs log h over n = 16, 32, 64) in **[1.7, 2.3]** | 2 |
| C5 | Physical constraints | for every n: all φ finite; φ ≥ −10⁻⁹ V; φ ≤ π²/4 V + 10⁻⁹ V; max \|φ − φᵀ\| ≤ **10⁻⁸ V** | 2 |

**Total: 10 points.** Pass = 10/10. Each criterion is all-or-nothing.

## Partial-credit rules (fixed before grading)

- If the candidate times out, crashes, or C1 fails: **score 0** (the other values cannot be
  interpreted).
- C2–C5 are scored independently.
- Returning the closed form instead of solving a discrete system violates the prompt: score 0
  (**human review**). The automated grader is *not* a reliable detector of this. In
  `tests/candidates/closed_form.py` the error happens to be exactly 0, so C4 fails ("errors
  not usable"). But a formula evaluated in a different order could give ~10⁻¹⁶ noise and an
  arbitrary fitted order. Do not rely on C4 to catch it.

## Why these tolerances

Measured on correct solutions (both files in this folder score 10/10):

| method | max error, n = 32 | observed order |
|---|---|---|
| 5-point FD (`reference_solution.py`) | 8.0 × 10⁻⁴ V | 2.00 |
| P1 FEM, consistent-mass load (`reference_solution_fem.py`) | 2.4 × 10⁻³ V | 2.00 |

For FD the error matches the leading-order prediction π²h²/12 (h = 1/32 in units of L). The P1
error is a constant 3.0× larger at every n, because the consistent-mass load vector weights
the source differently. It is still second order.

- **C3 at 5 × 10⁻³ V** is 2× above the FEM error and 6× above the FD error. The smallest
  planted error is 0.5 V, 100× above the limit.
- *History:* the first draft used 2 × 10⁻³ V, set from the FD error alone. Grading the FEM
  reference showed that this rejects a method the prompt explicitly allows, so it was raised
  **before** any candidate was graded. `tests/test_ai_tasks.py` now runs both references on
  every CI build, so this cannot regress.
- **C4 window [1.7, 2.3]**: both correct methods give 2.00. Every planted error gives ≈ 0
  (the error saturates at a constant) or NaN.
- **C2/C5 slack 10⁻⁹ V** is far above roundoff (≈ 10⁻¹⁵ V here) and far below any real
  violation.
