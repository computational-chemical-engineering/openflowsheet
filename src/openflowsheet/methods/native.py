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
(`root_ambiguous`): choosing among roots is F5's (Q5.A10; DECISION F4-WO5b-2).
`evaluate_phase` is that path at one state; `flash` is unsupported (F5).
"""

from __future__ import annotations

import importlib
import math
from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any, Final

import numpy as np
from numpy.typing import NDArray

from openflowsheet.canonical import document_sha256
from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.state import EvaluationState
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
    from openflowsheet.methods.lock_view import DataLock
    from openflowsheet.registry.descriptor import Registered

__all__ = [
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
#: The parameter-set property of `cubic.pr-v1`'s k_ij (ADR 0061 D4's namespaced form; the legacy
#: importer writes it as `records.importers.legacy.PR_KIJ`, DECISION F4-WO5c-2).
PR_KIJ: Final = "cubic.pr_kij"


class NativeProvider:
    """A composed re-implemented method: the frozen provider protocol, `describe_method()` and
    the vectorised `evaluate_points` (module docstring)."""

    def __init__(
        self, face: CubicPR, capabilities: PropertyCapabilities, description: MethodDescription
    ) -> None:
        self.face = face
        self._capabilities = capabilities
        self._description = description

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
        components = self._capabilities.components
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
            out: dict[str, float] = {}
            derivatives: dict[str, dict[str, float]] = {}
            for item in items:
                field = getattr(values, item)
                out[item] = float(field.value[root, k])
                row = {"T": float(field.d_t[root, k]), "P": float(field.d_p[root, k])}
                row |= {f"n_{c}": float(field.d_n[root, k, j]) for j, c in enumerate(components)}
                derivatives[item] = row
            found.append(
                PropertyResult(
                    status="ok",
                    phase_signature=None,
                    values=out,
                    derivatives=derivatives,
                    provider_id=self._capabilities.provider_id,
                    reference_convention=self._capabilities.reference_convention,
                )
            )
        return found

    def evaluate_phase(
        self, request: PropertyRequest, context: EvaluationContext
    ) -> PropertyResult:
        """The frozen protocol at one `EvaluationState` (`evaluate_points` with N = 1)."""
        del context
        state = request.state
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
        """No flash: a native method's phase logic is F5's (ADR 0064)."""
        raise NotImplementedError(f"{self._capabilities.provider_id}: flash is F5's (ADR 0064)")

    def _unsupported(self, message: str) -> PropertyResult:
        return PropertyResult(
            status="unsupported",
            phase_signature=None,
            values={},
            provider_id=self._capabilities.provider_id,
            message=message,
        )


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
    try:
        parameters = factory.parameters(records, _kij(lock, substream))
    except ValueError as error:
        raise CompositionRefusedError(refused) from error
    if convention is None:
        raise CompositionRefusedError(
            Coded("convention_mismatch", {"method": method.id, "convention": "native"})
        )
    try:
        constants = shifts(factory.anchors(parameters), convention, records)
    except ConventionRefusedError as error:
        raise CompositionRefusedError(error.coded) from error
    ids = parameters.components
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
        domain={"T": _temperature_box(records, refused), "P": (0.0, math.inf)},
        uncertainty="the records' (each entry's provenance)",
        data_provenance=f"lock records of substream {substream}",
        thread_safety="thread_safe",
        numerical_limitations=(
            "a FLUID state with more than one real root is refused root_ambiguous (F5 chooses)",
        ),
    )
    phases = tuple(model["phase"] for model in method.payload["phase_models"])
    description = MethodDescription(
        fluid_model=factory.build(parameters).fluid_model,
        phase_models=tuple(PhaseModel(phase, ids) for phase in phases),
        vocabulary_version=VERSION,
        attributes_read=tuple(method.payload["attributes_read"]),
        convention=convention,
        shifts=constants.enthalpy,
        bridges=constants.bridges,
        native_convention=None,
        boundary_records=(),
        entropy_shifts=constants.entropy,
        notices=constants.notices,
        entropy_refused=constants.entropy_refused,
        anchors=constants.native,
    )
    return NativeProvider(factory.build(parameters), capabilities, description)


def _kij(lock: DataLock, substream: str) -> dict[tuple[str, str], float]:
    """k_ij by (component id, component id) from the substream's matched parameter sets (module
    docstring). Raises `ValueError` for an entry other than `PR_KIJ` or a pair stated twice."""
    pairs = lock.components(substream)
    by_sha = {sha: ident for ident, sha in pairs}
    keys = {ident: lock.record(sha).get("identifiers", {}).get("inchikey") for ident, sha in pairs}
    by_key = {key: ident for ident, key in keys.items() if key is not None}
    seen: set[frozenset[str]] = set()
    found: dict[tuple[str, str], float] = {}
    for sha in lock.parameter_sets(substream):
        record = lock.record(sha)
        ids = {}
        for component in record.get("components", ()):
            match = component["match"]
            ident = by_sha.get(match.get("record", "")) or by_key.get(match.get("inchikey", ""))
            if ident is not None:
                ids[component["key"]] = ident
        for entry in record.get("entries", ()):
            if entry["property"] != PR_KIJ or len(entry["indices"]) != 2:
                raise ValueError(f"parameter set {record['id']}: {entry['property']} is not read")
            i, j = (ids.get(key) for key in entry["indices"])
            if i is None or j is None:
                continue
            pair = frozenset((i, j))
            if pair in seen or len(pair) != 2:
                raise ValueError(f"parameter set {record['id']}: k_ij of {i}, {j} again")
            seen.add(pair)
            found[i, j] = float(entry["value"])
    return found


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
