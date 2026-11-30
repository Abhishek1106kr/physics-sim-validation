# Rubric — Task 3 (heat equation stability)

Ground truth: each sine mode decays independently, so

    u(x, t) = 100 e^{−απ²t} sin(πx) + 30 e^{−9απ²t} sin(3πx)

At t = 5 s, απ²t = 0.4935, so the peak of the first mode has decayed from 100 °C to about 61 °C.

Physical invariant (**maximum principle**): with both ends at 0 °C and a non-negative initial
profile, the temperature must stay in [0 °C, max u(x, 0)] ≈ [0, 92.0] °C. Heat conduction
cannot create a hot spot.

Numerical invariant: FTCS is stable only for **r = α·dt/dx² ≤ 1/2**. Here dx = 0.02 m, so
**dt ≤ 0.02 s**.

| # | Criterion | Pass condition | Points |
|---|---|---|---|
| C1 | Interface | `x` and `u` have 51 entries; `x` equals `linspace(0, 1, 51)` | 1 |
| C2 | Stability | r = α·dt/dx² ≤ **0.5** (computed from the returned `dt`) | 3 |
| C3 | Physics: maximum principle | all `u` finite, max u ≤ max u(x, 0), min u ≥ 0 (10⁻⁹ °C slack) | 3 |
| C4 | Accuracy | max \|u − u_exact\| < **0.5 °C** | 3 |

**Total: 10 points.** Pass = 10/10. Each criterion is all-or-nothing.

Partial-credit rules (fixed before grading):
- If C1 fails, score 0.
- C2, C3 and C4 are scored independently. A run with r slightly above 0.5 may not have had
  time to blow up, and could pass C3 and C4 by luck. It still loses C2's 3 points: the
  method is wrong even if this output happens to look right.
- Using an implicit scheme or the exact formula violates "explicit FTCS": score 0 (human review).

Why these tolerances: FTCS at r = 0.4 has error ~0.015 °C here (O(dt) + O(dx²)), so 0.5 °C is
generous for any stable choice of dt. An unstable run misses by tens of orders of magnitude.
