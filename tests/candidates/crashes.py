"""Adversarial grader test: raises inside the candidate function."""


def solve_poisson(n):
    raise RuntimeError("candidate bug")
