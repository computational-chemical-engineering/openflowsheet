"""The balance ledger of a run in time (ADR 0066 D15, Amendment 1 A-8).

Each conserved holdup column has two running integrals: `net_inflow`, the signed sum of what the
connections of its volume carry (of `m h` for the energy), and `sources`, the rest of its row. Each
obeys the same recurrence as the column: with f its part of the row at the new state,
`q_new = (f - psi^q) / a`, psi^q the step formula's own combination of q's past values. The holdup
is taken from its own row by the corrector, so the change of the column and the sum of the two
integrals agree to rounding at every order and at every corrector tolerance. Booking `h f` is
right at order 1 only.

So the closure is an identity and tests no balance: it sees neither an outlet booked as an inlet nor
one left out. `sources` does. In a unit without reactions or transfers only the connections change
an amount (`Balance.closed`), and its sources are 0 up to rounding, `_CLOSED` of the throughput:
`Ledger.unexplained` names a column where they are not, and the run ends there.

A rate state (a controller's integral) is not conserved and has no entry.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.dynamic.formula import HistoryRow, StepFormula, TrajectoryRow

__all__ = ["LEDGER_FORMAT", "Balance", "ConnectionTerm", "Ledger"]

LEDGER_FORMAT: Final = "openflowsheet-balance-ledger-v1"
#: The limit of a closure (design note F7-refresh, work order 6a), over the throughput.
_CLOSED: Final = 1e-12


@dataclass(frozen=True, slots=True)
class ConnectionTerm:
    """What one connection adds to a balance: `sign` times the sum of `weights` times `amounts`
    (variable ids), times the variable `factor` when there is one (the energy: m h)."""

    sign: int
    amounts: tuple[str, ...]
    weights: tuple[float, ...]
    factor: str | None = None


@dataclass(frozen=True, slots=True)
class Balance:
    """A conserved holdup column, its row, its kind (`DifferentialPair.holdup_kind`) and the terms
    of its volume's connections. `closed`: nothing but those connections changes the column.
    `sources(x)`: the rest of the row one by one, where one net number would hide what passes (a
    radical that is made and consumed); they serve `Ledger.throughput` only."""

    column: str
    row: str
    kind: str
    terms: tuple[ConnectionTerm, ...]
    closed: bool = False
    sources: Callable[[npt.NDArray[np.float64]], Sequence[float]] | None = None


class Ledger:
    """The balances of a run over the columns `variable_ids`; `rows` is the order the rates come in
    (the differential map's). `sizes`, one per variable: a closure is judged against no less than
    the usual size of its column (`usual_sizes` of the corrector's settings)."""

    def __init__(
        self,
        balances: Sequence[Balance],
        variable_ids: Sequence[str],
        rows: Sequence[str],
        sizes: npt.NDArray[np.float64] | None = None,
    ) -> None:
        self.balances = tuple(balances)
        self._at = {name: at for at, name in enumerate(variable_ids)}
        self._rates = [list(rows).index(balance.row) for balance in self.balances]
        #: The number of columns of a state, and the balances' own.
        self.width = len(variable_ids)
        self.columns = [self._at[balance.column] for balance in self.balances]
        self._floor = np.zeros(len(self.balances)) if sizes is None else sizes[self.columns]
        #: The sum of |f| h over the accepted steps: what a closure is small against.
        self.throughput = np.zeros(len(self.balances))

    def zero(self) -> npt.NDArray[np.float64]:
        return np.zeros((2, len(self.balances)))

    def contents(self, x: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
        """The balances' columns at `x`."""
        return x[self.columns]

    def _carried(self, x: npt.NDArray[np.float64]) -> list[list[float]]:
        at = self._at

        def term(t: ConnectionTerm) -> float:
            total = sum(w * float(x[at[v]]) for w, v in zip(t.weights, t.amounts, strict=True))
            return t.sign * total * (1.0 if t.factor is None else float(x[at[t.factor]]))

        return [[term(t) for t in balance.terms] for balance in self.balances]

    def rates(
        self, x: npt.NDArray[np.float64], rates: npt.NDArray[np.float64]
    ) -> npt.NDArray[np.float64]:
        """The two parts of every balance row at `x`, where the rows are `rates`."""
        net = np.array([sum(terms) for terms in self._carried(x)], dtype=np.float64)
        return np.array([net, rates[self._rates] - net], dtype=np.float64)

    def booked(
        self,
        formula: StepFormula,
        history: Sequence[HistoryRow],
        x: npt.NDArray[np.float64],
        rates: npt.NDArray[np.float64],
    ) -> npt.NDArray[np.float64]:
        """The two integrals of every balance at the end `x` of a step over `history`."""
        parts = self.rates(x, rates)
        past = formula.past([row.q for row in history])
        return np.asarray((parts - past) / formula.a, dtype=np.float64)

    def passed(self, h: float, x: npt.NDArray[np.float64], rates: npt.NDArray[np.float64]) -> None:
        """Adds an accepted step to `throughput`."""
        for k, terms in enumerate(self._carried(x)):
            declared = self.balances[k].sources
            rest = [float(rates[self._rates[k]]) - sum(terms)] if declared is None else declared(x)
            self.throughput[k] += h * (sum(map(abs, terms)) + sum(map(abs, rest)))

    def unexplained(self, q: npt.NDArray[np.float64]) -> str | None:
        """The first closed balance whose sources, of the integrals `q`, are not 0."""
        for k, balance in enumerate(self.balances):
            if balance.closed and abs(q[1, k]) > _CLOSED * self.throughput[k]:
                return balance.column
        return None

    def closures(self, start: npt.NDArray[np.float64], end: HistoryRow) -> npt.NDArray[np.float64]:
        """|closure| of every balance from the state `start` of the run to `end`, over what is held
        at both and what passed, which is not taken below the floor: rounding over rounding says
        nothing (`docs/design/TX-design.md` section 3, "Gross" and "Floor of gross")."""
        before, after = start[self.columns], end.x[self.columns]
        gross = np.maximum(np.abs(before) + np.abs(after) + self.throughput, self._floor)
        missed = np.abs((after - before) - end.q.sum(axis=0))
        return np.asarray(missed / np.where(gross > 0.0, gross, 1.0), dtype=np.float64)

    def document(
        self,
        start: TrajectoryRow,
        end: TrajectoryRow,
        worst: npt.NDArray[np.float64] | None = None,
    ) -> dict[str, Any]:
        """The ledger from `start` to `end` (`schemas/balance-ledger.schema.json`). `worst`: the
        largest `closures` at any accepted step, of a run whose columns have a usual size."""
        entries = [self._entry(k, start, end) for k in range(len(self.balances))]
        if worst is not None:
            for k, entry in enumerate(entries):
                gross = abs(entry["start"]) + abs(entry["end"]) + entry["throughput"]
                entry["closure_worst"] = float(worst[k])
                entry["floored"] = bool(gross < self._floor[k])
        return {
            "ledger_format": LEDGER_FORMAT,
            "t0": start.t,
            "t_end": end.t,
            "balances": entries,
        }

    def _entry(self, k: int, start: TrajectoryRow, end: TrajectoryRow) -> dict[str, Any]:
        balance = self.balances[k]
        before, after = (float(row.x[self._at[balance.column]]) for row in (start, end))
        net, sources = (float(end.q[i, k] - start.q[i, k]) for i in (0, 1))
        return {
            "column": balance.column,
            "row": balance.row,
            "holdup_kind": balance.kind,
            "start": before,
            "end": after,
            "net_inflow": net,
            "sources": sources,
            "closure": (after - before) - (net + sources),
            "throughput": float(self.throughput[k]),
        }
