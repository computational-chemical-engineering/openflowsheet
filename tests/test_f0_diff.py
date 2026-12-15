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
    # D4.4: the identity members are refreshed with the registry.
    assert (tmp_path / gate.M6_IDENTITY.name).read_bytes() == gate.M6_IDENTITY.read_bytes()


# -- f0_anchors.py --------------------------------------------------------------------------------


def test_anchors_check_reproduces_the_file_and_prints_no_anchor(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert f0_anchors.check() == 0
    out = capsys.readouterr().out
    assert "byte for byte" in out and "NO ANCHOR (29): " in out and "s11-gp/GP-C1" in out


def test_the_syn001_variants_and_s11_flowsheets_are_anchored(anchors: dict[str, Any]) -> None:
    """POL-1b: each anchored by its existing tested comparator (and passing it at A0, or
    `f0_anchors.check` would refuse); TH-V1 has no independent reference."""
    runs = anchors["runs"]
    for name in f0_anchors.SYN001_VARIANTS:
        for run_set in ("k05", "g8"):
            anchor = runs[f"{run_set}/{name}"]["anchor"]
            assert anchor["file"] == f0_anchors.SYN001_REFERENCE and len(anchor["fields"]) == 45
            assert anchor["fields"]["S4.n.A"]["tau_A"] == 3.1e-7
    assert sorted(runs["s11-th/TH-C1"]["anchor"]["fields"]) == ["B.Q", "P.W", "T.W"]
    assert runs["s11-th/TH-R1"]["anchor"]["fields"]["S9.T"]["tau_A"] == 1e-5
    assert runs["s11-th/TH-V1"]["anchor"] is None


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


# -- D4.4: M6 substitution (with Amendment 1 item 1's limit) --------------------------------------

SYN001_SOURCE = "src/openflowsheet/thermo/syn001.py"


def _edit_syn001(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """`syn001`'s `implementation_sha256` moved by an edit: its source edited on a copy, the hash
    taken from the copy's bytes."""
    import hashlib

    from openflowsheet.thermo import syn001

    copy = tmp_path / "syn001.py"
    copy.write_bytes((gate.ROOT / SYN001_SOURCE).read_bytes() + b"# seeded edit\n")
    monkeypatch.setattr(
        syn001, "_implementation_sha256", lambda: hashlib.sha256(copy.read_bytes()).hexdigest()
    )


def _judge_m6(
    registered: dict[str, Any], edited: set[str], seed: Any = None
) -> tuple[str, list[dict[str, Any]]]:
    """The rule on M6's committed sample alone, with the members on this tree (`seed` may
    change them; the measured keys are then the cache's keys under the seeded members)."""
    m6 = gate.m6_identity()
    assert m6 is not None
    if seed is not None:
        measured = {name: dict(members) for name, members in m6.measured.items()}
        seed(measured)
        m6 = f0_diff.M6Identity(m6.registered, measured, m6.sources, m6.rekey)
        keys = gate.m6_sample(identities=measured)
    else:
        keys = gate.m6_sample()
    verdict, rows, _ = f0_diff.judge(
        registered, {"M6": keys}, {}, anchors=None, edited=edited, subset=True, m6=m6
    )
    return verdict, rows


def test_the_stored_members_rekey_the_registered_sample() -> None:
    assert f0_anchors.check_identity() == 0


def test_an_implementation_move_with_its_file_edited_is_a_re_pin(
    registered: dict[str, Any], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _edit_syn001(tmp_path, monkeypatch)
    verdict, rows = _judge_m6(registered, {SYN001_SOURCE})
    assert verdict == "RE-PIN"
    assert len(rows) == 62 and {r["verdict"] for r in rows} == {"RE-PIN"}
    for row in rows:
        assert row["explanation"]["moved_members"] == ["implementation_sha256"]
        assert row["explanation"]["edited_sources"] == [SYN001_SOURCE]
        assert row["explanation"]["substituted_key"] == row["old"] != row["new"]


@pytest.mark.parametrize("edited", [set(), {"src/openflowsheet/thermo/pr_c1.py"}])
def test_an_implementation_move_with_no_feeding_file_edited_is_a_stop(
    registered: dict[str, Any], tmp_path: Path, monkeypatch: pytest.MonkeyPatch, edited: set[str]
) -> None:
    _edit_syn001(tmp_path, monkeypatch)
    verdict, rows = _judge_m6(registered, edited)
    assert verdict == "STOP"
    assert len(rows) == 62 and all("edits no file that feeds it" in r["reasons"][0] for r in rows)


@pytest.mark.parametrize(
    ("member", "value"), [("components", ["C", "B", "A"]), ("phase_signature", "VAPOR")]
)
def test_a_substitution_that_would_change_a_component_list_or_phase_signature_is_a_stop(
    registered: dict[str, Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    member: str,
    value: Any,
) -> None:
    _edit_syn001(tmp_path, monkeypatch)
    name = "provider/syn001/flash"
    verdict, rows = _judge_m6(
        registered, {SYN001_SOURCE}, lambda measured: measured[name].update({member: value})
    )
    assert verdict == "STOP"
    (row,) = (r for r in rows if r["key"] == f"sample/{name}")
    assert row["verdict"] == "STOP" and row["explanation"]["moved_members"] == sorted(
        ["implementation_sha256", member]
    )
    assert f"{member} moved: D4.4 never substitutes it" in " ".join(row["reasons"])
    assert {r["verdict"] for r in rows if r is not row} == {"RE-PIN"}


def test_a_data_move_is_investigated(registered: dict[str, Any]) -> None:
    name = "provider/syn001/flash"
    verdict, rows = _judge_m6(
        registered, set(), lambda measured: measured[name].update({"data_sha256": "0" * 64})
    )
    assert verdict == "INVESTIGATE"
    (row,) = rows
    assert row["explanation"]["substituted_key"] == row["old"]


def test_a_sample_key_moved_with_no_member_moved_is_a_stop(
    registered: dict[str, Any], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sample = json.loads(gate.M6_SAMPLE.read_text(encoding="utf-8"))
    name = "provider/syn001/flash"
    sample["entries"][name]["state"]["temperature"] = 301.0
    copy = tmp_path / "m6-requests.json"
    copy.write_text(json.dumps(sample), encoding="utf-8")
    monkeypatch.setattr(gate, "M6_SAMPLE", copy)
    m6 = gate.m6_identity(sample=copy)
    verdict, rows, _ = f0_diff.judge(
        registered,
        {"M6": gate.m6_sample(copy)},
        {},
        anchors=None,
        edited={"benchmarks/f0/m6-requests.json"},
        subset=True,
        m6=m6,
    )
    (row,) = rows
    assert verdict == "STOP" and row["explanation"]["moved_members"] == []


def test_the_members_are_refused_unless_they_rekey_the_registered_sample(
    registered: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    members = gate.m6_identities()
    members["provider/syn001/flash"]["implementation_sha256"] = "0" * 64
    monkeypatch.setattr(gate, "m6_identities", lambda sample=gate.M6_SAMPLE: members)
    with pytest.raises(ValueError, match="1 keys re-keyed"):
        gate.m6_identity_document(registered["measures"]["M6"])
