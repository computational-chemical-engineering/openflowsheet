"""The opening of a run in time at t0 (ADR 0066 D5 to D7, Amendment 1 A-6).

`open_run` solves the start state and checks it. A steady start is the attempt contract's solve of F
with every row, the differential ones included; a specified start is the held solve, in which the
held columns keep their values and the rest follows. At the state where the solve ends, converged or
not, `IndexGuard.check_structure` and, for a steady start, `check_steady_start` decide first: a
problem that has no such state is refused by its cause, not by a solve that failed. The structural
check holds for the signature at any state. `check_algebraic` judges the algebraic block at a
converged state only. The rank of F is that of one state: after a failed solve
it can also be low because the solve ended at a bad state, so it then decides nothing: the refusal
is `initial_solve_not_converged`, with the solve's outcome and the rank test's columns as a possible
cause (FINDING F7-WO5-D).

The `OpeningRecord` has the solve's outcome and signature, the condition numbers, and
`no_derivative`: each (point, component) whose Jacobian column at this state is not the derivative
(`docs/derivations/F7-absent.md` section 2; a specification input is named by its quantity). A
refusal carries the record, so a rank answer at such a state is read with that list beside it.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Protocol

from openflowsheet.dynamic.index import BlockCondition, IndexGuard, IndexRefusedError
from openflowsheet.dynamic.operators import held_operator, held_start
from openflowsheet.dynamic.zero_passing import settled
from openflowsheet.numerics.solve_record import Trace
from openflowsheet.phase.contract import solve
from openflowsheet.registry.tokens import Coded

if TYPE_CHECKING:
    import numpy as np
    import numpy.typing as npt

    from openflowsheet.compiled import DifferentialPair
    from openflowsheet.material.model import MaterialModel
    from openflowsheet.numerics.solve_record import SolvePolicy
    from openflowsheet.phase.compiled_problem import CompiledProblem

__all__ = [
    "Opening",
    "OpeningFailedError",
    "OpeningRecord",
    "OpeningRefusedError",
    "no_derivatives",
    "open_run",
]


class PointProblem(Protocol):
    """What the record reads of the compiled problem beside `CompiledProblem`."""

    compiled: Any
    model: MaterialModel

    def point_inputs(self, point_id: str, x: npt.NDArray[np.float64]) -> tuple[float, ...]: ...


@dataclass(frozen=True, slots=True)
class OpeningRecord:
    kind: str
    outcome: str
    signature: tuple[Any, ...]
    no_derivative: tuple[tuple[str, str], ...]
    #: K04's estimate of the scaled algebraic block (Q5.R11), and of F for a steady start; `None`
    #: when not reached.
    algebraic: BlockCondition | None = None
    steady: BlockCondition | None = None
    refusal: Coded | None = None


@dataclass(frozen=True, slots=True)
class Opening:
    x: npt.NDArray[np.float64]
    record: OpeningRecord


class OpeningRefusedError(Exception):
    """`dae_index_unsupported`, `initial_state_undetermined` or `initial_solve_not_converged`, with
    the opening's record."""

    def __init__(self, coded: Coded, record: OpeningRecord) -> None:
        listed = "".join(f"; no derivative: {p} {c}" for p, c in record.no_derivative)
        ended = "" if record.outcome == "CONVERGED" else f"; the solve ended {record.outcome}"
        super().__init__(f"{coded.code}({', '.join(coded.params.values())}){ended}{listed}")
        self.coded, self.record = coded, record


class OpeningFailedError(Exception):
    """The start's solve did not converge, and neither check says why."""

    def __init__(self, message: str, record: OpeningRecord) -> None:
        super().__init__(f"{record.outcome}: {message}")
        self.record = record


def no_derivatives(
    problem: PointProblem, x: npt.NDArray[np.float64]
) -> tuple[tuple[str, str], ...]:
    """(point, component) of every column at `x` that is not the derivative, points in the
    problem's order. A component has one column per inlet that feeds the point, an extent its own
    id (`StateInputs.amounts`). A point without material has no state, and none is asked of it."""
    found: list[tuple[str, str]] = []
    for point, bound in problem.compiled.points.items():
        inputs = problem.point_inputs(point, x)
        components = problem.model.point_composition(point).provider.describe().components
        fed = bound.inlets * len(components)
        if sum(inputs[:fed]) == 0.0:
            continue
        names = (*components * bound.inlets, *bound.amounts[fed:], *bound.spec_inputs)
        at = problem.model.evaluate(point, inputs).no_derivative
        found += [(point, names[position]) for position in at]
    return tuple(found)


def open_run(
    problem: Any,
    pairs: Sequence[DifferentialPair],
    policy: SolvePolicy,
    start: npt.NDArray[np.float64],
    held: Mapping[str, float] | None = None,
) -> Opening:
    """The state at t0 from the guess `start`: steady when `held` is `None`, else with the held
    columns at those values. Raises `OpeningRefusedError` or `OpeningFailedError`."""
    if held is None:
        result = solve(problem, start, policy, trace=Trace())
    else:
        operator: CompiledProblem = held_operator(problem, pairs, held)
        result = solve(operator, held_start(problem, start, held), policy, trace=Trace())
        if result.converged:
            result = replace(result, x=settled(problem, result.x))
    kind = "steady_at_t0" if held is None else "specified"
    x, signature = result.x, result.signature
    if not signature:  # no point was opened: there is no state to check
        raise OpeningFailedError(result.message, OpeningRecord(kind, result.outcome, (), ()))
    absent = no_derivatives(problem, x)
    guard = IndexGuard(problem, pairs)
    steady = None
    try:
        guard.check_structure(signature)
        if held is None:
            steady = guard.check_steady_start(signature, x)
        algebraic = guard.check_algebraic(x) if result.converged else guard.algebraic_condition(x)
    except IndexRefusedError as error:
        coded = error.coded
        if error.from_rank and not result.converged:
            params = {"outcome": result.outcome, **coded.params}
            coded = Coded("initial_solve_not_converged", params)
        record = OpeningRecord(kind, result.outcome, signature, absent, refusal=coded)
        raise OpeningRefusedError(coded, record) from error
    record = OpeningRecord(kind, result.outcome, signature, absent, algebraic, steady)
    if not result.converged:
        raise OpeningFailedError(result.message, record)
    return Opening(x, record)
