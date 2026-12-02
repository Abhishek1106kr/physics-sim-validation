# Preparing this project end to end: build, understand, present

A self-study guide for the repository owner. Work through it once with the repo open. By the
end you should be able to rebuild every result from a clean machine, explain every file, and
answer the questions in Part 7 without notes.

Companion documents: [MATH.md](MATH.md) has the derivations. The top-level README has the
results.

---

## Part 0 — Suggested 7-day preparation plan

| Day | Goal | Do | Done when |
|---|---|---|---|
| 1 | Rebuild everything | Part 2, on a clean clone | you have reproduced every command and its output |
| 2 | ODEs: integrators + orbit + oscillator | read `integrators.py`, `orbit.py`, `oscillator.py` and their tests; MATH §1–3 | you can derive Euler's order and the overdamped constants on paper |
| 3 | PDEs: heat + Poisson FD | `heat1d.py`, `poisson.py` + tests; MATH §4–5 | you can derive G = 1 − 4r sin²(·) and λ_h for the 5-point stencil |
| 4 | FEM | `poisson_fem.py`, `test_poisson_fem.py`; MATH §5 | you can write the weak form and state Céa / Aubin–Nitsche from memory |
| 5 | Verification framework | `checks.py`, `verification.py`, `run_verification.py` | you can explain why SKIPPED ≠ PASS and why NaN is always FAIL |
| 6 | AI evaluation | all of `ai_tasks/`, especially Task 4 and `sandbox.py` | you can grade a new wrong answer out loud, criterion by criterion |
| 7 | Rehearse | Parts 6–8: pitch, demo, questions | you can give the 5-minute walkthrough and the demo without notes |

---

## Part 1 — The pitch

### 60-second version
> "This repository is a small verification lab for scientific code, built for AI-training
> work. Four physics problems are each solved numerically and checked against exact
> mathematical solutions: an orbit, a damped oscillator, the heat equation, and a 2D Poisson
> problem. The Poisson one is solved with both sparse finite differences and finite elements
> on Gmsh meshes in FEniCSx. Every method is checked for its *convergence order*, not just
> for 'small error'. For example RK4 measures 4.15, P1 finite elements measure 1.99 in L²
> and 0.99 in the energy norm, which is exactly what theory predicts. On top of that there
> are four AI-training tasks: prompts, rubrics with tolerances fixed in advance, sandboxed
> automated graders, and deliberately wrong model answers with written critiques. The graders
> are tested too. That testing caught a tolerance that would have failed a valid finite-element
> answer."

### 5-minute walkthrough (open these in order)
1. **README top table "What was actually executed"**: honesty first. Show which parts ran
   where, and that the FEM CI job is defined but not yet observed on GitHub.
2. **`figures/orbit_convergence.png`**: slopes 0.99 / 2.00 / 4.15. "Order, not error, is what
   verifies an integrator."
3. **`figures/orbit_energy_longrun.png`**: Euler drifts, RK4 creeps, Verlet stays bounded
   (symplectic).
4. **`figures/poisson_convergence.png`**: FD 2/2/2, P1 2/1, P2 3/2. "Error norms matter: the
   energy norm converges one order slower than L² for FEM."
5. **`ai_tasks/task_04_poisson_fem/critique.md`**: the five flawed answers. "The wrong-source
   answer passes every physics check. Only comparison against an independent reference
   catches it."
6. **`reports/verification_report.md`** and the **dashboard**: 34 checks, explicit
   PASS/FAIL/SKIPPED/ERROR.

---

## Part 2 — Rebuild everything from a clean clone

### 2.1 Core environment (pip, pinned)
```bash
git clone <repo-url> && cd physics-sim-validation
python3.11 -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt                           # numpy 2.1.3, scipy 1.15.3, mpl 3.10.0, pytest 8.3.4
pytest                                                    # expect: 110 passed, 1 skipped
```
The skip is `tests/test_poisson_fem.py`: "FEniCSx (dolfinx) not installed". **It is
correct that it is skipped and not passed.**

*Gotcha found while building:* numpy 2.1.3 has no wheel for Python 3.14, so pip tries to
compile it and fails. Use Python 3.11, which is also what CI uses.

### 2.2 FEM environment (conda-forge)
```bash
conda env create -f environment-fem.yml       # dolfinx 0.9.0, gmsh 4.15.2, PETSc, MPICH
conda activate physics-fem
pytest                                        # expect: 117 passed, 0 skipped
```
*Gotcha:* conda-forge has no scipy 1.15.3 build, so the FEM environment uses its own
(newer) pins. That is why there are two environment files, and why the README says which
results came from which.

### 2.3 Regenerate every artefact, in dependency order
```bash
python scripts/run_poisson_study.py    # FEM env -> results/poisson_fd.json, poisson_fem.json (status OK)
                                       # pip env -> poisson_fem.json says SKIPPED with the reason, no data
python scripts/run_verification.py     # -> reports/verification_report.{json,md}; exit 1 on any FAIL/ERROR
python scripts/run_ai_evaluation.py    # -> reports/ai_evaluation.{json,md}; exit 1 on any mismatch
python scripts/make_plots.py           # -> figures/*.png (reads results/*.json for Poisson)
python scripts/build_dashboard.py      # -> dashboard/index.html; refuses unless verification PASSed
```
Expected key numbers (if yours differ, find out why before the interview):

| Quantity | Value |
|---|---|
| Orbit convergence slopes Euler / Verlet / RK4 | 0.99 / 2.00 / 4.15 |
| Energy drift over 100 orbits Euler / RK4 / Verlet | 1.08 / 9.3e-5 / 2.7e-3 |
| Oscillator solve_ivp max error ζ = 0.1 / 1 / 2 | 4.9e-11 / 6.0e-12 / 1.0e-11 |
| Heat FTCS r = 0.4 max error | 1.7e-4 |
| Heat r = 0.6, ε = 1e-6, t = 0.1: max \|u\| | 4.3e54 |
| Poisson FD orders (max, L², energy) | 2.00, 2.00, 2.00 |
| FEM P1 orders (max, L², energy) | 1.96, 1.99, 0.99 |
| FEM P2 orders (max, L², energy) | 3.02, 3.04, 2.02 |
| Verification report | 34 PASS (FEM env) / 29 PASS + 5 SKIPPED (pip env) |
| AI evaluation | 13/13 results match the critiques |

**Before sharing:** commit, then rerun `run_verification.py`, `run_ai_evaluation.py` and
`build_dashboard.py`. Otherwise the reports cite a commit hash ending in `-dirty`.
Determinism check: run `make_plots.py` twice and compare checksums. The PNGs are
byte-identical, because the PNG metadata is blanked and there is no randomness.

---

## Part 3 — Architecture and data flow

```
            src/checks.py  (input validation, NonFiniteResultError)
                 │ used by every solver
 src/integrators.py ─┬─ src/orbit.py
                     └─ src/oscillator.py        src/heat1d.py      src/poisson.py   src/poisson_fem.py (optional)
                                   │                   │                 │                 │
                     tests/test_*.py (pytest: correctness, invalid inputs, convergence order)
                                   │
 scripts/run_poisson_study.py ──► results/poisson_{fd,fem}.json   (measured data only)
 scripts/run_verification.py  ──► reports/verification_report.*   (uses src/verification.py)
 scripts/run_ai_evaluation.py ──► reports/ai_evaluation.*         (uses ai_tasks/evaluate.py → grader.py → sandbox.py)
 scripts/make_plots.py        ──► figures/*.png                   (reads results/*.json for Poisson)
 scripts/build_dashboard.py   ──► dashboard/index.html            (reads reports + results + figures; computes nothing)
```

Design rule: **compute in one place, display everywhere else.** The dashboard and the
Poisson plots cannot show a number that a script did not measure.

---

## Part 4 — File-by-file: what you must be able to explain

### `src/checks.py`
- `require_positive`, `require_int_at_least`, …: fail at the *entry* of a solver, with the
  parameter named. Why it matters: a negative dt silently integrates backwards and returns
  a believable array.
- Why bool is rejected: `True` is an `int` in Python. `n_steps=True` is a bug, not 1.
- `NonFiniteResultError`: raised instead of returning NaN/inf. One check at the end is
  enough, because NaN propagates and cannot silently "recover".

### `src/integrators.py`
Be ready to write all three update formulas on a whiteboard, and to say why Verlet uses one
force evaluation per step (it reuses `a` from the previous step).

### `src/orbit.py`
- Vis-viva gives the periapsis speed. The e < 1 check rejects unbound orbits, which have no
  period.
- `measure_period`: interpolate the zero crossing → sub-step accuracy.
- `endpoint_error`: with dt = T/N the exact answer returns to the start, so no reference
  trajectory is needed.

### `src/oscillator.py`
Three branches. Know the overdamped A and B (two linear equations). Know dE/dt = −2ζω₀v².
`solve_scipy` checks `sol.success`, because `solve_ivp` returns a partial result on failure
instead of raising.

### `src/heat1d.py`
`amplification_factor`, `mode_amplitude` (exact projection by discrete orthogonality), and the
`perturbation` argument. Be able to explain why this test is deterministic and the old
roundoff-seeded one was not.

### `src/poisson.py`
Kronecker-sum matrix; `discrete_exact_fd` (the eigenvector trick); the three grid norms.
Know why FD's "energy" order is 2 here (supercloseness on a uniform grid) and why that does
not carry over to general meshes.

### `src/poisson_fem.py`
Gmsh: rectangle → physical group (dolfinx only imports tagged entities) → mesh size →
`model_to_mesh`. FEniCSx: function space, UFL forms, Dirichlet BC on exterior facets,
assembly with lifting, PETSc LU, residual check, error integrals against the exact UFL
expression. All imports sit inside functions, so the module imports fine without FEniCSx.
`gmsh.finalize()` is in a `finally` block, because Gmsh holds global state.

### `src/verification.py`
- `observed_order` returns both pairwise and fitted orders. It rejects zero/NaN errors with a
  clear message.
- `run_check`: SKIPPED if a dependency is missing (the function is never called), ERROR on
  exception, FAIL if the value is NaN even when the comparison said True.
- `VerificationReport.overall()`: FAIL > ERROR > PASS. All-skipped gives SKIPPED, never
  PASS.
- `reproducibility_metadata()`: Python version, platform, package versions, git commit with
  a `-dirty` flag.

### `ai_tasks/sandbox.py` and `ai_tasks/evaluate.py`
Know the protection table in `ai_tasks/README.md` and especially the "does NOT protect"
list. `evaluate.py` turns pytest's FAILED/ERROR lines into criteria and scores them by the
rubric rules.

### Tests worth knowing by name
- `test_mode_growth_matches_von_neumann_prediction`: verifies the stability analysis itself.
- `test_solver_matches_exact_discrete_solution`: separates linear-algebra error from
  discretisation error.
- `test_missing_dependency_is_never_a_pass`.
- `test_flawed_answer_fails_expected_criteria`: tests the graders.
- `test_candidate_does_not_see_grader_environment`: secret leakage.

---

## Part 5 — Engineering decisions (the "why" questions)

| Decision | Why | Alternative and its cost |
|---|---|---|
| Check convergence *order*, not just error size | A small error can be luck or a well-chosen test case; the right order shows the method is implemented as designed | — |
| Manufactured solution for Poisson | gives an exact answer for any operator; boundary data consistent by construction | real problems have no exact answer, so you are left with only self-convergence |
| Sparse **direct** solver (SuperLU, PETSc LU) | no iteration tolerance to confuse with discretisation error | iterative (CG + AMG) scales better for big 3D problems |
| Deterministic perturbation in the heat test | blow-up time no longer depends on roundoff; growth checkable to 10⁻¹⁴ | roundoff seeding: machine-dependent, untestable precisely |
| SKIPPED is a separate status | a missing FEM library must never look like a passing FEM simulation | treating skip as pass would show green CI for code that never ran |
| FEM optional, imports inside functions | core repo installs with pip in seconds; FEM needs conda + MPI | making FEM mandatory would make "clean clone → pytest" fragile |
| Candidate code in a subprocess, JSON results | hang/crash/memory protection; pickle could execute code | in-process import: a `while True` freezes the grader; `os.environ` leaks secrets |
| Tolerances from measurements of *every* accepted method | Task 4 showed that FD-only measurement would reject valid FEM | — |
| Dashboard computes nothing, and is gated on PASS | it cannot display fabricated numbers, or show a failing result as finished | a live dashboard would have to re-implement verification logic |
| Self-contained HTML with embedded PNGs | opens offline, attaches to an email, no server | relative image links break when the file is moved |
| Figures deterministic (blank PNG metadata) | `git diff` only changes when results change | timestamps in PNGs make every rerun a "change" |

---

## Part 6 — Stories to tell (real things that happened while building)

Interviewers remember concrete stories. All of these really happened in this repo.

1. **The vacuous test.** The first Von Neumann test for r = 0.4 ran 125 steps. The predicted
   amplitude was 10⁻³⁴, below roundoff, yet it "passed" because `pytest.approx` silently adds
   `abs=1e-12`. The independent verification script, which used its own relative check,
   reported FAIL. The fix: 20 steps, ε = 10⁻³ and an explicit `abs=0`. *Lesson:* a test that
   cannot fail is not a test. Cross-check with a second implementation.
2. **The unfair tolerance.** Task 4's accuracy tolerance was first set from the FD reference
   (error 8 × 10⁻⁴ V → limit 2 × 10⁻³ V). A second reference using P1 FEM, which the prompt
   allows, has error 2.4 × 10⁻³ V and failed. The FEM was not wrong: it converges at exactly
   order 2, at a constant 3.0× the FD error. The tolerance was wrong. *Lesson:* calibrate a
   rubric on every acceptable method before grading anyone.
3. **The cheat detector that isn't one.** A candidate returning the closed-form formula
   fails C4 only because its error is *exactly* zero (log 0). The rubric now states that
   this needs human review. *Lesson:* do not claim the automated grader enforces more than
   it does.
4. **Environment friction.** Pinned numpy 2.1.3 cannot be installed on Python 3.14, and
   conda-forge has no scipy 1.15.3. Hence two environment specs, with honest labelling of
   which results came from which.
5. **NaN handling.** `observed_order` first raised an `ArithmeticError` subclass on NaN input
   while the test expected `ValueError`. It was resolved by deciding *semantics*: bad input
   is a `ValueError`, a computation that went non-finite is a `NonFiniteResultError`.

---

## Part 7 — Likely interview questions, with model answers

### Numerical methods
**Q: Why is forward Euler bad for orbits even with a small dt?**
For an oscillatory linear system its amplification factor has modulus √(1 + ω²dt²) > 1, so
energy grows every step. A smaller dt only slows the growth. It never stops it.

**Q: RK4 is 4th order and Verlet 2nd. Why would anyone use Verlet?**
Verlet is symplectic. Its energy error stays bounded over very long runs, while RK4's error
drifts secularly. Over 100 orbits here, RK4 is still better (9 × 10⁻⁵ vs 3 × 10⁻³), but its
drift keeps growing. For molecular dynamics over 10⁹ steps, the bounded error wins. Verlet
is also cheaper: one force evaluation per step instead of four.

**Q: Your RK4 slope is 4.15, not 4. Is something wrong?**
No. Pairwise orders go 4.24 → 4.13 → 4.07: we are approaching the asymptotic range from
above, because higher-order error terms still contribute at the coarser steps. At much
smaller dt, roundoff would take over and the slope would flatten. You pick a dt range
between those two effects.

**Q: What does "observed order" mean and how do you compute it?**
If e ≈ C·hᵖ then p = log(e₁/e₂)/log(h₁/h₂) for one refinement, or the least-squares slope of
log e vs log h overall. Report both: the pairwise values show whether p has settled.

**Q: Derive the FTCS stability limit.**
Substitute uⱼⁿ = Gⁿ sin(mπj/N) into the update. You get G = 1 − 4r sin²(mπ/2N). |G| ≤ 1 for
all m requires r ≤ 1/2 (worst case sin² → 1).

**Q: What is the 2D version, and where does it show up in this repo?**
G = 1 − 4r(sin²a + sin²b), so the worst case is 1 − 8r ⇒ r ≤ 1/4. Task 4's flawed answer #4
uses the 1D limit r = 1/2 in 2D and blows up (G ≈ −3).

**Q: What is the method of manufactured solutions?**
Choose the exact solution first, apply the operator to get the source term, and solve with
that source. Then you know the exact answer, and can measure error and convergence order
for any equation, including ones with no natural closed-form solution.

**Q: Why does P1 FEM converge at order 2 in L² but order 1 in the energy norm?**
Céa's lemma gives energy error ≤ best approximation error, which is O(h) for piecewise
linears, because gradients of P1 functions are piecewise constant. Aubin–Nitsche duality
gains one extra order in L². Measured: 0.99 and 1.99.

**Q: What is the energy norm here?**
‖e‖_E = √a(e, e) = ‖∇e‖_{L²}, the norm induced by the bilinear form. It is the natural norm
for the Galerkin error, since Galerkin minimises it.

**Q: Why are your FD energy-norm errors O(h²) when FEM P1 is O(h)?**
They are different quantities. The FD "energy" is a grid norm of nodal differences. On a
uniform grid with this smooth solution, the nodal error is itself smooth, (π²h²/12)·u, so its
differences are O(h²) (supercloseness). The FEM norm integrates the true gradient error,
including the piecewise-constant gradient of the interpolant.

**Q: How do you know your linear solver isn't hiding errors?**
Three ways. (1) The relative residual is ~10⁻¹³. (2) For FD, the computed solution matches
the exact solution of the *discrete* system to 9 × 10⁻¹⁵ (eigenvector trick). (3) Direct LU,
so there is no iteration tolerance.

**Q: Why use the exact u (a UFL expression) and not its interpolant in error integrals?**
The interpolant has its own O(hᵖ⁺¹) error, which would contaminate the measurement. A
quadrature degree of 2p + 6 keeps quadrature error negligible.

**Q: Your FEM meshes are unstructured; what does that do to the convergence study?**
h does not halve exactly (h_max: 0.254, 0.121, 0.069, 0.030 …), so pairwise orders are noisy.
Fit against the *measured* h_max, not the target size, and allow a wider band (±0.2–0.4).

**Q: Is RK4 stable for the stiff overdamped oscillator?**
Only if dt·|s_fast| ≲ 2.8. At ζ = 4, |s₂| ≈ 49, dt = 0.01 → 0.49: fine. For ζ = 1000 you would
switch to an implicit method (Radau, BDF).

### Verification and engineering
**Q: Verification vs validation?**
Verification: are we solving the equations right (code against math)? Validation: are we
solving the right equations (model against experiment)? This repo does only verification,
and the README says so.

**Q: Why is a missing dependency SKIPPED and not PASS or FAIL?**
PASS would claim a simulation ran when it did not. FAIL would claim the physics is wrong. The
honest statement is "not verified in this environment", and the summary lists the skips.

**Q: Why is a NaN measurement always FAIL even if the comparison returns True?**
Because NaN comparisons are a trap: `not (nan > tol)` is True. `run_check` enforces
finiteness separately so a NaN can never become a PASS.

**Q: How do you make plots reproducible?**
No randomness; plotted data is read from JSON written by the study script; PNG metadata is
blanked. Two runs give byte-identical files.

### AI evaluation
**Q: How do you design a rubric?**
One verifiable answer. Criteria that are independent and all-or-nothing, with point values
and partial-credit rules fixed before grading. At least one physics criterion that needs no
reference (conservation, maximum principle, bounds), plus an accuracy criterion against an
independent reference. Tolerances calibrated on every acceptable method, then checked
against plausible wrong answers.

**Q: Why have both physics checks and accuracy checks?**
Physics checks transfer to problems without exact solutions. But Task 4's wrong-source
answer is physically consistent: positive, symmetric, bounded, smooth. Only the accuracy
check catches it. Each catches what the other misses.

**Q: What makes a good flawed answer?**
It runs, has the right interface, is mostly correct code, and the bug is a single
plausible conceptual error: units, sign, boundary condition, or stability limit. The
comment in the code repeats the wrong reasoning, as a real model would.

**Q: How would you grade a model answer you've never seen?**
Run the grader first for objective criteria. Then read the code for the human-review rules
(e.g. no closed form, the required method). Then write a critique: what the error is, why it
is wrong physically and numerically, and which criterion caught it.

**Q: Is your sandbox secure?**
No, and the docs say so. It protects against accidents: hangs, memory blow-ups, environment
leakage, stdout corruption, pickle execution. Adversarial code can still read files and use
the network as the same user. Real isolation needs a container/VM with no network, a
read-only FS, an unprivileged user and resource caps.

**Q: How did you test the graders?**
References must score 10/10. Each flawed answer must fail exactly the documented criteria
with a diagnostic message. Adversarial candidates (hang, crash, missing function, stdout
spam, closed-form cheat) must be handled. All of it runs in CI.

---

## Part 8 — Live demo script (about 4 minutes)

```bash
pytest -q                                                    # 110 passed, 1 skipped (or 117 in FEM env)
cd ai_tasks/task_04_poisson_fem
CANDIDATE=flawed_answers/flawed_03_units.py pytest grader.py -q --tb=line
#  -> C3, C4, C5 fail; the C5 message shows max phi ~1e4 V > 2.47 V bound
CANDIDATE=flawed_answers/flawed_02_source_term.py pytest grader.py -q --tb=line
#  -> passes physics (C5) but fails accuracy and order: "consistent but wrong equation"
cd ../.. && python scripts/run_verification.py               # Overall: PASS ...
# open dashboard/index.html, toggle L2 / energy / max, hover points
```
Narrate one sentence per step. If something fails live, that is fine: read the error
message out loud and explain what it means.

---

## Part 9 — Limitations and "what I would do next"

Say these before you are asked:
- **No validation** against experimental data.
- FEM convergence on **unstructured meshes** is noisier; a structured-mesh study would give
  cleaner orders.
- Runtimes are **single measurements** on one machine. A benchmark would repeat runs and
  report spread.
- The sandbox is **not a security boundary**.
- The **FEM CI job is defined but has not been observed running on GitHub**.

Next steps, if asked:
- iterative solvers (CG + AMG) with a solver-tolerance study;
- a problem with a singularity (L-shaped domain), where the order drops to 2/3 and adaptive
  refinement matters;
- Richardson extrapolation for problems without an exact solution;
- containerised grading.

---

## Part 10 — Self-check before the interview

- [ ] I rebuilt everything from a clean clone and got the numbers in Part 2.3.
- [ ] I can derive: Euler order, Verlet update, overdamped A/B, FTCS G, 5-point λ_h, the
      Poisson weak form.
- [ ] I can state Céa's lemma and Aubin–Nitsche in one sentence each.
- [ ] I can explain every line of `checks.py`, `verification.py` and `sandbox.py`.
- [ ] I can explain each of the five Task 4 flawed answers and which criteria catch them.
- [ ] I can tell Part 6's stories 1 and 2 in under a minute each.
- [ ] I can list five limitations without looking.
- [ ] I committed the changes, regenerated the reports (no `-dirty` hash), and pushed.
- [ ] I checked whether the GitHub Actions runs (both jobs) passed, and updated the README
      "executed" table with what actually happened.
