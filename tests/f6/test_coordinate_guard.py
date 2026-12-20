"""F6WO6-S1 ruling 2.5, assertion 18: `binding.admit` refuses, before compile, a v2 unit in a `T`
document `unit_coordinate_unsupported(<instance>, T)` (the probe P4, an untyped `KeyError: 'h'`
before) and a definition off the document's coordinate `thermal_coordinate_mismatch(<definition>)`
(P6, which ran `VERIFIED` before). The documents are the equivalence harness's GP-C1 `std.*`
document with its coordinates changed."""

from __future__ import annotations

import copy
import sys
from pathlib import Path
from typing import Any

from openflowsheet.revision_v2 import parse
from openflowsheet.units_v2.binding import LEGACY_FOUNDATION, admit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import f6_equivalence as fe  # noqa: E402


def _gp_c1(document_coordinate: str, definition_coordinate: str) -> dict[str, Any]:
    (case,) = fe.compared_cases(fe.load_corpus(), ["S11-GP-C1"])
    document, _ = fe.std_document(case, fe.legacy_document(case), fe.load_map())
    document = copy.deepcopy(document)
    document["materials"]["thermal_coordinate"] = document_coordinate
    for definition in document["materials"]["definitions"]:
        definition["thermal_coordinate"] = definition_coordinate
    return document


def _rendered(document: dict[str, Any]) -> list[str]:
    return [f"{c.code}({', '.join(c.params.values())})" for c in admit(parse(document))]


def test_18_the_h_mass_document_is_admitted() -> None:
    assert _rendered(_gp_c1("h_mass", "h_mass")) == []


def test_18_p4_a_v2_unit_in_a_t_document() -> None:
    found = _rendered(_gp_c1("T", "T"))
    assert found == [
        f"unit_coordinate_unsupported({i}, T)" for i in sorted(("F", "H", "D", "KV", "KL"))
    ]


def test_18_p6_a_definition_off_the_document_coordinate() -> None:
    found = _rendered(_gp_c1("T", "h_mass"))
    assert "thermal_coordinate_mismatch(mat)" in found
    assert _rendered(_gp_c1("h_mass", "T")) == ["thermal_coordinate_mismatch(mat)"]


def test_the_legacy_constructs_foundation() -> None:
    assert LEGACY_FOUNDATION == "design-lane"
