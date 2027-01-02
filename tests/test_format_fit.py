"""FIT-1: the run refuses what it cannot carry (`docs/roadmap/1.0-format-fit.md` section 5, F1 to
F6), and the stream table's phase qualifier accepts what `PhaseId` accepts.

The sheet is feed-valve-sink over the X08 records of `benchmarks/x08/revision.json` (its own
`mat-v1` definition, renamed `sheet`), asked through the public route: `v2_admission`,
`compile_v2` and `run_v2_compiled`."""

from __future__ import annotations

import copy
import json
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import pytest
from jsonschema import Draft202012Validator

from openflowsheet.application import v2_compiled_run, v2_findings
from openflowsheet.application.revision_context import revision_context
from openflowsheet.application.validation import v2_admission
from openflowsheet.material.layout import AttributeKind
from openflowsheet.material.phase_id import PhaseId
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.phase.labels import label
from openflowsheet.records import identify
from openflowsheet.records.importers.legacy import available_records
from openflowsheet.records.stack import LegacyStore, StoreStack
from openflowsheet.records.store import RecordStore
from openflowsheet.registry.tokens import Coded
from openflowsheet.revision_v2 import parse

ROOT: Final = Path(__file__).resolve().parents[1]
DECANTER: Final = json.loads((ROOT / "benchmarks" / "x08" / "revision.json").read_text("utf-8"))
TABLE_SCHEMA: Final = json.loads((ROOT / "schemas" / "stream-table.schema.json").read_text("utf-8"))
STORE: Final = StoreStack(RecordStore.in_memory(), LegacyStore(available_records))

#: A kind a plugin could register: no built-in attribute kind exists.
KNOWN: Final = "poly.lambda0"


def _quantity(value: float, unit: str, dimension: list[int]) -> dict[str, Any]:
    return {
        "value": value,
        "unit": unit,
        "dimension": dimension,
        "meaning": "sheet",
        "role": "fixed",
    }


def _pressure(value: float) -> dict[str, Any]:
    return {"kind": "pressure", **_quantity(value, "Pa", [-1, 1, -2, 0, 0, 0, 0])}


FEED: Final = {
    "t_spec": {"kind": "temperature", **_quantity(298.15, "K", [0, 0, 0, 1, 0, 0, 0])},
    "p_spec": _pressure(1.0e5),
}


def _instance(name: str, model: str, role: str, parameters: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": name,
        "model": {"id": model, "version": "1.0.0", "artifact_ref": None},
        "semantic_role": role,
        "parameters": parameters,
        "policy": {"fidelity": "nominal", "validity": "declared"},
    }


def _stream(name: str, source: str, target: str) -> dict[str, Any]:
    (a, p), (b, q) = source.split("."), target.split(".")
    return {
        "id": name,
        "kind": "material",
        "from": {"instance": a, "port": p},
        "to": {"instance": b, "port": q},
        "definition": "sheet",
    }


def _sheet() -> dict[str, Any]:
    document = copy.deepcopy(DECANTER)
    (definition,) = document["materials"]["definitions"]
    definition["id"] = "sheet"
    definition["substreams"][0]["components"] = ["H", "W"]
    document["component_set"]["components"].sort(key=lambda entry: entry["id"])
    document["instances"] = [
        _instance("feed", "std.feed", "feed", FEED),
        _instance("valve", "std.valve", "valve", {"p_spec": _pressure(9.0e4)}),
        _instance("end", "std.sink", "product_sink", {}),
    ]
    document["connections"] = [
        _stream("A", "feed.outlet", "valve.inlet"),
        _stream("B", "valve.outlet", "end.inlet"),
    ]
    document["specifications"] = [
        {
            "id": f"n_{component}",
            "target": {"variable": f"A@mixed~n[{component}]"},
            "kind": "molar_flow",
            "unit": "mol/s",
            "value": value,
            "tolerance": {"absolute": 1e-9},
            "role": "fixed",
            "provenance": "FIT-1",
        }
        for component, value in (("W", 40.0), ("H", 60.0))
    ]
    return document


def _main(document: dict[str, Any]) -> dict[str, Any]:
    return document["materials"]["definitions"][0]["substreams"][0]


def _solid() -> dict[str, Any]:
    return {
        "id": "solid",
        "kind": "solid",
        "components": ["HO"],
        "conserved_basis": {"preset": "true"},
        "grids": [],
        "attributes": [],
    }


def _attribute(kind: str) -> dict[str, Any]:
    return {"kind": kind, "version": "1.0.0", "components": ["W"], "grid": None}


def _groups(content: dict[str, dict[str, int]], fast: str | None = None) -> dict[str, Any]:
    return {
        "preset": "apparent",
        "species": ["H", "W"],
        "groups": [{"id": name, "content": found} for name, found in content.items()],
        "fast_reactions": fast,
    }


def _unavailable(construct: str, foundation: str) -> Coded:
    return Coded("construct_unavailable", {"construct": construct, "foundation": foundation})


def _refused(
    document: dict[str, Any], store: StoreStack = STORE
) -> tuple[tuple[Coded, ...], tuple[Coded, ...]]:
    """The refusals of `v2_admission`, and those `compile_v2` and the run raise, typed (F4)."""
    admission = v2_admission(parse(copy.deepcopy(document)), store)
    assert admission.outcome == "refused"
    raised = []
    for route in (v2_compiled_run.compile_v2, v2_compiled_run.run_v2_compiled):
        with pytest.raises(v2_compiled_run.V2RunRefusedError) as refused:
            route(copy.deepcopy(document), store, F6_COMPILED_V1)
        raised.append(tuple(refused.value.refusals))
    assert raised[0] == raised[1]
    return tuple(admission.refusals), raised[0]


def _only(document: dict[str, Any], *expected: Coded, store: StoreStack = STORE) -> None:
    assert _refused(document, store) == (expected, expected)


def test_f4_the_plain_sheet_still_runs() -> None:
    run = v2_compiled_run.run_v2_compiled(_sheet(), STORE, F6_COMPILED_V1)
    assert run.result.outcome == "CONVERGED"
    assert run.certificate is not None
    assert run.certificate.verification_status == "VERIFIED"


def test_f1_two_substreams_are_refused() -> None:
    document = _sheet()
    document["materials"]["definitions"][0]["substreams"].append(_solid())
    _only(document, _unavailable("substreams:sheet", "X19"))


def test_f2_an_attribute_of_a_registered_kind_is_the_only_refusal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def later(revision: Any) -> Any:
        base = revision_context(revision)
        kinds = {
            **base.attribute_kinds,
            KNOWN: AttributeKind("component", False, False, "molar_flow"),
        }
        return replace(base, attribute_kinds=kinds)

    for module in (v2_findings, v2_compiled_run):
        monkeypatch.setattr(module, "revision_context", later)
    document = _sheet()
    _main(document)["attributes"] = [_attribute(KNOWN)]
    _only(document, _unavailable(f"attribute:{KNOWN}", "X19"))


def test_f2_an_attribute_of_an_unregistered_kind_is_refused() -> None:
    document = _sheet()
    _main(document)["attributes"] = [_attribute(KNOWN)]
    admitted, raised = _refused(document)
    expected = _unavailable(f"attribute:{KNOWN}", "X19")
    assert raised == (expected,)
    assert expected in admitted


@pytest.mark.parametrize(
    "content",
    [{"H": {"H": 1}, "W": {"W": 1}}, {"H": {"H": 1, "W": 1}, "W": {"W": 1}}],
    ids=["each_group_its_component", "a_lumped_group"],
)
def test_f3_a_group_basis_is_refused(content: dict[str, dict[str, int]]) -> None:
    document = _sheet()
    _main(document)["conserved_basis"] = _groups(content)
    _only(document, _unavailable("conserved_basis:sheet", "X18"))


def test_f3_a_group_basis_with_fast_reactions_is_refused() -> None:
    document = _sheet()
    _main(document)["conserved_basis"] = _groups({"G": {"H": 1, "W": 1}}, fast="fast")
    scope = [_main(document)["id"]]
    reaction = {"id": "r", "stoichiometry": {"H": [-1, 1], "W": [1, 1]}, "scope": scope}
    document["reaction_sets"] = [{"id": "fast", "reactions": [reaction]}]
    expected = _unavailable("conserved_basis:sheet", "X18")
    admitted, raised = _refused(document)
    assert expected in admitted
    assert expected in raised


def _with_unused(*, second_substream: bool) -> dict[str, Any]:
    document = _sheet()
    unused = copy.deepcopy(document["materials"]["definitions"][0])
    unused["id"] = "unused"
    unused["substreams"][0]["conserved_basis"] = _groups({"H": {"H": 1}, "W": {"W": 1}})
    unused["substreams"][0]["attributes"] = [_attribute(KNOWN)]
    unused["substreams"] += [_solid()] if second_substream else []
    document["materials"]["definitions"].append(unused)
    return document


def test_f5_a_definition_no_connection_uses_is_not_refused() -> None:
    document = _with_unused(second_substream=True)
    admission = v2_admission(parse(document), STORE)
    assert [c for c in admission.refusals if c.code == "construct_unavailable"] == []


def _unused_first_and_narrow(*, second_substream: bool) -> dict[str, Any]:
    document = _sheet()
    unused = copy.deepcopy(document["materials"]["definitions"][0])
    unused["id"] = "unused"
    unused["substreams"][0]["components"] = ["W"]
    unused["substreams"] += [_solid()] if second_substream else []
    document["materials"]["definitions"].insert(0, unused)
    return document


@pytest.mark.parametrize("second_substream", [False, True], ids=["one_substream", "two"])
@pytest.mark.parametrize("first", [False, True], ids=["last", "first_with_fewer"])
def test_f5_an_unused_definition_does_not_stop_the_compile(
    first: bool, second_substream: bool
) -> None:
    make = _unused_first_and_narrow if first else _with_unused
    compiled = v2_compiled_run.compile_v2(
        make(second_substream=second_substream), STORE, F6_COMPILED_V1
    )
    plain = v2_compiled_run.compile_v2(_sheet(), STORE, F6_COMPILED_V1)
    assert compiled.data_lock_sha256 == plain.data_lock_sha256


def _two_definitions(**substream: Any) -> dict[str, Any]:
    """The sheet with B on a second definition `second`, whose substream is `sheet`'s but for
    `substream`."""
    document = _sheet()
    second = copy.deepcopy(document["materials"]["definitions"][0])
    second["id"] = "second"
    second["substreams"][0].update(substream)
    document["materials"]["definitions"].append(second)
    document["connections"][1]["definition"] = "second"
    return document


def test_two_definitions_with_different_substream_ids_are_refused() -> None:
    _only(_two_definitions(id="other"), _unavailable("substream_ids:mixed+other", "X19"))


def test_two_definitions_with_one_substream_id_compile() -> None:
    v2_compiled_run.compile_v2(_two_definitions(id="mixed"), STORE, F6_COMPILED_V1)


def test_a_solid_substream_is_refused_in_the_definition_of_a_later_connection() -> None:
    _only(_two_definitions(kind="solid"), _unavailable("substream_kind:second:solid", "X19"))


def test_a_nonconventional_substream_is_refused() -> None:
    admitted, raised = _refused(_two_definitions(kind="nonconventional"))
    expected = _unavailable("substream_kind:second:nonconventional", "X19")
    assert expected in admitted
    assert expected in raised


def test_a_group_basis_with_a_null_preset_is_refused() -> None:
    document = _sheet()
    basis = _groups({"H": {"H": 1}, "W": {"W": 1}})
    basis["preset"] = None
    _main(document)["conserved_basis"] = basis
    _only(document, _unavailable("conserved_basis:sheet", "X18"))


def test_an_attribute_of_the_whole_substream_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    def later(revision: Any) -> Any:
        base = revision_context(revision)
        kinds = {
            **base.attribute_kinds,
            KNOWN: AttributeKind("substream", False, False, "molar_flow"),
        }
        return replace(base, attribute_kinds=kinds)

    for module in (v2_findings, v2_compiled_run):
        monkeypatch.setattr(module, "revision_context", later)
    document = _sheet()
    _main(document)["attributes"] = [{**_attribute(KNOWN), "components": None}]
    _only(document, _unavailable(f"attribute:{KNOWN}", "X19"))


@pytest.mark.parametrize(
    ("basis", "kind", "unit", "foundation"),
    [
        ("segment_mol", "segment_molar_flow", "mol/s", "X20"),
        ("kg", "mass_flow", "kg/s", "X19"),
    ],
)
def test_amounts_that_are_not_mol_are_refused(
    basis: str, kind: str, unit: str, foundation: str
) -> None:
    document = _sheet()
    entry = next(e for e in document["component_set"]["components"] if e["id"] == "H")
    record = json.loads(json.dumps(dict(STORE.record(entry["record"]))))
    record["amount_basis"] = basis
    if basis == "kg":
        del record["molar_mass"]
    else:
        record["molar_mass"]["kind"] = "segment_molar_mass"
    records = RecordStore.in_memory()
    entry["record"], _ = records.add(identify(record).record)
    document["component_set"]["parameter_sets"] = []
    spec = next(s for s in document["specifications"] if s["id"] == "n_H")
    spec["kind"], spec["unit"] = kind, unit
    store = StoreStack(records, LegacyStore(available_records))
    _only(document, _unavailable(f"amount_basis:H:{basis}", foundation), store=store)


def _phase_id_admitted(family: str, qualifier: str) -> bool:
    schema = {**TABLE_SCHEMA["$defs"]["phase_id"], "$defs": TABLE_SCHEMA["$defs"]}
    phase = {"family": family, "qualifier": qualifier, "ordinal": 1}
    return Draft202012Validator(schema).is_valid(phase)


@pytest.mark.parametrize(
    ("qualifier", "accepted"),
    [
        ("CaCO3", True),
        ("CaCO3,calcite", True),
        ("model=langmuir-co2", True),
        ("model=a.b_c.2", True),
        ("a.b:c-d_e", True),
        ("model", True),
        (",calcite", False),
        ("model=", False),
        ("model=2a", False),
        ("model=a.", False),
        ("model=a,b", False),
        ("a b", False),
        ("a(b)", False),
        ("a,", False),
        ("a,b,c", False),
        ("a,b.c", False),
        ("a=b", False),
        ("_a", False),
        ("CaCO3\n", False),
        ("", False),
    ],
)
def test_f6_the_table_accepts_exactly_the_qualifiers_of_a_phase_id(
    qualifier: str, accepted: bool
) -> None:
    try:
        PhaseId("SOLID", qualifier, 1)
        built = True
    except ValueError:
        built = False
    assert built is accepted
    assert _phase_id_admitted("SOLID", qualifier) is accepted


def test_f6_the_phase_id_of_an_adsorbed_phase_is_valid_against_the_table_schema() -> None:
    """The member `stream_table_v2` writes for an isotherm phase (`SOLID(model=<set>)`). No public
    run with an adsorbed phase ends today (`docs/FIT_DECISIONS.md`), so no whole table of one is
    validated here."""
    found = label("SOLID(model=NE)")
    assert found.qualifier == "model=NE"
    assert _phase_id_admitted(found.family, found.qualifier)
