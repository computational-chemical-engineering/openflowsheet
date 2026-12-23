"""E-F6-19: the committed table `benchmarks/f6/heat-capacity.json` (`scripts/f6_heat_capacity.py`):
its summary is its rows', and one run measured live gives its row. No verdict attaches."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import f6_heat_capacity as hc  # noqa: E402

RECORD = json.loads(hc.TABLE.read_text(encoding="utf-8"))


def test_e_f6_19_the_summary_is_the_rows() -> None:
    assert RECORD["format"] == hc.FORMAT
    assert RECORD["summary"] == hc.summarise(RECORD["runs"])
    admitted = {f"E-F6-4 {unit.id} {method.id}" for unit, method in hc.admitted_pairs()}
    assert {name for name in RECORD["runs"] if name.startswith("E-F6-4 ")} == admitted


def test_e_f6_19_th_v1_live_gives_its_row() -> None:
    documents = dict(hc.step2_runs())
    name = "E-F6-6 S11-TH-V1 native"
    row, recorded = hc.measure(documents[name]), RECORD["runs"][name]
    assert row["status"] == recorded["status"] == "VERIFIED"
    assert row["cp_eff"] == pytest.approx(recorded["cp_eff"], rel=1e-5)
    # the feed is hot liquid water: c_p between 4.1 and 4.5 kJ/(kg K)
    assert 4.1e3 < row["cp_eff"]["S1"] < 4.5e3
