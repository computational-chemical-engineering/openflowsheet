"""LINE07-VR-2 (V-3; ADR 0064 Amendment VR, D7; ruling `docs/derivations/VR-verification-repairs.md`
§3.2): the verifier reconciles the phase report with the compiled points. RC-1 to RC-10 of §3.3.

States: FB-04 and FB-04 at feed amount 0.0 (`test_v2_certificate_forms._fb04_zero_revision`)
through `run_v2_compiled` under `F6-compiled-v1`, re-certified by `certify(replace(evidence,
phase_report=...))`. Each mutation is compared with its control (the same state re-certified
unmodified): verdicts, ids, results and reasons exactly; the reconciliation's value is a small
integer stored as a float, compared exactly; every other check of the mutated certificate equals
the control's, as a document, except the rows the ruling names.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests" / "f4"))

import coverage_matrix as cm  # type: ignore[import-not-found]  # noqa: E402
from compose_support import stack  # type: ignore[import-not-found]  # noqa: E402
from s07_coolprop_support import require_coolprop  # noqa: E402
from test_std_decanter import decanter_revision  # noqa: E402
from test_std_decanter import decanter_route as _decanter_route  # noqa: E402
from test_v2_certificate_forms import _fb04_zero_revision  # noqa: E402

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.material.scales import energy_scales  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.records.lock import data_lock_sha256  # noqa: E402
from openflowsheet.revision_v2 import parse  # noqa: E402
from openflowsheet.units_v2.binding import admit  # noqa: E402
from openflowsheet.verify import CheckResult  # noqa: E402
from openflowsheet.verify.phase_report import PhaseReport, StabilityWitness  # noqa: E402
from openflowsheet.verify.v2_certificate import Certified, certify  # noqa: E402

RECONCILED: Final = "phase_admissibility.phase_report"
PREFIX: Final = "unreconciled phase_report entries: "
FB04_POINTS: Final = ("feed#feed", "turbine#in", "turbine#isen")


def _fb04_revision() -> dict[str, Any]:
    document: dict[str, Any] = json.loads(
        (ROOT / "benchmarks/f5/fb04/revision.json").read_text(encoding="utf-8")
    )
    return document


@pytest.fixture(scope="module")
def fb04() -> Any:
    found = route.run_v2_compiled(_fb04_revision(), stack(), F6_COMPILED_V1)
    assert found.result.outcome == "CONVERGED", found.result.message
    return found


@pytest.fixture(scope="module")
def fb04_zero() -> Any:
    found = route.run_v2_compiled(_fb04_zero_revision(), stack(), F6_COMPILED_V1)
    assert found.result.outcome == "CONVERGED", found.result.message
    return found


@pytest.fixture
def decanter_route(monkeypatch: pytest.MonkeyPatch) -> None:
    """`test_std_decanter`'s route for X08's case (PR material, `std.decanter` by its factory)."""
    _decanter_route.__wrapped__(monkeypatch)


def _certified(run: Any, report: PhaseReport | None) -> Certified:
    return certify(replace(run.evidence, phase_report=report))


def _checks(found: Certified) -> dict[str, CheckResult]:
    return {check.id: check for check in found.certificate.checks}


def _failing(found: Certified) -> set[str]:
    return {check.id for check in found.certificate.checks if check.result == "fail"}


def _with(report: PhaseReport, *extra: Any) -> PhaseReport:
    return replace(report, points=(*report.points, *extra))


def _entry(report: PhaseReport, point: str) -> Any:
    (entry,) = (p for p in report.points if p.point_id == point)
    return entry


def _extraneous_stable(report: PhaseReport) -> Any:
    """A copy of `feed#feed`'s entry (result `stable`) under the id `extraneous`."""
    entry = _entry(report, "feed#feed")
    assert entry.phase_stability.result == "stable"
    return replace(entry, point_id="extraneous")


def _extraneous_witness(report: PhaseReport) -> Any:
    """The review's entry (triage §1, `~/.cache/line07/cdx/repro.py`): `feed#feed`'s entry under
    the id `extraneous` with the witness W = (1.0,), tm = -1.0, trial `LIQUID`."""
    entry = _entry(report, "feed#feed")
    stability = replace(
        entry.phase_stability,
        result="witness",
        reason="witness",
        witness=StabilityWitness((1.0,), -1.0, "LIQUID"),
    )
    return replace(entry, point_id="extraneous", phase_stability=stability)


def _reconciliation(found: Certified) -> tuple[str, float | None, float | None, str]:
    check = _checks(found)[RECONCILED]
    assert (check.category, check.subject, check.scope) == (
        "phase_admissibility",
        "phase_report",
        "evaluated",
    )
    return check.result, check.value, check.tolerance, check.reason


def _others_equal(found: Certified, control: Certified, *excluded: str) -> None:
    """Every check of `found` not starting with one of `excluded` equals the control's, as a
    document and in the same order."""

    def kept(certified: Certified) -> list[dict[str, Any]]:
        return [
            check.as_document()
            for check in certified.certificate.checks
            if not check.id.startswith(excluded)
        ]

    assert kept(found) == kept(control)


def _report(run: Any) -> PhaseReport:
    report: PhaseReport | None = run.evidence.phase_report
    assert report is not None
    return report


# -- RC-1, RC-6: the controls --------------------------------------------------------------------


def test_rc1_fb04_unmodified_is_verified_and_reconciled(fb04: Any) -> None:
    report = _report(fb04)
    assert tuple(fb04.evidence.points) == FB04_POINTS
    assert [p.point_id for p in report.points] == list(FB04_POINTS)
    found = _certified(fb04, report)
    assert found.certificate.verification_status == "VERIFIED"
    assert _reconciliation(found) == ("pass", 0.0, 0.0, "")
    assert not _checks(found)[RECONCILED].near_threshold
    # the route's own certificate is the re-certified one, and it carries the row once, after the
    # per-point phase checks and before the stream-point checks (§3.2)
    assert found.certificate.as_document() == fb04.certified.certificate.as_document()
    ids = [check.id for check in found.certificate.checks]
    assert ids.count(RECONCILED) == 1
    at = ids.index(RECONCILED)
    assert ids[at - 1].startswith("phase_admissibility.turbine#isen")
    assert ids[at + 1].startswith("stream_point.")


def test_rc6_fb04_zero_unmodified_is_verified_and_reconciled(fb04_zero: Any) -> None:
    report = _report(fb04_zero)
    assert report.points == ()
    found = _certified(fb04_zero, report)
    assert found.certificate.verification_status == "VERIFIED"
    assert _reconciliation(found) == ("pass", 0.0, 0.0, "")
    for point in FB04_POINTS:
        check = _checks(found)[f"phase_admissibility.{point}"]
        assert (check.result, check.reason) == ("not_applicable", "ZERO_FLOW")
    assert found.certificate.as_document() == fb04_zero.certified.certificate.as_document()


# -- RC-2, RC-3: an unknown entry ----------------------------------------------------------------


def test_rc2_an_extra_stable_entry_fails_the_reconciliation(fb04: Any) -> None:
    report = _report(fb04)
    control = _certified(fb04, report)
    found = _certified(fb04, _with(report, _extraneous_stable(report)))
    assert found.certificate.verification_status == "FAILED"
    assert _failing(found) == {RECONCILED}
    assert _reconciliation(found) == (
        "fail",
        1.0,
        0.0,
        PREFIX + "unknown [extraneous], dormant []",
    )
    _others_equal(found, control, RECONCILED)


def test_rc3_the_reviews_witness_entry_fails_and_is_copied_as_handed(fb04: Any) -> None:
    report = _report(fb04)
    control = _certified(fb04, report)
    extended = _with(report, _extraneous_witness(report))
    found = _certified(fb04, extended)
    assert found.certificate.verification_status == "FAILED"
    assert found.certificate.false_success_detected
    assert _failing(found) == {RECONCILED}
    assert _reconciliation(found) == (
        "fail",
        1.0,
        0.0,
        PREFIX + "unknown [extraneous], dormant []",
    )
    assert found.certificate.phase_report == extended
    assert len(found.certificate.phase_report.points) == 4
    _others_equal(found, control, RECONCILED)


# -- RC-4, RC-8: a dormant entry -----------------------------------------------------------------


def test_rc4_an_entry_at_a_dormant_point_fails_the_reconciliation(
    fb04: Any, fb04_zero: Any
) -> None:
    report = _report(fb04_zero)
    control = _certified(fb04_zero, report)
    found = _certified(fb04_zero, _with(report, _entry(_report(fb04), "turbine#in")))
    assert found.certificate.verification_status == "FAILED"
    assert _failing(found) == {RECONCILED}
    assert _reconciliation(found) == (
        "fail",
        1.0,
        0.0,
        PREFIX + "unknown [], dormant [turbine#in]",
    )
    check = _checks(found)["phase_admissibility.turbine#in"]
    assert (check.result, check.scope, check.reason) == (
        "not_applicable",
        "not_applicable",
        "ZERO_FLOW",
    )
    _others_equal(found, control, RECONCILED)


def test_rc8_unknown_and_dormant_count_as_a_sum(fb04: Any, fb04_zero: Any) -> None:
    report = _report(fb04_zero)
    control = _certified(fb04_zero, report)
    extra = (_extraneous_stable(_report(fb04)), _entry(_report(fb04), "turbine#in"))
    found = _certified(fb04_zero, _with(report, *extra))
    assert found.certificate.verification_status == "FAILED"
    assert _failing(found) == {RECONCILED}
    assert _reconciliation(found) == (
        "fail",
        2.0,
        0.0,
        PREFIX + "unknown [extraneous], dormant [turbine#in]",
    )
    _others_equal(found, control, RECONCILED)


# -- RC-5, RC-9: a missing entry -----------------------------------------------------------------


def _without_isen(report: PhaseReport) -> PhaseReport:
    return replace(report, points=tuple(p for p in report.points if p.point_id != "turbine#isen"))


def test_rc5_a_missing_entry_stays_unsupported_and_is_not_counted(fb04: Any) -> None:
    report = _report(fb04)
    control = _certified(fb04, report)
    found = _certified(fb04, _without_isen(report))
    assert found.certificate.verification_status == "UNVERIFIED"
    assert _failing(found) == set()
    check = _checks(found)["phase_admissibility.turbine#isen"]
    assert (check.result, check.scope, check.reason) == (
        "unsupported",
        "unsupported",
        "no phase_report entry",
    )
    assert _reconciliation(found) == ("pass", 0.0, 0.0, "")
    # the isen point's own rows are replaced by the one `unsupported` row; nothing else moved
    _others_equal(found, control, "phase_admissibility.turbine#isen")


def test_rc9_failed_beats_unverified_and_missing_does_not_mask_unknown(fb04: Any) -> None:
    report = _report(fb04)
    missing = _certified(fb04, _without_isen(report))
    found = _certified(fb04, _with(_without_isen(report), _extraneous_stable(report)))
    assert found.certificate.verification_status == "FAILED"
    assert _failing(found) == {RECONCILED}
    assert _reconciliation(found) == (
        "fail",
        1.0,
        0.0,
        PREFIX + "unknown [extraneous], dormant []",
    )
    assert _checks(found)["phase_admissibility.turbine#isen"].reason == "no phase_report entry"
    _others_equal(found, missing, RECONCILED)


# -- RC-7: no closure ----------------------------------------------------------------------------


def test_rc7_a_run_without_closure_writes_no_reconciliation(fb04: Any) -> None:
    found = _certified(fb04, None)
    assert found.certificate.verification_status == "UNVERIFIED"
    assert found.certificate.phase_report is None
    checks = _checks(found)
    assert RECONCILED not in checks
    for point in FB04_POINTS:
        check = checks[f"phase_admissibility.{point}"]
        assert (check.result, check.reason) == ("unsupported", "no phase_report entry")
    per_point = tuple(f"phase_admissibility.{p}." for p in FB04_POINTS)
    assert not [check_id for check_id in checks if check_id.startswith(per_point)]
    assert _failing(found) == set()
    # ADR 0081 D5 (E-VS1-12.7's registered class; re-taken on wp/STAB1): S1's source point
    # `feed#feed` is not verified without a phase report, so S1 is not judged
    s1 = checks["stream_point.S1"]
    assert (s1.result, s1.reason) == ("unsupported", "stream_point_unsourced(S1, feed#feed)"), s1
    control = _certified(fb04, _report(fb04))
    assert _checks(control)["stream_point.S1"].result == "pass"
    _others_equal(
        found,
        control,
        RECONCILED,
        "stream_point.S1",
        *(f"phase_admissibility.{p}" for p in FB04_POINTS),
    )


# -- RC-10: the id cannot collide ----------------------------------------------------------------


def _compiled_points(document: Mapping[str, Any], store: Any) -> tuple[str, ...]:
    """The compiled point ids of `document` as `run_v2_compiled` compiles them (its first steps,
    without the solve); RC-10's control checks this against FB-04's run."""
    parsed = parse(document)
    assert not admit(parsed)
    material = route._material(parsed, store, energy_scales(F6_COMPILED_V1.as_document()))  # noqa: SLF001
    topology = route._topology(parsed, material)  # noqa: SLF001
    compiled = route._compile(  # noqa: SLF001
        parsed, topology, material.fresh(), data_lock_sha256(material.lock.document)
    )
    return tuple(compiled.points)


def _coverage_points() -> dict[str, tuple[str, ...]]:
    registry = cm._builtin_registry()  # noqa: SLF001
    bases = cm.load_bases()
    units = {(u.id, u.version): u for u in registry.descriptors(("unit_model",))}
    methods = {(m.id, m.version): m for m in registry.descriptors(("property_method",))}
    found = {}
    for row in cm.verdict_rows(registry):
        if not row["admitted"]:
            continue
        unit = units[(row["unit"], row["unit_version"])]
        method = methods[(row["method"], row["method_version"])]
        document = cm.case_revision(unit, method, bases[method.id])
        found[f"{unit.id}@{method.id}"] = _compiled_points(document, cm._store())  # noqa: SLF001
    return found


def _hashed(corpus: Mapping[str, tuple[str, ...]]) -> None:
    for case, points in corpus.items():
        assert points, case
        for point in points:
            assert "#" in point, (case, point)
            assert f"phase_admissibility.{point}" != RECONCILED


def test_rc10_every_compiled_point_id_carries_a_hash(fb04: Any) -> None:
    """FB-04 and the 56 coverage cases (the compile helper's control: FB-04's run; W3-WO2b added
    the reactor's three, W3-WO3b the separator's on `cubic.pr-v1`, W3 rulings §21; F6GAP GAP-1
    the separator's on `composed.iapws95-v1` and `composed.coolprop-heos-v1`, rulings §2.5)."""
    require_coolprop()  # the builtin registry's cases include composed.coolprop-heos-v1
    assert _compiled_points(_fb04_revision(), stack()) == tuple(fb04.evidence.points)
    cases = _coverage_points()
    assert len(cases) == 56
    corpus = {"FB-04": tuple(fb04.evidence.points), **cases}
    print(f"\nRC-10: {sum(len(p) for p in corpus.values())} point ids in {len(corpus)} cases")
    _hashed(corpus)


def test_rc10_x08_point_ids_carry_a_hash(decanter_route: None) -> None:
    """X08's case (registration §4 on the sheet route of `test_std_decanter`): its compiled point
    ids carry `#`. Its producer report reconciling is X08's own `VERIFIED` (`test_std_decanter`,
    `tests/x08/test_decanter.py`), which now includes this row."""
    points = _compiled_points(decanter_revision(), None)
    assert points == ("feed#feed", "decanter#drum")
    _hashed({"X08": points})
