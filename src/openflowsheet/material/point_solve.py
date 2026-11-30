"""The one-phase state-point solve (LINE07-slice D-S3; ADR 0064 D1's spec residual at π = 1).

**π = 1 has one solver** (D-S3): this module, for any component count. The phase service's fixed
set at π ≥ 2 (`phase/fixed_set.py`, F5) calls it for π = 1 and never re-implements it.

The unknown is the spec's free variable, T for PH and PS. The residual is the spec's extensive
row, r(T) = F(T) − target with F = Ḣ or Ṡ of the point's amounts (ADR 0064 D1; division-free,
Q1.R2), handed in by the caller as a function of T. At one phase F is strictly increasing in T
(∂Ḣ/∂T = n c_p, ∂Ṡ/∂T = n c_p/T), which the solve checks at every sample.

**Safeguarded Newton.** The seed and the bracket are functions of the point's key only (the phase
and the method's declared box, chosen by the caller), never of an earlier solve, so the converged
bits are a pure function of the exact cache key (ADR 0063 D7). Samples of known sign narrow a
bracket; a Newton iterate outside it is replaced by the bracket's midpoint (or, while one side is
still open, clipped to the box); a sample the method refuses (outside the phase's region, e.g. a
VAPOR below saturation) halves the step back towards the last accepted iterate. Convergence is
R-595's rule on consecutive relative Newton corrections (`thermo/iapws95.py`'s `_converged`): a
correction ≤ 4ε, or, at the residual's rounding floor, corrections ≤ √ε that stop shrinking. The
rule is scale-free; the scaled residual (ADR 0063 D6) is reported, never tested.

**The rounding floor in T** (F4 slice review F-1). When the root lies between two adjacent
doubles, the Newton correction rounds to zero (the candidate is the sample itself) or the
bracket's midpoint rounds to one of its ends. Both are a correction of at most one ulp of T,
≤ 4ε relative, so the rule above holds: the solve returns the sample itself, or the bracket end
with the smaller |r| (the lower end on a tie), never re-sampling an end it already holds.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

__all__ = [
    "MAX_ITERATIONS",
    "PointSolution",
    "PointSolveError",
    "Sample",
    "solve_temperature",
]

#: Newton's iteration bound (bisections and halvings count).
MAX_ITERATIONS: Final = 100
#: R-595's rule: relative corrections ≤ 4ε, or ≤ √ε at the floor.
STEP_TOLERANCE: Final = 4.0 * 2.0**-52
FLOOR_ONSET: Final = 2.0**-26


@dataclass(frozen=True, slots=True)
class Sample:
    """r(T) = F(T) − target and dF/dT at one T."""

    residual: float
    slope: float


@dataclass(frozen=True, slots=True)
class PointSolution:
    """The converged free variable, the sample there, and the iterations taken."""

    temperature: float
    sample: Sample
    iterations: int


class PointSolveError(Exception):
    """The solve did not converge, or its residual is not increasing in T (`message` says)."""


type Residual = Callable[[float], Sample | str]


def _converged(step: float, previous: float) -> bool:
    return step <= STEP_TOLERANCE or previous <= step <= FLOOR_ONSET


def solve_temperature(residual: Residual, seed: float, box: tuple[float, float]) -> PointSolution:
    """The T in `box` with r(T) = 0, from `seed`. `residual(T)` returns the sample or the
    method's refusal message. Raises `PointSolveError`."""
    low, high = box
    below = -math.inf  # largest T with r < 0
    above = math.inf  # smallest T with r > 0
    ends: dict[float, Sample] = {}  # the samples at `below` and `above`
    accepted: float | None = None
    previous = math.inf
    t = seed
    for iteration in range(1, MAX_ITERATIONS + 1):
        sample = residual(t)
        if isinstance(sample, str):
            if accepted is None:
                raise PointSolveError(f"refused at the seed T = {t!r} K: {sample}")
            t = accepted + 0.5 * (t - accepted)
            previous = math.inf
            continue
        if not sample.slope > 0.0 or not math.isfinite(sample.residual):
            raise PointSolveError(
                f"residual not increasing at T = {t!r} K (slope {sample.slope!r})"
            )
        if sample.residual == 0.0:
            return PointSolution(t, sample, iteration)
        if sample.residual < 0.0:
            if t > below:
                below = t
                ends[t] = sample
        elif t < above:
            above = t
            ends[t] = sample
        accepted = t
        candidate = t - sample.residual / sample.slope
        if candidate == t:  # the correction is below T's ulp: the floor (module docstring)
            return PointSolution(t, sample, iteration)
        newton = below < candidate < above and low <= candidate <= high
        if not newton:
            if math.isfinite(below) and math.isfinite(above):
                candidate = 0.5 * (below + above)
                if candidate in (below, above):  # adjacent doubles: the floor
                    lower, upper = ends[below], ends[above]
                    if abs(upper.residual) < abs(lower.residual):
                        return PointSolution(above, upper, iteration)
                    return PointSolution(below, lower, iteration)
            else:
                candidate = min(max(candidate, low), high)
                if candidate == t:
                    raise PointSolveError(
                        f"no root in [{low!r}, {high!r}] K: r = {sample.residual!r} at the "
                        f"box end {t!r} K"
                    )
        step = abs(candidate - t) / abs(t)
        if newton and _converged(step, previous):
            final = residual(candidate)
            if isinstance(final, str):
                raise PointSolveError(f"refused at the converged T = {candidate!r} K: {final}")
            return PointSolution(candidate, final, iteration + 1)
        previous = step if newton else math.inf
        t = candidate
    raise PointSolveError(f"not converged in {MAX_ITERATIONS} iterations (last T = {t!r} K)")
