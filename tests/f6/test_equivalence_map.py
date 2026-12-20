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
