"""F4-FR1 (F4 slice review F-1): the π = 1 point solve at its rounding floor in T. When the root
lies between two adjacent doubles the solve returns, converged by R-595's step rule (a correction
of at most one ulp), the sample itself or the bracket end with the smaller |r|; it never repeats
an end until the iteration bound. The model-level cases (O-1, Q1.A2 at n in {1, 7, 100} mol/s,
FB-04's inlet) are in `test_material_model.py`."""

from __future__ import annotations

import math
from collections.abc import Callable

from openflowsheet.material.point_solve import MAX_ITERATIONS, Sample, solve_temperature

A = 300.0
B = math.nextafter(A, math.inf)
BOX = (200.0, 400.0)


def _step(above: float) -> Callable[[float], Sample]:
    """r = −1 at T ≤ A, `above` at T ≥ B; a slope so small that every Newton step leaves the box
    or the bracket, so the solve bisects down to the adjacent pair (A, B)."""

    def residual(t: float) -> Sample:
        return Sample(-1.0 if t <= A else above, 1.0e-3)

    return residual


def test_collapsed_bracket_returns_the_end_with_the_smaller_residual() -> None:
    for above, expected in ((0.5, B), (2.0, A), (1.0, A)):  # a tie returns the lower end
        solution = solve_temperature(_step(above), 250.0, BOX)
        assert solution.temperature == expected, (above, solution)
        assert solution.sample.residual == (-1.0 if expected == A else above)
        assert solution.iterations < MAX_ITERATIONS


def test_a_correction_below_the_ulp_of_t_returns_the_sample() -> None:
    """r = s·(T − A) − 0.4·ulp·s: no double is a root; Newton's correction at A rounds to A."""
    slope = 1.0e9
    ulp = B - A

    def residual(t: float) -> Sample:
        return Sample(slope * (t - A) - 0.4 * ulp * slope, slope)

    solution = solve_temperature(residual, 250.0, BOX)
    assert solution.temperature == A
    assert solution.sample.residual == residual(A).residual


def test_the_result_is_a_function_of_the_key_only() -> None:
    first = solve_temperature(_step(0.5), 250.0, BOX)
    assert solve_temperature(_step(0.5), 250.0, BOX) == first
