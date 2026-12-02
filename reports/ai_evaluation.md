# AI evaluation report

Graded 13 candidate files by running each task's `grader.py`. **13/13** results match the scores documented in the critiques.

- Generated (UTC): 2026-12-02T10:18:51+00:00, commit `d3f80acc01cd1bfe174189c7bed55b6ee34523b3-dirty`

| Task | Candidate | Kind | Score | Criteria | Matches critique |
|---|---|---|---|---|---|
| task_01_orbit_period | `reference_solution.py` | reference | 10/10 | C1:PASS C2:PASS C3:PASS C4:PASS | yes |
| task_02_damped_oscillator | `reference_solution.py` | reference | 10/10 | C1:PASS C2:PASS C3:PASS | yes |
| task_03_heat_stability | `reference_solution.py` | reference | 10/10 | C1:PASS C2:PASS C3:PASS C4:PASS | yes |
| task_04_poisson_fem | `reference_solution.py` | reference | 10/10 | C1:PASS C2:PASS C3:PASS C4:PASS C5:PASS | yes |
| task_04_poisson_fem | `reference_solution_fem.py` | reference | 10/10 | C1:PASS C2:PASS C3:PASS C4:PASS C5:PASS | yes |
| task_01_orbit_period | `flawed_model_answer.py` | flawed | 1/10 | C1:PASS C2:FAIL C3:FAIL C4:FAIL | yes |
| task_02_damped_oscillator | `flawed_model_answer.py` | flawed | 1/10 | C1:PASS C2:FAIL C3:FAIL | yes |
| task_03_heat_stability | `flawed_model_answer.py` | flawed | 1/10 | C1:PASS C2:FAIL C3:FAIL C4:FAIL | yes |
| task_04_poisson_fem | `flawed_answers/flawed_01_boundary_conditions.py` | flawed | 1/10 | C1:PASS C2:FAIL C3:FAIL C4:FAIL C5:FAIL | yes |
| task_04_poisson_fem | `flawed_answers/flawed_02_source_term.py` | flawed | 5/10 | C1:PASS C2:PASS C3:FAIL C4:FAIL C5:PASS | yes |
| task_04_poisson_fem | `flawed_answers/flawed_03_units.py` | flawed | 3/10 | C1:PASS C2:PASS C3:FAIL C4:FAIL C5:FAIL | yes |
| task_04_poisson_fem | `flawed_answers/flawed_04_unstable_relaxation.py` | flawed | 3/10 | C1:PASS C2:PASS C3:FAIL C4:FAIL C5:FAIL | yes |
| task_04_poisson_fem | `flawed_answers/flawed_05_sign_convention.py` | flawed | 3/10 | C1:PASS C2:PASS C3:FAIL C4:FAIL C5:FAIL | yes |

## Grader messages for failed criteria

- `flawed_model_answer.py` C2: AssertionError: period 7170.3 s vs exact 7108.1 s
- `flawed_model_answer.py` C3: AssertionError: a = 8019 vs exact 7.99e+06 m
- `flawed_model_answer.py` C4: AssertionError: energy drift 1.64e-02
- `flawed_model_answer.py` C2: AssertionError: energy increased by 1.74e+09 of E0 in one sample
- `flawed_model_answer.py` C3: AssertionError: max |x - exact| = 1.24e+04 m
- `flawed_model_answer.py` C2: AssertionError: r = alpha dt / dx^2 = 0.749 > 0.5 (FTCS unstable)
- `flawed_model_answer.py` C3: AssertionError: max u = 2.34e+35 C exceeds initial max 92 C
- `flawed_model_answer.py` C4: AssertionError: max |u - exact| = 2.34e+35 C
- `flawed_answers/flawed_01_boundary_conditions.py` C2: AssertionError: n=16: |phi| on grounded boundary reaches 1.08 V
- `flawed_answers/flawed_01_boundary_conditions.py` C3: AssertionError: n=32: max |phi - phi_exact| = 1.09 V (limit 0.005 V)
- `flawed_answers/flawed_01_boundary_conditions.py` C4: AssertionError: observed order -0.00 not in [1.7, 2.3] (errors [1.08432971 1.08882139 1.0899533 ])
- `flawed_answers/flawed_01_boundary_conditions.py` C5: AssertionError: n=16: phi(x,y) != phi(y,x) by 1.08 V
- `flawed_answers/flawed_02_source_term.py` C3: AssertionError: n=32: max |phi - phi_exact| = 0.5 V (limit 0.005 V)
- `flawed_answers/flawed_02_source_term.py` C4: AssertionError: observed order -0.00 not in [1.7, 2.3] (errors [0.49839052 0.49959821 0.49989959])
- `flawed_answers/flawed_03_units.py` C3: AssertionError: n=32: max |phi - phi_exact| = 1e+04 V (limit 0.005 V)
- `flawed_answers/flawed_03_units.py` C4: AssertionError: observed order 0.00 not in [1.7, 2.3] (errors [10031.1896444  10007.03577679 10001.0082181 ])
- `flawed_answers/flawed_03_units.py` C5: AssertionError: n=16: max phi = 1e+04 V exceeds maximum-principle bound 2.467 V
- `flawed_answers/flawed_04_unstable_relaxation.py` C3: AssertionError: n=32: max |phi - phi_exact| = nan V (limit 0.005 V)
- `flawed_answers/flawed_04_unstable_relaxation.py` C4: AssertionError: errors not usable: [nan nan nan]
- `flawed_answers/flawed_04_unstable_relaxation.py` C5: AssertionError: n=16: non-finite potential
- `flawed_answers/flawed_05_sign_convention.py` C3: AssertionError: n=32: max |phi - phi_exact| = 2 V (limit 0.005 V)
- `flawed_answers/flawed_05_sign_convention.py` C4: AssertionError: observed order 0.00 not in [1.7, 2.3] (errors [2.00321896 2.00080358 2.00020082])
- `flawed_answers/flawed_05_sign_convention.py` C5: AssertionError: n=16: min phi = -1 V < 0 (positive source)
