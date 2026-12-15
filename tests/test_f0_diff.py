"""ADR 0080 D4 (WO-POL-1): `corpus_identity.py --diff`'s verdicts on seeded faults, the report's
schema, `--record`'s re-pin entry, and `f0_anchors.py`'s check and refusals.

The faults go through the test seam (`OFS_F0_SEAM`), which acts in both runs of the rule, the
fresh-process second run included (`f0_diff.second_run`)."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import corpus_identity as gate  # noqa: E402
import f0_anchors  # noqa: E402
import f0_diff  # noqa: E402

RUN = "k05/SYN-001-nominal"
FLOW = "S2.n.A"


@pytest.fixture(scope="module")
def registered() -> dict[str, Any]:
    document: dict[str, Any] = json.loads(gate.REGISTRY.read_text(encoding="utf-8"))
    return document


@pytest.fixture(scope="module")
def anchors() -> dict[str, Any]:
    document: dict[str, Any] = json.loads(f0_diff.ANCHORS.read_text(encoding="utf-8"))
    return document


def diff(
    registered: dict[str, Any],
    anchors: dict[str, Any],
    faults: list[dict[str, Any]],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    m9: bool = False,
) -> tuple[str, list[dict[str, Any]]]:
    """The rule on the one run `RUN` (and M9), with `faults` seeded in both processes."""
    seam = tmp_path / "seam.json"
    seam.write_text(json.dumps([{"run": RUN, **f} for f in faults]), encoding="utf-8")
    monkeypatch.setenv(f0_diff.SEAM_VARIABLE, str(seam))
    raw: dict[str, Any] = {}
    per_run = gate.runs([tuple(RUN.split("/", 1))], raw=raw)  # type: ignore[list-item]
    measured: dict[str, Any] = {m: {RUN: per_run[RUN][m]} for m in ("M2", "M3", "M4", "M5", "M6")}
    if m9:
        measured["M9"] = gate.m9()
    f0_diff.apply_measure_seam(measured)
    verdict, rows, counts = f0_diff.judge(
        registered, measured, raw, anchors=anchors, edited=set(), subset=True
    )
    document = f0_diff.report(
        verdict,
        rows,
        counts,
        registry=gate.REGISTRY,
        reason="seeded",
        edited=set(),
        base=f0_diff.registry_commit(gate.REGISTRY),
    )
    f0_diff.validate(document)
    return verdict, rows


def _worst(row: dict[str, Any], check: str) -> float:
    return max(float(f[check]["ratio"]) for f in row["families"].values() if f[check] is not None)


def test_no_fault_passes(
    registered: dict[str, Any],
    anchors: dict[str, Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    verdict, rows = diff(registered, anchors, [], tmp_path, monkeypatch, m9=True)
    assert (verdict, rows) == ("PASS", [])


def test_a_flow_moved_to_a_ratio_of_0_01_is_a_re_pin(
    registered: dict[str, Any],
    anchors: dict[str, Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # τ_D = 1e-9 · max(|x|, 31 mol/s): 3.1e-10 mol/s is a drift ratio of 0.01, the larger one.
    verdict, rows = diff(
        registered,
        anchors,
        [{"kind": "add", "field": FLOW, "delta": 3.1e-10}],
        tmp_path,
        monkeypatch,
    )
    (row,) = rows
    assert verdict == "RE-PIN", row["reasons"]
    assert row["measure"] == "M4" and row["reproduced"] and not row["no_anchor"]
    assert _worst(row, "drift") == pytest.approx(0.01, rel=1e-3)
    assert _worst(row, "anchor") < 0.01
    assert [m["field"] for m in row["moved_floats"]] == [f"x/{FLOW}"]


def test_a_flow_moved_to_a_ratio_of_100_is_investigated(
    registered: dict[str, Any],
    anchors: dict[str, Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    verdict, rows = diff(
        registered,
        anchors,
        [{"kind": "add", "field": FLOW, "delta": 3.1e-6}],
        tmp_path,
        monkeypatch,
    )
    (row,) = rows
    assert verdict == "INVESTIGATE"
    assert row["families"]["molar_flow"]["drift"] == {
        "ratio": pytest.approx(100.0, rel=1e-3),
        "field": f"x/{FLOW}",
    }
    assert any("drift ratio 100" in reason for reason in row["reasons"])


def test_one_flipped_check_result_is_a_stop(
    registered: dict[str, Any],
    anchors: dict[str, Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    verdict, rows = diff(
        registered, anchors, [{"kind": "flip_check", "index": 0}], tmp_path, monkeypatch
    )
    assert verdict == "STOP"
    assert [r["measure"] for r in rows] == ["M5"]


def test_a_hash_moved_with_no_file_edited_is_a_stop(
    registered: dict[str, Any],
    anchors: dict[str, Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    key = sorted(registered["measures"]["M9"])[0]
    verdict, rows = diff(
        registered,
        anchors,
        [{"kind": "move_hash", "measure": "M9", "key": key}],
        tmp_path,
        monkeypatch,
        m9=True,
    )
    assert verdict == "STOP"
    assert [(r["measure"], r["key"]) for r in rows] == [("M9", key)]


def test_a_value_that_differs_between_the_two_runs_is_a_stop(
    registered: dict[str, Any],
    anchors: dict[str, Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fault = {"kind": "add", "field": FLOW, "delta": 3.1e-10, "process": "first"}
    verdict, rows = diff(registered, anchors, [fault], tmp_path, monkeypatch)
    (row,) = rows
    assert verdict == "STOP" and row["reproduced"] is False


def test_the_report_of_the_unmodified_tree_validates() -> None:
    schema = json.loads(f0_diff.SCHEMA.read_text(encoding="utf-8"))
    assert schema["$id"] == f0_diff.FORMAT


# -- --record after a RE-PIN ----------------------------------------------------------------------


def _report(tmp_path: Path, registry: Path, verdict: str) -> Path:
    path = tmp_path / f"{verdict}.json"
    path.write_text(
        json.dumps(
            {
                "verdict": verdict,
                "reason": "a kernel's operation order",
                "commit": "0" * 40,
                "registry_sha256": gate.sha256(registry.read_bytes()),
            }
        ),
        encoding="utf-8",
    )
    return path


@pytest.mark.parametrize("verdict", ["RE-PIN", "INVESTIGATE", None])
def test_record_appends_one_repin_entry_only_after_a_re_pin(
    registered: dict[str, Any], tmp_path: Path, monkeypatch: pytest.MonkeyPatch, verdict: str | None
) -> None:
    copy = tmp_path / "corpus.json"
    shutil.copyfile(gate.REGISTRY, copy)
    monkeypatch.setattr(gate, "measure_all", lambda requests=None, raw=None: registered["measures"])
    monkeypatch.setattr(gate, "archived_outputs", lambda: registered["archived_outputs"])
    monkeypatch.setattr(gate, "reference_class", lambda: gate.REFERENCE_PLATFORM)
    report = _report(tmp_path, copy, verdict) if verdict else None
    code = gate.record(report, registry=copy)
    written = json.loads(copy.read_text(encoding="utf-8"))
    if verdict != "RE-PIN":
        assert code == 2 and copy.read_bytes() == gate.REGISTRY.read_bytes()
        return
    assert code == 0
    assert written["repins"] == [
        {
            "parent": "0" * 40,
            "reason": "a kernel's operation order",
            "report_sha256": gate.sha256(report.read_bytes()),  # type: ignore[union-attr]
        }
    ]
    assert written["measures"] == registered["measures"]


# -- f0_anchors.py --------------------------------------------------------------------------------


def test_anchors_check_reproduces_the_file_and_prints_no_anchor(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert f0_anchors.check() == 0
    out = capsys.readouterr().out
    assert "byte for byte" in out and "NO ANCHOR (39): " in out and "s11-gp/GP-C1" in out


def _build(
    anchors: dict[str, Any], registered: dict[str, Any], run: str, **changes: Any
) -> tuple[dict[str, Any] | None, list[str]]:
    a0 = {run: json.loads(json.dumps(anchors["runs"][run]["a0"]))}
    anchor = json.loads(json.dumps(anchors["runs"][run]["anchor"]))
    m4 = {run: dict(registered["measures"]["M4"][run])}
    if "value" in changes:
        a0[run]["values"][0] = changes["value"].hex()
    if "state_hash" in changes:
        m4[run]["target_state_sha256"] = changes["state_hash"]
    if changes.get("no_citation"):
        anchor["citation"] = ""
    runs = [run, *changes.get("extra", [])]
    return f0_anchors.build(a0, m4, runs, "c", anchors={run: anchor})


def test_anchors_refuse_an_a0_that_is_not_the_registered_state(
    anchors: dict[str, Any], registered: dict[str, Any]
) -> None:
    document, refusals = _build(anchors, registered, RUN, value=1.5)
    assert document is None and "not the registered M4 hash" in refusals[0]


def test_anchors_refuse_an_anchored_field_without_a_citation(
    anchors: dict[str, Any], registered: dict[str, Any]
) -> None:
    document, refusals = _build(anchors, registered, RUN, no_citation=True)
    assert document is None and all("no citation" in r for r in refusals)


def test_anchors_refuse_an_unclassified_run(
    anchors: dict[str, Any], registered: dict[str, Any]
) -> None:
    with pytest.raises(KeyError):  # an unregistered run has no A0 either; the refusal comes first
        _build(anchors, registered, RUN, extra=["g8/not-a-case"])
    document, refusals = f0_anchors.build(
        {"g8/x": anchors["runs"][RUN]["a0"]},
        {"g8/x": registered["measures"]["M4"][RUN]},
        ["g8/x"],
        "c",
        anchors={},
    )
    assert document is None and refusals == ["g8/x: unclassified (neither anchored nor NO ANCHOR)"]


def test_anchors_refuse_an_anchored_field_that_fails_its_anchor_at_a0(
    anchors: dict[str, Any], registered: dict[str, Any]
) -> None:
    from openflowsheet.canonical import state_sha256

    state = f0_diff.decode(anchors["runs"][RUN]["a0"])
    column = state["variable_ids"][0]
    moved = state["values"][0] + 1e-3  # far beyond any τ_A
    values = [moved, *state["values"][1:]]
    document, refusals = _build(
        anchors,
        registered,
        RUN,
        value=moved,
        state_hash=state_sha256(values, state["variable_ids"]),
    )
    assert (
        document is None
        and refusals == [refusals[0]]
        and f"{column} fails its anchor" in refusals[0]
    )


# -- ADR 0080 Amendment 1 (card ofs-line07-adr0080-am1; this commit reverts alone) ----------------


def test_a_sign_only_change_is_a_stop(
    registered: dict[str, Any],
    anchors: dict[str, Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    state = f0_diff.decode(anchors["runs"][RUN]["a0"])
    zero = next(n for n, v in zip(state["variable_ids"], state["values"], strict=True) if v == 0.0)
    verdict, rows = diff(
        registered, anchors, [{"kind": "sign", "field": zero}], tmp_path, monkeypatch
    )
    (row,) = rows
    assert verdict == "STOP"
    assert row["old"] == row["new"]  # the hash cannot show it
    assert row["discrete"][0]["first_difference"] == f"x/{zero}: '0' -> '-0'"


def test_the_scales_carry_the_equilibrium_row_floor() -> None:
    assert f0_diff.SCALES["molar_flow_squared"] == 93.0
