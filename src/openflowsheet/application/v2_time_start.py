"""Where the solve of a run in time starts at t0, and its opening (TX-design section 7).

    opening = opened(binding, given)      # `given`: `run_problem(binding)`

The first guess goes through the flowsheet as that of a steady solve does (`v2_compiled_run`), unit
by unit from the feeds. A unit that holds separated contents (`separated_contents` of its manifest)
starts from those: at a `specified` start they are the scenario's, a fill's at its T and P; at
`steady_at_t0` they are the vessel half full of each phase that its feed has with the duty in it, at
the geometric mean of the feed's pressure and the highest one it drains to. What the documents fix
or give, a specification or a held value, stands over any guess.

A guess decides only whether the solve converges, never which rows hold at its end.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import numpy as np

from openflowsheet.application import v2_compiled_run as route
from openflowsheet.application.v2_start_order import next_start
from openflowsheet.compile.spec import DomainError
from openflowsheet.dynamic.opening import (
    Opening,
    OpeningFailedError,
    OpeningRefusedError,
    open_run,
)
from openflowsheet.material.model import StatePointRefusedError
from openflowsheet.phase.types import FlashError
from openflowsheet.registry.tokens import Coded

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.application.v2_dynamic import DynamicBinding, TimedProblem
    from openflowsheet.dynamic.stepper import RunProblem

__all__ = ["StartRefusedError", "opened", "start_guess"]


class StartRefusedError(Exception):
    """No state at t0: `coded` says why."""

    def __init__(self, coded: Coded) -> None:
        super().__init__(f"{coded.code}({', '.join(coded.params.values())})")
        self.coded = coded


def opened(binding: DynamicBinding, given: RunProblem) -> Opening:
    """The state at t0 of `given`, the problem of `binding` as it was bound (`run_problem`). Raises
    `StartRefusedError`, also where the property kernel refuses a state of the solve."""
    condition = binding.spec.initial_condition
    held = None if condition.kind == "steady_at_t0" else dict(condition.values)
    pairs = binding.spec.differential_map
    try:
        start = start_guess(binding)
        return open_run(given.problem, pairs, binding.policy.solve, start, held)
    except (OpeningRefusedError, StatePointRefusedError) as error:
        raise StartRefusedError(error.coded) from error
    except route.V2RunRefusedError as error:
        raise StartRefusedError(error.refusals[0]) from error
    except OpeningFailedError as error:
        raise _not_converged(error.record.outcome) from error
    except (DomainError, FlashError) as error:
        raise _not_converged("EVALUATION_ERROR") from error


def _not_converged(outcome: str) -> StartRefusedError:
    return StartRefusedError(Coded("initial_solve_not_converged", {"outcome": outcome}))


def start_guess(binding: DynamicBinding) -> npt.NDArray[np.float64]:
    """A value for every variable of the problem, in its order (module docstring)."""
    problem: Any = binding.problem
    topology = problem.topology
    fixed = {s.target: s.value for s in topology.specifications}
    given = {**binding.spec.initial_condition.values, **binding.guess}
    values = {**dict.fromkeys(problem.variable_ids, 0.0), **given}
    states: dict[str, tuple[float, ...]] = {}
    declared = zip(topology.units, topology.terms, problem.compiled.contributed, strict=True)
    pending, at = list(declared), 0
    while pending:
        waiting = [terms for _, terms, _ in pending]
        known = values.keys() | fixed.keys()
        found = next_start(waiting, at, states, known, topology.energies, topology.specifications)
        if found is None:
            params = {"construct": "initializer:cycle", "foundation": "X26"}
            raise StartRefusedError(Coded("construct_unavailable", params))
        item, at = pending.pop(found), found
        contents = getattr(item[0].model, "separated_contents", None)
        if contents is None:
            route._start_unit(problem, item, states, fixed, values, frozenset())
        else:
            _Vessel(binding, item[0], contents).start(states, fixed, values)
    kept = {name: float(value) for name, value in fixed.items() if name in values}
    x = route._filled(problem, states, values)
    for name, value in {**kept, **given}.items():
        x[problem._position[name]] = value
    return route._signal_start(problem, route._TearSeeding(problem), x)


@dataclass(frozen=True, slots=True)
class _Slot:
    """A phase of the contents: its amounts, mol; h, J/mol, and v, m3/mol."""

    n: npt.NDArray[np.float64]
    h: float
    v: float


class _Vessel:
    """The start of one unit with separated contents."""

    def __init__(self, binding: DynamicBinding, unit: Any, contents: Mapping[str, Any]) -> None:
        self._problem: TimedProblem = binding.problem
        self._unit, self._contents = unit, contents
        self._name = unit.binding.instance
        self._steady = binding.spec.initial_condition.kind == "steady_at_t0"
        self._volume = next(v for v in binding.spec.holdups[self._name] if v.volume is not None)
        point = f"{self._name}#{contents['point']}"
        self._point, bound = point, self._problem.compiled.points[point]
        self._amounts, (self._h, self._p) = tuple(bound.amounts), bound.spec_inputs
        layout = self._problem.topology.layouts[next(iter(unit.outlets))]
        self._masses = np.array([m for s in layout.substreams for m in s.molar_masses])

    def start(
        self,
        states: dict[str, tuple[float, ...]],
        fixed: Mapping[str, float],
        values: dict[str, float],
    ) -> None:
        """Writes the contents and the unit's own variables into `values`, its outlets into
        `states`."""
        feeds = [states[name] for name in self._unit.inlets]
        fed = np.array([state[:-2] for state in feeds]).sum(axis=0)
        if self._steady:
            self._fill(feeds, fed, fixed, values)
        inputs = tuple(values[name] for name in (*self._amounts, self._h, self._p))
        phases = self._opened(inputs)
        vapor = self._ports(values, phases)
        space = self._problem.parameters[str(self._volume.volume)]
        level = 0.0
        for port, connection in self._outlets().items():
            slots = [phases[p] for p in vapor.get(port, ())]
            state = self._leaving(slots, phases, fed, values[self._h])
            if port != self._gas and slots:
                part = sum(float(slot.n.sum()) * slot.v for slot in slots) / space
                level = 1.0 if len(slots) == len(phases) else part
            pressure = fixed.get(self._pressure_of(connection), values[self._p])
            states[connection] = (*state, pressure)
            values[self._own(self._contents["outlets"][port]["flow"])] = float(
                sum(state[:-1])
            )  # without h
        values[self._own(self._contents["level"]["column"])] = level

    def _leaving(
        self,
        slots: list[_Slot],
        phases: Mapping[str, _Slot],
        fed: npt.NDArray[np.float64],
        h: float,
    ) -> tuple[float, ...]:
        """The amounts and the enthalpy of what goes out by the port of `slots`, which are some, all
        or none of the contents' `phases`. A port of some takes the share of `fed` that they have in
        the contents, at their own enthalpy; the other two have `h`, the contents'."""
        if not slots:
            return (*(0.0 for _ in fed), h)
        if len(slots) == len(phases):  # what comes in goes out by the one port
            return (*map(float, fed), h)
        total = sum(float(slot.n.sum()) for slot in phases.values())
        n = np.sum([slot.n for slot in slots], axis=0)
        out = float(fed.sum()) / total * n
        own = sum(float(slot.n.sum()) * slot.h for slot in slots) / float(self._masses @ n)
        return (*map(float, out), float(own))

    def _fill(
        self,
        feeds: list[tuple[float, ...]],
        fed: npt.NDArray[np.float64],
        fixed: Mapping[str, float],
        values: dict[str, float],
    ) -> None:
        """The contents of a steady guess (module docstring)."""
        entering = max(state[-1] for state in feeds)
        drains = [fixed.get(self._pressure_of(c), entering) for c in self._outlets().values()]
        pressure = math.sqrt(entering * max(drains))
        duty = fixed.get(self._own("Q[duty]"), 0.0)
        heat = sum(float(self._masses @ np.array(s[:-2])) * s[-2] for s in feeds) + duty
        specific = heat / float(self._masses @ fed)
        phases = self._opened((*map(float, fed), specific, pressure))
        space = self._problem.parameters[str(self._volume.volume)]
        each = space / len(phases) if phases else 0.0
        held = {
            name: _Slot(
                np.asarray(slot.n * (each / (float(slot.n.sum()) * slot.v))), slot.h, slot.v
            )
            for name, slot in phases.items()
        }
        amounts = sum((slot.n for slot in held.values()), np.zeros(len(fed)))
        enthalpy = sum(float(slot.n.sum()) * slot.h for slot in held.values())
        values.update(zip(self._volume.amounts, map(float, amounts), strict=True))
        values[self._h] = enthalpy / float(self._masses @ amounts)
        values[self._p] = pressure
        energy = f"{self._name}#{self._volume.cv}~U"
        if energy in values:
            values[energy] = enthalpy - pressure * space

    def _opened(self, inputs: tuple[float, ...]) -> dict[str, _Slot]:
        model = self._problem.model
        model.open(self._point, inputs)
        found = model.evaluate(self._point, inputs)
        rows = zip(found.phase_amounts, found.phase_enthalpies, found.phase_volumes, strict=True)
        slots = [_Slot(np.array(n), float(h), float(v)) for n, h, v in rows]
        return dict(zip(model.signature(self._point) or (), slots, strict=True))

    def _ports(
        self, values: Mapping[str, float], phases: Mapping[str, _Slot]
    ) -> dict[str, tuple[str, ...]]:
        """The phases that leave by each port, of the opened contents."""
        if not phases:
            return {}
        x = np.array([values[name] for name in self._problem.variable_ids])
        return dict(self._problem.phase_routing(self._name, x).assignment.ports)

    @property
    def _gas(self) -> str | None:
        routing = self._problem.compiled.routed[self._name].routing
        return None if routing is None else routing.vapor

    def _outlets(self) -> dict[str, str]:
        """The connection of each outlet port."""
        material = self._unit.wiring.material
        return {port: material[port][0].connection for port in self._contents["outlets"]}

    def _pressure_of(self, connection: str) -> str:
        layout = self._problem.topology.layouts[connection]
        return next(layout.variable_id(slot) for slot in layout.slots if slot.field == "P")

    def _own(self, field: str) -> str:
        return f"{self._name}~{field}"
