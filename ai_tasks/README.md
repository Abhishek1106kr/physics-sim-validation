# AI-training tasks

Three physics/numerics tasks of the kind used to train and evaluate AI models. Each one has a
single verifiable answer, an automated grader, and a deliberately flawed model answer that
shows what the rubric is built to catch.

## Files in each task folder

| File | Purpose |
|---|---|
| `prompt.md` | The task exactly as given to a model: fixed parameters, units, required function signature and return format. |
| `reference_solution.py` | A correct, runnable solution. Must score 10/10. |
| `rubric.md` | Pass/fail criteria with explicit numerical tolerances and point values. Partial-credit rules are fixed **before** any grading. |
| `grader.py` | pytest grader. Computes ground truth **analytically** (never from candidate code), imports the candidate, and checks it criterion by criterion. Tests are named `test_c1_…`, `test_c2_…` to match the rubric. |
| `flawed_model_answer.py` | A plausible but wrong answer with planted errors. It runs without crashing and looks reasonable on a quick read. |
| `critique.md` | Names each error, explains why it is wrong physically and numerically, and shows which rubric criteria catch it. |

## Running a grader

```bash
cd ai_tasks/task_01_orbit_period
pytest grader.py                                    # grades reference_solution.py
CANDIDATE=flawed_model_answer.py pytest grader.py   # grades any other file
```

On Windows PowerShell: `$env:CANDIDATE="flawed_model_answer.py"; pytest grader.py`.

`tests/test_ai_tasks.py` runs every grader against both files in CI. It checks that each
reference passes every criterion and each flawed answer fails exactly the criteria its
critique says it fails.

## The three tasks

| Task | Physics | Planted error(s) | Criteria failed |
|---|---|---|---|
| 01 orbit period | Earth satellite, Kepler's 3rd law | km returned as m (×1000 scale error); forward Euler → 1.6 % energy drift, period 0.9 % long | C2, C3, C4 |
| 02 damped oscillator | x'' + 2ζω₀x' + ω₀²x = 0 | sign error on damping → energy grows ×10¹¹ | C2, C3 |
| 03 heat stability | FTCS heat equation | dt gives r = 0.75 > 0.5 → blow-up to 10³⁵ °C | C2, C3, C4 |

## Design principles

- **Independent ground truth.** Graders use closed-form physics (vis-viva, Kepler's law,
  analytic ODE/PDE solutions), so a bug shared by the reference and the candidate cannot hide.
- **Physics checks plus accuracy checks.** Each task has a criterion that needs no exact
  solution (energy conservation, dissipation, maximum principle) and one that does. The
  physics check is the one that generalises to problems without closed forms.
- **Tolerances with margin.** Each tolerance is set well above what a correct method reaches
  and far below what a wrong one produces. The rubrics state the numbers behind each choice.
