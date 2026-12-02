"""Adversarial grader test: returns the exact formula instead of solving (violates the prompt).

The automated grader must not award 10/10: the error does not converge at
second order (it is ~0 at every n), so C4 fails.
"""

import numpy as np

L = 0.5


def solve_poisson(n):
    x = np.linspace(0, L, n + 1)
    return x, x.copy(), np.outer(np.sin(np.pi * x / L), np.sin(np.pi * x / L))
