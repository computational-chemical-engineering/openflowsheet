"""One step solved at any length from the same accepted state (design note F7-refresh 3.2).

A `Trial` satisfies every row at its end, at the step's order and from its history, so the step that
ends at an event is an ordinary step. `Trials` belongs to one step: it keeps what it solved, since
two events of a step are often located at the same lengths, and it counts.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from openflowsheet.compile.spec import DomainError
from openflowsheet.dynamic.corrector import Corrector, Solved, StepRefusedError
from openflowsheet.dynamic.formula import combined
from openflowsheet.phase.types import FlashError

if TYPE_CHECKING:
    import numpy as np
    import numpy.typing as npt

    from openflowsheet.dynamic.formula import HistoryRow, Integrator, StepFormula
    from openflowsheet.dynamic.reader import Key
    from openflowsheet.dynamic.watch import Watch

__all__ = ["Trial", "Trials"]


@dataclass(frozen=True)
class Trial:
    """The step of length `h` from the last accepted state to `s` after the restart, the global
    time `t`. `formula.h` is the length between the two rows as they are stored. `predicted`: x^P,
    where the integrator has a predictor."""

    h: float
    s: float
    t: float
    formula: StepFormula
    solved: Solved
    watches: Mapping[Key, Watch]
    predicted: npt.NDArray[np.float64] | None = None


@dataclass
class Trials:
    """`time(s)` is the global time at `s`; `inputs(t)` writes the values that the time inputs have
    at t on their present segments; `read(x, t)` gives the watch functions."""

    corrector: Corrector
    integrator: Integrator
    history: Sequence[HistoryRow]
    time: Callable[[float], float]
    inputs: Callable[[float], None]
    read: Callable[[Any, float], Mapping[Key, Watch]]
    order: int
    #: Where the iteration starts after an event beyond which only the new set evaluates: before
    #: the extrapolated state, which is of the set before (a component enters without a restart).
    beyond: npt.NDArray[np.float64] | None = None
    #: Where it starts the second time; without one at the last state.
    second: npt.NDArray[np.float64] | None = None
    #: A shorter length is refused without a solve (`StepControl.too_short`).
    shortest: float = 0.0
    #: Whether a solution whose outlet's flow is below 0 (`Solved.unclosed`) is past an instant
    #: that is located in the step. `locating`: one was, and every such solution is read; else its
    #: step has no solution.
    crosses: Callable[[Solved, Mapping[Key, Watch]], bool] = lambda *_: False
    locating: bool = False
    solves: int = 0
    refused: dict[float, StepRefusedError] = field(default_factory=dict)
    _found: dict[float, Trial] = field(default_factory=dict)

    def solve(self, h: float, end: float | None = None) -> Trial:
        """The trial of length `h`, which ends at `end` (an s; default s + h). Raises
        `StepRefusedError`."""
        if h in self._found:
            return self._read(self._found[h])
        if h in self.refused:
            raise self.refused[h]
        try:
            if h < self.shortest:
                raise StepRefusedError("step_too_short")
            self._found[h] = self._solved(h, self.history[0].s + h if end is None else end)
        except StepRefusedError as error:
            self.refused[h] = error
            raise
        return self._read(self._found[h])

    def _read(self, trial: Trial) -> Trial:
        row = trial.solved.unclosed
        if row is None:
            return trial
        self.locating = self.locating or self.crosses(trial.solved, trial.watches)
        if self.locating:
            return trial
        raise StepRefusedError("balance_row_not_closed", row)

    def tried(self, h: float) -> Trial | None:
        """`solve`, with `None` for a refused step."""
        try:
            return self.solve(h)
        except StepRefusedError:
            return None

    def bracket(self, past: Callable[[Trial], bool]) -> tuple[float, float]:
        """The shortest solved length at which `past` holds, and the longest solved one below it,
        0 without one."""
        high = min(c for c, trial in self._found.items() if past(trial))
        return max((c for c in self._found if c < high), default=0.0), high

    def before(self, last: Trial, apart: float) -> Trial | None:
        """The longest valid trial that is at least `apart` shorter than `last`."""
        shorter = [h for h in self._found if h <= last.h - apart]
        return self._found[max(shorter)] if shorter else None

    @property
    def order_made(self) -> int:
        """The order of the steps, which the rows may limit."""
        return self.integrator.order_over(self.order, len(self.history))

    def _solved(self, asked: float, s: float) -> Trial:
        self.solves += 1
        rows = self.history[: self.integrator.rows_at(self.order, len(self.history))]
        newest = rows[0]
        h, t = s - newest.s, self.time(s)
        ages = [newest.s - row.s for row in rows]
        formula = self.integrator.formula(h, ages)
        psi = formula.past([row.own for row in rows])
        self.inputs(t)
        predicted, start = None, self.beyond
        if self.integrator.predictor is not None:
            predicted = combined(self.integrator.predictor(h, ages), [row.x for row in rows])
            start = predicted if start is None else start
        elif start is None and len(self.history) > 1:
            other = self.history[1]
            start = newest.x + h * ((newest.x - other.x) / (newest.s - other.s))
        last = newest.x if self.second is None else self.second
        guesses = [last] if start is None else [start, last]
        solved = self._corrected(formula.a, psi, guesses)
        return Trial(asked, s, t, formula, solved, self._watched(solved.x, t), predicted)

    def _watched(self, x: npt.NDArray[np.float64], t: float) -> Mapping[Key, Watch]:
        try:
            return self.read(x, t)
        except (DomainError, FlashError) as error:
            raise StepRefusedError("domain", str(error)) from error

    def _corrected(
        self, a: float, psi: npt.NDArray[np.float64], guesses: Sequence[npt.NDArray[np.float64]]
    ) -> Solved:
        """From the predicted state or `beyond`, then once more from `second` or the last one."""
        old = self.history[0].x
        for guess in guesses[:-1]:
            try:
                return self.corrector.solve(a, psi, guess, old)
            except StepRefusedError:
                continue
        return self.corrector.solve(a, psi, guesses[-1], old)
