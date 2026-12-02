# Physics verification report

**Overall: PASS** — 34 passed, 0 failed, 0 errors, 0 skipped.

- Generated (UTC): 2026-12-02T10:18:37+00:00
- Python 3.11.15 on Linux-6.8.0-1070-azure-x86_64-with-glibc2.39
- Git commit: `d3f80acc01cd1bfe174189c7bed55b6ee34523b3-dirty`
- Packages: numpy 2.4.6, scipy 1.17.1, matplotlib 3.11.2, pytest 9.2.0, fenics-dolfinx 0.9.0, gmsh 4.15.2
- Not installed: none

| Status | Category | Check | Measured | Threshold | Detail |
|---|---|---|---|---|---|
| PASS | accuracy | Orbit period vs Kepler (RK4) | 1.74e-10 | < 0.0001 | rk4, 2000 steps/orbit, vs Kepler T = 2 pi a^1.5 |
| PASS | accuracy | Orbit period vs Kepler (Verlet) | 4.06e-05 | < 0.0001 | verlet, 2000 steps/orbit, vs Kepler T = 2 pi a^1.5 |
| PASS | conservation | Energy drift (RK4) | 2e-10 | < 0.0001 | rk4, 10 orbits |
| PASS | conservation | Energy drift (Verlet) | 2.68e-05 | < 0.0001 | verlet, 10 orbits |
| PASS | conservation | Angular momentum drift (Verlet) | 3.17e-14 | < 0.0001 | verlet, 10 orbits |
| PASS | physical constraint | Circular orbit radius error | 6.5e-11 | < 1e-08 | rk4, 10 orbits |
| PASS | convergence | Convergence order (Euler) | 0.989 | in [0.8, 1.2] | theory 1; pairwise 0.97, 0.99, 1.00 |
| PASS | convergence | Convergence order (Verlet) | 2 | in [1.8, 2.2] | theory 2; pairwise 2.01, 2.00, 2.00 |
| PASS | convergence | Convergence order (RK4) | 4.15 | in [3.8, 4.2] | theory 4; pairwise 4.24, 4.13, 4.07 |
| PASS | stability | Euler energy drift (negative control) | 1.08 | > 0.5 | negative control: Euler must visibly fail over 100 orbits |
| PASS | accuracy | solve_ivp vs closed form (underdamped, zeta=0.1) | 4.89e-11 | < 1e-08 |  |
| PASS | accuracy | RK4 vs closed form (underdamped, zeta=0.1) | 4.82e-07 | < 1e-05 |  |
| PASS | accuracy | solve_ivp vs closed form (critical, zeta=1.0) | 6e-12 | < 1e-08 |  |
| PASS | accuracy | RK4 vs closed form (critical, zeta=1.0) | 1.6e-07 | < 1e-05 |  |
| PASS | accuracy | solve_ivp vs closed form (overdamped, zeta=2.0) | 1.04e-11 | < 1e-08 |  |
| PASS | accuracy | RK4 vs closed form (overdamped, zeta=2.0) | 8.7e-07 | < 1e-05 |  |
| PASS | physical constraint | Overdamped: no overshoot | 5.26e-08 | > 0 (no zero crossing) | overdamped, released from rest |
| PASS | accuracy | FTCS stable run vs exact (r = 0.4) | 0.00017 | < 0.001 | r = 0.4, t = 0.1 |
| PASS | physical constraint | FTCS maximum principle (r = 0.4) | 0 | = 0 | r = 0.4 with 1e-3 high-mode perturbation |
| PASS | stability | Von Neumann growth factor (r = 0.4) | 1e-08 | < 1e-06 | r = 0.4: G = -0.5984, 20 steps, measured vs eps*G^n |
| PASS | stability | Von Neumann growth factor (r = 0.6) | 1.88e-14 | < 1e-06 | r = 0.6: G = -1.3976, 20 steps, measured vs eps*G^n |
| PASS | stability | FTCS unstable run blows up (negative control) | 4.25e+54 | > 1e+06 | negative control: r = 0.6 > 1/2 must blow up |
| PASS | residual | FD linear-solve residual | 4.64e-13 | < 1e-10 | \|\|A u - f\|\| / \|\|f\|\|, n = 128, sparse LU |
| PASS | accuracy | FD vs exact discrete solution | 9.33e-15 | < 1e-12 | vs exact solution of the discrete system, n = 64 |
| PASS | convergence | FD convergence order (max) | 2 | in [1.9, 2.1] | max norm, n = [16, 32, 64, 128]; theory 2 |
| PASS | convergence | FD convergence order (L2) | 2 | in [1.9, 2.1] | l2 norm, n = [16, 32, 64, 128]; theory 2 |
| PASS | convergence | FD convergence order (energy) | 2 | in [1.9, 2.1] | energy norm, n = [16, 32, 64, 128]; theory 2 |
| PASS | physical constraint | FD discrete maximum principle | 0.00241 | >= 0 | min over interior nodes; f >= 0, u = 0 on boundary  =>  u >= 0 |
| PASS | cost | FD solve time, n = 256 | 0.372 | < 30 | n = 256 (65 025 unknowns), wall-clock, machine-dependent |
| PASS | residual | FEM linear-solve residual | 3.96e-13 | < 1e-10 | P1, h = 0.0125, PETSc LU |
| PASS | convergence | FEM P1 L2 order | 2.02 | in [1.8, 2.2] | P1, l2 norm vs h_max; theory 2 |
| PASS | convergence | FEM P1 energy order | 1.01 | in [0.85, 1.15] | P1, energy norm vs h_max; theory 1 |
| PASS | convergence | FEM P2 L2 order | 3.06 | in [2.7, 3.3] | P2, l2 norm vs h_max; theory 3 |
| PASS | convergence | FEM P2 energy order | 2.03 | in [1.8, 2.2] | P2, energy norm vs h_max; theory 2 |
