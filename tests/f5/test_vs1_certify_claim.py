"""ADR 0081 WO-VS1-2: `certify` checks the claimed state, no rediscovery at the points.

On F5 (the X08 decanter, `tests/f6/test_std_decanter.py`'s case through `run_v2_compiled`), on
FB-04 and on a test-only one-point v2 case on F5's method (a feed of (0.1, 99.9) mol/s W/H into
one TP point, E-VS1-6.5): D1's capture, D1.1's binding (the claim-override seam), D2's opening at
the claim (no flash, no bracketed search, no fixed-set solve at x's bits), D3's recomposition at
the phase models and check (5) on the claim. Exit tests E-VS1-1.1, 1.2 (points), 1.7, 1.9,
E-VS1-4, E-VS1-5, E-VS1-6.1, the status parts of 6.5 and 6.8, E-VS1-9.1 to 9.3,
E-VS1-11.1 to 11.4 and 11.5's spec half (E-VS1-2.1 is
`tests/f6/test_fb04_verified.py`'s); reference values `[vs1: …]` from
`docs/derivations/scripts/vs1_reference.json`. The parent's (id, result) lists are
`tests/f5/data/vs1_parent_certificates.json` (a regression fixture of bad82fdd).
"""

from __future__ import annotations

import json
import math
import sys
from collections import Counter
from collections.abc import Callable, Iterator, Mapping
from dataclasses import replace
from decimal import Decimal, localcontext
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
for _path in (ROOT / "scripts", ROOT / "tests" / "f6", ROOT / "tests" / "f4"):
    sys.path.insert(0, str(_path))

import test_std_decanter as td  # noqa: E402
from test_fb04_verified import _OneUlp  # noqa: E402

import openflowsheet.verify.phase_check as phase_check_module  # noqa: E402
from openflowsheet.application import v2_compiled_run  # noqa: E402
from openflowsheet.material import model as material  # noqa: E402
from openflowsheet.material.model import ClaimedSlot, ClaimedState, MaterialModel  # noqa: E402
from openflowsheet.methods.cubic_pr import CubicPR  # noqa: E402
from openflowsheet.methods.native import NativeProvider  # noqa: E402
from openflowsheet.phase import multiphase  # noqa: E402
from openflowsheet.phase.flash import native_target  # noqa: E402
from openflowsheet.phase.labels import label  # noqa: E402
from openflowsheet.phase.multiphase import Slot, solve_set  # noqa: E402
from openflowsheet.phase.types import FlashBasis  # noqa: E402
from openflowsheet.verify import v2_certificate  # noqa: E402
from openflowsheet.verify.phase_check import LOCAL_LIMITATION  # noqa: E402
from openflowsheet.verify.phase_report import PhaseReport  # noqa: E402
from openflowsheet.verify.tpd_search import IDEAL_VAPOUR, SearchResult, tpd_search  # noqa: E402
from openflowsheet.verify.v2_certificate import certify  # noqa: E402

SCRIPTS: Final = ROOT / "docs" / "derivations" / "scripts"
VS1: Final = json.loads((SCRIPTS / "vs1_reference.json").read_text("utf-8"))["values"]
STAB1: Final = json.loads((SCRIPTS / "stab1_reference.json").read_text("utf-8"))["values"]
PARENT: Final = json.loads((ROOT / "tests/f5/data/vs1_parent_certificates.json").read_text())
#: `phase/flash.py` (the package exports a function of the same name).
FLASH_MODULE: Final = sys.modules[native_target.__module__]
DRUM: Final = "decanter#drum"
FEED: Final = "feed#feed"
ROWS: Final = ("signature", "amounts", "balance", "equilibrium", "spec", "stability")
TAU_E: Final = float(VS1["constants"]["tau_E_W"])
#: The drum's slots by the reference's phase names (Q4.R3 order, ascending x_W).
DRUM_SLOTS: Final = {"L1": 0, "V": 1, "L2": 2}


def _f(value: Any) -> float:
    return float(value)


def _rel(found: float | None, expected: float, band: float) -> bool:
    return found is not None and abs(found - expected) <= band * abs(expected)


# -- the runs ------------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def f5() -> Iterator[Any]:
    """F5 cold: the decanter case through the route (the patch stays for `fresh_compile`)."""
    with pytest.MonkeyPatch.context() as patch:
        td.decanter_route.__wrapped__(patch)
        yield td._run(td.decanter_revision())


def _one_point(t: float) -> dict[str, Any]:
    """E-VS1-6.5's test-only case: a feed of (0.1, 99.9) mol/s W/H at (t, 101 325 Pa) into one
    TP point (`feed#feed`), its outlet to a sink."""
    feed = td._instance(
        "feed",
        "std.feed",
        {
            "t_spec": td._quantity("temperature", "K", t, td.TEMPERATURE),
            "p_spec": td._quantity("pressure", "Pa", 101325.0, td.PRESSURE),
        },
    )
    sink = {**td._instance("snk", "std.sink", {}), "semantic_role": "product_sink"}
    amounts = [
        td._fixed(f"n_I_{c}", f"I@{td.SUBSTREAM}~n[{c}]", "molar_flow", "mol/s", a)
        for c, a in (("W", 0.1), ("H", 99.9))
    ]
    document = td.revision(
        [feed, sink], [td._connection("I", ("feed", "outlet"), ("snk", "inlet"))], amounts
    )
    document["component_set"]["components"] = [
        {"id": c, "record": td.PR_RECORDS[c]} for c in td.PR_COMPONENTS
    ]
    for definition in document["materials"]["definitions"]:
        for substream in definition["substreams"]:
            substream["components"] = list(td.PR_COMPONENTS)
    return document


@pytest.fixture(scope="module")
def wh() -> Iterator[dict[float, Any]]:
    """The one-point case at 338 K and 340 K."""
    with pytest.MonkeyPatch.context() as patch:
        td.decanter_route.__wrapped__(patch)
        yield {t: td._run(_one_point(t)) for t in (338.0, 340.0)}


# -- helpers -------------------------------------------------------------------------------------


def _checks(certified: Any) -> dict[str, Any]:
    return {c.id: c for c in certified.certificate.checks}


def _status(certified: Any) -> str:
    return str(certified.certificate.verification_status)


def _captured(run: Any) -> dict[str, ClaimedState | str]:
    """The claims `certify` captures on `run` (the seam, identity)."""
    found: dict[str, ClaimedState | str] = {}

    def keep(claims: Mapping[str, ClaimedState | str]) -> Mapping[str, ClaimedState | str]:
        found.update(claims)
        return claims

    certify(run.evidence, claim_override=keep)
    return found


def _override(point: str, change: Callable[[ClaimedState], ClaimedState]) -> Any:
    def seam(claims: Mapping[str, ClaimedState | str]) -> Mapping[str, ClaimedState | str]:
        claim = claims[point]
        assert isinstance(claim, ClaimedState)
        return {**claims, point: change(claim)}

    return seam


def _slots(claim: ClaimedState, at: int, **changes: Any) -> ClaimedState:
    slots = list(claim.slots)
    slots[at] = replace(slots[at], **changes)
    return replace(claim, slots=tuple(slots))


def _face(run: Any) -> Any:
    return run.evidence.fresh_material()[1].face


def _root(face: Any, t: float, p: float, n: tuple[float, ...], which: str) -> int:
    x = np.array([n]) / sum(n)
    present = np.flatnonzero(face.evaluate("FLUID", np.array([t]), np.array([p]), x).present[:, 0])
    return int(present[0] if which == "liquid" else present[-1])


def _report(run: Any, point: str, labels: tuple[str, ...]) -> PhaseReport:
    report = run.evidence.phase_report
    assert report is not None
    return PhaseReport(
        tuple(
            replace(p, signature="+".join(labels), labels=labels) if p.point_id == point else p
            for p in report.points
        )
    )


@pytest.fixture
def searches(monkeypatch: pytest.MonkeyPatch) -> list[SearchResult]:
    """Every D4.1 search `phase_check` runs, recorded (the minimiser untouched)."""
    found: list[SearchResult] = []

    def recorded(*args: Any, **kwargs: Any) -> SearchResult:
        result = tpd_search(*args, **kwargs)
        found.append(result)
        return result

    monkeypatch.setattr(phase_check_module, "tpd_search", recorded)
    return found


# -- E-VS1-1: F5 cold, default mode --------------------------------------------------------------


def test_e_vs1_1_1_f5_verified_and_every_id_result_as_the_parent(f5: Any) -> None:
    certificate = f5.certificate
    print(f"\n1.1: {certificate.verification_status}, recomposed floats "
          f"{f5.certified.recomposed_floats}")  # fmt: skip
    assert certificate.verification_status == "VERIFIED" == PARENT["F5"]["status"]
    # VR's rows (main, merged on wp/STAB1 at the close-out; ADR 0065 Amendment VR, ADR 0064
    # Amendment VR D7; DECISION LINE07-PERF-M-repin) postdate the parent: judged apart
    checks = [[c.id, c.result] for c in certificate.checks]
    assert [c for c in checks if not _vr(c[0])] == PARENT["F5"]["checks"]
    assert [c for c in checks if _vr(c[0])] == [
        ["specification.n_I_W", "pass"],
        ["specification.n_I_H", "pass"],
        ["specification.q_decanter", "pass"],
        ["phase_admissibility.phase_report", "pass"],
    ]


def _vr(check_id: str) -> bool:
    return check_id.startswith("specification.") or check_id == "phase_admissibility.phase_report"


def test_e_vs1_1_2_and_11_4_no_rediscovery_at_the_points(f5: Any) -> None:
    """E-VS1-1.2 at the points (the stream points' re-flash is WO-VS1-3's, counted apart), the
    PR face's `evaluate` calls quoted against 1 500 (E-VS1-1.4), and E-VS1-11.4: one state, each
    claimed slot evaluated on a fresh face at the claim."""
    claims = _captured(f5)
    counts: Counter[str] = Counter()
    streaming = [False]
    roots: list[tuple[str, float, tuple[float, ...], int]] = []
    solver = f5.evidence.solver_model
    with pytest.MonkeyPatch.context() as patch:

        def counted(module: Any, name: str) -> None:
            original = getattr(module, name)

            def wrapped(*args: Any, **kwargs: Any) -> Any:
                counts[f"{name}{':streams' if streaming[0] else ''}"] += 1
                return original(*args, **kwargs)

            patch.setattr(module, name, wrapped)

        for name in ("_bracketed", "_spec_bracket", "_tp"):
            counted(multiphase, name)
        for name in ("native_flash", "solve_set"):
            counted(material, name)
        evaluate, streams = CubicPR.evaluate, v2_certificate.stream_point_checks
        root, face = NativeProvider.evaluate_root, MaterialModel._evaluate_face

        def pr(self: Any, *args: Any, **kwargs: Any) -> Any:
            counts["pr_evaluate:streams" if streaming[0] else "pr_evaluate"] += 1
            return evaluate(self, *args, **kwargs)

        def in_streams(*args: Any, **kwargs: Any) -> Any:
            streaming[0] = True
            try:
                return streams(*args, **kwargs)
            finally:
                streaming[0] = False

        def at_root(self: Any, model: str, t: float, p: float, n: Any, *rest: Any) -> Any:
            if not streaming[0]:
                roots.append((model, t, tuple(n), rest[-1]))
            return root(self, model, t, p, n, *rest)

        def fresh_face(self: Any, point: Any, inputs: Any) -> Any:
            if self is not solver and not streaming[0]:
                counts[f"fresh_face:{point.point_id}"] += 1
            return face(self, point, inputs)

        patch.setattr(CubicPR, "evaluate", pr)
        patch.setattr(v2_certificate, "stream_point_checks", in_streams)
        patch.setattr(NativeProvider, "evaluate_root", at_root)
        patch.setattr(MaterialModel, "_evaluate_face", fresh_face)
        certified = certify(f5.evidence)
    print(f"\n1.2: {dict(counts)}")
    assert _status(certified) == "VERIFIED"
    for name in ("_bracketed", "_spec_bracket", "_tp", "native_flash", "solve_set"):
        assert counts[name] == 0, name
    assert 0 < counts["pr_evaluate"] <= 1500
    for point, claim in claims.items():
        assert isinstance(claim, ClaimedState)
        assert counts[f"fresh_face:{point}"] >= 1
        for slot in claim.slots:
            assert (slot.model, claim.temperature, slot.n, slot.root) in roots


def test_e_vs1_1_7_drum_stability_passes_local(f5: Any) -> None:
    check = _checks(f5.certified)[f"phase_admissibility.{DRUM}.stability"]
    assert check.result == "pass"
    assert check.reason == LOCAL_LIMITATION


def test_e_vs1_1_9_drum_claim_t_at_t3(f5: Any) -> None:
    claim = _captured(f5)[DRUM]
    assert isinstance(claim, ClaimedState)
    t3 = Decimal(VS1["drum"]["T3"])
    with localcontext() as context:
        context.prec = 50
        relative = float((Decimal(claim.temperature) - t3) / t3)
    print(f"\n1.9: T {claim.temperature!r}, relative {relative:.3e}")
    assert abs(relative) <= 1e-12
    assert claim.signature == ("FLUID", "FLUID.2", "FLUID.3")


# -- E-VS1-4, E-VS1-5: wrong claims at the drum ----------------------------------------------------


@pytest.mark.parametrize("delta", [1e-4, -1e-4], ids=["+1e-4", "-1e-4"])
def test_e_vs1_4_wrong_claimed_t_at_the_drum(f5: Any, delta: float) -> None:
    seam = _override(DRUM, lambda c: replace(c, temperature=c.temperature + delta))
    certified = certify(f5.evidence, claim_override=seam)
    rows = {r: _checks(certified)[f"phase_admissibility.{DRUM}.{r}"] for r in ROWS}
    plain = _checks(f5.certified)
    wrong = VS1["drum"]["wrong_T"]["1e-4" if delta > 0 else "-1e-4"]
    first = _f(wrong["equilibrium_row_by_first_phase"]["L1"])  # FLUID is L1 (x_W 0.0019)
    print(f"\n4 ({delta:+g}): equilibrium {rows['equilibrium'].value!r} (ref {first!r}), "
          f"spec {rows['spec'].value!r}")  # fmt: skip
    assert rows["equilibrium"].result == "fail" and rows["equilibrium"].value is not None
    assert _rel(abs(rows["equilibrium"].value), first, 0.01)
    assert rows["spec"].result == "fail" and rows["spec"].value is not None
    # the reference states the row's magnitude; the sign is the row's (target − Σ n h)
    assert _rel(abs(rows["spec"].value), _f(wrong["spec_row_W"]), 0.01)
    assert _rel(abs(rows["spec"].value), 1.366180, 0.01)
    for row in ("balance", "amounts"):
        before = plain[f"phase_admissibility.{DRUM}.{row}"]
        assert rows[row].result == "pass"
        assert rows[row].value is not None and before.value is not None
        assert math.copysign(1.0, rows[row].value) == math.copysign(1.0, before.value)
        assert rows[row].value.hex() == before.value.hex()
    assert _status(certified) == "FAILED"


def test_e_vs1_5_wrong_lever_at_the_drum(f5: Any) -> None:
    lever = VS1["drum"]["wrong_lever"]
    epsilon = _f(lever["epsilon_mol_per_s"])

    def moved(claim: ClaimedState) -> ClaimedState:
        slots = list(claim.slots)
        for name, at in DRUM_SLOTS.items():
            n = slots[at].n
            total = sum(n)
            v = _f(lever["v_by_phase"][name])
            slots[at] = replace(slots[at], n=tuple(a + epsilon * v * a / total for a in n))
        return replace(claim, slots=tuple(slots))

    certified = certify(f5.evidence, claim_override=_override(DRUM, moved))
    rows = {r: _checks(certified)[f"phase_admissibility.{DRUM}.{r}"] for r in ROWS}
    print(f"\n5: spec {rows['spec'].value!r}, balance {rows['balance'].value!r}")
    assert rows["spec"].result == "fail" and rows["spec"].value is not None
    assert _rel(abs(rows["spec"].value), _f(lever["spec_row_W"]), 0.01)
    assert _rel(abs(rows["spec"].value), 3.513054, 0.01)
    for row in ("balance", "equilibrium", "amounts"):
        assert rows[row].result == "pass", row
    assert _status(certified) == "FAILED"


# -- E-VS1-6.1: the drum claimed as superheated L1 + L2 --------------------------------------------


def _metastable_drum(run: Any) -> ClaimedState:
    """`[vs1: metastable.drum_LL]` solved on the method at {FLUID, FLUID.2}, both on the
    liquid root, at the drum's own inputs (x's amounts and ĥ, PH)."""
    ref = VS1["metastable"]["drum_LL"]
    model, provider = run.evidence.fresh_material()
    face = provider.face
    spec, variables = run.evidence.points[DRUM]
    at = dict(zip(run.evidence.variable_ids, run.evidence.x, strict=True))
    values = tuple(at[v] for v in variables)
    n, h, p = values[:2], values[2], values[3]
    masses = run.evidence.solver_model._points[DRUM].masses
    target, _ = native_target(provider, "h", dict(spec)["h"], h, n, FlashBasis(masses))
    t_m = _f(ref["T_m"])
    with localcontext() as context:
        context.prec = 60
        x_l1 = (float(Decimal(ref["xW_L1"])), float(1 - Decimal(ref["xW_L1"])))
        x_l2 = (float(1 - Decimal(ref["xH_L2"])), float(Decimal(ref["xH_L2"])))
    starts = []
    for k, (amount, x) in enumerate(((ref["n_L1"], x_l1), (ref["n_L2"], x_l2))):
        slot_n = (_f(amount) * x[0], _f(amount) * x[1])
        starts.append(Slot(label("FLUID" if k == 0 else "FLUID.2"), "FLUID",
                           _root(face, t_m, p, slot_n, "liquid"), slot_n))  # fmt: skip
    solved, t, _, _, removed = solve_set(face, starts, np.asarray(n), p, t_m, "PH", target)
    assert not removed and abs(t - t_m) <= 1e-5, (t, t_m)
    ordered = sorted(solved, key=lambda s: s.n[0] / sum(s.n))
    return ClaimedState(
        ("FLUID", "FLUID.2"),
        t,
        p,
        tuple(ClaimedSlot("FLUID", s.root, tuple(float(a) for a in s.n)) for s in ordered),
    )


def _ll_certified(f5: Any, **seams: Any) -> tuple[Any, list[SearchResult]]:
    claim = _metastable_drum(f5)
    found: list[SearchResult] = []

    def seamed(*args: Any, **kwargs: Any) -> SearchResult:
        result = tpd_search(*args, **{**kwargs, **seams})
        found.append(result)
        return result

    evidence = replace(f5.evidence, phase_report=_report(f5, DRUM, claim.signature))
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(phase_check_module, "tpd_search", seamed)
        certified = certify(evidence, claim_override=_override(DRUM, lambda _: claim))
    return certified, found


def test_e_vs1_6_1_metastable_ll_drum(f5: Any) -> None:
    ref = VS1["metastable"]["drum_LL"]
    certified, found = _ll_certified(f5)
    rows = {r: _checks(certified)[f"phase_admissibility.{DRUM}.{r}"] for r in ROWS}
    drum = found[-1]  # the drum's search runs after the feed point's
    assert drum.witness is not None
    w_w = float(drum.witness.w[0] / sum(drum.witness.w))
    print(f"\n6.1 (a): stability {rows['stability'].value!r}, witness {drum.witness.job} w_W "
          f"{w_w!r}; jobs {drum.jobs}")  # fmt: skip
    for row in ("equilibrium", "balance", "amounts", "spec"):
        assert rows[row].result == "pass", (row, rows[row])
    assert rows["stability"].result == "fail"
    assert _rel(rows["stability"].value, _f(ref["witness_tm_star"]), 1e-3)
    assert abs(w_w - _f(ref["witness_w_W"])) <= 1e-3
    assert _status(certified) == "FAILED"
    as_is = tuple(j for j in drum.jobs if j.startswith("as_is["))
    assert len(as_is) == 2
    # (b) the generator jobs alone
    certified, _ = _ll_certified(f5, drop=as_is)
    row = _checks(certified)[f"phase_admissibility.{DRUM}.stability"]
    print(f"6.1 (b): {row.result} {row.value!r}")
    assert row.result == "fail" and row.value is not None and -2.6081 <= row.value <= -2.6018
    # (c) the as-is jobs alone (today's local test)
    certified, _ = _ll_certified(f5, drop=tuple(j for j in drum.jobs if j not in as_is))
    row = _checks(certified)[f"phase_admissibility.{DRUM}.stability"]
    print(f"6.1 (c): {row.result} {row.value!r}")
    assert row.result == "fail"


# -- E-VS1-6.5, 6.8 (status), E-VS1-11.2: the one-point case ---------------------------------------


def _single_l1(run: Any, t: float | None = None) -> Any:
    """The feed point claimed as one liquid at x's amounts (on the liquid root at x's T);
    `t` rewrites the claim's T."""
    face = _face(run)

    def single(claim: ClaimedState) -> ClaimedState:
        n = tuple(_f(a) for a in claim.slots[0].n) if len(claim.slots) == 1 else None
        amounts = n or tuple(sum(s.n[i] for s in claim.slots) for i in range(2))
        root = _root(face, claim.temperature, claim.pressure, amounts, "liquid")
        return ClaimedState(
            ("FLUID",),
            claim.temperature if t is None else t,
            claim.pressure,
            (ClaimedSlot("FLUID", root, amounts),),
        )

    return _override(FEED, single)


def _wh_certify(run: Any, t: float | None = None, **seams: Any) -> tuple[Any, list[SearchResult]]:
    found: list[SearchResult] = []

    def seamed(*args: Any, **kwargs: Any) -> SearchResult:
        result = tpd_search(*args, **{**kwargs, **seams})
        found.append(result)
        return result

    evidence = replace(run.evidence, phase_report=_report(run, FEED, ("FLUID",)))
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(phase_check_module, "tpd_search", seamed)
        certified = certify(evidence, claim_override=_single_l1(run, t))
    return certified, found


def test_e_vs1_6_5_status_wh340_single_l1_fails(wh: dict[float, Any]) -> None:
    ref = VS1["wh340"]
    certified, found = _wh_certify(wh[340.0])
    row = _checks(certified)[f"phase_admissibility.{FEED}.stability"]
    (search,) = found
    assert search.witness is not None
    w_w = float(search.witness.w[0] / sum(search.witness.w))
    print(f"\n6.5: {row.result} {row.value!r} w_W {w_w!r}; {_status(certified)}")
    assert row.result == "fail" and _rel(row.value, _f(ref["witness_tm_star"]), 1e-3)
    assert abs(w_w - _f(ref["witness_w_W"])) <= 1e-3
    assert _status(certified) == "FAILED"


def test_e_vs1_6_8_status_caps(wh: dict[float, Any]) -> None:
    limits = {IDEAL_VAPOUR: (5, 30, 1)}  # capped at its first evaluation
    certified, _ = _wh_certify(wh[338.0], limits=limits)
    row = _checks(certified)[f"phase_admissibility.{FEED}.stability"]
    others = [(c.id, c.result) for c in certified.certificate.checks if c.result == "fail"]
    print(f"\n6.8 WH-338: {row.result} {row.reason!r}; {_status(certified)}; failed {others}")
    assert row.result == "unsupported"
    assert row.reason.startswith("tpd_unconverged(ideal_vapour)")
    assert _status(certified) == "UNVERIFIED"
    certified, _ = _wh_certify(wh[340.0], limits=limits)
    row = _checks(certified)[f"phase_admissibility.{FEED}.stability"]
    expected = _f(STAB1["states"]["WH-340"]["tm_star_at_exp_d_on_largest"])
    print(f"6.8 WH-340: {row.result} {row.value!r} (start {expected!r}); {_status(certified)}")
    assert row.result == "fail" and row.value is not None and abs(row.value - expected) <= 1e-10
    assert _status(certified) == "FAILED"


def test_e_vs1_11_2_wh340_claim_t_rewritten_is_unbound(wh: dict[float, Any]) -> None:
    certified, found = _wh_certify(wh[340.0], t=338.0)
    checks = _checks(certified)
    assert checks[f"state_point.{FEED}"].result == "fail"
    assert checks[f"state_point.{FEED}"].reason == "claim_unbound(T)"
    row = checks[f"phase_admissibility.{FEED}.stability"]
    assert (row.result, row.reason) == ("unsupported", "claim_unbound")
    assert found == []  # the binding refuses it, not the stability search


# -- E-VS1-9: independence -------------------------------------------------------------------------


def test_e_vs1_9_1_fresh_caches_empty_at_entry(f5: Any) -> None:
    seen: list[SimpleNamespace] = []
    original = f5.evidence.fresh_material

    def fresh() -> Any:
        model, provider = original()
        caches = {
            name: len(value)
            for owner in (model, provider)
            for name, value in vars(owner).items()
            if isinstance(value, dict) and name in ("_cache", "_native", "_faces", "_solved")
        }
        seen.append(SimpleNamespace(caches=caches))
        return model, provider

    certified = certify(replace(f5.evidence, fresh_material=fresh))
    assert _status(certified) == "VERIFIED"
    assert seen and all(not any(s.caches.values()) for s in seen), [s.caches for s in seen]


def test_e_vs1_9_2_poisoned_solver_cache_after_the_capture(f5: Any) -> None:
    solver = f5.evidence.solver_model
    kept = dict(solver._cache)
    nan = math.nan

    def poison(claims: Mapping[str, ClaimedState | str]) -> Mapping[str, ClaimedState | str]:
        for point, (key, found) in list(solver._cache.items()):
            solver._cache[point] = (
                key,
                replace(
                    found,
                    values=(nan,) * len(found.values),
                    temperature=nan,
                    phase_amounts=tuple((nan,) * len(a) for a in found.phase_amounts),
                ),
            )
        return claims

    try:
        certified = certify(f5.evidence, claim_override=poison)
    finally:
        solver._cache.clear()
        solver._cache.update(kept)
    plain = f5.certified.certificate.checks

    def bits(value: float | None) -> str | None:
        return None if value is None else value.hex()

    moved = [
        c.id
        for c, d in zip(plain, certified.certificate.checks, strict=True)
        if not c.id.startswith("state_point.")
        and (c.id, c.result, bits(c.value)) != (d.id, d.result, bits(d.value))
    ]
    assert moved == []


def test_e_vs1_9_3_one_ulp_on_the_solver_face_at_f5(f5: Any) -> None:
    certified = certify(replace(f5.evidence, solver_model=_OneUlp(f5.evidence.solver_model, DRUM)))
    check = _checks(certified)[f"state_point.{DRUM}"]
    print(f"\n9.3 F5: {check.result} {check.value!r}")
    assert check.result == "fail" and check.value is not None and check.value >= 1.0
    others = [
        (c.id, c.result)
        for c in certified.certificate.checks
        if c.result != "pass"
        and c.id != f"state_point.{DRUM}"
        # E-VS1-12.7's registered class (WO-VS1-3): the drum's routed outlets lose their parent
        and c.reason != f"stream_point_unsourced({c.subject}, {DRUM})"
    ]
    assert all(r in ("not_applicable",) for _, r in others), others
    ok = certify(
        replace(f5.evidence, solver_model=_OneUlp(f5.evidence.solver_model, on_values=True))
    )
    assert _status(ok) == "VERIFIED"


# -- E-VS1-11: binding and one state ---------------------------------------------------------------


def _unbound(point: str, cause: str, change: Callable[[ClaimedState], ClaimedState]) -> Any:
    return pytest.param(point, cause, change, id=f"{point}-{cause}")


@pytest.mark.parametrize(
    ("point", "cause", "change"),
    [
        _unbound(FEED, "T", lambda c: replace(c, temperature=c.temperature + 1.0)),
        _unbound(FEED, "P", lambda c: replace(c, pressure=c.pressure + 1000.0)),
        _unbound(DRUM, "P", lambda c: replace(c, pressure=c.pressure + 1000.0)),
        _unbound(DRUM, "nonfinite", lambda c: replace(c, temperature=math.nan)),
        _unbound(DRUM, "support", lambda c: _slots(c, 1, n=(0.0, 0.0))),
        _unbound(DRUM, "root", lambda c: _slots(c, 1, root=3)),
        _unbound(
            DRUM, "label", lambda c: replace(c, signature=("FLUID.2", "FLUID", "FLUID.3"))
        ),
        _unbound(DRUM, "model", lambda c: _slots(c, 0, model="NOT_A_MODEL")),
    ],
)  # fmt: skip
def test_e_vs1_11_1_unbound_claims(
    f5: Any, point: str, cause: str, change: Callable[[ClaimedState], ClaimedState]
) -> None:
    certified = certify(f5.evidence, claim_override=_override(point, change))
    checks = _checks(certified)
    assert checks[f"state_point.{point}"].result == "fail"
    assert checks[f"state_point.{point}"].reason == f"claim_unbound({cause})"
    for row in ROWS:
        found = checks[f"phase_admissibility.{point}.{row}"]
        assert (found.result, found.reason) == ("unsupported", "claim_unbound"), row
    assert _status(certified) == "FAILED"


@pytest.mark.parametrize(
    ("name", "which", "expected"),
    [("V", "liquid", "4.094733"), ("L1", "vapour", "4.610341")],
)
def test_e_vs1_11_3_a_present_but_wrong_root(f5: Any, name: str, which: str, expected: str) -> None:
    face = _face(f5)
    at = DRUM_SLOTS[name]

    def wrong(claim: ClaimedState) -> ClaimedState:
        slot = claim.slots[at]
        root = _root(face, claim.temperature, claim.pressure, slot.n, which)
        assert root != slot.root
        return _slots(claim, at, root=root)

    certified = certify(f5.evidence, claim_override=_override(DRUM, wrong))
    row = _checks(certified)[f"phase_admissibility.{DRUM}.equilibrium"]
    reference = _f(VS1["wrong_root"][name]["equilibrium_row"])
    print(f"\n11.3 {name} on its {which} root: {row.result} {row.value!r} (ref {reference!r})")
    assert _checks(certified)[f"state_point.{DRUM}"].result == "pass"
    assert row.result == "fail" and _rel(row.value, reference, 0.01)
    assert _rel(row.value, float(expected), 0.01)
    assert _status(certified) == "FAILED"


def test_e_vs1_11_5_an_assembly_defect_fails_the_spec_row() -> None:
    """E-VS1-11.5's first half: a solver-side assembly defect of 100 τ_E in the drum's enthalpy,
    active during the solve only (faces untouched), gives a CONVERGED run whose certificate fails
    the drum's spec row by about 100 τ_E. The drum point has no mixture enthalpy output (its
    outputs are T, `FLUID.h`, `FLUID.n`), so the seam offsets the solver's PH target assembly
    (`native_target`, Σ n h = target + 100 τ_E at the solved state; DECISION VS1-WO2-4). The
    routing-swap half reads D5's `stream_point_inconsistent` (WO-VS1-3)."""
    offset = 100.0 * TAU_E
    solving = [True]
    flash_target, certify_run = native_target, v2_compiled_run.certify

    def seamed(*args: Any) -> Any:
        target, rows = flash_target(*args)
        return (target + offset if solving[0] else target), rows

    def certified(*args: Any, **kwargs: Any) -> Any:
        solving[0] = False
        return certify_run(*args, **kwargs)

    with pytest.MonkeyPatch.context() as patch:
        td.decanter_route.__wrapped__(patch)
        patch.setattr(FLASH_MODULE, "native_target", seamed)
        patch.setattr(material, "native_target", seamed)
        patch.setattr(v2_compiled_run, "certify", certified)
        run = td._run(td.decanter_revision())
    row = _checks(run.certified)[f"phase_admissibility.{DRUM}.spec"]
    print(f"\n11.5: {run.result.outcome}; spec {row.result} {row.value!r}")
    assert run.result.outcome == "CONVERGED"
    assert row.result == "fail" and row.value is not None
    assert _rel(abs(row.value), 3.513054, 0.01)
    assert _status(run.certified) == "FAILED"
