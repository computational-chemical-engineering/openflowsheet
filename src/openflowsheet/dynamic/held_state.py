"""The state of a held solve, for `bdf.variable` (`docs/design/TX-design.md` 2.5, rule 1).

A held solve ends on its residual, the steps end on their update. In a vessel full of liquid a
residual r of the volume's row, over its scale, is a pressure error of r/kappa: 5e-11 left over,
inside the solve's tolerance, was 19 weights of P at rtol = 1e-8. The first test after the restart
read that as an error at every length, and the run ended `step_too_short`. So Newton's updates go on
from the solved state until one is as small as the last one of a step.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

import numpy as np

from openflowsheet.compile.spec import DomainError
from openflowsheet.dynamic.corrector import CorrectorSettings, StepRefusedError, newton_step
from openflowsheet.dynamic.operators import held_operator
from openflowsheet.dynamic.row_corrector import RowCorrectorSettings
from openflowsheet.dynamic.zero_passing import settled
from openflowsheet.numerics.linear import LinearSolveFailedError
from openflowsheet.phase.types import FlashError

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.compiled import DifferentialPair
    from openflowsheet.phase.compiled_problem import CompiledProblem

__all__ = ["refined"]


def refined(
    problem: CompiledProblem,
    pairs: Sequence[DifferentialPair],
    x: npt.NDArray[np.float64],
    settings: CorrectorSettings | RowCorrectorSettings,
) -> npt.NDArray[np.float64]:
    """The state `x`, solved with the columns of `pairs` held, after Newton's updates up to one of
    at most the corrector's limit in the norm of a step, at most as many as the corrector makes with
    one matrix; here each has its own. `x` itself where the first one is that small, and under
    another corrector. An update that a bound cuts short, or whose state does not evaluate, is not
    made and is the last. The held columns keep their bits."""
    if not isinstance(settings, RowCorrectorSettings):
        return x
    norm, numbers, names = settings.norm, settings.numbers, problem.variable_ids
    held = [names.index(pair.column) for pair in pairs]
    operator = held_operator(problem, pairs, {names[at]: float(x[at]) for at in held})
    weights, found = norm.weights(x), x
    for _ in range(numbers.iterations):
        update = _whole_update(operator, found)
        if update is None:
            break
        size = norm.size(update, weights)
        if found is x and size <= numbers.limit:
            return x
        after = found + update
        after[held] = x[held]
        if not _evaluates(operator, after):
            break
        found = after
        if size <= numbers.limit:
            break
    return x if found is x else settled(problem, found)


def _whole_update(
    operator: CompiledProblem, x: npt.NDArray[np.float64]
) -> npt.NDArray[np.float64] | None:
    """Newton's update at `x`, a column on its bound that would leave it kept there; `None` where
    there is none or where another bound would cut it short."""
    scaling, bounds = operator.scaling, operator.lower_bounds
    rows = np.array([scaling.row[name] for name in operator.row_ids])
    columns = np.array([scaling.column[name] for name in operator.variable_ids])
    lower = np.array([bounds.get(name, -np.inf) for name in operator.variable_ids])
    try:
        _, scaled = newton_step(operator, x, rows, columns, lower)
    except (DomainError, FlashError, LinearSolveFailedError, StepRefusedError):
        return None
    update = np.where((x <= lower) & (scaled < 0.0), 0.0, scaled * columns)
    return None if np.any(x + update < lower) else np.asarray(update, dtype=np.float64)


def _evaluates(operator: CompiledProblem, x: npt.NDArray[np.float64]) -> bool:
    try:
        return bool(np.all(np.isfinite(operator.residual(x))))
    except (DomainError, FlashError):
        return False
