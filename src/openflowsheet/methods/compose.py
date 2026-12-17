"""Composition of a property method (ADR 0063 D2, D3, D5), F4-WO2: the delegating methods.

`compose(method, lock, substream, sources)` is pure: each call reads the lock view afresh and
builds new objects, the delegated legacy provider included; nothing is cached between calls
(the verifier's recomposition, D8, is one more call).

**Delegation (D2).** A delegating method's F1 factory is its legacy adapter module's `DELEGATE`
(`methods/legacy_adapters/<provider>.py`), which names the delegate's admission rule and builds
the legacy provider unchanged. The composition is admitted only when the delegate reads exactly
the lock's data, else it is refused `records_not_delegable(<method>, <substream>)`:

- `file` (`composed.pr-c1-v1`, `composed.wilson-ig-v2`): the substream's records and its matched
  parameter sets are exactly one legacy file's indexed records (by SHA), that file is the one the
  delegate reads, and the components are in the file's order;
- `record` (`composed.coolprop-heos-v1`): one indexed record of the delegate's file and no
  parameter set; the provider is built with the record's legacy id;
- `identity` (`composed.iapws95-v1`, ADR 0063 Amendment SL-09): one record identified as the
  delegate's substance (its InChIKey; a record without an InChIKey by its CAS number) whose
  `molar_mass` equals the kernel's M exactly, and no parameter set; the method reads its
  identity, `molar_mass` and `formation`. The kernel's molar values are its mass values times its
  own M while `MaterialModel` divides by the record's, so any other M would move every ĥ.

The file test is `records.legacy_views.legacy_path_for`'s rule, applied to the lock's SHAs and
the committed legacy index (`records/legacy_index.json`) without recomputing a SHA, so this
module imports nothing from `records` or `registry` beyond `registry.tokens` and
`registry.selfhash` (DECISION F4-WO2-2). Each substream component's lock id must be its
delegate's component id (DECISION F4-WO2-4); the adapter then maps the substream's components
onto the delegate's component vector by id.

**Identity.** `implementation_sha256` is ADR 0060 D3's formula of the registered descriptor;
`data_sha256 = document_sha256({"method_lock": L_m, "delegate_data_sha256": d})` with `L_m` the
narrowed lock (`DataLock.narrowed`) and `d` the delegate's own `describe().data_sha256` where its
data is not all in records (IAPWS-95's coefficients, CoolProp's fluid table), else `None`.

**Source stack (D3, Amendment X17-A2).** Each vocabulary item routes per (item, phase family) to
one source: the method (at each of its phase families), then the `property_source` descriptors in
`sources`, in order, each at the families its payload's `phases` declares (a descriptor without
`phases` at every family). `assign` keys are `<item>@<FAMILY>` or `<item>`, the specific key
first; a bare key applies at the families its source serves (DECISION X17-WO3-6). Two sources of
one (item, family) with no applicable `assign` entry are refused
`source_conflict(<item>@<FAMILY>, <a>, <b>)`; an (item, family) of a method family that no source
serves routes to the cell `property_not_provided(<method>, <item>@<FAMILY>)` (DECISION
X17-WO3-1). The two X17 sources (`BUILT_SOURCES`) are served; an item routed to any other add-on
source is refused `construct_unavailable(property_source:<id>, X17)`, never served by a
placeholder (registration R5).

**Convention (D4, F4-WO3).** `convention` is the flowsheet's (`None`: the delegate's native one,
DECISION F4-WO3-1). On `ELEMENTAL-ref-v1` the composition's constants come from
`methods.convention.shifts` with the delegate's `DelegateAnchors`; a refusal there
(`anchor_undetermined`, `anchor_unavailable`, `convention_mismatch`) refuses the composition.
`describe().reference_convention` and `describe_method().convention` are the flowsheet's; the
delegated results stay native (the shift is applied at the extensive level, D4).
"""

from __future__ import annotations

import importlib
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from importlib.resources import files
from itertools import product
from typing import TYPE_CHECKING, Any, Final, Literal, Protocol

from openflowsheet.canonical import document_sha256
from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.state import EvaluationState
from openflowsheet.methods.convention import AnchorValue, ConventionRefusedError, shifts
from openflowsheet.methods.description import MethodDescription, PhaseModel
from openflowsheet.methods.legacy_adapters import DelegateAnchors
from openflowsheet.methods.lock_view import DataLock
from openflowsheet.methods.vocabulary import ITEMS, VERSION
from openflowsheet.registry.selfhash import implementation_sha256
from openflowsheet.registry.tokens import Coded
from openflowsheet.thermo import (
    FlashRequest,
    FlashResult,
    PropertyCapabilities,
    PropertyProvider,
    PropertyRequest,
    PropertyResult,
)

if TYPE_CHECKING:
    from openflowsheet.methods.legacy_adapters import LegacyAdapter
    from openflowsheet.registry.descriptor import Registered

__all__ = [
    "BUILT_SOURCES",
    "STATE_DEFINITION",
    "ComposedProvider",
    "CompositionRefusedError",
    "Delegate",
    "as_coded",
    "compose",
    "route_items",
]

#: D2: the state definition a composed provider speaks.
STATE_DEFINITION: Final = "evaluation-state-v1"
#: The foundation that builds add-on property sources (ADR 0063 D3: X17, X15 are preview).
SOURCE_FOUNDATION: Final = "X17"
#: Amendment X17-A2: the add-on sources X17 builds (registration §1 decision 1). Named here, not
#: imported, so the transport modules stay out of the composed methods' implementation sets.
BUILT_SOURCES: Final = frozenset({"transport.coolprop-v1", "transport.kinetic-gas-v1"})
#: The phase families, in the order routing visits them.
FAMILIES: Final = ("VAPOR", "LIQUID", "FLUID", "SOLID")
_ITEM_RANK: Final = {item: rank for rank, item in enumerate(ITEMS)}

type Rule = Literal["file", "record", "identity"]


class CompositionRefusedError(Exception):
    """A typed refusal of a composition: `records_not_delegable`, `source_conflict`,
    `construct_unavailable`, or the convention's (`anchor_undetermined`, `anchor_unavailable`,
    `convention_mismatch`)."""

    def __init__(self, coded: Coded) -> None:
        super().__init__(coded.code)
        self.coded = coded


@dataclass(frozen=True, slots=True)
class Delegate:
    """A delegating method's factory (its adapter module's `DELEGATE`)."""

    adapter: LegacyAdapter
    rule: Rule
    #: The legacy file the delegate reads (`file`, `record`), as the legacy index names it.
    path: str | None
    #: The InChIKey of the one record the delegate admits (`identity`).
    inchikey: str | None
    #: The delegate's data is not all in records: its own `data_sha256` enters `data_sha256`.
    own_data: bool
    #: The legacy provider for the delegate's component ids, built unchanged.
    build: Callable[[tuple[str, ...]], PropertyProvider]
    #: The native ideal-gas value of pure c at (T°, P°), or the refusal message (D4 step 2).
    ideal_gas: Callable[[PropertyProvider, str], AnchorValue | str]
    #: The CAS number that identifies a record without an InChIKey (`identity`).
    cas: str | None = None
    #: The kernel's molar mass, which the record's `molar_mass` must equal exactly (`identity`).
    molar_mass: float | None = None


class ComposedProvider:
    """A composed method: the frozen provider protocol plus `describe_method()`."""

    def __init__(
        self,
        delegate: PropertyProvider,
        capabilities: PropertyCapabilities,
        description: MethodDescription,
        adapter: LegacyAdapter,
    ) -> None:
        self._delegate = delegate
        self._capabilities = capabilities
        self._description = description
        self._adapter = adapter

    def describe(self) -> PropertyCapabilities:
        return self._capabilities

    def describe_method(self) -> MethodDescription:
        return self._description

    def evaluate_phase(
        self, request: PropertyRequest, context: EvaluationContext
    ) -> PropertyResult:
        result = self._delegate.evaluate_phase(self._legacy(request), context)
        return replace(result, provider_id=self._capabilities.provider_id)

    def flash(self, request: FlashRequest, context: EvaluationContext) -> FlashResult:
        result = self._delegate.flash(self._legacy(request), context)
        return replace(result, provider_id=self._capabilities.provider_id)

    def _legacy[R: (PropertyRequest, FlashRequest)](self, request: R) -> R:
        """The request on the `nTP-v1` stream the legacy path builds (the substream's order is
        the delegate's, by admission)."""
        state = request.state
        if isinstance(state, EvaluationState):
            return replace(request, state=self._adapter.to_stream_state(state))
        return request


def compose(
    method: Registered,
    lock: DataLock,
    substream: str,
    sources: Sequence[Registered] = (),
    assign: Mapping[str, str] | None = None,
    convention: str | None = None,
) -> ComposedProvider:
    """D2: the composed provider of the registered `method` on `substream` of `lock`, with the
    add-on `sources`, the method set's `assign` (D5) and the flowsheet's `convention` (D4;
    `None`: the delegate's native one). Raises `CompositionRefusedError`."""
    route_items(method, sources, assign or {})
    delegate = _factory(method)
    if method.id in lock.document["method_options"] and lock.document["method_options"][method.id]:
        _refuse_construct(f"method_options:{method.id}", "F4")
    ids = _admitted(delegate, lock, substream)
    if ids is None:
        raise CompositionRefusedError(
            Coded("records_not_delegable", {"method": method.id, "substream": substream})
        )
    provider = delegate.build(ids)
    legacy = provider.describe()
    if legacy.components != ids:
        raise CompositionRefusedError(
            Coded("records_not_delegable", {"method": method.id, "substream": substream})
        )
    narrowed = lock.narrowed(substream, method.id, method.version)
    data = document_sha256(
        {
            "method_lock": narrowed,
            "delegate_data_sha256": legacy.data_sha256 if delegate.own_data else None,
        }
    )
    adapter = delegate.adapter
    native = legacy.reference_convention
    target = native if convention is None else convention
    anchors = _anchors(method, delegate, provider, legacy)
    records = [(ident, lock.record(sha)) for ident, sha in lock.components(substream)]
    try:
        constants = shifts(anchors, target, records)
    except ConventionRefusedError as error:
        raise CompositionRefusedError(error.coded) from error
    capabilities = replace(
        legacy,
        reference_convention=target,
        provider_id=method.id,
        implementation_sha256=implementation_sha256(method.descriptor_sha256, method.self_sha256),
        data_sha256=data,
        state_definition=STATE_DEFINITION,
        phases=(),
        flashes=("TP",),
        properties=tuple(name for name in legacy.properties if adapter.item_of(name) is not None),
    )
    payload = method.payload
    phases = tuple(model["phase"] for model in payload["phase_models"])
    description = MethodDescription(
        fluid_model="single" if "FLUID" in phases else "split",
        phase_models=tuple(PhaseModel(phase, ids) for phase in phases),
        vocabulary_version=VERSION,
        attributes_read=tuple(payload["attributes_read"]),
        convention=target,
        shifts=constants.enthalpy,
        bridges=constants.bridges,
        native_convention=native,
        boundary_records=(),
        entropy_shifts=constants.entropy,
        notices=constants.notices,
        entropy_refused=constants.entropy_refused,
        anchors=constants.native,
    )
    return ComposedProvider(provider, capabilities, description, adapter)


def _anchors(
    method: Registered, delegate: Delegate, provider: PropertyProvider, legacy: PropertyCapabilities
) -> DelegateAnchors:
    """The delegate's anchor evaluator; its context pins the delegate's data."""
    return DelegateAnchors(
        method=method.id,
        native_convention=legacy.reference_convention,
        provides_entropy="s" in delegate.adapter.items,
        provider=provider,
        ideal_gas=delegate.ideal_gas,
        context=EvaluationContext(method.id, legacy.data_sha256),
    )


class Typed(Protocol):
    """A source's own typed refusal (`methods.transport.results.Refusal`)."""

    @property
    def code(self) -> str: ...
    @property
    def params(self) -> Mapping[str, str]: ...


def as_coded(refusal: Typed) -> Coded:
    """A source's refusal as the registry's `Coded` (DECISION X17-WO2-5: the sources sit below
    `registry`)."""
    return Coded(refusal.code, dict(refusal.params))


def route_items(
    method: Registered, sources: Sequence[Registered], assign: Mapping[str, str]
) -> dict[str, str | Coded]:
    """D3 (Amendment X17-A2): each `<item>@<FAMILY>` of the method's phase families that the
    method or a source provides -> the id of the one source it routes to, or the cell
    `property_not_provided` (module docstring). Raises `CompositionRefusedError`
    (`source_conflict`, `construct_unavailable` for an item routed to an add-on source X17 does
    not build) and `ValueError` for an `assign` entry naming an item no source provides, a family
    the method has no phase of, or a source that does not provide the item there."""
    families = _families(method)
    stack = _stack(method, sources, families)
    _check_assign(assign, stack, families)
    routed: dict[str, str | Coded] = {}
    for (item, family), ids in sorted(stack.items(), key=_route_order):
        key = f"{item}@{family}"
        routed[key] = _route(method, key, ids, assign.get(key), assign.get(item))
    for source in routed.values():
        if isinstance(source, str) and source != method.id and source not in BUILT_SOURCES:
            _refuse_construct(f"property_source:{source}", SOURCE_FOUNDATION)
    return routed


def _stack(
    method: Registered, sources: Sequence[Registered], families: tuple[str, ...]
) -> dict[tuple[str, str], list[str]]:
    """(item, family) -> the ids serving it, the method first, then `sources` in order."""
    stack: dict[tuple[str, str], list[str]] = {}
    for descriptor in (method, *sources):
        covered = families if descriptor is method else _phases(descriptor, families)
        for item, family in product(_vocabulary(descriptor), families):
            served = stack.setdefault((item, family), [])
            if family in covered:
                served.append(descriptor.id)
    return stack


def _route(
    method: Registered, key: str, ids: list[str], specific: str | None, bare: str | None
) -> str | Coded:
    """One (item, family)'s source: the specific `assign` entry, else the bare one where its
    source serves here, else the one source serving it, else `property_not_provided`."""
    if specific is not None:
        return specific
    if bare is not None and bare in ids:
        return bare
    if not ids:
        return Coded("property_not_provided", {"provider": method.id, "property": key})
    if len(ids) > 1:
        raise CompositionRefusedError(
            Coded("source_conflict", {"item": key, "a": ids[0], "b": ids[1]})
        )
    return ids[0]


def _check_assign(
    assign: Mapping[str, str], stack: Mapping[tuple[str, str], list[str]], families: tuple[str, ...]
) -> None:
    """`ValueError` for an `assign` key naming an item no source provides or a family the
    method has no phase of, and for a key whose source serves the item at none of its
    families (a specific key: at its family)."""
    items = {item for item, _ in stack}
    for key, chosen in sorted(assign.items()):
        item, _, family = key.partition("@")
        if item not in items:
            raise ValueError(f"assign names an item no source provides: {key}")
        if family and family not in families:
            raise ValueError(f"assign names a family the method has no phase of: {key}")
        if not any(chosen in stack[(item, f)] for f in ((family,) if family else families)):
            raise ValueError(f"assign routes {key} to {chosen}, which does not provide it")


def _route_order(entry: tuple[tuple[str, str], list[str]]) -> tuple[int, str, int]:
    """The vocabulary's item order (an item outside it after them, by name), then `FAMILIES`."""
    (item, family), _ = entry
    rank = _ITEM_RANK.get(item, len(_ITEM_RANK))
    return rank, item, FAMILIES.index(family)


def _families(method: Registered) -> tuple[str, ...]:
    """The method's phase families (its payload's `phase_models`), in `FAMILIES` order."""
    phases = {model["phase"] for model in method.payload.get("phase_models", ())}
    return tuple(family for family in FAMILIES if family in phases)


def _phases(descriptor: Registered, families: tuple[str, ...]) -> tuple[str, ...]:
    """The families a source serves: its payload's `phases`, else every family."""
    declared = descriptor.payload.get("phases")
    return families if declared is None else tuple(declared)


def _vocabulary(descriptor: Registered) -> tuple[str, ...]:
    """The `vocab` item names `descriptor` provides (D1 tokens; the level is the derivative
    order)."""
    return tuple(token.split(":")[1] for token in descriptor.provides if token.startswith("vocab:"))


def _refuse_construct(construct: str, foundation: str) -> None:
    raise CompositionRefusedError(
        Coded("construct_unavailable", {"construct": construct, "foundation": foundation})
    )


def _factory(method: Registered) -> Delegate:
    """The method's F1 factory, resolved as `Registry.factory` resolves one (no construction)."""
    declared = method.document["implementation"]["factory"]
    resolved = getattr(importlib.import_module(declared["module"]), declared["attribute"])
    if not isinstance(resolved, Delegate):
        raise TypeError(f"{method.id}'s factory is not a delegating method's")
    return resolved


def _legacy_files() -> Mapping[str, tuple[Mapping[str, Any], ...]]:
    """The committed legacy index's records by file path, in index order (read each call: a
    composition holds no state between calls)."""
    text = files("openflowsheet.records").joinpath("legacy_index.json").read_text(encoding="utf-8")
    index: Mapping[str, Any] = json.loads(text)
    return {entry["path"]: tuple(entry["records"]) for entry in index["files"]}


def _admitted(delegate: Delegate, lock: DataLock, substream: str) -> tuple[str, ...] | None:
    """The delegate's component ids when the substream's data is exactly what it reads (module
    docstring), else `None`."""
    pairs = lock.components(substream)
    sets = lock.parameter_sets(substream)
    ids = tuple(ident for ident, _ in pairs)
    if delegate.rule == "identity":
        if len(pairs) != 1 or sets:
            return None
        record = lock.record(pairs[0][1])
        identifiers = record.get("identifiers", {})
        key = identifiers.get("inchikey")
        named = (
            key == delegate.inchikey if key is not None else identifiers.get("cas") == delegate.cas
        )
        mass = record.get("molar_mass")
        value = mass.get("value") if isinstance(mass, Mapping) else None
        exact = isinstance(value, float) and value == delegate.molar_mass
        return ids if named and exact else None
    indexed = _legacy_files().get(delegate.path or "", ())
    components = [row for row in indexed if row["record_type"] == "component"]
    legacy_ids = {row["sha256"]: row["id"] for row in components}
    if delegate.rule == "record":
        if len(pairs) != 1 or sets or pairs[0][1] not in legacy_ids:
            return None
        return ids if legacy_ids[pairs[0][1]] == ids[0] else None
    shas = sorted([sha for _, sha in pairs] + list(sets))
    if shas != sorted(row["sha256"] for row in indexed):
        return None
    in_order = tuple(row["id"] for row in sorted(components, key=lambda row: row["position"]))
    file_order = tuple(legacy_ids[sha] for _, sha in pairs)
    return ids if file_order == in_order and ids == in_order else None
