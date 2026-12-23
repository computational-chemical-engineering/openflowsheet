"""ST: the stream table and energy summary of a run, computed on read (ADR 0068).

`build` derives the `stream-table-v1` document from a run bundle's four members (the revision,
the solution state, the certificate and the run manifest) and a fresh provider of the revision's
basis; `from_bundle` reads those members from a bundle directory and resolves the provider. The
document is a report: it enters no identity, writes nothing, and holds no state between calls
(design note `docs/design/ST-stream-table.md` C-1, C-8).

Every per-stream value follows the note's §4: the phase rule `st-phase-rule-v1` (§4.2; foundation
rulings Q1.R11, Q1.R12, Q4.R11, Q4.R12), the property calls and formulas (§4.3; Q2.R11, Q4.R10),
the quoted checks (§4.4) and the energy summary at the stored state (§4.5). Where the report and
the verifier decide the same phases, the provider calls and the arithmetic are the verifier's, in
its order, so the enthalpy flows agree bitwise (D3). A value that cannot be given is `null` with a
typed reason in its object's `absent` map, and a quantity is `null` iff it has such an entry (D6).
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Any, Final

from openflowsheet import __version__
from openflowsheet.application.stream_table_records import (
    CODES,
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
    finite,
    phase_record,
    product,
    quote,
    quotient,
    substream_header,
    total_of,
)
from openflowsheet.compiled import EvaluationContext
from openflowsheet.models import duty_id, flow_id, pressure_id, temperature_id
from openflowsheet.models.revision_flowsheet import (
    InstanceView,
    RevisionError,
    RevisionView,
    component_basis,
    lowered_document,
    parse_revision,
)
from openflowsheet.models.syn001.pump import work_id
from openflowsheet.models.thermal.state import liquid_id, vapor_id
from openflowsheet.thermo import (
    FlashRequest,
    Phase,
    PropertyProvider,
    PropertyRequest,
    StreamState,
)
from openflowsheet.units.display import DisplayUnits, display_item
from openflowsheet.verify import column
from openflowsheet.verify.flowsheet_rows import (
    EXTERNAL_DUTY_MODELS,
    FEED_MODELS,
    PRODUCT_MODELS,
    STAGED_DUTY_MODELS,
    WORK_MODELS,
)

if TYPE_CHECKING:
    from openflowsheet.application.stream_transport import TransportCells
    from openflowsheet.models.lifted import LiftedSplit
    from openflowsheet.records.stack import StoreStack

__all__ = [
    "CODES",
    "SCHEMA_VERSION",
    "StreamTableError",
    "absent",
    "build",
    "displayed",
    "from_bundle",
]

#: §4.2's phase rule, named in every document's header.
PHASE_RULE: Final = "st-phase-rule-v1"
#: Q4.R12 (b) (i): a flashed substream with a listed minority fraction at or below this is
#: flagged `flash_near_phase_boundary`.
TAU_BETA: Final = 1e-8
#: Q4.R12 (b) (ii): the `independent_split` reasons for which the verifier could not recompute the
#: stream by a fresh flash.
DEGENERATE_REASONS: Final = frozenset({"temperature_degenerate", "fresh_flash_unresolved"})
#: The registered family order phases are listed in (Q4.R11 (a)).
FAMILY_ORDER: Final = ("VAPOR", "LIQUID", "FLUID", "SOLID")
#: Q4.R10 (a): the vapour group of v1.
VAPOUR_GROUP: Final = frozenset({"VAPOR"})
#: The certificate categories quoted on a stream (§4.4).
STREAM_CATEGORIES: Final = frozenset({"phase_admissibility", "independent_split"})
#: The bundle members `build` reads (§4.1), in the order `from_bundle` looks for them.
MANIFEST: Final = "run-manifest.json"
ARTIFACTS: Final = ("revision.json", "solution-state.json", "solution-certificate.json")
#: The route the run recorded (`run/bundle.py`'s `SOLVE_PATH_NAME`), read when the bundle has it.
SOLVE_PATH: Final = "solve-path.json"


# -- inputs (§4.1) --------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Inputs:
    view: RevisionView
    state: Mapping[str, float]
    certificate: Mapping[str, Any]
    provider: PropertyProvider
    context: EvaluationContext
    provider_id: str
    #: Provider order: every provider call and every accumulation.
    components: tuple[str, ...]
    #: Declared order: every output array, filled by component id.
    declared: tuple[str, ...]
    molar_mass: Mapping[str, float]
    declared_phase: Mapping[str, Phase | None]
    #: The certificate's rows with their `checks` index.
    rows: tuple[tuple[int, Mapping[str, Any]], ...]
    #: Instance id -> the unit id its state variables and certificate rows carry.
    unit_ids: Mapping[str, str]
    #: R1′ (ruling 5): stream -> its heater-style lifted split (`verify_revision`'s list), for the
    #: splits whose own row `independent_split.<U>.<S>` is `not_applicable` for a reason in
    #: `DEGENERATE_REASONS`: the verifier read the carried split and did not flash.
    lifted: Mapping[str, LiftedSplit]
    #: Ruling 5: the streams the verifier's `unlifted` set holds, read off its own reason
    #: `temperature_degenerate_unlifted(<S>)`; they get no number.
    unlifted: frozenset[str]
    #: ADR 0068 Amendment X17-A3: each listed phase's `transport` object, when requested.
    transport: TransportCells | None = None


def _declared_phases(view: RevisionView) -> dict[str, Phase | None]:
    """Each stream's phase as its producer's outlet port declares it, `None` otherwise:
    `verify.forms.declared_phases`' rule (note §4.1)."""
    phases: dict[str, Phase | None] = dict.fromkeys(view.streams)
    for instance in view.instances:
        for port, streams in instance.ports.items():
            if instance.directions.get(port) != "outlet":
                continue
            for stream in streams:
                phases[stream] = instance.phases.get(port)
    return phases


def _inputs(
    revision: Mapping[str, Any],
    state_doc: Mapping[str, Any],
    certificate: Mapping[str, Any],
    provider: PropertyProvider,
    route: str | None,
) -> _Inputs:
    from openflowsheet.run.solution_state import inconsistencies  # noqa: PLC0415

    # The report reads no pin, so the revision is read without its specifications, as the legacy
    # binder reads it (`application.binding`): a `free` or `guess` specification of a legacy-route
    # revision is not refused, and nothing the report reads depends on one.
    # ADR 0062 D12: a v2 revision is read as its lowering, as the binder read it.
    try:
        revision = lowered_document(revision)
        view = parse_revision({**revision, "specifications": []})
        basis = component_basis(revision)
    except RevisionError as error:
        raise StreamTableError(
            "internal_error", f"the bundle's revision does not parse: {error.code}"
        ) from error
    reasons = inconsistencies(state_doc, certificate)
    if reasons:
        raise StreamTableError(
            "internal_error",
            "the bundle's solution state and certificate are inconsistent",
            reasons=list(reasons),
        )
    checks = certificate.get("checks", [])
    degenerate = frozenset(
        row["id"]
        for row in checks
        if row.get("category") == "independent_split"
        and row.get("result") == "not_applicable"
        and row.get("reason") in DEGENERATE_REASONS
    )
    unit_ids = _unit_ids(revision, view, route)
    lifted = (
        {
            stream: split
            for stream, split in _heater_style_splits(view).items()
            if f"independent_split.{unit_ids[split.unit]}.{split.stream}" in degenerate
        }
        if degenerate
        else {}
    )
    row_reasons = {row.get("reason") for row in checks}
    unlifted = frozenset(
        stream
        for stream in view.streams
        if f"temperature_degenerate_unlifted({stream})" in row_reasons
    )
    return _Inputs(
        view=view,
        state={name: float(value) for name, value in state_doc["variables"].items()},
        certificate=certificate,
        provider=provider,
        context=EvaluationContext(
            model_version=certificate["model_version"],
            constants_sha256=certificate["constants_sha256"],
            phase_signature=None,
        ),
        provider_id=provider.describe().provider_id,
        components=view.components,
        declared=view.input_mapping.declared_components or view.components,
        molar_mass={c: float(basis.molecular_weights[c]) for c in view.components},
        declared_phase=_declared_phases(view),
        rows=tuple(enumerate(checks)),
        unit_ids=unit_ids,
        lifted=lifted,
        unlifted=unlifted,
    )


def _heater_style_splits(view: RevisionView) -> dict[str, LiftedSplit]:
    """R1′: each heater-style lifted split by its stream. The list is `verify_revision`'s
    (`verify/certificate.py`), from the parsed revision; `staged` is omitted, since a stage key
    is never a flowsheet stream. Heater-style is the verifier's `degeneracy` test: the instance
    lacks the `vapor` + `liquid` port pair."""
    from openflowsheet.orchestrator.splits import lifted_splits  # noqa: PLC0415

    instances = {instance.unit_id: instance for instance in view.instances}
    splits = lifted_splits(
        [(i.unit_id, i.model_id, i.wiring) for i in view.instances], view.components
    )
    return {
        split.stream: split
        for split in splits
        if not ("vapor" in instances[split.unit].ports and "liquid" in instances[split.unit].ports)
    }


def _unit_ids(revision: Mapping[str, Any], view: RevisionView, route: str | None) -> dict[str, str]:
    """Each instance's id in the state and the certificate.

    On the revision routes an instance names its own variables and rows. On `legacy_eo` the state
    and certificate name the units of the SYN-001 flowsheet (`U-HEAT`); each is the instance the
    legacy binder matched to it by stream topology (`application.binding`), read back from that
    binder's own match. Stream ids are the revision's on every route.

    `route` is the bundle's recorded `solve_path` (`solve-path.json`), which a rerun follows (ST
    review S4). Without one the route is inferred: a revision with a specification that is not
    `fixed` can only have been solved on `legacy_eo`.
    """
    own = {instance.unit_id: instance.unit_id for instance in view.instances}
    if route is None:
        on_legacy = not all(
            entry.get("role") == "fixed" for entry in revision.get("specifications") or ()
        )
    else:
        on_legacy = route == "legacy_eo"
    if not on_legacy:
        return own
    from openflowsheet.application.binding import bind_revision  # noqa: PLC0415

    binding = bind_revision(revision)
    if binding is None:
        raise StreamTableError(
            "internal_error", "a legacy-route revision no longer binds on the legacy binder"
        )
    legacy = {instance: unit for unit, instance in binding.graph.instance_ids.items()}
    return {instance: legacy.get(instance, instance) for instance in own}


def _quotes(inputs: _Inputs, keep: Callable[[Mapping[str, Any]], bool]) -> list[dict[str, Any]]:
    return [quote(index, row) for index, row in inputs.rows if keep(row)]


# -- the phases of one substream (§4.2, §4.3) -----------------------------------------------------


@dataclass(frozen=True)
class _Listed:
    """One listed phase: its family, its amounts in provider order and the state its properties
    are requested at."""

    family: Phase
    n: tuple[float, ...]
    evaluated_at: StreamState


@dataclass(frozen=True)
class _Decision:
    source: str
    phases: tuple[_Listed, ...]
    #: Why every property-derived quantity is absent (a failed flash or `Tsat`), else `None`.
    blocked: Absent | None = None
    #: Why the phase list itself is undecided (a failed flash), else `None`.
    undecided: Absent | None = None
    near_boundary: bool = False
    #: R1′: a per-component `H_p` is accumulated from 0.0, as the verifier's `_phase_enthalpy`
    #: sums it; otherwise Python `sum`, as `checks.enthalpy_flow` sums it (D1-1).
    accumulate: bool = False


def _listed(family: Phase, n: tuple[float, ...], at: StreamState) -> tuple[_Listed, ...]:
    """Q4.R11 (a): listed iff the amount is `!= 0.0`, of either sign, never clamped."""
    return (_Listed(family, n, at),) if sum(n) != 0.0 else ()


def _carried_split(inputs: _Inputs, name: str, st: StreamState) -> _Decision:
    """R1 (Q1.R12): both phases at `(T_sat(P), P)`, `T_sat` the verifier's."""
    if len(inputs.components) != 1:
        raise StreamTableError(
            "internal_error",
            f"stream {name} carries a saturated split over {len(inputs.components)} components",
        )
    provider, pressure = inputs.provider, st.pressure
    t_lo = float(provider.describe().domain["T"][0])
    result = provider.evaluate_phase(
        PropertyRequest(StreamState((1.0,), t_lo, pressure), "LIQUID", ("Tsat",)), inputs.context
    )
    blocked: Absent | None = None
    t_sat = math.nan
    if result.status != "ok":
        blocked = absent(
            "property_evaluation_failed",
            stream=name,
            phase="LIQUID",
            property="Tsat",
            status=str(result.status),
        )
    else:
        t_sat = float(result.values["Tsat"])
        if not math.isfinite(t_sat):
            blocked = absent("value_not_finite", subject=name, quantity="Tsat")
    at = StreamState((1.0,), t_sat, pressure)
    vapor, liquid = inputs.state[vapor_id(name)], inputs.state[liquid_id(name)]
    phases = (*_listed("VAPOR", (vapor,), at), *_listed("LIQUID", (liquid,), at))
    return _Decision("carried_split", phases, blocked=blocked)


def _carried_lifted_split(inputs: _Inputs, split: LiftedSplit) -> _Decision:
    """R1′: the stored lifted split, both phases at the split's `(T, P)`, as the verifier's
    `degeneracy` reads it where it could not flash. Nothing is flashed, so the substream is not
    flagged; the quoted `independent_split` row says why."""
    state = inputs.state
    at_t, at_p = state[split.temperature], state[split.pressure]
    vapor = tuple(state[column] for column in split.vapor)
    liquid = tuple(state[column] for column in split.liquid)
    phases = (
        *_listed("VAPOR", vapor, StreamState(vapor, at_t, at_p)),
        *_listed("LIQUID", liquid, StreamState(liquid, at_t, at_p)),
    )
    return _Decision("carried_lifted_split", phases, accumulate=True)


def _flash(inputs: _Inputs, name: str, st: StreamState) -> _Decision:
    """R3 (Q4.R12): one TP flash at the stream's own `(n, T, P)`, no snap."""
    result = inputs.provider.flash(FlashRequest(state=st), inputs.context)
    if result.status != "ok":
        reason = absent("flash_failed", stream=name, status=str(result.status))
        return _Decision("flash", (), blocked=reason, undecided=reason)
    outlets: tuple[tuple[Phase, StreamState | None], ...] = (
        ("VAPOR", result.vapor),
        ("LIQUID", result.liquid),
    )
    phases: list[_Listed] = []
    for family, outlet in outlets:
        if outlet is not None:
            at = StreamState(outlet.n, st.temperature, st.pressure)
            phases += _listed(family, tuple(outlet.n), at)
    return _Decision("flash", tuple(phases), near_boundary=_near_boundary(inputs, name, phases))


def _near_boundary(inputs: _Inputs, name: str, phases: Sequence[_Listed]) -> bool:
    """Q4.R12 (b) (i): a listed minority fraction `≤ τ_β`. A minority fraction whose quotient is
    not finite is flagged: the decision near it is not known to agree. Q4.R12 (b) (ii), a
    degeneracy `independent_split` row, stays withdrawn (design-lane confirmations, ruling 3): a
    stream whose own split's row is one is decided by R1′, and a products-style row on a drum's
    inlet judges the inlet at the drum's `(T, P)`, while the verifier flashed it at its own."""
    if len(phases) >= 2:
        amounts = [sum(phase.n) for phase in phases]
        total = 0.0
        for amount in amounts:
            total += amount
        fraction = quotient(min(abs(a) for a in amounts), total, name, "minority_fraction")
        if isinstance(fraction, Absent) or fraction <= TAU_BETA:
            return True
    return False


def _decide(inputs: _Inputs, name: str, st: StreamState) -> _Decision:
    """§4.2's rule, in its order: R0 is decided by the caller, then R1, R1′, R2, R3.

    R1′ (the ST review's M1, keyed by ruling 5): a stream whose heater-style split's own row is a
    degeneracy row reads the carried split, as the verifier did. A stream the verifier's
    `unlifted` set holds (its reason `temperature_degenerate_unlifted(<S>)`) gets no number;
    that set holds undeclared streams only, so the branch follows R2. A products-style row on a
    drum's inlet diverts nothing: the verifier flashed the inlet, and so does R3."""
    if vapor_id(name) in inputs.state and liquid_id(name) in inputs.state:
        return _carried_split(inputs, name, st)
    if name in inputs.lifted:
        return _carried_lifted_split(inputs, inputs.lifted[name])
    family = inputs.declared_phase.get(name)
    if family is not None:
        return _Decision("declared", _listed(family, st.n, st))
    if name in inputs.unlifted:
        reason = absent("flash_failed", stream=name, status="temperature_degenerate")
        return _Decision("flash", (), blocked=reason, undecided=reason)
    return _flash(inputs, name, st)


class _Properties:
    """§4.3's provider calls for one phase: `h` alone, then `s` and `v` each alone when declared."""

    def __init__(self, inputs: _Inputs, name: str) -> None:
        self.inputs = inputs
        self.name = name
        self.declared = set(inputs.provider.describe().properties)

    def _call(self, phase: _Listed, prop: str) -> Mapping[str, float] | Absent:
        result = self.inputs.provider.evaluate_phase(
            PropertyRequest(phase.evaluated_at, phase.family, (prop,)), self.inputs.context
        )
        if result.status != "ok":
            return absent(
                "property_evaluation_failed",
                stream=self.name,
                phase=phase.family,
                property=prop,
                status=str(result.status),
            )
        return result.values

    def enthalpy_flow(self, phase: _Listed, n_total: float, *, accumulate: bool) -> Quantity:
        """`H_p`: `n_p,tot·h` (mixture form), else `Σ_c n_p,c h_c` (SYN-001's form), summed as the
        verifier's helper of that form sums it (D1-1): Python `sum` in provider order as
        `checks.enthalpy_flow`, or, with `accumulate` (R1′), from 0.0 as `_phase_enthalpy`."""
        values = self._call(phase, "h")
        if isinstance(values, Absent):
            return values
        if "h" in values:
            return product(n_total, float(values["h"]), self.name, "H_flow")
        keys = [f"h_{c}" for c in self.inputs.components]
        if not all(key in values for key in keys):
            return absent("property_not_provided", provider=self.inputs.provider_id, property="h")
        per_component = [float(values[key]) for key in keys]
        if not all(math.isfinite(value) for value in per_component):
            return absent("value_not_finite", subject=self.name, quantity="h")
        terms = [n * h for n, h in zip(phase.n, per_component, strict=True)]
        if accumulate:
            flow = 0.0
            for term in terms:
                flow += term
        else:
            flow = sum(terms)
        return finite(flow, self.name, "H_flow")

    def mixture(self, phase: _Listed, prop: str) -> Quantity:
        """`s` or `v`: the mixture key only (Q2.R11 (b)); a per-component key is not summed."""
        if prop not in self.declared:
            return absent("property_not_provided", provider=self.inputs.provider_id, property=prop)
        values = self._call(phase, prop)
        if isinstance(values, Absent):
            return values
        if prop not in values:
            return absent("property_not_provided", provider=self.inputs.provider_id, property=prop)
        return finite(float(values[prop]), self.name, prop)


def _phase(
    inputs: _Inputs,
    name: str,
    phase: _Listed,
    decision: _Decision,
    properties: _Properties,
) -> tuple[Record, PhaseValues]:
    if decision.blocked is not None:
        enthalpy: Quantity = decision.blocked
        s_value: Quantity = decision.blocked
        v_value: Quantity = decision.blocked
    else:
        enthalpy = properties.enthalpy_flow(phase, sum(phase.n), accumulate=decision.accumulate)
        s_value = properties.mixture(phase, "s")
        v_value = properties.mixture(phase, "v")
    phase_id = {"family": phase.family, "qualifier": None, "ordinal": 1}
    vapour = phase.family in VAPOUR_GROUP
    properties_of = (enthalpy, s_value, v_value)
    record, values = phase_record(inputs, name, phase_id, phase.n, properties_of, vapour)
    if inputs.transport is not None:
        record.members["transport"] = _transport(inputs.transport, phase, decision.blocked)
    return record, values


def _transport(cells: TransportCells, phase: _Listed, blocked: Absent | None) -> dict[str, Any]:
    """X17-A3: the phase's transport object at the state its properties are requested at; a
    phase whose properties are blocked (a failed flash, `Tsat`) gets the same reason per cell."""
    if blocked is None:
        at = phase.evaluated_at
        return cells.object(phase.family, (at.temperature, at.pressure), phase.n)
    return cells.blocked(blocked.code, blocked.params)


# -- one stream -----------------------------------------------------------------------------------


def _flowing_substream(inputs: _Inputs, name: str, st: StreamState) -> tuple[Record, Quantity]:
    decision = _decide(inputs, name, st)
    properties = _Properties(inputs, name)
    phases = [_phase(inputs, name, phase, decision, properties) for phase in decision.phases]
    record = substream_header(
        inputs,
        inputs.provider.describe().reference_convention,
        decision.source,
        near_boundary=decision.near_boundary,
    )
    enthalpy = decision.undecided or total_of((v.enthalpy for _, v in phases), name, "H_flow")
    fill_substream(record, inputs, name, st.n, phases, enthalpy, decision.undecided)
    return record, enthalpy


def _stream(
    inputs: _Inputs, name: str, ends: tuple[str | None, str | None]
) -> tuple[dict[str, Any], Quantity]:
    state = inputs.state
    st = StreamState(
        n=tuple(state[flow_id(name, c)] for c in inputs.components),
        temperature=state[temperature_id(name)],
        pressure=state[pressure_id(name)],
    )
    record = Record(id=name, **{"from": ends[0], "to": ends[1]})
    if st.is_dormant:
        convention = inputs.provider.describe().reference_convention
        substream = dormant_substream(inputs, name, st.n, convention)
        enthalpy: Quantity = 0.0
        record.put("T", absent("zero_flow", stream=name))
    else:
        substream, enthalpy = _flowing_substream(inputs, name, st)
        record.put("T", st.temperature)
    record.put("P", st.pressure)
    record.members["dormant"] = st.is_dormant
    record.members["substreams"] = [substream.document()]
    record.members["checks"] = _quotes(
        inputs, lambda row: row.get("category") in STREAM_CATEGORIES and row.get("subject") == name
    )
    return record.document(), enthalpy


# -- the energy summary (§4.5) --------------------------------------------------------------------


def _feeds(view: RevisionView) -> list[str]:
    """The outlet streams of feed instances: `verify.flowsheet_rows._feeds`' order."""
    return [
        stream
        for instance in view.instances
        if instance.model_id in FEED_MODELS
        for port, direction in instance.directions.items()
        if direction == "outlet"
        for stream in instance.ports[port]
    ]


def _products(view: RevisionView) -> list[str]:
    """The inlet streams of product instances: `verify.flowsheet_rows._products`' order."""
    return [
        stream
        for instance in view.instances
        if instance.model_id in PRODUCT_MODELS
        for port, direction in instance.directions.items()
        if direction == "inlet"
        for stream in instance.ports[port]
    ]


def _duty(inputs: _Inputs, instance: InstanceView) -> float:
    if instance.model_id in EXTERNAL_DUTY_MODELS:
        return inputs.state[duty_id(inputs.unit_ids[instance.unit_id])]
    if instance.model_id in STAGED_DUTY_MODELS:
        return column.duty(instance, inputs.state, inputs.components)
    return 0.0


def _work(inputs: _Inputs, instance: InstanceView) -> float:
    if instance.model_id in WORK_MODELS:
        return inputs.state[work_id(inputs.unit_ids[instance.unit_id])]
    return 0.0


def _stream_sum(streams: Sequence[str], enthalpy: Mapping[str, Quantity], subject: str) -> Quantity:
    """`Σ Ḣ(S)` from 0.0 in order; `stream_enthalpy_absent` naming every absent stream."""
    missing = [stream for stream in streams if isinstance(enthalpy[stream], Absent)]
    if missing:
        return absent("stream_enthalpy_absent", subject=subject, streams=missing)
    return total_of((enthalpy[stream] for stream in streams), subject, "H_flow")


def _sum_by_direction(
    ports: Sequence[tuple[str, Quantity]], direction: str, subject: str, name: str
) -> Quantity:
    return total_of((value for side, value in ports if side == direction), subject, name)


def _unit(
    inputs: _Inputs, instance: InstanceView, enthalpy: Mapping[str, Quantity]
) -> dict[str, Any]:
    unit = instance.unit_id
    subject = inputs.unit_ids[unit]
    ports: list[dict[str, Any]] = []
    flows: list[tuple[str, Quantity]] = []
    for port, streams in instance.ports.items():
        direction = instance.directions[port]
        flow = _stream_sum(streams, enthalpy, unit)
        entry = Record(port=port, direction=direction, streams=list(streams))
        entry.put("H_flow", flow)
        ports.append(entry.document())
        flows.append((direction, flow))
    duty, work = _duty(inputs, instance), _work(inputs, instance)
    quoted = _quotes(
        inputs,
        lambda row: row.get("category") == "energy_balance" and row.get("subject") == subject,
    )
    record = Record(id=unit, model=instance.model_id, ports=ports, Q=duty, W=work, checks=quoted)
    h_in = _sum_by_direction(flows, "inlet", unit, "H_in")
    h_out = _sum_by_direction(flows, "outlet", unit, "H_out")
    record.put("H_in", h_in)
    record.put("H_out", h_out)
    if not quoted:
        record.put(
            "closure", absent("energy_balance_undefined", unit=unit, model=instance.model_id)
        )
    else:
        record.put("closure", closure(duty, work, h_out, h_in, unit))
    return record.document()


def _overall(inputs: _Inputs, enthalpy: Mapping[str, Quantity]) -> dict[str, Any]:
    """`_envelope_energy`'s arithmetic, in its order, at the stored state."""
    view = inputs.view
    feeds, products = _feeds(view), _products(view)
    duty = 0.0
    for instance in view.instances:
        if instance.model_id in EXTERNAL_DUTY_MODELS or instance.model_id in STAGED_DUTY_MODELS:
            duty += _duty(inputs, instance)
    work = 0.0
    for instance in view.instances:
        if instance.model_id in WORK_MODELS:
            work += _work(inputs, instance)
    record = Record(
        feeds=feeds,
        products=products,
        Q=duty,
        W=work,
        checks=_quotes(inputs, lambda row: row.get("id") == ENVELOPE_ROW),
    )
    h_products = _stream_sum(products, enthalpy, "flowsheet")
    h_feeds = _stream_sum(feeds, enthalpy, "flowsheet")
    record.put("H_feeds", h_feeds)
    record.put("H_products", h_products)
    record.put("closure", closure(duty, work, h_products, h_feeds, "flowsheet"))
    return record.document()


# -- the document ---------------------------------------------------------------------------------


def build(
    revision: Mapping[str, Any],
    state_doc: Mapping[str, Any],
    certificate: Mapping[str, Any],
    manifest: Mapping[str, Any],
    *,
    provider: PropertyProvider,
    source: Mapping[str, str | None],
    solve_path: Mapping[str, Any] | None = None,
    transport: bool = False,
) -> dict[str, Any]:
    """The `stream-table-v1` document of one run (note §4, §5). Pure: no store, no files.

    `provider` is a fresh instance of the revision's basis (C-8); `source` carries the `job_id`
    and `bundle_id` the caller knows (`None` for a bundle directory); `solve_path` is the bundle's
    `solve-path.json` when it has one (the recorded route); `transport` adds each listed phase's
    `transport` object (ADR 0068 Amendment X17-A3, `stream_transport`). Raises `StreamTableError`
    (`internal_error`) when the state and certificate are inconsistent or the revision does not
    parse.
    """
    route = solve_path.get("solve_path") if solve_path is not None else None
    inputs = _inputs(
        revision, state_doc, certificate, provider, route if isinstance(route, str) else None
    )
    view = inputs.view
    if transport:
        from openflowsheet.application.stream_transport import cells_for  # noqa: PLC0415

        inputs = replace(
            inputs,
            transport=cells_for(
                view.basis.record_source, inputs.provider_id, inputs.components, inputs.declared
            ),
        )
    described = provider.describe()
    ends = {stream: (producer, consumer) for stream, producer, consumer in view.edges}
    streams: list[dict[str, Any]] = []
    enthalpy: dict[str, Quantity] = {}
    for name in view.streams:
        document, enthalpy[name] = _stream(inputs, name, ends.get(name, (None, None)))
        streams.append(document)
    units = [
        _unit(inputs, instance, enthalpy)
        for instance in view.instances
        if instance.model_id not in FEED_MODELS and instance.model_id not in PRODUCT_MODELS
    ]
    projection = certificate.get("transformations", {}).get("projection", {})
    return {
        "schema_version": SCHEMA_VERSION,
        "source": {
            "job_id": source.get("job_id"),
            "bundle_id": source.get("bundle_id"),
            "run_id": manifest.get("run_id"),
            "revision_id": revision["revision_id"],
        },
        "state_sha256": state_doc["state_sha256"],
        "certificate_id": certificate["certificate_id"],
        "verification_status": certificate["verification_status"],
        "judged_at": projection.get("judged_at"),
        "basis": {
            "provider_id": described.provider_id,
            "implementation_sha256": described.implementation_sha256,
            "data_sha256": described.data_sha256,
            "convention": described.reference_convention,
            "record_source": view.basis.record_source,
        },
        "evaluator": {"phase_rule": PHASE_RULE, "package_version": __version__},
        "components": [{"id": c, "molar_mass": inputs.molar_mass[c]} for c in inputs.declared],
        "streams": streams,
        "energy": {
            "convention": described.reference_convention,
            "units": units,
            "overall": _overall(inputs, enthalpy),
        },
    }


# -- display members (ADR 0075 D7.3) --------------------------------------------------------------


def _frozen(table: dict[str, dict[str, str | None]]) -> Mapping[str, Mapping[str, str | None]]:
    """A read-only copy of a two-level table (C-8: no module-level mutable state)."""
    return MappingProxyType({name: MappingProxyType(dict(row)) for name, row in table.items()})


#: ADR 0075 D7.3 and the X04 test specification's §4 site table: the display kind of every
#: number-typed member (a number, or an array of numbers) of every object of `stream-table-v1`,
#: by object; `None` for a number that is never displayed (L-X04-3, verification evidence, an
#: entry's params, an identity integer). `molar_volume` and `molar_mass` have no display rows in
#: 0.4, so `v` and `molar_mass` are never displayed either. A pressure here is absolute (D4.2).
SITES: Final[Mapping[str, Mapping[str, str | None]]] = _frozen(
    {
        "stream": {"T": "temperature", "P": "pressure"},
        "substream": {
            "n": "molar_flow",
            "n_total": "molar_flow",
            "m": "mass_flow",
            "m_total": "mass_flow",
            "x": "mole_fraction",
            "w": "mass_fraction",
            "H_flow": "enthalpy_flow",
            "h": "molar_enthalpy",
            "h_mass": "specific_enthalpy",
            "s": "molar_entropy",
            "s_mass": "specific_entropy",
            "vapor_fraction_molar": "dimensionless",
            "vapor_fraction_mass": "dimensionless",
            "S_flow": None,
            "V_flow": None,
            "rho": None,
        },
        "phase": {
            "n": "molar_flow",
            "n_total": "molar_flow",
            "m": "mass_flow",
            "m_total": "mass_flow",
            "x": "mole_fraction",
            "w": "mass_fraction",
            "H_flow": "enthalpy_flow",
            "h": "molar_enthalpy",
            "h_mass": "specific_enthalpy",
            "s": "molar_entropy",
            "s_mass": "specific_entropy",
            "phase_fraction_molar": "dimensionless",
            "phase_fraction_mass": "dimensionless",
            "v": "molar_volume",
            "S_flow": None,
            "V_flow": None,
            "rho": None,
        },
        "port": {"H_flow": "enthalpy_flow"},
        "unit": {
            "H_in": "enthalpy_flow",
            "H_out": "enthalpy_flow",
            "Q": "heat_rate",
            "W": "power",
            "closure": "heat_rate",
        },
        "overall": {
            "H_feeds": "enthalpy_flow",
            "H_products": "enthalpy_flow",
            "Q": "heat_rate",
            "W": "power",
            "closure": "heat_rate",
        },
        "component": {"molar_mass": "molar_mass"},
        "quote": {"index": None, "value": None, "tolerance": None},
        "entry": {"params": None},
        # An identity integer, as a quote's `index` (X04 decision D-6).
        "phase_id": {"ordinal": None},
    }
)


def _display(holder: Mapping[str, Any], site: str, units: DisplayUnits) -> dict[str, Any]:
    """`holder` with its `display` member (D7.3) when one of its converted members has a value:
    a number maps to its display item, an array to an array of the same length holding a display
    item or `null` where the SI element is `null`."""
    shown: dict[str, Any] = {}
    for member, kind in SITES[site].items():
        value = holder.get(member)
        if value is None or kind is None or kind not in units:
            continue
        if isinstance(value, list):
            shown[member] = [
                None if item is None else display_item(float(item), kind, units) for item in value
            ]
        else:
            shown[member] = display_item(float(value), kind, units)
    return {**holder, "display": shown} if shown else dict(holder)


def displayed(document: Mapping[str, Any], units: DisplayUnits) -> dict[str, Any]:
    """ADR 0075 D7.3: `document` (a `stream-table-v1` document) with the display members of the
    preference `units` and the root echo `display_units`. Every SI member is left as it is: with
    each `display` and the root `display_units` removed, the result is `document` (X04 A22)."""
    streams = [
        {
            **_display(stream, "stream", units),
            "substreams": [
                {
                    **_display(substream, "substream", units),
                    "phases": [_display(phase, "phase", units) for phase in substream["phases"]],
                }
                for substream in stream["substreams"]
            ],
        }
        for stream in document["streams"]
    ]
    energy = document["energy"]
    unit_documents = [
        {
            **_display(unit, "unit", units),
            "ports": [_display(port, "port", units) for port in unit["ports"]],
        }
        for unit in energy["units"]
    ]
    return {
        **document,
        "streams": streams,
        "energy": {
            **energy,
            "units": unit_documents,
            "overall": _display(energy["overall"], "overall", units),
        },
        "display_units": units.as_document(),
    }


def _read(directory: Path, relative: str, present: Sequence[str]) -> Any:
    path = directory / relative
    if not path.is_file():
        member = Path(relative).name
        raise StreamTableError(
            "not_found",
            f"the bundle has no {member}",
            bundle_id=None,
            member=member,
            members=list(present),
            job_id=None,
            run_outcome=None,
        )
    return json.loads(path.read_text(encoding="utf-8"))


def from_bundle(
    directory: str | Path,
    *,
    source: Mapping[str, str | None] | None = None,
    store: StoreStack | None = None,
    transport: bool = False,
) -> dict[str, Any]:
    """The `stream-table-v1` document of the bundle in `directory` (note §6.2; a library helper,
    not contract). 0.3.0 bundles included. `source` is `build`'s (the `job_id` and `bundle_id`
    the caller knows); both are null when it is omitted; `transport` is `build`'s.

    Raises `StreamTableError`: `not_found` naming the first missing member, `unsupported` when the
    revision's basis cannot be bound here (`basis_unavailable(<id>)`, its hint in `detail`); and
    `internal_error` as `build` does. A v2 bundle (ADR 0067) is read by `stream_table_v2`, its
    records from the bundle before `store` (by default what this installation provides), with
    that module's refusals; another `bundle_format` is `bundle_format_unsupported(<value>)`,
    decided before any member is read (ADR 0067 D5's code).
    """
    from openflowsheet.application.binding_common import Unbound  # noqa: PLC0415
    from openflowsheet.application.revision_binding import provider_for  # noqa: PLC0415
    from openflowsheet.run.bundle import ARTIFACT_DIR  # noqa: PLC0415

    root = Path(directory)
    artifacts = root / ARTIFACT_DIR
    present = sorted(p.name for p in artifacts.iterdir()) if artifacts.is_dir() else []
    manifest = _read(root, MANIFEST, present)
    if isinstance(manifest, dict) and "bundle_format" in manifest:
        from openflowsheet.application import stream_table_v2  # noqa: PLC0415

        declared = manifest["bundle_format"]
        return stream_table_v2.from_bundle(root, declared, source, store, transport=transport)
    revision, state_doc, certificate = (
        _read(root, f"{ARTIFACT_DIR}/{member}", present) for member in ARTIFACTS
    )
    try:
        basis = component_basis(revision)
    except RevisionError as error:
        raise StreamTableError(
            "internal_error", f"the bundle's revision does not parse: {error.code}"
        ) from error
    provider = provider_for(basis)
    if isinstance(provider, Unbound):
        raise StreamTableError("unsupported", provider.detail, hint=provider.hint)
    solve_path = (
        _read(root, f"{ARTIFACT_DIR}/{SOLVE_PATH}", present) if SOLVE_PATH in present else None
    )
    return build(
        revision,
        state_doc,
        certificate,
        manifest,
        provider=provider,
        source=source if source is not None else {"job_id": None, "bundle_id": None},
        solve_path=solve_path,
        transport=transport,
    )
