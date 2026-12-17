"""ADR 0081 WO-VS1-4: the audit (D6) and default mode's counts.

The audit's two CI tests (D6 "When"): F5 cold (the X08 decanter through `run_v2_compiled`,
`test_vs1_certify_claim.py`'s case), here, and FB-04 (E-VS1-10.2), `test_fb04_verified.py`'s;
each certified with `audit=True`. Exit tests E-VS1-10.1 and 10.3 to 10.7 (10.8 at verifier
level is `test_vs1_tpd_search.py`'s), and default mode's E-VS1-1.2 over the whole of `certify`
(the streams included) and E-VS1-1.3 from the searches' job logs (E-VS1-1.4 is
`test_vs1_streams.py`'s, 1.8 `scripts/vs1_counts.py`'s report). Reference values `[vs1: …]`
from `docs/derivations/scripts/vs1_reference.json`.
"""

from __future__ import annotations

import sys
from collections import Counter
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
for _path in (ROOT / "tests" / "f5", ROOT / "tests" / "f6", ROOT / "tests" / "f4"):
    sys.path.insert(0, str(_path))

import test_std_decanter as td  # noqa: E402
from test_vs1_certify_claim import (  # noqa: E402
    DRUM,
    DRUM_SLOTS,
    FEED,
    TAU_E,
    VS1,
    _captured,
    _checks,
    _one_point,
    _report,
    _single_l1,
    _status,
)

import openflowsheet.verify.phase_check as phase_check_module  # noqa: E402
import openflowsheet.verify.tpd_search as search_module  # noqa: E402
from openflowsheet.material import model as material  # noqa: E402
from openflowsheet.material.model import ClaimedSlot, ClaimedState  # noqa: E402
from openflowsheet.methods.cubic_pr import CubicPR  # noqa: E402
from openflowsheet.phase import multiphase  # noqa: E402
from openflowsheet.verify.audit import stream_check  # noqa: E402
from openflowsheet.verify.tpd_search import (  # noqa: E402
    IDEAL_VAPOUR,
    TAU_COMP,
    TAU_TM,
    SearchResult,
)
from openflowsheet.verify.v2_certificate import certify  # noqa: E402

#: E-VS1-1.2's wrapped functions: the bracketed searches, the TP flash, the unrestricted flash
#: and the fixed-set solve.
WRAPPED: Final = (
    (multiphase, "_bracketed"),
    (multiphase, "_spec_bracket"),
    (multiphase, "_tp"),
    (material, "native_flash"),
    (material, "solve_set"),
)
AUDIT_ROWS: Final = ("rediscovery", "stability", "scan")
#: The reference names the bases by phase in Q4.R3 order (L1, V, L2 = FLUID, FLUID.2, FLUID.3 at
#: the drum; L1, L2 = FLUID, FLUID.2 at the feed point).
RENAME: Final = {
    DRUM: {"L1": "FLUID", "V": "FLUID.2", "L2": "FLUID.3"},
    FEED: {"L1": "FLUID", "L2": "FLUID.2"},
}
#: The reference's point names.
REFERENCE_POINT: Final = {DRUM: "decanter#drum", FEED: "feed"}


def _f(value: Any) -> float:
    return float(value)


def _rel(found: float | None, expected: float, band: float) -> bool:
    return found is not None and abs(found - expected) <= band * abs(expected)


@contextmanager
def _counted() -> Iterator[tuple[Counter[str], list[tuple[str, SearchResult]], list[int]]]:
    """E-VS1-1.2's counters, PR `evaluate` calls, every D4.1 search (its first job's base names
    the point: `as_is[<label>]`, and its bases) with its result, and the minimisations."""
    counts: Counter[str] = Counter()
    searches: list[tuple[str, SearchResult]] = []
    minimisations: list[int] = []
    with pytest.MonkeyPatch.context() as patch:
        for module, name in WRAPPED:
            original = getattr(module, name)

            def wrapped(*args: Any, _name: str = name, _orig: Any = original, **kwargs: Any) -> Any:
                counts[_name] += 1
                return _orig(*args, **kwargs)

            patch.setattr(module, name, wrapped)
        evaluate = CubicPR.evaluate

        def pr(self: Any, *args: Any, **kwargs: Any) -> Any:
            counts["pr_evaluate"] += 1
            return evaluate(self, *args, **kwargs)

        search, minimise = phase_check_module.tpd_search, search_module._minimise

        def recorded(*args: Any, **kwargs: Any) -> SearchResult:
            result = search(*args, **kwargs)
            searches.append(("audit" if kwargs.get("bases") else "default", result))
            return result

        def counted(*args: Any, **kwargs: Any) -> Any:
            minimisations.append(1)
            return minimise(*args, **kwargs)

        patch.setattr(CubicPR, "evaluate", pr)
        patch.setattr(phase_check_module, "tpd_search", recorded)
        patch.setattr(search_module, "_minimise", counted)
        yield counts, searches, minimisations


def _expected_jobs(point: str, audit: bool) -> list[str]:
    """`[vs1: start_jobs]` at `point` in the code's labels, without the z jobs unless `audit`."""
    rename = RENAME[point]
    found = []
    for job in VS1["start_jobs"][REFERENCE_POINT[point]]:
        head, bracket, base = job.partition("[")
        name = base.rstrip("]")
        if name == "z" and not audit:
            continue
        found.append(f"{head}[{rename.get(name, name)}]" if bracket else head)
    return found


def _point_of(result: SearchResult) -> str:
    return DRUM if any(job.endswith("[FLUID.3]") for job in result.jobs) else FEED


# -- the runs ------------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def f5() -> Iterator[Any]:
    """F5 cold: the decanter case through the route (the patch stays for `fresh_compile`)."""
    with pytest.MonkeyPatch.context() as patch:
        td.decanter_route.__wrapped__(patch)
        yield td._run(td.decanter_revision())


@pytest.fixture(scope="module")
def audited(f5: Any) -> Iterator[tuple[Any, Counter[str], list[tuple[str, SearchResult]], int]]:
    """F5 cold certified with the audit, counted."""
    with _counted() as (counts, searches, minimisations):
        certified = certify(f5.evidence, audit=True)
    yield certified, counts, searches, len(minimisations)


@pytest.fixture(scope="module")
def wh340() -> Iterator[Any]:
    """E-VS1-6.5's test-only case at 340 K."""
    with pytest.MonkeyPatch.context() as patch:
        td.decanter_route.__wrapped__(patch)
        yield td._run(_one_point(340.0))


def _x(run: Any, **changes: float) -> tuple[float, ...]:
    at = dict(zip(run.evidence.variable_ids, run.evidence.x, strict=True))
    at.update(changes)
    return tuple(at[v] for v in run.evidence.variable_ids)


# -- E-VS1-1.2 (streams) and 1.3: F5 cold, default mode ------------------------------------------


def test_e_vs1_1_2_streams_and_1_3_jobs(f5: Any) -> None:
    """E-VS1-1.2 over the whole of `certify` (points and streams): 0 calls of each wrapped
    function. E-VS1-1.3: 12 jobs at the drum and 9 at the feed point in `[vs1: start_jobs]`
    order without the z jobs, 0 merges, minimisations = jobs."""
    with _counted() as (counts, searches, minimisations):
        certified = certify(f5.evidence)
    jobs = {_point_of(result): result for _, result in searches}
    print(f"\n1.2 (streams): {dict(counts)}; 1.3: "
          f"{ {p: (len(r.jobs), r.merged) for p, r in jobs.items()} }, "
          f"minimisations {len(minimisations)}")  # fmt: skip
    assert _status(certified) == "VERIFIED"
    for _, name in WRAPPED:
        assert counts[name] == 0, name
    assert 0 < counts["pr_evaluate"] <= 1500
    assert len(searches) == 2 and all(kind == "default" for kind, _ in searches)
    for point, starts in ((DRUM, 12), (FEED, 9)):
        assert len(jobs[point].jobs) == VS1["starts"][REFERENCE_POINT[point]] == starts
        assert list(jobs[point].jobs) == _expected_jobs(point, audit=False)
        assert jobs[point].merged == 0
    assert len(minimisations) == 21


# -- E-VS1-10: the audit -------------------------------------------------------------------------


def test_e_vs1_10_1_f5_cold_audit(f5: Any, audited: Any) -> None:
    certified, _, searches, _ = audited
    checks = _checks(certified)
    for point in (DRUM, FEED):
        for row in AUDIT_ROWS:
            check = checks[f"audit.{row}.{point}"]
            print(f"\n10.1 {check.id}: {check.result} {check.value!r} {check.reason}")
            assert check.result == "pass", check
    for connection in ("I", "V", "L", "H"):
        check = checks[f"audit.stream_point.{connection}"]
        print(f"10.1 {check.id}: {check.result}, T relative {check.value!r}")
        assert check.result == "pass", check
    audit = {_point_of(result): result for kind, result in searches if kind == "audit"}
    for point in (DRUM, FEED):
        assert len(audit[point].jobs) == VS1["starts_audit"][REFERENCE_POINT[point]]
        assert list(audit[point].jobs) == _expected_jobs(point, audit=True)
        scan = checks[f"audit.scan.{point}"]
        reference = _f(VS1["audit_scan"]["points"][REFERENCE_POINT[point]]["least_tm"])
        print(f"10.1 scan {point}: least {scan.value!r} (reference {reference!r})")
        assert scan.value is not None and scan.value >= -TAU_TM
    assert len(audit[DRUM].jobs) == 15 and len(audit[FEED].jobs) == 12


def test_e_vs1_10_3_the_audit_adds_ids_only(f5: Any, audited: Any) -> None:
    certified = audited[0]
    default = [(c.id, c.result) for c in f5.certificate.checks]
    found = [(c.id, c.result) for c in certified.certificate.checks]
    added = found[len(default) :]
    print(f"\n10.3: {len(default)} default checks, {len(added)} audit ids; "
          f"{certified.certificate.verification_status}")  # fmt: skip
    assert found[: len(default)] == default
    assert added and all(check_id.startswith("audit.") for check_id, _ in added)
    assert len(added) == 2 * len(AUDIT_ROWS) + 4
    assert certified.certificate.verification_status == f5.certificate.verification_status


def test_e_vs1_10_4_the_audit_flashes(audited: Any) -> None:
    counts, minimisations = audited[1], audited[3]
    print(f"\n10.4: {dict(counts)}; minimisations {minimisations}")
    assert sum(counts[name] for _, name in WRAPPED) > 0
    assert counts["native_flash"] > 0


def test_e_vs1_10_5_a_disagreement_only_the_scan_sees(wh340: Any) -> None:
    """E-VS1-6.5's WH-340 single-L1 claim with `ideal_vapour` removed from D4.1 and from
    `audit.stability` (the seam): default mode passes `stability`, `audit.scan` fails."""
    ref = VS1["audit_scan"]["points"]["WH-340"]
    search = phase_check_module.tpd_search

    def dropped(*args: Any, **kwargs: Any) -> SearchResult:
        return search(*args, **{**kwargs, "drop": (IDEAL_VAPOUR,)})

    evidence = replace(wh340.evidence, phase_report=_report(wh340, FEED, ("FLUID",)))
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(phase_check_module, "tpd_search", dropped)
        default = certify(evidence, claim_override=_single_l1(wh340))
        certified = certify(evidence, claim_override=_single_l1(wh340), audit=True)
    checks = _checks(certified)
    stability = _checks(default)[f"phase_admissibility.{FEED}.stability"]
    scan = checks[f"audit.scan.{FEED}"]
    rediscovery = checks[f"audit.rediscovery.{FEED}"]
    print(f"\n10.5: default stability {stability.result} {stability.value!r}; audit.stability "
          f"{checks[f'audit.stability.{FEED}'].result}; audit.scan {scan.result} {scan.value!r} "
          f"{scan.reason}; rediscovery (reported) {rediscovery.result} {rediscovery.reason}; "
          f"{_status(certified)}")  # fmt: skip
    assert stability.result == "pass"
    assert scan.result == "fail" and _rel(scan.value, _f(ref["least_tm"]), 1e-6)
    assert f"at u {_f(ref['at_u'])!r} " in scan.reason
    assert f" {ref['witness_points']} grid witnesses" in scan.reason
    assert _status(certified) == "FAILED"


def _rediscovered(change: Callable[[ClaimedState], ClaimedState]) -> Any:
    def seam(found: Mapping[str, ClaimedState | str]) -> Mapping[str, ClaimedState | str]:
        state = found[DRUM]
        assert isinstance(state, ClaimedState)
        return {**found, DRUM: change(state)}

    return seam


@pytest.mark.parametrize(
    ("name", "change", "expected"),
    [
        ("T x (1 + 1e-8)", lambda s: replace(s, temperature=s.temperature * (1 + 1e-8)), "fail"),
        ("T x (1 + 1e-10)", lambda s: replace(s, temperature=s.temperature * (1 + 1e-10)), "pass"),
        ("labels permuted", lambda s: replace(s, signature=s.signature[::-1]), "pass"),
    ],
)
def test_e_vs1_10_6_the_comparator_fails_when_it_must(
    f5: Any, name: str, change: Callable[[ClaimedState], ClaimedState], expected: str
) -> None:
    certified = certify(f5.evidence, audit=True, rediscovered_override=_rediscovered(change))
    row = _checks(certified)[f"audit.rediscovery.{DRUM}"]
    print(f"\n10.6 {name}: {row.result} {row.value!r} {row.reason}")
    assert row.result == expected


@pytest.mark.parametrize(
    ("case", "expected"),
    [
        ("ambiguous", "pass"),
        ("condensing", "unsupported"),
        ("clean", "pass"),
        ("superheat", "pass"),
    ],
)
def test_e_vs1_10_7_the_saturation_edge_at_v(f5: Any, case: str, expected: str) -> None:
    """x[`V~h`] moved by `[vs1: streams.saturation_edge]` (each below τ_E/4 in Ḣ, so default
    mode passes). Re-registered by the STAB1 review (should-fix 4; VS1-WO4-Q1 reversed): at
    −10 δH* (`ambiguous`) the condensate lies inside τ_tm at V alone (tm ≈ −4e-10), so the
    re-flash's V alone is right and the row passes; at −2500 δH* (`condensing`) it is at
    tm ≤ −10 τ_tm (L1 −1.08e-7, L2 −1.63e-7), the re-flash finds the drum's siblings and the
    row is `unsupported(saturation_ambiguous(V))`, not `fail`."""
    edge = VS1["streams"]["saturation_edge"][case]
    if case in ("ambiguous", "condensing"):
        least = min(_f(edge[f"tm_{p}_at_v_alone"]) for p in ("L1", "L2"))
        most = max(_f(edge[f"tm_{p}_at_v_alone"]) for p in ("L1", "L2"))
        assert least > -TAU_TM if case == "ambiguous" else most <= -10 * TAU_TM
    at = dict(zip(f5.evidence.variable_ids, f5.evidence.x, strict=True))
    x = _x(f5, **{"V~h": at["V~h"] + _f(edge["dh_J_per_kg"])})
    certified = certify(replace(f5.evidence, x=x), audit=True)
    checks = _checks(certified)
    row, default = checks["audit.stream_point.V"], checks["stream_point.V"]
    print(f"\n10.7 {case}: default {default.result} {default.value!r} (tau_E/4 "
          f"{TAU_E / 4!r}); audit {row.result} {row.value!r} {row.reason}")  # fmt: skip
    assert default.result == "pass"
    assert row.result == expected
    if expected == "unsupported":
        assert row.reason == "saturation_ambiguous(V)"


def test_the_saturation_class_on_the_drum_claim(f5: Any) -> None:
    """D6's classification at `stream_check` (E-VS1-10.7's class, constructed): V re-flashed with
    two condensate slots that are the drum's L1 and L2 at small amounts is
    `saturation_ambiguous(V)`; one condensate slot off its sibling's composition by 10 τ_comp,
    or T off by 1e-8 relative, fails."""
    claim = _captured(f5)[DRUM]
    assert isinstance(claim, ClaimedState)
    v, l1, l2 = (claim.slots[DRUM_SLOTS[name]] for name in ("V", "L1", "L2"))
    small = [replace(s, n=tuple(a * 1e-9 for a in s.n)) for s in (l1, l2)]
    t = claim.temperature

    def found(*slots: ClaimedSlot, temperature: float = t) -> ClaimedState:
        return ClaimedState(("FLUID",) * len(slots), temperature, claim.pressure, slots)

    ambiguous = stream_check("V", t, [v], [l1, l2], found(small[0], v, small[1]))
    total = sum(small[1].n)
    off = (small[1].n[0] + 10 * TAU_COMP * total, small[1].n[1] - 10 * TAU_COMP * total)
    moved = stream_check("V", t, [v], [l1, l2], found(v, replace(small[1], n=off)))
    warm = stream_check("V", t, [v], [l1, l2], found(v, *small, temperature=t * (1 + 1e-8)))
    print(f"\nclass: {ambiguous.result} {ambiguous.reason}; moved {moved.result}; "
          f"warm {warm.result} {warm.value!r}")  # fmt: skip
    assert ambiguous.result == "unsupported" and ambiguous.reason == "saturation_ambiguous(V)"
    assert moved.result == "fail" and warm.result == "fail"
    assert stream_check("V", t, [v], [l1, l2], found(v)).result == "pass"
