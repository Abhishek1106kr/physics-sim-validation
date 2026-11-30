"""Check the AI-task graders themselves: the reference must pass everything, and
each flawed answer must fail exactly the criteria its critique.md lists.

Each grader runs in a separate pytest subprocess, exactly as a user would run it.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

TASKS = Path(__file__).parent.parent / "ai_tasks"

# task folder -> rubric criteria the flawed answer is expected to fail
EXPECTED_FAILURES = {
    "task_01_orbit_period": {"c2", "c3", "c4"},
    "task_02_damped_oscillator": {"c2", "c3"},
    "task_03_heat_stability": {"c2", "c3", "c4"},
}


def run_grader(task: str, candidate: str) -> set[str]:
    """Run grader.py on a candidate file; return the set of failed criteria (e.g. {'c2'})."""
    env = {**os.environ, "CANDIDATE": candidate}
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "grader.py", "-q", "-rf", "-p", "no:cacheprovider"],
        cwd=TASKS / task,
        env=env,
        capture_output=True,
        text=True,
    )
    # Summary lines look like: "FAILED grader.py::test_c2_period_matches_kepler - ..."
    failed = set()
    for line in proc.stdout.splitlines():
        if line.startswith("FAILED grader.py::test_"):
            failed.add(line.split("::test_")[1].split("_")[0])
    if proc.returncode not in (0, 1):  # 1 = some tests failed; anything else is an error
        pytest.fail(f"grader crashed:\n{proc.stdout}\n{proc.stderr}")
    return failed


@pytest.mark.parametrize("task", sorted(EXPECTED_FAILURES))
def test_reference_passes_all_criteria(task):
    assert run_grader(task, "reference_solution.py") == set()


@pytest.mark.parametrize("task", sorted(EXPECTED_FAILURES))
def test_flawed_answer_fails_expected_criteria(task):
    assert run_grader(task, "flawed_model_answer.py") == EXPECTED_FAILURES[task]
