"""The `stream-table-v1` document of a v2-compiled run (ADR 0068, the amendment on v2 runs).

A v2 state stores no temperature, so `v2_reopen` rebuilds the run's evidence from the bundle and
the table reads the verifier's stream states (phase rule `st-phase-rule-v2`): a connection's T,
phases, amounts and phase enthalpies are those of the claimed state point it leaves
(`claimed_point`), of its routed port (`claimed_routed`) or of the method's unrestricted flash at
its (n, h, P) (`flash`: the verifier has no source for it, or did not verify it). A stream whose
producer has a point with another phase set than the recorded one gets no number that depends on
it. Its enthalpy flow is ṁ·h of the recorded state, as the verifier's energy check sums it.
Molar s, v and the character of a phase are the method's at the phase's (T, P, n) and held root.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final

import numpy as np

from openflowsheet import __version__
from openflowsheet.application.stream_table_records import (
    ENVELOPE_ROW,
    SCHEMA_VERSION,
    Absent,
    PhaseValues,
    Quantity,
    Record,
    StreamTableError,
    absent,
    closure,
    dormant_substream,
    fill_substream,
    phase_record,
    quote,
    substream_header,
)
from openflowsheet.application.v2_reopen import Reopened, compiled_bundle, reopened
from openflowsheet.compile.spec import DomainError
from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.model import StatePointRefusedError
from openflowsheet.material.point_eval import evaluate_state
from openflowsheet.methods.phase_model import LIQUID_LIKE_ABOVE, held_root
from openflowsheet.phase.labels import label
from openflowsheet.units_v2.energy import energy_variable_id
from openflowsheet.units_v2.signals import signal_variable_id
from openflowsheet.verify.stream_point import reflash, rendered_members

if TYPE_CHECKING:
    from openflowsheet.application.v2_compiled_run import V2Compilation
    from openflowsheet.records.stack import StoreStack
    from openflowsheet.verify.energy_check import UnitEnergy
    from openflowsheet.verify.v2_certificate import StreamSlots
    from openflowsheet.verify.verdict import CheckPolicy

__all__ = ["PHASE_RULE", "build", "from_bundle"]

PHASE_RULE: Final = "st-phase-rule-v2"
_SOURCES: Final = {"point": "claimed_point", "routed": "claimed_routed"}


@dataclass(frozen=True)
class _Slot:
    """One phase of a stream: its rendering, phase model, held root (`None` without a face),
    amounts (mol/s, the method's order) and molar enthalpy (J/mol)."""

    rendering: str
    model: str
    root: int | None
    n: tuple[float, ...]
    h: float


@dataclass(frozen=True)
class _Phases:
    """A stream's decided state: where it comes from, its T and phases, or why there are none."""

    source: str
    temperature: Quantity
    slots: tuple[_Slot, ...] = ()
    undecided: Absent | None = None


@dataclass(frozen=True)
class _Basis:
    """`stream_table.Basis` of one connection."""

    components: tuple[str, ...]
    declared: tuple[str, ...]
    molar_mass: Mapping[str, float]


class _Table:
    """One run's table over its reopened evidence."""

    def __init__(self, compilation: V2Compilation, run: Reopened, checks: Sequence[Any]) -> None:
        self.run = run
        self.evidence = run.evidence
        self.at = dict(zip(run.evidence.variable_ids, run.evidence.x, strict=True))
        self.model, self.provider = run.evidence.fresh_material()
        self.described = self.provider.describe()
        self.derived = {p.connection: p for p in run.certified.stream_points}
        self.context = EvaluationContext(run.evidence.method_id, self.described.data_sha256)
        self.rows = tuple(enumerate(checks))
        connections = compilation.parsed.document["connections"]
        self.connections: Mapping[str, Mapping[str, Any]] = {c["id"]: c for c in connections}
        self.ends = {
            s.connection: (self._end(s.connection, "from"), self._end(s.connection, "to"))
            for s in run.evidence.streams
        }
        self.flow = {s.connection: self._enthalpy_flow(s) for s in run.evidence.streams}

    def _end(self, connection: str, side: str) -> Mapping[str, Any]:
        found: Mapping[str, Any] = self.connections[connection][side]
        return found

    def _enthalpy_flow(self, stream: StreamSlots) -> float:
        """ṁ·h, in the arithmetic of the verifier's `StreamEnergy`."""
        mass_flow = 0.0
        for mass, amount in zip(stream.molar_masses, stream.amounts, strict=True):
            mass_flow += mass * self.at[amount]
        return mass_flow * self.at[stream.h]

    def quotes(self, keep: Callable[[Mapping[str, Any]], bool]) -> list[dict[str, Any]]:
        return [quote(index, row) for index, row in self.rows if keep(row)]

    # -- a stream --

    def phases(self, stream: StreamSlots) -> _Phases:
        """The phase rule (module docstring) for the flowing connection `stream`."""
        name = stream.connection
        source, point = self.run.certified.sources.get(name), self.derived.get(name)
        verified = source is not None and point is not None
        kind = _SOURCES[source.kind] if source is not None and verified else "flash"
        producer = self.ends[name][0].get("instance")
        if any(point_id.split("#")[0] == producer for point_id in self.run.changed):
            reason = absent("flash_failed", stream=name, status="phase_set_differs")
            return _Phases(kind, reason, undecided=reason)
        if source is None or point is None:
            return self._flashed(stream)
        claim = self.run.certified.claims[source.point]
        assert not isinstance(claim, str)  # a verified source has a claim
        slots = tuple(
            _Slot(rendering, slot.model, slot.root, member.n, member.h)
            for rendering, member in rendered_members(source.members)
            for slot in (claim.slots[member.index],)
        )
        return _Phases(kind, point.temperature, slots)

    def _flashed(self, stream: StreamSlots) -> _Phases:
        from openflowsheet.verify.stream_point import StreamPointInput  # noqa: PLC0415

        inputs = StreamPointInput(
            stream.connection,
            tuple(self.at[a] for a in stream.amounts),
            self.at[stream.h],
            self.at[stream.pressure],
            stream.substream,
        )
        try:
            _, found, signature = reflash(self.model, inputs)
        except (DomainError, StatePointRefusedError):
            reason = absent("flash_failed", stream=stream.connection, status="refused")
            return _Phases("flash", reason, undecided=reason)
        roots: Sequence[int | None] = found.roots or (None,) * len(signature)
        members = zip(
            signature,
            found.phase_models,
            roots,
            found.phase_amounts,
            found.phase_enthalpies,
            strict=True,
        )
        return _Phases("flash", found.temperature, tuple(_Slot(*member) for member in members))

    def _properties(
        self, slot: _Slot, name: str, temperature: float, pressure: float
    ) -> tuple[Quantity, Quantity, bool]:
        """`slot`'s molar s and v, and whether it is vapour (its family, or on a `single` method
        the closure character of its held root)."""
        offered = self.described.properties
        family = label(slot.rendering).family
        face = getattr(self.provider, "face", None)
        found: dict[str, float] = {}
        failed: str | None = None
        vapour = family == "VAPOR"
        if face is not None:
            at = (np.array([temperature]), np.array([pressure]), np.array([slot.n]))
            values = face.evaluate(slot.model, *at)
            root = held_root(values, slot.root or 0)
            if root is None:
                failed = "root_absent"
            else:
                found = {p: float(getattr(values, p).value[root, 0]) for p in ("s", "v")}
                if family == "FLUID":  # Π is NaN for a phase that is not a fluid's root
                    vapour = float(values.character[root, 0]) <= LIQUID_LIKE_ABOVE
        quantities: list[Quantity] = []
        for item in ("s", "v"):
            status = failed
            if item not in offered:
                missing = absent(
                    "property_not_provided", provider=self.described.provider_id, property=item
                )
                quantities.append(missing)
                continue
            if face is None:
                result = evaluate_state(
                    self.provider, slot.model, slot.n, temperature, pressure, (item,), self.context
                )
                if isinstance(result, str):
                    status = "refused"
                else:
                    found[item] = float(result.values[item])
            if status is not None:
                where = {"stream": name, "phase": slot.rendering, "property": item}
                quantities.append(absent("property_evaluation_failed", **where, status=status))
            elif math.isfinite(found[item]):
                quantities.append(found[item])
            else:
                quantities.append(absent("value_not_finite", subject=name, quantity=item))
        return quantities[0], quantities[1], vapour

    def _phase(
        self, basis: _Basis, name: str, slot: _Slot, temperature: float, pressure: float
    ) -> tuple[Record, PhaseValues]:
        s_value, v_value, vapour = self._properties(slot, name, temperature, pressure)
        found = label(slot.rendering)
        phase_id = {"family": found.family, "qualifier": found.qualifier, "ordinal": found.ordinal}
        properties = (sum(slot.n) * slot.h, s_value, v_value)
        return phase_record(basis, name, phase_id, slot.n, properties, vapour)

    def stream(self, stream: StreamSlots) -> dict[str, Any]:
        name = stream.connection
        n = tuple(self.at[a] for a in stream.amounts)
        pressure = self.at[stream.pressure]
        masses = dict(zip(stream.components, stream.molar_masses, strict=True))
        basis = _Basis(stream.components, stream.components, masses)
        convention = self.described.reference_convention
        source, target = (end.get("instance") for end in self.ends[name])
        record = Record(id=name, **{"from": source, "to": target})
        dormant = all(amount == 0.0 for amount in n)
        if dormant:
            record.put("T", absent("zero_flow", stream=name))
            substream = dormant_substream(basis, name, n, convention)
        else:
            state = self.phases(stream)
            record.put("T", state.temperature)
            substream = substream_header(basis, convention, state.source, near_boundary=False)
            t = state.temperature
            phases = [
                self._phase(basis, name, slot, t, pressure)
                for slot in state.slots
                if isinstance(t, float) and sum(slot.n) != 0.0
            ]
            fill_substream(substream, basis, name, n, phases, self.flow[name], state.undecided)
        substream.members["property_method"] = self.evidence.method_id
        record.put("P", pressure)
        record.members["dormant"] = dormant
        record.members["substreams"] = [substream.document()]
        rows = (f"stream_point.{name}",)
        record.members["checks"] = self.quotes(lambda row: row["id"] in rows)
        return record.document()

    # -- the energy summary --

    def unit(self, unit: UnitEnergy) -> dict[str, Any]:
        name = unit.unit
        model = next(u.model_id for u in self.evidence.units if u.instance == name)
        ports = [
            self._port(self.ends[s.connection][side], direction, s.connection, s.enthalpy_flow)
            for direction, side, streams in (
                ("inlet", 1, unit.inlets),
                ("outlet", 0, unit.outlets),
            )
            for s in streams
        ]
        duty, work = math.fsum(unit.duties), math.fsum(unit.works)
        h_in = math.fsum(s.enthalpy_flow for s in unit.inlets)
        h_out = math.fsum(s.enthalpy_flow for s in unit.outlets)
        quoted = self.quotes(
            lambda row: row["category"] == "energy_balance" and row["subject"] == name
        )
        record = Record(id=name, model=model, ports=ports, Q=duty, W=work, checks=quoted)
        record.put("H_in", h_in)
        record.put("H_out", h_out)
        undefined = absent("energy_balance_undefined", unit=name, model=model)
        record.put("closure", closure(duty, work, h_out, h_in, name) if quoted else undefined)
        return record.document()

    def _port(
        self, end: Mapping[str, Any], direction: str, connection: str, flow: float
    ) -> dict[str, Any]:
        entry = Record(port=end["port"], direction=direction, streams=[connection])
        entry.put("H_flow", flow)
        return entry.document()

    def overall(self) -> dict[str, Any]:
        """The flowsheet's boundary: the streams out of units without an inlet and into units
        without an outlet, and the balanced units' heat and work."""
        units = self.evidence.units
        feeds = [c for u in units if not u.inlets for c in u.outlets]
        products = [c for u in units if not u.outlets for c in u.inlets]
        balanced = self.run.certified.energy_units
        duty = math.fsum(q for u in balanced for q in u.duties)
        work = math.fsum(w for u in balanced for w in u.works)
        h_feeds = math.fsum(self.flow[c] for c in feeds)
        h_products = math.fsum(self.flow[c] for c in products)
        quoted = self.quotes(lambda row: row["id"] == ENVELOPE_ROW)
        record = Record(feeds=feeds, products=products, Q=duty, W=work, checks=quoted)
        record.put("H_feeds", h_feeds)
        record.put("H_products", h_products)
        record.put("closure", closure(duty, work, h_products, h_feeds, "flowsheet"))
        return record.document()

    def energy_connections(self) -> list[dict[str, Any]]:
        """Each heat or work connection's rate (W), positive from `from` to `to`."""
        return [
            {
                "id": c["id"],
                "definition": c["definition"],
                "from": dict(c["from"]),
                "to": dict(c["to"]),
                "value": self.at[energy_variable_id(c["id"], c["definition"])],
            }
            for c in self.evidence.energies
        ]

    def signals(self, kinds: Mapping[str, str]) -> list[dict[str, Any]]:
        """Each signal's value in the SI unit of its quantity kind."""
        return [
            {
                "id": c["id"],
                "quantity_kind": kinds[c["id"]],
                "from": dict(c["from"]),
                "to": dict(c["to"]),
                "value": self.at[signal_variable_id(c["id"])],
            }
            for c in self.evidence.signals
        ]


def build(
    compilation: V2Compilation,
    state: Mapping[str, Any],
    certificate: Mapping[str, Any],
    manifest: Mapping[str, Any],
    check_policy: CheckPolicy,
    source: Mapping[str, str | None],
) -> dict[str, Any]:
    """The document of the run of `compilation` recorded by `state`, `certificate` and
    `manifest`. Raises `StreamTableError` (`internal_error`) when they are inconsistent."""
    from openflowsheet.run.solution_state import inconsistencies_v2  # noqa: PLC0415

    reasons = inconsistencies_v2(state, certificate)
    if reasons:
        raise StreamTableError(
            "internal_error",
            "the bundle's solution state and certificate are inconsistent",
            reasons=list(reasons),
        )
    run = reopened(compilation, state, certificate, manifest["outcome"], check_policy)
    table = _Table(compilation, run, certificate["checks"])
    masses = {
        c: m
        for s in run.evidence.streams
        for c, m in zip(s.components, s.molar_masses, strict=True)
    }
    described = table.described
    kinds = {row.id: row.kind for row in compilation.topology.signals}
    return {
        "schema_version": SCHEMA_VERSION,
        "source": {
            "job_id": source.get("job_id"),
            "bundle_id": source.get("bundle_id"),
            "run_id": manifest["run_id"],
            "revision_id": compilation.parsed.document["revision_id"],
        },
        "state_sha256": state["state_sha256"],
        "certificate_id": certificate["certificate_id"],
        "verification_status": certificate["verification_status"],
        "judged_at": None,
        "basis": {
            "provider_id": described.provider_id,
            "implementation_sha256": described.implementation_sha256,
            "data_sha256": described.data_sha256,
            "convention": described.reference_convention,
            "record_source": "data-lock",
        },
        "evaluator": {"phase_rule": PHASE_RULE, "package_version": __version__},
        "components": [{"id": c, "molar_mass": m} for c, m in masses.items()],
        "streams": [table.stream(s) for s in run.evidence.streams],
        "energy": {
            "convention": described.reference_convention,
            "units": [table.unit(u) for u in run.certified.energy_units],
            "overall": table.overall(),
            "connections": table.energy_connections(),
        },
        "signals": table.signals(kinds),
    }


def from_bundle(
    root: Path,
    bundle_format: Any,
    source: Mapping[str, str | None] | None = None,
    store: StoreStack | None = None,
) -> dict[str, Any]:
    """The document of the bundle in `root` whose manifest declares `bundle_format`
    (`stream_table.from_bundle` calls it). Raises `StreamTableError`: `unsupported` for another
    format (`bundle_format_unsupported(<value>)`, ADR 0067 D5) and for what
    `v2_reopen.compiled_bundle` refuses, `internal_error` as `build` does."""
    from openflowsheet.run.bundle import read_artifact  # noqa: PLC0415
    from openflowsheet.run.manifest_v2 import BUNDLE_FORMAT  # noqa: PLC0415

    if bundle_format != BUNDLE_FORMAT:
        raise StreamTableError(
            "unsupported",
            f"bundle_format_unsupported({bundle_format})",
            bundle_format=str(bundle_format),
        )
    compilation, check_policy, manifest = compiled_bundle(root, store)
    return build(
        compilation,
        read_artifact(root, "solution-state.json"),
        read_artifact(root, "solution-certificate.json"),
        manifest,
        check_policy,
        source if source is not None else {"job_id": None, "bundle_id": None},
    )
