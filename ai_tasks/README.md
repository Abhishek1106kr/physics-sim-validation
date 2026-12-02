# AI-training tasks

Four physics/numerics tasks of the kind used to train and evaluate AI models. Each one has a
single verifiable answer, an automated grader, and deliberately flawed model answers that
show what the rubric is built to catch.

## Files in each task folder

| File | Purpose |
|---|---|
| `prompt.md` | The task exactly as given to a model: fixed parameters, units, required function signature and return format. |
| `reference_solution.py` | A correct, runnable solution. Must score 10/10. (Task 4 also has `reference_solution_fem.py`, a second, independent method.) |
| `rubric.md` | Pass/fail criteria with explicit numerical tolerances and point values. Partial-credit rules are fixed **before** any grading. |
| `grader.py` | pytest grader. Computes ground truth **analytically** (never from candidate code), runs the candidate in a sandboxed subprocess, and checks it criterion by criterion. Tests are named `test_c1_…`, `test_c2_…` to match the rubric. |
| `flawed_model_answer.py` / `flawed_answers/*.py` | Plausible but wrong answers with planted errors. They run without crashing and look reasonable on a quick read. |
| `critique.md` | Names each error, explains why it is wrong physically and numerically, and shows which rubric criteria catch it. |

Shared files: `sandbox.py` (runs candidate code), `evaluate.py` (runs a grader and scores the
result; used by the tests and by `scripts/run_ai_evaluation.py`).

## Running a grader

```bash
cd ai_tasks/task_04_poisson_fem
pytest grader.py                                                  # grades reference_solution.py
CANDIDATE=flawed_answers/flawed_03_units.py pytest grader.py      # grades any other file
```

On Windows PowerShell: `$env:CANDIDATE="flawed_model_answer.py"; pytest grader.py`.

`python scripts/run_ai_evaluation.py` (from the repo root) grades every reference and flawed
answer and writes `reports/ai_evaluation.md`.

## The four tasks

| Task | Physics | Planted error(s) | Criteria failed | Score |
|---|---|---|---|---|
| 01 orbit period | Earth satellite, Kepler's 3rd law | km returned as m (×1000 scale error); forward Euler → 1.6 % energy drift, period 0.9 % long | C2, C3, C4 | 1/10 |
| 02 damped oscillator | x'' + 2ζω₀x' + ω₀²x = 0 | sign error on damping → energy grows ×10¹¹ | C2, C3 | 1/10 |
| 03 heat stability | FTCS heat equation | dt gives r = 0.75 > 0.5 → blow-up to 10³⁵ °C | C2, C3, C4 | 1/10 |
| 04 Poisson / FEM | −∇²φ = s, grounded square, SI units | wrong BC (Neumann on two walls) | C2–C5 | 1/10 |
| | | wrong source (factor 2 dropped) | C3, C4 | 5/10 |
| | | cm grid with V/m² source (×10⁴) | C3, C4, C5 | 3/10 |
| | | explicit relaxation at the 1D limit r = ½ (2D needs ¼) | C3, C4, C5 | 3/10 |
| | | ∇²φ = s instead of −∇²φ = s | C3, C4, C5 | 3/10 |

## Testing the graders

`tests/test_ai_tasks.py` checks, on every CI run:
- every reference (including the second, FEM-based Task 4 reference) passes every criterion;
- every flawed answer fails **exactly** the documented criteria and gets exactly the
  documented score, and every failure carries a diagnostic message;
- adversarial candidates in `tests/candidates/` are handled: a crash or missing function
  gives ERROR on every criterion (score 0), not a grader crash; stdout spam does not
  corrupt results; a closed-form "cheat" does not get 10/10.

`tests/test_sandbox.py` checks the runner directly: an infinite loop is killed by the
timeout, exceptions are reported, the grader's environment variables (e.g. API tokens) are
not visible to the candidate, and a runaway allocation hits the memory limit.

Grader testing found a real flaw. The first Task 4 accuracy tolerance (2 × 10⁻³ V) was set
from the finite-difference reference alone. The valid P1 FEM reference has 2.4 × 10⁻³ V
error and would have failed. The tolerance is now 5 × 10⁻³ V (see `task_04/rubric.md`).

## Executing candidate code safely

Model-written code is **untrusted**. The graders never `import` it into their own process.
`sandbox.py`:

| Protection | How |
|---|---|
| Hangs | wall-clock timeout per task (10 s for Task 1, 30–60 s otherwise); the whole process group is killed |
| CPU / memory blow-ups | POSIX `RLIMIT_CPU` and `RLIMIT_AS` (4 GiB default) |
| Secret leakage via environment | the child gets a minimal environment (PATH, HOME=tempdir, thread limits); nothing else |
| Import hijacking | `python -I` (ignores PYTHONPATH, user site, current dir); runs in an empty temp dir |
| Result tampering / code execution via results | results returned as JSON written to a file; never pickle, never stdout |

**What it does NOT protect against:** the candidate runs as the same OS user. It can read
any file that user can read, open network connections, and spawn processes until a limit is
hit. For real untrusted submissions, run the whole grader inside a disposable container or
VM with:
- no network (`--network none`);
- a read-only root filesystem, plus a small writable tmpfs;
- an unprivileged user, a PID limit, and CPU/memory caps;
- no credentials mounted;

for example:

```bash
docker run --rm --network none --read-only --tmpfs /tmp --memory 2g --cpus 1 \
    --pids-limit 64 --user 65534:65534 -v "$PWD:/work:ro" \
    -w /work/ai_tasks/task_04_poisson_fem <image-with-numpy-scipy-pytest> pytest grader.py
```

(This command is documented guidance; it has not been run as part of this repo's CI.)

## Design principles

- **Independent ground truth.** Graders use closed-form physics (vis-viva, Kepler's law,
  analytic ODE/PDE solutions), so a bug shared by the reference and the candidate cannot hide.
- **Physics checks plus accuracy checks.** Each task has a criterion that needs no exact
  solution (energy conservation, dissipation, maximum principle, positivity, symmetry, an
  a-priori bound) and one that does. The physics check is the one that carries over to
  problems without closed forms. It is not sufficient on its own: Task 4's wrong-source
  answer passes every physics check.
- **Convergence as a diagnostic.** An observed order of ≈ 0 means "solving the wrong
  equation". The right order with a large error means "grid too coarse".
- **Tolerances with margin.** Each tolerance was set from measured errors of *every* accepted
  method, then checked against the planted errors. The rubrics state the numbers.
- **Limits stated honestly.** Rules that need human review (e.g. "do not return the closed
  form") are marked as such. The automated grader is not claimed to enforce them.
