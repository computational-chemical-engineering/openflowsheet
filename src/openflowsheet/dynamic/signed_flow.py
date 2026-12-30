"""The state of a step in which an outlet's flow has turned round (R-1264, R-1455).

The amount of an outlet stays at its bound 0 while its law asks for less. The other columns go to
the solution in which the flow is what the law asks for: `Solved.held_back` has that part, and the
amount less it is the flow with its sign, on both sides of 0. A balance row at the state on the
bound is then open by the flow that is held back, and `RowCorrector`'s row test refuses the state,
however well the step is solved. So a step past the reversal had no solution, and a run came to it
by quarters of steps. Here the test reads the rows of the solution with its sign; what stays open on
the bound is said in `Solved.unclosed`, for no such state is accepted.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Any

import numpy as np

from openflowsheet.dynamic.row_corrector import RowCorrector, RowCorrectorSettings, corrector_for

if TYPE_CHECKING:
    from collections.abc import Sequence

    import numpy.typing as npt

    from openflowsheet.compiled import DifferentialPair
    from openflowsheet.dynamic.corrector import Corrector, CorrectorSettings, Solved
    from openflowsheet.phase.compiled_problem import CompiledProblem

__all__ = ["SignedFlowCorrector", "signed", "step_corrector"]


class SignedFlowCorrector(RowCorrector):
    #: Of the last judgement: what the bounds hold back of the update, scaled, and the rows that
    #: are open at the state on the bound but not with the flow's sign.
    _held: npt.NDArray[np.float64]
    _unclosed: list[str]

    def _judged(self, step: Any, newton: Any, point: Any, update: Any) -> Any:
        self._held, self._unclosed = np.where(update.blocked, update.scaled, 0.0), []
        found, open_row = super()._judged(step, newton, point, update)
        if found is not None and self._unclosed:
            found = replace(found, unclosed=self._unclosed[0])
        return found, open_row

    def _open_row(self, step: Any, newton: Any, point: Any, lost: npt.NDArray[np.bool_]) -> Any:
        open_row = super()._open_row(step, newton, point, lost)
        if open_row is None or not np.any(self._held):
            return open_row
        moved = replace(point, defects=point.defects + _change(newton, self._held)[step.places])
        still_open = super()._open_row(step, newton, moved, lost)
        if still_open is None:
            self._unclosed.append(open_row)
        return still_open


def _change(newton: Any, scaled: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
    """What the update `scaled` changes in the rows, by the attempt's matrix."""
    return np.asarray((newton._matrix @ scaled) * newton._rows, dtype=np.float64)


def signed(problem: CompiledProblem, solved: Solved) -> Solved:
    """`solved` with each amount that is held on its bound at its value with its sign."""
    if not solved.held_back:
        return solved
    x = solved.x.copy()
    for name, size in solved.held_back:
        x[problem.variable_ids.index(name)] -= size * problem.scaling.column[name]
    return replace(solved, x=x)


def step_corrector(
    problem: CompiledProblem,
    pairs: Sequence[DifferentialPair],
    settings: CorrectorSettings | RowCorrectorSettings,
    read: bool,
) -> Corrector:
    """`corrector_for`, with the signed flows where the row test is made."""
    if isinstance(settings, RowCorrectorSettings):
        return SignedFlowCorrector(problem, pairs, settings, once_more=read)
    return corrector_for(problem, pairs, settings, read)
