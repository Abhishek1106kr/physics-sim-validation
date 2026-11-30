# Critique — `flawed_model_answer.py` (Task 1)

**Grader result: 1 / 10 (C1 only). Fails C2, C3 and C4.**

| Quantity | Model answer | Exact | Error |
|---|---|---|---|
| period | 7170.3 s | 7108.1 s | +0.88 % |
| semi-major axis | 8019 "m" | 7.990 × 10⁶ m | factor ~1000 |
| energy drift | 1.6 × 10⁻² | 0 | 10⁴ × over the limit |

The code looks reasonable at first glance: the constants are correct for km units, the
period-detection logic is sound, and the output has the right keys. It has two separate errors.

## Error 1 — unit/scale error in the returned semi-major axis (fails C3)

The answer works in km (GM = 398 600.4418 km³/s², r₀ = 7000 km, v₀ = 8 km/s). That is a valid
and self-consistent choice for the integration, and it is why the **period** comes out in
seconds. But `(min(rs) + max(rs)) / 2` is in **km**, and it is returned under the key
`semi_major_axis_m` with no ×1000 conversion. The prompt says explicitly that all outputs are SI.

*Why it matters:* a value of 8019 m would put the satellite's orbit **inside** Earth
(R⊕ ≈ 6.37 × 10⁶ m). Any physical sanity check catches it. The value 8019 km is also not 7990 km.
That remaining 0.36 % is caused by error 2: the Euler orbit has the wrong shape.

*How the rubric catches it:* C3 compares against the analytic a = 7.990 × 10⁶ m with a 0.1 %
tolerance; a factor-1000 error fails by six orders of magnitude.

## Error 2 — forward Euler causes spurious energy drift (fails C2 and C4)

```python
pos = pos + DT * vel
vel = vel + DT * acc
```

This is forward (explicit) Euler. It is first-order accurate, and for orbits it is
systematically wrong: at every step the velocity update uses the acceleration from the **start**
of the step, so the velocity vector is never rotated far enough. Each step pushes the satellite
slightly outward, adding energy. Over one orbit the specific energy rises by 1.6 %, the orbit
grows, and by Kepler's third law (T ∝ a^{3/2}) the period gets longer: 7170 s instead of 7108 s.

*Why it matters physically:* the only force is conservative gravity, so energy must be exactly
constant. A drift of 10⁻² is not a small numerical nuisance. It is a different, physically
impossible orbit that spirals outward.

*Fix:* use RK4 (4th order, drift ~10⁻¹⁴ at dt = 1 s) or velocity Verlet (symplectic, bounded
energy error). Halving dt with Euler only halves the error; reaching 10⁻⁶ would need about
10⁴ times more steps.

*How the rubric catches it:* C4 checks the reported energy drift directly (limit 10⁻⁶).
C2 catches the *consequence*, because the period is 0.88 % long against a 0.1 % tolerance.
Note that the model honestly reported its own drift. A careful model would have read
`energy_drift = 0.016` in its own output and known something was wrong.
