"""`ProbeTank` with a linear valve in the step loop on any method: a vessel at rest at a given
(T, P), whose feed and duty a test then changes."""

from __future__ import annotations

import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1] / "f6")]

from probe_units import SUBSTREAM  # type: ignore[import-not-found]  # noqa: E402
from tank_support import (  # type: ignore[import-not-found]  # noqa: E402,E501
    UNIT,
    VOLUME,
    Medium,
    TankCase,
)
from test_index import ValveTank  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application.v2_dynamic import TimedProblem  # noqa: E402
from openflowsheet.application.v2_dynamic_run import balances_of, volumes_of  # noqa: E402
from openflowsheet.dynamic.inputs import TimeInput  # noqa: E402
from openflowsheet.dynamic.opening import open_run  # noqa: E402
from openflowsheet.dynamic.spec import DynamicSpec, Horizon, InitialCondition  # noqa: E402
from openflowsheet.dynamic.stepper import RunProblem, RunResult, StepSettings, run  # noqa: E402
from openflowsheet.material.model import OutputRequest, PhasePolicy, StateInputs  # noqa: E402
from openflowsheet.orchestrator.dynamic_policy import F7_DYNAMIC_V1  # noqa: E402
from openflowsheet.units_v2.compile import material_spec  # noqa: E402
from openflowsheet.units_v2.types import HoldupDecl  # noqa: E402


class MethodRun:
    """`amounts`: the feed, mol/s, whose composition the vessel holds. `feed` may be changed
    before `run`; `duty` are the times and values of the duty, 0 at rest."""

    def __init__(self, medium: Medium, amounts: Sequence[float], t: float, p: float) -> None:
        self.medium, self.feed = medium, list(amounts)
        self.h, self.p, volume = state_at(medium, amounts, t, p)
        fill = VOLUME / volume
        self.held = [fill * n for n in amounts]
        self.mass = sum(m * n for m, n in zip(medium.masses, self.held, strict=True))
        self.energy = self.mass * self.h - p * VOLUME
        self.valve = sum(amounts) / p

    def given(self, duty: Any, t_end: float) -> tuple[TankCase, RunProblem, Any]:
        unit = ValveTank(VOLUME, self.valve)
        unit.phases = self.medium.slots
        times, values = duty
        case = TankCase(unit, (self.feed, self.h, self.p), {"duty": values[0]}, self.medium)
        case.model.entering = True
        (timed,) = [p for p in case.compiled.spec.parameter_ids if "duty" in p.lower()]
        problem = TimedProblem(
            case.compiled, case.model, case.problem.topology, F7_DYNAMIC_V1.solve, timed=[timed]
        )
        pairs = case.compiled.spec.differential_map
        assert pairs is not None
        held = {**dict(zip(case.amounts, self.held, strict=True)), case.energy: self.energy}
        total, n = sum(self.held), self.valve * self.p
        state = {
            **dict(zip(case.into.amounts, self.feed, strict=True)),
            **{v: n * a / total for v, a in zip(case.out.amounts, self.held, strict=True)},
            **{case.into.h: self.h, case.out.h: self.h, case.h: self.h, case.flow: n},
            **{case.into.pressure: self.p, case.out.pressure: self.p, case.p: self.p},
            **{case.duty: values[0]},
            **held,
        }
        opening = open_run(problem, pairs, F7_DYNAMIC_V1.solve, case.vector(state), held)
        holdups = {UNIT: (HoldupDecl("cv", "main", SUBSTREAM, case.amounts),)}
        inputs = (TimeInput(timed, "piecewise_constant", times, values),) if times else ()
        spec = DynamicSpec(
            case.compiled.spec, pairs, (), (), (), inputs,
            InitialCondition("specified", held), holdups, Horizon(0.0, t_end),
        )  # fmt: skip
        volumes, balances = volumes_of(problem, holdups), balances_of(problem, holdups, pairs)
        return case, RunProblem(problem, spec, F7_DYNAMIC_V1, volumes, balances), opening

    def run(self, duty: Any, t_end: float, settings: StepSettings) -> tuple[TankCase, RunResult]:
        case, given, opening = self.given(duty, t_end)
        return case, run(given, opening, settings)


def state_at(
    medium: Medium, amounts: Sequence[float], t: float, p: float
) -> tuple[float, float, float]:
    """h (J/kg), p and the volume (m3) of `amounts` at (t, p), by the flash."""
    model = medium.model()
    model.state_point(
        "start",
        StateInputs((tuple(f"n{c}" for c in range(len(amounts))),), ("T", "P")),
        material_spec((("T", "specific"), ("P", "specific"))),
        SUBSTREAM,
        PhasePolicy("method", "equilibrium"),
        OutputRequest(per_phase=("h", "n"), volumes=True),
    )
    inputs = (*amounts, t, p)
    model.open("start", inputs)
    at = model.evaluate("start", inputs)
    n = [sum(a) for a in at.phase_amounts]
    mass = sum(m * a for m, a in zip(medium.masses, amounts, strict=True))
    enthalpy = sum(a * h for a, h in zip(n, at.phase_enthalpies, strict=True))
    return enthalpy / mass, p, sum(a * v for a, v in zip(n, at.phase_volumes, strict=True))
