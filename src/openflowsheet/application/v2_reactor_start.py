"""The start of a unit whose point `rx` is at chemical equilibrium (`std.gibbs_reactor`,
`std.equilibrium_reactor`; X13-spec 2.1).

The start is the unit's own solution at the start of its inlets, so that a wrong guess of the
composition never enters the flowsheet solve. With T specified on the outlet (`{derived: T}`), the
equilibrium at (T, p_spec) of a point with the unit's conserved rows on the detached model (never
compiled; ADR 0065 D8's Q1.R6 (2)) gives n_O and Ḣ_O, and Q = Ḣ_O - Ḣ_I; else the unit's point at
Ḣ_I + Q, Q the duty's specification or 0. A dormant outlet has the form's label, ĥ of the first
inlet. An equilibrium that is not found is the start's `DomainError`, which names it.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Final

import numpy as np

from openflowsheet.material.model import OutputRequest, PhasePolicy, StateInputs
from openflowsheet.units_v2.compile import point_id, unit_methods
from openflowsheet.units_v2.reacting import reacting_system

if TYPE_CHECKING:
    from openflowsheet.material.layout import ConnectionLayout
    from openflowsheet.material.model import MaterialModel, PointEvaluation
    from openflowsheet.units_v2.compile import UnitToCompile
    from openflowsheet.units_v2.types import UnitDeclaration

__all__ = ["equilibrium_start", "start_extents"]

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
    unit: UnitToCompile, terms: Any, fed: Mapping[str, float], hinted: Mapping[str, float] | None
) -> list[float]:
    """The extents a reactor with declared reactions starts at, `fed` its inlet amounts:
    `std.conversion_reactor`'s X n_I,key/(-ν_key); of a unit with rates 0, or, where the outlet has
    an `initialization_hint` with the amounts `hinted`, the least-squares ξ of its change."""
    reactions = [nu for _, nu in terms.reactions]
    if not terms.rates:
        key: str = unit.model.key  # type: ignore[attr-defined]
        return [terms.parameters["conversion"] * fed[key] / -nu[key] for nu in reactions]
    if hinted is None:
        return [0.0] * len(reactions)
    matrix = np.array([[nu.get(c, 0.0) for nu in reactions] for c in hinted])
    change = np.array([n - fed.get(c, 0.0) for c, n in hinted.items()])
    return [float(e) for e in np.linalg.lstsq(matrix, change, rcond=None)[0]]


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
