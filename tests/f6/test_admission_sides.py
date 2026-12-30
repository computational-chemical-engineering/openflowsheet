"""F6-WO2: E-F6-3, per-side admission (ADR 0065 D5), and D15's semantic roles.

- Over the full `admission_matrix` (every registered unit × method, on every registered connection
  definition) of the built-in registry and of the built-ins plus a probe package, every single-side
  verdict of `admit_sides` equals ADR 0060 D5's (`capability.admit`) bitwise: the same list, equal
  as dataclasses and as canonical JSON bytes.
- A two-side probe (`probe.exchanger`, sides `hot` and `cold` with their own `requires`) is
  admitted per side, with a different method on each side, and refused naming the failing side
  (`capability_missing` plus `params.side`, the first failing side in manifest order, the
  unit-level `requires` conjoined to each side's).
- D15: `semantic_role_mismatch(<instance>)` for a role the unit does not list (`other` always
  passes), and the code is catalogued; the 18 built-in `semantic_role` descriptors are registered.
- `scripts/coverage_matrix.py`'s verdict rows on the probe registry; its committed table is clean.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from openflowsheet.messages.catalogue import CATALOGUE
from openflowsheet.registry import ExtensionPackage, Registry, discovery
from openflowsheet.registry.capability import Admission, admit
from openflowsheet.registry.tokens import Coded
from openflowsheet.units_v2.admission import admit_sides, role_refusal, side_ids
from openflowsheet.units_v2.manifest import SEMANTIC_ROLE_DESCRIPTIONS, SEMANTIC_ROLES

ROOT = Path(__file__).resolve().parents[2]
VALID = Path(__file__).resolve().parent / "fixtures" / "manifest-v2" / "valid"

coverage_matrix = pytest.importorskip("coverage_matrix")


def _manifest(name: str) -> dict[str, Any]:
    document: dict[str, Any] = json.loads((VALID / f"{name}.json").read_text(encoding="utf-8"))
    return document


def _descriptor(kind: str, identifier: str, **fields: Any) -> dict[str, Any]:
    document: dict[str, Any] = {
        "descriptor_format": "openflowsheet-extension-v1",
        "kind": kind,
        "id": identifier,
        "version": "1.0.0",
        "title": identifier,
        "status": "declared",
        "requires": [],
        "provides": [],
        "limitations": [],
        "platforms": ["any"],
        "pip_extra": None,
        "data_rights": None,
        "implementation": {"modules": [], "factory": None},
        "payload": {},
    }
    document.update(fields)
    return document


def _probe_package() -> ExtensionPackage:
    """Four methods on `nTP-v1` and two v2 units: `probe.heater` (no `sides`: one side `main`)
    and `probe.exchanger` (sides `hot`, `cold`; unit-level `x:probe.surface`)."""
    phases = ["phase:LIQUID", "phase:VAPOR"]
    methods = {
        "probe.full": ["x:probe.surface", "x:probe.h_mass", *phases],
        "probe.bare": ["x:probe.surface", "x:probe.h_mass"],
        "probe.flat": ["x:probe.h_mass", *phases],
        "probe.none": [],
    }
    exchanger = _manifest("exchanger-two-sides")
    exchanger["sides"][0]["requires"] = [["x:probe.h_mass"]]
    exchanger["sides"][1]["requires"] = [["x:probe.h_mass"], phases]
    descriptors = [
        _descriptor("property_method", name, provides=["conn:nTP-v1", *tokens])
        for name, tokens in methods.items()
    ]
    descriptors += [
        _descriptor(
            "unit_model",
            "probe.heater",
            requires=[["conn:nTP-v1"]],
            payload=_manifest("heater-energy-forms"),
        ),
        _descriptor(
            "unit_model",
            "probe.exchanger",
            requires=[["conn:nTP-v1"], ["x:probe.surface"]],
            payload=exchanger,
        ),
    ]
    return ExtensionPackage(
        distribution="probe-dist",
        distribution_version="1.0.0",
        entry_point="probe",
        import_root=ROOT,
        document={
            "package_format": "openflowsheet-extension-package-v1",
            "namespace": "probe",
            "descriptors": descriptors,
        },
    )


@pytest.fixture(scope="module")
def builtin() -> Registry:
    return Registry.build(builtin_tables=discovery.builtin_tables())


@pytest.fixture(scope="module")
def probed() -> Registry:
    registry = Registry.build(
        builtin_tables=discovery.builtin_tables(), packages=[_probe_package()]
    )
    assert not registry.quarantined, registry.quarantined
    return registry


def _bytes(admission: Admission) -> bytes:
    return json.dumps(admission.as_document(), sort_keys=True).encode("utf-8")


# ---------------------------------------------------------------------------------------------
# E-F6-3: single-side verdicts are D5's, bitwise


@pytest.mark.parametrize("which", ["builtin", "probed"])
def test_e_f6_3_every_single_side_verdict_is_d5s(
    which: str, request: pytest.FixtureRequest, capsys: pytest.CaptureFixture[str]
) -> None:
    registry: Registry = request.getfixturevalue(which)
    expected: list[Admission] = []
    found: list[Admission] = []
    for definition in registry.descriptors(("connection_definition",)):
        for verdict in registry.admission_matrix(definition.id):
            if side_ids(verdict.unit) != ("main",):
                continue
            expected.append(verdict.admission)
            found.append(admit_sides(verdict.unit, {"main": (verdict.method, definition)}))
    units = [u for u in registry.descriptors(("unit_model",)) if side_ids(u) == ("main",)]
    methods = registry.descriptors(("property_method",))
    definitions = registry.descriptors(("connection_definition",))
    assert len(expected) == len(units) * len(methods) * len(definitions) > 0
    assert found == expected
    assert [_bytes(item) for item in found] == [_bytes(item) for item in expected]
    admitted = sum(item.admitted for item in expected)
    with capsys.disabled():
        print(
            f"\nE-F6-3 ({which}): {len(expected)} single-side verdicts equal D5's "
            f"({len(units)} units x {len(methods)} methods x {len(definitions)} definitions; "
            f"{admitted} admitted, {len(expected) - admitted} refused)"
        )
    if which == "probed":
        heater = registry.resolve("unit_model", "probe.heater")
        assert side_ids(heater) == ("main",)
        assert any(item.admitted for item in expected) and not all(i.admitted for i in expected)


# ---------------------------------------------------------------------------------------------
# E-F6-3: the two-side probe


def _sides(registry: Registry, hot: str, cold: str, definition: str = "nTP-v1") -> Admission:
    unit = registry.resolve("unit_model", "probe.exchanger")
    conn = registry.resolve("connection_definition", definition)
    return admit_sides(
        unit,
        {
            "hot": (registry.resolve("property_method", hot), conn),
            "cold": (registry.resolve("property_method", cold), conn),
        },
    )


def _missing(method: str, capability: str, side: str) -> Coded:
    params = {"unit": "probe.exchanger", "method": method, "capability": capability}
    return Coded("capability_missing", {**params, "side": side})


def test_e_f6_3_the_two_side_probe_is_admitted_per_side(probed: Registry) -> None:
    unit = probed.resolve("unit_model", "probe.exchanger")
    assert side_ids(unit) == ("hot", "cold")
    both = _sides(probed, "probe.full", "probe.full")
    assert both.admitted and both.refusal is None
    # The hot side needs no phase token: a method without one serves it.
    mixed = _sides(probed, "probe.bare", "probe.full")
    assert mixed.admitted and mixed.refusal is None
    # Each side alone is not D5's verdict on the unit-level `requires` only: the cold side's
    # phase clause refuses `probe.bare`, which D5 admits.
    method = probed.resolve("property_method", "probe.bare")
    assert admit(unit, method, probed.resolve("connection_definition", "nTP-v1")).admitted


def test_e_f6_3_the_two_side_probe_is_refused_naming_the_failing_side(probed: Registry) -> None:
    cold = _sides(probed, "probe.full", "probe.bare")
    assert not cold.admitted
    assert cold.refusal == _missing("probe.bare", "phase:LIQUID|phase:VAPOR", "cold")
    # Both sides fail: the first in manifest order is named.
    first = _sides(probed, "probe.none", "probe.bare")
    assert first.refusal == _missing("probe.none", "x:probe.h_mass", "hot")
    # The unit-level clause is conjoined to each side's: `probe.flat` lacks `x:probe.surface`.
    level = _sides(probed, "probe.full", "probe.flat")
    assert level.refusal == _missing("probe.flat", "x:probe.surface", "cold")
    # Step 1 per side: no method here provides `conn:mat-v1`.
    step1 = _sides(probed, "probe.full", "probe.full", definition="mat-v1")
    assert step1.refusal == _missing("probe.full", "conn:mat-v1", "hot")
    for refused in (cold, first, level, step1):
        assert refused.refusal is not None and refused.refusal.code in CATALOGUE
        assert CATALOGUE.entry("capability_missing").params["side"].optional  # type: ignore[union-attr]


def test_the_bindings_must_name_exactly_the_sides(probed: Registry) -> None:
    unit = probed.resolve("unit_model", "probe.exchanger")
    method = probed.resolve("property_method", "probe.full")
    conn = probed.resolve("connection_definition", "nTP-v1")
    with pytest.raises(ValueError, match="has sides"):
        admit_sides(unit, {"hot": (method, conn)})
    with pytest.raises(ValueError, match="has sides"):
        admit_sides(unit, {"main": (method, conn)})


# ---------------------------------------------------------------------------------------------
# D15: semantic roles


def test_d15_semantic_role_mismatch_is_triggered_and_catalogued() -> None:
    heater = _manifest("heater-energy-forms")
    assert heater["semantic_roles"] == ["heater", "utility"]
    assert role_refusal("E-101", "heater", heater) is None
    assert role_refusal("E-101", "utility", heater) is None
    assert role_refusal("E-101", "other", heater) is None
    refusal = role_refusal("E-101", "pump", heater)
    assert refusal == Coded("semantic_role_mismatch", {"instance": "E-101"})
    entry = CATALOGUE.entry("semantic_role_mismatch")
    assert entry is not None and entry.complete and list(entry.params) == ["instance"]


def test_d15_the_18_built_in_semantic_roles_are_registered(builtin: Registry) -> None:
    roles = builtin.descriptors(("semantic_role",))
    assert len(roles) == 18 and len(SEMANTIC_ROLES) == 18
    assert sorted(role.id for role in roles) == sorted(SEMANTIC_ROLES)
    assert tuple(SEMANTIC_ROLE_DESCRIPTIONS) == SEMANTIC_ROLES
    for role in roles:
        assert role.payload == {"description": SEMANTIC_ROLE_DESCRIPTIONS[role.id]}
        assert role.origin == "builtin" and role.stability == "preview"
        assert role.requires == () and role.provides == ()
    # Every role a v2 fixture lists is registered.
    listed = {r for path in VALID.glob("*.json") for r in _manifest(path.stem)["semantic_roles"]}
    assert listed <= set(SEMANTIC_ROLES)


# ---------------------------------------------------------------------------------------------
# The coverage matrix's verdict table (D16 skeleton)


def test_the_verdict_rows_cover_the_v2_native_units(probed: Registry) -> None:
    rows = coverage_matrix.verdict_rows(probed)
    units = {row["unit"] for row in rows}
    # The legacy units are outside; SL-18a's `std.json` registers the `std.*` seed units (F6-W5b1:
    # `std.valve`; F6-W5b1b: `std.splitter`; F6-W5b2: `std.mixer`, `std.heater`; F6-W5b3:
    # `std.pump`, `std.compressor`; X08-WO2: `std.decanter`; W3-WO2b: `std.conversion_reactor`;
    # W3-WO3b: `std.component_separator`; F6-WO7b1: `std.pid`;
    # X13-UNITS: the four reactors; TX-WO4: the two dynamic units).
    assert units == {
        "probe.heater", "probe.exchanger", "std.feed", "std.sink", "std.turbine", "std.valve",
        "std.splitter", "std.mixer", "std.heater", "std.pump", "std.compressor",
        "std.flash", "std.decanter", "std.conversion_reactor", "std.component_separator",
        "std.pid", "std.gibbs_reactor", "std.equilibrium_reactor", "std.cstr", "std.pfr",
        "std.flash.dynamic", "std.pid.dynamic",
    }  # fmt: skip
    methods = len(probed.descriptors(("property_method",)))
    probes = [row for row in rows if row["unit"].startswith("probe.")]
    # Both probe units name `conn:nTP-v1`, so `mat-v1` is not on their definition axis.
    assert len(probes) == 2 * methods and {row["definition"] for row in probes} == {"nTP-v1"}
    # The `std.*` units name `conn:mat-v1` only; `std.pid`, without a material port, is crossed
    # with `mat-v1` alone (DECISION F6-WO7b-6).
    std = [row for row in rows if row["unit"].startswith("std.")]
    assert len(std) == 20 * methods and {row["definition"] for row in std} == {"mat-v1"}
    assert len(rows) == len(probes) + len(std)
    assert coverage_matrix.untyped(rows, CATALOGUE) == []
    by_key = {(r["unit"], r["method"], r["definition"]): r for r in rows}
    cold = by_key[("probe.exchanger", "probe.bare", "nTP-v1")]
    assert cold["refusal"]["params"]["side"] == "cold"
    assert by_key[("probe.exchanger", "probe.full", "nTP-v1")]["admitted"]
    # Mutation control: an uncatalogued refusal code is reported.
    broken = [dict(cold, refusal={"code": "not_a_code", "params": {}})]
    assert coverage_matrix.untyped(broken, CATALOGUE) == [
        "probe.exchanger/probe.bare/nTP-v1: not_a_code"
    ]


def test_the_committed_verdict_table_is_clean(builtin: Registry) -> None:
    """The committed table's verdict half (every row without its F6-W5b6a `case` and its X10G
    `class` and `counterpart`) is the regenerated one, with no untyped refusal; its case half is
    `test_coverage_cases.py`'s, its classes `test_coverage_ci.py`'s."""
    rows = coverage_matrix.verdict_rows(builtin)
    committed = json.loads(coverage_matrix.TABLE.read_text(encoding="utf-8"))["rows"]
    later = ("case", "class", "counterpart")
    assert [{k: v for k, v in row.items() if k not in later} for row in committed] == rows
    assert coverage_matrix.untyped(rows, CATALOGUE) == []
