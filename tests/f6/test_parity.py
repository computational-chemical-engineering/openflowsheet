"""ADR 0065 D17 retirement (E-F6-20): `scripts/f6_parity.py --check` and `legacy_family_closed`.

The committed `benchmarks/f6/parity.json` is current and closes no family (step 1 blocks
`thermal` on five cases; `syn001` and `c1` have unmapped units and pending cases). With the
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

LEGACY = ROOT / "tests/fixtures/schemas/v2/process_revision/valid/legacy_only.yaml"


def test_e_f6_20_the_parity_table_is_current_and_closes_nothing() -> None:
    assert f6_parity.main(["--check"]) == 0
    table = json.loads((ROOT / "benchmarks/f6/parity.json").read_text(encoding="utf-8"))
    assert table["closed"] == [] and parity.CLOSED_MODELS == {}
    thermal = table["families"]["thermal"]
    assert thermal["unmapped"] == [] and not thermal["parity"]
    assert sorted(rid for rid, outcome in thermal["cases"].items() if outcome != "equivalent") == [
        "S11-GP-M1",
        "S11-GP-M2",
        "S11-TH-C1",
        "S11-TH-C2",
        "S11-TH-R1",
    ]
    assert table["families"]["syn001"]["unmapped"] == [
        "syn001.column",
        "syn001.heat_exchanger",
        "syn001.kinetic_cstr",
    ]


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
