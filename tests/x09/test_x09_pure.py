"""X09-WO2: the pure-component flash on `cubic.pr-v1` with the M01 records, by the saturation route
of registration §4 (X09.A1-A11, A17; expectations `benchmarks/x09/reference.json`, tolerances §7).

Every flash starts cold (no warm slots) on the method's face as constructed, wrapped only in a
counter of `evaluate` calls (no exact-reuse store), so A10's count is every face evaluation the
flash makes. PBETA and TBETA name β's phase by character (DECISION X09-WO2-1).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

import numpy as np
import pytest

from openflowsheet.methods.cubic_pr import CubicPR, parameters_from_records
from openflowsheet.phase import multiphase
from openflowsheet.phase.multiphase import FaceFlash, flash_face
from openflowsheet.phase.types import FlashRefusedError

REL: Final = 1e-8  # §7 (a): T, P, v relative
ABS_BETA: Final = 1e-8  # §7 (a): β absolute
ABS_LN_PHI: Final = 1e-9  # §7 (a): ln φ absolute
IDENTITY: Final = 1e-12  # §7: β = 0 vs 1, one- vs five-component face
BUDGET: Final = 20  # §4 / A10: face evaluations per state from a cold start
NH3: Final = 2  # NH3's index on the five-component face (H2, N2, NH3, Ar, CH4)


class Counting:
    """The face, counting the `evaluate` calls that reach it."""

    def __init__(self, face: CubicPR) -> None:
        self.face = face
        self.calls = 0

    def __getattr__(self, name: str) -> Any:
        return getattr(self.face, name)

    def evaluate(self, *args: Any) -> Any:
        self.calls += 1
        return self.face.evaluate(*args)


@pytest.fixture(scope="module")
def nh3_face(m01_records) -> CubicPR:
    return CubicPR(parameters_from_records([r for r in m01_records if r[0] == "NH3"]))


@pytest.fixture(scope="module")
def five_face(m01_records) -> CubicPR:
    return CubicPR(parameters_from_records(m01_records))


def _f(value: str) -> float:
    return float(value)


def _feed(face: CubicPR) -> list[float]:
    return [1.0 if c == "NH3" else 0.0 for c in face.components]


def _flash(face: CubicPR, form: str, *args: Any, **kwargs: Any) -> tuple[FaceFlash, int]:
    counting = Counting(face)
    found = flash_face(counting, _feed(face), form, *args, face.molar_masses, **kwargs)  # type: ignore[arg-type]
    return found, counting.calls


def _pbeta(face: CubicPR, p: float, beta: float) -> tuple[FaceFlash, int]:
    return _flash(face, "PBETA", p, beta, phase="vapour_like")


def _tbeta(face: CubicPR, t: float, beta: float) -> tuple[FaceFlash, int]:
    return _flash(face, "TBETA", None, beta, phase="vapour_like", temperature=t)


def _inlet(face: CubicPR, inlet: Mapping[str, str], name: str) -> float:
    """The inlet's extensive h or s (1 mol of NH3) on its registered branch: the smallest root
    for LIQUID, the largest for VAPOR."""
    n = np.array([_feed(face)])
    values = face.evaluate("FLUID", np.array([_f(inlet["T_K"])]), np.array([_f(inlet["P_Pa"])]), n)
    roots = int(np.count_nonzero(values.present[:, 0]))
    root = 0 if inlet["phase"] == "LIQUID" else roots - 1
    return float(getattr(values, name).value[root, 0])


def _spec(
    face: CubicPR, case: Mapping[str, Any], inlet_t: float | None = None
) -> tuple[FaceFlash, int]:
    inlet = dict(case["inlet"])
    if inlet_t is not None:
        inlet["T_K"] = repr(inlet_t)
    form, name = ("PH", "h") if case["spec"] == "H" else ("PS", "s")
    return _flash(face, form, _f(case["P_out_Pa"]), _inlet(face, inlet, name))


def _vapour(found: FaceFlash) -> float:
    """The vapour fraction: the amount on vapour-like slots over the total."""
    total = sum(sum(s.n) for s in found.slots)
    on = sum(
        sum(s.n) for s, c in zip(found.slots, found.characters, strict=True) if c == "vapour_like"
    )
    return on / total


def _rel(value: float, expected: float) -> float:
    return abs(value - expected) / abs(expected)


def _a5_misses(found: FaceFlash, case: Mapping[str, Any]) -> list[str]:
    """X09.A5's grade of a PH1 answer: the misses (empty is a pass)."""
    misses = []
    if found.characters != ("liquid_like", "vapour_like"):
        misses.append(f"phases {found.characters}")
    if _rel(found.temperature, _f(case["T_K"])) > REL:
        misses.append(f"T {found.temperature!r}")
    if abs(_vapour(found) - _f(case["beta"])) > ABS_BETA:
        misses.append(f"beta {_vapour(found)!r}")
    return misses


# -- A1 -----------------------------------------------------------------------------------------


def test_x09_a1_no_saturation_above_the_critical_point(nh3_face, x09_reference) -> None:
    with pytest.raises(FlashRefusedError) as by_p:
        _pbeta(nh3_face, 1.5e7, 0.0)
    assert by_p.value.coded.code == "saturation_absent"
    assert dict(by_p.value.coded.params) == {"component": "NH3", "variable": "P"}
    with pytest.raises(FlashRefusedError) as by_t:
        _tbeta(nh3_face, 420.0, 0.0)
    assert by_t.value.coded.code == "saturation_absent"
    assert dict(by_t.value.coded.params) == {"component": "NH3", "variable": "T"}
    # below the critical point the same forms answer
    sat = x09_reference["saturation"]
    assert _rel(_pbeta(nh3_face, 5e6, 0.0)[0].temperature, _f(sat["SAT-P3"]["T_K"])) <= REL
    assert _rel(_tbeta(nh3_face, 380.0, 0.0)[0].pressure, _f(sat["SAT-T3"]["P_Pa"])) <= REL


# -- A2, A3 -------------------------------------------------------------------------------------


@pytest.mark.parametrize("state", ["SAT-P1", "SAT-P2", "SAT-P3"])
def test_x09_a2_pbeta_saturation_temperature(nh3_face, x09_reference, state) -> None:
    sat = x09_reference["saturation"][state]
    bubble, _ = _pbeta(nh3_face, _f(sat["P_Pa"]), 0.0)
    dew, _ = _pbeta(nh3_face, _f(sat["P_Pa"]), 1.0)
    for found in (bubble, dew):
        assert _rel(found.temperature, _f(sat["T_K"])) <= REL
        assert found.pressure == _f(sat["P_Pa"])
    assert _rel(bubble.temperature, dew.temperature) <= IDENTITY
    assert bubble.characters == ("liquid_like",) and dew.characters == ("vapour_like",)
    assert bubble.incipient is not None and dew.incipient is not None


@pytest.mark.parametrize("state", ["SAT-T1", "SAT-T2", "SAT-T3"])
def test_x09_a3_tbeta_saturation_pressure(nh3_face, x09_reference, state) -> None:
    sat = x09_reference["saturation"][state]
    bubble, _ = _tbeta(nh3_face, _f(sat["T_K"]), 0.0)
    dew, _ = _tbeta(nh3_face, _f(sat["T_K"]), 1.0)
    for found in (bubble, dew):
        assert _rel(found.pressure, _f(sat["P_Pa"])) <= REL
        assert found.temperature == _f(sat["T_K"])
    assert _rel(bubble.pressure, dew.pressure) <= IDENTITY


def test_x09_a2_liquid_like_mirrors_vapour_like(nh3_face) -> None:
    """DECISION X09-WO2-1: β of the liquid-like roots is 1 − β of the vapour-like ones."""
    by_liquid, _ = _flash(nh3_face, "PBETA", 1e6, 0.25, phase="liquid_like")
    by_vapour, _ = _pbeta(nh3_face, 1e6, 0.75)
    assert by_liquid.temperature == by_vapour.temperature
    assert [s.n for s in by_liquid.slots] == [s.n for s in by_vapour.slots]


# -- A4 -----------------------------------------------------------------------------------------


@pytest.mark.parametrize("state", ["TP1", "TP2", "TP3", "TP4", "TP5"])
def test_x09_a4_tp_states(nh3_face, x09_reference, state) -> None:
    case = x09_reference["tp"][state]
    t, p = _f(case["T_K"]), _f(case["P_Pa"])
    found, _ = _flash(nh3_face, "TP", p, t)
    assert len(found.slots) == 1
    values = nh3_face.evaluate("FLUID", np.array([t]), np.array([p]), np.array([[1.0]]))
    roots = int(np.count_nonzero(values.present[:, 0]))
    assert roots == case["nroots"]
    slot = found.slots[0]
    if roots == 1:
        assert slot.root == 0
    else:
        assert slot.root == (0 if case["phase"] == "LIQUID" else roots - 1)
        assert found.characters == (
            ("liquid_like",) if case["phase"] == "LIQUID" else ("vapour_like",)
        )
    assert _rel(found.v[0], _f(case["v_m3_mol"])) <= REL
    ln_phi = float(values.ln_phi.value[slot.root, 0, 0])
    assert abs(ln_phi - _f(case["lnphi_NH3"])) <= ABS_LN_PHI


# -- A5-A9 --------------------------------------------------------------------------------------


def test_x09_a5_ph1_letdown_into_the_dome(nh3_face, x09_reference) -> None:
    case = x09_reference["spec"]["PH1"]
    found, _ = _spec(nh3_face, case)
    assert _a5_misses(found, case) == []
    for slot in found.slots:  # pure NH3: on this face the one amount; A11 checks the zeros
        assert len(slot.n) == 1 and slot.n[0] > 0.0


@pytest.mark.parametrize(
    ("state", "phase"), [("PH2", "liquid_like"), ("PH3", "vapour_like"), ("PS1", "vapour_like")]
)
def test_x09_a6_a7_a8_one_phase(nh3_face, x09_reference, state, phase) -> None:
    case = x09_reference["spec"][state]
    found, _ = _spec(nh3_face, case)
    assert found.characters == (phase,)
    assert _rel(found.temperature, _f(case["T_K"])) <= REL


def test_x09_a9_ps2_expander_into_the_dome(nh3_face, x09_reference) -> None:
    case = x09_reference["spec"]["PS2"]
    found, _ = _spec(nh3_face, case)
    assert found.characters == ("liquid_like", "vapour_like")
    assert _rel(found.temperature, _f(case["T_K"])) <= REL
    assert abs(_vapour(found) - _f(case["beta"])) <= ABS_BETA


# -- A10 ----------------------------------------------------------------------------------------


def test_x09_a10_route_and_budget(nh3_face, x09_reference) -> None:
    """A2, A3, A5-A9's flashes take the route (`pure_saturation` recorded, no "set change at"
    bisection) within 20 face evaluations each from a cold start; the counts print with `-s`."""
    runs: dict[str, tuple[FaceFlash, int]] = {}
    for state, sat in x09_reference["saturation"].items():
        for beta in (0.0, 1.0):
            run = _pbeta if state.startswith("SAT-P") else _tbeta
            fixed = _f(sat["P_Pa"] if state.startswith("SAT-P") else sat["T_K"])
            runs[f"{state} beta={beta:g}"] = run(nh3_face, fixed, beta)
    for state, case in x09_reference["spec"].items():
        runs[state] = _spec(nh3_face, case)
    assert len(runs) == 17
    print("\nX09.A10 face evaluations (cold start, budget 20):")
    for state, (found, calls) in runs.items():
        print(f"  {state}: {calls}")
        assert any(r.startswith("pure_saturation(") for r in found.records), found.records
        assert not any("set change at" in r for r in found.records), found.records
    over = {state: calls for state, (_, calls) in runs.items() if calls > BUDGET}
    assert not over, over


# -- A11 ----------------------------------------------------------------------------------------


def test_x09_a11_five_component_face_equals_one_component(
    nh3_face, five_face, x09_reference
) -> None:
    sat = x09_reference["saturation"]["SAT-P2"]
    tp3 = x09_reference["tp"]["TP3"]
    spec = x09_reference["spec"]
    pairs = [
        (_pbeta(nh3_face, _f(sat["P_Pa"]), 0.0)[0], _pbeta(five_face, _f(sat["P_Pa"]), 0.0)[0]),
        (
            _flash(nh3_face, "TP", _f(tp3["P_Pa"]), _f(tp3["T_K"]))[0],
            _flash(five_face, "TP", _f(tp3["P_Pa"]), _f(tp3["T_K"]))[0],
        ),
        (_spec(nh3_face, spec["PH1"])[0], _spec(five_face, spec["PH1"])[0]),
        (_spec(nh3_face, spec["PS2"])[0], _spec(five_face, spec["PS2"])[0]),
    ]
    for one, five in pairs:
        assert _rel(five.temperature, one.temperature) <= IDENTITY
        assert _rel(five.pressure, one.pressure) <= IDENTITY
        assert abs(_vapour(five) - _vapour(one)) <= IDENTITY
        assert five.characters == one.characters
        slots = [*five.slots, *([five.incipient] if five.incipient is not None else [])]
        for slot in slots:
            assert all(a == 0.0 for i, a in enumerate(slot.n) if i != NH3), slot.n
            assert slot.n[NH3] > 0.0


# -- A17 ----------------------------------------------------------------------------------------


def test_x09_a17_negative_control_is_graded_failure(nh3_face, x09_reference) -> None:
    """PH1 from an inlet 0.5 K warmer (253.65 K): A5's grade is a failure on β, never a pass."""
    case = x09_reference["spec"]["PH1"]
    found, _ = _spec(nh3_face, case, inlet_t=253.65)
    misses = _a5_misses(found, case)
    assert any(m.startswith("beta ") for m in misses), misses
    assert 1e-3 < _vapour(found) - _f(case["beta"]) < 3e-3  # about 1.7e-3 (§7)


# -- the route against the core's bracket (not a registered assertion) ---------------------------


@pytest.mark.parametrize("state", ["PH1", "PH2", "PH3", "PS1", "PS2"])
def test_x09_route_agrees_with_the_core_bracket(
    nh3_face, x09_reference, state, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The route and the core's bracket (`_bracketed`, FL1's early union; the route switched off)
    are two solvers on one face: the same phases, T within 1e-10 relative, β within 1e-10. The
    bracket's evaluation count is registration finding F6's cost, printed with `-s`."""
    case = x09_reference["spec"][state]
    route, by_route = _spec(nh3_face, case)
    monkeypatch.setattr(multiphase, "_PURE_SATURATION", False)
    core, by_core = _spec(nh3_face, case)
    assert not any(r.startswith("pure_saturation(") for r in core.records)
    print(f"\n{state}: route {by_route} evaluations, core bracket {by_core}")
    assert core.characters == route.characters
    assert _rel(core.temperature, route.temperature) <= 1e-10
    assert abs(_vapour(core) - _vapour(route)) <= 1e-10
