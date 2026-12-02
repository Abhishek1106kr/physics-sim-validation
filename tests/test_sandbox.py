"""Test the candidate runner (ai_tasks/sandbox.py) directly, with short timeouts."""

import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "ai_tasks"))
from sandbox import run_candidate  # noqa: E402

CANDIDATES = Path(__file__).parent / "candidates"
REF = Path(__file__).parent.parent / "ai_tasks" / "task_04_poisson_fem" / "reference_solution.py"


def test_infinite_loop_is_killed_by_timeout():
    start = time.perf_counter()
    run = run_candidate(CANDIDATES / "hangs.py", "solve_poisson", [(8,)], timeout_s=2)
    assert not run.ok and "timeout" in run.error
    assert time.perf_counter() - start < 10  # killed promptly, not after the CPU limit drift


def test_exception_is_reported():
    run = run_candidate(CANDIDATES / "crashes.py", "solve_poisson", [(8,)], timeout_s=20)
    assert not run.ok and "candidate bug" in run.error


def test_missing_file_is_reported():
    run = run_candidate(CANDIDATES / "does_not_exist.py", "f", timeout_s=5)
    assert not run.ok and "not found" in run.error


def test_results_come_back_as_plain_data():
    run = run_candidate(REF, "solve_poisson", [(4,), (8,)], timeout_s=30)
    assert run.ok, run.error
    assert len(run.results) == 2
    x, y, phi = run.results[1]
    assert len(x) == 9 and len(phi) == 9 and isinstance(phi[4][4], float)


def test_candidate_does_not_see_grader_environment(monkeypatch, tmp_path):
    # Secrets in the grader's environment must not leak into the candidate.
    monkeypatch.setenv("SECRET_TOKEN_FOR_TEST", "do-not-leak")
    spy = tmp_path / "spy.py"
    spy.write_text("import os\ndef f():\n    return os.environ.get('SECRET_TOKEN_FOR_TEST')\n")
    run = run_candidate(spy, "f", timeout_s=20)
    assert run.ok, run.error
    assert run.results == [None]


@pytest.mark.skipif(sys.platform == "win32", reason="rlimits are POSIX-only")
def test_memory_limit_stops_runaway_allocation(tmp_path):
    hog = tmp_path / "hog.py"
    hog.write_text("def f():\n    return len(bytearray(8 * 1024**3))\n")  # 8 GiB
    run = run_candidate(hog, "f", timeout_s=20, memory_mb=1024)
    assert not run.ok and "MemoryError" in run.error
