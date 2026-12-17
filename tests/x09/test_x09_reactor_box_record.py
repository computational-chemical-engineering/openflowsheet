"""X09-WO5 T9 (design note `docs/design/X09-reactor-start.md` §6; registration §6, §8 X09.R1-R4,
R6, DG0-DG2): the committed record of the reactor box runs, judged again from its own entries in
the default gate (``benchmarks/x09/reactor_box.py`` made it, opt-in, in the pinned environment).

The record belongs to `child.py`, `child_cont.py`, the provisional document, v3 and (when a box is
selected) v4: a change to any of them leaves the record stale and fails here until it is run again.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import pytest

from openflowsheet.adapters import variants
from openflowsheet.canonical import document_sha256, file_sha256
from openflowsheet.models.c1.boundary import DEFECT_LIMIT

ROOT = Path(__file__).resolve().parents[2]
PYMRM = ROOT / "src" / "openflowsheet" / "adapters" / "pymrm"
RECORD: dict[str, Any] = json.loads(
    (ROOT / "benchmarks" / "x09" / "reactor-box.json").read_text(encoding="utf-8")
)
REFERENCE: dict[str, Any] = json.loads(
    (ROOT / "benchmarks" / "x09" / "reference.json").read_text(encoding="utf-8")
)["reactor_box"]
PROVISIONAL = ROOT / "benchmarks" / "x09" / "variant-v4-provisional.json"
V3_ID = "pymrm-6089593-g2-nz800-s123-v3"
V4_ID = "pymrm-6089593-g2-nz800-s123-v4"
REL = 1e-6
STAGES = {
    "S1",
    "S2",
    "continuation",
    "S3",
    "certificate",
    "backflow",
    "nonpositive_flow",
    "model_exception",
}
INLETS: list[dict[str, Any]] = RECORD["inlets"]
RESULTS: dict[str, dict[str, Any]] = RECORD["results"]
FULL = sorted(name for name in RESULTS if name.startswith("run"))


def _values(outlet: dict[str, Any]) -> list[float]:
    return [*outlet["flows"], outlet["temperature"]]


def _relative(first: dict[str, Any], second: dict[str, Any]) -> float:
    pairs = zip(_values(first), _values(second), strict=True)
    return max(0.0 if a == b else abs(a - b) / max(abs(a), abs(b)) for a, b in pairs)


def _members(box: str) -> list[str]:
    return [inlet["key"] for inlet in INLETS if box in inlet["boxes"]]


def test_the_record_is_a_measurement_of_these_files() -> None:
    hashes = RECORD["hashes"]
    assert RECORD["judged"] is False
    assert hashes["child_py"] == file_sha256(PYMRM / "child.py")
    assert hashes["child_cont_py"] == file_sha256(PYMRM / "child_cont.py")
    provisional = json.loads(PROVISIONAL.read_text(encoding="utf-8"))
    assert hashes["provisional_document_sha256"] == document_sha256(provisional)
    assert provisional["evaluation"]["runner_sha256"] == hashes["child_cont_py"]
    assert hashes["v3_document_sha256"] == variants.registry()[V3_ID]
    if RECORD["v4"] is not None:
        assert RECORD["v4"]["document_sha256"] == variants.registry()[V4_ID]


def test_the_inlets_are_the_candidates_and_v5s_points() -> None:
    assert FULL == ["run1", "run2"]
    for box in ("W1", "W2", "V5"):
        assert sum(box in inlet["boxes"] for inlet in INLETS) == 21
    assert len({inlet["key"] for inlet in INLETS}) == len(INLETS)
    outside = [inlet["key"] for inlet in INLETS if not 653.15 <= inlet["T_K"] <= 693.15]
    assert len(outside) == 36
    for name in FULL:
        assert sorted(RESULTS[name]) == sorted(inlet["key"] for inlet in INLETS)
    assert sorted(RESULTS["v3_boundary"]) == sorted(_members("V5"))
    assert sorted(RESULTS["v3_direct"]) == sorted(RESULTS["cold_march"]) == sorted(outside)


def test_r1_the_selection_follows_registration_6() -> None:
    selected = "none"
    for box in REFERENCE["order"]:
        members = _members(box)
        if all(RESULTS[name][key]["outcome"] == "ok" for name in FULL for key in members):
            selected = box
            break
    assert RECORD["summary"]["selected_box"] == selected
    if selected == "none":
        assert RECORD["v4"] is None
    else:
        assert RECORD["v4"]["T_K"] == REFERENCE["candidates"][selected]["bounds"]["T"]


def test_r2_conservation_at_every_ok_point() -> None:
    inlets = {inlet["key"]: inlet for inlet in INLETS}
    checked = 0
    for name in FULL:
        for key, entry in RESULTS[name].items():
            if entry["outcome"] != "ok":
                continue
            assert entry["envelope"]["defect_rel"] <= DEFECT_LIMIT == REL
            flows = entry["tube_outlet"]["flows"]
            for i in (3, 4):  # Ar, CH4
                tubes = inlets[key]["n_tubes"]
                assert abs(tubes * flows[i] / inlets[key]["n"][i] - 1.0) <= REL
            checked += 1
    assert checked > 0


def test_r3_and_dg0_v5s_points_are_v3s_bitwise() -> None:
    first = RESULTS[FULL[0]]
    for key in _members("V5"):
        v4, v3 = first[key], RESULTS["v3_boundary"][key]
        assert v3["outcome"] == v4["outcome"] == "ok"
        assert _relative(v4["tube_outlet"], v3["tube_outlet"]) <= REL  # R3
        assert v4["tube_outlet"] == v3["tube_outlet"]  # DG0
        assert v4["continuation"]["path_T_K"] == []


def test_r4_the_two_full_runs_are_bitwise_equal() -> None:
    first, second = (RESULTS[name] for name in FULL)
    for key in first:
        for field in ("outcome", "stage", "tube_outlet", "envelope", "stages", "continuation"):
            assert first[key][field] == second[key][field], (key, field)


def test_r6_every_end_is_registered() -> None:
    for name, run in RESULTS.items():
        for key, entry in run.items():
            assert entry["execution_status"] == "completed", (name, key)
            assert entry["stage"] is None or entry["stage"] in STAGES, (name, key)
            assert entry["nonfinite_paths"] is None, (name, key)


def test_dg1_every_pair_of_accepted_routes_agrees() -> None:
    largest = 0.0
    for key in RESULTS["cold_march"]:
        routes = [RESULTS[FULL[0]][key], RESULTS["v3_direct"][key], RESULTS["cold_march"][key]]
        accepted = [entry["tube_outlet"] for entry in routes if entry["outcome"] == "ok"]
        for i, first in enumerate(accepted):
            for second in accepted[i + 1 :]:
                largest = max(largest, _relative(first, second))
    assert largest <= REL
    assert largest == RECORD["summary"]["DG1"]["max_rel"]
    for key in RESULTS["cold_march"]:
        assert RESULTS["cold_march"][key]["evidence"]["cold_march"] is True


def test_dg2_no_w_point_ends_at_the_anchor() -> None:
    w = [inlet["key"] for inlet in INLETS if {"W1", "W2"} & set(inlet["boxes"])]
    assert not [
        (name, key) for name in FULL for key in w if RESULTS[name][key]["stage"] in ("S1", "S2")
    ]


@pytest.mark.skipif(RECORD["v4"] is None, reason="no box selected: no v4")
def test_v4s_timeout_and_path_independence_follow_5_3() -> None:
    v4 = RECORD["v4"]
    low, high = v4["T_K"]
    inside = {inlet["key"] for inlet in INLETS if low <= inlet["T_K"] <= high}
    entries = [entry for name in FULL for entry in RESULTS[name].values()]
    slowest = max(entry["wall_s"] for entry in entries if entry["key"] in inside)
    rate = max(e["seconds_per_step"] for e in entries if e["seconds_per_step"] is not None)
    certificate = max(e["certificate_wall_s"] for e in entries if e["certificate_wall_s"])
    longest = max(120.0, 3.0 * slowest, 1.5 * (6000 * rate + 2.0 * certificate))
    assert v4["timeout_s"] == math.ceil(longest / 10.0) * 10
    floor = max(1.56e-8, RECORD["summary"]["DG1"]["max_rel"])
    assert floor <= v4["path_independence_rel"] <= floor * 1.01
    assert float(f"{v4['path_independence_rel']:.3g}") == v4["path_independence_rel"]
