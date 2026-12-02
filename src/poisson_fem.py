"""Optional finite-element solve of the Poisson benchmark: Gmsh mesh + FEniCSx (dolfinx 0.9).

Same problem as src/poisson.py:  -laplacian(u) = f on the unit square, u = 0 on
the boundary, exact u = sin(pi x) sin(pi y).

Weak form. Multiply by a test function v that vanishes on the boundary and
integrate by parts (the boundary term disappears because v = 0 there):
    find u_h in V_h:   int grad(u_h) . grad(v) dx = int f v dx   for all v in V_h
V_h = continuous piecewise polynomials of degree p on a triangular mesh.

Expected a-priori convergence for smooth u (mesh size h):
    |u - u_h|_H1  = O(h^p)       (Cea's lemma + interpolation estimate)
    ||u - u_h||_L2 = O(h^(p+1))   (Aubin-Nitsche duality argument)
The H1 seminorm is the *energy norm* for this problem: ||e||_E^2 = a(e, e).

These libraries are heavy compiled dependencies that pip alone usually
cannot install (they come from conda-forge, see environment-fem.yml).
Everything is imported inside the functions, so importing this module
never fails; `fem_available()` reports whether a solve is possible.
"""

import importlib.util

import numpy as np

from src.checks import require_finite_array, require_int_at_least, require_positive

REQUIRED_MODULES = ("gmsh", "dolfinx", "mpi4py", "petsc4py", "ufl")


def fem_available() -> tuple[bool, str]:
    """(True, "") if every FEM dependency imports, else (False, reason)."""
    missing = [m for m in REQUIRED_MODULES if importlib.util.find_spec(m) is None]
    if missing:
        return False, "missing: " + ", ".join(missing)
    return True, ""


def make_gmsh_mesh(h: float):
    """Unstructured triangular mesh of the unit square, target element size h.

    Returns a dolfinx Mesh. Uses Gmsh's Python API in serial; the mesh is
    deterministic for a given Gmsh version and h.
    """
    import gmsh
    from dolfinx.io import gmshio
    from mpi4py import MPI

    require_positive("h", h)
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)  # silence Gmsh's log
        gmsh.model.add("unit_square")
        gmsh.model.occ.addRectangle(0.0, 0.0, 0.0, 1.0, 1.0)
        gmsh.model.occ.synchronize()
        # dolfinx only imports entities that belong to a physical group.
        gmsh.model.addPhysicalGroup(2, [1], tag=1)
        gmsh.option.setNumber("Mesh.CharacteristicLengthMin", h)
        gmsh.option.setNumber("Mesh.CharacteristicLengthMax", h)
        gmsh.model.mesh.generate(2)
        msh, _, _ = gmshio.model_to_mesh(gmsh.model, MPI.COMM_WORLD, 0, gdim=2)
    finally:
        gmsh.finalize()  # always release Gmsh's global state, even on error
    return msh


def solve_fem(h: float, degree: int = 1) -> dict:
    """Solve the benchmark with Lagrange P`degree` elements on a Gmsh mesh of size ~h.

    Returns a dict with the measured mesh size, problem size, error norms,
    linear-solver residual, and mesh arrays for plotting. Raises
    NonFiniteResultError on NaN/inf and RuntimeError if the solver diverged.
    """
    import ufl
    from dolfinx import fem
    from dolfinx import mesh as dmesh
    from dolfinx.fem.petsc import apply_lifting, assemble_matrix, assemble_vector, set_bc
    from mpi4py import MPI
    from petsc4py import PETSc

    require_int_at_least("degree", degree, 1)
    msh = make_gmsh_mesh(h)
    tdim = msh.topology.dim
    V = fem.functionspace(msh, ("Lagrange", degree))

    # Exact solution and forcing as UFL expressions of the spatial coordinate,
    # so error integrals use the true function, not an interpolant of it.
    xc = ufl.SpatialCoordinate(msh)
    u_exact = ufl.sin(ufl.pi * xc[0]) * ufl.sin(ufl.pi * xc[1])
    f = 2 * ufl.pi**2 * u_exact

    u, v = ufl.TrialFunction(V), ufl.TestFunction(V)
    a = fem.form(ufl.inner(ufl.grad(u), ufl.grad(v)) * ufl.dx)
    L = fem.form(f * v * ufl.dx)

    # u = 0 on every boundary facet.
    msh.topology.create_connectivity(tdim - 1, tdim)
    boundary_facets = dmesh.exterior_facet_indices(msh.topology)
    boundary_dofs = fem.locate_dofs_topological(V, tdim - 1, boundary_facets)
    bc = fem.dirichletbc(PETSc.ScalarType(0.0), boundary_dofs, V)

    # Assemble K u = b with the Dirichlet rows replaced by identity rows.
    A = assemble_matrix(a, bcs=[bc])
    A.assemble()
    b = assemble_vector(L)
    apply_lifting(b, [a], bcs=[[bc]])
    b.ghostUpdate(addv=PETSc.InsertMode.ADD, mode=PETSc.ScatterMode.REVERSE)
    set_bc(b, [bc])

    # Direct LU solve: no iteration tolerance to confuse with discretisation error.
    ksp = PETSc.KSP().create(msh.comm)
    ksp.setOperators(A)
    ksp.setType("preonly")
    ksp.getPC().setType("lu")
    uh = fem.Function(V)
    ksp.solve(b, uh.x.petsc_vec)
    if ksp.getConvergedReason() < 0:
        raise RuntimeError(f"PETSc KSP diverged, reason {ksp.getConvergedReason()}")
    uh.x.scatter_forward()
    require_finite_array("FEM solution", uh.x.array)

    r = b.duplicate()
    A.mult(uh.x.petsc_vec, r)
    r.axpy(-1.0, b)
    residual = r.norm() / b.norm()

    # Error integrals. Raise the quadrature degree above the default so the
    # sin() terms are integrated accurately enough not to pollute the error.
    dx_hi = ufl.dx(metadata={"quadrature_degree": 2 * degree + 6})
    e = uh - u_exact

    def integrate(expr) -> float:
        local = fem.assemble_scalar(fem.form(expr * dx_hi))
        return float(msh.comm.allreduce(local, op=MPI.SUM))

    l2 = np.sqrt(integrate(e**2))
    h1 = np.sqrt(integrate(ufl.inner(ufl.grad(e), ufl.grad(e))))

    # Nodal max error at the degrees of freedom (vertices for P1).
    dof_xy = V.tabulate_dof_coordinates()[:, :2]
    nodal = uh.x.array - np.sin(np.pi * dof_xy[:, 0]) * np.sin(np.pi * dof_xy[:, 1])

    n_cells = msh.topology.index_map(tdim).size_local
    h_cells = msh.h(tdim, np.arange(n_cells, dtype=np.int32))
    cells = msh.geometry.dofmap  # (n_cells, 3) vertex indices for straight triangles

    return {
        "degree": degree,
        "h_target": h,
        "h_max": float(h_cells.max()),
        "n_cells": int(n_cells),
        "n_dofs": int(V.dofmap.index_map.size_global * V.dofmap.index_map_bs),
        "errors": {"max": float(np.max(np.abs(nodal))), "l2": float(l2), "energy": float(h1)},
        "residual": float(residual),
        "mesh_points": msh.geometry.x[:, :2].copy(),
        "mesh_cells": np.asarray(cells).copy(),
        "dof_xy": dof_xy.copy(),
        "dof_values": uh.x.array.copy(),
    }
