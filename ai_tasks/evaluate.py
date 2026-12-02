"""Run a task's grader on a candidate file and score it by the rubric.

Shared by tests/test_ai_tasks.py (which checks the graders) and
scripts/run_ai_evaluation.py (which writes the AI evaluation report).
Each grader runs as its own pytest subprocess, exactly as a user would run it.
"""

import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

TASKS = Path(__file__).resolve().parent
GRADER_TIMEOUT_S = 180  # whole pytest run of one grader (the candidate has its own, shorter limit)

# Points per criterion, copied from each task's rubric.md.
POINTS = {
    "task_01_orbit_period": {"c1": 1, "c2": 3, "c3": 3, "c4": 3},
    "task_02_damped_oscillator": {"c1": 1, "c2": 4, "c3": 5},
    "task_03_heat_stability": {"c1": 1, "c2": 3, "c3": 3, "c4": 3},
    "task_04_poisson_fem": {"c1": 1, "c2": 2, "c3": 3, "c4": 2, "c5": 2},
}

REFERENCES = [
    ("task_01_orbit_period", "reference_solution.py"),
    ("task_02_damped_oscillator", "reference_solution.py"),
    ("task_03_heat_stability", "reference_solution.py"),
    ("task_04_poisson_fem", "reference_solution.py"),
    ("task_04_poisson_fem", "reference_solution_fem.py"),
]

# (task, candidate) -> (criteria it must fail, resulting score out of 10), as documented
# in each critique.md.
FLAWED = {
    ("task_01_orbit_period", "flawed_model_answer.py"): ({"c2", "c3", "c4"}, 1),
    ("task_02_damped_oscillator", "flawed_model_answer.py"): ({"c2", "c3"}, 1),
    ("task_03_heat_stability", "flawed_model_answer.py"): ({"c2", "c3", "c4"}, 1),
    ("task_04_poisson_fem", "flawed_answers/flawed_01_boundary_conditions.py"): ({"c2", "c3", "c4", "c5"}, 1),
    ("task_04_poisson_fem", "flawed_answers/flawed_02_source_term.py"): ({"c3", "c4"}, 5),
    ("task_04_poisson_fem", "flawed_answers/flawed_03_units.py"): ({"c3", "c4", "c5"}, 3),
    ("task_04_poisson_fem", "flawed_answers/flawed_04_unstable_relaxation.py"): ({"c3", "c4", "c5"}, 3),
    ("task_04_poisson_fem", "flawed_answers/flawed_05_sign_convention.py"): ({"c3", "c4", "c5"}, 3),
}

_SUMMARY = re.compile(r"^(FAILED|ERROR) grader\.py::test_(c\d+)_\w*(?: - (.*))?$")


@dataclass
class GradeResult:
    task: str
    candidate: str
    failed: set[str] = field(default_factory=set)   # criterion ran, assertion failed
    errored: set[str] = field(default_factory=set)  # criterion could not run (crash/timeout)
    messages: dict[str, str] = field(default_factory=dict)  # criterion -> grader message

    @property
    def score(self) -> int:
        """All-or-nothing criteria; C1 failing or any ERROR means 0 (rubric rule)."""
        if self.errored or "c1" in self.failed:
            return 0
        return sum(p for c, p in POINTS[self.task].items() if c not in self.failed)


def run_grader(task: str, candidate: str | Path) -> GradeResult:
    """Run ai_tasks/<task>/grader.py on `candidate` (path relative to the task folder or absolute)."""
    env = {**os.environ, "CANDIDATE": str(candidate), "COLUMNS": "400"}  # wide: untruncated messages
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "grader.py", "-q", "-rfE", "--tb=no", "-p", "no:cacheprovider"],
        cwd=TASKS / task,
        env=env,
        capture_output=True,
        text=True,
        timeout=GRADER_TIMEOUT_S,
    )
    if proc.returncode not in (0, 1):  # 1 = some criteria failed/errored; anything else = pytest broke
        raise RuntimeError(f"grader crashed (exit {proc.returncode}):\n{proc.stdout}\n{proc.stderr}")
    result = GradeResult(task, str(candidate))
    for line in proc.stdout.splitlines():
        m = _SUMMARY.match(line.strip())
        if m:
            kind, crit, msg = m.groups()
            (result.failed if kind == "FAILED" else result.errored).add(crit)
            result.messages[crit] = (msg or "").strip()
    return result
