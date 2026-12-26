"""The start of a unit whose point `rx` is at chemical equilibrium (`std.gibbs_reactor`,
`std.equilibrium_reactor`; X13-spec 2.1).

The start is the unit's own solution at the start of its inlets, so that a wrong guess of the
composition never enters the flowsheet solve. With T specified on the outlet (`{derived: T}`), the
equilibrium at (T, p_spec) of a point with the unit's conserved rows on the detached model (never
compiled; ADR 0065 D8's Q1.R6 (2)) gives n_O and Ḣ_O, and Q = Ḣ_O - Ḣ_I; else the unit's point at
Ḣ_I + Q, Q the duty's specification or 0. A dormant outlet has the form's label, ĥ of the first
inlet. An equilibrium that is not found is the start's `DomainError`, which names it.

Of the reactors with declared reactions this module gives the extents: `start_extents`, and for a
`std.cstr` whose first solve failed `settled_extents` (X13-spec 3.2).
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np

from openflowsheet.application.v2_start_march import (
    STEADY,
    ExhaustedError,
    PointRates,
    coefficients,
    settled,
)
from openflowsheet.compile.spec import DomainError
from openflowsheet.material.model import (
    OutputRequest,
    PhasePolicy,
    StateInputs,
    StatePointRefusedError,
)
from openflowsheet.std.rate_law import rate_outputs
from openflowsheet.units_v2.compile import material_spec, point_id, unit_methods
from openflowsheet.units_v2.reacting import reacting_system

if TYPE_CHECKING:
    from openflowsheet.material.layout import ConnectionLayout
    from openflowsheet.material.model import MaterialModel, PointEvaluation
    from openflowsheet.units_v2.compile import UnitToCompile
    from openflowsheet.units_v2.types import UnitDeclaration

__all__ = ["TankInlet", "equilibrium_start", "settled_extents", "start_extents"]

_PH: Final = (("h", "specific_enthalpy"), ("P", "pressure"))
_TP: Final = (("T", "temperature"), ("P", "pressure"))


def equilibrium_start(
    problem: Any,
    unit: UnitToCompile,
    terms: Any,
    decl: UnitDeclaration,
    states: Mapping[str, tuple[float, ...]],
    fixed: Mapping[str, float],
    values: dict[str, float],
) -> dict[str, tuple[float, ...]]:
    """The outlet's state (module docstring); the extents and Q into `values`."""
    inlets, (outlet,) = unit.wiring.material["inlet"], unit.wiring.material["outlet"]
    *extents, duty = decl.owned_variables
    fed = [states[c.connection] for c in inlets]
    amounts = tuple(a for state in fed for a in state[:-2])
    total = [math.fsum(column) for column in zip(*(state[:-2] for state in fed), strict=True)]
    entering = math.fsum(_mass(c, s[:-2]) * s[-2] for c, s in zip(inlets, fed, strict=True))
    p, q = terms.parameters["p_spec"], fixed.get(duty, values.get(duty, 0.0))
    if not any(a > 0.0 for a in total):
        values.update({**dict.fromkeys(extents, 0.0), duty: q})
        return {outlet.connection: (*total, fed[0][-2], p)}
    mass = _mass(outlet, total)
    aim = None if duty in fixed else _temperature(problem, outlet.connection)
    if aim is None:
        point, h = point_id(terms.instance, "rx"), (entering + q) / mass
        inputs = (*amounts, h, p)
        problem.model.open(point, inputs)
        found = problem.model.evaluate(point, inputs)
    else:
        found = _at_temperature(problem.model.detached(), unit, terms.instance, (*amounts, aim, p))
        flow = float(found.values[0])
        h, q = flow / mass, flow - entering
    leaving = [math.fsum(column) for column in zip(*found.phase_amounts, strict=True)]
    names = unit.binding.ports["outlet"][0].carried
    change = {c: a - b for c, a, b in zip(names, leaving, total, strict=True)}
    values.update(zip(extents, unit.model.extents(change), strict=True))  # type: ignore[attr-defined]
    values[duty] = q
    return {outlet.connection: (*leaving, h, p)}


def start_extents(
    unit: UnitToCompile, terms: Any, fed: Mapping[str, float], hinted: Sequence[float] | None
) -> list[float]:
    """The extents a reactor with declared reactions starts at, `fed` its inlet amounts:
    `std.conversion_reactor`'s X n_I,key/(-ν_key); of a unit with rates 0, or, where the outlet has
    an `initialization_hint` with the state `hinted`, the least-squares ξ of its change."""
    reactions = [nu for _, nu in terms.reactions]
    if not terms.rates:
        key: str = unit.model.key  # type: ignore[attr-defined]
        return [terms.parameters["conversion"] * fed[key] / -nu[key] for nu in reactions]
    if hinted is None:
        return [0.0] * len(reactions)
    names = unit.binding.ports["outlet"][0].carried
    matrix = np.array([[nu.get(c, 0.0) for nu in reactions] for c in names])
    change = np.array([n - fed.get(c, 0.0) for c, n in zip(names, hinted, strict=False)])
    return [float(e) for e in np.linalg.lstsq(matrix, change, rcond=None)[0]]


@dataclass(frozen=True)
class TankInlet:
    """The inlets of a `std.cstr`: their amounts by component, the pressure of the outlet, and
    their enthalpy flow with the duty, which is specified where `held`."""

    amounts: Mapping[str, float]
    pressure: float
    flow: float
    held: bool


type _Spec = tuple[tuple[str, str], tuple[str, str]]


@dataclass(frozen=True)
class _Tank:
    """What fixes the outlet of a `std.cstr` beside its extents: the inlets' `amounts` by component
    in the outlet's order, the pressure, and `value` of the state `spec` (ĥ, or the specified T)."""

    amounts: tuple[float, ...]
    pressure: float
    spec: _Spec
    value: float


def settled_extents(
    problem: Any, unit: UnitToCompile, inlet: TankInlet, extents: Sequence[float]
) -> list[float]:
    """The second start of a `std.cstr` (X13-spec 3.2): the end of the tank's own start-up from
    `extents`, on a point of a detached model (never compiled), or `extents` where the march finds
    no steady state. How it ended goes to `problem.settling`, by instance."""
    amounts = tuple(inlet.amounts.get(c, 0.0) for c in unit.binding.ports["outlet"][0].carried)
    if not any(amounts):  # a dormant tank has no rate
        return list(extents)
    tank = _Tank(amounts, inlet.pressure, *_closure(problem, unit, amounts, inlet))
    start_up = _StartUp(problem.model.detached(), unit, tank)
    end = settled(start_up.rates, extents, sum(amounts))
    reason = "domain" if end.reason == STEADY and not start_up.opens(end.extents) else end.reason
    problem.settling[unit.binding.instance] = reason
    return list(map(float, end.extents)) if reason == STEADY else list(extents)


def _closure(
    problem: Any, unit: UnitToCompile, amounts: tuple[float, ...], inlet: TankInlet
) -> tuple[_Spec, float]:
    """What fixes the outlet's state during the start-up, a D2 spec and its value: the derived
    specification on the outlet where the duty is not specified, else ĥ."""
    (outlet,) = unit.wiring.material["outlet"]
    for s in () if inlet.held else problem.topology.specifications:
        spec = problem.compiled.derived.get(point_id(s.id, "xp"))
        if spec is not None and s.derived[1] == outlet.connection:
            return material_spec(spec), s.value
    return _PH, inlet.flow / _mass(outlet, amounts)


class _StartUp:
    """f(ξ) = V r(ξ) - ξ and df/dξ of `tank` at a point of `model`."""

    def __init__(self, model: MaterialModel, unit: UnitToCompile, tank: _Tank) -> None:
        (outlet,), reactions = unit.wiring.material["outlet"], unit.binding.reactions
        self.model, self.tank = model, tank
        self.volume: float = unit.model.volume  # type: ignore[attr-defined]
        self.pid = f"{unit.binding.instance}#settling"
        methods = unit_methods(unit, outlet.substreams[0].substream)
        symbols = model.state_point(
            self.pid,
            StateInputs(
                (tuple(outlet.variable_id(outlet.slots[i]) for i in _carried(outlet)),),
                (f"{self.pid}:{tank.spec[0][0]}", f"{self.pid}:P"),
            ),
            tank.spec,
            methods,
            PhasePolicy("method", "equilibrium"),
            OutputRequest(
                per_phase=(*(o for o in rate_outputs(reactions) if o != "T"), "n"),
                mixture=("T",),
            ),
        )
        self.range = model.composition(methods).provider.describe().domain["T"]
        held = tuple(symbols.outputs)
        slots = tuple(name.removesuffix(".n") for name in held if name.endswith(".n"))
        names = unit.binding.ports["outlet"][0].carried
        nu = coefficients(reactions, names)
        self.read = PointRates(reactions, names, nu, held, slots, tank.pressure)

    def rates(self, extents: Any) -> tuple[Any, Any]:
        amounts = np.array(self.tank.amounts) + self.read.nu @ extents
        if np.any(amounts < 0.0):
            raise ExhaustedError(f"{self.pid}: more of a component is used than there is")
        found = self._found((*map(float, amounts), self.tank.value, self.tank.pressure))
        low, high = self.range
        if not low <= found.temperature <= high or len(found.phase_amounts) > 1:
            raise DomainError(f"{self.pid}: no state with one phase in the method's range")
        along = np.array(found.jacobian)[:, : len(amounts)] @ self.read.nu
        rate, slope = self.read.with_slope(np.array(found.values), along, amounts)
        return self.volume * rate - extents, self.volume * slope - np.eye(len(rate))

    def _found(self, inputs: tuple[float, ...]) -> PointEvaluation:
        """The point at `inputs` in the phases it was last opened with; they are found anew only
        where those have no answer. An opening costs a phase search, and the march needs none."""
        if self.model.signature(self.pid) is not None:
            try:
                return self.model.evaluate(self.pid, inputs)
            except DomainError:
                pass
        self.model.open(self.pid, inputs)
        return self.model.evaluate(self.pid, inputs)

    def opens(self, extents: Any) -> bool:
        """Whether the state at `extents` opens, as the solve will open it, with one phase."""
        amounts = np.array(self.tank.amounts) + self.read.nu @ extents
        inputs = (*map(float, amounts), self.tank.value, self.tank.pressure)
        try:
            self.model.open(self.pid, inputs)
        except (DomainError, StatePointRefusedError):
            return False
        return len(self.model.signature(self.pid) or ()) == 1


def _temperature(problem: Any, outlet: str) -> float | None:
    """The T that a derived specification sets on `outlet`, if one does."""
    found = [s.value for s in problem.topology.specifications if s.derived == ("T", outlet)]
    return found[0] if found else None


def _at_temperature(
    model: MaterialModel, unit: UnitToCompile, instance: str, inputs: tuple[float, ...]
) -> PointEvaluation:
    """The unit's equilibrium at (T, P) on the detached `model`: its mixture `enthalpy_flow`."""
    inlets = unit.wiring.material["inlet"]
    methods = unit_methods(unit, inlets[0].substreams[0].substream)
    (request,) = unit.model.contribute(
        unit.model.declare(unit.binding), unit.wiring, None, "steady"
    ).state_points
    basis = request.basis or "elements"
    system = reacting_system(basis, unit.binding, model.components(methods))
    if isinstance(system, tuple):  # the compile has refused it before any start
        raise ValueError(f"{instance}: no conserved rows")
    pid = f"{instance}#start"
    model.state_point(
        pid,
        StateInputs(
            tuple(tuple(c.variable_id(c.slots[i]) for i in _carried(c)) for c in inlets),
            (f"{pid}:T", f"{pid}:P"),
        ),
        _TP,
        methods,
        PhasePolicy("method", "equilibrium"),
        OutputRequest(mixture=("enthalpy_flow",)),
        reacting=system,
    )
    model.open(pid, inputs)
    return model.evaluate(pid, inputs)


def _carried(layout: ConnectionLayout) -> tuple[int, ...]:
    return tuple(i for sub in layout.substreams for i in sub.carried)


def _mass(layout: ConnectionLayout, amounts: tuple[float, ...] | list[float]) -> float:
    masses = [m for sub in layout.substreams for m in sub.molar_masses]
    return math.fsum(m * n for m, n in zip(masses, amounts, strict=True))
