"""The corrector of `bdf.variable` (`docs/design/TX-design.md` 2.3 and section 3; ADR 0083 D3).

Newton with one Jacobian and one factorization per attempt. After 4 iterations without an end there
is one new Jacobian at the present iterate and 4 more; no matrix outlives the attempt.

**Two values.** The state x_c of a differential column is the last iterate and nothing changes it
afterwards. Beside it the balance row r has its own value `X_c = (F_r(x) - psi_r) / a`, which only
the next steps' psi reads. A step is accepted only when both agree in every differential row:

    |rho_r| / a <= row_test (|x_c| + (|psi_r| + G_r) / a),   rho_r = F_r(x) - a x_c - psi_r

with G_r the sum of |dF_r/dx_j x_j|. So the ledger closes to that difference of the present step,
and a holdup that is small against what passes through it keeps the solver's value; its X_c may be
far off, even negative.

**Once more.** The updates stop below a tenth of the weights, and what is left then is whatever the
last one happened to gain. Where a declared event reads an algebraic column that can be more than
the event's band (2.6, "Band"), so there a settled state gets one more update with the matrix it
has, and is judged again. The state after it is the solution: it is stored, booked and read.

**The algebraic rows.** A settled state in which one is over its own tolerance, that of a held
solve, gets a further update too: the weights grow with rtol and that tolerance does not. An update
that does not halve the excess asks for the other matrix of the attempt; where that one does not
halve it either, what is left is rounding, and the state is taken as it is.

The bounds are those of `Corrector`, as are the exact zeros that the solution passes on; its rule 4
comes before the row test. An amount lost to
`amount_underflow` is +0.0 in both values.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Final

import numpy as np
import scipy.sparse as sp

from openflowsheet.compile.spec import DomainError
from openflowsheet.dynamic.corrector import (
    Corrector,
    CorrectorSettings,
    Solved,
    StepRefusedError,
    still_columns,
)
from openflowsheet.dynamic.zero_passing import zeros_passed
from openflowsheet.numerics.linear import KeptFactorization, solve_linear_kept
from openflowsheet.phase.types import FlashError

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.compiled import DifferentialPair
    from openflowsheet.dynamic.weights import WeightedNorm
    from openflowsheet.orchestrator.dynamic_policy import CorrectorNumbers
    from openflowsheet.phase.compiled_problem import CompiledProblem

__all__ = ["RowCorrector", "RowCorrectorSettings", "corrector_for", "settled"]

#: An update that leaves more than this part of an open algebraic row does not close it.
_GAIN: Final = 0.5


@dataclass(frozen=True, slots=True)
class RowCorrectorSettings:
    """`numbers` are the policy's. `event_noise`: the number behind the band of an event that reads
    algebraic columns, the policy's at the norm's rtol."""

    norm: WeightedNorm
    numbers: CorrectorNumbers
    event_noise: float

    @property
    def usual_sizes(self) -> npt.NDArray[np.float64]:
        """s_q = atol_q / rtol: below it the weights are no longer relative (TX-design 2.2)."""
        return np.asarray(self.norm.atol / self.norm.rtol, dtype=np.float64)


def settled(size: float, last: float | None, numbers: CorrectorNumbers) -> bool:
    """Whether an update of norm `size` after one of norm `last` is the last one."""
    if last is None:
        return size <= numbers.first
    rate = size / last if last > 0.0 else math.inf
    left = rate / (1.0 - rate) if rate < 0.5 else 1.0  # noqa: PLR2004 - 1 from there on
    return size * left <= numbers.limit


@dataclass(frozen=True, slots=True)
class _Point:
    """An iterate: F there, and the defects rho of the differential rows."""

    x: npt.NDArray[np.float64]
    residual: npt.NDArray[np.float64]
    rates: npt.NDArray[np.float64]
    defects: npt.NDArray[np.float64]


@dataclass(frozen=True, slots=True)
class _Update:
    """Newton's update, scaled; the columns held on their bound; whether it was made whole; its
    weighted norm."""

    scaled: npt.NDArray[np.float64]
    blocked: npt.NDArray[np.bool_]
    whole: bool
    size: float


@dataclass(slots=True)
class _AlgebraicRows:
    """The algebraic rows at the settled states of an attempt. `tolerance` is infinite in the rows
    of the differential map; `last` is said of the attempt's last matrix. `worst` is the largest row
    over its tolerance at the settled state before, and `stalled` that a matrix which is not the
    last one takes it no further."""

    tolerance: npt.NDArray[np.float64]
    last: bool = False
    worst: float = math.inf
    stalled: bool = False

    def open(self, residual: npt.NDArray[np.float64]) -> bool:
        """Whether a row is open that a further update may close."""
        worst = float(np.max(np.abs(residual) / self.tolerance))
        if worst <= 1.0:
            return False
        gained, self.worst = worst <= _GAIN * self.worst, worst
        self.stalled = not (gained or self.last)
        return gained or self.stalled


@dataclass(frozen=True, slots=True)
class _Step:
    """What an attempt solves: `x'_c = a x_c + psi`, `places` the rows of the differential map, and
    the other rows."""

    a: float
    psi: npt.NDArray[np.float64]
    places: npt.NDArray[np.int64]
    old: npt.NDArray[np.float64]
    weights: npt.NDArray[np.float64]
    algebraic: _AlgebraicRows


class _Newton:
    """The attempt's matrix at `x`, scaled and factorized at the first use."""

    def __init__(
        self,
        corrector: RowCorrector,
        step: _Step,
        x: npt.NDArray[np.float64],
        lower: npt.NDArray[np.float64],
    ) -> None:
        problem, scaling = corrector.problem, corrector.problem.scaling
        declared = sp.csr_matrix(problem.jacobian(x))
        ones = np.ones(len(step.places))
        selected = sp.csr_matrix((ones, (step.places, corrector.columns)), shape=declared.shape)
        self._rows = np.array([scaling.row[r] for r in problem.row_ids])
        self.columns = np.array([scaling.column[v] for v in problem.variable_ids])
        shifted = declared - step.a * selected
        self._matrix = sp.csc_matrix(sp.diags(1.0 / self._rows) @ shifted @ sp.diags(self.columns))
        self._kept: KeptFactorization | None = None
        self._lower = lower
        #: |dF_r/dx_j| of the differential rows.
        self._sizes = abs(declared[step.places])

    def update(
        self, x: npt.NDArray[np.float64], residual: npt.NDArray[np.float64]
    ) -> npt.NDArray[np.float64]:
        """Newton's update of the iterate `x`, where F and the defects are `residual`."""
        scaled = residual / self._rows
        if self._kept is None:
            step, _, self._kept = solve_linear_kept(self._matrix, -scaled)
        else:
            step, _ = self._kept.solve(-scaled)
        if not np.all(np.isfinite(step)):
            raise StepRefusedError("not_converged", "the update is not finite")
        still = still_columns(self._matrix, scaled, x, self._lower)
        found = np.where(still, 0.0, step) * self.columns
        return np.asarray(found, dtype=np.float64)

    def gross(self, x: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
        """G_r = sum_j |dF_r/dx_j x_j|."""
        return np.asarray(self._sizes @ np.abs(x), dtype=np.float64)


class RowCorrector(Corrector):
    def __init__(
        self,
        problem: CompiledProblem,
        pairs: Sequence[DifferentialPair],
        settings: RowCorrectorSettings,
        once_more: bool = False,
    ) -> None:
        """`once_more`: every settled state gets a further update."""
        super().__init__(problem, pairs, CorrectorSettings())
        self._norm, self._numbers = settings.norm, settings.numbers
        self._once_more = once_more

    def _solve(
        self,
        a: float,
        psi: npt.NDArray[np.float64],
        guess: npt.NDArray[np.float64],
        old: npt.NDArray[np.float64],
    ) -> Solved:
        row = {name: at for at, name in enumerate(self.problem.row_ids)}
        places = np.array([row[pair.row] for pair in self.pairs], dtype=np.int64)
        given = self.problem.row_tolerance
        tolerance = np.array([given[name] for name in self.problem.row_ids], dtype=np.float64)
        tolerance[places] = math.inf
        step = _Step(a, psi, places, old, self._norm.weights(old), _AlgebraicRows(tolerance))
        point = self._point(step, self._flushed(np.maximum(guess, self._lower)))
        made, open_row = 0, None
        for left in reversed(range(self._numbers.jacobians)):
            step.algebraic.last, step.algebraic.stalled = left == 0, False
            newton = _Newton(self, step, point.x, self._lower)
            found, point, open_row, count = self._iterated(step, newton, point)
            made += count
            if found is not None:
                return replace(found, iterations=made)
        if open_row is not None:
            raise StepRefusedError("balance_row_not_closed", open_row)
        raise StepRefusedError("not_converged", f"after {made} updates")

    def _iterated(
        self, step: _Step, newton: _Newton, point: _Point
    ) -> tuple[Solved | None, _Point, str | None, int]:
        """The updates with one matrix: the solution if there is one, the last iterate, the row if
        only the row test failed there, and the number of updates."""
        last: float | None = None
        open_row, count = None, 0
        while count < self._numbers.iterations:
            count, open_row = count + 1, None
            point, update = self._updated(step, newton, point)
            if not update.whole:  # what a bound cut short is not the last update, and has no rate
                last = None
                continue
            if settled(update.size, last, self._numbers):
                found, open_row = self._judged(step, newton, point, update)
                if found is not None:
                    return self._taken(step, newton, point, found, count)
                if step.algebraic.stalled:
                    break
            elif last is not None and update.size > self._numbers.diverging * last:
                break
            last = update.size
        return None, point, open_row, count

    def _taken(
        self, step: _Step, newton: _Newton, point: _Point, found: Solved, count: int
    ) -> tuple[Solved, _Point, None, int]:
        """What `_iterated` gives with the solution `found` at `point`."""
        if self._once_more:
            return *self._further(step, newton, point, found), None, count + 1
        return found, point, None, count

    def _further(
        self, step: _Step, newton: _Newton, point: _Point, found: Solved
    ) -> tuple[Solved, _Point]:
        """The solution one update after `found`, the solution at `point`; `found` itself where that
        update is cut short, refused or does not pass."""
        try:
            further, update = self._updated(step, newton, point)
            again = self._judged(step, newton, further, update)[0] if update.whole else None
        except (StepRefusedError, DomainError, FlashError):
            again = None
        if again is not None:
            return again, further
        self._reached = point.x
        return found, point

    def _updated(self, step: _Step, newton: _Newton, point: _Point) -> tuple[_Point, _Update]:
        wanted = newton.update(point.x, point.residual)
        x, blocked, whole = self._moved(point.x, wanted)
        if np.any(x[self._pressures] <= 0.0):
            raise StepRefusedError("domain", "a pressure is not positive")
        size = self._norm.size(np.where(blocked, 0.0, wanted), step.weights)
        return self._point(step, x), _Update(wanted / newton.columns, blocked, whole, size)

    def _judged(
        self, step: _Step, newton: _Newton, point: _Point, update: _Update
    ) -> tuple[Solved | None, str | None]:
        """`point`, where the updates have settled, as the solution with its exact zeros passed on
        (`zero_passing`), or the balance row that is open; neither where an algebraic one is. A
        column held on its bound has a row that no update closes: the search reads that."""
        x = zeros_passed(self.problem, point.x)
        if x is not point.x:
            point = self._point(step, x)
        if not self._closed(point.x, point.defects, update.blocked, step.old):
            return None, None
        lost = self._lost(point.x, step.old)
        open_row = self._open_row(step, newton, point, lost)
        if open_row is not None:
            return None, open_row
        held_back = self._held_back(update.blocked, update.scaled)
        if not held_back and step.algebraic.open(point.residual):
            return None, None
        own = np.where(lost, 0.0, (point.rates - step.psi) / step.a) + 0.0
        names = tuple(self.pairs[k].column for k in np.flatnonzero(lost))
        return Solved(point.x, point.rates, own, 0, names, held_back), None

    def _point(self, step: _Step, x: npt.NDArray[np.float64]) -> _Point:
        self._reached = x
        residual = np.array(self.problem.residual(x), dtype=np.float64)
        rates = residual[step.places]
        defects = rates - (step.a * x[self.columns] + step.psi)
        residual[step.places] = defects
        return _Point(x, residual, rates, defects)

    def _open_row(
        self, step: _Step, newton: _Newton, point: _Point, lost: npt.NDArray[np.bool_]
    ) -> str | None:
        """The row furthest over the row test, or `None`. A lost amount is not what its row asks."""
        passed = np.abs(step.psi) + newton.gross(point.x)
        allowed = step.a * np.abs(point.x[self.columns]) + passed
        over = np.where(lost, 0.0, np.abs(point.defects)) - self._numbers.row_test * allowed
        worst = int(np.argmax(over))
        return None if over[worst] <= 0.0 else self.pairs[worst].row


def corrector_for(
    problem: CompiledProblem,
    pairs: Sequence[DifferentialPair],
    settings: CorrectorSettings | RowCorrectorSettings,
    read: bool,
) -> Corrector:
    """The corrector that `settings` are of. `read`: whether a declared event reads an algebraic
    column."""
    if isinstance(settings, RowCorrectorSettings):
        return RowCorrector(problem, pairs, settings, once_more=read)
    return Corrector(problem, pairs, settings)
