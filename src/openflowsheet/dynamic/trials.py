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
    """The step of length `h` from the last accepted state to `t`."""

    h: float
    t: float
    formula: StepFormula
    solved: Solved
    watches: Mapping[Key, Watch]


@dataclass
class Trials:
    """`inputs(t)` writes the values that the time inputs have at t on their present segments;
    `read(x, t)` gives the watch functions."""

    corrector: Corrector
    integrator: Integrator
    history: Sequence[HistoryRow]
    inputs: Callable[[float], None]
    read: Callable[[Any, float], Mapping[Key, Watch]]
    order: int
    #: Where the iteration starts after an event beyond which only the new set evaluates: before
    #: the extrapolated state, which is of the set before (a component enters without a restart).
    beyond: npt.NDArray[np.float64] | None = None
    solves: int = 0
    refused: dict[float, StepRefusedError] = field(default_factory=dict)
    _found: dict[float, Trial] = field(default_factory=dict)

    def solve(self, h: float, end: float | None = None) -> Trial:
        """The trial of length `h`, which ends at `end` (default t + h). Raises
        `StepRefusedError`."""
        if h in self._found:
            return self._found[h]
        if h in self.refused:
            raise self.refused[h]
        try:
            self._found[h] = self._solved(h, self.history[0].t + h if end is None else end)
        except StepRefusedError as error:
            self.refused[h] = error
            raise
        return self._found[h]

    def tried(self, h: float) -> Trial | None:
        """`solve`, with `None` for a refused step."""
        try:
            return self.solve(h)
        except StepRefusedError:
            return None

    def before(self, last: Trial, apart: float) -> Trial | None:
        """The longest valid trial that is at least `apart` shorter than `last`."""
        shorter = [h for h in self._found if h <= last.h - apart]
        return self._found[max(shorter)] if shorter else None

    def _solved(self, h: float, t: float) -> Trial:
        self.solves += 1
        rows = self.history[: min(self.order, len(self.history))]
        newest = rows[0]
        formula = self.integrator.formula(h, [newest.t - row.t for row in rows])
        columns = self.corrector.columns
        psi = formula.past([row.x[columns] for row in rows])
        self.inputs(t)
        guesses = [newest.x]
        if self.beyond is not None:
            guesses.insert(0, self.beyond)
        elif len(self.history) > 1:
            other = self.history[1]
            slope = (newest.x - other.x) / (newest.t - other.t)
            guesses.insert(0, newest.x + h * slope)
        solved = self._corrected(formula.a, psi, guesses)
        return Trial(h, t, formula, solved, self._watched(solved.x, t))

    def _watched(self, x: npt.NDArray[np.float64], t: float) -> Mapping[Key, Watch]:
        try:
            return self.read(x, t)
        except (DomainError, FlashError) as error:
            raise StepRefusedError("domain", str(error)) from error

    def _corrected(
        self, a: float, psi: npt.NDArray[np.float64], guesses: Sequence[npt.NDArray[np.float64]]
    ) -> Solved:
        """From the extrapolated state or `beyond`, then once more from the last one."""
        old = self.history[0].x
        for guess in guesses[:-1]:
            try:
                return self.corrector.solve(a, psi, guess, old)
            except StepRefusedError:
                continue
        return self.corrector.solve(a, psi, guesses[-1], old)
