"""Hand-built problems for the step loop's tests: a `ProblemSpec` on the parametric twin, with no
material point, as `phase.contract` and `dynamic.stepper` read a problem.

`SpecProblem` has every parameter as an argument. `loop_problem` makes the `RunProblem`, and
`opened` the opening, whose state the caller gives. `bdf(order)` is a test-only integrator of order
1 to 3 with variable-coefficient weights (design note F7-refresh 3.6)."""

from __future__ import annotations

import dataclasses
import math
from collections.abc import Callable, Mapping, Sequence
from typing import Any

import numpy as np

from openflowsheet.compile.casadi_backend import compile_parametric_twin
from openflowsheet.compile.spec import DomainError, EquationSpec, ProblemSpec
from openflowsheet.compiled import DifferentialPair
from openflowsheet.dynamic.events import Event
from openflowsheet.dynamic.formula import Integrator, StepFormula
from openflowsheet.dynamic.functional import FunctionalOutput
from openflowsheet.dynamic.inputs import TimeInput
from openflowsheet.dynamic.opening import Opening, OpeningRecord
from openflowsheet.dynamic.reader import Volume
from openflowsheet.dynamic.spec import DynamicSpec, Horizon, InitialCondition
from openflowsheet.dynamic.stepper import RunProblem, RunResult
from openflowsheet.numerics.scaling import Scaling
from openflowsheet.orchestrator.dynamic_policy import F7_DYNAMIC_V1, DynamicPolicy
from openflowsheet.units_v2.types import DiscreteState

type Vector = np.ndarray[Any, np.dtype[np.float64]]

Row = tuple[str, Callable[[Any, Any], Any], str | None]


def _row(build: Callable[[Any, Any], Any]) -> Any:
    return lambda x, o, p, a: build(x, p)


class SpecProblem:
    """`rows`: (id, builder of (x, p), the differential column or `None`). `refuses(x)` makes the
    evaluation refuse. Scales are 1 but where `scales` names a column (its row the same)."""

    model = None
    coordinates = ()
    exact_columns: frozenset[str] = frozenset()

    def __init__(
        self,
        variables: Sequence[str],
        rows: Sequence[Row],
        parameters: Mapping[str, float],
        kinds: Mapping[str, str] | None = None,
        lower: Mapping[str, float] | None = None,
        scales: Mapping[str, float] | None = None,
        refuses: Callable[[Mapping[str, float]], bool] = lambda x: False,
    ) -> None:
        kinds = kinds or {}
        self.pairs = tuple(
            DifferentialPair(name, column, "holdup", kinds.get(column, "amount"))
            for name, _, column in rows
            if column is not None
        )
        self.spec = ProblemSpec(
            label="FSR2-" + "c" * 12,
            variable_ids=tuple(variables),
            equations=tuple(
                EquationSpec(
                    name,
                    _row(build),
                    "algebraic" if column is None else "holdup_balance",
                )
                for name, build, column in rows
            ),
            parameter_ids=tuple(parameters),
            parameters=dict(parameters),
            differential_map=self.pairs,
            structure_sources=tuple(
                (role, "probe", "c" * 64) for role in ("compiler", "configuration", "data_lock")
            ),
        )
        self.compiled = dataclasses.make_dataclass("Compiled", ["spec", "points"])(self.spec, {})
        self._twin = compile_parametric_twin(self.spec, self.spec.parameter_ids)
        self.parameters = dict(parameters)
        self.variable_ids, self.row_ids = self.spec.variable_ids, self.spec.equation_ids
        column_scale = {v: (scales or {}).get(v, 1.0) for v in self.variable_ids}
        by_row = {name: column_scale[column] for name, _, column in rows if column is not None}
        self.scaling = Scaling(
            column=column_scale, row={r: by_row.get(r, 1.0) for r in self.row_ids}
        )
        self.row_tolerance = {r: 1e-10 * self.scaling.row[r] for r in self.row_ids}
        self.lower_bounds = dict(lower or {})
        self._refuses = refuses

    def set_values(self, values: Mapping[str, float]) -> None:
        assert values.keys() <= self.parameters.keys()
        self.parameters.update(values)

    def residual(self, x: Vector) -> tuple[float, ...]:
        if self._refuses({v: float(a) for v, a in zip(self.variable_ids, x, strict=True)}):
            raise DomainError("refused by the probe")
        return self._twin.residual(np.asarray(x, dtype=np.float64), self.parameters)

    def jacobian(self, x: Vector) -> Any:
        import scipy.sparse as sp

        m = self._twin.jacobian_x(np.asarray(x, dtype=np.float64), self.parameters)
        shape = (len(self.row_ids), len(self.variable_ids))
        return sp.csc_matrix((m.data, m.indices, m.indptr), shape=shape)

    def pattern(self) -> tuple[tuple[str, str], ...]:
        found = self.jacobian(np.ones(len(self.variable_ids))).tocoo()
        entries = zip(found.row, found.col, strict=True)
        return tuple((self.row_ids[r], self.variable_ids[c]) for r, c in entries)


def output(name: str, build: Callable[[Any, Any], Any], kind: str = "time") -> FunctionalOutput:
    return FunctionalOutput(name, "event", kind, lambda x, o, p, a: build(x, p))


def loop_problem(
    problem: Any,
    t_end: float,
    *,
    events: Sequence[Event] = (),
    outputs: Sequence[FunctionalOutput] = (),
    states: Sequence[DiscreteState] = (),
    inputs: Sequence[TimeInput] = (),
    volumes: Sequence[Volume] = (),
    balances: Sequence[Any] = (),
    policy: DynamicPolicy = F7_DYNAMIC_V1,
) -> RunProblem:
    spec = problem.compiled.spec
    dynamic = DynamicSpec(
        spec,
        spec.differential_map,
        tuple(states),
        tuple(events),
        tuple(outputs),
        tuple(inputs),
        InitialCondition("specified", {}),
        {},
        Horizon(0.0, t_end),
    )
    return RunProblem(problem, dynamic, policy, tuple(volumes), tuple(balances))


def opened(problem: Any, state: Mapping[str, float]) -> Opening:
    x = np.array([state[v] for v in problem.variable_ids], dtype=np.float64)
    return Opening(x, OpeningRecord("specified", "CONVERGED", (), ()))


def over_limit(result: RunResult, h: float) -> list[tuple[float, str, int]]:
    """The located events that took more than 12 + ceil(log2(h / tau_loc)) solves (R-1262), with
    tau_loc of an algebraic function in a step of the normal length `h`."""
    part = F7_DYNAMIC_V1.locator.c_loc_algebraic
    return [
        (group.t, name, solves)
        for group in result.groups
        for name, solves in group.solves
        if solves > 12 + math.ceil(math.log2(h / (part * (group.t + h))))
    ]


def with_band(policy: DynamicPolicy, band: float, c_loc: float) -> DynamicPolicy:
    """`policy` with the band of kind `time` and both c_loc."""
    locator = dataclasses.replace(policy.locator, c_loc_differential=c_loc, c_loc_algebraic=c_loc)
    floors = {**policy.event_floors, "time": band / 10.0}
    return dataclasses.replace(policy, event_floors=floors, locator=locator)


def _weights(h: float, ages: Sequence[float]) -> StepFormula:
    """x' at the end of the interpolant through the new state and the rows (Lagrange)."""
    p = [0.0, *(-h - age for age in ages)]
    w = []
    for j in range(1, len(p)):
        c = 1.0 / p[j]
        for i in range(1, len(p)):
            if i != j:
                c *= p[i] / (p[i] - p[j])
        w.append(c)
    return StepFormula(len(ages), h, -sum(w), tuple(w))


def bdf(order: int) -> Integrator:
    return Integrator(f"test.bdf{order}", "1", order, _weights)
