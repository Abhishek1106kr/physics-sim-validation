"""Reusable verification utilities and structured PASS/FAIL/SKIPPED/ERROR reports.

Two layers:

1. Small pure functions that *measure* something (errors, observed order,
   drift of an invariant, residuals, bounds, runtime).
2. `run_check` + `VerificationReport`, which turn a measurement into an
   explicit status and export JSON / Markdown.

Status semantics (deliberately strict):
    PASS     the check ran and the measured value met its threshold
    FAIL     the check ran and the measured value did NOT meet its threshold
    SKIPPED  the check did not run because an optional dependency is missing;
             this is never counted as a pass
    ERROR    the check raised an exception (a bug, solver failure, NaN, ...)
"""

import importlib.metadata
import importlib.util
import json
import platform
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import numpy as np

from src.checks import require_finite_array

PASS, FAIL, SKIPPED, ERROR = "PASS", "FAIL", "SKIPPED", "ERROR"


# --------------------------------------------------------------------------
# 1. Measurements
# --------------------------------------------------------------------------


def max_abs_error(numerical: np.ndarray, reference: np.ndarray) -> float:
    """max_i |numerical_i - reference_i| (the discrete infinity norm of the error)."""
    numerical, reference = np.asarray(numerical, float), np.asarray(reference, float)
    if numerical.shape != reference.shape:
        raise ValueError(f"shape mismatch: {numerical.shape} vs {reference.shape}")
    return float(np.max(np.abs(numerical - reference)))


def relative_error(numerical: np.ndarray, reference: np.ndarray, ord=np.inf) -> float:
    """||numerical - reference|| / ||reference|| in the given vector norm.

    Raises if ||reference|| == 0, where a relative error is undefined
    (use an absolute error instead).
    """
    numerical, reference = np.asarray(numerical, float), np.asarray(reference, float)
    denom = np.linalg.norm(reference.ravel(), ord)
    if denom == 0:
        raise ValueError("relative error undefined: reference norm is 0")
    return float(np.linalg.norm((numerical - reference).ravel(), ord) / denom)


@dataclass
class ObservedOrder:
    """Observed convergence order from errors on successively refined grids.

    pairwise[i] = log(e_i / e_{i+1}) / log(h_i / h_{i+1})  (one value per refinement)
    fitted      = slope of the least-squares line through (log h, log e)
    """

    pairwise: list[float]
    fitted: float


def observed_order(h: np.ndarray, errors: np.ndarray) -> ObservedOrder:
    """Observed order p from error ~ C h^p. Needs >= 2 positive, finite points."""
    h, errors = np.asarray(h, float), np.asarray(errors, float)
    if h.shape != errors.shape or h.ndim != 1 or h.size < 2:
        raise ValueError("h and errors must be 1D arrays of equal length >= 2")
    if not (np.all(np.isfinite(h)) and np.all(np.isfinite(errors))):
        raise ValueError("h and errors must be finite (a NaN error means the run failed)")
    if np.any(h <= 0) or np.any(errors <= 0):
        # log(0) is -inf: an exactly-zero error means the test problem is too
        # easy for this method (e.g. RK4 on a cubic), not "infinite order".
        raise ValueError("h and errors must be strictly positive to take logarithms")
    pairwise = np.log(errors[:-1] / errors[1:]) / np.log(h[:-1] / h[1:])
    slope, _ = np.polyfit(np.log(h), np.log(errors), 1)
    return ObservedOrder(pairwise=[float(p) for p in pairwise], fitted=float(slope))


def invariant_drift(q: np.ndarray) -> float:
    """max_t |q(t) - q(0)| / |q(0)| for a quantity that should be conserved."""
    q = np.asarray(q, float)
    require_finite_array("invariant history", q)
    if q[0] == 0:
        raise ValueError("relative drift undefined when q(0) = 0")
    return float(np.max(np.abs(q - q[0])) / abs(q[0]))


def growth_ratio(initial: np.ndarray, final: np.ndarray) -> float:
    """max|final| / max|initial|: > 1 means the state grew (instability or forcing)."""
    initial, final = np.asarray(initial, float), np.asarray(final, float)
    denom = np.max(np.abs(initial))
    if denom == 0:
        raise ValueError("initial state is identically zero")
    return float(np.max(np.abs(final)) / denom)


def relative_residual(A, x: np.ndarray, b: np.ndarray) -> float:
    """||A x - b||_2 / ||b||_2 for a dense or scipy.sparse matrix A."""
    b = np.asarray(b, float)
    nb = np.linalg.norm(b)
    if nb == 0:
        raise ValueError("relative residual undefined for b = 0")
    return float(np.linalg.norm(A @ x - b) / nb)


def bounds_violation(values: np.ndarray, lower: float, upper: float) -> float:
    """How far values go outside [lower, upper] (0.0 if they stay inside).

    Used for physical constraints such as a maximum principle or positivity.
    Non-finite values count as an infinite violation.
    """
    values = np.asarray(values, float)
    if not np.all(np.isfinite(values)):
        return float("inf")
    below = max(0.0, lower - float(values.min()))
    above = max(0.0, float(values.max()) - upper)
    return max(below, above)


def timed(fn: Callable, *args, **kwargs):
    """Run fn(*args, **kwargs); return (result, wall-clock seconds).

    Wall-clock time from time.perf_counter. It depends on the machine and its
    load, so treat it as a rough cost indicator, not a benchmark.
    """
    start = time.perf_counter()
    result = fn(*args, **kwargs)
    return result, time.perf_counter() - start


def _package_version(name: str) -> str | None:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def _git_commit() -> str | None:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=5,
            cwd=Path(__file__).resolve().parent.parent,
        )
        commit = out.stdout.strip()
        if out.returncode != 0:
            return None
        dirty = subprocess.run(
            ["git", "status", "--porcelain"], capture_output=True, text=True, timeout=5,
            cwd=Path(__file__).resolve().parent.parent,
        ).stdout.strip()
        return commit + ("-dirty" if dirty else "")
    except (OSError, subprocess.TimeoutExpired):
        return None


def reproducibility_metadata() -> dict:
    """Everything needed to say *where* and *with what* a result was produced."""
    packages = ["numpy", "scipy", "matplotlib", "pytest", "fenics-dolfinx", "gmsh"]
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "machine": platform.machine(),
        "git_commit": _git_commit(),
        "packages": {p: _package_version(p) for p in packages},
        "random_seed": "none: no computation in this repo uses random numbers",
    }


# --------------------------------------------------------------------------
# 2. Checks and reports
# --------------------------------------------------------------------------


@dataclass
class Measurement:
    """What a check function returns: the number, its limit, and the verdict."""

    value: float
    threshold: str  # human-readable, e.g. "< 1e-6" or "in [1.8, 2.2]"
    passed: bool
    detail: str = ""


@dataclass
class CheckResult:
    name: str
    category: str  # e.g. "accuracy", "convergence", "conservation", "stability"
    status: str  # PASS | FAIL | SKIPPED | ERROR
    value: float | None = None
    threshold: str | None = None
    detail: str = ""
    runtime_s: float | None = None


def run_check(
    name: str, category: str, fn: Callable[[], Measurement], requires: tuple[str, ...] = ()
) -> CheckResult:
    """Run one check and convert the outcome into an explicit status.

    `requires` lists importable module names. If any is missing the check is
    SKIPPED and fn is never called, so a missing dependency can never be
    reported as a successful simulation.
    """
    missing = [m for m in requires if importlib.util.find_spec(m) is None]
    if missing:
        return CheckResult(name, category, SKIPPED, detail=f"missing dependency: {', '.join(missing)}")
    start = time.perf_counter()
    try:
        m = fn()
    except Exception as exc:  # any failure inside the check is reported, not hidden
        return CheckResult(
            name, category, ERROR, detail=f"{type(exc).__name__}: {exc}",
            runtime_s=time.perf_counter() - start,
        )
    elapsed = time.perf_counter() - start
    value = float(m.value)
    # A NaN measurement can never pass, whatever the comparison said.
    passed = bool(m.passed) and np.isfinite(value)
    return CheckResult(
        name, category, PASS if passed else FAIL, value, m.threshold, m.detail, elapsed
    )


@dataclass
class VerificationReport:
    title: str
    checks: list[CheckResult] = field(default_factory=list)
    metadata: dict = field(default_factory=reproducibility_metadata)

    def counts(self) -> dict[str, int]:
        return {s: sum(c.status == s for c in self.checks) for s in (PASS, FAIL, SKIPPED, ERROR)}

    def overall(self) -> str:
        """FAIL if anything failed, else ERROR if anything errored, else PASS.

        PASS requires at least one check to have actually run and passed.
        SKIPPED checks do not change PASS to FAIL, but are always listed
        separately in the summary so a reader can see what was not verified.
        """
        n = self.counts()
        if n[FAIL]:
            return FAIL
        if n[ERROR]:
            return ERROR
        return PASS if n[PASS] else SKIPPED

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "overall": self.overall(),
            "counts": self.counts(),
            "metadata": self.metadata,
            "checks": [asdict(c) for c in self.checks],
        }

    def write_json(self, path: Path) -> None:
        # allow_nan=False: JSON has no NaN; non-finite values are stored as strings.
        data = self.to_dict()
        for c in data["checks"]:
            if c["value"] is not None and not np.isfinite(c["value"]):
                c["value"] = str(c["value"])
        Path(path).write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")

    def to_markdown(self) -> str:
        n = self.counts()
        md = self.metadata
        lines = [
            f"# {self.title}",
            "",
            f"**Overall: {self.overall()}** — {n[PASS]} passed, {n[FAIL]} failed, "
            f"{n[ERROR]} errors, {n[SKIPPED]} skipped.",
            "",
            f"- Generated (UTC): {md['timestamp_utc']}",
            f"- Python {md['python']} on {md['platform']}",
            f"- Git commit: `{md['git_commit']}`",
            "- Packages: " + ", ".join(f"{k} {v}" for k, v in md["packages"].items() if v),
            "- Not installed: " + (", ".join(k for k, v in md["packages"].items() if not v) or "none"),
            "",
            "| Status | Category | Check | Measured | Threshold | Detail |",
            "|---|---|---|---|---|---|",
        ]
        cell = lambda text: str(text).replace("|", "\\|")  # a bare | would split the table cell
        for c in self.checks:
            val = "—" if c.value is None else f"{c.value:.3g}"
            lines.append(
                f"| {c.status} | {c.category} | {cell(c.name)} | {val} | {cell(c.threshold or '—')} "
                f"| {cell(c.detail)} |"
            )
        return "\n".join(lines) + "\n"

    def write_markdown(self, path: Path) -> None:
        Path(path).write_text(self.to_markdown())
