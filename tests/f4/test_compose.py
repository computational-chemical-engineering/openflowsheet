"""F4-WO2: composition, the delegating methods' identity, and the typed refusals.

E-F4-1 (i) at the `describe()` level (ADR 0063 M2 (i): every field except shifts and identity
hashes equals the legacy provider's; the four fields D2 fixes hold D2's values, DECISION
F4-WO2-1); D2's identity (`implementation_sha256` by ADR 0060 D3, the narrowed `data_sha256`,
recomputed here by an independent route); purity; E-F4-6's `records_not_delegable` (an edited
`m01` N2 record) and `source_conflict` (a test-only `property_source` registration, S12).
The values and derivatives are `test_m2_bitwise.py`'s.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
from dataclasses import fields
from typing import Any

import pytest
from compose_support import (
    METHODS,
    SUBSTREAM,
    WATER_INCHIKEY,
    composed,
    indexed,
    legacy_lock,
    lock_of,
    method,
    stack,
)

from openflowsheet.application.revision_binding import basis_provider
from openflowsheet.material.state import EvaluationState, StreamState
from openflowsheet.methods.compose import (
    STATE_DEFINITION,
    ComposedProvider,
    CompositionRefusedError,
    compose,
)
from openflowsheet.methods.legacy_adapters import iapws95 as iapws95_adapter
from openflowsheet.methods.lock_view import DataLock
from openflowsheet.models.revision_flowsheet import ComponentBasis
from openflowsheet.records import identify
from openflowsheet.records.legacy_views import legacy_path_for
from openflowsheet.records.lock import build_lock, method_entry
from openflowsheet.registry import Registry, discovery
from openflowsheet.thermo import PropertyRequest
from openflowsheet.thermo.iapws95 import M as IAPWS_M

pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")

IDENTITY = {"provider_id", "implementation_sha256", "data_sha256"}
#: D2's four fixed `describe()` fields.
D2_FIXED = {"state_definition": STATE_DEFINITION, "phases": (), "flashes": ("TP",)}


def _legacy(identifier: str) -> Any:
    provider_id, _, _ = METHODS[identifier]
    components = composed(identifier).describe().components
    return basis_provider(ComponentBasis(provider_id, components, {}, record_source=""))


def _independent_sha256(document: Any) -> str:
    """ADR 0002 D3's canonical JSON for strings, objects, arrays and null (sorted keys, no
    whitespace, UTF-8), hashed: an independent route to `document_sha256`."""
    text = json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@pytest.mark.parametrize("identifier", sorted(METHODS))
def test_e_f4_1_i_describe_equals_the_legacy_provider_but_for_identity_and_d2(
    identifier: str,
) -> None:
    provider = composed(identifier)
    legacy = _legacy(identifier).describe()
    described = provider.describe()
    assert described.provider_id == identifier
    for item in fields(legacy):
        name = item.name
        if name in IDENTITY:
            continue
        expected = D2_FIXED.get(name, getattr(legacy, name))
        assert getattr(described, name) == expected, name
    # No convention is composed before F4-WO3: the native one, no shift (DECISION F4-WO2-3).
    description = provider.describe_method()
    assert description.convention == description.native_convention == legacy.reference_convention
    assert description.shifts == {}
    assert description.fluid_model == "split"
    assert [model.phase for model in description.phase_models] == ["LIQUID", "VAPOR"]
    assert all(model.support == legacy.components for model in description.phase_models)
    assert description.vocabulary_version == "vocab-v2"


@pytest.mark.parametrize("identifier", sorted(METHODS))
def test_d2_identity_recomputed_independently(identifier: str) -> None:
    descriptor = method(identifier)
    lock = legacy_lock(identifier)
    provider = compose(descriptor, lock, SUBSTREAM)
    implementation = hashlib.sha256(
        json.dumps(
            [descriptor.descriptor_sha256, descriptor.self_sha256], separators=(",", ":")
        ).encode()
    ).hexdigest()
    assert provider.describe().implementation_sha256 == implementation
    document = lock.document
    narrowed = {
        "lock_format": document["lock_format"],
        "components": list(document["components"]),
        "parameter_sets": list(document["parameter_sets"]),
        "methods": list(document["methods"]),
        "method_options": {},
    }
    own = METHODS[identifier][0] in {"iapws95-v1", "coolprop-heos-v1"}
    expected = _independent_sha256(
        {
            "method_lock": narrowed,
            "delegate_data_sha256": _legacy(identifier).describe().data_sha256 if own else None,
        }
    )
    assert provider.describe().data_sha256 == expected


def test_d2_an_unrelated_method_joining_the_lock_moves_no_data_sha256() -> None:
    """D2: `data_sha256` reads the lock narrowed to the substream and the method."""
    store = stack()
    alone = compose(method("composed.pr-c1-v1"), legacy_lock("composed.pr-c1-v1", store), SUBSTREAM)
    m01 = list(legacy_lock("composed.pr-c1-v1", store).components(SUBSTREAM))
    (water,) = indexed("benchmarks/s05/components.yaml")
    rows = [
        method_entry(SUBSTREAM, method("composed.pr-c1-v1")),
        method_entry("steam", method("composed.iapws95-v1")),
    ]
    lock = build_lock([*m01, ("H2O", water["sha256"])], (), rows, {}, store)
    members = {SUBSTREAM: [ident for ident, _ in m01], "steam": ["H2O"]}
    view = DataLock.resolved(lock, store.record, members)
    together = compose(method("composed.pr-c1-v1"), view, SUBSTREAM)
    assert together.describe().data_sha256 == alone.describe().data_sha256
    steam = compose(method("composed.iapws95-v1"), view, "steam")
    assert steam.describe().components == ("H2O",)


def test_d2_compose_is_pure_fresh_objects_each_call() -> None:
    lock = legacy_lock("composed.pr-c1-v1")
    first = compose(method("composed.pr-c1-v1"), lock, SUBSTREAM)
    second = compose(method("composed.pr-c1-v1"), lock, SUBSTREAM)
    assert isinstance(first, ComposedProvider) and first is not second
    assert first._delegate is not second._delegate
    assert first.describe() == second.describe()


def test_an_evaluation_state_and_its_stream_state_give_one_result() -> None:
    from openflowsheet.compiled import EvaluationContext

    provider = composed("composed.iapws95-v1")
    context = EvaluationContext("t", "0" * 64, None, "exact-double")
    stream = StreamState(n=(1.0,), temperature=400.0, pressure=1.0e5)
    by_stream = provider.evaluate_phase(PropertyRequest(stream, "VAPOR", ("h",), ("T",)), context)
    by_state = provider.evaluate_phase(
        PropertyRequest(EvaluationState.from_stream_state(stream), "VAPOR", ("h",), ("T",)),  # type: ignore[arg-type]
        context,
    )
    assert by_stream == by_state and by_stream.status == "ok"


# -- E-F4-6: records_not_delegable --------------------------------------------------------------


def _refused(identifier: str, lock: Any) -> Any:
    with pytest.raises(CompositionRefusedError) as raised:
        compose(method(identifier), lock, SUBSTREAM)
    return raised.value.coded


def _m01() -> list[tuple[str, str]]:
    return list(legacy_lock("composed.pr-c1-v1").components(SUBSTREAM))


def test_e_f4_6_an_edited_m01_n2_record_is_not_delegable() -> None:
    store = stack()
    components = _m01()
    sha = dict(components)["N2"]
    edited = copy.deepcopy(dict(store.record(sha)))
    entry = next(e for e in edited["entries"] if e["property"] == "critical_temperature")
    entry["value"] = float(entry["value"]) + 1.0
    outcome = identify(edited)
    assert outcome.errors == ()
    edited_sha = store.register(outcome, principal="tester").record_sha256
    assert edited_sha != sha
    lock = lock_of(
        [(ident, edited_sha if ident == "N2" else s) for ident, s in components],
        (),
        [method("composed.pr-c1-v1")],
        store,
    )
    coded = _refused("composed.pr-c1-v1", lock)
    assert coded.code == "records_not_delegable"
    assert dict(coded.params) == {"method": "composed.pr-c1-v1", "substream": SUBSTREAM}


@pytest.mark.parametrize(
    "case",
    [
        "subset",
        "file order",
        "extra parameter set",
        "no parameter set",
        "l01 water",
        "s10 water",
        "not s07",
    ],
)
def test_e_f4_6_records_the_delegate_does_not_read_exactly_are_refused(case: str) -> None:
    store = stack()
    m01 = _m01()
    s10 = legacy_lock("composed.wilson-ig-v2", store)
    wilson = list(s10.components(SUBSTREAM))
    (wilson_set,) = s10.document["parameter_sets"]
    if case == "subset":
        identifier, lock = (
            "composed.pr-c1-v1",
            lock_of(m01[:4], (), [method("composed.pr-c1-v1")], store),
        )
    elif case == "file order":
        swapped = [m01[1], m01[0], *m01[2:]]
        identifier, lock = (
            "composed.pr-c1-v1",
            lock_of(swapped, (), [method("composed.pr-c1-v1")], store),
        )
    elif case == "extra parameter set":
        identifier = "composed.pr-c1-v1"
        lock = lock_of([*m01], (), [method(identifier)], store)
        # A set matched to an m01 record by InChIKey would enter L_m: the delegate does not read it.
        n2 = store.record(dict(m01)["N2"])
        kept = {
            "record_format",
            "record_type",
            "type_version",
            "id",
            "name",
            "sources",
            "synthetic",
        }
        pset = {key: value for key, value in store.record(wilson_set).items() if key in kept}
        pset |= {
            "id": "fixture-n2",
            "entries": [],
            "components": [{"key": "N2", "match": {"inchikey": n2["identifiers"]["inchikey"]}}],
        }
        outcome = identify(pset)
        assert outcome.errors == (), outcome.errors
        set_sha = store.register(outcome, principal="tester").record_sha256
        lock = lock_of(m01, [set_sha], [method(identifier)], store)
    elif case == "no parameter set":
        identifier = "composed.wilson-ig-v2"
        lock = lock_of(wilson, (), [method(identifier)], store)
    elif case in ("l01 water", "s10 water"):
        # Water by InChIKey (`l01`) or by no identifier (`s10`), M ≠ `iapws95.M` (Amendment SL-09).
        identifier = "composed.iapws95-v1"
        path = (
            "benchmarks/l01/components.yaml"
            if case == "l01 water"
            else "benchmarks/s10/records.yaml"
        )
        (row,) = [r for r in indexed(path) if r["record_type"] == "component" and r["id"] == "H2O"]
        assert store.record(row["sha256"])["molar_mass"]["value"] != IAPWS_M
        lock = lock_of([("H2O", row["sha256"])], (), [method(identifier)], store)
    else:
        identifier = "composed.coolprop-heos-v1"
        (row,) = [r for r in indexed("benchmarks/l01/components.yaml") if r["id"] == "N2"]
        lock = lock_of([("N2", row["sha256"])], (), [method(identifier)], store)
    assert _refused(identifier, lock).code == "records_not_delegable"


def _s05_water_edited(store: Any, edit: Any) -> str:
    """The SHA of `s05`'s water after `edit(record)`, registered in the stack's project store."""
    (row,) = indexed("benchmarks/s05/components.yaml")
    record = copy.deepcopy(dict(store.record(row["sha256"])))
    edit(record)
    outcome = identify(record)
    assert outcome.errors == (), outcome.errors
    return str(store.register(outcome, principal="tester").record_sha256)


def test_d2_iapws95_admits_water_by_inchikey_else_cas_with_the_kernels_molar_mass() -> None:
    """D2 (Amendment SL-09): `s05`'s water (CAS only, M = `iapws95.M`) is admitted; the same
    record with M one ulp off, or carrying another substance's InChIKey (the key decides
    before the CAS), or water's InChIKey with the kernel's M, as stated."""
    identifier = "composed.iapws95-v1"
    store = stack()
    (row,) = indexed("benchmarks/s05/components.yaml")
    assert store.record(row["sha256"])["molar_mass"]["value"] == IAPWS_M
    assert "inchikey" not in store.record(row["sha256"])["identifiers"]

    def lock(sha: str) -> DataLock:
        return lock_of([("H2O", sha)], (), [method(identifier)], store)

    assert compose(method(identifier), lock(row["sha256"]), SUBSTREAM).describe().components == (
        "H2O",
    )

    def off(record: Any) -> None:
        record["molar_mass"]["value"] = math.nextafter(IAPWS_M, 1.0)

    def other_key(record: Any) -> None:
        record["identifiers"]["inchikey"] = "UFHFLCQGNIYNRP-UHFFFAOYSA-N"  # hydrogen's

    def water_key(record: Any) -> None:
        record["identifiers"]["inchikey"] = WATER_INCHIKEY

    for edit in (off, other_key):
        assert _refused(identifier, lock(_s05_water_edited(store, edit))).code == (
            "records_not_delegable"
        )
    admitted = compose(method(identifier), lock(_s05_water_edited(store, water_key)), SUBSTREAM)
    assert admitted.describe().components == ("H2O",)


@pytest.mark.parametrize("identifier", ["composed.pr-c1-v1", "composed.wilson-ig-v2"])
def test_the_file_rule_agrees_with_legacy_path_for(identifier: str) -> None:
    """D2 names `records.legacy_views.legacy_path_for`; the composition applies its rule to the
    lock's SHAs and the committed index (DECISION F4-WO2-2)."""
    lock = legacy_lock(identifier)
    shas = [sha for _, sha in lock.components(SUBSTREAM)] + list(lock.document["parameter_sets"])
    assert legacy_path_for([lock.record(sha) for sha in shas]) == METHODS[identifier][1]
    assert iapws95_adapter.WATER_INCHIKEY == WATER_INCHIKEY


# -- E-F4-6: source_conflict (S12, a test-only source registration) ------------------------------


def _test_source(provides: list[str]) -> Any:
    source: dict[str, Any] = {
        "descriptor_format": "openflowsheet-extension-v1",
        "kind": "property_source",
        "id": "test.enthalpy-source",
        "version": "1.0.0",
        "title": "Test-only property source",
        "status": "declared",
        "requires": [],
        "provides": provides,
        "limitations": [],
        "platforms": ["any"],
        "pip_extra": None,
        "data_rights": None,
        "implementation": {"modules": [], "factory": None},
        "payload": {},
    }
    registry = Registry.build(builtin_tables={**discovery.builtin_tables(), "zz-test": [source]})
    return registry.resolve("property_source", "test.enthalpy-source")


def test_e_f4_6_two_sources_of_one_item_without_assign_is_source_conflict() -> None:
    source = _test_source(["vocab:h:1"])
    lock = legacy_lock("composed.pr-c1-v1")
    with pytest.raises(CompositionRefusedError) as raised:
        compose(method("composed.pr-c1-v1"), lock, SUBSTREAM, [source])
    assert raised.value.coded.code == "source_conflict"
    # Amendment X17-A2: the conflict names (item, family); a source without `phases` serves every
    # family, so the first conflicting family, VAPOR, is named (DECISION X17-WO3-7).
    assert dict(raised.value.coded.params) == {
        "item": "h@VAPOR",
        "a": "composed.pr-c1-v1",
        "b": "test.enthalpy-source",
    }
    # An explicit assignment to the method resolves it; to the add-on, 0.6 serves nothing.
    kept = compose(
        method("composed.pr-c1-v1"), lock, SUBSTREAM, [source], {"h": "composed.pr-c1-v1"}
    )
    assert kept.describe().provider_id == "composed.pr-c1-v1"
    with pytest.raises(CompositionRefusedError) as routed:
        compose(
            method("composed.pr-c1-v1"), lock, SUBSTREAM, [source], {"h": "test.enthalpy-source"}
        )
    assert routed.value.coded.code == "construct_unavailable"
    assert dict(routed.value.coded.params) == {
        "construct": "property_source:test.enthalpy-source",
        "foundation": "X17",
    }


def test_a_source_of_an_item_the_method_lacks_is_not_served_by_a_placeholder() -> None:
    source = _test_source(["vocab:cp:1"])
    with pytest.raises(CompositionRefusedError) as raised:
        compose(method("composed.pr-c1-v1"), legacy_lock("composed.pr-c1-v1"), SUBSTREAM, [source])
    assert raised.value.coded.code == "construct_unavailable"


# -- ADR 0060 D3: the implementation sets ------------------------------------------------------


@pytest.mark.parametrize("identifier", sorted(METHODS))
def test_the_implementation_set_holds_adapter_composition_and_delegated_modules(
    identifier: str,
) -> None:
    provider_id = METHODS[identifier][0]
    modules = set(method(identifier).document["implementation"]["modules"])
    legacy = default_legacy_modules(provider_id)
    assert legacy <= modules
    assert {
        "openflowsheet/methods/compose.py",
        "openflowsheet/methods/lock_view.py",
        "openflowsheet/methods/description.py",
        "openflowsheet/thermo/__init__.py",
        "openflowsheet/material/state.py",
        f"openflowsheet/methods/legacy_adapters/{METHODS_ADAPTER[provider_id]}.py",
    } <= modules


METHODS_ADAPTER = {
    "pr-c1-v1": "pr_c1",
    "wilson-ig-v2": "wilson_ig_v2",
    "iapws95-v1": "iapws95",
    "coolprop-heos-v1": "coolprop_heos",
}


def default_legacy_modules(provider_id: str) -> set[str]:
    from openflowsheet.registry import default_registry

    legacy = default_registry().resolve("property_method", provider_id)
    return set(legacy.document["implementation"]["modules"])
