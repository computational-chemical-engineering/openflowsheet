"""The outlets of a control volume whose phases leave apart: the drum of design note F7-refresh 3.7
(`docs/design/F7-rulings-R3.md` section 2, R-1261).

A unit reads a phase by a slot, and which phase has the slot is known at an opening only. So the
unit declares the rows (`separated_contents` of its manifest) and `Separation` writes them, as the
steady flash's routed rows are written. With R_q the phases that the opened assignment sends to the
outlet q, and S, H, V_q, N_i their amount, enthalpy, volume and component amounts, summed in routing
order; u the opening, c the capacity, V the volume and M_i the molar masses:

| Row | R_q not empty | valve shut | R_q empty |
| --- | --- | --- | --- |
| the level's | level - V_liquid / V | the same | level |
| `flow_row` | F - u c f | F | F |
| `route_<q>_<k>` | n_i - F N_i / S | n_i | n_i |
| `enthalpy_row` | h_q - H / sum(N_i M_i) | the same | h_q - h_inlet |

f is (P - P_q)/dp (`valve`), V_q/V times that (`valve_void`) or 1 (`pump`), by the choice in the
unit's `parameters`; V_liquid is of the phases that do not leave by the routing's `vapor`. A valve
is shut where its opening is a parameter equal to 0, or a signal whose controller is held at a limit
of 0: a row with one entry is solved exactly, so its flow is +0.0. The inlet of a label is the
unit's first.

`routed` gives the assignment from the phases the point is open at, at the state asked for, not from
a flash: a phase that opened at an event has nothing yet at the event's own state, and there a flash
answers the set before it. Family, character and density decide as in the steady flash
(`units_v2.routing`).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final, cast

import numpy as np

from openflowsheet.compile.spec import DomainError
from openflowsheet.material.vid import VariableId
from openflowsheet.methods.phase_model import LIQUID_LIKE_ABOVE
from openflowsheet.phase.labels import label
from openflowsheet.units_v2.compile import row_id
from openflowsheet.units_v2.routing import Phase, Routed, route

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.application.v2_dynamic import TimedProblem
    from openflowsheet.material.layout import ConnectionLayout
    from openflowsheet.units_v2.compile import UnitToCompile

    type Vector = npt.NDArray[np.float64]

__all__ = ["Separation", "separations"]

#: A row's value and its entries by column.
type Row = tuple[float, dict[int, float]]

#: The family whose slots the kernel tells apart by their character.
_SINGLE: Final = "FLUID"


@dataclass(frozen=True, slots=True)
class _Part:
    """What leaves by one outlet: S, H, V_q and N_i with their rows over the point's inputs."""

    s: float
    ds: Vector
    h: float
    dh: Vector
    v: float
    dv: Vector
    n: Vector
    dn: Vector


@dataclass(frozen=True, slots=True)
class _Quantity:
    """A parameter of the volume: its id and, where a signal gives it, the signal's column."""

    vid: str
    column: int | None

    def value(self, parameters: Mapping[str, float], x: Vector) -> float:
        return parameters[self.vid] if self.column is None else float(x[self.column])


@dataclass(frozen=True, slots=True)
class _Outlet:
    """An outlet's law, parameters, columns and rows (indices)."""

    law: str
    capacity: _Quantity
    opening: _Quantity
    flow: int
    pressure: int
    enthalpy: int
    #: (row, column) of each carried amount.
    amounts: tuple[tuple[int, int], ...]
    flow_row: int
    enthalpy_row: int


class Separation:
    """The rows of one unit instance (module docstring)."""

    def __init__(
        self, problem: TimedProblem, unit: UnitToCompile, declared: Mapping[str, Any]
    ) -> None:
        self._problem, self.instance = problem, unit.binding.instance
        self._owner = tuple(self.instance.split("/"))
        self._at = {name: k for k, name in enumerate(problem.variable_ids)}
        self._rows = {row: k for k, row in enumerate(problem.compiled.spec.equation_ids)}
        self._sunk = {s.sink: self._at[s.variable] for s in problem.topology.signals if s.sink}
        self._routed = problem.compiled.routed[self.instance]
        self.point = self._routed.point
        bound = problem.compiled.points[self.point]
        self._inputs = [self._at[name] for name in (*bound.amounts, *bound.spec_inputs)]
        self._volume = self._quantity(declared["volume"])
        self._dp = self._quantity(declared["dp_nominal"])
        self._pressure = self._column(declared["pressure"])
        self._level = self._column(declared["level"]["column"])
        self._level_row = self._row(declared["level"]["row"])
        inlet = problem.layouts[unit.inlets[0]]
        self._inlet = self._slot(inlet, "h")
        methods = problem.model.point_composition(self.point).key
        self._masses = np.array(problem.model.molar_masses(methods), dtype=float)
        self._outlets = {
            port: self._outlet(unit, port, declared["outlets"][port])
            for port, _ in self._routed.ports
        }

    def _quantity(self, name: str) -> _Quantity:
        vid = VariableId(self._owner, "p", (name,)).render()
        return _Quantity(vid, self._sunk.get(vid))

    def _column(self, name: str) -> int:
        return self._at[f"{self.instance}~{name}"]

    def _row(self, name: str) -> int:
        return self._rows[row_id(self.instance, name)]

    def _slot(self, layout: ConnectionLayout, field: str) -> int:
        (slot,) = (s for s in layout.slots if s.field == field)
        return self._at[layout.variable_id(slot)]

    def _outlet(self, unit: UnitToCompile, port: str, declared: Mapping[str, str]) -> _Outlet:
        layout = self._problem.layouts[unit.wiring.material[port][0].connection]
        amounts, model = dict(self._routed.ports)[port], cast(Any, unit.model)
        return _Outlet(
            model.parameters[declared["law"]],
            self._quantity(declared["capacity"]),
            self._quantity(declared["opening"]),
            self._column(declared["flow"]),
            self._slot(layout, "P"),
            self._slot(layout, "h"),
            tuple((self._rows[row], self._at[vid]) for row, vid in amounts),
            self._row(declared["flow_row"]),
            self._row(declared["enthalpy_row"]),
        )

    # -- which phase leaves where ------------------------------------------------------------------

    def routed(self, x: Vector) -> Routed:
        """The routing of the phases the point is open at, at `x` (module docstring)."""
        model = self._problem.model
        inputs = self._problem.point_inputs(self.point, x)
        found = model.evaluate(self.point, inputs)
        phases = []
        if found.phase_amounts:  # none without material
            for k, name in enumerate(model.signature(self.point) or ()):
                n = np.array(found.phase_amounts[k])
                rho = float(self._masses @ n) / (float(n.sum()) * found.phase_volumes[k])
                family, q = label(name).family, None
                if family == _SINGLE:
                    q = self._identified(found, k, float(x[self._pressure]))
                phases.append(Phase(name, family, _character(q), q, rho))
        return route(self._routed.routing, phases)

    def _identified(self, found: Any, k: int, pressure: float) -> float:
        """Slot `k`'s scalar of the identification rule (Q4.R9), at its held root."""
        n = np.array(found.phase_amounts[k])
        shares = tuple(float(v) for v in n / n.sum())
        model, name = self._problem.model, found.phase_models[k]
        read = model.phase_outputs(self.point, name, found.temperature, pressure, shares)
        if isinstance(read, str):
            raise DomainError(f"{self.point}: {read}")
        return float(dict(read)["character"][found.roots[k]])

    # -- the rows ----------------------------------------------------------------------------------

    def rows(self, x: Vector) -> dict[int, Row]:
        """Each row's value and entries at `x`, by row index; one evaluation of the point."""
        return self._written(x, self._parts(x))

    def pattern(self) -> dict[int, tuple[int, ...]]:
        """The columns of each row's entries: they depend on the opening, not on x."""
        count, row = len(self._masses), np.ones(len(self._inputs))
        whole = _Part(1.0, row, 1.0, row, 1.0, row, np.ones(count), np.ones((count, len(row))))
        assignment = self._problem.assignment(self.instance)
        parts = {
            port: whole if assignment is not None and assignment.port(port) else None
            for port in self._outlets
        }
        rows = self._written(np.ones(len(self._at)), parts)
        return {at: tuple(entries) for at, (_, entries) in rows.items()}

    def _parts(self, x: Vector) -> dict[str, _Part | None]:
        problem = self._problem
        found = problem.model.evaluate(self.point, problem.point_inputs(self.point, x))
        if not found.phase_amounts:  # no material
            return dict.fromkeys(self._outlets)
        slots = {name: k for k, name in enumerate(problem.model.signature(self.point) or ())}
        assignment = problem.assignment(self.instance)
        sent = {} if assignment is None else dict(assignment.ports)
        if slots.keys() != {phase for phases in sent.values() for phase in phases}:
            raise DomainError(f"{self.instance}: the assignment is not of the opened set")
        return {port: _part(found, [slots[p] for p in sent[port]]) for port in self._outlets}

    def _written(self, x: Vector, parts: Mapping[str, _Part | None]) -> dict[int, Row]:
        parameters = self._problem.parameters
        volume = self._volume.value(parameters, x)
        value, over = float(x[self._level]), np.zeros(len(self._inputs))
        liquid = False
        for port, part in parts.items():
            if part is not None and port != self._routed.routing.vapor:
                value, over, liquid = value - part.v / volume, over - part.dv / volume, True
        level = {self._level: 1.0}
        rows = {self._level_row: (value, self._entries(level, over) if liquid else level)}
        for port, outlet in self._outlets.items():
            part = parts[port]
            rows[outlet.enthalpy_row] = self._enthalpy(outlet, part, x)
            if part is None or self._shut(outlet.opening, parameters):
                alone = ((outlet.flow_row, outlet.flow), *outlet.amounts)
                rows |= {row: (float(x[column]), {column: 1.0}) for row, column in alone}
                continue
            rows[outlet.flow_row] = self._law(outlet, part, volume, x)
            for k, (row, column) in enumerate(outlet.amounts):
                rows[row] = self._amount(outlet.flow, column, part, k, x)
        return rows

    def _entries(self, own: Mapping[int, float], over_inputs: Vector) -> dict[int, float]:
        entries = dict(own)
        for column, value in zip(self._inputs, over_inputs, strict=True):
            entries[column] = entries.get(column, 0.0) + float(value)
        return entries

    def _shut(self, opening: _Quantity, parameters: Mapping[str, float]) -> bool:
        if opening.column is None:
            return parameters[opening.vid] == 0.0
        return self._problem.held_at_zero(self._problem.variable_ids[opening.column])

    def _amount(self, flow: int, column: int, part: _Part, k: int, x: Vector) -> Row:
        f, share = float(x[flow]), part.n[k] / part.s
        over: Any = -f * (part.dn[k] - share * part.ds) / part.s
        own = {column: 1.0, flow: -float(share)}
        return float(x[column]) - f * share, self._entries(own, over)

    def _enthalpy(self, outlet: _Outlet, part: _Part | None, x: Vector) -> Row:
        own = float(x[outlet.enthalpy])
        if part is None:
            return own - float(x[self._inlet]), {outlet.enthalpy: 1.0, self._inlet: -1.0}
        mass = float(self._masses @ part.n)
        h = part.h / mass
        over: Any = -(part.dh - h * (self._masses @ part.dn)) / mass
        return own - h, self._entries({outlet.enthalpy: 1.0}, over)

    def _law(self, outlet: _Outlet, part: _Part, volume: float, x: Vector) -> Row:
        parameters = self._problem.parameters
        opening = outlet.opening.value(parameters, x)
        capacity = outlet.capacity.value(parameters, x)
        dp = self._dp.value(parameters, x)
        valve = outlet.law != "pump"
        drop = float(x[self._pressure] - x[outlet.pressure]) / dp if valve else 1.0
        void = part.v / volume if outlet.law == "valve_void" else 1.0
        found = {outlet.flow: 1.0}
        if outlet.opening.column is not None:
            found[outlet.opening.column] = -capacity * void * drop
        if outlet.law == "valve_void":
            over: Any = np.zeros(len(self._inputs)) - opening * capacity * drop * part.dv / volume
            found = self._entries(found, over)
        if valve:
            slope = opening * capacity * void / dp
            found[outlet.pressure] = slope
            found[self._pressure] = found.get(self._pressure, 0.0) - slope
        return float(x[outlet.flow]) - opening * capacity * void * drop, found


def _character(q: float | None) -> str | None:
    if q is None:
        return None
    return "liquid_like" if q > LIQUID_LIKE_ABOVE else "vapour_like"


def _part(found: Any, slots: Sequence[int]) -> _Part | None:
    """The sum over `slots` of the point's evaluation `found`, `None` without one."""
    if not slots:
        return None
    n = [np.array(found.phase_amounts[k]) for k in slots]
    dn = [np.array(found.phase_amount_rows[k]) for k in slots]
    s, ds = [a.sum() for a in n], [d.sum(axis=0) for d in dn]

    def total(values: Any, rows: Any) -> tuple[float, Vector]:
        parts = list(zip(s, ds, slots, strict=True))
        value = sum(a * values[k] for a, _, k in parts)
        row: Any = sum(d * values[k] + a * np.array(rows[k]) for a, d, k in parts)
        return float(value), row

    h, dh = total(found.phase_enthalpies, found.phase_enthalpy_rows)
    v, dv = total(found.phase_volumes, found.phase_volume_rows)
    amounts: Any = sum(n)
    slopes: Any = sum(dn)
    over: Any = sum(ds)
    return _Part(float(sum(s)), over, h, dh, v, dv, amounts, slopes)


def separations(problem: TimedProblem) -> dict[str, Separation]:
    """By instance, the units whose manifest has `separated_contents`."""
    found = {}
    for unit in problem.units:
        declared = getattr(unit.model, "separated_contents", None)
        if declared is not None:
            found[unit.binding.instance] = Separation(problem, unit, declared)
    return found
