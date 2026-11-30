# physics-sim-validation

[![tests](../../actions/workflows/tests.yml/badge.svg)](../../actions/workflows/tests.yml)

Small, reproducible physics simulations, each **validated against an analytical result**:
a two-body orbit (Kepler's laws, conservation of energy and angular momentum, convergence
order), a damped harmonic oscillator (closed-form solution), and the 1D heat equation (exact
Fourier solution and the FTCS stability limit). The repo also contains three
**AI-training tasks** built on the same physics. Each has a prompt, a reference solution, a
rubric with explicit tolerances, an automated grader, a plausible-but-wrong model answer, and
a written critique of that answer.

## How to run

```bash
pip install -r requirements.txt     # Python 3.11+; exact versions pinned
pytest                              # 24 tests: physics validation + the AI-task graders
python scripts/make_plots.py        # regenerates every PNG in figures/ (deterministic)
```

```
src/          integrators.py (Euler, RK4, velocity Verlet), orbit.py, oscillator.py, heat1d.py
tests/        one test file per module, plus test_ai_tasks.py which tests the graders
scripts/      make_plots.py
figures/      generated plots used below
ai_tasks/     three AI-training tasks (see ai_tasks/README.md)
```

---

## 1. Orbit: two-body problem

**Physics.** A test mass orbits a fixed central mass, in units with G·M = 1:
**r̈ = −r / |r|³**. Exact results: energy E = v²/2 − 1/r and angular momentum L = x·v_y − y·v_x
are conserved, and the period obeys **Kepler's third law, T = 2π a^{3/2}**. The test orbit has
a = 1, e = 0.5 and starts at periapsis.

**Validation.**
- Measured period (from y-axis crossings) vs Kepler: relative error < 10⁻⁴ for RK4 and Verlet.
- Energy and angular momentum drift < 10⁻⁴ over 10 orbits. Verlet conserves L to roundoff (< 10⁻¹²).
- A circular orbit's radius stays at 1 to within 10⁻⁸ over 10 orbits.
- Convergence: position error after exactly one period, |r(T) − r(0)|, vs dt.

![Convergence](figures/orbit_convergence.png)

**Result.** Fitted log-log slopes are **0.99 (Euler), 2.00 (Verlet), 4.15 (RK4)**, matching the
theoretical orders 1, 2 and 4.

![Long-run energy](figures/orbit_energy_longrun.png)

Over 100 orbits at 200 steps/orbit, Euler's energy error reaches **1.08** (108 %; the orbit
becomes unbound and escapes, see below). RK4 drifts slowly and steadily to **9.3 × 10⁻⁵**.
Verlet's error **stays bounded at ≈ 2.7 × 10⁻³** with no secular growth: it oscillates once per
orbit, peaking at periapsis. Verlet is less accurate per step than RK4, but it is symplectic,
so its error does not accumulate. That makes it the standard choice for very long runs.

![Trajectories](figures/orbit_trajectories.png)

## 2. Damped harmonic oscillator

**Physics.** **x'' + 2ζω₀x' + ω₀²x = 0** with ω₀ = 2π, x(0) = 1, x'(0) = 0. Closed forms:
underdamped (ζ = 0.1) x = e^{−ζω₀t}[x₀cos ω_d t + (v₀ + ζω₀x₀)/ω_d · sin ω_d t] with
ω_d = ω₀√(1−ζ²); critically damped (ζ = 1) x = (x₀ + (v₀ + ω₀x₀)t) e^{−ω₀t}.

**Validation.** `scipy.integrate.solve_ivp` (RK45, rtol 10⁻¹⁰, atol 10⁻¹²) and this repo's RK4
(dt = 0.01) are compared against the closed form over 0 ≤ t ≤ 10. Test tolerances:
max |error| < **10⁻⁸** (solve_ivp) and < **10⁻⁵** (RK4).

![Oscillator](figures/oscillator.png)

**Result.** Max absolute error is **4.9 × 10⁻¹¹** (ζ = 0.1) and **6.0 × 10⁻¹²** (ζ = 1) with
solve_ivp, and **4.8 × 10⁻⁷** and **1.6 × 10⁻⁷** with RK4. All are well inside tolerance.

## 3. 1D heat equation (FTCS)

**Physics.** **u_t = α u_xx** on [0, 1], u = 0 at both ends, u(x, 0) = sin(πx).
Exact solution: **u = e^{−απ²t} sin(πx)**. The FTCS scheme
u_i^{n+1} = u_i^n + r(u_{i+1}^n − 2u_i^n + u_{i−1}^n) with **r = α dt / dx²**
multiplies the shortest grid wave by (1 − 4r) each step, so it is **stable only for r ≤ ½**.

**Validation.** 51 grid points, α = 1, run to t = 0.1. The stable run (r = 0.4) must match the
exact solution to within 10⁻³. The unstable run (r = 0.6) must exceed 10⁶, and must keep
growing when run longer.

![Heat equation](figures/heat1d.png)

**Result.** At r = 0.4 the max error is **1.7 × 10⁻⁴**. At r = 0.6 the sawtooth mode grows by a
factor of 1.4 per step from roundoff and reaches **3 × 10⁴³** by t = 0.1, although the true
solution is below 0.4 everywhere.

---

## 4. AI-training tasks (`ai_tasks/`)

Each task folder contains `prompt.md`, `reference_solution.py`, `rubric.md` (point-valued
criteria, explicit tolerances, partial-credit rules fixed in advance), `grader.py` (pytest;
ground truth computed analytically, never from candidate code), `flawed_model_answer.py`, and
`critique.md`.

| Task | Flawed answer's planted error | Score |
|---|---|---|
| [01 orbit period](ai_tasks/task_01_orbit_period) | semi-major axis in km returned as m; forward Euler → 1.6 % energy drift, period 0.9 % long | 1/10 |
| [02 damped oscillator](ai_tasks/task_02_damped_oscillator) | wrong sign on the damping term → energy grows ×10¹¹ | 1/10 |
| [03 heat stability](ai_tasks/task_03_heat_stability) | dt gives r = 0.75 > ½ → blow-up to 10³⁵ °C, violating the maximum principle | 1/10 |

Every reference scores 10/10. `tests/test_ai_tasks.py` checks in CI that each flawed answer
fails *exactly* the criteria its critique lists. Details: [ai_tasks/README.md](ai_tasks/README.md).
