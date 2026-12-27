"""F5-W5b: the verifier's half of E-F5-8 (ADR 0064 D6, D7) on Q4.A10's fixture.

The solver's states of `test_confined_exclusive.py` judged by `phase_check` and `audit_checks`:
{FLUID(water)} at pure water, 380 K, 1e5 Pa, and Q4.A10's states at T_d ∓ 0.01 K pass under
`confined_exclusive: [water]` as `local` with `confined_exclusion(water)` in the row; without the
declaration the first fails on FLUID's root, tm = ln P − ln P_sat(380 K). Controls: the
verifier's exclusion removed fails the declaring state (the omission removed brings
`near_pure[water]` back); a witness D6 does not bar (Margules MB-rich, and the confined liquid
itself below the dew point) still fails; an `exact` claim, an active water-led FLUID slot and
an unknown declared name each fail.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import x08_methods as xm  # noqa: E402
from test_confined_exclusive import LIMITATION, T_D, T_HOT, P, _tm_closed  # noqa: E402
from test_vs1_tpd_search import _claim, _provider  # noqa: E402

import openflowsheet.verify.phase_check as phase_check_module  # noqa: E402
import openflowsheet.verify.tpd_search as search_module  # noqa: E402
from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.phase.multiphase import flash_face  # noqa: E402
from openflowsheet.verify import CheckResult  # noqa: E402
from openflowsheet.verify.phase_check import (  # noqa: E402
    LOCAL_LIMITATION,
    audit_checks,
    phase_check,
)
from openflowsheet.verify.tpd_search import ClaimedPhase, scan, tpd_search  # noqa: E402

type Slots = list[tuple[str, int, tuple[float, ...]]]
PURE: Final[Slots] = [("FLUID(water)", 0, (1.0, 0.0))]
LOCAL: Final = f"{LOCAL_LIMITATION}; {LIMITATION}"
#: An MB-led feed inside MG's miscibility gap (T below both boiling points).
MG_T: Final = 300.0
MG_Z: Final = (0.45, 0.55)


def _face(declared: bool) -> xm.ConfinedWaterMethod:
    return xm.ConfinedWaterMethod(exclusive=("water",) if declared else ())


def _mg(*declared: str) -> Any:
    face = xm.mg()
    if declared:
        face.confined_exclusive = declared  # type: ignore[attr-defined]
    return face


def _rows(face: Any, t: float, slots: Slots, level: str) -> dict[str, CheckResult]:
    point, entry = _claim(face, "S", t, P, slots)
    entry = replace(entry, phase_stability=replace(entry.phase_stability, claim_level=level))
    checks = phase_check(_provider(face), point, entry, EvaluationContext("f5w5b", ""))
    return {c.id.rsplit(".", 1)[1]: c for c in checks}


def _audit(face: Any, t: float, slots: Slots) -> tuple[CheckResult, CheckResult]:
    return audit_checks(_provider(face), _claim(face, "S", t, P, slots)[0])


def _flashed(declared: bool, dt: float) -> Slots:
    found = flash_face(_face(declared), (0.1, 0.9), "TP", P, T_D + dt, xm.CW_M)
    return [(s.phase.render(), s.root, s.n) for s in found.slots]


def test_the_declaring_pure_state_passes() -> None:
    rows = _rows(_face(True), T_HOT, PURE, "local")
    row = rows["stability"]
    print(f"\ndeclared, 380 K: {row.result}, {row.reason}")
    assert row.result == "pass"
    assert row.reason.startswith(f"{LIMITATION}; excluded root[0] (tm* = -0.249346671252")
    assert {r.result for r in rows.values()} == {"pass", "not_applicable"}


def test_the_default_pure_state_fails() -> None:
    rows = _rows(_face(False), T_HOT, PURE, "exact")
    assert rows["stability"].result == "fail"
    tm = float(rows["stability"].reason.split("tm* = ")[1].split(")")[0])
    print(f"\ndefault, 380 K: {rows['stability'].reason}")
    assert abs(tm - _tm_closed()) <= 1e-12


@pytest.mark.parametrize("dt", [-0.01, 0.01])
def test_q4_a10_passes_both_ways(dt: float) -> None:
    slots = _flashed(True, dt)
    assert [s[0] for s in slots] == (["FLUID", "FLUID(water)"] if dt < 0.0 else ["FLUID"])
    for declared, level, reason in ((True, "local", LOCAL), (False, "exact", "stable")):
        rows = _rows(_face(declared), T_D + dt, slots, level)
        assert {r.result for r in rows.values()} <= {"pass", "not_applicable"}, rows
        assert (rows["stability"].result, rows["stability"].reason) == ("pass", reason)
    stability, grid = _audit(_face(True), T_D + dt, slots)
    assert (stability.result, stability.reason) == ("pass", LOCAL)
    assert grid.result == "pass" and grid.reason.endswith(f"excluded grid points, {LIMITATION}")
    plain = _audit(_face(False), T_D + dt, slots)
    assert [r.result for r in plain] == ["pass", "pass"]
    assert not any("confined_exclusion" in r.reason for r in plain)


def test_the_search_omits_and_records() -> None:
    claim = [ClaimedPhase("FLUID(water)", "FLUID(water)", 0, (1.0, 0.0))]
    found = tpd_search(_face(True), T_HOT, P, claim, 0)
    assert [(e.job, e.model, e.end) for e in found.ends] == [
        ("as_is[FLUID(water)]", "FLUID", "excluded"),  # on the record, no witness
        ("pure_phase[water]", "FLUID(water)", "stationary"),
    ]
    assert (found.result, found.witness, found.value) == ("pass", None, 0.0)
    plain = tpd_search(_face(False), T_HOT, P, claim, 0)
    assert (plain.result, plain.jobs) == (
        "fail",
        ("as_is[FLUID(water)]", "near_pure[water]", "pure_phase[water]"),
    )


def test_mutation_exclusion_or_omission_removed(monkeypatch: pytest.MonkeyPatch) -> None:
    claim = [ClaimedPhase("FLUID(water)", "FLUID(water)", 0, (1.0, 0.0))]
    never = lambda face, model, n: np.zeros(np.atleast_2d(np.asarray(n)).shape[0], bool)  # noqa: E731
    with monkeypatch.context() as patch:
        patch.setattr(phase_check_module, "barred", never)
        row = _rows(_face(True), T_HOT, PURE, "local")["stability"]
        assert row.result == "fail" and "root[0]" in row.reason
    with monkeypatch.context() as patch:
        patch.setattr(search_module, "barred", never)
        assert tpd_search(_face(True), T_HOT, P, claim, 0).result == "fail"
    monkeypatch.setattr(search_module, "omitted", lambda face, model, component: False)
    assert "near_pure[water]" in tpd_search(_face(True), T_HOT, P, claim, 0).jobs


def test_a_witness_not_led_by_the_declared_component_fails() -> None:
    slots: Slots = [("LIQUID", 0, MG_Z)]
    row = _rows(_mg("MA"), MG_T, slots, "local")["stability"]
    print(f"\nMG, MA declared: {row.reason}")
    assert row.result == "fail" and row.value is not None and row.value < -1e-3
    found = tpd_search(_mg("MA"), MG_T, P, [ClaimedPhase("LIQUID", "LIQUID", 0, MG_Z)], 0)
    assert found.witness is not None and found.witness.w[1] > found.witness.w[0]
    assert "excluded" in {e.end for e in found.ends}  # the MA-rich minimum
    assert ("near_pure[MA]", "LIQUID") not in {(e.job, e.model) for e in found.ends}
    stability, grid = _audit(_mg("MA"), MG_T, slots)
    assert (stability.result, grid.result) == ("fail", "fail")
    # the scan bars half its answered grid (led by MA, the tie w = 1/2 included)
    reference = ClaimedPhase("LIQUID", "LIQUID", 0, MG_Z)
    assert scan(_mg("MA"), MG_T, P, reference, ("LIQUID",)).excluded == 481
    assert scan(_mg("MB"), MG_T, P, reference, ("LIQUID",)).excluded == 480
    assert scan(_mg(), MG_T, P, reference, ("LIQUID",)).excluded == 0


def test_the_confined_witness_fails_below_the_dew_point() -> None:
    """D6 leaves water's rich phase to FLUID(water): the verifier tests that model itself."""
    row = _rows(_face(True), T_D - 5.0, [("FLUID", 0, (0.1, 0.9))], "local")["stability"]
    assert row.result == "fail" and "pure_phase[water] on FLUID(water)" in row.reason
    assert row.value is not None
    assert abs(row.value - (xm.ConfinedWaterMethod.ln_psat(T_D - 5.0) - np.log(1e4))) <= 1e-12


@pytest.mark.parametrize(("t", "slots"), [(T_HOT, PURE), (T_D + 0.01, None)])
def test_an_exact_claim_fails(t: float, slots: Slots | None) -> None:
    row = _rows(_face(True), t, slots or [("FLUID", 0, (0.1, 0.9))], "exact")["stability"]
    assert row.result == "fail" and "'exact' under confined_exclusion(water)" in row.reason


@pytest.mark.parametrize("x", [(1.0, 0.0), (0.6, 0.4), (0.5, 0.5)])
def test_an_active_water_led_fluid_slot_fails(x: tuple[float, float]) -> None:
    slots: Slots = [("FLUID", 0, x)]
    row = _rows(_face(True), 400.0, slots, "local")["stability"]
    assert row.result == "fail" and "active FLUID is led by water" in row.reason
    assert _rows(_face(False), 400.0, slots, "exact")["stability"].result == "pass"
    if x[1]:
        assert _audit(_face(True), 400.0, slots)[0].result == "fail"


def test_an_unknown_declared_name_fails() -> None:
    face = xm.ConfinedWaterMethod(exclusive=("ice",))
    row = _rows(face, T_D + 0.01, [("FLUID", 0, (0.1, 0.9))], "local")["stability"]
    assert row.result == "fail" and "'ice'" in row.reason
