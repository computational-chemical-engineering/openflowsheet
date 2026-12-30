"""TX-WO10: the screen of a held solve asks the kernel once in a line search (TX-design 15.1, ADR
0064 Amendment 13; `phase.contract.solve(..., kernel_once=True)`).

The rule spares flashes and moves no digit where the kernel refuses the frozen set below -tau_tm:
TX-4, TX-9B, the cubic drum and the flooding drum with the keyword and without it, and the held
solve at the last vapour of two of them with its energy moved, so that its root goes from one set to
the other. On a stand-in kernel: what a line search keeps, and the exception that the ruling
names."""

from __future__ import annotations

import dataclasses
import functools
import hashlib
from collections.abc import Callable, Mapping
from types import SimpleNamespace
from typing import Any, Final

import documents  # type: ignore[import-not-found]
import numpy as np
import pytest
import stored_runs  # type: ignore[import-not-found]
from flow_cases import cubic  # type: ignore[import-not-found]

from openflowsheet.dynamic import regroup
from openflowsheet.dynamic.operators import held_operator, held_start
from openflowsheet.material.model import MaterialModel
from openflowsheet.numerics.scaling import Scaling
from openflowsheet.numerics.solve_record import SolvePolicy, Trace
from openflowsheet.orchestrator.contract_dispatch import CONTRACT_V3
from openflowsheet.phase import contract
from openflowsheet.phase.contract import PHASE_SET, ContractResult
from openflowsheet.phase.indicators import Indicators
from openflowsheet.phase.labels import label
from openflowsheet.phase.types import StabilityReport

RTOL: Final = 1e-6
SOLVE: Final = contract.solve

# -- runs in time ----------------------------------------------------------------------------------

CASES: Final[Mapping[str, Callable[[], Any]]] = {
    "TX-4": lambda: documents.flowsheet_run.__wrapped__("TX-4", RTOL),
    "TX-9B": lambda: documents.flowsheet_run.__wrapped__("TX-9B", RTOL),
    "cubic": lambda: cubic(RTOL),
    "flood": lambda: stored_runs.drum(RTOL),
}


@dataclasses.dataclass
class Held:
    """What one held solve starts from, and the questions its screens asked."""

    regroup: Any
    opening: dict[tuple[str, str], Any]
    x: Any
    openings: Any
    asked: int = 0

    def again(self, part: float, once: bool) -> tuple[Any, ...]:
        """The outcome, attempts, signature and bits of this solve with its energy moved by `part`
        of its size."""
        state = self.regroup._state  # noqa: SLF001
        problem, pairs = state.problem, state.spec.differential_map
        at = problem.variable_ids.index
        held = {pair.column: float(self.x[at(pair.column)]) for pair in pairs}
        held["drum#cv~U"] += part * abs(held["drum#cv~U"])
        problem.model.restore_openings(self.openings)
        regroup.as_declared(problem)
        found = SOLVE(
            held_operator(problem, pairs, held),
            held_start(problem, self.x, held),
            self.regroup._policy.solve,  # noqa: SLF001
            trace=Trace(),
            opening=self.opening,
            kernel_once=once,
        )
        return found.outcome, len(found.attempts), found.signature, found.x.tobytes()


@dataclasses.dataclass
class Run:
    bits: str
    held: list[Held]


@functools.cache
def _run(case: str, once: bool) -> Run:
    """The run of `case` with the rule or, for `once` False, as the contract asks without it."""
    held: list[Held] = []
    screening = [False]
    screen, discover = contract._Run.screen, MaterialModel.discover  # noqa: SLF001
    held_solve = regroup.Regroup._held_solve  # noqa: SLF001

    def solved(*args: Any, kernel_once: bool, **kwargs: Any) -> ContractResult:
        assert kernel_once
        return SOLVE(*args, kernel_once=once, **kwargs)

    def holding(self: Any, opening: Any, x: Any) -> Any:
        model = self._state.problem.model
        points = [subject for coordinate, subject in opening if coordinate == PHASE_SET]
        held.append(Held(self, dict(opening), x.copy(), model.openings(points)))
        return held_solve(self, opening, x)

    def screened(self: Any, x: Any) -> Any:
        screening[0] = True
        try:
            return screen(self, x)
        finally:
            screening[0] = False

    def asking(self: Any, point: str, inputs: Any) -> Any:
        if screening[0] and held:
            held[-1].asked += 1
        return discover(self, point, inputs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(regroup, "solve", solved)
        patch.setattr(regroup.Regroup, "_held_solve", holding)
        patch.setattr(contract._Run, "screen", screened)  # noqa: SLF001
        patch.setattr(MaterialModel, "discover", asking)
        rows = CASES[case]().result.rows
    digest = hashlib.sha256()
    for row in rows:
        digest.update(np.array([row.t, row.s, float(row.order)]).tobytes())
        digest.update(np.asarray(row.x).tobytes())
    return Run(digest.hexdigest(), held)


@pytest.mark.parametrize("case", CASES)
def test_no_digit_of_a_run_moves(case: str) -> None:
    assert _run(case, True).bits == _run(case, False).bits


def test_the_solve_at_the_last_vapour_asks_four_times() -> None:
    """TX-9B at 2417.896 s: two line searches at the wall, each asked at its first trial and at the
    one between -tau_tm and 0; without the rule at every trial, whose number is rounding's (22 on
    x86-64, 21 on aarch64)."""
    assert _run("TX-9B", False).held[-1].asked > 4 * 4
    assert _run("TX-9B", True).held[-1].asked <= 4
    asked = [sum(solve.asked for solve in _run("TX-4", once).held) for once in (True, False)]
    assert asked[0] < asked[1]


#: The parts of the energy by which the solve is moved: the root changes its set between 3e-10 and
#: 8e-10 on the flooding drum, where the solve fails (FINDING TX-R9-1), and between -1e-3 and 0 on
#: TX-9B.
MOVED: Final = [("flood", part) for part in (-1e-6, -2e-10, 0.0, 5e-10, 1e-9)] + [
    ("TX-9B", part) for part in (-1e-3, 1e-3)
]


def _last_vapour(case: str) -> Held:
    """The solve that opens the drum's contents in one phase."""
    contents = (PHASE_SET, documents.POINT)
    (found,) = (solve for solve in _run(case, True).held if len(solve.opening[contents]) == 1)
    return found


@pytest.mark.parametrize(("case", "part"), MOVED)
def test_a_root_at_the_boundary_is_answered_alike(case: str, part: float) -> None:
    held = _last_vapour(case)
    assert held.again(part, True) == held.again(part, False)


def test_the_moved_solves_end_on_both_sides() -> None:
    for case in ("flood", "TX-9B"):
        found = [_last_vapour(case).again(part, True) for name, part in MOVED if name == case]
        ends = {
            dict((s, v) for c, s, v in end[2] if c == PHASE_SET)[documents.POINT] for end in found
        }
        assert ends == {"LIQUID", "VAPOR+LIQUID"}


# -- a stand-in kernel -----------------------------------------------------------------------------

LIQUID, VAPOR = label("LIQUID"), label("VAPOR")
ONE, OTHER, BOTH = (LIQUID,), (VAPOR,), (VAPOR, LIQUID)


def _tracked(value: float) -> Indicators:
    return Indicators(300.0, 1e5, ((VAPOR, value),))


def _searched(value: float) -> Indicators:
    """The slot untracked: the search stands in, with a witness below -tau_tm."""
    witness = VAPOR if value < -1e-8 else None
    report = StabilityReport(value, witness, 0.0, "stub", "stub", False, "stub")
    return Indicators(300.0, 1e5, (), closure=report)


class Stub:
    """One unknown x from 0 with its root at 1, and points in LIQUID there. `slopes` has each
    point's indicator over x; `kernel(x)` is the set it answers."""

    variable_ids = ("x",)
    row_ids = ("row",)
    row_tolerance: Final = {"row": 1e-10}
    lower_bounds: Final[dict[str, float]] = {}
    scaling = Scaling(column={"x": 1.0}, row={"row": 1.0})

    def __init__(
        self,
        kernel: Callable[[float], Any],
        slopes: Mapping[str, float],
        read: Callable[[float], Indicators] = _tracked,
    ) -> None:
        self.model = self
        self.kernel, self.slopes, self.read = kernel, slopes, read
        self.coordinates = tuple((PHASE_SET, point) for point in slopes)
        self.reads: list[tuple[str, float]] = []
        self.asked: list[tuple[str, float]] = []

    def point_inputs(self, point: str, x: Any) -> tuple[float, ...]:
        return (float(x[0]),)

    def residual(self, x: Any) -> tuple[float, ...]:
        return (float(x[0]) - 1.0,)

    def jacobian(self, x: Any) -> Any:
        return np.array([[1.0]])

    def pattern(self) -> tuple[tuple[str, str], ...]:
        return (("row", "x"),)

    def open_at(self, point: str, inputs: Any, value: Any) -> Any:
        return value

    def evaluate(self, point: str, inputs: Any) -> Any:
        return SimpleNamespace(amounts=(1.0,))

    def indicators(self, point: str, inputs: Any) -> Indicators:
        self.reads.append((point, inputs[0]))
        return self.read(self.slopes[point] * inputs[0])

    def discover(self, point: str, inputs: Any) -> Any:
        self.asked.append((point, inputs[0]))
        return SimpleNamespace(signature=self.kernel(inputs[0]))

    def solved(self, once: bool, searches: int = 1) -> ContractResult:
        policy = SolvePolicy(
            policy_id="TX-WO10",
            residual_tolerances={},
            scales={},
            phase_contract=CONTRACT_V3,
            phase_wall_patience=10,
            max_iterations_per_attempt=searches,
            max_attempts=1,
        )
        opening = dict.fromkeys(self.coordinates, ONE)
        found = SOLVE(self, [0.0], policy, trace=Trace(), opening=opening, kernel_once=once)
        # the end of an attempt at its iteration limit asks at each point: not the screen
        assert found.outcome == "BUDGET_EXHAUSTED"
        del self.asked[-len(self.slopes) :]
        return found


def test_a_line_search_asks_until_a_set_is_adjacent_and_the_next_asks_again() -> None:
    def kernel(x: float) -> Any:
        return OTHER if x > 0.9 else BOTH if x > 0.01 else ONE

    stub, built = (Stub(kernel, {"p": -1e-6}) for _ in range(2))
    found = stub.solved(True, searches=2)
    second = [2**-7 + (1.0 - 2**-7) * 2**-k for k in range(10)]
    assert [x for _, x in stub.asked] == [1.0, 0.5, 2**-7, second[0], second[1], second[9]]
    # each point is read once in a trial, whether it asks or not
    assert [x for _, x in stub.reads] == [*(2**-k for k in range(8)), *second]
    assert found.x.tobytes() == built.solved(False, searches=2).x.tobytes()
    assert built.reads == stub.reads == built.asked


def test_a_kernel_that_keeps_the_set_below_the_limit_is_not_asked() -> None:
    """The exception of 15.1: at an indicator of -3e-8 this kernel answers the frozen set. As built
    the trial is accepted; the rule refuses it and goes on to the first one above -tau_tm."""

    def kernel(x: float) -> Any:
        return BOTH if x > 2**-6 else ONE

    stub, built = (Stub(kernel, {"p": -3e-8 * 2**6}) for _ in range(2))
    assert built.solved(False).x[0] == 2**-6
    assert stub.solved(True).x[0] == 2**-8
    assert [x for _, x in stub.asked] == [1.0, 2**-8]


def test_the_witness_of_the_search_refuses_as_a_tracked_composition_does() -> None:
    stub = Stub(lambda x: BOTH if x > 0.01 else ONE, {"p": -1e-6}, _searched)
    stub.solved(True)
    assert [x for _, x in stub.asked] == [1.0]
    assert [x for _, x in stub.reads] == [2**-k for k in range(8)]


def test_the_least_indicator_of_the_points_counts_and_each_is_read() -> None:
    """Point a stays between -tau_tm and 0: it asks in no trial that point b refuses."""
    stub = Stub(lambda x: BOTH if x > 0.01 else ONE, {"a": -0.9e-8, "b": -1e-6})
    stub.solved(True)
    asked = [(point, x) for x in (1.0, 2**-7) for point in "ab"]
    assert stub.asked == asked
    assert stub.reads == [(point, 2**-k) for k in range(8) for point in "ab"]
