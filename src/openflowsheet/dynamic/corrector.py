"""The corrector of one step of `bdf.fixed1`: Newton on the step operator at the held opening
(design note F7-refresh 3.6; ADR 0066 Amendment 1, A-8; `docs/derivations/F7-absent.md` section 3).
That of `bdf.variable`, `row_corrector.py`, shares the bounds.

Every iteration has a fresh Jacobian and one factorization under ADR 0004. It ends when a full
update is at most `tolerance (1 + max|x/s|)` in scaled columns, or no longer falls at a scaled
residual of at most `residual`. Then each differential column is taken from its own row,
`x_c = (F_r(x) - psi_r) / a`, which makes the ledger close at any tolerance.

**Bounds.** An update that would take a bounded column past its bound is shortened to land there; a
column on its bound whose direction points out stays, and the rest moves. The next iteration can
leave the bound. What the step then accepts:

- a column at its bound whose step row is not exactly 0.0 is not solved, whatever the tolerance says
  (rule 4): one more iteration, or, if the direction points out, the refusal `below_bound` (rules 1
  and 2). Nothing is clipped;
- an amount below the smallest normal double is read as +0.0 (rule 6). It is accepted there, with
  its column in `Solved.underflow`, only if the amount lost is below 1e3 times that number (Q-AB-3).

The rates and the ledger are those of the state with the exact zeros passed on (`zero_passing`).
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Final, Literal

import numpy as np
import scipy.sparse as sp

from openflowsheet.compile.spec import DomainError
from openflowsheet.dynamic.operators import step_operator
from openflowsheet.dynamic.zero_passing import zeros_passed
from openflowsheet.material.model import SetChangedError
from openflowsheet.numerics.linear import LinearSolveFailedError, solve_linear
from openflowsheet.numerics.released_set import released_set as _released
from openflowsheet.phase.types import FlashError

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.compiled import DifferentialPair
    from openflowsheet.phase.compiled_problem import CompiledProblem

__all__ = [
    "Corrector",
    "CorrectorSettings",
    "Solved",
    "StepRefusedError",
    "newton_step",
    "still_columns",
]

type Refusal = Literal[
    "domain",
    "below_bound",
    "not_converged",
    "singular",
    "balance_row_not_closed",
    "step_too_short",  # no solve was made (`Trials.shortest`)
]

SMALLEST: Final = sys.float_info.min
#: Q-AB-3: the largest amount that may be lost to `amount_underflow`, over `SMALLEST`.
_LOST: Final = 1e3
#: A flow below this part of `SMALLEST` is a remainder of rounding.
_NO_FLOW: Final = 1e-12


@dataclass(frozen=True, slots=True)
class CorrectorSettings:
    tolerance: float = 1e-13
    residual: float = 1e-12
    iterations: int = 10

    @property
    def event_noise(self) -> float:
        """The number behind the band of an event that reads algebraic columns: what a state is
        known to, in scales."""
        return self.tolerance

    @property
    def usual_sizes(self) -> None:
        """None are known: a closure is judged against what was held and passed alone."""
        return None


class StepRefusedError(Exception):
    """No accepted solution at this step length. `removed` are the labels of the slots that the
    evaluation found gone (`SetChangedError`). The message of `balance_row_not_closed` is the
    row."""

    def __init__(self, reason: Refusal, message: str = "", removed: Sequence[str] = ()) -> None:
        super().__init__(f"{reason}: {message}" if message else reason)
        self.reason: Refusal = reason
        self.message = message
        self.removed = tuple(removed)


@dataclass(frozen=True, slots=True)
class Solved:
    """`rates` are F_r at the solution and `own` the rows' own values of the differential columns,
    (F_r - psi_r) / a, both in the differential map's order. `held_back`: the algebraic
    columns that stay on their bound while their row asks for less, with how much, scaled. Their
    rows do not hold: such a state shows that an event is past, and is never accepted."""

    x: npt.NDArray[np.float64]
    rates: npt.NDArray[np.float64]
    own: npt.NDArray[np.float64]
    iterations: int
    underflow: tuple[str, ...]
    held_back: tuple[tuple[str, float], ...] = ()
    #: The balance row that is open because of `held_back` (`signed_flow`).
    unclosed: str | None = None


class Corrector:
    def __init__(
        self,
        problem: CompiledProblem,
        pairs: Sequence[DifferentialPair],
        settings: CorrectorSettings,
    ) -> None:
        self.problem, self.pairs, self.settings = problem, tuple(pairs), settings
        names = problem.variable_ids
        position = {name: at for at, name in enumerate(names)}
        self.columns = np.array([position[pair.column] for pair in self.pairs], dtype=np.int64)
        bounds: Mapping[str, float] = problem.lower_bounds
        self._lower = np.array([bounds.get(name, -np.inf) for name in names], dtype=np.float64)
        self._amounts = self._lower == 0.0
        self._floor = np.full(len(names), _NO_FLOW * SMALLEST)
        self._floor[self.columns] = SMALLEST
        kinds = getattr(getattr(problem, "topology", None), "kinds", {})
        self._pressures = np.array([kinds.get(name) == "pressure" for name in names], dtype=bool)
        #: The last iterate evaluated (`_removed`).
        self._reached = self._lower

    def solve(
        self,
        a: float,
        psi: npt.NDArray[np.float64],
        guess: npt.NDArray[np.float64],
        old: npt.NDArray[np.float64],
    ) -> Solved:
        """The step's state from `guess`; `old` is the last accepted one. Raises
        `StepRefusedError`."""
        self._reached = guess
        try:
            return self._solve(a, psi, guess, old)
        except (DomainError, FlashError) as error:
            raise StepRefusedError("domain", str(error), self._removed()) from error
        except LinearSolveFailedError as error:
            raise StepRefusedError("singular", str(error)) from error

    def _removed(self) -> tuple[str, ...]:
        """The slots that are gone where the evaluation refused: the backend gives a refusal as
        text only, so the points are asked again."""
        problem = self.problem
        for coordinate, subject in problem.coordinates:
            if coordinate != "phase_set":
                continue
            try:
                problem.model.evaluate(subject, problem.point_inputs(subject, self._reached))
            except SetChangedError as error:
                return tuple(name for name, _ in error.removed)
            except (DomainError, FlashError):
                return ()
        return ()

    def _solve(
        self,
        a: float,
        psi: npt.NDArray[np.float64],
        guess: npt.NDArray[np.float64],
        old: npt.NDArray[np.float64],
    ) -> Solved:
        by_row = {pair.row: float(v) for pair, v in zip(self.pairs, psi, strict=True)}
        operator = step_operator(self.problem, self.pairs, a, by_row)
        scaling = self.problem.scaling
        columns = np.array([scaling.column[v] for v in self.problem.variable_ids])
        rows = np.array([scaling.row[r] for r in self.problem.row_ids])
        x, last = self._flushed(np.maximum(guess, self._lower)), np.inf
        for iteration in range(1, self.settings.iterations + 1):
            self._reached = x
            residual, step = newton_step(operator, x, rows, columns, self._lower)
            x, blocked, whole = self._moved(x, step * columns)
            if np.any(x[self._pressures] <= 0.0):  # an owned pressure has no bound (F7-WO5-C)
                raise StepRefusedError("domain", "a pressure is not positive")
            size = float(np.max(np.abs(np.where(blocked, 0.0, step))))
            small = size <= self.settings.tolerance * (1.0 + float(np.max(np.abs(x / columns))))
            floor = float(np.max(np.abs(residual))) <= self.settings.residual and size >= last
            last = size
            if whole and (small or floor):
                self._reached = x = zeros_passed(self.problem, x)
                rates = self._rates(x)
                if self._closed(x, rates - psi, blocked, old):
                    own = np.asarray((rates - psi) / a, dtype=np.float64)
                    found = self._accepted(x, rates, own, iteration, old)
                    return replace(found, held_back=self._held_back(blocked, step))
        raise StepRefusedError("not_converged", f"the last scaled update is {last:.3g}")

    def _held_back(
        self, blocked: npt.NDArray[np.bool_], step: npt.NDArray[np.float64]
    ) -> tuple[tuple[str, float], ...]:
        kept = {pair.column for pair in self.pairs}
        names = enumerate(self.problem.variable_ids)
        return tuple((n, -float(step[k])) for k, n in names if blocked[k] and n not in kept)

    def _rates(self, x: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
        found = dict(zip(self.problem.row_ids, self.problem.residual(x), strict=True))
        return np.array([found[pair.row] for pair in self.pairs], dtype=np.float64)

    def _flushed(self, x: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
        """`x` with every held amount below the smallest normal double at +0.0, and every flow that
        is only what rounding leaves of one. A flow is not judged as an amount: that of a trace is
        smaller than what is held by the residence time, and at +0.0 the trace would stay."""
        return np.where(self._amounts & (np.abs(x) < self._floor), 0.0, x)

    def _moved(
        self, x: npt.NDArray[np.float64], step: npt.NDArray[np.float64]
    ) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.bool_], bool]:
        """The next iterate, the columns held on their bound, and whether the step was whole."""
        blocked = (x <= self._lower) & (step < 0.0)
        step = np.where(blocked, 0.0, step)
        crossing = x + step < self._lower
        if not np.any(crossing):
            return self._flushed(x + step), blocked, True
        ratios = (self._lower[crossing] - x[crossing]) / step[crossing]
        part = min(1.0, float(np.min(ratios)))
        landed = np.flatnonzero(crossing)[ratios <= part]
        moved = np.maximum(x + part * step, self._lower)
        moved[landed] = self._lower[landed]
        return self._flushed(moved), blocked, part == 1.0

    def _closed(
        self,
        x: npt.NDArray[np.float64],
        rows: npt.NDArray[np.float64],
        blocked: npt.NDArray[np.bool_],
        old: npt.NDArray[np.float64],
    ) -> bool:
        """Rule 4 for the differential columns at their bound; raises where the bound holds them."""
        at = x[self.columns] <= self._lower[self.columns]
        open_ = at & (rows != 0.0) & ~self._lost(x, old)
        if np.any(open_ & blocked[self.columns]):
            named = [self.pairs[k].column for k in np.flatnonzero(open_ & blocked[self.columns])]
            raise StepRefusedError("below_bound", ", ".join(named))
        return not np.any(open_)

    def _lost(
        self, x: npt.NDArray[np.float64], old: npt.NDArray[np.float64]
    ) -> npt.NDArray[np.bool_]:
        """The differential amounts that are 0 now and were below the smallest that may be lost."""
        before = old[self.columns]
        small = (before > 0.0) & (before < _LOST * SMALLEST)
        lost: npt.NDArray[np.bool_] = self._amounts[self.columns] & (x[self.columns] == 0.0) & small
        return lost

    def _accepted(
        self,
        x: npt.NDArray[np.float64],
        rates: npt.NDArray[np.float64],
        own: npt.NDArray[np.float64],
        iterations: int,
        old: npt.NDArray[np.float64],
    ) -> Solved:
        lost = self._lost(x, old)
        found = x.copy()
        found[self.columns] = np.where(lost, 0.0, own) + 0.0
        if np.any(found < self._lower):
            named = [self.problem.variable_ids[k] for k in np.flatnonzero(found < self._lower)]
            raise StepRefusedError("below_bound", ", ".join(named))
        held = found[self.columns]
        if np.any(self._amounts[self.columns] & (held > 0.0) & (held < SMALLEST)):
            raise StepRefusedError("not_converged", "an amount below the smallest normal double")
        names = tuple(self.pairs[k].column for k in np.flatnonzero(lost))
        return Solved(found, rates, held, iterations, names)


def newton_step(
    operator: CompiledProblem,
    x: npt.NDArray[np.float64],
    rows: npt.NDArray[np.float64],
    columns: npt.NDArray[np.float64],
    lower: npt.NDArray[np.float64],
) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]]:
    """The residual at `x` and Newton's step from it, both scaled; `still_columns` take no step."""
    residual = np.array(operator.residual(x)) / rows
    jacobian = sp.csc_matrix(operator.jacobian(x))
    matrix = sp.csc_matrix(sp.diags(1.0 / rows) @ jacobian @ sp.diags(columns))
    step, _ = solve_linear(matrix, -residual)
    if not np.all(np.isfinite(step)):
        raise StepRefusedError("not_converged", "the update is not finite")
    return residual, np.where(still_columns(matrix, residual, x, lower), 0.0, step)


def still_columns(
    matrix: sp.csc_matrix,
    residual: npt.NDArray[np.float64],
    x: npt.NDArray[np.float64],
    lower: npt.NDArray[np.float64],
) -> npt.NDArray[np.bool_]:
    """The columns whose exact step from `x` is 0: those of `_fixed`, and K03 section 5.3's released
    set `Z*` of those on their bound `lower`, as the amount and the outlet flow of a component that
    is absent. There the factorization's rounding, 1e-24 mol, is a flow out of nothing, and the step
    would end `below_bound` (F7-absent, rule 4). Both hold for a matrix kept from another iterate:
    the step solves the same linear system."""
    found = _fixed(matrix, residual)
    found[list(_released(x, x, lower, list(residual), matrix))] = True
    return found


def _fixed(matrix: sp.csc_matrix, residual: npt.NDArray[np.float64]) -> npt.NDArray[np.bool_]:
    """The columns whose exact step is 0: a row that holds exactly and has one entry fixes its
    column (K03 section 5.3 (e)). The factorization's rounding there is not small for a trace: a
    feed amount given as 0 would carry 1e-31 mol/s, more than what is left of a washed-out
    component."""
    entries = matrix.tocoo()
    present = entries.data != 0.0
    row, column = entries.row[present], entries.col[present]
    closed = (np.bincount(row, minlength=matrix.shape[0]) == 1) & (residual == 0.0)
    fixed = np.zeros(matrix.shape[1], dtype=np.bool_)
    fixed[column[closed[row]]] = True
    return fixed
