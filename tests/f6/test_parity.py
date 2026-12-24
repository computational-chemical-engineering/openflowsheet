"""ADR 0065 D17 retirement (E-F6-20): `scripts/f6_parity.py --check` and `legacy_family_closed`.

The committed `benchmarks/f6/parity.json` is current and closes no family (five matrix triples
without a compared case block `thermal`, F6-SAT ruling 2, PAR.A1 to A3; `syn001` and `c1` have
unmapped units and pending cases). With the
`thermal` family forced closed, a v2 revision holding a `thermal.*` unit is refused
`legacy_family_closed(thermal, <std model>)` at `binding.admit`; the same unit in a v1 revision
(TH-V1, the legacy route) still runs `VERIFIED`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml

from openflowsheet.messages.catalogue import CATALOGUE
from openflowsheet.revision_v2 import parse
from openflowsheet.units_v2 import binding, parity

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import f6_equivalence as fe  # noqa: E402
import f6_parity  # noqa: E402

#: No matrix triple: the toy families below have no provider.
NO_MATRIX = f6_parity.Matrix({}, {}, {})
#: PAR.A1: the triples of `thermal` no compared corpus case holds, in model and provider order.
OPEN_TRIPLES = [
    ("thermal.compressor", "iapws95-v1"),
    ("thermal.flash", "coolprop-heos-v1"),
    ("thermal.mixer", "coolprop-heos-v1"),
    ("thermal.pump", "coolprop-heos-v1"),
    ("thermal.turbine", "coolprop-heos-v1"),
]
LEGACY = ROOT / "tests/fixtures/schemas/v2/process_revision/valid/legacy_only.yaml"


def test_e_f6_20_the_parity_table_is_current_and_closes_nothing() -> None:
    assert f6_parity.main(["--check"]) == 0
    table = json.loads((ROOT / "benchmarks/f6/parity.json").read_text(encoding="utf-8"))
    assert table["closed"] == [] and parity.CLOSED_MODELS == {}
    thermal = table["families"]["thermal"]
    assert thermal["unmapped"] == [] and not thermal["parity"]
    # F6GAP (rulings §4.2, CAP-PILOT-2 B3): GAP-1 and GAP-2 made TH-C1, TH-C2 and GP-M1 step-1
    # equivalent, F6-WO9a TH-R1 (GAP-3); GP-M2 is `legacy_refused` (GAP-4).
    assert [rid for rid, outcome in thermal["cases"].items() if outcome != "equivalent"] == [
        "S11-GP-M2"
    ]
    # PAR.A1 (F6-SAT ruling 2): exactly these triples block.
    assert thermal["blocking"] == [f"triple({u}, {b}): no_case" for u, b in OPEN_TRIPLES]
    statuses = [triple["status"] for triple in thermal["matrix_triples"]]
    assert (len(statuses), statuses.count("equivalent")) == (16, 10)
    assert [t for t in thermal["matrix_triples"] if t["status"] == "legacy_refused"] == [
        {"unit": "thermal.turbine", "provider": "wilson-ig-v2", "status": "legacy_refused"}
    ]
    # ADR 0065 Amendment 10 (7) (R-1125): GP-M2's legacy leg is S11.A81's typed refusal.
    assert thermal["cases"]["S11-GP-M2"] == "legacy_refused"
    assert thermal["legacy_refused"]["S11-GP-M2"]["registration"] == "S11.A81"
    assert not any(item.startswith("S11-GP-M2") for item in thermal["blocking"])
    assert table["families"]["syn001"]["unmapped"] == [
        "syn001.column",
        "syn001.heat_exchanger",
        "syn001.kinetic_cstr",
    ]


def test_s2_a_unit_with_no_compared_case_blocks_its_family() -> None:
    """Review S2: a mapped unit held by no `compared` case blocks `no_case(<unit>)` instead of
    passing "on all its corpus cases" vacuously; each unit's count is recorded."""
    table = json.loads((ROOT / "benchmarks/f6/parity.json").read_text(encoding="utf-8"))
    syn001 = table["families"]["syn001"]
    # 9 compared cases less GP-M2, `legacy_refused` (ADR 0065 Amendment 10 (7)).
    assert syn001["compared_cases"]["syn001.feed_source"] == 8
    assert syn001["compared_cases"]["syn001.liquid_pump"] == 0
    assert "no_case(syn001.liquid_pump)" in syn001["blocking"]
    assert all(count > 0 for count in table["families"]["thermal"]["compared_cases"].values())
    models = {"x.a": {"std": "std.a"}, "x.b": {"std": "std.b"}}
    corpus = [{"revision_id": "R1", "models": ["x.a"], "status": "compared"}]
    results = {"R1": {"step1": {"equivalent": True}}}
    entry = f6_parity.family_entry(["x.a", "x.b"], models, corpus, results, NO_MATRIX)
    assert entry["compared_cases"] == {"x.a": 1, "x.b": 0}
    assert entry["blocking"] == ["no_case(x.b)"] and not entry["parity"]
    entry = f6_parity.family_entry(["x.a"], models, corpus, results, NO_MATRIX)
    assert entry["blocking"] == [] and entry["parity"]


def _thermal(planted: list[tuple[str, str]]) -> dict[str, Any]:
    """`thermal`'s entry from the committed records and one `equivalent` case per planted pair."""
    models = yaml.safe_load(f6_parity.MAP.read_text(encoding="utf-8"))["models"]
    corpus = json.loads(f6_parity.CORPUS.read_text(encoding="utf-8"))["cases"]
    results = json.loads(f6_parity.EQUIVALENCE.read_text(encoding="utf-8"))["cases"]
    matrix = f6_parity.read_matrix()
    for unit, provider in planted:
        rid = f"PLANTED-{unit}-{provider}"
        method = matrix.counterparts[provider]
        corpus.append(
            {"revision_id": rid, "models": [unit], "status": "compared", "std_method": method}
        )
        results[rid] = {"step1": {"equivalent": True}}
    units = sorted(unit for unit in models if unit.startswith("thermal."))
    found: dict[str, Any] = f6_parity.family_entry(units, models, corpus, results, matrix)
    return found


def test_par_a2_every_open_triple_is_needed_for_parity() -> None:
    entry = _thermal(OPEN_TRIPLES)
    assert entry["parity"] and entry["blocking"] == []
    for left_out in OPEN_TRIPLES:
        entry = _thermal([pair for pair in OPEN_TRIPLES if pair != left_out])
        assert not entry["parity"]
        assert entry["blocking"] == ["triple({}, {}): no_case".format(*left_out)]


def test_par_a3_a_verified_row_without_a_compared_case_blocks() -> None:
    """PAR.A3, and the row's or the case's own status where one of them fails."""
    models = {"x.a": {"std": "std.a"}}
    case = {"revision_id": "R1", "models": ["x.a"], "status": "compared", "std_method": "m.one"}
    results = {"R1": {"step1": {"equivalent": True}}}
    counterparts = {"one": "m.one", "two": "m.two"}

    def blocking(rows: dict[tuple[str, str], str]) -> list[str]:
        matrix = f6_parity.Matrix({"x.a": {"one", "two"}}, counterparts, rows)
        found: list[str] = f6_parity.family_entry(["x.a"], models, [case], results, matrix)[
            "blocking"
        ]
        return found

    one, two = ("std.a", "m.one"), ("std.a", "m.two")
    assert blocking({one: "VERIFIED"}) == []
    assert blocking({one: "VERIFIED", two: "VERIFIED"}) == ["triple(x.a, two): no_case"]
    assert blocking({one: "FAILED"}) == ["triple(x.a, one): FAILED"]
    assert f6_parity.triple_status("VERIFIED", ["legacy_refused", "refused"]) == "refused"
    assert f6_parity.triple_status("VERIFIED", ["legacy_refused"]) == "legacy_refused"


def test_am10_7_legacy_refused_neither_counts_nor_blocks() -> None:
    """ADR 0065 Amendment 10 (7): a listed case whose legacy leg ends in its registered verdict and
    refusal is `legacy_refused` (recorded, not counted, not blocking); the same case with a legacy
    leg that ends otherwise is judged as any other case."""
    rid = "S11-GP-M2"
    _, verdict, refusal = f6_parity.LEGACY_REFUSALS[rid]
    models = {"x.a": {"std": "std.a"}}
    corpus = [
        {"revision_id": "R1", "models": ["x.a"], "status": "compared"},
        {"revision_id": rid, "models": ["x.a"], "status": "compared"},
    ]
    refused = {"equivalent": False, "verdicts": ["VERIFIED", verdict], "refusals": [refusal]}
    results = {"R1": {"step1": {"equivalent": False}}, rid: {"step1": refused}}
    entry = f6_parity.family_entry(["x.a"], models, corpus, results, NO_MATRIX)
    assert entry["cases"] == {"R1": "not_equivalent", rid: "legacy_refused"}
    assert entry["compared_cases"] == {"x.a": 1}
    assert entry["blocking"] == ["R1: not_equivalent"]
    assert entry["legacy_refused"][rid]["verdicts"] == ["VERIFIED", verdict]
    other = {"equivalent": False, "verdicts": ["VERIFIED", "FAILED"], "refusals": []}
    results = {**results, rid: {"step1": other}}
    entry = f6_parity.family_entry(["x.a"], models, corpus, results, NO_MATRIX)
    assert entry["cases"][rid] == "not_equivalent" and entry["compared_cases"] == {"x.a": 2}
    assert f"{rid}: not_equivalent" in entry["blocking"] and entry["legacy_refused"] == {}


def test_g4_2_a_mutated_record_is_not_legacy_refused() -> None:
    """L07-SPEC1 G4.2: the committed GP-M2 record is `legacy_refused`, its refusal a catalogued
    code. Mutated, it is not: a legacy leg failing without the registered code is
    `not_equivalent`, a std leg that is not `VERIFIED` is `refused`; an unlisted case never is."""
    rid = "S11-GP-M2"
    record = json.loads((ROOT / "benchmarks/f6/equivalence.json").read_text(encoding="utf-8"))
    step1 = record["cases"][rid]["step1"]
    assert f6_parity.case_status(rid, step1) == "legacy_refused"
    assert "isentropic_state_two_phase" in f6_parity.LEGACY_REFUSALS[rid][2]
    assert CATALOGUE.entry("isentropic_state_two_phase") is not None
    uncoded = {**step1, "refusals": ["initializer_failed(M): error"]}
    assert f6_parity.case_status(rid, uncoded) == "not_equivalent"
    unverified = {**step1, "verdicts": ["FAILED", step1["verdicts"][1]]}
    assert f6_parity.case_status(rid, unverified) == "refused"
    assert f6_parity.case_status("S11-GP-M1", step1) == "not_equivalent"


@pytest.fixture
def thermal_closed(monkeypatch: pytest.MonkeyPatch) -> dict[str, tuple[str, str]]:
    table = json.loads((ROOT / "benchmarks/f6/parity.json").read_text(encoding="utf-8"))
    closed = {unit: ("thermal", std) for unit, std in table["families"]["thermal"]["std"].items()}
    monkeypatch.setattr(parity, "CLOSED_MODELS", closed)
    return closed


def _rendered(found: tuple[Any, ...]) -> list[str]:
    return [f"{c.code}({', '.join(c.params.values())})" for c in found]


def test_e_f6_20_a_closed_family_is_refused_in_a_v2_revision(
    thermal_closed: dict[str, tuple[str, str]],
) -> None:
    assert CATALOGUE.entry("legacy_family_closed") is not None
    for model, (family, std) in sorted(thermal_closed.items()):
        document: dict[str, Any] = yaml.safe_load(LEGACY.read_text(encoding="utf-8"))
        document["instances"][1]["model"]["id"] = model
        found = _rendered(binding.admit(parse(document)))
        assert f"legacy_family_closed({family}, {std})" in found, model
        assert not any(code.startswith("legacy_unit_not_adaptable") for code in found), model


def test_e_f6_20_the_same_unit_in_a_v1_revision_runs_unchanged(
    thermal_closed: dict[str, tuple[str, str]],
) -> None:
    (case,) = [c for c in fe.load_corpus()["cases"] if c["revision_id"] == "S11-TH-V1"]
    assert {"thermal.flash", "thermal.valve"} <= set(case["models"])
    leg = fe.legacy_leg(fe.legacy_document(case))
    assert leg.status == "VERIFIED", leg.refusal
