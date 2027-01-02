"""The re-propagated start of a v2-compiled run (D08-SCALE §5.1, WO-A): the trigger and the merge.

A declared tear (`initialization_hint`) starts at its hint, and the outlet state its source unit's
start computes is discarded (W4-D1). A crude hint repeated over a long cascade gives a start whose
flows are wrong over many stages, and the first solve then fails. `run_v2_compiled` answers a
failure named in `RETRY` with one more pass of the same propagation, each tear at the state the
first pass discarded, on a fresh compile, model and problem, and one new solve with its own attempt
budget. Where that gave no converged result there is a third start: one propagation with the tears
empty, after which each tear takes the state that its source gave in this same propagation
(X13-rulings 12; ADR 0065 Amendment 15). When the phase that a recycle carries leaves, its flow is 0
at the answer, and this start is the answer. A splitter gives each branch its part there
(`parted_states`; X13-rulings 14). Where nothing converged and the first solve ended
`BOUND_BLOCKED`, there is a last start: the first start's state again, no propagation, on a fresh
problem whose blocked steps hold the blockers at their bound (`V2Problem.last_start`; K03 5.3 (f)
and (g)), and whose routing keeps the phase set that a point holds where its flash leaves a phase
out within its tolerance (`V2Problem.phase_routing`; ADR 0065 D9). A first solve that is refused
`reactivation_seed_unavailable` has this start alone (`after_refusal`). A later result is used only
when it converged; otherwise the run reports the first, or raises its refusal, unchanged. A run
whose first solve converges never comes here.

A problem with a `std.cstr` gets the second pass without a tear too: each tank starts there at the
end of its own start-up (`v2_reactor_start.settled_extents`; X13-spec 3.2), in the third start on
what the feeds bring.

Which start a run used is `start_source(result)`: `initializer_repropagated` when the result is
`merged`'s, whose attempts are the first solve's, then those of each later solve, the first record
of each opened by that source; `initializer` otherwise. The value is a v2-compiled
`AttemptRecord`'s only: no certificate, state or bundle member carries it. That a converged result
came from the third start or from the last is told by a notice (`v2_run_report.start_notices`).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass, field, replace
from typing import Final, Literal, Protocol

import numpy as np
import numpy.typing as npt

from openflowsheet.material.model import StatePointRefusedError
from openflowsheet.numerics.solve_record import Counters, SolveOutcome
from openflowsheet.phase.contract import ContractResult
from openflowsheet.units_v2.compile import UnitToCompile

__all__ = [
    "CSTR",
    "REPROPAGATED",
    "RETRY",
    "SPLITTER",
    "Composed",
    "StartSource",
    "after_refusal",
    "emptied",
    "merged",
    "parted_states",
    "repropagated",
    "start_source",
]

#: Where the accepted solve of a run started.
type StartSource = Literal["initializer", "initializer_repropagated"]

#: The opening source of the first attempt of each later solve.
REPROPAGATED: Final = "initializer_repropagated"

#: The outcomes of a first solve that a better start can cure. The phase decisions'
#: (`ACTIVE_SET_CYCLING`, `ATTEMPTS_EXHAUSTED`), a refused evaluation and a conflict are not.
RETRY: Final[frozenset[SolveOutcome]] = frozenset(
    {"STAGNATION", "LINE_SEARCH_FAILED", "BOUND_BLOCKED", "BUDGET_EXHAUSTED"}
)

#: The unit that a later start settles (`v2_reactor_start.settled_extents`).
CSTR: Final = "std.cstr"

#: The unit that parts its inlet in the third start (`parted_states`).
SPLITTER: Final = "std.splitter"

#: The outlet states a start computed for its declared tears and discarded, by connection.
type TearStates = Mapping[str, tuple[float, ...]]


#: A propagation of a fresh problem from the states of its tears.
type Start[Problem] = Callable[[Problem, TearStates], npt.NDArray[np.float64]]


class Composed[Made, Problem](Protocol):
    """A fresh problem with what it was made from; `last`: the last start's problem."""

    def __call__(self, *, last: bool = False) -> tuple[Made, Problem]: ...


def repropagated[Made, Problem](
    first: tuple[npt.NDArray[np.float64], ContractResult, TearStates],
    composed: Composed[Made, Problem],
    start: Start[Problem],
    solved: Callable[[Problem, npt.NDArray[np.float64]], ContractResult],
    refilled: Start[Problem] | None = None,
) -> tuple[Made, Problem, ContractResult] | None:
    """The later starts of a run whose `first` solve (its start, its result, the states that start
    discarded) failed: one more `start` pass from those states on a freshly `composed` problem,
    and one solve (`solved`). `refilled`, given for a problem with a discarded state or a unit
    that settles, is the pass from empty tears: the third start, on another fresh problem, where
    there are tears and the second start gave no converged result. When nothing converged and the
    first solve ended `BOUND_BLOCKED`, the last start: its own problem (`composed(last=True)`)
    solved from the first start's state. `None`, the first result to be reported, without a
    failure of `RETRY` and when no start gave a converged result: there is none, a pass moves
    nothing, or it or its solve is refused or fails."""
    x0, result, discarded = first
    if result.outcome not in RETRY:
        return None
    later, found = _Later(composed, solved, result, {x0.tobytes()}), None
    if discarded or refilled is not None:
        found = later.tried(start, discarded)
    if found is None and refilled is not None and discarded:
        found = later.tried(refilled, emptied(discarded))
    if found is None and result.outcome == "BOUND_BLOCKED":
        found = later.ended(*composed(last=True), lambda _: x0.copy())
    return found


def after_refusal[Made, Problem](
    x0: npt.NDArray[np.float64],
    composed: Composed[Made, Problem],
    solved: Callable[[Problem, npt.NDArray[np.float64]], ContractResult],
) -> tuple[Made, Problem, ContractResult] | None:
    """The last start of a run whose first solve, from `x0`, was refused at a re-seed
    (`reactivation_seed_unavailable`): the only later start of such a run. `None` where it is
    refused too or gives no converged result: the first refusal stands. The refused solve leaves no
    attempt and no count."""
    refused = ContractResult("EVALUATION_ERROR", x0, (), (), (), "", Counters())
    later = _Later(composed, solved, refused)
    return later.ended(*composed(last=True), lambda _: x0.copy())


@dataclass
class _Later[Made, Problem]:
    """The starts after the first: `result` holds the attempts of every solve so far, `starts`
    their states."""

    composed: Composed[Made, Problem]
    solved: Callable[[Problem, npt.NDArray[np.float64]], ContractResult]
    result: ContractResult
    starts: set[bytes] = field(default_factory=set)

    def tried(
        self, start: Start[Problem], tears: TearStates
    ) -> tuple[Made, Problem, ContractResult] | None:
        """The converged solve of a fresh problem from `start` at `tears`, else `None`; a state
        that was solved from already is not solved from again."""

        def fresh(problem: Problem) -> npt.NDArray[np.float64] | None:
            x = start(problem, tears)
            if x.tobytes() in self.starts:
                return None
            self.starts.add(x.tobytes())
            return x

        return self.ended(*self.composed(), fresh)

    def ended(
        self, made: Made, problem: Problem, at: Callable[[Problem], npt.NDArray[np.float64] | None]
    ) -> tuple[Made, Problem, ContractResult] | None:
        """The converged solve of `problem` from the state `at` gives for it, its attempts after
        those so far, else `None`; also where `at` gives none or something is refused."""
        try:
            x = at(problem)
            if x is None:
                return None
            found = self.solved(problem, x)
        except (StatePointRefusedError, ValueError, ArithmeticError):
            # `ValueError`: `DomainError`, `V2RunRefusedError`, `PolicyScalesError`
            return None
        self.result = merged(self.result, found)
        return (made, problem, self.result) if found.converged else None


def emptied(tears: TearStates) -> dict[str, tuple[float, ...]]:
    """`tears` without flow: amounts 0, h and P as they are."""
    return {c: (*(0.0 for _ in state[:-2]), *state[-2:]) for c, state in tears.items()}


def parted_states(unit: UnitToCompile, states: TearStates) -> dict[str, tuple[float, ...]]:
    """A splitter's outlet states in the third start: each branch its part of the inlet's amounts,
    so that its rows hold, at the inlet's ĥ and P. With the whole inlet in each, as the other starts
    copy it, a recycle would take a tank's whole outlet, and in the tank's energy row the outlet's
    ĥ then has the factor 0: Newton's matrix is singular (X13-rulings 14)."""
    (inlet,), branches = unit.wiring.material["inlet"], unit.wiring.material["outlet"]
    *amounts, h, p = states[inlet.connection]
    fraction: float = unit.model.split_fraction  # type: ignore[attr-defined]
    parts = zip(branches, (fraction, 1.0 - fraction), strict=True)
    return {b.connection: (*(part * n for n in amounts), h, p) for b, part in parts}


def merged(
    first: ContractResult, second: ContractResult, source: str | None = REPROPAGATED
) -> ContractResult:
    """`second`, the solve from a re-propagated start, with `first`'s attempts before
    its own (renumbered on, its first opened by `source`; `None`: as it was), its `nearest`
    renumbered alike, and the counters and flags of both summed."""
    shift = len(first.attempts)
    attempts = [replace(record, attempt=record.attempt + shift) for record in second.attempts]
    if attempts and source is not None:  # none where the first opening of the solve failed
        attempts[0] = replace(attempts[0], opening_source=source)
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
