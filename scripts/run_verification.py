"""Run every physics verification check and write structured reports. From the repo root:

    python scripts/run_verification.py

Writes reports/verification_report.json and reports/verification_report.md.
Each check runs fresh (nothing is read from earlier results) and ends as
PASS, FAIL, SKIPPED (optional dependency missing) or ERROR (exception).
Exit code is 0 only if no check FAILed or ERRORed.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from src import heat1d, orbit, oscillator, poisson  # noqa: E402
from src.verification import (  # noqa: E402
    Measurement,
    VerificationReport,
    bounds_violation,
    invariant_drift,
    max_abs_error,
    observed_order,
    run_check,
    timed,
)

FEM_DEPS = ("gmsh", "dolfinx", "mpi4py", "petsc4py", "ufl")


def below(value: float, limit: float, detail: str = "") -> Measurement:
    return Measurement(value, f"< {limit:g}", value < limit, detail)


def above(value: float, limit: float, detail: str = "") -> Measurement:
    return Measurement(value, f"> {limit:g}", value > limit, detail)


def within(value: float, lo: float, hi: float, detail: str = "") -> Measurement:
    return Measurement(value, f"in [{lo:g}, {hi:g}]", lo <= value <= hi, detail)


# ----------------------------------------------------------------- orbit
A, E = 1.0, 0.5
T = orbit.kepler_period(A)


def orbit_checks():
    def period(method):
        states = orbit.simulate(method, A, E, T / 2000, 2200)
        rel = abs(orbit.measure_period(states, T / 2000) - T) / T
        return below(rel, 1e-4, f"{method}, 2000 steps/orbit, vs Kepler T = 2 pi a^1.5")

    def energy(method):
        drift = invariant_drift(orbit.energy(orbit.simulate(method, A, E, T / 2000, 20000)))
        return below(drift, 1e-4, f"{method}, 10 orbits")

    def ang_mom(method):
        drift = invariant_drift(orbit.angular_momentum(orbit.simulate(method, A, E, T / 2000, 20000)))
        return below(drift, 1e-4, f"{method}, 10 orbits")

    def order(method, ns, expected):
        ns = np.array(ns)
        errs = np.array([orbit.endpoint_error(method, A, E, int(n)) for n in ns])
        o = observed_order(T / ns, errs)
        return within(o.fitted, expected - 0.2, expected + 0.2,
                      f"theory {expected}; pairwise {', '.join(f'{p:.2f}' for p in o.pairwise)}")

    def euler_negative_control():
        drift = invariant_drift(orbit.energy(orbit.simulate("euler", A, E, T / 200, 20000)))
        return above(drift, 0.5, "negative control: Euler must visibly fail over 100 orbits")

    def circular():
        s = orbit.simulate("rk4", 1.0, 0.0, T / 1000, 10000)
        return below(float(np.max(np.abs(np.linalg.norm(s[:, :2], axis=1) - 1))), 1e-8, "rk4, 10 orbits")

    return [
        run_check("Orbit period vs Kepler (RK4)", "accuracy", lambda: period("rk4")),
        run_check("Orbit period vs Kepler (Verlet)", "accuracy", lambda: period("verlet")),
        run_check("Energy drift (RK4)", "conservation", lambda: energy("rk4")),
        run_check("Energy drift (Verlet)", "conservation", lambda: energy("verlet")),
        run_check("Angular momentum drift (Verlet)", "conservation", lambda: ang_mom("verlet")),
        run_check("Circular orbit radius error", "physical constraint", circular),
        run_check("Convergence order (Euler)", "convergence", lambda: order("euler", [4000, 8000, 16000, 32000], 1)),
        run_check("Convergence order (Verlet)", "convergence", lambda: order("verlet", [200, 400, 800, 1600], 2)),
        run_check("Convergence order (RK4)", "convergence", lambda: order("rk4", [200, 400, 800, 1600], 4)),
        run_check("Euler energy drift (negative control)", "stability", euler_negative_control),
    ]


# ----------------------------------------------------------- oscillator
def oscillator_checks():
    omega0, t = 2 * np.pi, np.linspace(0, 10, 1001)
    names = {0.1: "underdamped", 1.0: "critical", 2.0: "overdamped"}
    checks = []
    for zeta, label in names.items():
        exact = oscillator.exact(t, 1.0, 0.0, omega0, zeta)
        checks.append(run_check(
            f"solve_ivp vs closed form ({label}, zeta={zeta})", "accuracy",
            lambda z=zeta, ex=exact: below(max_abs_error(oscillator.solve_scipy(t, 1.0, 0.0, omega0, z), ex), 1e-8),
        ))
        checks.append(run_check(
            f"RK4 vs closed form ({label}, zeta={zeta})", "accuracy",
            lambda z=zeta, ex=exact: below(max_abs_error(oscillator.solve_rk4(10.0, 1000, 1.0, 0.0, omega0, z)[1], ex), 1e-5),
        ))

    def no_overshoot():
        x = oscillator.exact(t, 1.0, 0.0, omega0, 2.0)
        return Measurement(float(x.min()), "> 0 (no zero crossing)", bool(np.all(x > 0)),
                           "overdamped, released from rest")

    checks.append(run_check("Overdamped: no overshoot", "physical constraint", no_overshoot))
    return checks


# ----------------------------------------------------------------- heat
def heat_checks():
    nx, alpha = 51, 1.0

    def stable_accuracy():
        x, u, tt = heat1d.ftcs(nx, 0.4, alpha, 0.1)
        return below(max_abs_error(u, heat1d.exact(x, tt, alpha)), 1e-3, "r = 0.4, t = 0.1")

    def maximum_principle():
        _, u, _ = heat1d.ftcs(nx, 0.4, alpha, 0.1, perturbation=1e-3)
        # Initial data lies in [-1e-3, 1 + 1e-3]; diffusion cannot leave that range.
        return Measurement(bounds_violation(u, -1e-3, 1 + 1e-3), "= 0", bounds_violation(u, -1e-3, 1 + 1e-3) == 0,
                           "r = 0.4 with 1e-3 high-mode perturbation")

    def von_neumann(r):
        # 20 steps, eps = 1e-3: the mode stays far above roundoff even when it decays.
        eps, n = 1e-3, 20
        dt = r * (1.0 / (nx - 1)) ** 2 / alpha
        _, u, _ = heat1d.ftcs(nx, r, alpha, n * dt, perturbation=eps)
        G = heat1d.amplification_factor(r, nx - 2, nx)
        rel = abs(heat1d.mode_amplitude(u, nx - 2) / (eps * G**n) - 1)
        return below(rel, 1e-6, f"r = {r}: G = {G:.4f}, {n} steps, measured vs eps*G^n")

    def unstable_grows():
        _, u, _ = heat1d.ftcs(nx, 0.6, alpha, 0.1, perturbation=1e-6)
        return above(float(np.max(np.abs(u))), 1e6, "negative control: r = 0.6 > 1/2 must blow up")

    return [
        run_check("FTCS stable run vs exact (r = 0.4)", "accuracy", stable_accuracy),
        run_check("FTCS maximum principle (r = 0.4)", "physical constraint", maximum_principle),
        run_check("Von Neumann growth factor (r = 0.4)", "stability", lambda: von_neumann(0.4)),
        run_check("Von Neumann growth factor (r = 0.6)", "stability", lambda: von_neumann(0.6)),
        run_check("FTCS unstable run blows up (negative control)", "stability", unstable_grows),
    ]


# -------------------------------------------------------------- poisson
def poisson_checks():
    ns = [16, 32, 64, 128]

    def fd_residual():
        # Roundoff in a direct solve scales like cond(A) * 1e-16 ~ 1e4 * 1e-16 here.
        return below(poisson.solve_fd(128)[3], 1e-10, "||A u - f|| / ||f||, n = 128, sparse LU")

    def fd_discrete_exact():
        U = poisson.solve_fd(64)[2]
        return below(float(np.max(np.abs(U - poisson.discrete_exact_fd(64)))), 1e-12,
                     "vs exact solution of the discrete system, n = 64")

    def fd_order(norm):
        errs = [poisson.grid_errors(*poisson.solve_fd(n)[:3])[norm] for n in ns]
        o = observed_order(1 / np.array(ns), np.array(errs))
        return within(o.fitted, 1.9, 2.1, f"{norm} norm, n = {ns}; theory 2")

    def fd_max_principle():
        interior_min = float(poisson.solve_fd(64)[2][1:-1, 1:-1].min())
        return Measurement(interior_min, ">= 0", interior_min >= 0,
                           "min over interior nodes; f >= 0, u = 0 on boundary  =>  u >= 0")

    def fd_cost():
        _, seconds = timed(poisson.solve_fd, 256)
        return below(seconds, 30.0, "n = 256 (65 025 unknowns), wall-clock, machine-dependent")

    def fem_order(degree, norm, expected, tol):
        from src.poisson_fem import solve_fem

        rows = [solve_fem(h, degree) for h in (0.1, 0.05, 0.025, 0.0125)]
        o = observed_order([r["h_max"] for r in rows], [r["errors"][norm] for r in rows])
        return within(o.fitted, expected - tol, expected + tol, f"P{degree}, {norm} norm vs h_max; theory {expected}")

    def fem_residual():
        from src.poisson_fem import solve_fem

        return below(solve_fem(0.0125, 1)["residual"], 1e-10, "P1, h = 0.0125, PETSc LU")

    return [
        run_check("FD linear-solve residual", "residual", fd_residual),
        run_check("FD vs exact discrete solution", "accuracy", fd_discrete_exact),
        run_check("FD convergence order (max)", "convergence", lambda: fd_order("max")),
        run_check("FD convergence order (L2)", "convergence", lambda: fd_order("l2")),
        run_check("FD convergence order (energy)", "convergence", lambda: fd_order("energy")),
        run_check("FD discrete maximum principle", "physical constraint", fd_max_principle),
        run_check("FD solve time, n = 256", "cost", fd_cost),
        run_check("FEM linear-solve residual", "residual", fem_residual, requires=FEM_DEPS),
        run_check("FEM P1 L2 order", "convergence", lambda: fem_order(1, "l2", 2, 0.2), requires=FEM_DEPS),
        run_check("FEM P1 energy order", "convergence", lambda: fem_order(1, "energy", 1, 0.15), requires=FEM_DEPS),
        run_check("FEM P2 L2 order", "convergence", lambda: fem_order(2, "l2", 3, 0.3), requires=FEM_DEPS),
        run_check("FEM P2 energy order", "convergence", lambda: fem_order(2, "energy", 2, 0.2), requires=FEM_DEPS),
    ]


def main() -> int:
    report = VerificationReport("Physics verification report")
    for group in (orbit_checks, oscillator_checks, heat_checks, poisson_checks):
        report.checks.extend(group())
    out = ROOT / "reports"
    out.mkdir(exist_ok=True)
    report.write_json(out / "verification_report.json")
    report.write_markdown(out / "verification_report.md")
    n = report.counts()
    print(f"Overall: {report.overall()}  ({n['PASS']} pass, {n['FAIL']} fail, "
          f"{n['ERROR']} error, {n['SKIPPED']} skipped)")
    for c in report.checks:
        if c.status != "PASS":
            print(f"  {c.status:7s} {c.name}: {c.detail}")
    return 0 if report.overall() in ("PASS", "SKIPPED") else 1


if __name__ == "__main__":
    sys.exit(main())
