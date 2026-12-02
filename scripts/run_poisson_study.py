"""Mesh-refinement study for the 2D Poisson benchmark. Run from the repo root:

    python scripts/run_poisson_study.py

Writes
    results/poisson_fd.json    always (numpy/scipy only)
    results/poisson_fem.json   status "OK" with data if Gmsh + FEniCSx are installed,
                               otherwise status "SKIPPED" with the reason, and NO data

Every number in these files is measured by this script; nothing is typed in by
hand. Error norms are deterministic. Runtimes are wall-clock and vary between
runs and machines.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from src import poisson, poisson_fem  # noqa: E402
from src.verification import observed_order, reproducibility_metadata, timed  # noqa: E402

RESULTS = ROOT / "results"
FD_N = [8, 16, 32, 64, 128, 256]
FEM_H = {1: [0.2, 0.1, 0.05, 0.025, 0.0125, 0.00625], 2: [0.2, 0.1, 0.05, 0.025, 0.0125]}
NORMS = ("max", "l2", "energy")


def orders(h, rows) -> dict:
    """Observed orders (pairwise + fitted) for each error norm."""
    out = {}
    for norm in NORMS:
        o = observed_order(np.array(h), np.array([r["errors"][norm] for r in rows]))
        out[norm] = {"pairwise": o.pairwise, "fitted": o.fitted}
    return out


def fd_study() -> dict:
    rows = []
    for n in FD_N:
        (x, y, U, residual), seconds = timed(poisson.solve_fd, n)
        rows.append({
            "n": n,
            "h": 1.0 / n,
            "unknowns": (n - 1) ** 2,
            "errors": poisson.grid_errors(x, y, U),
            "residual": residual,
            "runtime_s": seconds,
        })
        print(f"  FD  n={n:4d}  max err {rows[-1]['errors']['max']:.3e}  {seconds:.3f} s")
    # Keep one mid-size field for plots (solution and error at the nodes).
    x, y, U, _ = poisson.solve_fd(32)
    X, Y = np.meshgrid(x, y, indexing="ij")
    field = {"n": 32, "x": x.tolist(), "U": U.tolist(),
             "error": (U - poisson.exact_solution(X, Y)).tolist()}
    return {"method": "5-point finite differences, scipy sparse LU (spsolve)",
            "status": "OK", "rows": rows, "orders": orders([r["h"] for r in rows], rows),
            "field": field, "metadata": reproducibility_metadata()}


def fem_study() -> dict:
    ok, reason = poisson_fem.fem_available()
    if not ok:
        print(f"  FEM SKIPPED ({reason})")
        return {"status": "SKIPPED", "reason": reason, "metadata": reproducibility_metadata()}

    # The first solve JIT-compiles the variational forms (FFCx); do it once untimed
    # per degree so the recorded runtimes measure meshing + assembly + solve only.
    for p in FEM_H:
        poisson_fem.solve_fem(0.2, degree=p)

    out = {"method": "Lagrange P1/P2 on Gmsh triangular meshes, FEniCSx (dolfinx), PETSc LU",
           "status": "OK", "degrees": {}, "metadata": reproducibility_metadata()}
    for p, hs in FEM_H.items():
        rows = []
        for h in hs:
            r, seconds = timed(poisson_fem.solve_fem, h, degree=p)
            rows.append({k: r[k] for k in ("h_target", "h_max", "n_cells", "n_dofs", "errors", "residual")})
            rows[-1]["runtime_s"] = seconds
            print(f"  FEM P{p} h={h:<8} cells {r['n_cells']:6d}  L2 {r['errors']['l2']:.3e}  {seconds:.3f} s")
        out["degrees"][str(p)] = {"rows": rows, "orders": orders([r["h_max"] for r in rows], rows)}

    # Mesh and nodal error of two P1 meshes, for the mesh / error-field figures.
    out["meshes"] = []
    for h in (0.1, 0.05):
        r = poisson_fem.solve_fem(h, degree=1)
        xy = r["dof_xy"]
        out["meshes"].append({
            "h_target": h,
            "points": r["mesh_points"].tolist(),
            "cells": r["mesh_cells"].tolist(),
            "dof_xy": xy.tolist(),
            "dof_error": (r["dof_values"] - poisson.exact_solution(xy[:, 0], xy[:, 1])).tolist(),
        })
    return out


def main():
    RESULTS.mkdir(exist_ok=True)
    print("Finite differences:")
    fd = fd_study()
    (RESULTS / "poisson_fd.json").write_text(json.dumps(fd, indent=1, allow_nan=False) + "\n")
    print("Finite elements:")
    fem = fem_study()
    (RESULTS / "poisson_fem.json").write_text(json.dumps(fem, indent=1, allow_nan=False) + "\n")
    for name, data in (("FD", fd), ("FEM", fem)):
        if data["status"] != "OK":
            continue
        blocks = {"": data["orders"]} if name == "FD" else {
            f" P{p}": d["orders"] for p, d in data["degrees"].items()}
        for label, o in blocks.items():
            print(f"{name}{label} fitted orders: " + ", ".join(f"{k} {v['fitted']:.2f}" for k, v in o.items()))
    print(f"Wrote {RESULTS}/poisson_fd.json and poisson_fem.json (FEM status: {fem['status']})")


if __name__ == "__main__":
    main()
