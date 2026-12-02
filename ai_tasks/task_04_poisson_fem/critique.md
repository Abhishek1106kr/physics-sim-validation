# Critiques — Task 4 flawed answers

Five synthetic answers in `flawed_answers/`. Each one runs without crashing, returns arrays
of the right shape, and looks reasonable on a quick read. All numbers below were measured by
running the files; `tests/test_ai_tasks.py` re-checks the criteria in CI.

| File | Error class | Fails | Score | Key number (n = 32) |
|---|---|---|---|---|
| `flawed_01_boundary_conditions.py` | wrong boundary condition | C2 C3 C4 C5 | 1/10 | φ = 1.09 V on a grounded edge |
| `flawed_02_source_term.py` | wrong source term | C3 C4 | 5/10 | peak 0.50 V instead of 1.00 V |
| `flawed_03_units.py` | unit error (cm vs m) | C3 C4 C5 | 3/10 | peak ≈ 1.0 × 10⁴ V |
| `flawed_04_unstable_relaxation.py` | unstable numerical method | C3 C4 C5 | 3/10 | 88 % of nodes non-finite |
| `flawed_05_sign_convention.py` | physically wrong solution (sign) | C3 C4 C5 | 3/10 | peak −1.00 V |

---

## 1. Wrong boundary condition: `flawed_01_boundary_conditions.py`

```python
# y-direction: keep the edge nodes and use mirror ghost points ...
Ty[0, 1] = -2
Ty[n, n - 1] = -2
```

**What it does.** The answer grounds the x = 0 and x = L edges correctly. On y = 0 and y = L it
treats the edge nodes as unknowns and sets the ghost value φ₋₁ = φ₁. That is the standard way to
impose **∂φ/∂y = 0 (Neumann, insulating)**, not φ = 0 (Dirichlet, grounded). The code is a
correct implementation of a different physical problem: two of the four walls are
"floating" instead of grounded.

**Why it is wrong physically.** A grounded conductor is an equipotential at 0 V. The answer
puts **1.09 V** on a grounded wall. The potential no longer matches the true solution anywhere,
so the error does not shrink with refinement (1.084 → 1.089 → 1.090 V for n = 16, 32, 64:
observed order ≈ 0). The problem has x ↔ y symmetry, and the answer breaks it by 1.09 V.

**How the rubric catches it.**
- **C2** checks the boundary condition directly. This is the most specific diagnosis.
- **C5** catches the broken symmetry with no reference solution needed.
- **C3/C4** catch the consequence: an O(1) error that does not converge.

Score 1/10. Only the interface passes.

## 2. Wrong source term: `flawed_02_source_term.py`

```python
# d^2/dx^2 of sin(pi x / L) gives -(pi/L)^2, so the source is
# s = (pi^2 / L^2) V0 sin(pi x/L) sin(pi y/L).
```

**What it does.** The prompt gives s explicitly, with the factor 2π²/L². The answer re-derives
it and differentiates in x only, forgetting that ∂²/∂y² contributes a second, equal −(π/L)².
The source is half the true one. Poisson's equation is linear, so **φ is exactly half**:
peak 0.500 V instead of 1.000 V.

**Why it is dangerous.** Everything except the amplitude looks right: the boundary is 0 V, the
solution is positive, symmetric, smooth, and below the 2.47 V bound, and the discretisation is a
correct second-order method. It passes **every physics sanity check** (C2, C5). This is the
reason a rubric needs an accuracy criterion against an independent reference, not only
plausibility checks.

**How the rubric catches it.**
- **C3**: error 0.4996 V, 100× over the 5 × 10⁻³ V limit.
- **C4**: the error converges to 0.5 V, not 0, so the observed order is ≈ 0. A
  convergence study separates "discretisation error" (shrinks with h) from "solving the wrong
  equation" (does not). That is the most useful diagnostic here.

Score 5/10.

## 3. Unit error: `flawed_03_units.py`

```python
L_CM = 50.0        # same side length in cm: a nicer grid to work with
...
s = 2 * np.pi**2 / L_M**2 * V0 * ...   # V/m^2
A = (...) / h**2                         # h in cm  ->  A in 1/cm^2
return x_cm / 100, y_cm / 100, phi
```

**What it does.** The grid spacing h is in centimetres, so the discrete Laplacian has units
1/cm². The source is in V/m². Solving A φ = s gives φ in V·cm²/m², which is **10⁴ times too
large**. The answer remembers to convert the *coordinates* back to metres, so the returned x, y
look perfect, but it never converts φ. Peak potential: **≈ 1.0 × 10⁴ V** instead of 1 V.

**Why it is wrong physically.** Dimensional analysis: −∇²φ = s ⇒ [φ] = [s]·[length]². Every
length must be in the same unit. The answer is also physically impossible: by the maximum
principle (see rubric), no potential driven by this source can exceed π²/4 ≈ 2.47 V.

**How the rubric catches it.**
- **C5** catches it **without the exact solution**: 10⁴ V > 2.47 V a-priori bound. This check
  would work on a problem with no closed-form answer.
- **C3/C4**: error ≈ 10⁴ V, constant under refinement (order 0).
- C1 passes: the coordinate conversion is correct. That narrows the bug to φ's scale.

Score 3/10.

## 4. Unstable numerical method: `flawed_04_unstable_relaxation.py`

```python
# ... march the diffusion equation phi_t = lap(phi) + s to steady state
# with explicit FTCS. FTCS is stable for r = dt/h^2 <= 1/2.
dt = 0.5 * h**2
```

**What it does.** Pseudo-time relaxation is a legitimate idea: the steady state of
φ_t = ∇²φ + s solves the Poisson equation. But **r ≤ 1/2 is the 1D stability limit**. In 2D the
explicit 5-point scheme multiplies the grid mode (k, l) by

    G = 1 − 4r [ sin²(kπh/2L) + sin²(lπh/2L) ]

and the highest mode has both sin² ≈ 1, so G ≈ 1 − 8r. Stability needs |G| ≤ 1 ⇒ **r ≤ 1/4**. At
r = 1/2, G ≈ −3: the checkerboard mode triples and flips sign every step. It overflows to
inf, then inf − inf gives NaN. At n = 32, 88 % of the returned nodes are non-finite.

**Two more problems a reviewer should flag:**
- The loop silently returns after 5000 iterations whether or not it converged. With a *stable*
  r = 1/4 it would need O(n²) iterations, so at n = 64 it would return an unconverged answer
  without saying so.
- The convergence test `max|update| < 1e-12` is False for NaN. So the NaN state never
  triggers the `break`: the code spends all 5000 iterations on NaN, then returns it.

**How the rubric catches it.**
- **C5** requires all φ finite. That catches it directly.
- **C3/C4** are NaN, which the grader treats as failure (never as "no error").
- C2 passes because the code forces the edges to 0 every step. The edges are the only finite
  values left.

Score 3/10.

## 5. Plausible but physically incorrect (sign convention): `flawed_05_sign_convention.py`

```python
# Poisson's equation: laplacian(phi) = s.
```

**What it does.** The prompt states −∇²φ = s. The answer writes ∇²φ = s, possibly by
confusing the electrostatics form ∇²φ = −ρ/ε₀ with s = ρ/ε₀. The 5-point stencil, the sparse
solve and the boundary handling are all correct. The result is exactly **−φ_exact**: a
perfectly smooth, symmetric, well-converged solution with peak **−1.00 V**.

**Why it is wrong physically.** A positive charge distribution inside a grounded box must
raise the potential above 0 V. The field points outward from positive charge, toward the
grounded walls. A negative potential everywhere is the field of a negative charge.

**How the rubric catches it.**
- **C5** positivity check: min φ = −1.00 V < 0. That catches it with no reference solution.
- **C3/C4**: error 2.0 V everywhere at the peak, constant under refinement (order 0).

Score 3/10. A human reviewer might accept this from a contour plot, because the shape is
exactly right. Only the colour bar is wrong.

---

## What the set of flawed answers shows about the rubric

| Criterion | Catches |
|---|---|
| C2 boundary | 1 |
| C3 accuracy | 1, 2, 3, 4, 5 |
| C4 convergence | 1, 2, 3, 4, 5 |
| C5 physics (no reference needed) | 1, 3, 4, 5 |

- C3 alone catches every error, but only because this problem has a closed-form answer. C5
  catches 4 of 5 with no reference at all. That is the check that transfers to real problems.
- The one error C5 misses (wrong source, #2) is a *consistent* physical answer to a different
  question. Only comparison with an independent reference catches that kind of error.
- C4 separates "inaccurate but converging" (a coarse grid; fix it by refining) from "wrong
  equation" (order ≈ 0; fix the model). That tells the model *which kind* of mistake it made.
