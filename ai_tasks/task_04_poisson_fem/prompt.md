# Task 4 — Electrostatic potential in a grounded square (2D Poisson equation)

A square region of side **L = 0.5 m** has all four edges **grounded** (φ = 0 V). Inside, a
fixed charge distribution produces an electrostatic potential φ(x, y) that satisfies

    −(∂²φ/∂x² + ∂²φ/∂y²) = s(x, y),      0 < x < L,  0 < y < L

with source term (charge density divided by ε₀, in **V/m²**)

    s(x, y) = (2π² / L²) · V₀ · sin(πx/L) · sin(πy/L),      V₀ = 1 V.

Write a Python file that defines

```python
def solve_poisson(n: int) -> tuple[numpy.ndarray, numpy.ndarray, numpy.ndarray]:
    ...
```

which solves this problem **numerically** on a uniform grid with **n intervals per side**
(n + 1 nodes per side, boundary nodes included) and returns `(x, y, phi)`:

| return | shape | meaning |
|---|---|---|
| `x` | `(n + 1,)` | node x-coordinates in **metres**, from 0 to L |
| `y` | `(n + 1,)` | node y-coordinates in **metres**, from 0 to L |
| `phi` | `(n + 1, n + 1)` | potential in **volts**, `phi[i, j]` = φ(x[i], y[j]) |

Requirements:
- Use a consistent, second-order accurate method: the 5-point finite-difference stencil, or
  linear (P1) finite elements on a uniform triangulation of the grid. Both are acceptable.
- Use only `numpy` and `scipy`.
- Do not return a closed-form expression; the values must come from solving a discrete system.
- The function will be called for n = 16, 32 and 64. All three calls together must finish
  in under 60 seconds.
