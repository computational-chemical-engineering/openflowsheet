"""ADR 0081 WO-VS1-3: stream points from their claim source (D5).

On F5 (the X08 decanter through `run_v2_compiled`, `test_vs1_certify_claim.py`'s fixture): each
flowing connection's source (`Certified.stream_sources`), the routed outlets' derived states
inherited from the drum claim with no re-flash, the parent rule, the rows and their reasons.
Exit tests E-VS1-1.4 (quoted), 1.5, 1.6, E-VS1-3, E-VS1-7.1 to 7.3, E-VS1-12.1 to 12.6
(E-VS1-2.3 is `tests/f6/test_x08_r7_saturated_point.py`'s `TABLE`, E-VS1-2.4
`tests/x08/test_decanter.py`'s A22 and A23, E-VS1-7.4 `tests/f6/test_fb04_verified.py`'s
E-F6-22); reference values `[vs1: …]` from `docs/derivations/scripts/vs1_reference.json`.
"""

from __future__ import annotations

import sys
from collections import Counter
from collections.abc import Iterator, Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
for _path in (ROOT / "tests" / "f5", ROOT / "tests" / "f6"):
    sys.path.insert(0, str(_path))

import test_std_decanter as td  # noqa: E402
from test_vs1_certify_claim import (  # noqa: E402
    DRUM,
    DRUM_SLOTS,
    FEED,
    TAU_E,
    _captured,
    _checks,
    _metastable_drum,
    _override,
    _report,
    _status,
)

from openflowsheet.material.model import ClaimedState  # noqa: E402
from openflowsheet.methods.cubic_pr import CubicPR  # noqa: E402
from openflowsheet.verify import v2_certificate  # noqa: E402
from openflowsheet.verify.stream_point import (  # noqa: E402
    StreamPointInput,
    StreamSource,
    source_check,
    stream_point_checks,
)
from openflowsheet.verify.tpd_search import TAU_COMP, ClaimedPhase, tpd_search  # noqa: E402
from openflowsheet.verify.v2_certificate import certify  # noqa: E402

OUTLETS: Final = ("V", "L", "H")
#: The parent's (bad82fdd, re-flash) `StreamPoint` renderings at F5, measured at aa89eb5b (whose
#: stream path is the parent's): the feed's two liquids, one phase at each outlet.
PARENT_RENDERING: Final = {
    "I": ("FLUID", "FLUID.2"),
    "V": ("FLUID",),
    "L": ("FLUID",),
    "H": ("FLUID",),
}
#: E-VS1-7: 100 τ_E / ṁ_V and 0.01 τ_E / ṁ_V (J/kg).
DH_FAIL: Final = 2.4059125115235207
DH_PASS: Final = 0.0002405912511523521


@pytest.fixture(scope="module")
def f5() -> Iterator[Any]:
    """F5 cold: the decanter case through the route (the patch stays for `fresh_compile`)."""
    with pytest.MonkeyPatch.context() as patch:
        td.decanter_route.__wrapped__(patch)
        yield td._run(td.decanter_revision())


def _x(run: Any, **changes: float) -> tuple[float, ...]:
    at = dict(zip(run.evidence.variable_ids, run.evidence.x, strict=True))
    for variable, value in changes.items():
        at[variable] = value
    return tuple(at[v] for v in run.evidence.variable_ids)


def _at(run: Any) -> dict[str, float]:
    return dict(zip(run.evidence.variable_ids, run.evidence.x, strict=True))


def _sources(run: Any) -> tuple[dict[str, StreamPointInput], Mapping[str, StreamSource]]:
    """The stream inputs and sources `certify` hands the stream check on `run` (identity)."""
    found: dict[str, Any] = {}
    original = v2_certificate.stream_point_checks

    def spy(model: Any, streams: Any, sources: Any) -> Any:
        found["streams"] = {s.connection: s for s in streams}
        found["sources"] = sources
        return original(model, streams, sources)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(v2_certificate, "stream_point_checks", spy)
        certify(run.evidence)
    return found["streams"], found["sources"]


# -- E-VS1-1.4, 1.5, 1.6: F5 cold, default mode ---------------------------------------------------


def test_e_vs1_1_5_stream_sources(f5: Any) -> None:
    print(f"\n1.5: {f5.certified.stream_sources}")
    assert f5.certified.stream_sources == (
        ("I", "point"),
        ("V", "routed"),
        ("L", "routed"),
        ("H", "routed"),
    )
    assert _status(f5.certified) == "VERIFIED"


def test_e_vs1_1_6_derived_states_are_the_claims(f5: Any) -> None:
    claims = _captured(f5)
    drum, feed = claims[DRUM], claims[FEED]
    assert isinstance(drum, ClaimedState) and isinstance(feed, ClaimedState)
    points = {p.connection: p for p in f5.certified.stream_points}
    for connection in OUTLETS:
        point = points[connection]
        print(f"\n1.6 {connection}: {point}")
        assert point.temperature.hex() == drum.temperature.hex()
        assert len(point.signature) == 1
        assert point.signature == PARENT_RENDERING[connection]
    assert points["I"].temperature.hex() == feed.temperature.hex()
    assert points["I"].signature == PARENT_RENDERING["I"]


def test_e_vs1_1_4_pr_evaluations_and_no_stream_reflash(f5: Any) -> None:
    """E-VS1-1.4: PR `evaluate` calls under `certify` quoted against 1 500 (parent 6 741, WO-VS1-2
    5 743 with the stream re-flash); the re-flash (`stream_point_checks`' own points) opens no
    point at F5."""
    counts: Counter[str] = Counter()
    evaluate = CubicPR.evaluate

    def pr(self: Any, *args: Any, **kwargs: Any) -> Any:
        counts["pr_evaluate"] += 1
        return evaluate(self, *args, **kwargs)

    opened: list[str] = []
    original = v2_certificate.stream_point_checks

    def spy(model: Any, streams: Any, sources: Any) -> Any:
        before = set(model._points)  # noqa: SLF001 - the check registers its points there
        found = original(model, streams, sources)
        opened.extend(set(model._points) - before)  # noqa: SLF001
        return found

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(CubicPR, "evaluate", pr)
        patch.setattr(v2_certificate, "stream_point_checks", spy)
        certified = certify(f5.evidence)
    print(f"\n1.4: PR evaluate under certify {counts['pr_evaluate']} (bound 1 500)")
    assert _status(certified) == "VERIFIED"
    assert opened == []
    assert 0 < counts["pr_evaluate"] <= 1500


# -- E-VS1-3: the Corollary at F5 (test-only) -----------------------------------------------------


def _drum_phases(run: Any) -> tuple[ClaimedState, list[ClaimedPhase]]:
    claim = _captured(run)[DRUM]
    assert isinstance(claim, ClaimedState)
    phases = [
        ClaimedPhase(rendering, slot.model, slot.root if slot.root is not None else 0, slot.n)
        for rendering, slot in zip(claim.signature, claim.slots, strict=True)
    ]
    return claim, phases


def test_e_vs1_3_the_corollary_at_f5(f5: Any) -> None:
    claim, phases = _drum_phases(f5)
    face = f5.evidence.fresh_material()[1].face
    fractions = [np.asarray(p.x) / sum(p.x) for p in phases]
    sibling_ends = 0
    for outlet, slot in (("V", DRUM_SLOTS["V"]), ("L", DRUM_SLOTS["L1"]), ("H", DRUM_SLOTS["L2"])):
        found = tpd_search(face, claim.temperature, claim.pressure, [phases[slot]], 0)
        others = [e for e in found.ends if e.end != "trivial" and e.end != "refused"]
        least = min((e.tm for e in others), default=None)
        siblings = [
            e
            for e in others
            if abs(e.tm) <= 1e-12
            and any(
                float(np.max(np.abs(np.asarray(e.w) / sum(e.w) - x))) <= TAU_COMP
                for k, x in enumerate(fractions)
                if k != slot
            )
        ]
        sibling_ends += len(siblings)
        print(f"\n3.1 {outlet}: {found.result}, least non-trivial tm* {least!r}, "
              f"sibling ends {[e.job for e in siblings]}")  # fmt: skip
        assert found.result == "pass"
        assert least is None or least >= -1e-12
    assert sibling_ends >= 1
    whole = tpd_search(face, claim.temperature, claim.pressure, phases, 0)
    as_is = [e for e in whole.ends if e.job.startswith("as_is[")]
    print(f"3.3: {[(e.job, e.end) for e in as_is]}")
    assert len(as_is) == 3 and all(e.end == "trivial" for e in as_is)


# -- E-VS1-7: a stream with the wrong ĥ -----------------------------------------------------------


def test_e_vs1_7_1_a_moved_h_fails_the_stream_row(f5: Any) -> None:
    x = _x(f5, **{"V~h": _at(f5)["V~h"] + DH_FAIL})
    certified = certify(replace(f5.evidence, x=x))
    checks = _checks(certified)
    row = checks["stream_point.V"]
    print(f"\n7.1: {row.result} {row.value!r} {row.reason}; dec_h_vapor "
          f"{checks['residual.decanter.dec_h_vapor'].result}")  # fmt: skip
    assert row.result == "fail" and row.reason == "stream_point_inconsistent(V, h)"
    assert row.value is not None and 99 * TAU_E <= abs(row.value) <= 101 * TAU_E
    assert checks["residual.decanter.dec_h_vapor"].result == "fail"
    assert _status(certified) == "FAILED"


def test_e_vs1_7_2_a_small_h_move_passes(f5: Any) -> None:
    x = _x(f5, **{"V~h": _at(f5)["V~h"] + DH_PASS})
    row = _checks(certify(replace(f5.evidence, x=x)))["stream_point.V"]
    print(f"\n7.2: {row.result} {row.value!r}")
    assert row.result == "pass"


def test_e_vs1_7_3_the_parent_reflash_passes_the_moved_h(f5: Any) -> None:
    """The registered change: the parent's check (D5 (c), the re-flash) at 7.1's state finds a
    state at the shifted ĥ and passes."""
    streams, _ = _sources(f5)
    moved = replace(streams["V"], h=streams["V"].h + DH_FAIL)
    model = f5.evidence.fresh_material()[0]
    (check,), (point,) = stream_point_checks(model, [moved])
    print(f"\n7.3: parent re-flash {check.result}, T {point.temperature!r} {point.signature}")
    assert check.result == "pass"


# -- E-VS1-12: routed sources ---------------------------------------------------------------------


def test_e_vs1_12_1_swapped_ports(f5: Any) -> None:
    at = _at(f5)
    swap = {}
    for suffix in ("@mixed~n[W]", "@mixed~n[H]", "~h"):
        swap[f"L{suffix}"], swap[f"H{suffix}"] = at[f"H{suffix}"], at[f"L{suffix}"]
    certified = certify(replace(f5.evidence, x=_x(f5, **swap)))
    checks = _checks(certified)
    for connection in ("L", "H"):
        row = checks[f"stream_point.{connection}"]
        print(f"\n12.1 {connection}: {row.result} {row.value!r} {row.reason}")
        assert row.result == "fail"
        assert row.reason == f"stream_point_inconsistent({connection}, n)"
    assert _status(certified) == "FAILED"


def test_e_vs1_12_2_missing_phase(f5: Any) -> None:
    def without_l2(claim: ClaimedState) -> ClaimedState:
        slots = tuple(s for k, s in enumerate(claim.slots) if k != DRUM_SLOTS["L2"])
        return replace(claim, signature=("FLUID", "FLUID.2"), slots=slots)

    evidence = replace(f5.evidence, phase_report=_report(f5, DRUM, ("FLUID", "FLUID.2")))
    certified = certify(evidence, claim_override=_override(DRUM, without_l2))
    checks = _checks(certified)
    balance = checks[f"phase_admissibility.{DRUM}.balance"]
    row = checks["stream_point.H"]
    print(f"\n12.2: balance {balance.result} {balance.value!r}; H {row.result} {row.reason}")
    assert balance.result == "fail"
    assert row.result == "unsupported"
    assert row.reason == f"stream_point_unsourced(H, {DRUM})"
    assert _status(certified) == "FAILED"


def test_e_vs1_12_3_unverified_parent(f5: Any) -> None:
    """Under E-VS1-6.1 (a)'s claim (the metastable LL drum: stability fails) every source-(a)/(b)
    stream of the drum is unsourced; none passes."""
    claim = _metastable_drum(f5)
    evidence = replace(f5.evidence, phase_report=_report(f5, DRUM, claim.signature))
    certified = certify(evidence, claim_override=_override(DRUM, lambda _: claim))
    checks = _checks(certified)
    assert checks[f"phase_admissibility.{DRUM}.stability"].result == "fail"
    for connection in OUTLETS:
        row = checks[f"stream_point.{connection}"]
        print(f"\n12.3 {connection}: {row.result} {row.reason}")
        assert row.result == "unsupported"
        assert row.reason == f"stream_point_unsourced({connection}, {DRUM})"
    assert _status(certified) == "FAILED"


def test_e_vs1_12_4_the_enthalpy_row_is_extensive(f5: Any) -> None:
    """Row level, on the drum claim's V phase: amounts and ṁ scaled by λ = 1e-9 with ĥ off by
    0.5 τ_E / (λ ṁ_V) pass (value 0.5 τ_E); the same Δĥ at λ = 1 fails."""
    streams, sources = _sources(f5)
    stream, source = streams["V"], sources["V"]
    assert source.kind == "routed" and source.tolerance == pytest.approx(TAU_E, rel=1e-12)
    dh = 0.5 * TAU_E / (1e-9 * source.mass_flow)
    for scale, expected in ((1e-9, "pass"), (1.0, "fail")):
        members = tuple(replace(m, n=tuple(scale * a for a in m.n)) for m in source.members)
        scaled = replace(source, members=members, mass_flow=scale * source.mass_flow)
        moved = replace(stream, n=tuple(scale * a for a in stream.n), h=stream.h + dh)
        check, _ = source_check(moved, scaled)
        print(f"\n12.4 λ = {scale:g}: {check.result} {check.value!r} {check.reason}")
        assert check.result == expected
        if expected == "pass":
            assert check.value is not None and abs(check.value - 0.5 * TAU_E) <= 1e-3 * TAU_E
        else:
            assert check.reason == "stream_point_inconsistent(V, h)"


@pytest.mark.parametrize("variable", ["L~P", "V~P"])
def test_e_vs1_12_5_pressure_mismatch(f5: Any, variable: str) -> None:
    """A connection whose P is not its source point's falls to (c), recorded in `stream_sources`;
    the routed pressure residual fails. At F5 `V~P` is the drum point's own P input, so moving it
    moves the source's P with it: V stays routed and L and H fall to (c) (DECISION VS1-WO3-4)."""
    certified = certify(replace(f5.evidence, x=_x(f5, **{variable: _at(f5)[variable] + 1000.0})))
    sources = dict(certified.stream_sources)
    checks = _checks(certified)
    pressure = {"L~P": "dec_p_light", "V~P": "dec_p_vapor"}[variable]
    print(f"\n12.5 {variable}: {certified.stream_sources}, {pressure} "
          f"{checks[f'residual.decanter.{pressure}'].value!r}")  # fmt: skip
    if variable == "L~P":
        assert sources == {"I": "point", "V": "routed", "L": "rediscovered", "H": "routed"}
    else:
        assert sources == {"I": "point", "V": "routed", "L": "rediscovered", "H": "rediscovered"}
    assert checks[f"residual.decanter.{pressure}"].result == "fail"
    assert _status(certified) == "FAILED"


def test_e_vs1_12_6_a_multi_slot_port(f5: Any) -> None:
    """Row level: a port {L1, L2} of the drum claim with the connection's amounts and ṁĥ their
    sums passes; with L2's amounts left out of the connection, the amounts row fails."""
    streams, sources = _sources(f5)
    l1, l2 = sources["L"], sources["H"]
    members = (*l1.members, *l2.members)
    assert [m.index for m in members] == [DRUM_SLOTS["L1"], DRUM_SLOTS["L2"]]
    n = tuple(a + b for a, b in zip(l1.members[0].n, l2.members[0].n, strict=True))
    masses = (0.018015268, 0.08617536)  # F5's W, H (`StreamSlots.molar_masses`)
    mass_flow = sum(m * a for m, a in zip(masses, n, strict=True))
    flow = sum(sum(m.n) * m.h for m in members)
    port = replace(l1, members=members, mass_flow=mass_flow)
    stream = replace(streams["L"], n=n, h=flow / mass_flow)
    check, derived = source_check(stream, port)
    print(f"\n12.6: {check.result} {check.value!r}; {derived}")
    assert check.result == "pass"
    assert derived is not None and derived.signature == ("FLUID", "FLUID.2")
    short = replace(stream, n=l1.members[0].n)
    check, _ = source_check(short, port)
    print(f"12.6 without L2: {check.result} {check.value!r} {check.reason}")
    assert check.result == "fail" and check.reason == "stream_point_inconsistent(L, n)"
