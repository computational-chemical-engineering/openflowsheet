"""The difference formula of one step and the rows it reads (design note F7-refresh 3.6).

At the end of a step of length h, `x' = a x + sum_j w_j x_j`, x_j the history's row j, newest first,
and `a + sum w_j = 0`. The coefficients come from h and the ages of the rows, so a trial at another
length is another formula over the same rows. Nothing here or in the loop assumes the order.

- `bdf.fixed1` is F7's harness: order 1 at a fixed step length.
- `bdf.variable` is the BDF of order 1 to 5 with fixed leading coefficient (Brenan, Campbell and
  Petzold 1996, chapter 5; `docs/design/TX-design.md` 2.1). With l_j the Lagrange polynomials over
  the newest k + 1 rows, the predictor is `x^P = sum_j l_j(s_new) x_j`, `a = (sum_{j=1..k} 1/j)/h`
  and `w_j = l_j'(s_new) - a l_j(s_new)`. Everything is computed from the rows at each step and no
  table is carried, so the rows are the whole memory.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    import numpy as np
    import numpy.typing as npt

__all__ = [
    "BDF_FIXED1",
    "BDF_VARIABLE",
    "ROWS_KEPT",
    "HistoryRow",
    "Integrator",
    "StepFormula",
    "TrajectoryRow",
    "combined",
    "extrapolation",
]

#: The rows that the loop keeps: order 5 and the test for order 6 read k + 2 = 7.
ROWS_KEPT: Final = 7


def combined(
    weights: Sequence[float], rows: Sequence[npt.NDArray[np.float64]]
) -> npt.NDArray[np.float64]:
    """The sum of the newest rows times `weights`, one row per weight."""
    found = weights[0] * rows[0]
    for weight, row in zip(weights[1:], rows[1:], strict=False):
        found = found + weight * row
    return found


@dataclass(frozen=True, slots=True)
class StepFormula:
    """`w` has one weight per history row used."""

    order: int
    h: float
    a: float
    w: tuple[float, ...]

    def past(self, rows: Sequence[npt.NDArray[np.float64]]) -> npt.NDArray[np.float64]:
        """psi = sum_j w_j rows_j, as `-a rows_0 + sum_(j>=1) w_j (rows_j - rows_0)`: the same sum
        by a + sum w = 0. The stored numbers miss that by up to 91 ulp, and a content that nothing
        enters or leaves would gain so much of itself in a step (TX-design 16.1, (e))."""
        newest = rows[0]
        found = -self.a * newest
        if len(self.w) == 1:
            return found
        apart = [row - newest for row in rows[1 : len(self.w)]]
        return found + combined(self.w[1:], apart)


@dataclass(frozen=True, slots=True)
class HistoryRow:
    """An accepted state and the ledger's running integrals there (`ledger.Ledger`), at `s`, the
    time since the last restart (`RunState.t_r`): a step can be shorter than one ulp of the global
    time, so every length and age is formed from `s` (TX-design 2.1). `order` is that
    of the step that ends here, 0 for an initial or re-initialised state. `own`: the balance rows'
    own values X of the differential columns, in the map's order; only psi reads them
    (`docs/design/TX-design.md` section 3). In `q` the integral of an interface is that since the
    last restart (`Ledger.restarted`)."""

    s: float
    order: int
    x: npt.NDArray[np.float64]
    own: npt.NDArray[np.float64]
    q: npt.NDArray[np.float64]

    def without(self, columns: Sequence[int], places: Sequence[int]) -> HistoryRow:
        """The row with `columns` of x and `places` of `own` at +0.0."""
        x, own = self.x.copy(), self.own.copy()
        x[columns], own[places] = 0.0, 0.0
        return replace(self, x=x, own=own)


@dataclass(frozen=True, slots=True)
class TrajectoryRow:
    """What a run hands out of an accepted state: the global time `t` beside `s`, and in `q` every
    integral from the start of the run (`Ledger.whole`)."""

    t: float
    s: float
    order: int
    x: npt.NDArray[np.float64]
    q: npt.NDArray[np.float64]

    @classmethod
    def of(cls, t: float, row: HistoryRow, whole: npt.NDArray[np.float64]) -> TrajectoryRow:
        return cls(t, row.s, row.order, row.x, whole)


@dataclass(frozen=True, slots=True)
class Integrator:
    """`formula(h, ages)`: the formula of a step of length h over rows of those ages (the newest is
    of age 0). A step of order k reads `k + extra_rows` rows, or what there is after a restart; the
    number of ages gives the formula its order. `predictor(h, ages)`: one weight per row; without
    one the iteration starts on the line through the last two rows."""

    id: str
    version: str
    order: int
    formula: Callable[[float, Sequence[float]], StepFormula]
    extra_rows: int = 0
    predictor: Callable[[float, Sequence[float]], tuple[float, ...]] | None = None

    def rows_at(self, order: int, held: int) -> int:
        """The rows that a step of `order` reads of `held`."""
        return min(order + self.extra_rows, held)

    def order_over(self, order: int, held: int) -> int:
        """The order that a step of `order` has over `held` rows."""
        return max(1, min(order, held - self.extra_rows))


BDF_FIXED1: Final = Integrator(
    "bdf.fixed1", "1", 1, lambda h, ages: StepFormula(1, h, 1.0 / h, (-1.0 / h,))
)


def extrapolation(h: float, ages: Sequence[float]) -> tuple[float, ...]:
    """The weights l_j(s_new) that take the polynomial through the rows of those ages to a length
    `h` past the newest: the row of age b_j is h + b_j before the new state."""
    back = [h + age for age in ages]
    return tuple(
        math.prod(b / (b - own) for i, b in enumerate(back) if i != j) for j, own in enumerate(back)
    )


def _fixed_leading(h: float, ages: Sequence[float]) -> StepFormula:
    """Order k over k + 1 rows. At order 1 the second row drops out: the implicit Euler step."""
    order = max(1, len(ages) - 1)
    a = sum(1.0 / j for j in range(1, order + 1)) / h
    if order == 1:
        return StepFormula(1, h, a, (-a,))
    inverse = [1.0 / (h + age) for age in ages]
    weights = tuple(
        value * (sum(d for i, d in enumerate(inverse) if i != j) - a)
        for j, value in enumerate(extrapolation(h, ages))
    )
    return StepFormula(order, h, a, weights)


BDF_VARIABLE: Final = Integrator(
    "bdf.variable", "1", 5, _fixed_leading, extra_rows=1, predictor=extrapolation
)
