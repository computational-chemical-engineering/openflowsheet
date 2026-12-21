"""ADR 0080 D4 (WO-POL-1): `corpus_identity.py --diff`'s verdicts on seeded faults, the report's
schema, `--record`'s re-pin entry, and `f0_anchors.py`'s check and refusals.

The faults go through the test seam (`OFS_F0_SEAM`), which acts in both runs of the rule, the
fresh-process second run included (`f0_diff.second_run`)."""

from __future__ import annotations

import json
import shutil
import sys
from collections.abc import Callable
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
    platform = gate.reference_class()
    if platform != registered["reference_platform"]:
        # ADR 0080 D4.5 and X07a: M4 and M6's run trails are registered and judged on the
        # reference platform only (`--diff` refuses elsewhere); off it the unseeded run already
        # moves them (CI 49955846580: RUN's M4 and M6, drift ratios about 1e-8).
        pytest.skip(
            f"{platform}: --diff measures against values registered on "
            f"{registered['reference_platform']} only (ADR 0080 D4.5, X07a reference-only rule)"
        )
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
        base=f0_diff.base_commit("HEAD"),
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


HEAD = "a" * 40


def _report(tmp_path: Path, registry: Path, verdict: str, **fields: Any) -> Path:
    """A `--diff` report on `registry`, made at `HEAD` on a clean tree with no seam."""
    path = tmp_path / f"{verdict}.json"
    document = {
        "verdict": verdict,
        "reason": "a kernel's operation order",
        "commit": HEAD,
        "dirty": False,
        "seam": None,
        "registry_sha256": gate.sha256(registry.read_bytes()),
        "rows": [],
        **fields,
    }
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def _record(
    registered: dict[str, Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    measures: dict[str, Any] | None = None,
    raw_fields: dict[str, Any] | None = None,
    tree: tuple[str, bool] = (HEAD, False),
) -> Path:
    """A copy of the registry, `measure_all` stubbed to give `measures` (default the registered
    ones) and `raw_fields`, and the tree at `tree`."""
    copy = tmp_path / "corpus.json"
    shutil.copyfile(gate.REGISTRY, copy)

    def measure_all(requests: Any = None, raw: Any = None) -> Any:
        if raw is not None and raw_fields is not None:
            raw.update(raw_fields)
        return json.loads(json.dumps(measures or registered["measures"]))

    monkeypatch.setattr(gate, "measure_all", measure_all)
    monkeypatch.setattr(gate, "archived_outputs", lambda: registered["archived_outputs"])
    monkeypatch.setattr(gate, "reference_class", lambda: gate.REFERENCE_PLATFORM)
    monkeypatch.setattr(f0_diff, "tree_state", lambda: tree, raising=False)
    monkeypatch.delenv(f0_diff.SEAM_VARIABLE, raising=False)
    return copy


@pytest.mark.parametrize("verdict", ["RE-PIN", "INVESTIGATE", None])
def test_record_appends_one_repin_entry_only_after_a_re_pin(
    registered: dict[str, Any], tmp_path: Path, monkeypatch: pytest.MonkeyPatch, verdict: str | None
) -> None:
    copy = _record(registered, tmp_path, monkeypatch)
    report = _report(tmp_path, copy, verdict) if verdict else None
    code = gate.record(report, registry=copy)
    written = json.loads(copy.read_text(encoding="utf-8"))
    if verdict != "RE-PIN":
        assert code == 2 and copy.read_bytes() == gate.REGISTRY.read_bytes()
        return
    assert code == 0
    assert written["repins"] == [
        *registered.get("repins", []),
        {
            "parent": HEAD,
            "reason": "a kernel's operation order",
            "report_sha256": gate.sha256(report.read_bytes()),  # type: ignore[union-attr]
        },
    ]
    assert written["measures"] == registered["measures"]
    # D4.4: the identity members are refreshed with the registry.
    assert (tmp_path / gate.M6_IDENTITY.name).read_bytes() == gate.M6_IDENTITY.read_bytes()


def _a0_raw(anchors: dict[str, Any], delta: float = 0.0) -> dict[str, Any]:
    state = f0_diff.decode(anchors["runs"][RUN]["a0"])
    index = state["variable_ids"].index(FLOW)
    state["values"][index] += delta
    return {RUN: state}


@pytest.mark.parametrize(
    "case",
    [
        "commit is not HEAD",
        "report dirty",
        "tree dirty",
        "report seam",
        "process seam",
        "a row not in the report moved",
        "a moved row is not the report's new",
        "moved floats differ",
    ],
)
def test_record_refuses_unless_it_re_measures_the_report(
    registered: dict[str, Any],
    anchors: dict[str, Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    case: str,
) -> None:
    """Item 3: `--record` binds what it writes to the report it cites."""
    moved_m2 = {**registered["measures"]["M2"][RUN], "constants_sha256": "c" * 64}
    m4 = registered["measures"]["M4"][RUN]
    rows = [
        {"measure": "M2", "key": RUN, "old": registered["measures"]["M2"][RUN], "new": moved_m2},
        {"measure": "M4", "key": RUN, "old": m4, "new": m4, "moved_floats": []},
    ]
    measures = json.loads(json.dumps(registered["measures"]))
    measures["M2"][RUN] = moved_m2
    raw, tree = _a0_raw(anchors), (HEAD, False)
    fields: dict[str, Any] = {"rows": rows}
    if case == "commit is not HEAD":
        fields["commit"] = "b" * 40
    elif case == "report dirty":
        fields["dirty"] = True
    elif case == "tree dirty":
        tree = (HEAD, True)
    elif case == "report seam":
        fields["seam"] = "seam.json"
    elif case == "a row not in the report moved":
        measures["M5"][RUN] = {**measures["M5"][RUN], "outcome": "failed"}
    elif case == "a moved row is not the report's new":
        measures["M2"][RUN] = {**moved_m2, "constants_sha256": "d" * 64}
    elif case == "moved floats differ":
        raw = _a0_raw(anchors, 1e-12)
    copy = _record(registered, tmp_path, monkeypatch, measures, raw, tree)
    if case == "process seam":
        monkeypatch.setenv(f0_diff.SEAM_VARIABLE, str(tmp_path / "seam.json"))
    report = _report(tmp_path, copy, "RE-PIN", **fields)
    assert gate.record(report, registry=copy) == 2
    assert copy.read_bytes() == gate.REGISTRY.read_bytes()


def test_record_writes_the_report_s_moved_rows(
    registered: dict[str, Any],
    anchors: dict[str, Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    moved_m2 = {**registered["measures"]["M2"][RUN], "constants_sha256": "c" * 64}
    rows = [
        {"measure": "M2", "key": RUN, "old": registered["measures"]["M2"][RUN], "new": moved_m2}
    ]
    measures = json.loads(json.dumps(registered["measures"]))
    measures["M2"][RUN] = moved_m2
    copy = _record(registered, tmp_path, monkeypatch, measures, _a0_raw(anchors))
    assert gate.record(_report(tmp_path, copy, "RE-PIN", rows=rows), registry=copy) == 0
    assert json.loads(copy.read_text(encoding="utf-8"))["measures"]["M2"][RUN] == moved_m2


# -- f0_anchors.py --------------------------------------------------------------------------------


def test_anchors_check_reproduces_the_file_and_prints_no_anchor(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert f0_anchors.check() == 0
    out = capsys.readouterr().out
    assert "byte for byte" in out and "NO ANCHOR (30): " in out and "s11-gp/GP-C1" in out


def test_the_syn001_variants_and_s11_flowsheets_are_anchored(anchors: dict[str, Any]) -> None:
    """POL-1b: each anchored by its existing tested comparator (and passing it at A0, or
    `f0_anchors.check` would refuse); TH-V1 and TH-C1 have no registered independent reference."""
    runs = anchors["runs"]
    for name in f0_anchors.SYN001_VARIANTS:
        for run_set in ("k05", "g8"):
            anchor = runs[f"{run_set}/{name}"]["anchor"]
            assert anchor["file"] == f0_anchors.SYN001_REFERENCE and len(anchor["fields"]) == 45
            assert anchor["fields"]["S4.n.A"]["tau_A"] == 3.1e-7
    # The POL review's ruling on S11.A59: TH-C1 is NO ANCHOR; A61 does not register TH-R1's P.W.
    assert runs["s11-th/TH-C1"]["anchor"] is None
    assert "S11.A59" in runs["s11-th/TH-C1"]["no_anchor"]
    assert runs["s11-th/TH-R1"]["anchor"]["fields"]["S9.T"]["tau_A"] == 1e-5
    assert "P.W" not in runs["s11-th/TH-R1"]["anchor"]["fields"]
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


# -- D4.4: M6 substitution ------------------------------------------------------------------------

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


# -- D4.3 on M2 and the runs' M6 key trails (POL review items 1, 2) -------------------------------

COLUMN_UNIT = "src/openflowsheet/models/syn001/column_unit.py"


def _judge_rows(
    registered: dict[str, Any],
    measured: dict[str, dict[str, Any]],
    edited: set[str],
    m6: Any = None,
    raw: dict[str, Any] | None = None,
    anchors: dict[str, Any] | None = None,
) -> tuple[str, dict[tuple[str, str], dict[str, Any]]]:
    """The rule on hand-built rows (no solve), with a second run that reproduces them."""

    def rerun(selection: Any) -> tuple[dict[str, Any], dict[str, Any]]:
        runs = {
            run: {m: rows[run] for m, rows in measured.items() if run in rows} for run in selection
        }
        return runs, dict(raw or {})

    verdict, rows, _ = f0_diff.judge(
        registered,
        measured,
        raw or {},
        anchors=anchors,
        edited=edited,
        rerun=rerun,
        subset=True,
        m6=m6,
    )
    return verdict, {(r["measure"], r["key"]): r for r in rows}


def _moved(value: str) -> str:
    return "f" * len(value) if value != "f" * len(value) else "e" * len(value)


def _m2_with(registered: dict[str, Any], run: str, term: str) -> dict[str, Any]:
    """`run`'s registered M2 row with one D4.3 term of its `model_version` moved."""
    row = dict(registered["measures"]["M2"][run])
    left, structure = row["model_version"].rsplit("@", 1)
    configuration, implementation, data_lock = left.rsplit("-", 2)
    terms = {
        "configuration": configuration,
        "implementation": implementation,
        "data_lock": data_lock,
        "structure": structure,
    }
    terms[term] = _moved(terms[term])
    row["model_version"] = (
        f"{terms['configuration']}-{terms['implementation']}-{terms['data_lock']}"
        f"@{terms['structure']}"
    )
    return row


@pytest.mark.parametrize(
    ("edited", "verdict"),
    [({COLUMN_UNIT, "scripts/f0_diff.py"}, "INVESTIGATE"), ({"scripts/f0_diff.py"}, "STOP")],
)
def test_a_moved_structure_digest_is_never_a_re_pin(
    registered: dict[str, Any], edited: set[str], verdict: str
) -> None:
    """Item 1: the v1 structure digest hashes ids and row accumulation, a discrete result of M2
    (D4.2(e)): INVESTIGATE with a `src/` file edited, STOP with none."""
    measured = {"M2": {RUN: _m2_with(registered, RUN, "structure")}}
    found, rows = _judge_rows(registered, measured, edited)
    assert found == verdict
    row = rows[("M2", RUN)]
    assert row["explanation"]["moved_terms"] == ["structure"]
    assert [d["equal"] for d in row["discrete"]] == [False]


def _syn001_m6(seed_prefix: str | None = None) -> Any:
    """The D4.4 inputs with syn001's `implementation_sha256` on this tree replaced (as if its
    source were edited), so that its 12-hex prefix is `seed_prefix`."""
    m6 = gate.m6_identity()
    assert m6 is not None
    if seed_prefix is None:
        return m6
    measured = {name: dict(members) for name, members in m6.measured.items()}
    for members in measured.values():
        if members["provider_id"] == "syn001":
            members["implementation_sha256"] = seed_prefix + "0" * 52
    return f0_diff.M6Identity(m6.registered, measured, m6.sources, m6.rekey)


def _other_hashed_file(registered: dict[str, Any], m6: Any) -> str:
    """An M9 file that feeds no syn001 sample provider."""
    syn001 = {p for n, s in m6.sources.items() if "syn001" in n for p in s}
    return str(next(k for k in sorted(registered["measures"]["M9"]) if k not in syn001))


def test_an_implementation_term_is_explained_only_by_a_file_feeding_its_own_provider(
    registered: dict[str, Any],
) -> None:
    """Item 2 (`judge_m2`): SYN-001's implementation term moved, and the edited (moved, M9-hashed)
    file feeds another provider: a STOP. With a file feeding syn001 edited: a RE-PIN."""
    row = _m2_with(registered, RUN, "implementation")
    prefix = row["model_version"].split("@")[0].rsplit("-", 2)[1]
    m6 = _syn001_m6(prefix)
    other = _other_hashed_file(registered, m6)
    measured: dict[str, dict[str, Any]] = {
        "M2": {RUN: row},
        "M9": {other: _moved(registered["measures"]["M9"][other])},
    }
    verdict, rows = _judge_rows(registered, measured, {other}, m6)
    assert verdict == "STOP" and rows[("M2", RUN)]["verdict"] == "STOP"
    assert rows[("M9", other)]["verdict"] == "RE-PIN"
    feeding = sorted(m6.sources["provider/syn001/flash"])[0]
    verdict, rows = _judge_rows(registered, {"M2": {RUN: row}}, {feeding}, m6)
    assert verdict == "RE-PIN"
    assert rows[("M2", RUN)]["explanation"]["implementation"] == {
        "providers": ["syn001"],
        "edited_sources": [feeding],
    }
    # The moved prefix must be the provider's implementation_sha256 on this tree.
    verdict, _ = _judge_rows(registered, {"M2": {RUN: row}}, {feeding}, _syn001_m6("a" * 12))
    assert verdict == "STOP"


def test_a_key_trail_move_is_explained_only_by_its_own_run(registered: dict[str, Any]) -> None:
    """Item 2 (the trail rule): a run's key trail moved and an explained M9 move elsewhere is a
    STOP (the review's demo (i)); with that run's own implementation term moved and explained,
    a RE-PIN; with its own data lock moved, INVESTIGATE."""
    trail = dict(registered["measures"]["M6"][RUN])
    trail["keys_sha256"] = _moved(trail["keys_sha256"])
    m6 = _syn001_m6()
    other = _other_hashed_file(registered, m6)
    measured: dict[str, dict[str, Any]] = {
        "M6": {RUN: trail},
        "M9": {other: _moved(registered["measures"]["M9"][other])},
    }
    verdict, rows = _judge_rows(registered, measured, {other}, m6)
    assert verdict == "STOP" and rows[("M6", RUN)]["verdict"] == "STOP"
    row = _m2_with(registered, RUN, "implementation")
    m6 = _syn001_m6(row["model_version"].split("@")[0].rsplit("-", 2)[1])
    feeding = sorted(m6.sources["provider/syn001/flash"])[0]
    verdict, rows = _judge_rows(registered, {"M2": {RUN: row}, "M6": {RUN: trail}}, {feeding}, m6)
    assert verdict == "RE-PIN" and rows[("M6", RUN)]["verdict"] == "RE-PIN"
    data = _m2_with(registered, RUN, "data_lock")
    verdict, rows = _judge_rows(registered, {"M2": {RUN: data}, "M6": {RUN: trail}}, set(), m6)
    assert verdict == "INVESTIGATE" and rows[("M6", RUN)]["verdict"] == "INVESTIGATE"


def test_the_base_is_the_merge_base_with_main_and_the_src_stop_can_fire(
    registered: dict[str, Any],
) -> None:
    """POL-fix-1 (review item 4): the edits are measured from the merge base with `main` (or
    `--base`), so the "edits no file under src/" STOP is reachable with the real edited set: a
    structure move with that set is a STOP when it holds no `src/` file and INVESTIGATE with
    one (item 1); never the registry's commit, from which hundreds of `src/` files differ."""
    import subprocess

    def git(*arguments: str) -> str:
        return subprocess.run(
            ["git", *arguments], cwd=gate.ROOT, check=True, capture_output=True, text=True
        ).stdout.strip()

    head = git("rev-parse", "HEAD")
    assert f0_diff.base_commit("HEAD") == head
    base = f0_diff.base_commit()
    assert git("merge-base", "--is-ancestor", base, head) == ""
    edited = f0_diff.edited_files(base)
    measured = {"M2": {RUN: _m2_with(registered, RUN, "structure")}}
    has_source = any(path.startswith("src/openflowsheet/") for path in edited)
    verdict, _ = _judge_rows(registered, measured, edited)
    assert verdict == ("INVESTIGATE" if has_source else "STOP")
    verdict, _ = _judge_rows(registered, measured, edited | {COLUMN_UNIT})
    assert verdict == "INVESTIGATE"


# -- D4.2(e)'s other discrete results (POL review items 7, 8) --------------------------------------


def _m4_moved(registered: dict[str, Any]) -> dict[str, Any]:
    return {
        **registered["measures"]["M4"][RUN],
        "state_trail_sha256": _moved(registered["measures"]["M4"][RUN]["state_trail_sha256"]),
    }


def test_a_phase_branch_leaf_that_appears_is_a_discrete_change(
    registered: dict[str, Any], anchors: dict[str, Any]
) -> None:
    """Item 7: the set of `phase_branch` leaves, numeric ones included, is a discrete result
    (raw carries the run's registered per-artifact counts, as a measured run does; F6GAP rulings
    A3 §11.3)."""
    raw = {
        **f0_diff.decode(anchors["runs"][RUN]["a0"]),
        "state_hash_counts": dict(registered["state_hash_counts"][RUN]),
    }
    verdict, rows = _judge_rows(
        registered, {"M4": {RUN: _m4_moved(registered)}}, set(), raw={RUN: raw}, anchors=anchors
    )
    assert verdict == "RE-PIN"
    discrete = rows[("M4", RUN)]["discrete"]
    assert "state hashes per artifact" in [d["name"] for d in discrete]
    assert all(d["equal"] for d in discrete)
    raw["phase_branch"]["S3_split/liquid[9]"] = 0.5
    verdict, rows = _judge_rows(
        registered, {"M4": {RUN: _m4_moved(registered)}}, set(), raw={RUN: raw}, anchors=anchors
    )
    assert verdict == "INVESTIGATE"
    unequal = [d["name"] for d in rows[("M4", RUN)]["discrete"] if not d["equal"]]
    assert unequal == ["phase_branch leaves"]


def test_the_state_hashes_are_counted_per_artifact(
    registered: dict[str, Any], anchors: dict[str, Any]
) -> None:
    """Item 8: one artifact gains a state hash and another loses one, the total equal:
    INVESTIGATE once the registry holds the per-artifact counts; a registry without them, older
    than the F6GAP re-pin, names the gap; the committed registry holds them (F6GAP rulings A3
    §11.3)."""
    raw = {**f0_diff.decode(anchors["runs"][RUN]["a0"]), "state_hash_counts": {"a": 2, "b": 1}}
    measured = {"M4": {RUN: _m4_moved(registered)}}
    uncounted = {k: v for k, v in registered.items() if k != "state_hash_counts"}
    verdict, rows = _judge_rows(uncounted, measured, set(), raw={RUN: raw}, anchors=anchors)
    assert verdict == "RE-PIN"
    assert "not registered" in rows[("M4", RUN)]["explanation"]["state_hash_counts"]
    counted = {**registered, "state_hash_counts": {RUN: {"a": 1, "b": 2}}}
    verdict, _ = _judge_rows(counted, measured, set(), raw={RUN: raw}, anchors=anchors)
    assert verdict == "INVESTIGATE"
    raw["state_hash_counts"] = {"a": 1, "b": 2}
    verdict, _ = _judge_rows(counted, measured, set(), raw={RUN: raw}, anchors=anchors)
    assert verdict == "RE-PIN"
    # The committed registry: one hash moved between two of the run's artifacts.
    counts = registered["state_hash_counts"][RUN]
    assert sum(counts.values()) == registered["measures"]["M4"][RUN]["n_state_hashes"]
    high = min(counts, key=lambda name: (-counts[name], name))
    low = min(name for name in counts if name != high)
    raw["state_hash_counts"] = {**counts, high: counts[high] - 1, low: counts[low] + 1}
    verdict, rows = _judge_rows(registered, measured, set(), raw={RUN: raw}, anchors=anchors)
    assert verdict == "INVESTIGATE"
    row = rows[("M4", RUN)]
    assert [d["name"] for d in row["discrete"] if not d["equal"]] == ["state hashes per artifact"]
    assert "state_hash_counts" not in row["explanation"]


def test_a3_t10_the_registry_counts_state_hashes_per_artifact(registered: dict[str, Any]) -> None:
    """F6GAP rulings A3 §11.3 T10: the committed registry holds every M4 run's state hashes per
    artifact, in a form that adds up to M4's registered total (ADR 0080 D4.2(e))."""
    counts = registered["state_hash_counts"]
    m4 = registered["measures"]["M4"]
    assert set(counts) == set(m4)
    for run, per_artifact in counts.items():
        assert per_artifact, run
        assert all(name.endswith(".json") for name in per_artifact), run
        assert all(type(v) is int and v >= 0 for v in per_artifact.values()), run
        assert sum(per_artifact.values()) == m4[run]["n_state_hashes"], run
    assert sum(1 for c in counts.values() if sum(1 for v in c.values() if v) >= 2) >= 1


# -- M3 judged through what it covers (F6GAP rulings A1 §9.2 item 3; F6GAP.A1.T1-T6) -------------


def _r0(
    model_version: str, constants: str, *, kind: str = "converged", wrapped: bool = False
) -> Any:
    """A hand-built R0 projection carrying the run's two identity strings, as `r0_of` does."""
    return {
        "events": [{"kind": kind}],
        "structural": {
            "model_version": f"v1:{model_version}" if wrapped else model_version,
            "constants_sha256": constants,
            "units": ["U1"],
        },
    }


def _judge_m3(
    registered: dict[str, Any],
    m2: dict[str, Any],
    projection: Any,
    edited: set[str],
    m6: Any,
    *,
    wrapped: bool = False,
    build: Callable[[str, str], Any] | None = None,
) -> tuple[str, dict[tuple[str, str], dict[str, Any]], str]:
    """RUN's M2 row `m2` and an M3 row measured from `projection`, against a registry whose M3
    value is `build` (default `_r0`) with RUN's registered identity strings. Returns the
    registered M3 hash too."""
    from openflowsheet.run.identity import r0_sha256

    old = registered["measures"]["M2"][RUN]
    if build is None:
        build = lambda mv, cs: _r0(mv, cs, wrapped=wrapped)  # noqa: E731
    value = r0_sha256(build(old["model_version"], old["constants_sha256"]))
    measures = dict(registered["measures"])
    measures["M3"] = {**measures["M3"], RUN: {"artifact_r0_sha256": value}}
    measured = {"M2": {RUN: m2}, "M3": {RUN: {"artifact_r0_sha256": r0_sha256(projection)}}}
    raw = {
        RUN: {
            "state_sha256": "",
            "variable_ids": [],
            "values": [],
            "phase_branch": {},
            "r0_projection": projection,
        }
    }
    verdict, rows = _judge_rows({**registered, "measures": measures}, measured, edited, m6, raw)
    return verdict, rows, value


def _implementation_moved(registered: dict[str, Any]) -> tuple[dict[str, Any], Any, str]:
    """RUN's M2 row with its implementation term moved, the D4.4 inputs that explain it, and a
    file that feeds syn001 (`test_an_implementation_term_is_explained_only_by_...`)."""
    row = _m2_with(registered, RUN, "implementation")
    m6 = _syn001_m6(row["model_version"].split("@")[0].rsplit("-", 2)[1])
    return row, m6, sorted(m6.sources["provider/syn001/flash"])[0]


def test_a1_t1_an_identity_only_r0_move_is_a_re_pin(registered: dict[str, Any]) -> None:
    m2, m6, feeding = _implementation_moved(registered)
    projection = _r0(m2["model_version"], m2["constants_sha256"])
    verdict, rows, value = _judge_m3(registered, m2, projection, {feeding}, m6)
    assert verdict == "RE-PIN"
    row = rows[("M3", RUN)]
    assert row["verdict"] == "RE-PIN" and row["reasons"] == []
    assert row["explanation"] == {
        "substituted": ["/structural/model_version"],
        "substituted_r0_sha256": value,
    }


def test_a1_t2_identity_and_a_structural_member_is_a_stop(registered: dict[str, Any]) -> None:
    m2, m6, feeding = _implementation_moved(registered)
    projection = _r0(m2["model_version"], m2["constants_sha256"], kind="failed")
    verdict, rows, value = _judge_m3(registered, m2, projection, {feeding}, m6)
    assert verdict == "STOP" and rows[("M2", RUN)]["verdict"] == "RE-PIN"
    row = rows[("M3", RUN)]
    assert row["verdict"] == "STOP" and "kept exact: D2.7" in row["reasons"][0]
    assert row["explanation"]["substituted_r0_sha256"] != value


def test_a1_t3_an_unexplained_m2_row_keeps_the_stop(registered: dict[str, Any]) -> None:
    m2, m6, _ = _implementation_moved(registered)
    projection = _r0(m2["model_version"], m2["constants_sha256"])
    verdict, rows, _ = _judge_m3(registered, m2, projection, set(), m6)
    assert verdict == "STOP" and rows[("M2", RUN)]["verdict"] == "STOP"
    row = rows[("M3", RUN)]
    assert row["verdict"] == "STOP" and "M2 row is not explained (stop)" in row["reasons"][0]
    assert row["explanation"] == {}


def test_a1_t4_a_moved_constants_digest_leaves_m3_unexplained(registered: dict[str, Any]) -> None:
    m2, m6, feeding = _implementation_moved(registered)
    m2["constants_sha256"] = _moved(m2["constants_sha256"])
    projection = _r0(m2["model_version"], m2["constants_sha256"])
    verdict, rows, _ = _judge_m3(registered, m2, projection, {feeding}, m6)
    assert verdict != "RE-PIN" and rows[("M2", RUN)]["verdict"] == "INVESTIGATE"
    row = rows[("M3", RUN)]
    assert row["verdict"] == "STOP" and "not explained (investigate)" in row["reasons"][0]


def test_a1_t5_m3_moved_with_m2_unmoved_is_a_stop(registered: dict[str, Any]) -> None:
    m2 = dict(registered["measures"]["M2"][RUN])
    projection = _r0(m2["model_version"], m2["constants_sha256"], kind="failed")
    verdict, rows, _ = _judge_m3(registered, m2, projection, set(), None)
    assert verdict == "STOP" and ("M2", RUN) not in rows
    assert "M2 row did not move" in rows[("M3", RUN)]["reasons"][0]


def test_a1_t6_a_model_version_inside_a_longer_string_is_never_substituted(
    registered: dict[str, Any],
) -> None:
    m2, m6, feeding = _implementation_moved(registered)
    projection = _r0(m2["model_version"], m2["constants_sha256"], wrapped=True)
    verdict, rows, _ = _judge_m3(registered, m2, projection, {feeding}, m6, wrapped=True)
    assert verdict == "STOP"
    row = rows[("M3", RUN)]
    assert row["verdict"] == "STOP" and row["explanation"]["substituted"] == []


# -- plan ids carry the run's label (F6GAP rulings A2 §10.3; F6GAP.A2.T7-T9) -----------------------


def _plan_r0(
    model_version: str, constants: str, *, step_key: str = "plan_id", tear_form: bool = False
) -> Any:
    """Rulings A2 §10.3's projection Π: `_r0` plus an execution plan whose plan ids begin with
    the run's model_version label, as `orchestrator/execution.py` builds them. `step_key` renames
    the step's plan-id key (T8); `tear_form` gives the plan id tear.py's form (T9)."""
    from openflowsheet.canonical import split_model_version

    label = split_model_version(model_version)[0]
    execution = (
        f"SYN-001-{label}-T06-revision-v2" if tear_form else f"{label}-T06-revision-v2-execution"
    )
    return {
        **_r0(model_version, constants),
        "execution_plan": {
            "plan_id": execution,
            "model_version": model_version,
            "steps": [
                {
                    "solve_plan": {
                        step_key: f"{label}-T06-revision-v2-region0",
                        "model_version": model_version,
                    }
                }
            ],
        },
    }


_A2_T7_SUBSTITUTED = [
    "/structural/model_version",
    "/execution_plan/plan_id",
    "/execution_plan/model_version",
    "/execution_plan/steps/0/solve_plan/plan_id",
    "/execution_plan/steps/0/solve_plan/model_version",
]


def _a2_judge(registered: dict[str, Any], **variant: Any) -> tuple[str, dict[str, Any], str]:
    """T7-T9's common run: RUN's implementation term moved and explained, M3 measured from Π with
    the measured identity strings against Π with the registered ones, both with `variant`."""
    from openflowsheet.canonical import split_model_version

    m2, m6, feeding = _implementation_moved(registered)
    old = registered["measures"]["M2"][RUN]
    labels = (
        split_model_version(m2["model_version"])[0],
        split_model_version(old["model_version"])[0],
    )
    assert labels[0] != labels[1]  # with equal labels the clause would be untested
    projection = _plan_r0(m2["model_version"], m2["constants_sha256"], **variant)
    verdict, rows, value = _judge_m3(
        registered, m2, projection, {feeding}, m6, build=lambda mv, cs: _plan_r0(mv, cs, **variant)
    )
    return verdict, rows[("M3", RUN)], value


def test_a2_t7_a_label_at_the_start_of_a_plan_id_is_put_back(registered: dict[str, Any]) -> None:
    verdict, row, value = _a2_judge(registered)
    assert verdict == "RE-PIN"
    assert row["verdict"] == "RE-PIN" and row["reasons"] == []
    assert row["explanation"] == {"substituted": _A2_T7_SUBSTITUTED, "substituted_r0_sha256": value}


def test_a2_t8_a_leading_label_under_another_key_is_never_put_back(
    registered: dict[str, Any],
) -> None:
    verdict, row, value = _a2_judge(registered, step_key="step_id")
    assert verdict == "STOP"
    assert row["verdict"] == "STOP" and "kept exact: D2.7" in row["reasons"][0]
    expected = [p for p in _A2_T7_SUBSTITUTED if p != "/execution_plan/steps/0/solve_plan/plan_id"]
    assert row["explanation"]["substituted"] == expected
    assert "/execution_plan/steps/0/solve_plan/step_id" not in row["explanation"]["substituted"]
    assert row["explanation"]["substituted_r0_sha256"] != value


def test_a2_t9_a_label_after_a_prefix_is_never_put_back(registered: dict[str, Any]) -> None:
    verdict, row, _ = _a2_judge(registered, tear_form=True)
    assert verdict == "STOP" and row["verdict"] == "STOP"
    expected = [p for p in _A2_T7_SUBSTITUTED if p != "/execution_plan/plan_id"]
    assert row["explanation"]["substituted"] == expected


def test_a1_the_projection_must_reproduce_the_measured_hash(registered: dict[str, Any]) -> None:
    """Item 3 (i): a kept projection that does not hash to the row's `new` is a STOP."""
    m2, m6, feeding = _implementation_moved(registered)
    projection = _r0(m2["model_version"], m2["constants_sha256"])
    from openflowsheet.run.identity import r0_sha256

    old = registered["measures"]["M2"][RUN]
    measures = dict(registered["measures"])
    measures["M3"] = {
        **measures["M3"],
        RUN: {"artifact_r0_sha256": r0_sha256(_r0(old["model_version"], old["constants_sha256"]))},
    }
    measured = {"M2": {RUN: m2}, "M3": {RUN: {"artifact_r0_sha256": "0" * 64}}}
    raw = {
        RUN: {
            "state_sha256": "",
            "variable_ids": [],
            "values": [],
            "phase_branch": {},
            "r0_projection": projection,
        }
    }
    verdict, rows = _judge_rows({**registered, "measures": measures}, measured, {feeding}, m6, raw)
    assert verdict == "STOP"
    assert "does not reproduce the measured hash" in rows[("M3", RUN)]["reasons"][0]
