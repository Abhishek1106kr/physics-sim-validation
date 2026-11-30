# Critique — `flawed_model_answer.py` (Task 3)

**Grader result: 1 / 10 (C1 only). Fails C2, C3 and C4.**

| Quantity | Model answer | Correct |
|---|---|---|
| r = α·dt/dx² | 0.749 | ≤ 0.5 |
| max u at t = 5 s | 2.4 × 10³⁵ °C | 60.7 °C |
| max \|u − u_exact\| | 2.4 × 10³⁵ °C | < 0.5 °C required |

## The error — the time step violates the FTCS stability (CFL-type) condition

```python
# Heat diffuses slowly (alpha is small), so a moderate time step is fine.
dt = 0.03
```

The reasoning in the comment is the error. Whether FTCS is stable depends on the
**dimensionless** number r = α·dt/dx², not on α alone. A fine grid (dx = 0.02 m) makes dx²
tiny (4 × 10⁻⁴ m²), so even a small α gives

    r = 0.01 × 0.0300 / 0.0004 = 0.75  (0.749 after the adjustment to land on t = 5 s)

The stability limit is r ≤ 1/2, which means dt ≤ 0.02 s.

The rest of the code is correct: the stencil, the boundary conditions and the exact landing
on t_end. That is what makes the answer plausible. A reviewer reading the loop finds
nothing wrong, because the bug is a single number.

## Why it is wrong numerically

Von Neumann analysis: substitute a grid mode u_j^n = G^n e^{ikj·dx} into the FTCS update:

    G = 1 − 4r sin²(k·dx/2)

The shortest wave the grid can hold (a sawtooth, k·dx = π) has G = 1 − 4r. With r = 0.75,
**G = −2**: that mode flips sign and doubles every step. The initial profile has almost no
sawtooth component, but roundoff (~10⁻¹⁴) puts some there. After 167 steps,
2¹⁶⁷ × 10⁻¹⁴ ≈ 10³⁶. That matches the 2.4 × 10³⁵ °C observed.

## Why it is wrong physically

The answer reports a rod at 10³⁵ °C after starting no hotter than 92 °C, with its ends held at
0 °C and no heat source. That violates the **maximum principle** for the heat equation:
diffusion only smooths, so the maximum can never increase. It also produces large negative
temperatures in alternating cells. Either fact alone shows the answer is impossible,
without knowing the exact solution.

## How the rubric catches it

- **C2** checks the cause directly: r is computed from the returned `dt`, so an unstable
  choice fails even if the run had been too short to blow up.
- **C3** checks the physical symptom: values above the initial maximum and below the
  boundary temperature.
- **C4** checks the number against the exact Fourier solution.

Three independent criteria flag the same bug from three angles: method, physics and
accuracy. The single passing criterion (C1) correctly shows the grid setup was fine.
