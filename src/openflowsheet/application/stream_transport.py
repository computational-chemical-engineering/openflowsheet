"""X17 registration decision 4 (ADR 0068 Amendment X17-A3, ADR 0019 Amendment 20): the phase
`transport` object of a stream table read with `transport=True`.

Output only, computed on read (decision 2 (e)): nothing here is stored, and no residual,
certificate or job number reads it. Each listed phase gains `{mu, lambda, D_ms}`; `mu` and
`lambda` are one cell each, `D_ms` a list of cells, one per component pair (i < j in the declared
order) with the pair's ids in `pair`. A cell is `{value, unit, kind, source}` or `{refused,
params}`: the value of the source its (item, family) routes to, evaluated at the phase's own
state (T, P and its mole fractions in provider order, `stream_table._Listed`), or that source's
typed refusal (registration §7).

**Routing** (ADR 0068 X17-A3; card `ofs-line07-x17-routing` A, X17 review ruling 3). A revision
declares no `sources` (ADR 0063 D5's method set has none on a v1 or a v2 revision yet), so the
table's own default applies, not D3's `compose.route_items`: μ and λ of a phase with one
component present (S-CP's rule, DECISION X17-WO3-3) to S-CP, of any other VAPOR or FLUID phase to
S-KG; Đ to S-KG (VAPOR, FLUID). A LIQUID mixture stays with S-CP, which refuses it
`transport_mixture_unsupported` (DECISION X17-FIX-6). There is no fallback: a source's refusal is
the cell (a pure fluid CoolProp does not know is `transport_component_unsupported`, never S-KG's
number). An (item, family) no source serves is the cell `property_not_provided(<provider>,
<item>@<FAMILY>)` (DECISION X17-WO3-1).

**Inputs.** The components' v2 records are the legacy importer's records of the revision's
record source (ADR 0061 D12; `records.importers.legacy.available_bytes`); S-KG's
`x17.*` parameters come from the shipped `x17-transport-v1` parameter set, matched by InChIKey.
A source that cannot be built here refuses each of its cells: `dependency_missing(<source>,
coolprop)` without CoolProp, `factory_unavailable(property_source, <source>)` for a CoolProp
other than the pinned build (DECISION X17-WO4-4), and `data_unavailable(<sha>)` when the record
file is not available here (an installed package ships only `resources.PACKAGED`; `<sha>` is the
committed legacy index's SHA of the first component's record, DECISION X17-FIX-1).
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from functools import partial
from itertools import combinations
from typing import Any, Final

import numpy as np
from numpy.typing import NDArray

from openflowsheet.messages import audit
from openflowsheet.methods.transport import coolprop, kinetic_gas
from openflowsheet.methods.transport.results import Refusal, Served

__all__ = ["ITEMS", "KINDS", "PARAMETER_SET", "SOURCES", "TransportCells", "route", "routes"]

#: The `vocab-v2` items of the object, in its member order.
ITEMS: Final = ("mu", "lambda", "D_ms")
#: Decision 2 (a): each item's kind and SI unit (`schemas/units.json`).
KINDS: Final[Mapping[str, tuple[str, str]]] = {
    "mu": ("dynamic_viscosity", "Pa s"),
    "lambda": ("thermal_conductivity", "W/(m K)"),
    "D_ms": ("diffusivity", "m2/s"),
}
#: The add-on sources, in stack order (registration decision 1).
SOURCES: Final = (coolprop.SOURCE_ID, kinetic_gas.SOURCE_ID)
#: The shipped parameter set S-KG reads (registration decision 3).
PARAMETER_SET: Final = "benchmarks/x17/x17-transport-v1.json"
_FAMILIES: Final = ("VAPOR", "LIQUID", "FLUID", "SOLID")

type Cell = dict[str, Any]


def routes(present: int) -> dict[str, str | None]:
    """`<item>@<FAMILY>` -> `route(item, family, present)` for every item and family."""
    return {
        f"{item}@{family}": route(item, family, present) for item in ITEMS for family in _FAMILIES
    }


def route(item: str, family: str, present: int) -> str | None:
    """The source `item` of a `family` phase with `present` components of nonzero fraction routes
    to, `None` where no source serves it: the table's default (module docstring, Routing)."""
    gas = family in kinetic_gas.PHASES
    if item == "D_ms":
        return kinetic_gas.SOURCE_ID if gas else None
    if gas and present != 1:
        return kinetic_gas.SOURCE_ID
    return coolprop.SOURCE_ID if family in coolprop.PHASES else None


def _refused(code: str, params: Mapping[str, Any]) -> Cell:
    if audit.auditor is not None:  # G15 (MSG-G3): an emitted code must have a catalogue entry
        audit.auditor.code(code, __name__)
    return {"refused": code, "params": dict(params)}


def _same(cell: Cell, column: int) -> Cell:
    del column
    return cell


def _cell(item: str, source: str, served: Served, column: int | None) -> Cell:
    refusal = served.refusals[0]
    if isinstance(refusal, Refusal):
        return _refused(refusal.code, refusal.params)
    value = served.values[0] if column is None else served.values[0, column]
    kind, unit = KINDS[item]
    return {"value": float(value), "unit": unit, "kind": kind, "source": source}


@dataclass
class TransportCells:
    """The `transport` objects of one stream table: its components in provider and declared
    order with their v2 records, the parameter sets S-KG matches, and the provider id a
    `property_not_provided` cell names. Each source is built once, on first use."""

    provider_id: str
    components: tuple[str, ...]
    declared: tuple[str, ...]
    records: Mapping[str, Mapping[str, Any]]
    parameter_sets: Sequence[Mapping[str, Any]]
    #: The refusal of every source's cells when the records are not available here, else `None`.
    unavailable: Cell | None = None
    _built: dict[str, Any] = field(default_factory=dict)

    def object(self, family: str, state: tuple[float, float], n: Sequence[float]) -> dict[str, Any]:
        """The phase's `transport` object at `state` (T, P) and amounts `n` (provider order)."""
        total = sum(n)
        fractions = np.array([[value / total for value in n]], dtype=np.float64)
        temperature = np.array([state[0]], dtype=np.float64)
        pressure = np.array([state[1]], dtype=np.float64)
        evaluated: dict[str, dict[str, Served] | Cell] = {}
        routed = routes(int(np.count_nonzero(fractions)))
        cells: dict[str, Any] = {}
        for item in ITEMS:
            source = routed[f"{item}@{family}"]
            if source is None:
                params = {"provider": self.provider_id, "property": f"{item}@{family}"}
                cells[item] = self._spread(item, _refused("property_not_provided", params))
                continue
            if source not in evaluated:
                evaluated[source] = self._evaluate(source, family, temperature, pressure, fractions)
            found = evaluated[source]
            if "refused" in found:
                cells[item] = self._spread(item, found)
            elif item == "D_ms":
                cells[item] = self._pairs(partial(_cell, item, source, found[item]))
            else:
                cells[item] = _cell(item, source, found[item], None)
        return cells

    def blocked(self, code: str, params: Mapping[str, Any]) -> dict[str, Any]:
        """The object of a phase whose properties are blocked: `code` in every cell."""
        refusal = _refused(code, params)
        return {item: self._spread(item, refusal) for item in ITEMS}

    def _spread(self, item: str, refusal: Any) -> Cell | list[Cell]:
        """One refusal as `item`'s cell: itself, or for `D_ms` the same in each pair's cell."""
        return self._pairs(partial(_same, refusal)) if item == "D_ms" else refusal

    def _pairs(self, cell: Callable[[int], Cell]) -> list[Cell]:
        """One cell per pair, declared order i < j; `cell(column)` with the source's column."""
        position = {ident: k for k, ident in enumerate(self.components)}
        columns = {pair: c for c, pair in enumerate(combinations(range(len(self.components)), 2))}
        listed = []
        for a, b in combinations(self.declared, 2):
            i, j = sorted((position[a], position[b]))
            listed.append({"pair": [a, b], **cell(columns[(i, j)])})
        return listed

    def _evaluate(
        self,
        source: str,
        family: str,
        temperature: NDArray[np.float64],
        pressure: NDArray[np.float64],
        fractions: NDArray[np.float64],
    ) -> dict[str, Served] | Cell:
        built = self._source(source)
        if isinstance(built, dict):
            return built
        found: dict[str, Served] = built.evaluate(family, temperature, pressure, fractions)
        return found

    def _source(self, source: str) -> Any:
        if self.unavailable is not None:
            return self.unavailable
        if source not in self._built:
            pairs = [(ident, self.records[ident]) for ident in self.components]
            try:
                if source == coolprop.SOURCE_ID:
                    self._built[source] = coolprop.CoolPropTransport(pairs)
                else:
                    parameters = kinetic_gas.parameters_from_records(pairs, self.parameter_sets)
                    self._built[source] = kinetic_gas.KineticGas(parameters)
            except ImportError:
                self._built[source] = _refused(
                    "dependency_missing", {"id": source, "extra": "coolprop"}
                )
            except RuntimeError:
                self._built[source] = _refused(
                    "factory_unavailable", {"kind": "property_source", "id": source}
                )
        return self._built[source]


def cells_for(
    record_source: str, provider_id: str, components: tuple[str, ...], declared: tuple[str, ...]
) -> TransportCells:
    """The `TransportCells` of a revision whose records come from the legacy file
    `record_source` (its importer profile's records, ADR 0061 D12); with that file not available
    here, every source's cells are `data_unavailable(<sha>)` (DECISION X17-FIX-1)."""
    from openflowsheet.records.importers import legacy  # noqa: PLC0415

    shipped = legacy.available_bytes(PARAMETER_SET)
    sets = [] if shipped is None else [json.loads(shipped)]
    profile = next(p for p in legacy.profiles() if p.file == record_source)
    data = legacy.available_bytes(profile.file)
    if data is None:
        entry = next(e for e in legacy.committed_index()["files"] if e["path"] == record_source)
        sha = next(
            r["sha256"]
            for r in entry["records"]
            if r["record_type"] == "component" and r["id"] == components[0]
        )
        refusal = _refused("data_unavailable", {"sha": sha})
        return TransportCells(provider_id, components, declared, {}, sets, unavailable=refusal)
    records: dict[str, Mapping[str, Any]] = {}
    for outcome in legacy.import_file(profile, data).records:
        if outcome.record["record_type"] == "component":
            records.setdefault(outcome.record["id"], outcome.record)
    return TransportCells(provider_id, components, declared, records, sets)
