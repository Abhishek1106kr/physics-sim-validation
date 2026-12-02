"""Run untrusted candidate code in a separate, time-limited Python process.

Graders never import candidate code into their own process. Instead they call
`run_candidate`, which:

  - starts a fresh interpreter in isolated mode (`python -I`: ignores
    PYTHONPATH, user site-packages and the current directory),
  - runs it in an empty temporary working directory,
  - passes a minimal environment (no API keys, tokens or other secrets from
    the grader's environment),
  - limits CPU time and address space with POSIX rlimits (Linux/macOS),
  - kills the whole process group if it exceeds the wall-clock timeout,
  - receives results only as JSON data (never pickle, which can execute code).

THIS IS NOT A SECURITY SANDBOX. The candidate still runs as the same user and
can read files, open network connections, and so on. It protects the grader
against *accidents* (infinite loops, memory blow-ups, stray prints, crashes).
For genuinely untrusted submissions, run the whole grader inside an isolated
container or VM with no network, a read-only filesystem except a scratch
directory, an unprivileged user, and CPU/memory/process limits, for example:

    docker run --rm --network none --read-only --tmpfs /tmp \
        --memory 2g --cpus 1 --pids-limit 64 --user 65534:65534 \
        -v "$PWD:/work:ro" -w /work/ai_tasks/task_04_poisson_fem \
        <image-with-numpy-scipy-pytest> pytest grader.py

See ai_tasks/README.md, "Executing candidate code safely".
"""

import json
import os
import signal
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

# Runs inside the child process. Loads the candidate file as a module, calls
# the requested function once per argument tuple, and writes JSON to out_path.
# Writing to a file (not stdout) means candidate print() calls cannot corrupt
# the result.
_DRIVER = r"""
import importlib.util, json, sys
import numpy as np

path, func_name, calls_json, out_path = sys.argv[1:5]

def to_json(obj):
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, (np.floating, np.integer, np.bool_)):
        return obj.item()
    if isinstance(obj, (list, tuple)):
        return [to_json(o) for o in obj]
    if isinstance(obj, dict):
        return {str(k): to_json(v) for k, v in obj.items()}
    return obj

spec = importlib.util.spec_from_file_location("candidate", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
func = getattr(module, func_name)
results = []
for args in json.loads(calls_json):
    # Lists from JSON become arrays (e.g. a time grid passed to simulate(t)).
    args = [np.asarray(a, dtype=float) if isinstance(a, list) else a for a in args]
    results.append(to_json(func(*args)))
with open(out_path, "w") as fh:
    json.dump(results, fh)  # NaN/inf are written as JSON extensions NaN/Infinity
"""


@dataclass
class CandidateRun:
    ok: bool
    results: list | None  # one entry per call, JSON-decoded (lists, floats, dicts)
    error: str  # empty when ok


def _limit_resources(cpu_seconds: int, memory_bytes: int):
    """Return a preexec_fn that applies rlimits in the child (POSIX only)."""

    def apply():
        import resource

        resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds))
        resource.setrlimit(resource.RLIMIT_AS, (memory_bytes, memory_bytes))

    return apply


def run_candidate(
    candidate: Path,
    func_name: str,
    calls: list[tuple] = ((),),
    timeout_s: float = 30.0,
    memory_mb: int = 4096,
) -> CandidateRun:
    """Call `func_name(*args)` for each args in `calls`, inside a child process.

    Returns CandidateRun(ok=False, error=...) for timeouts, crashes, missing
    functions or non-JSON results: the grader turns that into failed criteria
    instead of hanging or crashing itself.
    """
    candidate = Path(candidate).resolve()
    if not candidate.is_file():
        return CandidateRun(False, None, f"candidate file not found: {candidate}")

    with tempfile.TemporaryDirectory(prefix="candidate_") as workdir:
        out_path = Path(workdir) / "result.json"
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": workdir,
            "TMPDIR": workdir,
            # Single-threaded BLAS: keeps CPU-time limits meaningful and avoids
            # large per-thread virtual-memory reservations.
            "OMP_NUM_THREADS": "1",
            "OPENBLAS_NUM_THREADS": "1",
            "MKL_NUM_THREADS": "1",
            "MPLBACKEND": "Agg",
        }
        cmd = [sys.executable, "-I", "-c", _DRIVER, str(candidate), func_name,
               json.dumps([list(c) for c in calls]), str(out_path)]
        posix = os.name == "posix"
        proc = subprocess.Popen(
            cmd,
            cwd=workdir,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=posix,  # own process group, so we can kill children too
            preexec_fn=_limit_resources(int(timeout_s) + 1, memory_mb * 2**20) if posix else None,
        )
        try:
            _, stderr = proc.communicate(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            if posix:
                os.killpg(proc.pid, signal.SIGKILL)
            else:
                proc.kill()
            proc.communicate()
            return CandidateRun(False, None, f"timeout: candidate ran longer than {timeout_s} s")

        if proc.returncode != 0:
            tail = "\n".join(stderr.strip().splitlines()[-5:])
            return CandidateRun(False, None, f"candidate exited with code {proc.returncode}:\n{tail}")
        try:
            return CandidateRun(True, json.loads(out_path.read_text()), "")
        except (OSError, ValueError) as exc:
            return CandidateRun(False, None, f"could not read candidate result: {exc}")
