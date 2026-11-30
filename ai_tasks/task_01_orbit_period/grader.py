"""Automated grader for Task 1.

Run:  pytest grader.py                                    (grades reference_solution.py)
      CANDIDATE=flawed_model_answer.py pytest grader.py   (grades another file)

Expected values are computed here from closed-form physics, independently of
any candidate code, so the grader cannot be fooled by a shared bug.
"""

import importlib.util
import math
import os
from pathlib import Path

import pytest

HERE = Path(__file__).parent
GM = 3.986004418e14  # m^3/s^2
R0, V0 = 7000e3, 8.0e3  # m, m/s

# Vis-viva: v^2 = GM (2/r - 1/a)  =>  1/a = 2/r - v^2/GM.
A_EXACT = 1.0 / (2.0 / R0 - V0**2 / GM)              # ~7.990e6 m
T_EXACT = 2 * math.pi * math.sqrt(A_EXACT**3 / GM)  # ~7108 s

TOL_PERIOD = 1e-3  # relative (0.1 %)
TOL_AXIS = 1e-3    # relative (0.1 %)
TOL_DRIFT = 1e-6   # relative energy drift


def load_candidate():
    """Import the file named by $CANDIDATE (default: reference_solution.py)."""
    path = HERE / os.environ.get("CANDIDATE", "reference_solution.py")
    spec = importlib.util.spec_from_file_location("candidate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def result():
    return load_candidate().simulate_orbit()


def test_c1_returns_required_keys(result):
    assert set(result) == {"period_s", "semi_major_axis_m", "energy_drift"}


def test_c2_period_matches_kepler(result):
    assert result["period_s"] is not None, "no full orbit detected"
    rel = abs(result["period_s"] - T_EXACT) / T_EXACT
    assert rel < TOL_PERIOD, f"period {result['period_s']:.1f} s vs exact {T_EXACT:.1f} s"


def test_c3_semi_major_axis_in_metres(result):
    rel = abs(result["semi_major_axis_m"] - A_EXACT) / A_EXACT
    assert rel < TOL_AXIS, f"a = {result['semi_major_axis_m']:.4g} vs exact {A_EXACT:.4g} m"


def test_c4_energy_conserved(result):
    assert result["energy_drift"] < TOL_DRIFT, f"energy drift {result['energy_drift']:.2e}"
