"""The separating drum of design note F7-refresh 3.7 for any components and any method: the
level and the outlets' rows written per opening, from the phases of the point `contents`.

FINDING F7-WO6b-A: a unit's rows read a phase only by its slot and its total amount, so n_q,i =
F_q X_q,i has no form as a unit row for C > 1, and on a method with one family (`FLUID`, `FLUID.2`)
the phases cannot be told apart. The steady `std.flash` has its routed rows from the route
(`V2Problem._routed`), which knows the amounts of a flow. `DrumProblem` is what the route lacks for
the contents of a volume. With R_q the phases that leave by outlet q, S, H, V_q, N_i their amount,
enthalpy, volume and component amounts:

- `flow_<q>`: F_q - u c (P - P_q)/dp (`valve`), times V_q/V (`valve_void`), F_q - u c (`pump`);
- `route_<q>[i]`: n_q,i - F_q N_i/S; `h_<q>`: h_q - H/(sum N_i M_i); `level_state`: level - V_L/V;
- without a phase, or behind a closed valve, F_q and n_q,i stand alone in their rows, so they are
  exactly 0; without a phase h_q - h_in is the label row of `std.flash`'s form.

The lightest of two or more phases leaves by `vapor`, the others by `liquid`; one alone by `vapor`
when its molar volume is above 3e-4 m3/mol. That holds inside one step, and far from a critical
point only."""

from __future__ import annotations

import dataclasses
from collections.abc import Sequence
from typing import Any, Final

import numpy as np
import scipy.sparse as sp
from drum_units import OUTLETS, POINT

from openflowsheet.application.v2_dynamic import DynamicBinding, TimedProblem
from openflowsheet.orchestrator.dynamic_policy import F7_DYNAMIC_V1

#: Between a liquid's and a vapour's molar volume, m3/mol.
_LIGHT: Final = 3e-4

type Vector = np.ndarray[Any, np.dtype[np.float64]]
#: A row's value and its entries by column.
type Row = tuple[float, dict[int, float]]


@dataclasses.dataclass(frozen=True)
class _Part:
    """What leaves by one outlet: S, H, V and N_i with their rows over the point's inputs."""

    s: float
    ds: Vector
    h: float
    dh: Vector
    v: float
    dv: Vector
    n: Vector
    dn: Vector


class DrumProblem(TimedProblem):
    """`TimedProblem` of the documents with one drum, `name`."""

    name = "drum"

    def _setup(self) -> None:
        """The columns, once."""
        if hasattr(self, "_point"):
            return
        at, name = self.variable_ids.index, self.name
        point = self.compiled.points[f"{name}#{POINT}"]
        (unit,) = [u for u in self.topology.units if u.binding.instance == name]
        layouts = self.topology.layouts
        self._point = f"{name}#{POINT}"
        self._inputs = [at(v) for v in (*point.amounts, *point.spec_inputs)]
        self._own = {k: at(f"{name}~x[{k}]") for k in ("p", "level", "flow_vapor", "flow_liquid")}
        self._outer = {
            port: layouts[unit.wiring.material[port][0].connection] for port in ("inlet", *OUTLETS)
        }
        self._masses = np.array(self._outer["inlet"].substreams[0].molar_masses, dtype=float)
        self._laws = {port: unit.model.parameters[f"{port}_outlet"] for port in OUTLETS}
        self._sunk = {s.sink: at(s.variable) for s in self.topology.signals if s.sink}
        self._rows_at = {row: k for k, row in enumerate(self.compiled.spec.equation_ids)}

    def _slot(self, port: str, field: str) -> int:
        layout = self._outer[port]
        (slot,) = [s for s in layout.slots if s.field == field]
        return self.variable_ids.index(layout.variable_id(slot))

    def _amounts(self, port: str) -> list[int]:
        layout = self._outer[port]
        carried = layout.substreams[0].carried
        return [self.variable_ids.index(layout.variable_id(layout.slots[i])) for i in carried]

    def _parts(self, x: Vector) -> dict[str, _Part | None]:
        found = self.model.evaluate(self._point, self.point_inputs(self._point, x))
        volumes = found.phase_volumes
        order = sorted(range(len(volumes)), key=lambda k: -volumes[k])
        if len(order) == 1:
            light = order if volumes[0] > _LIGHT else []
        else:
            light = order[:1]
        routed = {"vapor": light, "liquid": [k for k in order if k not in light]}
        return {port: self._part(found, slots) for port, slots in routed.items()}

    @staticmethod
    def _part(found: Any, slots: Sequence[int]) -> _Part | None:
        if not slots:
            return None
        n = [np.array(found.phase_amounts[k]) for k in slots]
        dn = [np.array(found.phase_amount_rows[k]) for k in slots]
        s, ds = [a.sum() for a in n], [d.sum(axis=0) for d in dn]

        def total(values: Any, rows: Any) -> tuple[float, Vector]:
            value = sum(a * values[k] for a, k in zip(s, slots, strict=True))
            row = sum(
                d * values[k] + a * np.array(rows[k]) for a, d, k in zip(s, ds, slots, strict=True)
            )
            return value, row

        h, v = (
            total(found.phase_enthalpies, found.phase_enthalpy_rows),
            total(found.phase_volumes, found.phase_volume_rows),
        )
        return _Part(float(sum(s)), sum(ds), *h, *v, sum(n), sum(dn))

    def _parameter(self, name: str, x: Vector) -> tuple[float, int | None]:
        """A parameter's value and, where a signal gives it, the signal's column."""
        vid = f"{self.name}~p[{name}]"
        column = self._sunk.get(vid)
        return (self.parameters[vid], None) if column is None else (float(x[column]), column)

    def _separated(self, x: Vector, parts: dict[str, _Part | None] | None = None) -> dict[int, Row]:
        """Every row of the module docstring by its index; `parts` are those at `x`."""
        self._setup()
        parts, rows = parts or self._parts(x), {}
        volume, _ = self._parameter("volume", x)
        level, liquid = self._own["level"], parts["liquid"]
        rows["level_state"] = (
            float(x[level]) - (liquid.v / volume if liquid else 0.0),
            self._entries({level: 1.0}, None if liquid is None else -liquid.dv / volume),
        )
        for port in OUTLETS:
            rows |= self._outlet(port, parts[port], volume, x)
        return {self._rows_at[f"{self.name}.{row}"]: found for row, found in rows.items()}

    def _entries(self, own: dict[int, float], over_inputs: Vector | None) -> dict[int, float]:
        entries = dict(own)
        if over_inputs is not None:
            for column, value in zip(self._inputs, over_inputs, strict=True):
                entries[column] = entries.get(column, 0.0) + float(value)
        return entries

    def _outlet(self, port: str, part: _Part | None, volume: float, x: Vector) -> dict[str, Row]:
        flow, out_h = self._own[f"flow_{port}"], self._slot(port, "h")
        f, layout = float(x[flow]), self._outer[port]
        names = [f"route_{port}[{layout.slots[i].index[0]}]" for i in layout.substreams[0].carried]
        if len(names) == 1:
            names = [f"route_{port}"]
        opening, signal = self._parameter(f"{port}_opening", x)
        closed = part is None or (signal is None and opening == 0.0) or self._shut(signal)
        rows: dict[str, Row] = {}
        rows[f"flow_{port}"] = (
            (f, {flow: 1.0}) if closed or part is None else self._law(port, part, volume, x)
        )
        for k, (row, column) in enumerate(zip(names, self._amounts(port), strict=True)):
            n = float(x[column])
            if closed or part is None:
                rows[row] = (n, {column: 1.0})
                continue
            share = part.n[k] / part.s
            over = -f * (part.dn[k] - share * part.ds) / part.s
            rows[row] = (n - f * share, self._entries({column: 1.0, flow: -share}, over))
        if part is None:
            into = self._slot("inlet", "h")
            rows[f"h_{port}"] = (float(x[out_h] - x[into]), {out_h: 1.0, into: -1.0})
        else:
            mass = float(self._masses @ part.n)
            h = part.h / mass
            over = -(part.dh - h * (self._masses @ part.dn)) / mass
            rows[f"h_{port}"] = (float(x[out_h]) - h, self._entries({out_h: 1.0}, over))
        return rows

    def _shut(self, signal: int | None) -> bool:
        """The signal holds the opening at 0: its controller is at a lower limit of 0."""
        if signal is None:
            return False
        name = self.variable_ids[signal]
        return any(r.target == name and r.limit == 0.0 for r in self._regime_rows.values())

    def _law(self, port: str, part: _Part, volume: float, x: Vector) -> Row:
        own, kind = self._own, self._laws[port]
        flow, pressure, outer = own[f"flow_{port}"], own["p"], self._slot(port, "P")
        opening, signal = self._parameter(f"{port}_opening", x)
        capacity, _ = self._parameter(f"{port}_capacity", x)
        dp, _ = self._parameter("dp_nominal", x)
        drop = 1.0 if kind == "pump" else float(x[pressure] - x[outer]) / dp
        void = part.v / volume if kind == "valve_void" else 1.0
        entries = {flow: 1.0}
        if signal is not None:
            entries[signal] = -capacity * void * drop
        if kind != "pump":
            entries |= {outer: opening * capacity * void / dp}
        over = np.zeros(len(self._inputs))
        if kind == "valve_void":
            over -= opening * capacity * drop * part.dv / volume
        found = self._entries(entries, over if kind == "valve_void" else None)
        if kind != "pump":
            found[pressure] = found.get(pressure, 0.0) - opening * capacity * void / dp
        return float(x[flow]) - opening * capacity * void * drop, found

    def residual(self, x: Vector) -> tuple[float, ...]:
        found = list(super().residual(x))
        for at, (value, _) in self._separated(x).items():
            found[at] = value
        return tuple(found)

    def jacobian(self, x: Vector) -> sp.csc_matrix:
        found, rows = super().jacobian(x).tocoo(), self._separated(x)
        kept = ~np.isin(found.row, list(rows))
        cells = [(at, j, v) for at, (_, entries) in rows.items() for j, v in entries.items()]
        row, column, data = (list(part) for part in zip(*cells, strict=True))
        return sp.csc_matrix(
            (
                np.concatenate([found.data[kept], data]),
                (np.concatenate([found.row[kept], row]), np.concatenate([found.col[kept], column])),
            ),
            shape=found.shape,
        )

    def point_inputs(self, point: str, x: Vector) -> tuple[float, ...]:
        found = super().point_inputs(point, x)
        self._read = {**getattr(self, "_read", {}), point: found}
        return found

    def pattern(self) -> tuple[tuple[str, str], ...]:
        """The entries of `_separated`: they depend on the phases that are there, not on x."""
        self._setup()
        count, inputs = len(self._masses), len(self._inputs)
        row = np.ones(inputs)
        whole = _Part(1.0, row, 1.0, row, 1.0, row, np.ones(count), np.ones((count, inputs)))
        parts: dict[str, _Part | None] = dict.fromkeys(OUTLETS, whole)
        if len(self.model.signature(self._point) or ()) == 1:
            volumes = self.model.evaluate(self._point, self._read[self._point]).phase_volumes
            parts["liquid" if volumes[0] > _LIGHT else "vapor"] = None
        rows = self._separated(np.ones(len(self.variable_ids)), parts)
        ids = self.compiled.spec.equation_ids
        own = {ids[at] for at in rows}
        kept = [entry for entry in super().pattern() if entry[0] not in own]
        return *kept, *((ids[at], self.variable_ids[j]) for at, (_, e) in rows.items() for j in e)


def separated(found: DynamicBinding) -> DynamicBinding:
    """The binding with its problem's outlet rows written per opening."""
    old: Any = found.problem
    problem = DrumProblem(
        old.compiled, old.model, old.topology, F7_DYNAMIC_V1.solve, timed=old.timed
    )
    problem.set_values(old.values)
    return dataclasses.replace(found, problem=problem)
