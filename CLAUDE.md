# CLAUDE.md — physics-sim-validation

## Purpose
Build a small, public, reproducible Python repo that demonstrates:
1. Physics simulations **validated against analytical results**.
2. The ability to **create AI-training tasks**: prompts, reference solutions, rubrics, automated graders, and critiques of flawed model answers.

It supports an application for micro1's *AI Trainer (Physical Sciences)* role. The owner must be able to explain every line in a technical interview, so keep code **simple, readable, and well-commented**. Prefer clarity over cleverness. No unnecessary abstractions.

## Tech stack
- Python 3.11+
- numpy, scipy, matplotlib, pytest (pin exact versions in `requirements.txt`)
- GitHub Actions for CI

## Repo layout
```
physics-sim-validation/
├── README.md
├── requirements.txt          # pinned core deps (pip)
├── environment-fem.yml       # optional: FEniCSx + Gmsh via conda-forge
├── .github/workflows/tests.yml   # core (pip) job + optional FEM (conda) job
├── src/
│   ├── checks.py             # input validation, NonFiniteResultError, SolverFailureError
│   ├── integrators.py        # euler, rk4, velocity_verlet (generic, NumPy-based)
│   ├── orbit.py              # two-body problem
│   ├── oscillator.py         # damped harmonic oscillator (under/critical/overdamped)
│   ├── heat1d.py             # 1D heat equation, FTCS scheme
│   ├── poisson.py            # 2D Poisson, manufactured solution, 5-point FD
│   ├── poisson_fem.py        # optional Gmsh + FEniCSx P1/P2 solve
│   └── verification.py       # metrics + PASS/FAIL/SKIPPED/ERROR reports
├── tests/                    # one file per module + grader/sandbox self-tests, candidates/
├── scripts/                  # run_poisson_study, run_verification, run_ai_evaluation,
│                             # make_plots, build_dashboard
├── results/ reports/ figures/ dashboard/   # generated, committed
├── docs/                     # MATH.md, INTERVIEW_GUIDE.md
└── ai_tasks/
    ├── README.md, sandbox.py, evaluate.py
    ├── task_01_orbit_period/ … task_03_heat_stability/
    └── task_04_poisson_fem/  # two references, flawed_answers/ (5 files)
```

## Module 1 — Orbit simulation (core)
- Two-body problem in reduced form (central mass, nondimensional units: G·M = 1).
- Integrate with **forward Euler, RK4, and velocity Verlet** (implemented in `integrators.py`).
- Validation checks:
  - Total energy and angular momentum conservation (report relative drift).
  - Orbital period vs **Kepler's third law** (T = 2π·a^{3/2} in these units).
  - Circular orbit radius stays constant.
- Convergence study: log-log plot of error vs step size dt; fit slopes and show ≈1 for Euler, ≈4 for RK4.
- Long-run energy plot showing Euler drifting, RK4 slowly drifting, Verlet bounded/oscillating.

## Module 2 — Damped oscillator
- x'' + 2ζω₀x' + ω₀²x = 0 (underdamped case, plus one critically damped case).
- Solve with `scipy.integrate.solve_ivp` (and RK4 from `integrators.py`).
- Compare against the closed-form solution; report max absolute error.
- pytest asserts max error below a documented tolerance.

## Module 3 — 1D heat equation
- u_t = α·u_xx on [0, 1], Dirichlet boundaries, sine initial condition (has exact solution u = e^{-απ²t} sin(πx)).
- FTCS scheme. Stability parameter r = α·dt/dx².
- Stable run (r ≤ 0.5) matches the exact solution; deliberately unstable run (r > 0.5) blows up.
- Test asserts the stable run is within tolerance and the unstable run grows unboundedly.

## Module 4 — `ai_tasks/` (AI-training task examples)
Each task folder contains:
- `prompt.md` — the task as given to a model; realistic, unambiguous, with one verifiable answer.
- `reference_solution.py` — correct, runnable solution.
- `rubric.md` — objective pass/fail criteria, explicit numerical tolerances, partial-credit rules defined in advance.
- `grader.py` — pytest-based automated grader that imports a candidate solution and checks it against the reference.
- `flawed_model_answer.py` — a plausible but wrong answer with planted errors.
- `critique.md` — written critique identifying each error, why it is wrong physically/numerically, and how the rubric catches it.

Planted errors to use across the three tasks:
- Task 1 (orbit period): unit/scale error and use of Euler causing spurious energy drift.
- Task 2 (damped oscillator): sign error in the damping term (energy grows instead of decaying).
- Task 3 (heat stability): time step violating the CFL condition; results physically impossible (values exceeding initial maximum).

## Reproducibility requirements
- Pin all dependency versions.
- Fix any random seeds.
- `pytest` must pass from a clean clone: `pip install -r requirements.txt && pytest`.
- `python scripts/make_plots.py` regenerates all figures deterministically.
- CI workflow runs pytest on every push and pull request.

## README requirements
- One-paragraph summary of what the repo demonstrates.
- "How to run" section (install, test, regenerate plots).
- Each module: the physics, the validation check, the key figure, and the result in one or two sentences with numbers.
- Short section explaining the `ai_tasks/` format.

## Coding conventions
- Type hints and docstrings on public functions; docstrings state units and assumptions.
- Pure functions where possible; no global state.
- Small files; no frameworks beyond the listed stack.
- Comments explain *why* (physics/numerics), not *what*.

## Definition of done
- [ ] All tests pass locally and in CI
- [ ] Convergence plot shows expected slopes (Euler ≈ 1, RK4 ≈ 4)
- [ ] All figures committed and shown in README
- [ ] 3 complete task folders in `ai_tasks/`
- [ ] Owner has read and understood every file
