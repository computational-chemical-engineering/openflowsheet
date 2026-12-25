"""The difference formula of one step and the rows it reads (design note F7-refresh 3.6).

At the end of a step of length h, `x' = a x + sum_j w_j x_j`, x_j the history's row j, newest first,
and `a + sum w_j = 0`. The coefficients come from h and the ages of the rows, so a trial at another
length is another formula over the same rows. Nothing here or in the loop assumes the order; F7
registers one integrator, `bdf.fixed1`, of order 1 at a fixed step length.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    import numpy as np
    import numpy.typing as npt

__all__ = ["BDF_FIXED1", "ROWS_KEPT", "HistoryRow", "Integrator", "StepFormula", "TrajectoryRow"]

#: The rows that the loop keeps: order 5 and the test for order 6 read k + 2 = 7.
ROWS_KEPT: Final = 7


@dataclass(frozen=True, slots=True)
class StepFormula:
    """`w` has one weight per history row used."""

    order: int
    h: float
    a: float
    w: tuple[float, ...]

    def past(self, rows: Sequence[npt.NDArray[np.float64]]) -> npt.NDArray[np.float64]:
        """psi = sum_j w_j rows_j."""
        found = self.w[0] * rows[0]
        for weight, row in zip(self.w[1:], rows[1:], strict=False):
            found = found + weight * row
        return found


@dataclass(frozen=True, slots=True)
class HistoryRow:
    """An accepted state and the ledger's running integrals there (`ledger.Ledger`), at `s`, the
    time since the last restart (`RunState.t_r`): a step can be shorter than one ulp of the global
    time, so every length and age is formed from `s` (TX-design 2.1). `order` is that
    of the step that ends here, 0 for an initial or re-initialised state. `own`: the balance rows'
    own values X of the differential columns, in the map's order; only psi reads them
    (`docs/design/TX-design.md` section 3)."""

    s: float
    order: int
    x: npt.NDArray[np.float64]
    own: npt.NDArray[np.float64]
    q: npt.NDArray[np.float64]


@dataclass(frozen=True, slots=True)
class TrajectoryRow:
    """What a run hands out of an accepted state: the global time `t` beside `s`."""

    t: float
    s: float
    order: int
    x: npt.NDArray[np.float64]
    q: npt.NDArray[np.float64]

    @classmethod
    def of(cls, t: float, row: HistoryRow) -> TrajectoryRow:
        return cls(t, row.s, row.order, row.x, row.q)


@dataclass(frozen=True, slots=True)
class Integrator:
    """`formula(h, ages)`: the formula of a step of length h over rows of those ages (the newest is
    of age 0); it is given at most `order` rows, fewer after a restart."""

    id: str
    version: str
    order: int
    formula: Callable[[float, Sequence[float]], StepFormula]


BDF_FIXED1: Final = Integrator(
    "bdf.fixed1", "1", 1, lambda h, ages: StepFormula(1, h, 1.0 / h, (-1.0 / h,))
)
