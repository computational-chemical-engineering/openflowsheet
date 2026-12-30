"""F6-WO1: E-F6-2, schema part (ADR 0065 D2, D3).

- `model-manifest-v2.schema.json` and `unit-declaration.schema.json` are draft 2020-12, registered
  (`schemas/registry.json`, R-213), closed.
- One valid manifest per D2 shape (`tests/f6/fixtures/manifest-v2/valid/`): a sink without
  sides; a heater with an energy port, a zero-flow form, heat port and curve, coverage and
  equipment; a flash with many inlets, a state point, phase routing and an owned variable; an
  exchanger with two sides; a dynamic drum with a control volume, holdup and state-rate rows and a
  zero-holdup form; a controller with signal ports and structural parameters; a co-simulated
  dynamic variant. Each passes the schema and every D2 rule.
- One invalid fixture per D2 validation rule (`.../invalid/`, a valid fixture with JSON-pointer
  edits), each refused `extension_invalid` at its stated pointer, plus schema refusals of D2's
  table. Every rule of `units_v2.manifest` has a fixture, including one per `inputs` rule of D2
  (Amendment 6; the flash's point takes `inputs: [{variable: h_drum}, {port: vapor}]`).
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator

from openflowsheet.registry import Registry, discovery
from openflowsheet.registry.tokens import Coded
from openflowsheet.schema_check import schema_errors
from openflowsheet.units_v2.manifest import (
    SEMANTIC_ROLES,
    ManifestContext,
    manifest_problem,
    manifest_refusal,
)

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "manifest-v2"
VALID = sorted((FIXTURES / "valid").glob("*.json"))
INVALID = sorted((FIXTURES / "invalid").glob("*.json"))
SCHEMAS = ("model-manifest-v2.schema.json", "unit-declaration.schema.json")
#: D2's validation list as `units_v2.manifest` states it (and the sides partition of D2's table).
RULES = {
    "every row index set resolvable",
    "sides partition: a port in two sides",
    "sides partition: a material port in no side",
    "sides partition: the port's side is another",
    "holdup_balance names a registered holdup kind",
    "every point's side declared",
    "every reactivation key an outlet material port",
    "every phase_routing port an outlet of the point's side",
    "every heat_ports port an energy port, once",
    "every heat_ports side declared",
    "heat_ports runs from the side's inlet or point to its outlet or point",
    "heat_curve names a heat_ports entry",
    "at most one variant_of chain level",
    "every holdup_balance row names a declared volume",
    "volume ids and point ids disjoint",
    # Amendment 6: a state point's `inputs` (E-F6-2: one invalid fixture per `inputs` rule).
    "inputs has two entries",
    "a point with amounts rows declares inputs",
    "a port input names a material port of the point's side",
    "a port input's quantity is T, P or h",
    "a variable input names an x variable without index",
    "a variable input has the spec entry's kind",
    # Amendment 9 (E-F6-2: one invalid fixture per new rule).
    "reactions declared iff a reaction index exists",
    "values_from form: structural, not manipulable, dimensionless, no values/min/max",
    "a values_from parameter needs reactions of multiplicity 1",
    "carried form: not structural, not manipulable, a material port",
    # Amendment 13 and ADR 0066 D2 (F7-WO2a).
    "a point's holdup amounts name a volume of its side",
    "a point with amounts holdup declares inputs",
    "every holdup_balance row has a variable of its kind's field",
    "every state_rate row names an r variable of its state's kind",
    # F7-REVIEW-A, A2 (F7-FIX-A): the twelve documents, and two more.
    "a state_rate row's dimension is its state's per time",
    "a state's dimension is its quantity kind's",
    "a state's quantity kind is registered",
    "a holdup_balance row's dimension is its holdup's per time",
    "a holdup's column has its kind's quantity kind",
    "a holdup's column has its row's index",
    "one row per volume, holdup kind and index",
    "one row per rate state",
    "every holdup column has a row",
    "every rate state has a row",
    "no state_rate row on a unit without a dynamic mode",
    "a non-material holdup is one its volume lists",
    "an internal energy only in a volume with energy",
    "every holdup_balance row has a column of its own",
    # `docs/design/F7-rulings-R3.md` sections 2 and 7 (F7-WO6e).
    "a default_from names a parameter of the same kind without a default of its own",
    "no default_from on a unit that runs steady",
    "separated_contents names a routed point over a volume",
    "separated_contents has the outlets of the routing",
    "an outlet's law is a choice of the known laws",
    "every name of separated_contents exists and has its kind",
    # ADR 0083 D8 (TX-WO8b).
    "only a co-simulated unit has an exchange",
    "an exchange receives by signal inlets",
    "a flow of an exchange is that of an energy port",
}


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _set(document: Any, pointer: str, value: Any) -> None:
    parts = [part.replace("~1", "/").replace("~0", "~") for part in pointer.split("/")[1:]]
    node = document
    for part in parts[:-1]:
        node = node[int(part)] if isinstance(node, list) else node[part]
    last = parts[-1]
    if isinstance(node, list):
        node[int(last)] = value
    else:
        node[last] = value


def _invalid(path: Path) -> tuple[dict[str, Any], ManifestContext, dict[str, Any]]:
    fixture = _load(path)
    document = copy.deepcopy(_load(FIXTURES / "valid" / f"{fixture['base']}.json"))
    for pointer, value in fixture["set"].items():
        _set(document, pointer, value)
    manifests = {
        model: _load(FIXTURES / "valid" / f"{name}.json")
        for model, name in fixture.get("context_manifests", {}).items()
    }
    return document, ManifestContext(manifests=manifests), fixture


@pytest.mark.parametrize("name", SCHEMAS)
def test_the_schemas_are_draft_2020_12_registered_and_closed(name: str) -> None:
    schema = _load(ROOT / "schemas" / name)
    Draft202012Validator.check_schema(schema)
    assert schema["$id"].endswith("/" + name)
    assert schema["description"].startswith("DRAFT until ADR 0065 is Accepted")
    assert schema["additionalProperties"] is False
    assert name in _load(ROOT / "schemas" / "registry.json")


def test_one_valid_fixture_per_d2_shape() -> None:
    assert {path.stem for path in VALID} == {
        "sink-minimal",
        "drum-contents-point",
        "heater-energy-forms",
        "flash-point-routing",
        "exchanger-two-sides",
        "drum-holdup-dynamic",
        "controller-signals",
        "cosimulation-variant",
        "cosimulation-exchange",
        "drum-separated-contents",
        "controller-default-from",
    }


@pytest.mark.parametrize("path", VALID, ids=lambda p: p.stem)
def test_valid_manifest_passes_the_schema_and_every_d2_rule(path: Path) -> None:
    manifest = _load(path)
    assert schema_errors("model-manifest-v2.schema.json", manifest) == []
    assert manifest_problem(manifest) is None
    assert manifest_refusal(manifest, entry_point="acme", where="/descriptors/0") is None


@pytest.mark.parametrize("path", INVALID, ids=lambda p: p.stem)
def test_invalid_manifest_is_refused_with_its_code_where_it_is_wrong(path: Path) -> None:
    manifest, context, fixture = _invalid(path)
    expected = fixture["refusal"]
    assert manifest_problem(manifest, context) == expected["pointer"], fixture["rule"]
    refusal = manifest_refusal(
        manifest, entry_point="acme", where="/descriptors/2", context=context
    )
    assert refusal == Coded(
        expected["code"],
        {"entry_point": "acme", "pointer": "/descriptors/2/payload" + expected["pointer"]},
    )


def test_every_d2_rule_has_an_invalid_fixture() -> None:
    rules = {_load(path)["rule"] for path in INVALID}
    assert rules >= RULES
    assert all(_load(path)["refusal"]["code"] == "extension_invalid" for path in INVALID)


def test_a_steady_unit_needs_no_holdup_columns() -> None:
    """ADR 0066 A-3: the holdup_balance row of a steady unit stays algebraic (it places PTC's mass
    matrix, ADR 0008 D3), so its manifest declares no N or U; a dynamic one must."""
    drum = _load(FIXTURES / "valid" / "drum-holdup-dynamic.json")
    manifest = _load(FIXTURES / "valid" / "heater-energy-forms.json")
    manifest["control_volumes"] = drum["control_volumes"]
    for row, held in zip(manifest["rows"][:2], drum["rows"][:2], strict=True):
        row["accumulation"] = held["accumulation"]
    assert manifest["modes"] == ["steady"] and manifest["internal_variables"] == []
    assert schema_errors("model-manifest-v2.schema.json", manifest) == []
    assert manifest_problem(manifest) is None
    manifest["modes"] = ["steady", "dynamic"]
    assert manifest_problem(manifest) == "/rows/0/accumulation/holdup/kind"


def test_two_volumes_with_a_column_each_are_valid() -> None:
    """The columns are counted, so a second volume needs its own and may have them; one `K`
    variable with `index: holdup_kind` serves both non-material kinds of a volume."""
    manifest = _load(FIXTURES / "valid" / "drum-contents-point.json")
    (volume,), (amounts, _, wall, *_) = manifest["control_volumes"], manifest["rows"]
    manifest["control_volumes"].append({**volume, "id": "jacket"})
    volume["non_material"].append({"kind": "angular_momentum"})
    second, rotor = copy.deepcopy(amounts), copy.deepcopy(wall)
    second["accumulation"]["holdup"]["cv"] = "jacket"
    rotor["accumulation"]["holdup"]["kind"] = "angular_momentum"
    rotor["dimension"] = [2, 1, -2, 0, 0, 0, 0]
    manifest["rows"] += [second, rotor]
    manifest["internal_variables"].append(
        {"name": "n_jacket", "field": "N", "quantity_kind": "amount", "index": "carried"}
    )
    assert manifest_problem(manifest) is None
    manifest["internal_variables"].append(
        {"name": "n_third", "field": "N", "quantity_kind": "amount", "index": "carried"}
    )
    last = len(manifest["internal_variables"]) - 1
    assert manifest_problem(manifest) == f"/internal_variables/{last}"


def test_every_built_in_manifest_is_valid() -> None:
    entries = Registry.build(builtin_tables=discovery.builtin_tables(), packages=[]).descriptors(
        ("unit_model",)
    )
    v2 = [e.document for e in entries if e.document["payload"].get("manifest_format")]
    assert len(v2) >= 14
    assert [d["id"] for d in v2 if manifest_problem(d["payload"]) is not None] == []


def test_the_variant_rule_reads_its_context_only() -> None:
    """A variant naming a model the context does not hold is not judged (the registry resolves
    it); naming a steady model is valid; naming a variant is refused."""
    manifest, context, _ = _invalid(FIXTURES / "invalid" / "variant-two-levels.json")
    assert manifest_problem(manifest) is None
    steady = _load(FIXTURES / "valid" / "sink-minimal.json")
    assert manifest_problem(manifest, ManifestContext(manifests={"acme.vessel": steady})) is None
    assert manifest_problem(manifest, context) == "/variant_of"


def test_holdup_kinds_come_from_the_context() -> None:
    manifest = _load(FIXTURES / "valid" / "drum-holdup-dynamic.json")
    narrowed = ManifestContext(holdup_kinds=frozenset({"amount", "internal_energy"}))
    assert manifest_problem(manifest, narrowed) == "/rows/2/accumulation/holdup/kind"


def test_d15_semantic_roles_extend_the_v1_enum() -> None:
    v1 = _load(ROOT / "schemas" / "process-revision.schema.json")
    found: list[list[str]] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            if "semantic_role" in node and "enum" in node["semantic_role"]:
                found.append(node["semantic_role"]["enum"])
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(v1)
    assert found and all(enum == list(SEMANTIC_ROLES[:14]) for enum in found)
    assert SEMANTIC_ROLES[14:] == ("utility", "controller", "shaft", "relief_device")


SHA = "0" * 63 + "1"
DECLARATION: dict[str, Any] = {
    "declaration_format": "openflowsheet-unit-declaration-v1",
    "instance": "T1/U-HEAT",
    "model": ["std.heater", "1.0.0", SHA, SHA],
    "mode": "steady",
    "ports": [
        {"port": "inlet", "connections": ["S1"], "definition_sha256": SHA},
        {"port": "duty", "connections": [], "definition_sha256": None},
    ],
    "sides": [{"side": "main", "method_set_sha256": SHA}],
    "structural_parameters": {"work_model": "isentropic"},
    "state_points": [
        {
            "id": "out",
            "spec": [["h", "specific"], ["P", "molar"]],
            "candidates": "LIQUID+VAPOR",
            "side": "main",
        }
    ],
    "control_volumes": [],
    "rows": ["n_balance", "h_balance"],
    "owned_variables": ["T1/U-HEAT~Q[duty]"],
    "parameters": ["T1/U-HEAT~p[dp]"],
    "forms": ["inlet_dormant"],
    "routing": [],
}


def test_d3_declaration_schema_admits_a_declaration_and_refuses_its_errors() -> None:
    assert schema_errors("unit-declaration.schema.json", DECLARATION) == []
    for pointer, value in (
        ("/model", ["std.heater", "1.0.0", SHA]),  # four members
        ("/instance", "T1//U"),  # an instance path
        ("/owned_variables", ["U-HEAT.Q"]),  # a v2 id holds `~`
        ("/structural_parameters", {"dp": [1.0]}),
        ("/values", {"dp": 1.0}),  # numeric values are not in it (closed)
    ):
        document = copy.deepcopy(DECLARATION)
        _set(document, pointer, value)
        assert schema_errors("unit-declaration.schema.json", document), pointer
