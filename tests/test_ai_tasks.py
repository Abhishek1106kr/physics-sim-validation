"""Test the AI-task graders themselves.

1. Every reference solution must pass every criterion (10/10).
2. Every flawed answer must fail *exactly* the criteria its critique lists,
   and so get exactly the score the README and critique quote.
3. Adversarial candidates (crash, missing function, stdout noise, closed-form
   cheat) must be handled without crashing or hanging the grader.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "ai_tasks"))
from evaluate import FLAWED, POINTS, REFERENCES, run_grader  # noqa: E402

CANDIDATES = Path(__file__).parent / "candidates"
TASK4 = "task_04_poisson_fem"


def test_points_add_up_to_ten():
    assert all(sum(p.values()) == 10 for p in POINTS.values())


@pytest.mark.parametrize("task, candidate", REFERENCES)
def test_reference_passes_all_criteria(task, candidate):
    r = run_grader(task, candidate)
    assert (r.failed, r.errored) == (set(), set()), r.messages
    assert r.score == 10


@pytest.mark.parametrize("task, candidate", sorted(FLAWED))
def test_flawed_answer_fails_expected_criteria(task, candidate):
    expected_failures, expected_score = FLAWED[(task, candidate)]
    r = run_grader(task, candidate)
    assert r.errored == set(), "a flawed answer should fail criteria, not crash the grader"
    assert r.failed == expected_failures, r.messages
    assert r.score == expected_score
    assert all(r.messages[c] for c in r.failed), "every failure must carry a diagnostic message"


@pytest.mark.parametrize("candidate", ["crashes.py", "no_function.py"])
def test_broken_candidate_scores_zero_without_crashing_grader(candidate):
    r = run_grader(TASK4, CANDIDATES / candidate)
    assert r.errored == set(POINTS[TASK4])  # every criterion reported as ERROR, none as pass
    assert r.score == 0


def test_stdout_noise_does_not_corrupt_results():
    r = run_grader(TASK4, CANDIDATES / "prints_noise.py")
    assert (r.failed, r.errored) == (set(), set())


def test_closed_form_cheat_does_not_get_full_marks():
    # Documented limitation (rubric.md): caught here only because its error is exactly 0.
    assert run_grader(TASK4, CANDIDATES / "closed_form.py").score < 10
