"""The re-propagated start of a v2-compiled run (D08-SCALE §5.1, WO-A): the trigger and the merge.

A declared tear (`initialization_hint`) starts at its hint, and the outlet state its source unit's
start computes is discarded (W4-D1). A crude hint repeated over a long cascade gives a start whose
flows are wrong over many stages, and the first solve then fails. `run_v2_compiled` answers a
failure named in `RETRY` with exactly one more pass of the same propagation, each tear at the
state the first pass discarded, on a fresh compile, model and problem, and one new solve with its
own attempt budget. The second result is used only when it converged; otherwise the run reports
the first, unchanged. A run whose first solve converges never comes here.

A problem with a `std.cstr` gets the second pass without a tear too: each tank starts there at the
end of its own start-up (`v2_reactor_start.settled_extents`; X13-spec 3.2).

Which start a run used is `start_source(result)`: `initializer_repropagated` when the result is
`merged`'s, whose attempts are the first solve's, then the second's, the second's first record
opened by that source; `initializer` otherwise. The value is a v2-compiled `AttemptRecord`'s
only: no certificate, state or bundle member carries it.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import asdict, replace
from typing import Final, Literal

import numpy as np
import numpy.typing as npt

from openflowsheet.material.model import StatePointRefusedError
from openflowsheet.numerics.solve_record import SolveOutcome
from openflowsheet.phase.contract import ContractResult

__all__ = ["REPROPAGATED", "RETRY", "StartSource", "merged", "repropagated", "start_source"]

#: Where the accepted solve of a run started.
type StartSource = Literal["initializer", "initializer_repropagated"]

#: The opening source of a second solve's first attempt.
REPROPAGATED: Final = "initializer_repropagated"

#: The outcomes of a first solve that a better start can cure. The phase decisions'
#: (`ACTIVE_SET_CYCLING`, `ATTEMPTS_EXHAUSTED`), a refused evaluation and a conflict are not.
RETRY: Final[frozenset[SolveOutcome]] = frozenset(
    {"STAGNATION", "LINE_SEARCH_FAILED", "BOUND_BLOCKED", "BUDGET_EXHAUSTED"}
)


#: The outlet states a start computed for its declared tears and discarded, by connection.
type TearStates = Mapping[str, tuple[float, ...]]


def repropagated[Made, Problem](
    first: tuple[npt.NDArray[np.float64], ContractResult, TearStates],
    composed: Callable[[], tuple[Made, Problem]],
    start: Callable[[Problem, TearStates], npt.NDArray[np.float64]],
    solved: Callable[[Problem, npt.NDArray[np.float64]], ContractResult],
    tanks: bool = False,
) -> tuple[Made, Problem, ContractResult] | None:
    """The second start of a run whose `first` solve (its start, its result, the states that
    start discarded) failed: one more `start` pass from those states on a freshly `composed`
    problem, and one solve (`solved`). `None`, the first result to be reported, without a failure
    of `RETRY`, without a discarded state or a unit that settles (`tanks`), when the pass moves
    nothing, and when the start or the solve is refused, fails numerically or does not
    converge."""
    x0, result, discarded = first
    if result.outcome not in RETRY or not (discarded or tanks):
        return None
    made, problem = composed()
    try:
        x = start(problem, discarded)
        if x.tobytes() == x0.tobytes():
            return None
        second = solved(problem, x)
    except (StatePointRefusedError, ValueError, ArithmeticError):
        # `ValueError`: `DomainError`, `V2RunRefusedError`, `PolicyScalesError`
        return None
    return (made, problem, merged(result, second)) if second.converged else None


def merged(first: ContractResult, second: ContractResult) -> ContractResult:
    """`second`, the converged solve from the re-propagated start, with `first`'s attempts before
    its own (renumbered on, its first opened by `REPROPAGATED`), its `nearest` renumbered alike,
    and the counters and flags of both summed."""
    shift = len(first.attempts)
    attempts = [replace(record, attempt=record.attempt + shift) for record in second.attempts]
    attempts[0] = replace(attempts[0], opening_source=REPROPAGATED)
    nearest = second.nearest
    return replace(
        second,
        attempts=(*first.attempts, *attempts),
        counters=first.counters.plus(**asdict(second.counters)),
        flags=dict(Counter(first.flags) + Counter(second.flags)),
        nearest=None if nearest is None else replace(nearest, attempt=nearest.attempt + shift),
    )


def start_source(result: ContractResult) -> StartSource:
    """The start the solve behind `result` used (module docstring)."""
    if any(record.opening_source == REPROPAGATED for record in result.attempts):
        return "initializer_repropagated"
    return "initializer"
