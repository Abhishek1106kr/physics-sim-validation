# physics-sim-validation

[![tests](../../actions/workflows/tests.yml/badge.svg)](../../actions/workflows/tests.yml)
[![deploy](../../actions/workflows/pages.yml/badge.svg)](../../actions/workflows/pages.yml)

![Dashboard hero: live Euler vs Verlet orbit](docs/img/dashboard-hero.png)

**Live dashboard:** <https://abhishek1106kr.github.io/physics-sim-validation/> (static page, no backend; see [Deployment](#deployment)).

Small, reproducible physics simulations, each **verified against an analytical solution**:
- a two-body orbit (Kepler's laws, conservation laws, convergence order);
- a damped harmonic oscillator (closed form in all three damping regimes);
- the 1D heat equation (FTCS, with a deterministic test of its stability limit);
- a 2D Poisson benchmark solved with sparse finite differences and, optionally, with finite
  elements (Gmsh + FEniCSx), including mesh-refinement studies.

The repo also contains four **AI-training tasks** built on the same physics. Each has a
prompt, reference solution(s), a rubric with explicit tolerances, a sandboxed automated
grader, plausible-but-wrong model answers, and written critiques. The graders themselves are
tested.

> **Verification, not validation.** Every check compares code against exact *mathematical*
> solutions (code and solution verification). Nothing here is compared with experimental
> data, so nothing here shows that the model equations describe a real system.
> See [docs/MATH.md §0](docs/MATH.md).

**Contents:**
[How to run](#how-to-run) ·
[Architecture](#architecture) ·
[1 Orbit](#1-orbit-two-body-problem) ·
[2 Oscillator](#2-damped-harmonic-oscillator) ·
[3 Heat](#3-1d-heat-equation-ftcs) ·
[4 Poisson](#4-2d-poisson-benchmark-new) ·
[5 Verification](#5-verification-framework-and-reports) ·
[6 AI tasks](#6-ai-training-tasks-ai_tasks) ·
[Dashboard](#dashboard) ·
[Deployment](#deployment) ·
[Limitations](#known-limitations)

## How to run

```bash
pip install -r requirements.txt       # Python 3.11+, exact versions pinned
pytest                                # 110 tests pass; the FEM module is SKIPPED without FEniCSx

python scripts/run_poisson_study.py   # mesh-refinement study  -> results/*.json
python scripts/run_verification.py    # 34 physics checks      -> reports/verification_report.{json,md}
python scripts/run_ai_evaluation.py   # grade all AI answers   -> reports/ai_evaluation.{json,md}
python scripts/make_plots.py          # every PNG in figures/ (deterministic, byte-identical reruns)
python scripts/build_dashboard.py     # dashboard/index.html (refuses to build unless verification passes)
```

Optional finite-element part (FEniCSx and Gmsh are compiled, MPI-based libraries; conda-forge
is the supported install route):

```bash
conda env create -f environment-fem.yml && conda activate physics-fem
pytest                                # 117 passed, 0 skipped
```

**What was actually executed for the committed results** (Linux x86-64, 2 Dec 2026):

| Component | Status | Environment |
|---|---|---|
| Core test suite | 110 passed, 1 module skipped (FEM) | Python 3.11.15, `requirements.txt` pins |
| Full suite incl. FEM | 117 passed | `environment-fem.yml` (dolfinx 0.9.0, gmsh 4.15.2) |
| `results/poisson_fem.json`, FEM figures | **executed** with Gmsh 4.15.2 + dolfinx 0.9.0 | FEM env |
| `reports/verification_report.*` | 34 PASS, 0 FAIL, 0 ERROR, 0 SKIPPED | FEM env (pip-only env: 29 PASS, 5 SKIPPED) |
| GitHub Actions `test` (pip) job | defined; mirrors the local core run | not yet observed on GitHub |
| GitHub Actions `test-fem` (conda) job | defined; **not yet run on GitHub** | — |

```
src/            integrators, orbit, oscillator, heat1d, poisson (FD), poisson_fem (optional),
                checks (input validation), verification (metrics + PASS/FAIL/SKIPPED/ERROR reports)
tests/          one test file per module, grader self-tests, sandbox tests, adversarial candidates
scripts/        run_poisson_study, run_verification, run_ai_evaluation, make_plots, build_dashboard
results/        measured refinement-study data (JSON)       reports/   verification + AI evaluation
figures/        generated plots used below                  dashboard/ static HTML dashboard
ai_tasks/       four AI-training tasks + sandbox.py + evaluate.py (see ai_tasks/README.md)
docs/           MATH.md (derivations, assumptions, limits), INTERVIEW_GUIDE.md, img/ (README screenshots)
.github/        workflows: tests.yml (CI), pages.yml (static deploy of dashboard/)
```

---

## Architecture

Everything is computed by Python scripts and written to files. The dashboard only *reads*
those files, so it cannot show a number that was not measured, and it will not build unless
verification passed.

```mermaid
flowchart LR
    subgraph solvers["src/ (NumPy / SciPy)"]
        A[integrators, orbit,<br>oscillator, heat1d]
        B[poisson FD<br>+ optional FEM]
    end
    A --> V[scripts/run_verification.py]
    B --> P[scripts/run_poisson_study.py]
    A --> F[scripts/make_plots.py]
    B --> F
    T[ai_tasks/ graders] --> E[scripts/run_ai_evaluation.py]
    V -->|reports/*.json| D
    P -->|results/*.json| D
    E -->|reports/*.json| D
    F -->|figures/*.png| D
    D{{"scripts/build_dashboard.py<br>gate: overall = PASS,<br>0 grader mismatches"}} --> H["dashboard/index.html<br>(one self-contained file)"]
    H --> G[GitHub Pages<br>static hosting, no server]
```

Verification status model used throughout:

```mermaid
flowchart LR
    M[measurement] --> Q{threshold met?}
    Q -->|yes| PASS
    Q -->|no| FAIL
    M -.->|optional dependency missing| SKIPPED
    M -.->|exception raised| ERROR
```

---

## 1. Orbit: two-body problem

**Physics.** A test mass orbits a fixed central mass, in units with G·M = 1:
**r̈ = −r / |r|³**. Exact results: energy E = v²/2 − 1/r and angular momentum L = x·v_y − y·v_x
are conserved, and the period obeys **Kepler's third law, T = 2π a^{3/2}**. The test orbit has
a = 1, e = 0.5 and starts at periapsis. Inputs are validated: a > 0, 0 ≤ e < 1 (bound orbits
only), dt > 0, integer step counts. A collision (r = 0) raises an error instead of returning
inf.

**Verification.**
- Measured period vs Kepler: relative error 1.7 × 10⁻¹⁰ (RK4) and 4.1 × 10⁻⁵ (Verlet), limit 10⁻⁴.
- Energy and angular momentum drift < 10⁻⁴ over 10 orbits. Verlet conserves L to roundoff
  (3 × 10⁻¹⁴), because a central force cannot change L in either Verlet sub-step.
- A circular orbit's radius stays at 1 to within 6.5 × 10⁻¹¹ over 10 orbits.
- Convergence: position error after exactly one period, |r(T) − r(0)|, vs dt.

![Convergence](figures/orbit_convergence.png)

**Result.** Fitted log-log slopes are **0.99 (Euler), 2.00 (Verlet), 4.15 (RK4)**. The theory
says 1, 2, 4. RK4's pairwise orders (4.24, 4.13, 4.07) approach 4 from above as dt shrinks.

![Long-run energy](figures/orbit_energy_longrun.png)

Over 100 orbits at 200 steps/orbit, Euler's energy error reaches **1.08** (the orbit becomes
unbound). RK4 drifts slowly and steadily to **9.3 × 10⁻⁵**. Verlet's error **stays bounded at
≈ 2.7 × 10⁻³** with no secular growth: it is symplectic, so it conserves a nearby "shadow"
energy. Its *phase* error still grows with time, so bounded energy error does not mean an
accurate trajectory forever.

![Trajectories](figures/orbit_trajectories.png)

## 2. Damped harmonic oscillator

**Physics.** **x'' + 2ζω₀x' + ω₀²x = 0** with ω₀ = 2π, x(0) = 1, x'(0) = 0. All three regimes
have closed forms (derivation in [docs/MATH.md §3](docs/MATH.md)):
underdamped (ζ < 1), critically damped (ζ = 1), and **overdamped (ζ > 1)**,
x = A e^{s₁t} + B e^{s₂t} with s₁,₂ = −ω₀(ζ ∓ √(ζ²−1)). Negative ζ, non-positive ω₀ and
non-finite inputs are rejected. A `solve_ivp` failure raises an error instead of returning a
partial solution.

**Verification.** `scipy.integrate.solve_ivp` (RK45, rtol 10⁻¹⁰, atol 10⁻¹²) and this repo's RK4
(dt = 0.01) vs the closed form over 0 ≤ t ≤ 10, for ζ = 0.1, 1, 1.5, 4. Limits: **10⁻⁸** and
**10⁻⁵**. The closed forms are themselves checked: they satisfy the ODE and the initial
conditions, the branches agree as ζ → 1, and the overdamped motion from rest never crosses
zero.

![Oscillator](figures/oscillator.png)

**Result.** Max error with solve_ivp: **4.9 × 10⁻¹¹** (ζ = 0.1), **6.0 × 10⁻¹²** (ζ = 1),
**1.0 × 10⁻¹¹** (ζ = 2). With RK4: **4.8 × 10⁻⁷**, **1.6 × 10⁻⁷**, **8.7 × 10⁻⁷**.

## 3. 1D heat equation (FTCS)

**Physics.** **u_t = α u_xx** on [0, 1], u = 0 at both ends, u(x, 0) = sin(πx); exact
**u = e^{−απ²t} sin(πx)**. FTCS multiplies the discrete mode sin(mπx) by
**G_m = 1 − 4r sin²(mπ/2N)** per step, with **r = α dt / dx²**. It is stable when r ≤ ½.

**Verification.** 51 points, α = 1, t = 0.1.
- Stable run (r = 0.4) vs exact: max error **1.7 × 10⁻⁴** (limit 10⁻³).
- **Deterministic instability test.** Instead of letting roundoff seed the unstable mode (the
  old approach, which is machine-dependent), the run adds a known ε·sin(49πx). That is an
  exact eigenvector, so its amplitude must equal ε·Gⁿ. Measured over 20 steps: agreement to
  **1 × 10⁻⁸** (r = 0.4, decays) and **2 × 10⁻¹⁴** (r = 0.6, grows).
- Unstable run (r = 0.6) reaches **4.3 × 10⁵⁴** by t = 0.1, although the true solution is
  below 0.4. Running long enough to overflow raises `NonFiniteResultError` instead of
  returning inf/NaN.

![Heat equation](figures/heat1d.png)

## 4. 2D Poisson benchmark (new)

**Problem.** −Δu = f on the unit square, u = 0 on the boundary. Manufactured solution
**u = sin(πx) sin(πy)**, so **f = 2π² sin(πx) sin(πy)**.

**Methods.**
- **Finite differences** (`src/poisson.py`): 5-point stencil, sparse matrix built as a
  Kronecker sum, SuperLU direct solve. numpy/scipy only.
- **Finite elements** (`src/poisson_fem.py`, optional): unstructured triangular mesh from the
  **Gmsh** Python API, Lagrange P1 and P2 elements in **FEniCSx** (dolfinx 0.9), PETSc LU.

**Error metrics.** max nodal error; L² error; energy-norm error |e|_{H¹} = ‖∇e‖_{L²}. FD uses
grid versions of these; FEM integrates them exactly against the analytical u (definitions
in [docs/MATH.md §5](docs/MATH.md)).

![Poisson convergence](figures/poisson_convergence.png)

**Result: fitted observed orders.**

| Method | max | L² | energy | theory (L² / energy) |
|---|---|---|---|---|
| FD 5-point (n = 8 … 256) | 2.00 | 2.00 | 2.00 | 2 / 2 on a uniform grid |
| FEM P1 (h = 0.2 … 0.00625) | 1.96 | 1.99 | 0.99 | 2 / 1 |
| FEM P2 (h = 0.2 … 0.0125) | 3.02 | 3.04 | 2.02 | 3 / 2 |

Extra FD checks: the solve matches the *exact discrete* solution to 9 × 10⁻¹⁵, the max error
matches the predicted π²h²/12 to 0.1 %, and the solution respects the discrete maximum
principle (u ≥ 0). Linear-solve residuals: ~5 × 10⁻¹³ (FD) and ~4 × 10⁻¹³ (FEM).

![Poisson fields](figures/poisson_fields.png)
![FEM mesh and error](figures/poisson_fem_mesh.png)

The P1 error field is not smooth. It concentrates where Gmsh's unstructured mesh is
irregular, mostly near the boundary.

## 5. Verification framework and reports

`src/verification.py` provides reusable measurements: absolute/relative error, observed
order (pairwise and fitted), drift of invariants, growth ratio, solver residual, bound
violations for physical constraints, wall-clock runtime, and reproducibility metadata
(Python, platform, package versions, git commit). `run_check` turns each measurement into an
explicit status:

| Status | Meaning |
|---|---|
| PASS | ran, met its threshold |
| FAIL | ran, did not meet its threshold (a NaN measurement is always FAIL) |
| SKIPPED | optional dependency missing; **never counted as a pass** |
| ERROR | raised an exception (bug, solver failure, non-finite result) |

Reports: [reports/verification_report.md](reports/verification_report.md),
[reports/ai_evaluation.md](reports/ai_evaluation.md). The static
[dashboard](dashboard/index.html) shows the same data, with an interactive convergence chart.
It only displays files the scripts wrote, and it is not built unless verification passed.

## 6. AI-training tasks (`ai_tasks/`)

| Task | Planted error(s) in the flawed answer(s) | Score |
|---|---|---|
| [01 orbit period](ai_tasks/task_01_orbit_period) | semi-major axis in km returned as m; forward Euler → 1.6 % energy drift, period 0.9 % long | 1/10 |
| [02 damped oscillator](ai_tasks/task_02_damped_oscillator) | wrong sign on the damping term → energy grows ×10¹¹ | 1/10 |
| [03 heat stability](ai_tasks/task_03_heat_stability) | dt gives r = 0.75 > ½ → blow-up to 10³⁵ °C, violating the maximum principle | 1/10 |
| [04 Poisson / FEM](ai_tasks/task_04_poisson_fem) | five answers: wrong boundary condition (1/10), wrong source term (5/10), cm/m unit error (3/10), unstable 2D relaxation (3/10), sign convention (3/10) | see left |

All five reference solutions score 10/10, including a hand-assembled P1 FEM reference for
Task 4. CI checks that every flawed answer fails *exactly* the criteria its critique lists.
Candidate code runs in a separate, time- and memory-limited process with a scrubbed
environment, and results come back as JSON only. **This is not a security sandbox.** See
[ai_tasks/README.md](ai_tasks/README.md) for what it does and does not protect against.

## Dashboard

[`dashboard/index.html`](dashboard/index.html) is generated by `scripts/build_dashboard.py` as a
single file (about 1.6 MB, figures embedded, no external requests). Plain HTML, CSS and
vanilla JavaScript: no framework, no build toolchain.

| Convergence chart with point inspector | Checks, filterable |
|---|---|
| ![Convergence](docs/img/dashboard-convergence.png) | ![Checks](docs/img/dashboard-checks.png) |

- **Convergence chart**: measured FD / FEM P1 / FEM P2 errors on log-log axes. Switch the norm,
  toggle methods, and click or keyboard-select a point to pin its exact values, local order
  and fitted order in the inspector. Series differ by colour, marker shape and dash style.
- **Checks table**: all 34 checks with measured value and threshold; search plus status and
  category filters. Status marks use a symbol and a word, never colour alone.
- **Plates**: every figure in `figures/`, click to enlarge.
- **AI grading**: each grader's score on reference and flawed answers, and whether it matches
  the written critique.
- **Playground**: three live simulations (damped oscillator, FTCS heat equation, orbit
  integrators) with sliders. These are **JavaScript ports** of the solvers for building
  intuition; they are not the repo's measured Python results, and the page says so.

| Playground: heat equation at r = 0.6 (unstable) | Phone layout |
|---|---|
| ![Playground](docs/img/dashboard-playground.png) | <img src="docs/img/mobile-hero.png" width="230" alt="Phone hero"> <img src="docs/img/mobile-playground.png" width="230" alt="Phone playground"> |

Accessibility and responsiveness: skip link, visible focus rings, keyboard-operable chart
points, `prefers-reduced-motion` support (all animation off), a bottom tab bar and stacked-card
tables on phones, 44 px touch targets. Motion is used for comprehension: the hero runs a real
Euler-vs-Verlet orbit, counts and chart lines animate in once when scrolled to.

## Deployment

The site is **fully static**: no backend, no API, no database. Python runs only at build time,
on a developer machine, and writes the files the dashboard displays.

```bash
python scripts/build_dashboard.py     # refresh dashboard/index.html after changing results
python -m http.server -d dashboard    # preview at http://localhost:8000
```

**GitHub Pages** (configured in [`.github/workflows/pages.yml`](.github/workflows/pages.yml)):
every push to `main` uploads the `dashboard/` folder and deploys it. One-time setup in the
repository: *Settings → Pages → Source: GitHub Actions*. The workflow deploys the **committed**
`index.html` instead of rebuilding it, because CI has no FEniCSx and a rebuild there would
report the FEM results as SKIPPED. Rebuild locally, commit, push.

Any other static host works the same way (Netlify, Cloudflare Pages, Vercel): no build
command, publish directory `dashboard`.

## Known limitations

- No comparison with experimental data (verification only).
- The dashboard playground uses JavaScript ports of the solvers, not the repo's Python. Its
  numbers illustrate behaviour; the measured results are the ones produced by `scripts/`.
- FEM convergence uses unstructured meshes, whose h does not halve exactly, so fitted
  FEM orders carry about ±0.05 of mesh noise.
- Runtimes in the reports are single wall-clock measurements on one machine. They indicate
  cost; they are not benchmarks.
- The FEM environment uses newer numpy/scipy than `requirements.txt`, because conda-forge
  builds dolfinx against them. The full suite passes in both environments.
