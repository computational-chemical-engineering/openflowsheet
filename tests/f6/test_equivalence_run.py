"""F6-WO6 equivalence harness (ruling `docs/derivations/F6WO6-S1-ruling.md`): the committed record
`benchmarks/f6/equivalence.json` against the registration (assertion 1), and one live step-1 case
with its control (assertions 5 and 8 on Wilson), the CoolProp skip path (assertion 9) and step 2's
shift against P2 (assertion 11). The relation's ratio is D2.1's (ruling 2.3)."""

from __future__ import annotations

import importlib.util
import json
import math
import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from conftest import HOST_PLATFORM

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import f6_equivalence as fe  # noqa: E402
from s07_coolprop_support import REQUIRE_VARIABLE  # noqa: E402

RECORD = json.loads(fe.RESULT.read_text(encoding="utf-8"))
CORPUS = fe.load_corpus()


def test_1_the_record_follows_the_registration() -> None:
    assert RECORD["format"] == fe.RESULT_FORMAT
    assert RECORD["counts"]["corpus"] == 87
    assert RECORD["counts"]["compared"] + RECORD["counts"]["skipped"] == 9
    # a revision id can occur twice in the corpus (two documents): compare sorted rows
    registered = sorted((c["revision_id"], c["status"], c["reason"]) for c in CORPUS["cases"])
    pending = sorted((p["revision_id"], p["status"], p["reason"]) for p in RECORD["pending"])
    assert len(pending) == 78
    assert pending == [row for row in registered if row[1] != "compared"]
    assert sorted(RECORD["cases"]) == [row[0] for row in registered if row[1] == "compared"]


def test_the_ratio_is_d21() -> None:
    assert fe.ratio("temperature", 300.0, 300.0) == 0.0
    assert fe.ratio("temperature", 300.0, 300.0 + 1e-6) == pytest.approx(1.0, rel=1e-6)
    assert fe.ratio("heat_rate", 1e9, 1e9 + 1.0) == pytest.approx(1.0)
    assert fe.ratio("dimensionless", 0.5, 0.5 + 5e-10) == pytest.approx(1.0, rel=1e-6)


def test_5_8_gp_c1_holds_and_its_control_fails() -> None:
    (case,) = fe.compared_cases(CORPUS, ["S11-GP-C1"])
    models = fe.load_map()
    report, _, _ = fe.step1(case, models)
    assert report["equivalent"], report
    assert max(report["max_ratio"].values()) <= 1.0
    legacy = fe.legacy_document(case)
    control = fe.control_document(fe.std_document(case, legacy, models)[0])
    perturbed = fe.compare(fe.std_leg(control), fe.legacy_leg(legacy))
    assert not perturbed["equivalent"]
    assert any(".n[" in failure for failure in perturbed["failures"])


def _run_or_skip(rid: str) -> dict[str, object]:
    """One compared case through `run_all`; a case the harness skips is a pytest skip with the
    harness's own reason (the import it lacks), or a failure under CI's require flag (S07)."""
    entry: dict[str, object] = fe.run_all([rid], controls=False)["cases"][rid]
    if "skipped" in entry:
        if os.environ.get(REQUIRE_VARIABLE) == "1":
            pytest.fail(str(entry["skipped"]))
        pytest.skip(str(entry["skipped"]))
    return entry


def _without_ratios(entry: Any) -> Any:
    if isinstance(entry, dict):
        return {k: _without_ratios(v) for k, v in entry.items() if k != "max_ratio"}
    if isinstance(entry, list):
        return [_without_ratios(v) for v in entry]
    return entry


def _ratios(entry: Any) -> list[float]:
    if isinstance(entry, dict):
        found = [float(v) for v in entry.get("max_ratio", {}).values()]
        return found + [r for k, v in entry.items() if k != "max_ratio" for r in _ratios(v)]
    if isinstance(entry, list):
        return [r for v in entry for r in _ratios(v)]
    return []


def test_9_th_c2_live_matches_the_record() -> None:
    entry = json.loads(json.dumps(_run_or_skip("S11-TH-C2")))
    record = {k: v for k, v in RECORD["cases"]["S11-TH-C2"].items() if k in entry}
    if HOST_PLATFORM == ("x86_64", "Linux"):
        # The record was written on ref-x86-64; there the live run is the record, bit for bit.
        assert entry == record
        return
    # Elsewhere CoolProp's last digits move the max_ratio values (aarch64, CI 50806480342:
    # heat_rate 3.6e-09 -> 7.2e-09, temperature 0.0 -> 1.71e-07): every other field exactly, and
    # every max_ratio within the equivalence criterion, <= 1 (DECISION F6GAP-CI1-5).
    assert _without_ratios(entry) == _without_ratios(record)
    assert all(r <= 1.0 for r in _ratios(entry)), _ratios(entry)


def test_9_without_coolprop_th_c2_skips_and_eight_are_compared(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Assertion 9. The legs are stubbed: the compared count depends only on the skip path, and
    the live legs are pinned by assertion 1's record and the tests above."""
    real = importlib.util.find_spec
    monkeypatch.setattr(
        importlib.util, "find_spec", lambda name, *a: None if name == "CoolProp" else real(name, *a)
    )
    monkeypatch.delenv(REQUIRE_VARIABLE, raising=False)
    assert not fe.coolprop_available()
    with pytest.raises(pytest.skip.Exception, match=r"import CoolProp"):
        _run_or_skip("S11-TH-C2")
    stub = {"equivalent": False, "verdicts": [], "refusals": ["stub"]}
    monkeypatch.setattr(fe, "step1", lambda case, models: (dict(stub), None, None))
    monkeypatch.setattr(fe, "step2", lambda case, models, native: dict(stub))
    assert fe.main([]) == 0
    out = capsys.readouterr().out
    assert "S11-TH-C2: skipped (import CoolProp" in out
    (summary,) = [line for line in out.splitlines() if line.startswith("SUMMARY counts")]
    assert "'compared': 8," in summary and "'skipped': 1," in summary, summary


#: The ruling's P2 row: on `ELEMENTAL-ref-v1`, ĥ of water moves by Δ/M (J/kg).
P2_SHIFT_H2O = -2547981.539946992


def test_11_th_v1_step2_shift_is_p2s() -> None:
    """Assertion 11's cross-check (a regression cross-check, D2.1): on TH-V1 every connection's
    ĥ on `ELEMENTAL-ref-v1` minus its native ĥ is P2's Δ/M for water."""
    (case,) = fe.compared_cases(CORPUS, ["S11-TH-V1"])
    models = fe.load_map()
    legacy = fe.legacy_document(case)
    native = fe.run_std(fe.std_document(case, legacy, models)[0]).state()
    shifted = fe.run_std(fe.std_document(case, legacy, models, convention=fe.SHIFTED)[0]).state()
    moves = {v: shifted[v] - native[v] for v in native if v.endswith("~h")}
    assert len(moves) == 4
    assert max(fe.ratio("specific_enthalpy", d, P2_SHIFT_H2O) for d in moves.values()) <= 1.0


def test_s5_own_points_agree_with_the_sibling_and_a_divergence_is_caught() -> None:
    """Review S5 on GP-C1: the run's own points (the feed at S1, the XP point at S2, the drum's
    content point over its outlets S3 and S4) agree with the detached sibling's T and phase
    signature; a sibling that opened the vapor outlet two-phase, or at another T, is reported."""
    (case,) = fe.compared_cases(CORPUS, ["S11-GP-C1"])
    document, _ = fe.std_document(case, fe.legacy_document(case), fe.load_map())
    run = fe.run_std(document)
    streams, _ = fe._std_streams(run, {})
    assert fe._own_points(run, document, streams) == (3, [])
    assert RECORD["cases"]["S11-GP-C1"]["step1"]["own_points"] == [3, 0]
    (vapor,) = [c for c, s in streams.items() if s.signature() == {"VAPOR"}]
    stream = streams[vapor]
    assert stream.t is not None
    two_phase = dict(streams)
    two_phase[vapor] = fe.Stream(
        False, stream.n, stream.t, stream.p, stream.h_flow, {**stream.phases, "LIQUID": stream.n}
    )
    checked, differ = fe._own_points(run, document, two_phase)
    assert checked == 3 and any(": signature " in d for d in differ), differ
    hotter = dict(streams)
    hotter[vapor] = fe.Stream(
        False, stream.n, stream.t + 1e-3, stream.p, stream.h_flow, stream.phases
    )
    checked, differ = fe._own_points(run, document, hotter)
    assert checked == 3 and any(f"at {vapor}: T" in d for d in differ), differ


#: Rulings F6GAP P14: GP-M1's isentropic outlet at the trace proxy (370 K, 4e4 -> 5e4 Pa).
P14_GP_M1_ISEN_T = 387.41007090234444


def test_s5_an_isentropic_reference_is_at_no_stream_state() -> None:
    """DECISION F6GAP-8: a compressor's isentropic point (the inlet's amounts and entropy at the
    outlet's P) is at no connection's state, so S5 does not hold it against the outlet's T (the
    actual outlet is h_in + Δh_s/η). On GP-M1 the point is P14's state, about 4.3 K below S2;
    the feed and the inlet point stay checked against S1."""
    (case,) = fe.compared_cases(CORPUS, ["S11-GP-M1"])
    document, _ = fe.std_document(case, fe.legacy_document(case), fe.load_map())
    run = fe.run_std(document)
    streams, _ = fe._std_streams(run, {})
    assert fe._own_points(run, document, streams) == (2, [])
    model, at = run.problem.model, run.state()
    point = model._points["M#isen"]
    isen = model.evaluate(
        "M#isen", tuple(at[v] for v in (*point.inputs.amounts, *point.inputs.spec))
    ).temperature
    assert fe.ratio("temperature", isen, P14_GP_M1_ISEN_T) <= 1.0
    s2 = streams["S2"].t
    assert s2 is not None and fe.ratio("temperature", isen, s2) > 1e3


def test_a4_5_th_c1_pi_at_s5_is_the_runs_own_point() -> None:
    """F6GAP rulings A4.5 (§12.5, FINDING F6GAP-E7-1): TH-C1's S5 is the βP point's saturated
    liquid. Π(S5) reads the run's own point there (β bitwise +0.0, the phase LIQUID alone), not
    the PH sibling's re-flash one ulp above h_L (VAPOR 1.06e-17 mol/s), so step 1 is equivalent
    with no R1 band entry; the own-point cross-check is unchanged (5 points)."""
    (case,) = fe.compared_cases(CORPUS, ["S11-TH-C1"])
    report, std, _ = fe.step1(case, fe.load_map())
    assert report["equivalent"], report["failures"]
    assert report["failures"] == report["r1"] == report["r1_near"] == report["r2_differ"] == []
    assert "S5 <- C.outlet_vapor_fraction#xp" in report["own_pi"][0]
    assert report["own_pi"][1] == []
    s5 = std.streams["S5"]
    assert s5.beta() == 0.0 and math.copysign(1.0, s5.beta()) > 0.0
    assert set(s5.phases) == {"LIQUID"}
    assert report["own_points"] == [5, 0]


def test_gap3_th_r1_runs_from_the_declared_tear_and_routes_as_legacy() -> None:
    """GAP-3: from the declared tear both step-1 legs are `VERIFIED` and equivalent. E-F6-10 (a):
    each split point's phases leave by the same connections on both legs, exactly; the amounts
    agree within D2.1 (5 ulp measured, not bitwise). Step 2 from the same start is equivalent since
    F6-SAT ruling 1 (`P#in` on a phase boundary, F6-WO9a-F1): both conventions `VERIFIED`."""
    (case,) = fe.compared_cases(CORPUS, ["S11-TH-R1"])
    report, std, old = fe.step1(case, fe.load_map())
    recorded = RECORD["cases"]["S11-TH-R1"]
    assert report["verdicts"] == ["VERIFIED", "VERIFIED"]
    assert report["equivalent"] and max(_ratios(report)) <= 1.0
    assert _without_ratios(report) == _without_ratios(recorded["step1"])
    for connection, phase in (("S5", "VAPOR"), ("S6", "LIQUID"), ("S8", "LIQUID")):
        assert set(std.streams[connection].phases) == {phase}
        assert set(old.streams[connection].phases) == {phase}
    assert recorded["step2"]["verdicts"] == ["VERIFIED", "VERIFIED"]
    assert recorded["step2"]["equivalent"]


def test_the_summary_reads_the_frozen_record_and_flags_a_duplicate_and_a_moved_document() -> None:
    """CAP-PILOT-2 B3's summary on trial 1's frozen record: the 9 ids observed, no duplicate,
    no skip, every document digest equal to the corpus and the case file; a duplicated case key
    and a changed frozen digest are reported."""
    frozen = json.loads(fe.FROZEN.read_text(encoding="utf-8"))["trial"]
    text = (ROOT / "benchmarks/f6/equivalence-trial1.json").read_text(encoding="utf-8")
    lines = fe.summary(text, frozen, fe.load_corpus(), "sha")
    assert lines[1] == ("ids frozen 9 observed 9 missing [] extra [] duplicates [] skipped []")
    assert sum(" equal frozen " in line for line in lines) == 9
    assert "step1 equivalent 4 of 9: " in "\n".join(lines)
    doubled = text.replace('"S11-GP-C1": {', '"S11-GP-C1": {"x": 1}, "S11-GP-C1": {', 1)
    assert "duplicates ['S11-GP-C1']" in fe.summary(doubled, frozen, fe.load_corpus(), "sha")[1]
    moved = json.loads(json.dumps(frozen))
    moved["cases"][0]["document_sha256"] = "0" * 64
    assert " DIFFERS frozen 000000000000" in "\n".join(
        fe.summary(text, moved, fe.load_corpus(), "sha")
    )


# -- `--check` (docs/briefs/REL070-line-0.7.md D-5, EQ-1 to EQ-5), on the committed record --

TRIAL = json.loads(fe.FROZEN.read_text(encoding="utf-8"))["trial"]


def _copy(document: Any) -> Any:
    return json.loads(json.dumps(document))


def _checked(
    result: Any, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> tuple[int, list[str], str]:
    """`--check` on `result` in place of the live run: exit status, failed criteria, last line."""
    monkeypatch.setattr(fe, "run_all", lambda only: result)
    status = fe.main(["--check"])
    lines = capsys.readouterr().out.splitlines()
    return status, [line.split()[0] for line in lines if line[5:9] == "FAIL"], lines[-1]


def test_check_passes_on_the_record(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert fe.check(RECORD, TRIAL, CORPUS) == {"EQ-1": [], "EQ-2": [], "EQ-3": [], "EQ-4": []}
    assert _checked(RECORD, monkeypatch, capsys) == (0, [], "equivalence check: PASS")


def _skip_th_c2(result: Any) -> None:
    result["cases"]["S11-TH-C2"] = {"skipped": "stub"}
    result["counts"] |= {"compared": 8, "skipped": 1}


def _flip(*path: str, value: Any) -> Callable[[Any], None]:
    def edit(result: Any) -> None:
        for key in path[:-1]:
            result = result[key]
        assert result[path[-1]] != value
        result[path[-1]] = value

    return edit


@pytest.mark.parametrize(
    ("edit", "failed"),
    [
        pytest.param(_flip("counts", "pending", value=77), ["EQ-1"], id="eq1-count"),
        pytest.param(_skip_th_c2, ["EQ-1", "EQ-2", "EQ-3"], id="eq1-skipped"),
        pytest.param(
            _flip("cases", "S11-GP-C1", "step1", "equivalent", value=False),
            ["EQ-2"],
            id="eq2-not-equivalent",
        ),
        pytest.param(
            _flip("cases", "S11-GP-M2", "step1", "refusals", value=["another_refusal"]),
            ["EQ-2"],
            id="eq2-another-legacy-refusal",
        ),
        pytest.param(
            _flip("cases", "S11-TH-R1", "step2", "equivalent", value=False),
            ["EQ-3"],
            id="eq3-lost",
        ),
        pytest.param(
            _flip("cases", "S11-GP-C1", "step2", "equivalent", value=True),
            ["EQ-3"],
            id="eq3-gained",
        ),
        pytest.param(
            _flip("cases", "S11-TH-V1", "step2", "non_vacuous", value=False),
            ["EQ-3"],
            id="eq3-vacuous",
        ),
        pytest.param(
            _flip("cases", "S11-TH-C1", "step2", "control_fails", value=[False, True]),
            ["EQ-3"],
            id="eq3-unshifted-control-holds",
        ),
        pytest.param(
            _flip("cases", "S11-TH-R1", "step2", "control_fails", value=[True, False]),
            ["EQ-3"],
            id="eq3-reversed-control-holds",
        ),
        pytest.param(
            lambda result: result["cases"]["S11-TH-C2"]["step2"].pop("control_fails"),
            ["EQ-3"],
            id="eq3-no-control-ran",
        ),
        pytest.param(
            _flip("controls", "Wilson", "fails", value=False), ["EQ-4"], id="eq4-control-holds"
        ),
        pytest.param(
            _flip("controls", "Wilson", "fails", value=None), ["EQ-4"], id="eq4-no-control-ran"
        ),
        pytest.param(lambda result: result["controls"].clear(), ["EQ-4"], id="eq4-absent"),
    ],
)
def test_check_fails_on_one_flipped_record(
    edit: Callable[[Any], None],
    failed: list[str],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """EQ-5 with one change per case: the criterion it breaks, the last line and exit 1."""
    result = _copy(RECORD)
    edit(result)
    assert _checked(result, monkeypatch, capsys) == (1, failed, "equivalence check: FAIL")


def test_check_eq1_reads_the_ids_and_the_document_digests() -> None:
    """EQ-1's frozen side: another id, and a digest moved in the frozen record or the corpus."""
    renamed = _copy(RECORD)
    renamed["cases"]["S11-XX"] = renamed["cases"].pop("S11-GP-C1")
    (miss,) = fe.check(renamed, TRIAL, CORPUS)["EQ-1"]
    assert miss.startswith("ids ")
    frozen = _copy(TRIAL)
    frozen["cases"][0]["document_sha256"] = "0" * 64
    corpus = _copy(CORPUS)
    (row,) = [c for c in corpus["cases"] if c["revision_id"] == "S11-GP-C1"]
    row["document_sha256"] = "0" * 64
    moved = ["document_sha256 differs ['S11-GP-C1']"]
    assert fe.check(RECORD, frozen, CORPUS)["EQ-1"] == moved
    assert fe.check(RECORD, TRIAL, corpus)["EQ-1"] == moved


@pytest.mark.parametrize("other", [["--case", "S11-GP-C1"], ["--write"], ["--summary"]])
def test_check_takes_no_partial_run(other: list[str]) -> None:
    with pytest.raises(SystemExit) as error:
        fe.main(["--check", *other])
    assert error.value.code == 2
