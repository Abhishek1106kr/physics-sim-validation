"""Input validation and result sanity checks shared by every solver.

Each helper either returns quietly or raises a specific exception with a
message that names the offending parameter. Solvers call these at entry so a
bad argument fails loudly and early, instead of producing a plausible-looking
but meaningless array (for example a negative time step that integrates
backwards in time, or NaN that silently propagates into every later value).
"""

import math
from numbers import Integral, Real

import numpy as np


class NonFiniteResultError(ArithmeticError):
    """A computation produced NaN or +/-inf.

    Raised instead of returning the array, so callers cannot accidentally
    treat a blown-up simulation as a valid result.
    """


class SolverFailureError(RuntimeError):
    """An external solver (e.g. scipy.integrate.solve_ivp) reported failure."""


def require_finite_real(name: str, value: float) -> None:
    """Reject non-numbers, bools, NaN and infinities."""
    # bool is a subclass of int in Python; True as a time step is a bug, not 1.0.
    if isinstance(value, bool) or not isinstance(value, Real):
        raise TypeError(f"{name} must be a real number, got {type(value).__name__}")
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite, got {value}")


def require_positive(name: str, value: float) -> None:
    """value must be a finite real number > 0."""
    require_finite_real(name, value)
    if value <= 0:
        raise ValueError(f"{name} must be > 0, got {value}")


def require_nonnegative(name: str, value: float) -> None:
    """value must be a finite real number >= 0."""
    require_finite_real(name, value)
    if value < 0:
        raise ValueError(f"{name} must be >= 0, got {value}")


def require_int_at_least(name: str, value: int, minimum: int) -> None:
    """value must be an integer (not a float like 10.0) and >= minimum."""
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise TypeError(f"{name} must be an integer, got {type(value).__name__}")
    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {value}")


def require_finite_array(name: str, arr: np.ndarray) -> None:
    """Raise NonFiniteResultError if any entry of arr is NaN or infinite."""
    arr = np.asarray(arr)
    if not np.all(np.isfinite(arr)):
        n_bad = int(np.size(arr) - np.count_nonzero(np.isfinite(arr)))
        raise NonFiniteResultError(f"{name} contains {n_bad} non-finite value(s) (NaN or inf)")
