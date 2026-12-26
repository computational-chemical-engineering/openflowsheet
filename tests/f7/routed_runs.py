"""A drum of two liquids (`tests/f6/probe_routed_units.py`, X08's PR-INV) whose temperature rises
linearly in time, in the step loop. The densities cross at a registered temperature."""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path
from typing import Any

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1] / "f6")]

import numpy as np  # noqa: E402
from probe_routed_units import UNIT, Drum, ProbeDrum  # type: ignore[import-not-found]  # noqa: E402
from probe_units import owned  # type: ignore[import-not-found]  # noqa: E402
from routed_support import MASSES, P, Z, pr_inv  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application.v2_dynamic import TimedProblem  # noqa: E402
from openflowsheet.compiled import DifferentialPair  # noqa: E402
from openflowsheet.dynamic.opening import open_run  # noqa: E402
from openflowsheet.dynamic.spec import DynamicSpec, Horizon, InitialCondition  # noqa: E402
from openflowsheet.dynamic.stepper import RunProblem, RunResult, StepSettings, run  # noqa: E402
from openflowsheet.orchestrator.dynamic_policy import F7_DYNAMIC_V1  # noqa: E402
from openflowsheet.units import dimension_of  # noqa: E402
from openflowsheet.units_v2.routing import Routing  # noqa: E402
from openflowsheet.units_v2.types import OwnedVariable, algebraic_row  # noqa: E402

CLOCK = owned(UNIT, "r", "i")


class WarmedDrum(ProbeDrum):  # type: ignore[misc]
    """x[T] = `start` + `rate` r, r' = 1."""

    model_id = "test.probe_drum.dynamic"
    kinds = {CLOCK: "integral(dimensionless)"}  # noqa: RUF012
    policy = F7_DYNAMIC_V1.solve

    def __init__(self, routing: Routing, start: float, rate: float) -> None:
        super().__init__(routing)
        self.rows = (*self.rows, "clock", "warmed")
        self.start, self.rate = start, rate

    def declare(self, binding: Any) -> Any:
        found = super().declare(binding)
        return replace(found, owned_variables=(*found.owned_variables, CLOCK))

    def contribute(self, decl: Any, wiring: Any, material: Any, mode: str) -> Any:
        found = super().contribute(decl, wiring, material, mode)
        t = found.owned_variables[0].vid

        def row(name: str, build: Any, kind: str) -> Any:
            return algebraic_row(name, build, kind, tuple(dimension_of(kind)))

        clock = row("clock", lambda x, o, p, a: 1.0 + 0.0 * x[CLOCK], "dimensionless")
        warmed = row(
            "warmed", lambda x, o, p, a: x[t] - self.start - self.rate * x[CLOCK], "temperature"
        )
        clock = replace(clock, equation=replace(clock.equation, accumulation="state_rate"))
        return replace(
            found,
            rows=(*found.rows, clock, warmed),
            owned_variables=(
                *found.owned_variables,
                OwnedVariable(CLOCK, "integral(dimensionless)", "rate_state"),
            ),
            differential_pairs=(DifferentialPair("clock", CLOCK, "rate_state", None),),
        )


def warmed(
    start: float, rate: float, t_end: float, settings: StepSettings
) -> tuple[Drum, RunResult]:
    routing = Routing("drum", "vapor", ("light", "heavy"))
    case = Drum(pr_inv(), routing, MASSES, Z, P, start, WarmedDrum(routing, start, rate))
    problem = TimedProblem(
        case.compiled, case.problem.model, case.problem.topology, F7_DYNAMIC_V1.solve
    )
    pairs = case.compiled.spec.differential_map
    assert pairs is not None
    held = {CLOCK: 0.0}
    state = {**case.start(start), **held}
    x = np.array([state.get(v, 0.0) for v in problem.variable_ids])
    opening = open_run(problem, pairs, F7_DYNAMIC_V1.solve, x, held)
    spec = DynamicSpec(
        case.compiled.spec, pairs, (), (), (), (),
        InitialCondition("specified", held), {}, Horizon(0.0, t_end),
    )  # fmt: skip
    case.problem = problem
    return case, run(RunProblem(problem, spec, F7_DYNAMIC_V1), opening, settings)
