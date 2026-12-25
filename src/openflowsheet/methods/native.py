"""Composition of a re-implemented method (ADR 0063 D2, D7), F4-WO5b: `cubic.pr-v1`.

`compose_method(method, lock, substream, ...)` is the one entry a run composes through: a
method whose F1 factory is a `NativeMethod` (`methods/cubic_pr.py`) composes here, any other
through `methods.compose.compose` unchanged. The dispatch lives in this module, outside every
delegating method's implementation set, so their `self_sha256` and the registry digest do not
move (DECISION F4-WO5b-1). Like `compose`, a composition is pure: each call reads the lock view
afresh and builds new objects.

**Parameters.** The substream's component records, in substream order, through the factory's
`parameters` (critical constants, the `ig` c_p entry, `molar_mass`), with k_ij by unordered pair
from the matched parameter sets' `cubic.pr_kij` entries (`PR_KIJ`; the legacy importer's `x08`
profile, F4-WO5c), absent pairs 0. An entry whose indices are not both substream components
is not this substream's and is passed over. A matched set with any other entry, a pair stated
twice, or a record missing an input is refused `records_not_delegable`.

**An isotherm set** (PrISMa registration 14.1, R1-0): a matched parameter set with an `isotherm_*`
entry whose `isotherm_t_ref` key matches a substream component (the sorbent) binds the model
`SOLID(model=<set id>)` (`methods/isotherm.py`). The sorbent's record goes to the model only, the
other records are the fluid's (`parameters`, `_kij`, `_temperature_box`); the face is
`AdsorbedMethod` over the substream's components, the description's phase models its supports,
and the sorbent is anchored in its record's `s:<form>` at the model's datum 0 (`AdsorbedAnchors`).
At most one set per substream (a second: `construct_unavailable(isotherm_set:several:<substream>,
design-lane)`); an isotherm set whose sorbent the substream does not hold is not its and is passed
over (DECISION PRISMA-WO2-6); a k_ij on the sorbent, a non-isotherm entry in an isotherm set, or a
sorbent record without `molar_mass`, `solid_cp` and `solid_density` in its anchor phase is
`records_not_delegable`.

**Identity** is `compose`'s formula with no delegate data: `implementation_sha256` of the
registered descriptor, `data_sha256 = document_sha256({"method_lock": L_m,
"delegate_data_sha256": None})`.

**Convention** (D4; DECISION F4-WO5-3): the method has no native convention, so it composes on a
named convention only (`ELEMENTAL-ref-v1`); `convention=None` is `convention_mismatch`.

**Domain** (`domain_rules: records`): T is the intersection of the records' `ideal_gas_cp`
validity in T, P is (0, ∞).

**Evaluation.** `NativeProvider.evaluate_points(phase, T, P, n, items)` evaluates N states in
one call of the face and returns, per state, a frozen-protocol `PropertyResult` (molar h, s, v
native, with ∂/∂T, ∂/∂P and ∂/∂n_c at fixed T, P and the other amounts), so `MaterialModel`
applies the convention and the implicit-function theorem by `material.point_eval`'s functions,
the delegating methods' float path. A FLUID state with more than one real root is refused
(`root_ambiguous`): choosing among roots is F5's (Q5.A10; DECISION F4-WO5b-2); `evaluate_root`
answers at a named root (the phase service's held root, F5-W2a2). `evaluate_phase` is the
one-root path at one state.

**Flash** (F5-W2a2): a native method's flash is the phase service's, `phase.flash.flash` on
`phase.multiphase.flash_face` (ADR 0064 D1). The frozen protocol's two-phase `FlashResult`
(VAPOR/LIQUID) does not carry a FLUID chain and the capabilities declare no `flashes`, so
`flash` answers `unsupported` naming the service (DECISION F5-W2a2-1). `keys` are Q4.R3's
composition keys: the component whose record's InChIKey is water's first, then substream order
(F5-W2a-6).
"""

from __future__ import annotations

import importlib
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final, cast

import numpy as np
from numpy.typing import NDArray

from openflowsheet.canonical import document_sha256
from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.state import EvaluationState, StreamState
from openflowsheet.methods.compose import (
    STATE_DEFINITION,
    ComposedProvider,
    CompositionRefusedError,
    compose,
    route_items,
)
from openflowsheet.methods.convention import ConventionRefusedError, shifts
from openflowsheet.methods.cubic_pr import CubicPR, NativeMethod
from openflowsheet.methods.description import MethodDescription, PhaseModel
from openflowsheet.methods.isotherm import (
    ISOTHERM_PROPERTIES,
    T_REF,
    AdsorbedAnchors,
    AdsorbedMethod,
    IsothermParameters,
    has_isotherm,
    isotherm_parameters,
)
from openflowsheet.methods.phase_model import Field, PhaseModelValues, held_root
from openflowsheet.methods.vocabulary import VERSION
from openflowsheet.registry.selfhash import implementation_sha256
from openflowsheet.registry.tokens import Coded
from openflowsheet.thermo import (
    FlashRequest,
    FlashResult,
    PropertyCapabilities,
    PropertyRequest,
    PropertyResult,
)

if TYPE_CHECKING:
    from openflowsheet.methods.convention import AnchorEvaluator
    from openflowsheet.methods.lock_view import DataLock
    from openflowsheet.registry.descriptor import Registered

__all__ = [
    "ENTRIES_READ",
    "PR_KIJ",
    "SERVED",
    "NativeProvider",
    "compose_method",
    "compose_native",
    "native_factory",
]

type Array = NDArray[np.float64]

#: The frozen-protocol properties a native composition serves (molar, native datum).
SERVED: Final = ("h", "s", "v")
#: Water's InChIKey (Q4.R3's first composition key; `legacy_adapters.iapws95.WATER_INCHIKEY`,
#: restated so the compiler's closure does not take in the IAPWS adapter).
WATER_INCHIKEY: Final = "XLYOFNOQVPJJNP-UHFFFAOYSA-N"
#: The component-record entries a native composition reads at a state (ADR 0067 D6's F4 hook;
#: `cubic_pr.parameters_from_records`' inputs; identity, `molar_mass` and formation are
#: composition-time reads, DECISION F4-WO4a-4; DECISION F5-W2a2-5).
ENTRIES_READ: Final = (
    "critical_temperature",
    "critical_pressure",
    "acentric_factor",
    "ideal_gas_cp",
)
#: The parameter-set property of `cubic.pr-v1`'s k_ij (ADR 0061 D4's namespaced form; the legacy
#: importer writes it as `records.importers.legacy.PR_KIJ`, DECISION F4-WO5c-2).
PR_KIJ: Final = "cubic.pr_kij"


class NativeProvider:
    """A composed re-implemented method: the frozen provider protocol, `describe_method()` and
    the vectorised `evaluate_points` (module docstring)."""

    def __init__(
        self,
        face: CubicPR | AdsorbedMethod,
        capabilities: PropertyCapabilities,
        description: MethodDescription,
        water: str | None = None,
    ) -> None:
        self.face = face
        #: P1-2's exact store of `face.evaluate` (`phase.reuse`; DECISION PERF-VCM-2): one per
        #: provider, so every native flash on it (a run's model and its detached siblings) reads
        #: one store; a fresh composition (the verifier's models, I2) starts its own, empty.
        self.exact_store: dict[tuple[Any, ...], PhaseModelValues] = {}
        self._capabilities = capabilities
        self._description = description
        components = capabilities.components
        first = [components.index(water)] if water in components else []
        #: Q4.R3's composition keys as component indices (module docstring).
        self.keys: tuple[int, ...] = (
            *first,
            *(i for i in range(len(components)) if i not in first),
        )

    def describe(self) -> PropertyCapabilities:
        return self._capabilities

    def describe_method(self) -> MethodDescription:
        return self._description

    def evaluate_points(
        self,
        phase: str,
        temperature: Array,
        pressure: Array,
        n: Array,
        items: Sequence[str],
    ) -> list[PropertyResult | str]:
        """N states at `phase` in one face call: a result with T, P and n derivatives of
        `items` (of `SERVED`) per state, or its refusal message."""
        values = self.face.evaluate(phase, temperature, pressure, n)
        count = values.present.sum(axis=0)
        found: list[PropertyResult | str] = []
        for k in range(len(temperature)):
            if count[k] != 1:
                found.append(
                    f"root_ambiguous: {self._capabilities.provider_id} has {int(count[k])} real "
                    f"roots at T={float(temperature[k])!r}, P={float(pressure[k])!r} (F5 chooses)"
                )
                continue
            root = int(np.argmax(values.present[:, k]))
            found.append(self._result(values, root, k, items))
        return found

    def evaluate_root(
        self,
        phase: str,
        temperature: float,
        pressure: float,
        n: Sequence[float],
        items: Sequence[str],
        root: int,
    ) -> PropertyResult | str:
        """One state at `phase` on its root `root` (the phase service's held root): the result
        `evaluate_points` gives at a one-root state, or a refusal message when the root is
        absent."""
        values = self.face.evaluate(
            phase, np.array([temperature]), np.array([pressure]), np.array([n], dtype=float)
        )
        read = held_root(values, root)  # the held root on its density branch (rulings §12)
        if read is None:
            return (
                f"root_absent: {self._capabilities.provider_id} has no root {root} at "
                f"T={temperature!r}, P={pressure!r}"
            )
        return self._result(values, read, 0, items)

    def _result(
        self, values: PhaseModelValues, root: int, k: int, items: Sequence[str]
    ) -> PropertyResult:
        components = self._capabilities.components
        out: dict[str, float] = {}
        derivatives: dict[str, dict[str, float]] = {}
        for item in items:
            field = _property_field(values, item, components)
            out[item] = float(field.value[root, k])
            row = {"T": float(field.d_t[root, k]), "P": float(field.d_p[root, k])}
            row |= {f"n_{c}": float(field.d_n[root, k, j]) for j, c in enumerate(components)}
            derivatives[item] = row
        return PropertyResult(
            status="ok",
            phase_signature=None,
            values=out,
            derivatives=derivatives,
            provider_id=self._capabilities.provider_id,
            reference_convention=self._capabilities.reference_convention,
        )

    def evaluate_phase(
        self, request: PropertyRequest, context: EvaluationContext
    ) -> PropertyResult:
        """The frozen protocol at one `EvaluationState` (`evaluate_points` with N = 1)."""
        del context
        # X08-CI2-F1: `PropertyRequest.state` declares a `StreamState`; the composed paths pass
        # an `EvaluationState` (`material.point_eval.evaluate_state`), the state served here
        state = cast("StreamState | EvaluationState", request.state)
        unknown = [name for name in request.properties if name not in SERVED]
        if not isinstance(state, EvaluationState) or unknown:
            return self._unsupported(f"{unknown or 'state'} not served by a native composition")
        (found,) = self.evaluate_points(
            str(request.phase),
            np.array([state.temperature]),
            np.array([state.pressure]),
            np.array([state.n], dtype=float),
            tuple(request.properties),
        )
        return self._unsupported(found) if isinstance(found, str) else found

    def flash(self, request: FlashRequest, context: EvaluationContext) -> FlashResult:
        """`unsupported`: a native method's flash is `phase.flash.flash` (module docstring)."""
        del request, context
        return FlashResult(
            status="unsupported",
            phase_signature=None,
            vapor_fraction=None,
            vapor=None,
            liquid=None,
            provider_id=self._capabilities.provider_id,
            reference_convention=self._capabilities.reference_convention,
            message=(
                f"{self._capabilities.provider_id}: the flash of a native method is the phase "
                "service's (phase.flash, ADR 0064 D1); the two-phase protocol does not carry it"
            ),
        )

    def _unsupported(self, message: str) -> PropertyResult:
        return PropertyResult(
            status="unsupported",
            phase_signature=None,
            values={},
            provider_id=self._capabilities.provider_id,
            message=message,
        )


def _property_field(values: PhaseModelValues, item: str, components: Sequence[str]) -> Field:
    """The scalar field of `item`: a property of `SERVED`, or `lnphi_<c>`, ln φ of a component."""
    name = item.removeprefix("lnphi_")
    if name == item:
        found: Field = getattr(values, item)
        return found
    k, ln = components.index(name), values.ln_phi
    return Field(ln.value[..., k], ln.d_t[..., k], ln.d_p[..., k], ln.d_n[..., k, :])


def native_factory(method: Registered) -> NativeMethod | None:
    """The method's F1 factory when it is a `NativeMethod`, else `None` (no construction)."""
    declared = method.document["implementation"]["factory"]
    resolved = getattr(importlib.import_module(declared["module"]), declared["attribute"])
    return resolved if isinstance(resolved, NativeMethod) else None


def compose_method(
    method: Registered,
    lock: DataLock,
    substream: str,
    sources: Sequence[Registered] = (),
    assign: Mapping[str, str] | None = None,
    convention: str | None = None,
) -> ComposedProvider | NativeProvider:
    """D2's composition of any registered property method: a native factory here, a
    delegating one by `compose`. Raises `CompositionRefusedError`."""
    if native_factory(method) is None:
        return compose(method, lock, substream, sources, assign, convention)
    return compose_native(method, lock, substream, sources, assign, convention)


def compose_native(
    method: Registered,
    lock: DataLock,
    substream: str,
    sources: Sequence[Registered] = (),
    assign: Mapping[str, str] | None = None,
    convention: str | None = None,
) -> NativeProvider:
    """D2 for a `NativeMethod` factory (module docstring). Raises `CompositionRefusedError`."""
    route_items(method, sources, assign or {})
    factory = native_factory(method)
    if factory is None:
        raise TypeError(f"{method.id}'s factory is not a re-implemented method's")
    options = lock.document["method_options"].get(method.id)
    if options:
        raise CompositionRefusedError(
            Coded(
                "construct_unavailable",
                {"construct": f"method_options:{method.id}", "foundation": "F4"},
            )
        )
    refused = Coded("records_not_delegable", {"method": method.id, "substream": substream})
    records = [(ident, lock.record(sha)) for ident, sha in lock.components(substream)]
    if not records:
        raise CompositionRefusedError(refused)
    sets = _matched_sets(lock, substream)
    binding = _isotherm_set(sets, substream)
    sorbent = None if binding is None else binding.sorbent
    fluid = [(ident, record) for ident, record in records if ident != sorbent]
    try:
        parameters = factory.parameters(fluid, _kij(sets, sorbent))
        isotherm = None if binding is None else binding.parameters(records, parameters.molar_mass)
    except ValueError as error:
        raise CompositionRefusedError(refused) from error
    if convention is None:
        raise CompositionRefusedError(
            Coded("convention_mismatch", {"method": method.id, "convention": "native"})
        )
    ids = tuple(ident for ident, _ in records)
    face = factory.build(parameters)
    evaluator = face if isotherm is None else factory.adsorbed(face, ids, isotherm)
    try:
        # X08-CI2-F2: the native anchors' `native_convention` is None (DECISION F4-WO5-3) where
        # `AnchorEvaluator` declares a str
        anchors = cast("AnchorEvaluator", factory.anchors(parameters))
        if isinstance(evaluator, AdsorbedMethod):
            anchors = _sorbent_anchors(anchors, evaluator, dict(records))
        constants = shifts(anchors, convention, records)
    except ConventionRefusedError as error:
        raise CompositionRefusedError(error.coded) from error
    narrowed = lock.narrowed(substream, method.id, method.version)
    capabilities = PropertyCapabilities(
        provider_id=method.id,
        implementation_sha256=implementation_sha256(method.descriptor_sha256, method.self_sha256),
        data_sha256=document_sha256({"method_lock": narrowed, "delegate_data_sha256": None}),
        reference_convention=convention,
        state_definition=STATE_DEFINITION,
        components=ids,
        phases=(),
        properties=SERVED,
        flashes=(),
        derivative_order={"T": 1, "P": 1},
        domain={"T": _temperature_box(fluid, refused), "P": (0.0, math.inf)},
        uncertainty="the records' (each entry's provenance)",
        data_provenance=f"lock records of substream {substream}",
        thread_safety="thread_safe",
        numerical_limitations=(
            "a FLUID state with more than one real root is refused root_ambiguous (F5 chooses)",
        ),
    )
    phases = tuple(model["phase"] for model in method.payload["phase_models"])
    description = MethodDescription(
        fluid_model=evaluator.fluid_model,
        phase_models=(
            tuple(PhaseModel(phase, ids) for phase in phases)
            if isinstance(evaluator, CubicPR)
            else evaluator.phase_model_supports()
        ),
        vocabulary_version=VERSION,
        attributes_read=tuple(method.payload["attributes_read"]),
        convention=convention,
        shifts=constants.enthalpy,
        bridges=constants.bridges,
        native_convention=cast("str", None),  # X08-CI2-F2: None, `MethodDescription` says str
        boundary_records=(),
        entropy_shifts=constants.entropy,
        notices=constants.notices,
        entropy_refused=constants.entropy_refused,
        anchors=constants.native,
    )
    water = next(
        (
            ident
            for ident, record in records
            if record.get("identifiers", {}).get("inchikey") == WATER_INCHIKEY
        ),
        None,
    )
    return NativeProvider(evaluator, capabilities, description, water)


#: A matched parameter set and its keys' component ids (ADR 0061 D5).
type _Matched = tuple[Mapping[str, Any], dict[str, str]]


def _matched_sets(lock: DataLock, substream: str) -> list[_Matched]:
    """The substream's matched parameter sets, each with its keys matched to the substream's
    components by record SHA or InChIKey (D5; a key matched to none is absent)."""
    pairs = lock.components(substream)
    by_sha = {sha: ident for ident, sha in pairs}
    keys = {ident: lock.record(sha).get("identifiers", {}).get("inchikey") for ident, sha in pairs}
    by_key = {key: ident for ident, key in keys.items() if key is not None}
    found: list[_Matched] = []
    for sha in lock.parameter_sets(substream):
        record = lock.record(sha)
        ids = {}
        for component in record.get("components", ()):
            match = component["match"]
            ident = by_sha.get(match.get("record", "")) or by_key.get(match.get("inchikey", ""))
            if ident is not None:
                ids[component["key"]] = ident
        found.append((record, ids))
    return found


@dataclass(frozen=True, slots=True)
class _IsothermSet:
    """The substream's isotherm set (module docstring): the set, its keys' ids and the sorbent."""

    record: Mapping[str, Any]
    ids: dict[str, str]
    sorbent: str

    def parameters(
        self, records: Sequence[tuple[str, Mapping[str, Any]]], masses: Sequence[float]
    ) -> IsothermParameters:
        """The model's parameters; `masses` are the fluid components' in substream order.
        Raises `ValueError` (`isotherm.isotherm_parameters`)."""
        fluid = [ident for ident, _ in records if ident != self.sorbent]
        sorbent = dict(records)[self.sorbent]
        by_fluid = dict(zip(fluid, masses, strict=True))
        return isotherm_parameters(self.record, self.ids, sorbent, by_fluid)


def _isotherm_set(sets: Sequence[_Matched], substream: str) -> _IsothermSet | None:
    """The isotherm set whose sorbent the substream holds, if any (module docstring). Raises
    `CompositionRefusedError` for a second one."""
    bound = [
        _IsothermSet(record, ids, ids[key])
        for record, ids in sets
        if has_isotherm(record)
        for entry in record["entries"]
        if entry["property"] == T_REF and (key := entry["indices"][0]) in ids
    ]
    if len(bound) > 1:
        construct = f"isotherm_set:several:{substream}"
        raise CompositionRefusedError(
            Coded("construct_unavailable", {"construct": construct, "foundation": "design-lane"})
        )
    return bound[0] if bound else None


def _sorbent_anchors(
    fluid: AnchorEvaluator, face: AdsorbedMethod, records: Mapping[str, Mapping[str, Any]]
) -> AnchorEvaluator:
    """`fluid` with the sorbent of `face`'s one isotherm model anchored at its datum."""
    (model,) = face.isotherms
    sorbent = model.parameters.sorbent
    anchor = cast("str", records[sorbent]["anchor_phase"])  # checked by `isotherm_parameters`
    return AdsorbedAnchors(fluid, sorbent, anchor, model)


def _kij(sets: Sequence[_Matched], sorbent: str | None) -> dict[tuple[str, str], float]:
    """k_ij by (component id, component id) from the substream's matched parameter sets other
    than isotherm sets (module docstring). Raises `ValueError` for an entry other than `PR_KIJ`,
    a pair stated twice, a pair on the sorbent, or an isotherm set with an entry that is not
    `isotherm_*`, bound here or not (registration 14.1; PrISMa review S1)."""
    seen: set[frozenset[str]] = set()
    found: dict[tuple[str, str], float] = {}
    for record, ids in _fluid_sets(sets):
        for entry in record.get("entries", ()):
            if entry["property"] != PR_KIJ or len(entry["indices"]) != 2:
                raise ValueError(f"parameter set {record['id']}: {entry['property']} is not read")
            i, j = (ids.get(key) for key in entry["indices"])
            if i is None or j is None:
                continue
            if sorbent in (i, j):
                raise ValueError(f"parameter set {record['id']}: k_ij on the sorbent {sorbent}")
            pair = frozenset((i, j))
            if pair in seen or len(pair) != 2:
                raise ValueError(f"parameter set {record['id']}: k_ij of {i}, {j} again")
            seen.add(pair)
            found[i, j] = float(entry["value"])
    return found


def _fluid_sets(sets: Sequence[_Matched]) -> list[_Matched]:
    """The matched sets that are not isotherm sets. Raises `ValueError` for an isotherm set with
    an entry that is not `isotherm_*`, bound here or not (registration 14.1; review S1)."""
    for record, _ in sets:
        entries = record.get("entries", ()) if has_isotherm(record) else ()
        if any(entry["property"] not in ISOTHERM_PROPERTIES for entry in entries):
            raise ValueError(f"parameter set {record['id']}: an entry that is not isotherm_*")
    return [(record, ids) for record, ids in sets if not has_isotherm(record)]


def _temperature_box(
    records: Sequence[tuple[str, Mapping[str, Any]]], refused: Coded
) -> tuple[float, float]:
    """The intersection of the records' `ideal_gas_cp` validity in T."""
    low, high = -math.inf, math.inf
    for _, record in records:
        bounds = None
        for entry in record.get("entries", ()):
            if entry["property"] == "ideal_gas_cp":
                bounds = entry.get("validity", {}).get("T")
        if bounds is None:
            raise CompositionRefusedError(refused)
        low, high = max(low, float(bounds[0])), min(high, float(bounds[1]))
    if not low < high:
        raise CompositionRefusedError(refused)
    return low, high
