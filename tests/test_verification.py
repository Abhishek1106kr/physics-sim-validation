"""Tests for the verification utilities and the PASS/FAIL/SKIPPED/ERROR logic."""

import json

import numpy as np
import pytest

from src import verification as v


def test_observed_order_recovers_known_power_law():
    h = np.array([0.1, 0.05, 0.025])
    order = v.observed_order(h, 3.0 * h**2)
    assert order.fitted == pytest.approx(2.0)
    assert order.pairwise == pytest.approx([2.0, 2.0])


@pytest.mark.parametrize(
    "h, err",
    [([0.1], [1.0]), ([0.1, 0.05], [1.0, 0.0]), ([0.1, 0.05], [1.0, np.nan]), ([0.1, -0.05], [1, 1])],
)
def test_observed_order_rejects_bad_input(h, err):
    with pytest.raises(ValueError):
        v.observed_order(h, err)


def test_error_measures():
    ref = np.array([1.0, -2.0, 4.0])
    num = np.array([1.1, -2.0, 4.0])
    assert v.max_abs_error(num, ref) == pytest.approx(0.1)
    assert v.relative_error(num, ref) == pytest.approx(0.1 / 4.0)
    with pytest.raises(ValueError):
        v.relative_error(num, np.zeros(3))


def test_invariant_drift_and_growth():
    assert v.invariant_drift(np.array([2.0, 2.02, 1.99])) == pytest.approx(0.01)
    assert v.growth_ratio(np.array([1.0, -1.0]), np.array([0.5, 3.0])) == pytest.approx(3.0)


def test_relative_residual():
    A = np.array([[2.0, 0.0], [0.0, 4.0]])
    assert v.relative_residual(A, np.array([1.0, 1.0]), np.array([2.0, 4.0])) == 0.0


def test_bounds_violation():
    assert v.bounds_violation(np.array([0.0, 0.5, 1.0]), 0.0, 1.0) == 0.0
    assert v.bounds_violation(np.array([-0.2, 1.0]), 0.0, 1.0) == pytest.approx(0.2)
    assert v.bounds_violation(np.array([0.5, np.nan]), 0.0, 1.0) == np.inf


def test_run_check_statuses():
    ok = v.run_check("ok", "t", lambda: v.Measurement(1e-9, "< 1e-6", True))
    bad = v.run_check("bad", "t", lambda: v.Measurement(1.0, "< 1e-6", False))
    nan = v.run_check("nan", "t", lambda: v.Measurement(float("nan"), "< 1e-6", True))
    err = v.run_check("err", "t", lambda: 1 / 0)
    skip = v.run_check("skip", "t", lambda: 1 / 0, requires=("module_that_does_not_exist_xyz",))
    assert [c.status for c in (ok, bad, nan, err, skip)] == ["PASS", "FAIL", "FAIL", "ERROR", "SKIPPED"]
    assert "ZeroDivisionError" in err.detail
    assert "module_that_does_not_exist_xyz" in skip.detail


def test_missing_dependency_is_never_a_pass():
    report = v.VerificationReport("t")
    report.checks.append(
        v.run_check("fem", "t", lambda: v.Measurement(0, "", True), requires=("no_such_module_abc",))
    )
    assert report.overall() == "SKIPPED"
    assert report.counts()["PASS"] == 0


def test_overall_status_priority():
    r = v.VerificationReport("t")
    r.checks = [v.CheckResult("a", "t", "PASS"), v.CheckResult("b", "t", "SKIPPED")]
    assert r.overall() == "PASS"
    r.checks.append(v.CheckResult("c", "t", "ERROR"))
    assert r.overall() == "ERROR"
    r.checks.append(v.CheckResult("d", "t", "FAIL"))
    assert r.overall() == "FAIL"


def test_report_round_trips_through_json(tmp_path):
    r = v.VerificationReport("demo")
    r.checks.append(v.run_check("ok", "t", lambda: v.Measurement(0.5, "< 1", True)))
    r.checks.append(v.run_check("inf", "t", lambda: v.Measurement(float("inf"), "< 1", False)))
    r.write_json(tmp_path / "r.json")
    r.write_markdown(tmp_path / "r.md")
    data = json.loads((tmp_path / "r.json").read_text())
    assert data["overall"] == "FAIL"
    assert data["checks"][1]["value"] == "inf"  # JSON has no inf; stored as a string
    assert "**Overall: FAIL**" in (tmp_path / "r.md").read_text()


def test_metadata_has_reproducibility_fields():
    md = v.reproducibility_metadata()
    for key in ("timestamp_utc", "python", "platform", "git_commit", "packages", "random_seed"):
        assert key in md
    assert md["packages"]["numpy"] is not None
