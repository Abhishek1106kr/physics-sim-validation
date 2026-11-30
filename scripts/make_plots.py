"""Regenerate every figure in figures/.  Run from the repo root:

    python scripts/make_plots.py

Everything is deterministic (no randomness), so reruns give the same plots.
Prints the key numbers quoted in the README.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # so `src` imports work when run as a script

import matplotlib

matplotlib.use("Agg")  # file output only; no display needed (works in CI)
import matplotlib.pyplot as plt
import numpy as np

from src import heat1d, orbit, oscillator

FIG = ROOT / "figures"
COLORS = {"euler": "tab:red", "rk4": "tab:blue", "verlet": "tab:green"}
LABELS = {"euler": "Forward Euler", "rk4": "RK4", "verlet": "Velocity Verlet"}


def save(fig, name: str) -> None:
    fig.tight_layout()
    # Empty metadata keeps the PNG bytes identical across runs and machines.
    fig.savefig(FIG / name, dpi=120, metadata={"Software": None})
    plt.close(fig)


def orbit_trajectories(a=1.0, e=0.5):
    """Five orbits at a coarse dt: Euler spirals out, the others close."""
    T = orbit.kepler_period(a)
    fig, ax = plt.subplots(figsize=(8, 3.8))
    for m in ("euler", "rk4", "verlet"):
        s = orbit.simulate(m, a, e, T / 200, 1000)
        ax.plot(s[:, 0], s[:, 1], lw=1, color=COLORS[m], label=LABELS[m])
    ax.plot(0, 0, "k*", ms=10)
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
    ax.set_ylabel("|E - E0| / |E0|")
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
        errs = np.array([orbit.endpoint_error(m, a, e, n) for n in ns])
        slope = orbit.convergence_slope(dts, errs)
        ax.loglog(dts, errs, "o-", color=COLORS[m], label=f"{LABELS[m]}: slope {slope:.2f}")
        print(f"  {LABELS[m]:16s} convergence slope: {slope:.2f}")
    ax.set_xlabel("time step dt")
    ax.set_ylabel("|r(T) - r(0)| after one period")
    ax.set_title("Convergence: Euler ~1, Verlet ~2, RK4 ~4")
    ax.legend()
    save(fig, "orbit_convergence.png")


def oscillator_plot():
    omega0, x0, v0 = 2 * np.pi, 1.0, 0.0
    t = np.linspace(0, 5, 501)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(7, 6), sharex=True)
    for zeta, style in ((0.1, "-"), (1.0, "--")):
        ex = oscillator.exact(t, x0, v0, omega0, zeta)
        num = oscillator.solve_scipy(t, x0, v0, omega0, zeta)
        _, rk = oscillator.solve_rk4(5, 500, x0, v0, omega0, zeta)
        ax1.plot(t, ex, "k" + style, lw=2, alpha=0.3, label=f"exact, zeta={zeta}")
        ax1.plot(t[::10], num[::10], "o", ms=3, label=f"solve_ivp, zeta={zeta}")
        ax2.semilogy(t[1:], np.abs(num - ex)[1:], style, color="tab:orange", label=f"solve_ivp, zeta={zeta}")
        ax2.semilogy(t[1:], np.abs(rk - ex)[1:], style, color="tab:blue", label=f"RK4 dt=0.01, zeta={zeta}")
        print(f"  zeta={zeta}: max error solve_ivp {np.abs(num - ex).max():.1e}, RK4 {np.abs(rk - ex).max():.1e}")
    ax1.set_ylabel("x")
    ax1.set_title("Damped oscillator: numerical vs closed form")
    ax1.legend(fontsize=8)
    ax2.set_xlabel("t")
    ax2.set_ylabel("|x - x_exact|")
    ax2.legend(fontsize=8)
    save(fig, "oscillator.png")


def heat_plot(nx=51, alpha=1.0, t_end=0.1):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
    x, u, t = heat1d.ftcs(nx, 0.4, alpha, t_end)
    x_fine = np.linspace(0, 1, 200)
    ax1.plot(x_fine, heat1d.exact(x_fine, t, alpha), "k-", label="exact")
    ax1.plot(x, u, "o", ms=4, color="tab:blue", label="FTCS, r = 0.4")
    ax1.plot(x_fine, np.sin(np.pi * x_fine), ":", color="gray", label="initial")
    ax1.set_title(f"Stable (r = 0.4), t = {t:.2f}")
    ax1.set_xlabel("x")
    ax1.set_ylabel("u")
    ax1.legend()
    print(f"  r=0.4 max error: {np.abs(u - heat1d.exact(x, t, alpha)).max():.1e}")

    x, u, t = heat1d.ftcs(nx, 0.6, alpha, t_end)
    ax2.plot(x, u, "o-", ms=3, color="tab:red")
    ax2.set_title(f"Unstable (r = 0.6), t = {t:.2f}: max |u| = {np.abs(u).max():.1e}")
    ax2.set_xlabel("x")
    print(f"  r=0.6 max |u|: {np.abs(u).max():.1e}")
    save(fig, "heat1d.png")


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
    print(f"Figures written to {FIG}")
