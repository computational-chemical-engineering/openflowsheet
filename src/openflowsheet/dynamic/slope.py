"""The start of `bdf.variable` after a restart: the slope of every column at the restart and the row
that carries it (`docs/design/TX-design.md` 2.5).

The slope row is the second row of the history, one first step before the restart. The predictor
reads it at order 1 and the formula from order 2 on. It keeps the ledger's invariant (x - q is the
same in both rows), so it does not touch the closure.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np
import scipy.sparse as sp

from openflowsheet.compile.spec import DomainError
from openflowsheet.dynamic.formula import HistoryRow
from openflowsheet.dynamic.operators import held_operator
from openflowsheet.numerics.linear import LinearSolveFailedError, solve_linear
from openflowsheet.phase.types import FlashError

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.compiled import DifferentialPair
    from openflowsheet.dynamic.ledger import Ledger
    from openflowsheet.phase.compiled_problem import CompiledProblem

__all__ = ["Slope", "rates_at", "slope_at"]


@dataclass(frozen=True, slots=True)
class Slope:
    """The time derivatives of the state, of the differential columns and of the ledger's two
    integrals."""

    x: npt.NDArray[np.float64]
    own: npt.NDArray[np.float64]
    q: npt.NDArray[np.float64]

    def row(self, first: HistoryRow, h: float) -> HistoryRow:
        """The row a length `h` before `first`, which is the state at the restart."""
        return HistoryRow(
            first.s - h, 0, first.x - h * self.x, first.own - h * self.own, first.q - h * self.q
        )


def rates_at(
    problem: CompiledProblem, pairs: Sequence[DifferentialPair], x: npt.NDArray[np.float64]
) -> npt.NDArray[np.float64] | None:
    """The balance rows' rates at the state `x`; `None` where the rows do not evaluate."""
    try:
        found = dict(zip(problem.row_ids, problem.residual(x), strict=True))
    except (DomainError, FlashError):
        return None
    return np.array([found[pair.row] for pair in pairs], dtype=np.float64)


def slope_at(
    problem: CompiledProblem,
    pairs: Sequence[DifferentialPair],
    ledger: Ledger,
    x: npt.NDArray[np.float64],
    rates: npt.NDArray[np.float64],
) -> Slope:
    """The slope at the state `x`, where the balance rows have the `rates`."""
    columns = [problem.variable_ids.index(pair.column) for pair in pairs]
    slope = _algebraic(problem, pairs, x, rates)
    slope[columns] = rates
    return Slope(slope, rates, ledger.rates(x, rates))


def _algebraic(
    problem: CompiledProblem,
    pairs: Sequence[DifferentialPair],
    x: npt.NDArray[np.float64],
    rates: npt.NDArray[np.float64],
) -> npt.NDArray[np.float64]:
    """The slope of the algebraic columns that keeps their rows at zero; 0 where the solve is
    refused. It serves the predictor only, so an input's own rate is left out."""
    variables = problem.variable_ids
    at = {pair.column: float(x[variables.index(pair.column)]) for pair in pairs}
    held = held_operator(problem, pairs, at)
    rows = np.array([held.scaling.row[name] for name in held.row_ids])
    columns = np.array([held.scaling.column[name] for name in variables])
    asked = np.zeros(len(rows))
    asked[[held.row_ids.index(pair.row) for pair in pairs]] = rates
    try:
        matrix = sp.diags(1.0 / rows) @ sp.csc_matrix(held.jacobian(x)) @ sp.diags(columns)
        solved, _ = solve_linear(sp.csc_matrix(matrix), asked / rows)
    except (DomainError, FlashError, LinearSolveFailedError):
        return np.zeros(len(columns))
    found = np.asarray(solved * columns, dtype=np.float64)
    return found if np.all(np.isfinite(found)) else np.zeros(len(columns))
