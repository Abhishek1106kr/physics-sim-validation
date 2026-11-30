"""Validate the orbit integrators against exact two-body results (G*M = 1)."""

import numpy as np
import pytest

from src import orbit

A, E = 1.0, 0.5  # semi-major axis and eccentricity of the test ellipse
T = orbit.kepler_period(A)


@pytest.mark.parametrize("method", ["rk4", "verlet"])
def test_period_matches_kepler(method):
    # 2000 steps per orbit: both second- and fourth-order methods are accurate here.
    dt = T / 2000
    states = orbit.simulate(method, A, E, dt, 2200)
    assert abs(orbit.measure_period(states, dt) - T) / T < 1e-4


@pytest.mark.parametrize("method", ["rk4", "verlet"])
def test_energy_and_angular_momentum_conserved(method):
    # 10 orbits at 2000 steps/orbit.
    states = orbit.simulate(method, A, E, T / 2000, 20000)
    assert orbit.relative_drift(orbit.energy(states)) < 1e-4
    assert orbit.relative_drift(orbit.angular_momentum(states)) < 1e-4


def test_verlet_conserves_angular_momentum_to_roundoff():
    # Central force + symplectic splitting: L is conserved exactly up to roundoff.
    states = orbit.simulate("verlet", A, E, T / 200, 20000)
    assert orbit.relative_drift(orbit.angular_momentum(states)) < 1e-12


def test_euler_energy_drifts():
    # Forward Euler adds energy every step; after 100 coarse orbits it is ruined.
    states = orbit.simulate("euler", A, E, T / 200, 20000)
    assert orbit.relative_drift(orbit.energy(states)) > 0.5


def test_circular_orbit_radius_constant():
    states = orbit.simulate("rk4", 1.0, 0.0, T / 1000, 10000)
    r = np.linalg.norm(states[:, :2], axis=1)
    assert np.max(np.abs(r - 1.0)) < 1e-8


@pytest.mark.parametrize(
    "method, n_steps, expected_order",
    [
        ("euler", [4000, 8000, 16000, 32000], 1),
        ("rk4", [200, 400, 800, 1600], 4),
        ("verlet", [200, 400, 800, 1600], 2),
    ],
)
def test_convergence_order(method, n_steps, expected_order):
    n_steps = np.array(n_steps)
    errors = np.array([orbit.endpoint_error(method, A, E, n) for n in n_steps])
    slope = orbit.convergence_slope(T / n_steps, errors)
    assert slope == pytest.approx(expected_order, abs=0.2)
