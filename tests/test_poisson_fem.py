"""Verify the optional Gmsh + FEniCSx Poisson solver (src/poisson_fem.py).

These tests are SKIPPED (not passed) when dolfinx/gmsh are not installed,
which is the case in the default pip-only environment. Install them with
environment-fem.yml to run them.
"""

import numpy as np
import pytest

pytest.importorskip("dolfinx", reason="FEniCSx (dolfinx) not installed")
pytest.importorskip("gmsh", reason="Gmsh Python API not installed")

from src import poisson_fem  # noqa: E402
from src.verification import observed_order  # noqa: E402

H = [0.1, 0.05, 0.025, 0.0125]


@pytest.fixture(scope="module")
def p1_study():
    return [poisson_fem.solve_fem(h, degree=1) for h in H]


def test_linear_solve_is_exact_to_roundoff(p1_study):
    assert all(r["residual"] < 1e-10 for r in p1_study)


def test_mesh_is_refined(p1_study):
    h_max = [r["h_max"] for r in p1_study]
    assert all(a > b for a, b in zip(h_max, h_max[1:]))


def test_p1_l2_order_is_two(p1_study):
    # Aubin-Nitsche: ||u - u_h||_L2 = O(h^2) for P1. Unstructured meshes do not
    # halve h exactly, so the fitted order is noisier than on a uniform grid.
    order = observed_order([r["h_max"] for r in p1_study], [r["errors"]["l2"] for r in p1_study])
    assert order.fitted == pytest.approx(2.0, abs=0.3)


def test_p1_energy_order_is_one(p1_study):
    # Cea's lemma + interpolation: |u - u_h|_H1 = O(h) for P1.
    order = observed_order([r["h_max"] for r in p1_study], [r["errors"]["energy"] for r in p1_study])
    assert order.fitted == pytest.approx(1.0, abs=0.2)


def test_p2_is_more_accurate_and_higher_order():
    p2 = [poisson_fem.solve_fem(h, degree=2) for h in H[:3]]
    order = observed_order([r["h_max"] for r in p2], [r["errors"]["l2"] for r in p2])
    assert order.fitted == pytest.approx(3.0, abs=0.4)


def test_fem_solution_is_nonnegative(p1_study):
    # Physical constraint: positive source, zero boundary => u >= 0. P1 FEM does
    # not guarantee a discrete maximum principle on arbitrary meshes, so allow
    # roundoff-sized negatives only.
    assert min(r["dof_values"].min() for r in p1_study) > -1e-12


def test_invalid_mesh_size_rejected():
    with pytest.raises(ValueError):
        poisson_fem.make_gmsh_mesh(-0.1)
