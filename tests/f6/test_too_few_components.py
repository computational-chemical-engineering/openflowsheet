"""X10G-WO3: ADR 0065 Amendment 8 (1), (2) (card ofs-line07-adr0065-am8), admission step 0b.

- A unit whose `coverage` declares `min_components: 2` is refused
  `too_few_components(<unit>, <method>)` on both single-component methods (`composed.iapws95-v1`,
  `composed.coolprop-heos-v1`, payload `max_components: 1`), by `admit` and by `admit_sides`
  alike, and admitted on a multicomponent one.
- `min_components: 1`, or none, is admitted on the single-component methods: the declared count
  decides, not the unit id.
- Step 0a precedes step 0b: a liquid-feed unit with `min_components: 2` on a method that has
  `liquid_excludes` and `max_components: 1` keeps `liquid_components_excluded`.
- Registration refuses a method payload whose `max_components` is not an integer >= 1 (not a
  `bool`): `extension_invalid(<entry point>, /descriptors/0/payload/max_components)`.
- Exactly the two methods declare `max_components`, 1 each (X10G.C10's fact).
- The manifest schema takes `min_components` as an integer >= 1 and nothing else.
- The code is catalogued with exactly the params the step emits.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import pytest

from openflowsheet.messages.catalogue import CATALOGUE
from openflowsheet.registry import ExtensionPackage, Registry, default_registry, discovery
from openflowsheet.registry.capability import admit
from openflowsheet.registry.descriptor import Registered
from openflowsheet.registry.tokens import Coded
from openflowsheet.units_v2.admission import admit_sides, side_ids
from openflowsheet.units_v2.manifest import manifest_problem

SINGLE: Final = ("composed.iapws95-v1", "composed.coolprop-heos-v1")
MULTI: Final = ("composed.pr-c1-v1", "composed.wilson-ig-v2", "cubic.pr-v1")
CODE: Final = "too_few_components"


def _registered() -> dict[str, Registered]:
    return {descriptor.id: descriptor for descriptor in default_registry().descriptors()}


DESCRIPTORS: Final = _registered()
MAT: Final = DESCRIPTORS["mat-v1"]


def _with_coverage(unit: str, **members: Any) -> Registered:
    """`unit`'s descriptor with its `coverage` block's `members` replaced (a test unit)."""
    descriptor = DESCRIPTORS[unit]
    payload = dict(descriptor.payload)
    payload["coverage"] = {**payload["coverage"], **members}
    return replace(descriptor, document={**descriptor.document, "payload": payload})


@pytest.mark.parametrize("method", SINGLE)
def test_a_two_component_unit_is_refused_on_a_single_component_method(method: str) -> None:
    unit = _with_coverage("std.heater", min_components=2)
    verdict = admit(unit, DESCRIPTORS[method], MAT)
    assert not verdict.admitted
    assert verdict.refusal == Coded(CODE, {"unit": "std.heater", "method": method})
    bindings = {side: (DESCRIPTORS[method], MAT) for side in side_ids(unit)}
    assert admit_sides(unit, bindings) == verdict


@pytest.mark.parametrize("method", MULTI)
def test_the_same_unit_is_admitted_on_a_multicomponent_method(method: str) -> None:
    unit = _with_coverage("std.heater", min_components=2)
    verdict = admit(unit, DESCRIPTORS[method], MAT)
    assert verdict.admitted, verdict


@pytest.mark.parametrize("method", SINGLE)
def test_one_component_declared_or_default_is_admitted(method: str) -> None:
    assert "min_components" not in DESCRIPTORS["std.heater"].payload["coverage"]
    assert admit(DESCRIPTORS["std.heater"], DESCRIPTORS[method], MAT).admitted
    unit = _with_coverage("std.heater", min_components=1)
    assert admit(unit, DESCRIPTORS[method], MAT).admitted


def test_step_0a_comes_before_step_0b() -> None:
    """Both steps would refuse (`liquid_excludes` non-empty, `max_components: 1` below the
    unit's 2), so only the order decides which code is returned (review X10G S2)."""
    unit = _with_coverage("std.pump", min_components=2)
    base = DESCRIPTORS["composed.pr-c1-v1"]
    assert base.payload["liquid_excludes"]
    payload = {**base.payload, "max_components": 1}
    method = replace(base, document={**base.document, "payload": payload})
    verdict = admit(unit, method, MAT)
    assert verdict.refusal == Coded(
        "liquid_components_excluded", {"unit": "std.pump", "method": method.id}
    )
    without_0a = replace(
        method, document={**method.document, "payload": {**payload, "liquid_excludes": []}}
    )
    assert admit(unit, without_0a, MAT).refusal == Coded(
        CODE, {"unit": "std.pump", "method": method.id}
    )


def test_only_the_single_record_methods_declare_max_components() -> None:
    declared = {
        descriptor.id: descriptor.payload["max_components"]
        for descriptor in DESCRIPTORS.values()
        if descriptor.kind == "property_method" and "max_components" in descriptor.payload
    }
    assert declared == dict.fromkeys(SINGLE, 1)


@pytest.mark.parametrize(
    ("value", "valid"), [(1, True), (2, True), (7, True), (0, False), (-1, False), ("2", False)]
)
def test_the_schema_takes_a_positive_integer(value: object, valid: bool) -> None:
    manifest = {**DESCRIPTORS["std.heater"].payload}
    manifest["coverage"] = {**manifest["coverage"], "min_components": value}
    found = manifest_problem(manifest)
    assert (found is None) == valid, found
    if not valid:
        assert found == "/coverage/min_components"


def test_the_code_is_catalogued_with_its_params() -> None:
    entry = CATALOGUE.entry(CODE)
    assert entry is not None
    assert set(entry.params) == {"unit", "method"}


def _method_package(**payload: Any) -> ExtensionPackage:
    document: dict[str, Any] = {
        "descriptor_format": "openflowsheet-extension-v1",
        "kind": "property_method",
        "id": "bad.method",
        "version": "1.0.0",
        "title": "bad.method",
        "status": "declared",
        "requires": [],
        "provides": ["conn:mat-v1"],
        "limitations": [],
        "platforms": ["any"],
        "pip_extra": None,
        "data_rights": None,
        "implementation": {"modules": [], "factory": None},
        "payload": payload,
    }
    return ExtensionPackage(
        distribution="bad-dist",
        distribution_version="1.2.3",
        entry_point="bad",
        import_root=Path(__file__).resolve().parents[2],
        document={
            "package_format": "openflowsheet-extension-package-v1",
            "namespace": "bad",
            "descriptors": [document],
        },
    )


@pytest.mark.parametrize(
    ("payload", "valid"),
    [({}, True), ({"max_components": 1}, True), ({"max_components": 3}, True)]
    + [({"max_components": bad}, False) for bad in ("1", 0, -1, True, 1.0, None)],
)
def test_registration_takes_a_positive_integer_max_components(
    payload: dict[str, Any], valid: bool
) -> None:
    registry = Registry.build(
        builtin_tables=discovery.builtin_tables(), packages=[_method_package(**payload)]
    )
    reasons = [record.reason for record in registry.quarantined]
    if valid:
        assert reasons == []
        assert registry.resolve("property_method", "bad.method").id == "bad.method"
    else:
        pointer = "/descriptors/0/payload/max_components"
        assert reasons == [Coded("extension_invalid", {"entry_point": "bad", "pointer": pointer})]
