"""E-F5-11 (ADR 0064 Amendment 4; FL1): the early union at an invariant set change.

Assertions FL1.A0 to A13, A15, A16, A17 (a) to (d) and A18 of the exit test; A14 is FL1-WO2's.
Setup as the amendment states it: `cubic.pr-v1` on the X08 W/H records (HO absent;
`test_stability_cgt1._pr`), P = 101 325 Pa, feeds `inputs.feeds_mol_per_s` of
`docs/derivations/scripts/fl1_reference.json`, the method's box (200, 1000) K. Target rule: a PH
(PS) target is Σ_p n β_p h_p (s_p) from the method's own TP evaluation at the registered (T, P,
x_p, β_p), each phase on its least-Gibbs root. *EU off* is the private switch
`multiphase._EARLY_UNION`. *Route off* is the private switch `multiphase._PURE_SATURATION` (ADR
0064 Amendment 7, 64-p; FL1 §8): FL1.A9 (a), A10 (a) and A13 (a) run with it False. Seams:
`multiphase._union_solve` (the attempt's solve) and `multiphase._union_test` (its stability
test); the gate-and-union helper is `multiphase._early_union`. Tolerances the amendment's: T
1e-10 relative; x 1e-8 absolute and |Δ ln x| ≤ 1e-8 below 1e-2; β 1e-8 per mole of feed; (γ) of
ADR 0080 D4.2(d) for EU on against off.
"""

from __future__ import annotations

import dataclasses
import functools
import itertools
import json
import math
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_delegated_phase_service import (  # noqa: E402
    WI_P,
    WI_T,
    WI_Z,
    WILSON,
    _opening,  # noqa: E402
)
from test_delegated_phase_service import _face as _delegated  # noqa: E402
from test_stability_cgt1 import _pr  # noqa: E402

import openflowsheet.phase.multiphase as mp  # noqa: E402
from openflowsheet.phase.multiphase import FaceFlash, Slot, flash_face, implicit_rows  # noqa: E402
from openflowsheet.phase.order import key_components  # noqa: E402
from openflowsheet.phase.stability import (  # noqa: E402
    CLAIM_INCONCLUSIVE,
    TangentPlaneReport,
    Witness,
)
from openflowsheet.phase.trials import TRIAL_SET_V1, evaluate_point  # noqa: E402
from openflowsheet.phase.types import FlashError  # noqa: E402
from openflowsheet.verify.audit import read_branch  # noqa: E402

ROOT: Final = Path(__file__).resolve().parents[2]
SCRIPTS: Final = ROOT / "docs" / "derivations" / "scripts"
FL1_DOC: Final = json.loads((SCRIPTS / "fl1_reference.json").read_text("utf-8"))
FL1: Final = FL1_DOC["values"]
STAB1: Final = json.loads((SCRIPTS / "stab1_reference.json").read_text("utf-8"))["values"]
P: Final = float(FL1_DOC["inputs"]["P"])
BOX: Final = (200.0, 1000.0)
FEEDS: Final = {
    name: (float(feed["W"]), float(feed["H"]))
    for name, feed in FL1_DOC["inputs"]["feeds_mol_per_s"].items()
}
TAU_T: Final = 1e-10
TAU_X: Final = 1e-8
TAU_B: Final = 1e-8
WH: Final = _pr(("W", "H"))
W1: Final = _pr(("W",))
WH_KEYS: Final = key_components(("W", "H"), water="W")
T3: Final = float(FL1["T3"]["T3"])
T_SAT: Final = float(FL1["pure_W"]["T_sat"])
THETAS: Final = ("0.25", "0.5", "0.75")
EARLY: Final = "early union"


def _f(text: Any) -> float:
    return float(text)


# -- the target rule, the flashes and the comparisons -----------------------------------------


def _molar(face: Any, t: float, x: Sequence[float], kind: str) -> float:
    """h or s (per mole) of one phase at (t, P, x) on its least-Gibbs root (the target rule)."""
    w = np.array(x, dtype=float)
    root = evaluate_point(face, "FLUID", t, P, w).root
    values = face.evaluate("FLUID", np.array([t]), np.array([P]), w[None])
    return float(getattr(values, kind).value[root, 0])


def _target(
    face: Any, n: Sequence[float], t: float, x: Mapping[str, Sequence[Any]],
    beta: Mapping[str, Any], kind: str = "h",
) -> float:  # fmt: skip
    total = sum(n)
    return total * sum(
        _f(beta[p]) * _molar(face, t, [_f(v) for v in x[p]], kind) for p in beta if _f(beta[p])
    )


def _theta_target(feed: str, theta: str, kind: str = "h") -> float:
    jump = FL1["jump"][feed]
    beta = jump["drum_beta"] if theta == "drum" else jump["theta"][theta]["beta"]
    return _target(WH, FEEDS[feed], T3, FL1["T3"]["x"], beta, kind)


def _state_target(name: str) -> tuple[tuple[float, ...], float]:
    state = FL1["states"][name]
    n = FEEDS[state["feed"]]
    return n, _target(WH, n, _f(state["T"]), state["x"], state["beta"])


def _pure_target(theta: float, kind: str = "h") -> float:
    t = T_SAT
    # the two coexisting phases of pure W: the liquid root and the vapour root at T_sat
    values = W1.evaluate("FLUID", np.array([t]), np.array([P]), np.array([[1.0]]))
    present = [r for r in range(values.present.shape[0]) if bool(values.present[r, 0])]
    y = getattr(values, kind).value
    liquid, vapour = float(y[present[0], 0]), float(y[present[-1], 0])
    return 100.0 * ((1.0 - theta) * liquid + theta * vapour)


@functools.cache
def _flash(
    which: str,
    n: tuple[float, ...],
    form: str,
    value: float,
    eu: bool,
    v1: bool = False,
    route: bool = True,
) -> FaceFlash:
    face: Any = WH if which == "WH" else W1
    if v1:
        face = _Selected(face, TRIAL_SET_V1)
    keys = WH_KEYS if which == "WH" else None
    saved, saved_route = mp._EARLY_UNION, mp._PURE_SATURATION
    mp._EARLY_UNION, mp._PURE_SATURATION = eu, route
    try:
        return flash_face(face, n, form, P, value, face.molar_masses, t_box=BOX, keys=keys)
    finally:
        mp._EARLY_UNION, mp._PURE_SATURATION = saved, saved_route


class _Selected:
    """A face whose method selects a trial set (`stability_trial_set`, 64-l)."""

    def __init__(self, inner: Any, trial_set: str) -> None:
        self.inner = inner
        self.stability_trial_set = trial_set

    def __getattr__(self, name: str) -> Any:
        return getattr(self.inner, name)


def _theta_flash(feed: str, theta: str, eu: bool, form: str = "PH") -> FaceFlash:
    kind = "h" if form == "PH" else "s"
    return _flash("WH", FEEDS[feed], form, _theta_target(feed, theta, kind), eu)


def _x_close(found: float, expected: float) -> bool:
    if abs(found - expected) > TAU_X:
        return False
    if expected < 1e-2:
        return found > 0.0 and abs(math.log(found) - math.log(expected)) <= TAU_X
    return True


def _x(slot: Slot) -> np.ndarray:
    n = np.array(slot.n, dtype=float)
    return n / n.sum()


def _match(
    slots: Sequence[Slot], x: Mapping[str, Sequence[Any]], names: Sequence[str]
) -> dict[str, Slot]:
    """Each registered phase to the result slot nearest its composition (one to one)."""
    out: dict[str, Slot] = {}
    for name in names:
        ref = np.array([_f(v) for v in x[name]])
        best = min(slots, key=lambda s: float(np.max(np.abs(_x(s) - ref))))
        assert best not in out.values(), (name, slots)
        out[name] = best
    return out


def _check_slots(
    slots: Sequence[Slot], temperature: float, t: float, x: Mapping[str, Sequence[Any]],
    beta: Mapping[str, Any], n: Sequence[float],
) -> None:  # fmt: skip
    """The slot count, T, x and β of a registered state (phases with β = 0 absent or ≤ 1e-8)."""
    total = sum(n)
    present = [p for p in beta if _f(beta[p]) > 0.0]
    assert abs(temperature - t) <= TAU_T * t, (temperature, t)
    kept = [s for s in slots if sum(s.n) > TAU_B * total]
    assert len(kept) == len(present), slots
    for name, slot in _match(kept, x, present).items():
        assert abs(sum(slot.n) / total - _f(beta[name])) <= TAU_B, (name, sum(slot.n) / total)
        for got, expected in zip(_x(slot), x[name], strict=True):
            assert _x_close(float(got), _f(expected)), (name, float(got), expected)


def _check_state(
    found: FaceFlash, t: float, x: Mapping[str, Sequence[Any]], beta: Mapping[str, Any],
    n: Sequence[float],
) -> None:  # fmt: skip
    _check_slots(found.slots, found.temperature, t, x, beta, n)


def _check_theta(found: FaceFlash, feed: str, theta: str) -> None:
    jump = FL1["jump"][feed]
    beta = jump["drum_beta"] if theta == "drum" else jump["theta"][theta]["beta"]
    _check_state(found, T3, FL1["T3"]["x"], beta, FEEDS[feed])
    assert len(found.slots) == 3
    assert sorted(found.characters) == ["liquid_like", "liquid_like", "vapour_like"]


def _stripped(found: FaceFlash) -> FaceFlash:
    return dataclasses.replace(
        found, records=tuple(r for r in found.records if not r.startswith(EARLY))
    )


def _same(a: Any, b: Any, path: str = "") -> None:
    """Bitwise equality, NaN equal to NaN and -0.0 distinct from +0.0."""
    if dataclasses.is_dataclass(a) and not isinstance(a, type):
        assert type(a) is type(b), path
        for field in dataclasses.fields(a):
            _same(getattr(a, field.name), getattr(b, field.name), f"{path}.{field.name}")
    elif isinstance(a, float | np.floating):
        assert isinstance(b, float | np.floating), path
        assert np.float64(a).tobytes() == np.float64(b).tobytes(), (path, a, b)
    elif isinstance(a, np.ndarray):
        assert isinstance(b, np.ndarray) and a.dtype == b.dtype and a.shape == b.shape, path
        assert a.tobytes() == b.tobytes(), path
    elif isinstance(a, tuple | list):
        assert type(a) is type(b) and len(a) == len(b), (path, a, b)
        for k, (u, v) in enumerate(zip(a, b, strict=True)):
            _same(u, v, f"{path}[{k}]")
    elif isinstance(a, dict):
        assert a.keys() == b.keys(), path
        for k in a:
            _same(a[k], b[k], f"{path}[{k!r}]")
    else:
        assert a == b, (path, a, b)


def _branches(face: Any, found: FaceFlash) -> list[int | None]:
    """The density branch each slot of `found` reads at `found`'s own T, P and composition."""
    return [
        read_branch(
            face.evaluate(
                s.model, np.array([found.temperature]), np.array([found.pressure]), _x(s)[None]
            ),
            s.root,
        )
        for s in found.slots
    ]


def _gamma(new: FaceFlash, base: FaceFlash, face: Any) -> None:
    """(γ) (ADR 0080 D4.2(d); F6-X08 round 4 §4), with every discrete field equal; roots compare
    by the branch each answer's slot reads at its own state, not by the stored integer (W3
    rulings §16.3)."""
    assert [s.phase for s in new.slots] == [s.phase for s in base.slots]
    assert [s.model for s in new.slots] == [s.model for s in base.slots]
    got, want = _branches(face, new), _branches(face, base)
    assert None not in got and None not in want and got == want, (got, want)
    assert new.signature == base.signature
    assert new.stability.result == base.stability.result
    assert new.stability.claim_level == base.stability.claim_level
    assert abs(new.temperature - base.temperature) <= 1e-10 * base.temperature
    total = sum(sum(s.n) for s in base.slots)
    for k, (a, b) in enumerate(zip(new.slots, base.slots, strict=True)):
        xa, xb = _x(a), _x(b)
        assert np.array_equal(xa > 0.0, xb > 0.0)
        on = xb > 0.0
        assert float(np.max(np.abs(np.log(xa[on]) - np.log(xb[on])))) <= 1e-8
        others = [s for j, s in enumerate(base.slots) if j != k]
        if others:
            q = max(others, key=lambda s: sum(s.n))
            ell = float(np.max(np.abs(xb - _x(q))))
            # C = 1 (ℓ = 0): no composition lever, the strict part alone (DECISION FL1-WO1-6)
            bound = 1e-8 * sum(b.n) + (4e-13 * total / ell if ell > 0.0 else 0.0)
        else:
            bound = 1e-8 * sum(b.n)
        assert abs(sum(a.n) - sum(b.n)) <= bound


def _accepted(found: FaceFlash) -> list[str]:
    return [r for r in found.records if r.startswith(EARLY) and "not accepted" not in r]


def _on_route(found: FaceFlash) -> None:
    """The saturation route answered (ADR 0064 Amendment 7, 64-o): its record, no early union."""
    assert any(r.startswith("pure_saturation(") for r in found.records), found.records
    assert not any(r.startswith(EARLY) for r in found.records), found.records
    assert not any("set change at" in r for r in found.records), found.records


def _assert_stable_and_covered(found: FaceFlash) -> None:
    report = found.stability
    assert report.result == "pass" and report.reason == "stable" and report.witness is None
    assert any(o.model == "FLUID" and math.isfinite(o.tm) for o in report.trials)


# -- FL1.A0 -----------------------------------------------------------------------------------


def test_fl1_a0_reference_check() -> None:
    done = subprocess.run(
        [sys.executable, str(SCRIPTS / "fl1_reference.py"), "--check"],
        capture_output=True, text=True, check=False, cwd=ROOT,
    )  # fmt: skip
    assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-2000:]
    assert "49" in done.stdout, done.stdout[-500:]


# -- FL1.A1, A2, A3: inside the jump ----------------------------------------------------------

A1_CASES: Final = [(feed, theta) for feed in FEEDS for theta in THETAS] + [("drum", "drum")]


@pytest.mark.parametrize(("feed", "theta"), A1_CASES, ids=[f"{f}-{t}" for f, t in A1_CASES])
def test_fl1_a1_inside_the_jump(feed: str, theta: str) -> None:
    found = _theta_flash(feed, theta, True)
    _check_theta(found, feed, theta)
    assert len(_accepted(found)) == 1, found.records
    assert not any(r.startswith("set change at") for r in found.records)
    _assert_stable_and_covered(found)
    print(f"\nA1 {feed} {theta}: T {found.temperature!r}, records {list(found.records)}")


@pytest.mark.parametrize(("feed", "theta"), A1_CASES, ids=[f"{f}-{t}" for f, t in A1_CASES])
def test_fl1_a2_fallback_then_parity(feed: str, theta: str) -> None:
    off = _theta_flash(feed, theta, False)
    _check_theta(off, feed, theta)  # judged on its own first
    assert not any(r.startswith(EARLY) for r in off.records)
    on = _theta_flash(feed, theta, True)
    _gamma(on, off, WH)
    print(f"\nA2 {feed} {theta}: dT {on.temperature - off.temperature!r}")


def test_fl1_a3_phase_rule_invariance() -> None:
    found = {(f, t): _theta_flash(f, t, True) for f, t in A1_CASES}
    names = ("L1", "V", "aq")
    for (ka, a), (kb, b) in itertools.combinations(found.items(), 2):
        assert abs(a.temperature - b.temperature) <= 1e-10 * b.temperature, (ka, kb)
        ma, mb = _match(a.slots, FL1["T3"]["x"], names), _match(b.slots, FL1["T3"]["x"], names)
        for name in names:
            xa, xb = _x(ma[name]), _x(mb[name])
            assert float(np.max(np.abs(np.log(xa) - np.log(xb)))) <= 1e-8, (ka, kb, name)

    def beta_v(key: tuple[str, str]) -> float:
        slot = _match(found[key].slots, FL1["T3"]["x"], names)["V"]
        return sum(slot.n) / sum(FEEDS[key[0]])

    for feed in FEEDS:
        for ta, tb in itertools.combinations(THETAS, 2):
            assert abs(beta_v((feed, ta)) - beta_v((feed, tb))) >= 0.12
    assert abs(beta_v(("drum", "drum")) - beta_v(("drum", "0.25"))) >= 0.01


# -- FL1.A4, A5, A6: no acceptance, bitwise the fallback --------------------------------------


def _bitwise_eu(found: FaceFlash, off: FaceFlash) -> None:
    _same(_stripped(found), off)


@pytest.mark.parametrize(
    "name",
    ["drum_below", "drum_above", "hexane_below", "hexane_above",
     "drum_single_LL", "drum_single_VL", "drum_single_V"],
)  # fmt: skip
def test_fl1_a4_a5_off_the_jump(name: str) -> None:
    state = FL1["states"][name]
    n, h = _state_target(name)
    on, off = _flash("WH", n, "PH", h, True), _flash("WH", n, "PH", h, False)
    _check_state(on, _f(state["T"]), state["x"], state["beta"], n)
    assert len(on.slots) == len(state["beta"])
    assert not _accepted(on), on.records
    _bitwise_eu(on, off)
    print(f"\nA4/A5 {name}: early records {[r for r in on.records if r.startswith(EARLY)]}")


@pytest.mark.parametrize(("feed", "theta"), [(f, t) for f in FEEDS for t in ("0", "1")])
def test_fl1_a6_edges(feed: str, theta: str) -> None:
    beta = FL1["jump"][feed]["theta"][theta]["beta"]
    h = _target(WH, FEEDS[feed], T3, FL1["T3"]["x"], beta)
    on, off = _flash("WH", FEEDS[feed], "PH", h, True), _flash("WH", FEEDS[feed], "PH", h, False)
    assert not _accepted(on), on.records
    _bitwise_eu(on, off)
    _check_state(on, T3, FL1["T3"]["x"], beta, FEEDS[feed])
    print(f"\nA6 {feed} {theta}: {len(on.slots)} slots, early {_early_records(on)}")


def _early_records(found: FaceFlash) -> list[str]:
    return [r for r in found.records if r.startswith(EARLY)]


# -- FL1.A7: matching and near duplicates ------------------------------------------------------


def _ends(z: Sequence[float], t_lo: float, t_hi: float, face: Any = WH) -> tuple[list, list]:
    feed = np.asarray(z, dtype=float)
    lo = mp._tp(face, feed, t_lo, P, None, "point", False)[0]
    hi = mp._tp(face, feed, t_hi, P, None, "point", False)[0]
    return lo, hi


class _Spy:
    """The attempt's solve, counted; `then` replaces the real one when given."""

    def __init__(self, then: Callable[..., Any] | None = None) -> None:
        self.calls: list[list[Slot]] = []
        self.then = then

    def __call__(self, face: Any, slots: Sequence[Slot], *args: Any, **kwargs: Any) -> Any:
        self.calls.append(list(slots))
        if self.then is not None:
            return self.then(face, slots, *args, **kwargs)
        return mp.solve_set(face, slots, *args, **kwargs)


def _attempt(
    z: Sequence[float], target: float, lo: float, hi: float, s_lo: list, s_hi: list,
    settled: set | None = None, records: list[str] | None = None, face: Any = WH,
) -> Any:  # fmt: skip
    case = mp._TCase(
        face, np.asarray(z, dtype=float), P, "PH", target, "h", "point", False,
        [] if records is None else records, None,
    )  # fmt: skip
    return mp._early_union(case, lo, hi, s_lo, s_hi, set() if settled is None else settled)


def _strict_union(s_lo: Sequence[Slot], s_hi: Sequence[Slot]) -> list[Slot]:
    """Today's end-path union (`_bracketed`, after the collapse)."""
    union = list(s_lo)
    for slot in s_hi:
        if not any(
            u.model == slot.model
            and u.root == slot.root
            and float(np.max(np.abs(_x(u) - _x(slot)))) <= mp.TAU_COMP
            for u in s_lo
        ):
            union.append(slot)
    return union


@pytest.mark.parametrize(("feed", "strict"), [("hexane_side", 4), ("drum", 3)])
def test_fl1_a7_matching(monkeypatch: pytest.MonkeyPatch, feed: str, strict: int) -> None:
    prefix = "hexane" if feed == "hexane_side" else "drum"
    t_lo = _f(FL1["states"][f"{prefix}_below"]["T"])
    t_hi = _f(FL1["states"][f"{prefix}_above"]["T"])
    z = FEEDS[feed]
    target = _theta_target(feed, "0.5")
    s_lo, s_hi = _ends(z, t_lo, t_hi)
    assert len(_strict_union(s_lo, s_hi)) == strict
    unions, results = [], []
    for p_lo, p_hi in itertools.product(itertools.permutations(s_lo), itertools.permutations(s_hi)):
        spy = _Spy()
        monkeypatch.setattr(mp, "_union_solve", spy)
        records: list[str] = []
        found = _attempt(z, target, t_lo, t_hi, list(p_lo), list(p_hi), records=records)
        assert len(spy.calls) == 1, records
        union = sorted(
            ((s.model, s.root, s.phase.render(), tuple(_x(s))) for s in spy.calls[0]),
            key=lambda u: u[3],
        )
        unions.append(union)
        results.append(found)
    assert len(unions) == 4 and len(unions[0]) == 3
    for union in unions[1:]:
        assert [u[:3] for u in union] == [u[:3] for u in unions[0]]
        for a, b in zip(union, unions[0], strict=True):
            assert float(np.max(np.abs(np.array(a[3]) - np.array(b[3])))) == 0.0
    assert results[0] is not None
    for found in results[1:]:
        _same(found, results[0])


# -- FL1.A8: rejection codes -------------------------------------------------------------------

DRUM: Final = FEEDS["drum"]


@functools.cache
def _drum_gate() -> tuple[list, list, float]:
    """The drum θ = 1/2 attempt's first bracket [300, 350] K: its ends and its target."""
    s_lo, s_hi = _ends(DRUM, 300.0, 350.0)
    return s_lo, s_hi, _theta_target("drum", "0.5")


def _codes(records: Sequence[str]) -> list[str]:
    return [r.split("not accepted: ", 1)[1] for r in records if "not accepted: " in r]


def _real(face: Any, slots: Sequence[Slot], *args: Any, **kwargs: Any) -> Any:
    return mp.solve_set(face, slots, *args, **kwargs)


def _helper_code(monkeypatch: pytest.MonkeyPatch, then: Callable[..., Any]) -> tuple[Any, ...]:
    """The drum θ = 1/2 helper attempt at [300, 350] K with the solve double `then`, called
    twice on one settled set: (result, records, solve calls, settled)."""
    s_lo, s_hi, target = _drum_gate()
    spy = _Spy(then)
    monkeypatch.setattr(mp, "_union_solve", spy)
    settled: set = set()
    records: list[str] = []
    found = _attempt(DRUM, target, 300.0, 350.0, s_lo, s_hi, settled, records)
    if found is None:
        _attempt(DRUM, target, 300.0, 350.0, s_lo, s_hi, settled, records)
    return found, records, len(spy.calls), settled


def test_fl1_a8_a_no_convergence_retries(monkeypatch: pytest.MonkeyPatch) -> None:
    failed = [False]

    def once(face: Any, slots: Sequence[Slot], *args: Any, **kwargs: Any) -> Any:
        if not failed[0]:
            failed[0] = True
            raise FlashError("constructed: no convergence")
        return mp.solve_set(face, slots, *args, **kwargs)

    spy = _Spy(once)
    monkeypatch.setattr(mp, "_union_solve", spy)
    found = flash_face(
        WH, DRUM, "PH", P, _theta_target("drum", "0.5"), WH.molar_masses, t_box=BOX,
        keys=WH_KEYS,
    )  # fmt: skip
    assert len(spy.calls) == 2
    assert _codes(found.records) == ["no_convergence"]
    assert len(_accepted(found)) == 1
    _check_theta(found, "drum", "0.5")
    print(f"\nA8 (a): {_early_records(found)}")


def _drop_last(face: Any, slots: Sequence[Slot], *args: Any, **kwargs: Any) -> Any:
    solved, t, residual, count, removed = mp.solve_set(face, slots, *args, **kwargs)
    return solved[:-1], t, residual, count, removed


def test_fl1_a8_b_vanished_settles(monkeypatch: pytest.MonkeyPatch) -> None:
    found, records, calls, settled = _helper_code(monkeypatch, _drop_last)
    assert found is None and _codes(records) == ["vanished"] and calls == 1 and len(settled) == 1


def _witness_report(report: TangentPlaneReport) -> TangentPlaneReport:
    w = (0.5, 0.5)
    witness = Witness(w, -1.0, "constructed", "FLUID", 0)
    return dataclasses.replace(report, result="fail", reason="witness", witness=witness,
                               claim_level=None, limitation=None)  # fmt: skip


def _with_test(
    monkeypatch: pytest.MonkeyPatch, change: Callable[[TangentPlaneReport], TangentPlaneReport]
) -> list[int]:
    calls = [0]
    real = mp._union_test

    def double(face: Any, slots: Sequence[Slot], t: float, p: float, reverse: bool) -> Any:
        calls[0] += 1
        return change(real(face, slots, t, p, reverse))

    monkeypatch.setattr(mp, "_union_test", double)
    return calls


@functools.cache
def _drum_half_off() -> FaceFlash:
    return _theta_flash("drum", "0.5", False)


def _fallback(monkeypatch: pytest.MonkeyPatch) -> FaceFlash:
    found = flash_face(
        WH, DRUM, "PH", P, _theta_target("drum", "0.5"), WH.molar_masses, t_box=BOX,
        keys=WH_KEYS,
    )  # fmt: skip
    _bitwise_eu(found, _drum_half_off())
    return found


def test_fl1_a8_c_witness_settles_and_the_end_path_runs(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _with_test(monkeypatch, _witness_report)
    found = _fallback(monkeypatch)
    assert _codes(found.records) == ["witness"] and calls[0] == 1
    assert any(r.startswith("set change at") for r in found.records)


def _collapsing(face: Any, slots: Sequence[Slot], *args: Any, **kwargs: Any) -> Any:
    """The real state with its first slot split in two halves of one composition (three slots:
    the last dropped), under a stubbed A1 so that A4 decides."""
    solved, t, residual, count, removed = mp.solve_set(face, slots, *args, **kwargs)
    first = solved[0]
    half = dataclasses.replace(first, n=tuple(0.5 * v for v in first.n))
    other = dataclasses.replace(half, phase=mp._next(solved, first.model))
    return [half, other, solved[1]], t, residual, count, removed


def test_fl1_a8_d_collapsed_settles(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mp, "_early_converged", lambda *args: True)
    found, records, calls, settled = _helper_code(monkeypatch, _collapsing)
    assert found is None and _codes(records) == ["collapsed"] and calls == 1 and len(settled) == 1


def test_fl1_a8_e_outside_bracket_settles(monkeypatch: pytest.MonkeyPatch) -> None:
    # the ends at 300 K and 350 K, presented as the bracket [300, 330] K: the union converges at
    # T3 = 335.17 K, outside it
    s_lo, s_hi, target = _drum_gate()
    spy = _Spy()
    monkeypatch.setattr(mp, "_union_solve", spy)
    settled: set = set()
    records: list[str] = []
    assert _attempt(DRUM, target, 300.0, 330.0, s_lo, s_hi, settled, records) is None
    assert _attempt(DRUM, target, 300.0, 330.0, s_lo, s_hi, settled, records) is None
    assert _codes(records) == ["outside_bracket"] and len(spy.calls) == 1 and len(settled) == 1


def test_fl1_a8_f_gate_failures(monkeypatch: pytest.MonkeyPatch) -> None:
    s_lo, s_hi, _ = _drum_gate()
    spy = _Spy()
    monkeypatch.setattr(mp, "_union_solve", spy)
    # a lever amount ≤ τ_β n: drum_single_LL's target (far below the jump) on the same ends
    _, below = _state_target("drum_single_LL")
    records: list[str] = []
    assert _attempt(DRUM, below, 300.0, 350.0, s_lo, s_hi, records=records) is None
    # root_absent at t0
    real_at = mp._at

    def absent(face: Any, model: str, t: float, p: float, n: Any, root: int) -> Any:
        if t == 325.0:
            raise FlashError(f"root_absent: {model} root {root} is absent at T = {t!r} K")
        return real_at(face, model, t, p, n, root)

    monkeypatch.setattr(mp, "_at", absent)
    _, _, target = _drum_gate()
    assert _attempt(DRUM, target, 300.0, 350.0, s_lo, s_hi, records=records) is None
    assert records == [] and spy.calls == []


def test_fl1_a8_g_linalg_error_keeps_the_bracket(monkeypatch: pytest.MonkeyPatch) -> None:
    def singular(*args: Any, **kwargs: Any) -> Any:
        raise np.linalg.LinAlgError("constructed: singular Newton matrix")

    spy = _Spy(singular)
    monkeypatch.setattr(mp, "_union_solve", spy)
    found = _fallback(monkeypatch)
    codes = _codes(found.records)
    assert codes and set(codes) == {"no_convergence"} and len(spy.calls) == len(codes)
    print(f"\nA8 (g): {len(codes)} attempts, all no_convergence")


def test_fl1_a8_h_balance_row(monkeypatch: pytest.MonkeyPatch) -> None:
    def off_balance(face: Any, slots: Sequence[Slot], *args: Any, **kwargs: Any) -> Any:
        solved, t, residual, count, removed = mp.solve_set(face, slots, *args, **kwargs)
        z = np.asarray(DRUM)
        first = solved[0]
        n = list(first.n)
        n[1] += 1e-9 * z[1]  # balance row of H at 1e-9
        return [dataclasses.replace(first, n=tuple(n)), *solved[1:]], t, residual, count, removed

    found, records, calls, settled = _helper_code(monkeypatch, off_balance)
    assert found is None and _codes(records) == ["no_convergence"] * 2
    assert calls == 2 and not settled  # not settled: the second call attempts again


def test_fl1_a8_h_each_bound_alone() -> None:
    """A1's three recomputed bounds, each failing alone (a uniform scaling moves no ln f)."""
    s_lo, s_hi, target = _drum_gate()
    found = _attempt(DRUM, target, 300.0, 350.0, s_lo, s_hi)
    assert found is not None
    slots, t, *_ = found
    z = np.asarray(DRUM)
    assert mp._early_converged(WH, slots, z, P, t, target, "h")
    scaled = [dataclasses.replace(s, n=tuple((1 + 1e-9) * v for v in s.n)) for s in slots]
    h_scaled = mp._extensive(WH, scaled, t, P, "h")
    assert not mp._early_converged(WH, scaled, z, P, t, h_scaled, "h")  # the balance alone
    assert not mp._early_converged(WH, slots, z, P, t, target * (1 + 1e-9), "h")  # spec alone


def _tiny(face: Any, slots: Sequence[Slot], *args: Any, **kwargs: Any) -> Any:
    solved, t, residual, count, removed = mp.solve_set(face, slots, *args, **kwargs)
    last = solved[-1]
    x = _x(last)
    amount = 0.5 * mp.TAU_BETA * sum(DRUM)
    tiny = dataclasses.replace(last, n=tuple(float(v) for v in amount * x))
    return [*solved[:-1], tiny], t, residual, count, removed


def test_fl1_a8_i_tiny_slot(monkeypatch: pytest.MonkeyPatch) -> None:
    found, records, calls, settled = _helper_code(monkeypatch, _tiny)
    assert found is None and _codes(records) == ["vanished"] and calls == 1 and len(settled) == 1


def test_fl1_a8_j_rank_not_conditioning(monkeypatch: pytest.MonkeyPatch) -> None:
    """Constructed levers: ends L1 + aq and L1 + X, X's composition the mean of L1's and aq's
    and its h engineered at t0: exactly dependent (rank 2: no solve, no record), and at
    σ_min/σ_max ≈ 1e-10 (full rank: the gate opens, A1 decides)."""
    s_lo, _, _ = _drum_gate()
    l1, aq = sorted(s_lo, key=lambda s: _x(s)[0])
    xm = 0.5 * (_x(l1) + _x(aq))
    other_root = 2 if l1.root != 2 else 0
    x_slot = Slot(l1.phase, "FLUID", other_root, tuple(float(v) for v in 10.0 * xm))
    s_hi = [l1, x_slot]
    real_at = mp._at
    h1 = real_at(WH, "FLUID", 325.0, P, np.array(l1.n), l1.root).h
    h2 = real_at(WH, "FLUID", 325.0, P, np.array(aq.n), aq.root).h
    for eps, opens in ((0.0, False), (1e-9, True)):
        h3 = 0.5 * (h1 + h2) + eps * abs(h1 - h2)

        def engineered(
            face: Any, model: str, t: float, p: float, n: Any, root: int, h3: float = h3
        ) -> Any:
            if root == other_root:  # X: L1's root's values, its h engineered
                return dataclasses.replace(real_at(face, model, t, p, n, l1.root), h=h3)
            return real_at(face, model, t, p, n, root)

        monkeypatch.setattr(mp, "_at", engineered)
        amounts = np.array([30.0, 20.0, 50.0])
        cols = [_x(l1), _x(aq), xm]
        z = tuple(float(v) for v in sum(a * c for a, c in zip(amounts, cols, strict=True)))
        target = float(amounts @ np.array([h1, h2, h3]))
        scale = abs(target) / sum(z)
        a = np.vstack([np.array(cols).T, np.array([h1, h2, h3])[None, :] / scale])
        sv = np.linalg.svd(a, compute_uv=False)
        print(f"\nA8 (j) eps {eps}: sigma_min/sigma_max {sv.min() / sv.max()!r}")
        spy = _Spy(lambda *args, **kwargs: (_ for _ in ()).throw(FlashError("stop")))
        monkeypatch.setattr(mp, "_union_solve", spy)
        records: list[str] = []
        assert _attempt(z, target, 300.0, 350.0, s_lo, s_hi, records=records) is None
        assert (len(spy.calls) == 1) is opens, (eps, records)
        assert (records == []) is not opens
    monkeypatch.setattr(mp, "_at", real_at)


def test_fl1_a8_k_other_exceptions_propagate(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(*args: Any, **kwargs: Any) -> Any:
        raise TypeError("constructed defect")

    monkeypatch.setattr(mp, "_union_solve", broken)
    with pytest.raises(TypeError, match="constructed defect"):
        flash_face(
            WH, DRUM, "PH", P, _theta_target("drum", "0.5"), WH.molar_masses, t_box=BOX,
            keys=WH_KEYS,
        )  # fmt: skip


# -- FL1.A9, A10: C = 1 and PS ------------------------------------------------------------------


def _check_pure(found: FaceFlash, theta: float) -> None:
    assert len(found.slots) == 2
    assert abs(found.temperature - T_SAT) <= TAU_T * T_SAT
    (vapour,) = [s for s, c in zip(found.slots, found.characters, strict=True)
                 if c == "vapour_like"]  # fmt: skip
    assert abs(sum(vapour.n) / 100.0 - theta) <= TAU_B


@pytest.mark.parametrize("theta", [0.25, 0.5, 0.75])
def test_fl1_a9_pure_w(theta: float) -> None:
    h = _pure_target(theta)
    # (a) the early union with the route off (FL1 §8)
    on = _flash("W", (100.0,), "PH", h, True, route=False)
    off = _flash("W", (100.0,), "PH", h, False, route=False)
    _check_pure(on, theta)
    assert len(_accepted(on)) == 1, on.records
    _gamma(on, off, W1)
    # (b) production at the defaults: the saturation route
    prod = _flash("W", (100.0,), "PH", h, True)
    _check_pure(prod, theta)
    _on_route(prod)
    _gamma(prod, on, W1)


def test_fl1_a10_ps() -> None:
    drum = _theta_flash("drum", "0.5", True, "PS")
    _check_theta(drum, "drum", "0.5")
    assert len(_accepted(drum)) == 1, drum.records
    s = _pure_target(0.5, "s")
    # (a) the early union with the route off (FL1 §8)
    mech = _flash("W", (100.0,), "PS", s, True, route=False)
    _check_pure(mech, 0.5)
    assert len(_accepted(mech)) == 1, mech.records
    # (b) production at the defaults: the saturation route
    prod = _flash("W", (100.0,), "PS", s, True)
    _check_pure(prod, 0.5)
    _on_route(prod)
    _gamma(prod, mech, W1)


# -- FL1.A11: derivatives -----------------------------------------------------------------------


def _rows(found: FaceFlash, n: Sequence[float], h: float) -> Any:
    return implicit_rows(
        WH, list(found.slots), np.asarray(n, dtype=float), P, found.temperature, "PH", h,
        (np.zeros(len(n)), 1.0),
    )  # fmt: skip


def test_fl1_a11_derivatives() -> None:
    h = _theta_target("drum", "0.5")
    found = _theta_flash("drum", "0.5", True)
    rows = _rows(found, DRUM, h)
    c = len(DRUM)
    total = sum(DRUM)
    expected = FL1["jump"]["drum"]["dbeta_dh_per_J_per_mol"]
    matched = _match(found.slots, FL1["T3"]["x"], ("L1", "V", "aq"))
    for name, slot in matched.items():
        p = list(found.slots).index(slot)
        d_beta = float(rows.amounts[p, :, c].sum())  # dβ_p/dĥ = dn_p/dH at fixed z
        print(f"\nA11 d beta_{name}/dh {d_beta!r} (reference {expected[name]})")
        assert abs(d_beta - _f(expected[name])) <= 1e-6 * abs(_f(expected[name]))
    inside = abs(total * float(rows.temperature[c]))
    outside = {}
    for name in ("drum_below", "drum_above"):
        n, h_state = _state_target(name)
        state = _flash("WH", n, "PH", h_state, True)
        d_t = sum(n) * float(_rows(state, n, h_state).temperature[c])
        reference = _f(FL1["states"][name]["dT_dh_fd"])
        print(f"A11 {name}: dT/dh {d_t!r} (fd {reference!r})")
        assert abs(d_t - reference) <= 1e-6 * abs(reference)
        outside[name] = d_t
    print(f"A11 (OQ-2) |dT/dh| inside the jump {inside!r}")
    assert inside <= 1e-6 * abs(outside["drum_below"])


# -- FL1.A12: unchanged paths -------------------------------------------------------------------


def test_fl1_a12_given_opening_unchanged(monkeypatch: pytest.MonkeyPatch) -> None:
    face = _delegated(WILSON)
    opening = _opening(face)
    masses = (1.0,) * len(WI_Z)
    tp = flash_face(face, WI_Z, "TP", WI_P, WI_T, masses, opening=opening)
    h = sum(sum(s.n) * mp._at(face, s.model, WI_T, WI_P, np.array(s.n), s.root).h
            for s in tp.slots)  # fmt: skip
    found = {}
    for eu in (True, False):
        monkeypatch.setattr(mp, "_EARLY_UNION", eu)
        found[eu] = flash_face(
            face, WI_Z, "PH", WI_P, h, masses, t_box=(300.0, 400.0), opening=opening
        )
    assert not _early_records(found[True])
    _same(found[True], found[False])


# -- FL1.A13: cost ------------------------------------------------------------------------------


class _Count:
    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.n = {"tp": 0, "solve_set": 0, "tangent_plane": 0}
        for name, attribute in (
            ("tp", "_tp"), ("solve_set", "solve_set"), ("tangent_plane", "tangent_plane"),
        ):  # fmt: skip
            monkeypatch.setattr(mp, attribute, self._wrap(name, getattr(mp, attribute)))
        monkeypatch.setattr(mp, "_union_solve", self._wrap("solve_set", mp._union_solve))

    def _wrap(self, name: str, real: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(real)
        def counted(*args: Any, **kwargs: Any) -> Any:
            self.n[name] += 1
            return real(*args, **kwargs)

        return counted


class _Counting:
    """The face, counting the `evaluate` calls that reach it (`tests/x09/test_x09_pure.py`)."""

    def __init__(self, face: Any) -> None:
        self.face = face
        self.calls = 0

    def __getattr__(self, name: str) -> Any:
        return getattr(self.face, name)

    def evaluate(self, *args: Any) -> Any:
        self.calls += 1
        return self.face.evaluate(*args)


def _cost(
    monkeypatch: pytest.MonkeyPatch,
    which: str,
    n: tuple[float, ...],
    h: float,
    eu: bool,
    route: bool = True,
) -> tuple[FaceFlash, dict[str, int]]:
    with pytest.MonkeyPatch.context() as patch:
        count = _Count(patch)
        patch.setattr(mp, "_EARLY_UNION", eu)
        patch.setattr(mp, "_PURE_SATURATION", route)
        face = WH if which == "WH" else W1
        counting = _Counting(face)
        found = flash_face(counting, n, "PH", P, h, face.molar_masses, t_box=BOX)
    return found, {**count.n, "evaluations": counting.calls}


@pytest.mark.parametrize(
    ("case", "predicted", "k"), [("drum_x08", 6, 4), ("pure_W", 4, 2), ("hexane_side", 8, 6)]
)
def test_fl1_a13_cost(monkeypatch: pytest.MonkeyPatch, case: str, predicted: int, k: int) -> None:
    if case == "drum_x08":
        drum = json.loads((ROOT / "benchmarks" / "x08" / "reference.json").read_text("utf-8"))
        dec = drum["values"]["PR_DECANTER"]
        n: tuple = (float(dec["feed"]["n_W"]), float(dec["feed"]["n_H"]))
        mass = sum(a * m for a, m in zip(n, WH.molar_masses, strict=True))
        which, h = "WH", float(dec["drum"]["h_mass"]) * mass
    elif case == "pure_W":
        which, n, h = "W", (100.0,), _pure_target(0.5)
    else:
        which, n, h = "WH", FEEDS["hexane_side"], _theta_target("hexane_side", "0.5")
    route = case != "pure_W"  # pure W is (a): the early union with the route off (FL1 §8)
    new, counts_new = _cost(monkeypatch, which, n, h, True, route=route)
    old, counts_old = _cost(monkeypatch, which, n, h, False, route=route)
    (record,) = _accepted(new)
    lo, hi = (float(v) for v in record.split("[", 1)[1].split("]", 1)[0].split(", "))
    measured_k = round(math.log2(800.0 / (hi - lo)))
    print(f"\nA13 {case}: N_TP {counts_new['tp']} (old {counts_old['tp']}), k {measured_k}, "
          f"solve_set {counts_new['solve_set']} (old {counts_old['solve_set']}), tangent_plane "
          f"{counts_new['tangent_plane']} (old {counts_old['tangent_plane']}), "
          f"records {_early_records(new)}")  # fmt: skip
    assert counts_new["tp"] == 2 + measured_k
    if case != "hexane_side":  # the hexane side is reported, not predicted
        assert counts_new["tp"] <= predicted + 4
        assert (measured_k, counts_new["tp"]) == (k, predicted)
    _gamma(new, old, WH if which == "WH" else W1)


def test_fl1_a13_b_pure_w_on_the_route(monkeypatch: pytest.MonkeyPatch) -> None:
    """FL1.A13 (b) (FL1 §8): pure W at the defaults takes the saturation route, ≤ 20 evaluations."""
    h = _pure_target(0.5)
    found, counts = _cost(monkeypatch, "W", (100.0,), h, True)
    _check_pure(found, 0.5)
    _on_route(found)
    _, counts_a = _cost(monkeypatch, "W", (100.0,), h, True, route=False)
    print(f"\nA13 (b) pure_W: {counts} against (a) {counts_a}")
    assert counts["evaluations"] <= 20


# -- FL1.A15: determinism -----------------------------------------------------------------------

_FRESH: Final = """
import sys
sys.path.insert(0, {tests!r})
import test_fl1_early_union as t
for feed, theta in t.A1_CASES:
    f = t._theta_flash(feed, theta, True)
    print(repr((f.temperature, [s.n for s in f.slots], f.records, f.residual, f.iterations)))
"""


def test_fl1_a15_determinism() -> None:
    script = _FRESH.format(tests=str(Path(__file__).resolve().parent))
    done = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, check=False, cwd=ROOT
    )
    assert done.returncode == 0, done.stderr[-2000:]
    here = [
        repr((f.temperature, [s.n for s in f.slots], f.records, f.residual, f.iterations))
        for f in (_theta_flash(feed, theta, True) for feed, theta in A1_CASES)
    ]
    assert done.stdout.splitlines() == here


# -- FL1.A16: WH-340, each path against independent truth ---------------------------------------

WH340: Final = (0.1, 99.9)
H340: Final = _f(STAB1["ph"]["H_target_J"])


def _check_wh340(found: FaceFlash) -> None:
    reference = STAB1["ph"]
    assert [s.model for s in found.slots] == ["FLUID", "FLUID"]
    assert sorted(found.characters) == ["liquid_like", "vapour_like"]
    t = _f(reference["T"])
    assert abs(found.temperature - t) <= TAU_T * t
    (liquid,) = [s for s, c in zip(found.slots, found.characters, strict=True)
                 if c == "liquid_like"]  # fmt: skip
    (vapour,) = [s for s in found.slots if s is not liquid]
    assert abs(sum(vapour.n) / sum(WH340) - _f(reference["beta_V"])) <= TAU_B
    for slot, key in ((liquid, "x"), (vapour, "y")):
        for got, expected in zip(_x(slot), reference[key], strict=True):
            assert _x_close(float(got), _f(expected))


def test_fl1_a16_wh340(monkeypatch: pytest.MonkeyPatch) -> None:
    off = _flash("WH", WH340, "PH", H340, False)
    _check_wh340(off)
    on = _flash("WH", WH340, "PH", H340, True)
    _check_wh340(on)
    _gamma(on, off, WH)
    assert not _accepted(on)
    print(f"\nA16 v2: T {on.temperature!r}, early {_early_records(on)}")
    forced_off = _flash("WH", WH340, "PH", H340, False, True)
    assert [s.model for s in forced_off.slots] == ["FLUID"]
    assert abs(forced_off.temperature - 341.0) <= TAU_T * 341.0
    forced_on = _flash("WH", WH340, "PH", H340, True, True)
    print(f"A16 v1 forced, EU on (reported): T {forced_on.temperature!r}, "
          f"{len(forced_on.slots)} slots, early {_early_records(forced_on)}")  # fmt: skip


# -- FL1.A17: unassessed is not a pass ----------------------------------------------------------


def _refused(report: TangentPlaneReport) -> TangentPlaneReport:
    trials = tuple(
        dataclasses.replace(o, tm=math.inf, end="refused", converged=False) for o in report.trials
    )
    return dataclasses.replace(
        report, result="unsupported", reason="trial_search_refused",
        claim_level=CLAIM_INCONCLUSIVE, limitation=None, trials=trials,
    )  # fmt: skip


def _near_critical(report: TangentPlaneReport) -> TangentPlaneReport:
    return dataclasses.replace(report, result="unsupported", reason="near_critical",
                               claim_level=None, limitation=None)  # fmt: skip


def _uncovered(report: TangentPlaneReport) -> TangentPlaneReport:
    trials = tuple(
        dataclasses.replace(o, tm=math.inf, end="refused", converged=False) for o in report.trials
    )
    return dataclasses.replace(report, trials=trials)


A17: Final = {
    "a": (_refused, "unassessed (trial_search_refused)"),
    "b": (_near_critical, "unassessed (near_critical)"),
    "c": (_witness_report, "witness"),
    "d": (_uncovered, "unassessed (uncovered FLUID)"),
}


@pytest.mark.parametrize("case", sorted(A17))
def test_fl1_a17_unassessed_is_not_a_pass(monkeypatch: pytest.MonkeyPatch, case: str) -> None:
    change, code = A17[case]
    calls = _with_test(monkeypatch, change)
    found = _fallback(monkeypatch)
    assert _codes(found.records) == [code] and calls[0] == 1
    assert not _accepted(found)


def test_fl1_a17_codes_distinct() -> None:
    assert len({code for _, code in A17.values()}) == 4


# -- FL1.A18: the misfire -----------------------------------------------------------------------


def test_fl1_a18_misfire(monkeypatch: pytest.MonkeyPatch) -> None:
    misfire = FL1_DOC["inputs"]["misfire"]
    t_lo, t_hi = _f(misfire["T_lo"]), _f(misfire["T_hi"])
    s_lo, s_hi = _ends(WH340, t_lo, t_hi)
    for slots, name, t in ((s_lo, "misfire_lo", t_lo), (s_hi, "misfire_hi", t_hi)):
        state = FL1["states"][name]
        _check_slots(slots, t, t, state["x"], state["beta"], WH340)
        assert len(slots) == 2
    spy = _Spy()
    monkeypatch.setattr(mp, "_union_solve", spy)
    settled: set = set()
    records: list[str] = []
    assert _attempt(WH340, H340, t_lo, t_hi, s_lo, s_hi, settled, records) is None
    assert len(spy.calls) == 1  # the gate held (G1 to G4): the union was solved
    assert _codes(records) == ["vanished"] and len(settled) == 1
    assert _attempt(WH340, H340, t_lo, t_hi, s_lo, s_hi, settled, records) is None
    assert len(spy.calls) == 1 and len(records) == 1
    on, off = _flash("WH", WH340, "PH", H340, True), _flash("WH", WH340, "PH", H340, False)
    _bitwise_eu(on, off)
    print(f"\nA18: {records}; full flash early records {_early_records(on)}")
