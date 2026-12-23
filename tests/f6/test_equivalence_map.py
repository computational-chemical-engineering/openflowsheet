"""F6-WO6 equivalence map and std documents (ruling `docs/derivations/F6WO6-S1-ruling.md`
assertions 2 and 3; ADR 0065 D17). Builds documents only; nothing is solved."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import f6_equivalence as fe  # noqa: E402

MODELS = fe.load_map()
CORPUS = fe.load_corpus()
COMPARED = fe.compared_cases(CORPUS)


def test_2_map_equals_the_registered_counterparts() -> None:
    assert {model: entry["std"] for model, entry in MODELS.items()} == CORPUS["counterparts"]


def test_the_corpus_counts() -> None:
    assert (len(CORPUS["cases"]), len(COMPARED)) == (87, 9)


@pytest.mark.parametrize("case", COMPARED, ids=[c["revision_id"] for c in COMPARED])
def test_3_std_document_header_and_ids(case: dict[str, Any]) -> None:
    legacy = fe.legacy_document(case)
    document, _ = fe.std_document(case, legacy, MODELS)
    materials = document["materials"]
    assert materials["thermal_coordinate"] == "h_mass"
    assert {d["thermal_coordinate"] for d in materials["definitions"]} == {"h_mass"}
    assert document["convention"] == case["step1_convention"]
    assert document["property_methods"] == {"default": case["std_method"], "overrides": []}
    assert [i["id"] for i in document["instances"]] == [i["id"] for i in legacy["instances"]]
    assert [c["id"] for c in document["connections"]] == [c["id"] for c in legacy["connections"]]
    assert {i["model"]["id"] for i in document["instances"]} == {
        MODELS[i["model"]["id"]]["std"] for i in legacy["instances"]
    }


def test_s3_a_splitter_takes_its_branches_in_the_map_order() -> None:
    """Review S3: TH-R1's splitter maps `recycle` and `purge` onto `std.splitter`'s `outlet` (the
    map lists recycle first). With the legacy document listing the purge connection first, the
    std document still lists the recycle branch first, so `split_fraction` stays on recycle; the
    other connections keep their places."""
    (case,) = [c for c in COMPARED if c["revision_id"] == "S11-TH-R1"]
    legacy = fe.legacy_document(case)
    connections = legacy["connections"]
    (splitter,) = [i["id"] for i in legacy["instances"] if i["model"]["id"].endswith("splitter")]
    assert list(MODELS[_model(legacy, splitter)]["ports"]) == ["recycle", "purge"]
    branch = {
        c["from"]["port"]: k for k, c in enumerate(connections) if c["from"]["instance"] == splitter
    }
    recycle, purge = branch["recycle"], branch["purge"]
    assert recycle < purge  # the registered document: the two orders agree
    expected = [c["id"] for c in connections]
    connections[recycle], connections[purge] = connections[purge], connections[recycle]
    document, _ = fe.std_document(case, legacy, MODELS)
    assert [c["id"] for c in document["connections"]] == expected
    outlets = [c["id"] for c in document["connections"] if c["from"]["instance"] == splitter]
    assert outlets == [expected[recycle], expected[purge]]


def test_gap3_the_tear_is_the_legacy_routes_from_document_data(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """GAP-3: TH-R1's std document declares one tear, on the recycle connection S8 the legacy
    route tears, seeded dormant at the feed's specified T and P (the mixer's computed inlet);
    no legacy run is made. The acyclic cases declare none."""

    def no_run(*_: Any, **__: Any) -> Any:
        raise AssertionError("the tear start must not read a run")

    monkeypatch.setattr("openflowsheet.orchestrator.executor.execute_plan", no_run)
    monkeypatch.setattr(fe, "run_legacy", no_run)
    found = {}
    for case in COMPARED:
        document, _ = fe.std_document(case, fe.legacy_document(case), MODELS)
        for c in document["connections"]:
            if "initialization_hint" in c:
                hint = c["initialization_hint"]
                found[case["revision_id"], c["id"]] = {k: q["value"] for k, q in hint.items()}
    (case,) = [c for c in COMPARED if c["revision_id"] == "S11-TH-R1"]
    given = {
        s["target"]["path"]: s["value"]
        for s in fe.legacy_document(case)["specifications"]
        if s["target"]["object_id"] == "S1"
    }
    assert found == {
        ("S11-TH-R1", "S8"): {
            "S8@mixed~n[H2O]": 0.0,
            "S8~T": given["state.T"],
            "S8~P": given["state.P"],
        }
    }


def _model(legacy: dict[str, Any], instance: str) -> str:
    (model,) = [i["model"]["id"] for i in legacy["instances"] if i["id"] == instance]
    return str(model)
