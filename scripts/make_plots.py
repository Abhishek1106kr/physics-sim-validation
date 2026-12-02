"""Regenerate every figure in figures/.  Run from the repo root:

    python scripts/make_plots.py

ODE/heat figures are computed here. Poisson figures are drawn from
results/poisson_*.json, which scripts/run_poisson_study.py writes from
measured data. If the FEM results file says SKIPPED, the FEM curves are left
out and the figure says so. Nothing is ever plotted that was not computed.

No randomness is used, so reruns give the same plots.
Prints the key numbers quoted in the README.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # so `src` imports work when run as a script

import matplotlib  # noqa: E402

matplotlib.use("Agg")  # file output only; no display needed (works in CI)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.tri import Triangulation  # noqa: E402

from src import heat1d, orbit, oscillator, poisson  # noqa: E402

FIG = ROOT / "figures"
RESULTS = ROOT / "results"

# Categorical slots in fixed order (validated for colour-vision deficiency on a
# white background). Three are below 3:1 contrast, so every series also gets a
# distinct marker / line style and a labelled legend: colour is never the only cue.
C1, C2, C3, C4 = "#257de0", "#f47230", "#00b894", "#f2a600"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
COLORS = {"euler": C2, "rk4": C1, "verlet": C3}
LABELS = {"euler": "Forward Euler", "rk4": "RK4", "verlet": "Velocity Verlet"}
MARKERS = {"euler": "s", "rk4": "o", "verlet": "^"}

plt.rcParams.update({
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "axes.spines.top": False, "axes.spines.right": False, "lines.linewidth": 2,
    "legend.frameon": False, "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold",
})


def save(fig, name: str, bottom: float = 0.0) -> None:
    """bottom: fraction of the figure height kept free for a footnote."""
    fig.tight_layout(rect=(0, bottom, 1, 1))
    # Empty metadata keeps the PNG bytes identical across runs and machines.
    fig.savefig(FIG / name, dpi=120, metadata={"Software": None})
    plt.close(fig)


# ------------------------------------------------------------------ orbit
def orbit_trajectories(a=1.0, e=0.5):
    """Five orbits at a coarse dt: Euler spirals out, the others close."""
    T = orbit.kepler_period(a)
    fig, ax = plt.subplots(figsize=(8, 3.8))
    for m, ls in (("euler", "--"), ("rk4", "-"), ("verlet", ":")):
        s = orbit.simulate(m, a, e, T / 200, 1000)
        ax.plot(s[:, 0], s[:, 1], ls, lw=1.2, color=COLORS[m], label=LABELS[m])
    ax.plot(0, 0, "*", color=INK, ms=10)
    ax.set_aspect("equal")
    ax.set_title("Orbit, e = 0.5, 200 steps/orbit, 5 orbits")
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.legend()
    save(fig, "orbit_trajectories.png")


def orbit_energy_longrun(a=1.0, e=0.5):
    """Relative energy error over 100 orbits."""
    T = orbit.kepler_period(a)
    n_orbits, per_orbit = 100, 200
    t = np.arange(n_orbits * per_orbit + 1) / per_orbit
    fig, ax = plt.subplots(figsize=(7, 4))
    for m in ("euler", "rk4", "verlet"):
        E = orbit.energy(orbit.simulate(m, a, e, T / per_orbit, n_orbits * per_orbit))
        err = np.abs((E - E[0]) / E[0])
        ax.semilogy(t[1:], err[1:], lw=0.8, color=COLORS[m], label=LABELS[m])
        print(f"  {LABELS[m]:16s} energy drift over 100 orbits: {err.max():.2e}")
    ax.set_xlabel("time (orbits)")
    ax.set_ylabel("|E − E₀| / |E₀|")
    ax.set_title("Long-run energy error (e = 0.5, 200 steps/orbit)")
    ax.legend()
    save(fig, "orbit_energy_longrun.png")


def orbit_convergence(a=1.0, e=0.5):
    """Error after one period vs dt, log-log, with fitted slopes."""
    T = orbit.kepler_period(a)
    steps = {
        "euler": np.array([4000, 8000, 16000, 32000]),
        "rk4": np.array([200, 400, 800, 1600]),
        "verlet": np.array([200, 400, 800, 1600]),
    }
    fig, ax = plt.subplots(figsize=(6, 4.5))
    for m, ns in steps.items():
        dts = T / ns
        errs = np.array([orbit.endpoint_error(m, a, e, int(n)) for n in ns])
        slope = orbit.convergence_slope(dts, errs)
        ax.loglog(dts, errs, "-", marker=MARKERS[m], ms=7, color=COLORS[m],
                  label=f"{LABELS[m]}: slope {slope:.2f}")
        print(f"  {LABELS[m]:16s} convergence slope: {slope:.2f}")
    ax.set_xlabel("time step dt")
    ax.set_ylabel("|r(T) − r(0)| after one period")
    ax.set_title("Convergence: Euler ~1, Verlet ~2, RK4 ~4")
    ax.legend()
    save(fig, "orbit_convergence.png")


# ------------------------------------------------------------- oscillator
def oscillator_plot():
    omega0, x0, v0 = 2 * np.pi, 1.0, 0.0
    t = np.linspace(0, 5, 501)
    cases = ((0.1, "underdamped", C1, "-"), (1.0, "critical", C2, "--"), (2.0, "overdamped", C3, ":"))
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(7, 6.5), sharex=True)
    for zeta, name, color, style in cases:
        ex = oscillator.exact(t, x0, v0, omega0, zeta)
        num = oscillator.solve_scipy(t, x0, v0, omega0, zeta)
        _, rk = oscillator.solve_rk4(5, 500, x0, v0, omega0, zeta)
        ax1.plot(t, ex, style, color=color, label=f"exact, ζ = {zeta} ({name})")
        ax1.plot(t[::20], num[::20], "o", ms=4, mfc="none", color=color)
        ax2.semilogy(t[1:], np.abs(num - ex)[1:], style, lw=1, color=color, label=f"solve_ivp, ζ = {zeta}")
        ax2.semilogy(t[1:], np.abs(rk - ex)[1:], style, lw=2.2, color=color, alpha=0.55,
                     label=f"RK4 dt = 0.01, ζ = {zeta}")
        print(f"  zeta={zeta}: max error solve_ivp {np.abs(num - ex).max():.1e}, RK4 {np.abs(rk - ex).max():.1e}")
    ax1.plot([], [], "o", mfc="none", color=INK2, label="solve_ivp samples")
    ax1.set_ylabel("x")
    ax1.set_title("Damped oscillator: numerical vs closed form")
    ax1.legend(fontsize=8)
    ax2.set_xlabel("t")
    ax2.set_ylabel("|x − x_exact|")
    ax2.legend(fontsize=7, ncol=2)
    save(fig, "oscillator.png")


# ------------------------------------------------------------------- heat
def heat_plot(nx=51, alpha=1.0, t_end=0.1, eps=1e-6):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
    x, u, t = heat1d.ftcs(nx, 0.4, alpha, t_end, perturbation=eps)
    x_fine = np.linspace(0, 1, 200)
    ax1.plot(x_fine, heat1d.exact(x_fine, t, alpha), "-", color=INK, label="exact")
    ax1.plot(x, u, "o", ms=4, color=C1, label="FTCS, r = 0.4")
    ax1.plot(x_fine, np.sin(np.pi * x_fine), ":", color=INK2, label="initial")
    ax1.set_title(f"Stable (r = 0.4), t = {t:.2f}")
    ax1.set_xlabel("x")
    ax1.set_ylabel("u")
    ax1.legend()
    print(f"  r=0.4 max error: {np.abs(u - heat1d.exact(x, t, alpha)).max():.1e}")

    x, u, t = heat1d.ftcs(nx, 0.6, alpha, t_end, perturbation=eps)
    ax2.plot(x, u, "s-", ms=3, lw=1, color=C2)
    ax2.set_title(f"Unstable (r = 0.6), t = {t:.2f}: max |u| = {np.abs(u).max():.1e}")
    ax2.set_xlabel("x")
    fig.text(0.5, 0.005, f"Both runs start from sin(πx) + {eps:g}·sin(49πx): a deterministic "
             "high-frequency seed, not roundoff.", ha="center", fontsize=8, color=INK2)
    print(f"  r=0.6 max |u|: {np.abs(u).max():.1e}")
    save(fig, "heat1d.png", bottom=0.04)


# ---------------------------------------------------------------- poisson
def load(name: str) -> dict:
    path = RESULTS / name
    if not path.exists():
        raise SystemExit(f"{path} missing: run `python scripts/run_poisson_study.py` first")
    return json.loads(path.read_text())


def poisson_convergence():
    fd, fem = load("poisson_fd.json"), load("poisson_fem.json")
    norms = (("l2", "L² error"), ("energy", "energy (H¹-seminorm) error"), ("max", "max nodal error"))
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), sharey=False)
    series = [("FD 5-point", C1, "o", [r["h"] for r in fd["rows"]], fd["rows"], fd["orders"])]
    if fem["status"] == "OK":
        for p, color, mk in (("1", C2, "s"), ("2", C3, "^")):
            d = fem["degrees"][p]
            series.append((f"FEM P{p}", color, mk, [r["h_max"] for r in d["rows"]], d["rows"], d["orders"]))
    for ax, (norm, title) in zip(axes, norms):
        for label, color, mk, h, rows, orders in series:
            ax.loglog(h, [r["errors"][norm] for r in rows], "-", marker=mk, ms=7, color=color,
                      label=f"{label}: order {orders[norm]['fitted']:.2f}")
        ax.set_title(title)
        ax.set_xlabel("mesh size h  (FD: 1/n, FEM: max cell diameter)")
        ax.legend(fontsize=8)
    axes[0].set_ylabel("error vs u = sin(πx) sin(πy)")
    if fem["status"] != "OK":
        fig.text(0.5, 0.01, f"FEM not run: {fem.get('reason', '')}", ha="center", color=C2)
    save(fig, "poisson_convergence.png")
    print("  FD orders: " + ", ".join(f"{k} {v['fitted']:.2f}" for k, v in fd["orders"].items()))
    if fem["status"] == "OK":
        for p, d in fem["degrees"].items():
            print(f"  FEM P{p} orders: " + ", ".join(f"{k} {v['fitted']:.2f}" for k, v in d["orders"].items()))


def poisson_fields():
    """Exact solution, FD solution and FD nodal error at n = 32 (from the study file)."""
    f = load("poisson_fd.json")["field"]
    x = np.array(f["x"])
    U, err = np.array(f["U"]), np.array(f["error"])
    X, Y = np.meshgrid(x, x, indexing="ij")
    xf = np.linspace(0, 1, 201)
    Xf, Yf = np.meshgrid(xf, xf, indexing="ij")
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.9))
    panels = (
        (axes[0], Xf, Yf, poisson.exact_solution(Xf, Yf), "Blues", "exact u = sin(πx) sin(πy)", (0, 1)),
        (axes[1], X, Y, U, "Blues", f"FD solution, n = {f['n']}", (0, 1)),
    )
    for ax, A, B, Z, cmap, title, lim in panels:
        im = ax.pcolormesh(A, B, Z, cmap=cmap, vmin=lim[0], vmax=lim[1], shading="gouraud")
        fig.colorbar(im, ax=ax, shrink=0.85)
        ax.set_title(title)
    m = np.abs(err).max()
    im = axes[2].pcolormesh(X, Y, err, cmap="RdBu_r", vmin=-m, vmax=m, shading="gouraud")
    fig.colorbar(im, ax=axes[2], shrink=0.85, format="%.0e")
    axes[2].set_title(f"FD nodal error U − u (max {m:.1e})")
    for ax in axes:
        ax.set_aspect("equal")
        ax.set_xlabel("x")
        ax.grid(False)
    axes[0].set_ylabel("y")
    save(fig, "poisson_fields.png")


def poisson_fem_mesh():
    fem = load("poisson_fem.json")
    if fem["status"] != "OK":
        print(f"  FEM mesh figure skipped: {fem.get('reason')}")
        return
    coarse, fine = fem["meshes"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4.4))
    pts, cells = np.array(coarse["points"]), np.array(coarse["cells"])
    ax1.triplot(Triangulation(pts[:, 0], pts[:, 1], cells), lw=0.6, color=C1)
    ax1.set_title(f"Gmsh mesh, target h = {coarse['h_target']} ({len(cells)} triangles)")
    pts, cells = np.array(fine["points"]), np.array(fine["cells"])
    # P1 dofs sit at the mesh vertices but in a different order: match by coordinates.
    dof_xy, dof_err = np.array(fine["dof_xy"]), np.array(fine["dof_error"])
    order = {tuple(np.round(p, 12)): k for k, p in enumerate(dof_xy)}
    err_at_vertex = np.array([dof_err[order[tuple(np.round(p, 12))]] for p in pts])
    m = np.abs(err_at_vertex).max()
    tri = Triangulation(pts[:, 0], pts[:, 1], cells)
    im = ax2.tripcolor(tri, err_at_vertex, cmap="RdBu_r", vmin=-m, vmax=m, shading="gouraud")
    ax2.triplot(tri, lw=0.15, color=INK2)
    fig.colorbar(im, ax=ax2, shrink=0.85, format="%.0e")
    ax2.set_title(f"P1 nodal error u_h − u, h = {fine['h_target']} (max {m:.1e})")
    for ax in (ax1, ax2):
        ax.set_aspect("equal")
        ax.set_xlabel("x")
        ax.grid(False)
    ax1.set_ylabel("y")
    save(fig, "poisson_fem_mesh.png")


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    print("Orbit:")
    orbit_trajectories()
    orbit_energy_longrun()
    orbit_convergence()
    print("Oscillator:")
    oscillator_plot()
    print("Heat equation:")
    heat_plot()
    print("Poisson (from results/*.json):")
    poisson_convergence()
    poisson_fields()
    poisson_fem_mesh()
    print(f"Figures written to {FIG}")
