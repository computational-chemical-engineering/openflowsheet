"""`ProbeTank` with a linear valve on `cubic.pr-v1` in the step loop: the runs of F7-WO6a's tests.

`VesselRun` starts at the steady state of `test_probe_tank._rest` and changes the duty in time. Its
volumes, balances and timed problem are made as the binder's are."""

from __future__ import annotations

import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1] / "f6")]

from probe_units import SUBSTREAM  # type: ignore[import-not-found]  # noqa: E402
from tank_support import UNIT, VOLUME, TankCase  # type: ignore[import-not-found]  # noqa: E402
from test_index import ValveTank  # type: ignore[import-not-found]  # noqa: E402
from test_probe_tank import _rest  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application.v2_dynamic import TimedProblem  # noqa: E402
from openflowsheet.application.v2_dynamic_run import balances_of, volumes_of  # noqa: E402
from openflowsheet.dynamic.inputs import TimeInput  # noqa: E402
from openflowsheet.dynamic.opening import Opening, open_run  # noqa: E402
from openflowsheet.dynamic.spec import DynamicSpec, Horizon, InitialCondition  # noqa: E402
from openflowsheet.dynamic.stepper import RunProblem, RunResult, StepSettings, run  # noqa: E402
from openflowsheet.orchestrator.dynamic_policy import F7_DYNAMIC_V1  # noqa: E402
from openflowsheet.units_v2.types import HoldupDecl  # noqa: E402


class VesselRun:
    """`flow`: the outlet's, constant, in place of the valve. `feed` and `state` may be changed
    before `given` or `run`."""

    def __init__(
        self, name: str, phases: int, *, flow: bool = False, entering: bool = True
    ) -> None:
        rest = _rest(name, phases)
        self.rest, at = rest, rest.dynamic
        self.state = dict(rest.state)
        self.duty = self.state[at.duty]
        self.feed = [self.state[v] for v in at.into.amounts]
        self.energy = (self.state[at.into.h], self.state[at.into.pressure])
        self.valve = self.state[at.flow] / self.state[at.p]
        self.constant = self.state[at.flow] if flow else None
        self.entering = entering

    def problem(self, volume: float = VOLUME) -> tuple[TankCase, TimedProblem]:
        from test_probe_tank import _tank

        unit = _tank() if self.constant is not None else ValveTank(volume, self.valve)
        pins = {"duty": self.duty}
        if self.constant is not None:
            pins["flow"] = self.constant
        case = TankCase(unit, (self.feed, *self.energy), pins)
        case.model.entering = self.entering
        (timed,) = [p for p in case.compiled.spec.parameter_ids if "duty" in p.lower()]
        topology = case.problem.topology
        policy = F7_DYNAMIC_V1.solve
        return case, TimedProblem(case.compiled, case.model, topology, policy, timed=[timed])

    def given(
        self, duty: tuple[tuple[float, ...], tuple[float, ...]], t_end: float
    ) -> tuple[TankCase, RunProblem, Opening]:
        """The run problem with the duty's (times, values), and its opening at the held state."""
        case, problem = self.problem()
        pairs = case.compiled.spec.differential_map
        assert pairs is not None
        held: Mapping[str, float] = {pair.column: self.state[pair.column] for pair in pairs}
        problem.set_values({problem.timed[0]: duty[1][0]})
        opening = open_run(problem, pairs, F7_DYNAMIC_V1.solve, case.vector(self.state), held)
        amounts = tuple(p.column for p in pairs if p.holdup_kind == "amount")
        holdups = {UNIT: (HoldupDecl("cv", "main", SUBSTREAM, amounts),)}
        inputs = (TimeInput(problem.timed[0], "piecewise_constant", *duty),)
        spec = DynamicSpec(
            case.compiled.spec, pairs, (), (), (), inputs if duty[0] else (),
            InitialCondition("specified", held), holdups, Horizon(0.0, t_end),
        )  # fmt: skip
        volumes, balances = volumes_of(problem, holdups), balances_of(problem, holdups, pairs)
        return case, RunProblem(problem, spec, F7_DYNAMIC_V1, volumes, balances), opening

    def run(self, duty: Any, t_end: float, settings: StepSettings) -> tuple[TankCase, RunResult]:
        case, given, opening = self.given(duty, t_end)
        self.opening = opening
        return case, run(given, opening, settings)
