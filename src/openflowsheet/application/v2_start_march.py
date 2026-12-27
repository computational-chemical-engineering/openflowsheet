"""What the starts of `std.cstr` and `std.pfr` share: the rates at an evaluated point with their
derivatives to the extents, and the march of an ideally mixed tank's own start-up (X13-spec 3.2;
D08-X13-R5, ruling 7).

    end = settled(rates, extents, total)        # dξ/ds = f(ξ), rates(ξ) = (f, df/dξ)

`settled` is the second start, after a failed solve only: a tank that heats itself faster than its
flow cools it has f'(0) > 0, so that Newton's first step goes to a negative extent, but its start-up
ends at a steady state: with one reaction the first above ξ = 0. The steps are linearly implicit.
The verifier's march (`verify/plug_flow_check.py`) shares no code with this module.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Final

import numpy as np
import numpy.typing as npt

from openflowsheet.compile.spec import DomainError
from openflowsheet.material.model import StatePointRefusedError
from openflowsheet.std.rate_law import RateState, rate_of
from openflowsheet.units_v2.types import BoundReaction

__all__ = ["STEADY", "End", "ExhaustedError", "PointRates", "Rates", "coefficients", "settled"]

type Array = npt.NDArray[Any]
#: f and df/dξ at the extents ξ; a `DomainError` or a refused point is a state outside the unit's
#: domain.
type Rates = Callable[[Array], tuple[Array, Array]]

#: The constants of X13-spec 3.2: the error of one step over the total feed (and the first move),
#: the last Newton step over the total feed, the least move a shorter step is tried for, and the
#: number of accepted steps.
_ERROR: Final = 1e-2
_SETTLED: Final = 1e-10
_LEAST: Final = 1e-6
_STEPS: Final = 400
#: Below this part of the slope's largest entry a growth or a singular value is rounding.
_SINGULAR: Final = 1e-9
#: How a march ends that found a steady state. The others: `exhausted`, `domain`, `steps`.
STEADY: Final = "steady"


class ExhaustedError(DomainError):
    """The extents use more of a component than there is."""


@dataclass(frozen=True)
class End:
    """Where a march ended, and how (`STEADY`)."""

    extents: Array
    reason: str


def coefficients(reactions: Sequence[BoundReaction], names: Sequence[str]) -> Array:
    """ν, a row per component of `names` and a column per reaction."""
    held = [{c: p / q for c, p, q in reaction.stoichiometry} for reaction in reactions]
    return np.array([[nu.get(c, 0.0) for nu in held] for c in names], dtype=float)


@dataclass(frozen=True)
class PointRates:
    """The rate laws of `reactions` read from the outputs of a point with one phase or more: the
    names of its `outputs` and its `slots`, and ν of the components `names`."""

    reactions: tuple[BoundReaction, ...]
    names: tuple[str, ...]
    nu: Array
    outputs: tuple[str, ...]
    slots: tuple[str, ...]
    pressure: float

    def at(self, outputs: Array, amounts: Array) -> list[float]:
        """r, mol/(m³ s), of each reaction."""
        values = dict(zip(self.outputs, outputs, strict=True))
        held = [values[f"{slot}.n"] for slot in self.slots]

        def mean(output: str) -> float:
            read = (values[f"{slot}.{output}"] for slot in self.slots)
            return math.fsum(n * y for n, y in zip(held, read, strict=True)) / math.fsum(held)

        total = float(amounts.sum())
        fractions = {c: float(n) / total for c, n in zip(self.names, amounts, strict=True)}
        state = RateState(float(values["T"]), self.pressure, fractions, mean)
        return [rate_of(reaction, state, math) for reaction in self.reactions]

    def with_slope(self, outputs: Array, along: Array, amounts: Array) -> tuple[Array, Array]:
        """The rates and their derivatives to the extents, `along` being that of the outputs: a
        difference of the rate law along each column, on the side where no amount is negative."""
        rates = np.array(self.at(outputs, amounts))
        slope = np.zeros((len(rates), len(rates)))
        for s in range(len(rates)):
            size = 1e-7 * float(amounts.sum())
            if np.any(amounts + size * self.nu[:, s] < 0.0):
                size = -size
            moved = outputs + size * along[:, s], amounts + size * self.nu[:, s]
            if not np.any(moved[1] < 0.0):  # else both directions leave the feasible set
                slope[:, s] = (np.array(self.at(*moved)) - rates) / size
        return rates, slope


def _tried(rates: Rates, extents: Array) -> tuple[Array, Array] | str:
    """`rates` at `extents`, or why there is no state there: `exhausted` or `domain`."""
    try:
        f, slope = rates(extents)
    except ExhaustedError:
        return "exhausted"
    except (DomainError, StatePointRefusedError):
        return "domain"
    return (f, slope) if np.isfinite(f).all() and np.isfinite(slope).all() else "domain"


def _growth(slope: Array) -> float:
    """The largest real part of the eigenvalues of `slope`."""
    return float(np.linalg.eigvals(slope).real.max())


def settled(rates: Rates, extents: Sequence[float], total: float) -> End:
    """The end of dξ/ds = f(ξ) from `extents`, `total` the total feed (module docstring). A step is
    never longer than half the growth time of a perturbation, which could jump over a root."""
    xi = np.array(extents, dtype=float)
    here = _tried(rates, xi)
    if isinstance(here, str):
        return End(xi, here)
    f, slope = here
    if not np.any(f):
        return End(xi, STEADY)
    step, accepted = _ERROR * total / float(np.abs(f).max()), 0
    while accepted < _STEPS:
        growth = _growth(slope)
        if growth > 0.0:
            step = min(step, 0.5 / growth)
        move = np.linalg.solve(np.eye(len(xi)) / step - slope, f)
        after = _tried(rates, xi + move)
        if isinstance(after, str):
            if float(np.abs(move).max()) < _LEAST * total:
                return End(xi, after)
            step /= 4.0
            continue
        error = step / 2.0 * float(np.abs(after[0] - f).max()) / total
        change = 0.9 * math.sqrt(_ERROR / max(error, 1e-300))
        if error > _ERROR:
            step *= max(0.1, change)
            continue
        (f, slope), xi, accepted = after, xi + move, accepted + 1
        if _at_rest(f, slope, total):
            return End(xi, STEADY)
        step *= min(10.0, change)
    return End(xi, "steps")


def _at_rest(f: Array, slope: Array, total: float) -> bool:
    """Whether no perturbation grows and Newton's step from the state is below `_SETTLED` of the
    feed. Reactions that stop together leave a line of rest states, along which `slope` is singular
    and its eigenvalue rounding of either sign: hence the bound on the growth and the least-squares
    step. What of f no step removes has to be as small, else the state still moves."""
    size = float(np.abs(slope).max())
    if _growth(slope) > _SINGULAR * size:
        return False
    move = np.linalg.lstsq(slope, f, rcond=_SINGULAR)[0]
    left = float(np.abs(f - slope @ move).max())
    small = _SETTLED * total
    return float(np.abs(move).max()) <= small and left <= small * size
