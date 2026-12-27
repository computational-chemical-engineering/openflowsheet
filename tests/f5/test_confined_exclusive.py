"""F5-W5: E-F5-8, ADR 0064 D6 both ways on Q4.A10's fixture (`x08_methods.ConfinedWaterMethod`).

**(a) Default** (no declaration): the confined `FLUID(water)` and the unconfined `FLUID` (the
ideal gas) are both admitted and the test decides by Gibbs energy. At 380 K, 1e5 Pa (above the
fixture's normal boiling point) the state {FLUID(water)} at pure water fails: the unconfined
witness at w = (1, 0) has tm = ln P − ln P_sat(380 K) = −0.249 346 671 252 699, and the flash of
pure water opens FLUID. **(b) `confined_exclusive: [water]`**: FLUID omits `near_pure[water]`, no
FLUID slot or trial end whose largest mole fraction is water is a witness or opened, and every
pass is `local` with limitation `confined_exclusion(water)`: the same state passes, pure water
flashes to {FLUID(water)}, and Q4.A10's states keep their signatures with claim `local` (`exact`
by default). A declared name outside the components is refused `component_unknown`; a feed whose
only holder would be an excluded FLUID slot is refused (DECISION F5-W5-3).

Mutation controls: (a) the exclusion forced on the default face makes the failing state pass;
(b) the witness filter or the trial omission removed brings the witness or the trial back.
"""

from __future__ import annotations

import importlib
import math
import sys
from pathlib import Path
from typing import Final

import numpy as np
import pytest

from openflowsheet.material.phase_id import PhaseId, render_phase_set
from openflowsheet.phase import exclusion
from openflowsheet.phase.multiphase import Slot, claimed_face, flash_face
from openflowsheet.phase.multiphase import test_set as stability_of
from openflowsheet.phase.stability import TangentPlaneReport
from openflowsheet.phase.types import FlashRefusedError

sys.path.insert(0, str(Path(__file__).resolve().parent))

import x08_methods as xm  # noqa: E402

#: Q4.A10's constants, restated from the ruling.
R: Final = 8.314462618
L: Final = 40650.0
P: Final = 1e5
T_D: Final = 1.0 / (1.0 / 373.15 - (R / L) * math.log(1e4 / 101325.0))
#: Above the fixture's boiling point at P (372.78 K): the ideal gas is the lower-Gibbs water.
T_HOT: Final = 380.0
WATER: Final = PhaseId("FLUID", "water", 1)
#: The modules (the package re-exports a function named `stability`).
STABILITY: Final = importlib.import_module("openflowsheet.phase.stability")
TRIALS: Final = importlib.import_module("openflowsheet.phase.trials")
FLUID: Final = PhaseId("FLUID", None, 1)
LIMITATION: Final = "confined_exclusion(water)"


def _method(declared: bool) -> xm.ConfinedWaterMethod:
    return xm.ConfinedWaterMethod(exclusive=("water",) if declared else ())


def _confined_state(declared: bool) -> TangentPlaneReport:
    """The test of {FLUID(water)} at pure water, T_HOT, P."""
    water = Slot(WATER, "FLUID(water)", 0, (1.0, 0.0))
    return stability_of(_method(declared), [water], T_HOT, P)


def _tm_closed() -> float:
    """tm of the ideal-gas pure water against the confined liquid: ln P − ln P_sat(T_HOT)."""
    ln_psat = math.log(101325.0) - (L / R) * (1.0 / T_HOT - 1.0 / 373.15)
    return math.log(P) - ln_psat


def _q4_a10(declared: bool, dt: float) -> tuple[str, TangentPlaneReport]:
    found = flash_face(_method(declared), (0.1, 0.9), "TP", P, T_D + dt, xm.CW_M)
    return render_phase_set(found.signature), found.stability


def test_e_f5_8_a_default_unconfined_witness_fails() -> None:
    report = _confined_state(False)
    assert report.result == "fail"
    assert report.witness is not None
    witness = report.witness
    print(f"\nE-F5-8 (a): {witness.model} witness w = {witness.w}, tm = {witness.tm!r}")
    assert (witness.model, witness.w) == ("FLUID", (1.0, 0.0))
    assert abs(witness.tm - _tm_closed()) <= 1e-12
    assert abs(witness.tm - -0.249346671252699) <= 1e-12
    pure = flash_face(_method(False), (1.0, 0.0), "TP", P, T_HOT, xm.CW_M)
    assert pure.signature == (FLUID,)
    assert (pure.stability.result, pure.stability.claim_level) == ("pass", "exact")


@pytest.mark.parametrize(("dt", "signature"), [(-0.01, "FLUID+FLUID(water)"), (0.01, "FLUID")])
def test_e_f5_8_a_default_q4_a10_unchanged(dt: float, signature: str) -> None:
    rendered, report = _q4_a10(False, dt)
    assert rendered == signature
    assert (report.result, report.claim_level, report.limitation) == ("pass", "exact", None)
    assert ("near_pure[water]", "FLUID") in [(o.trial, o.model) for o in report.trials]


def test_e_f5_8_b_declared_no_unconfined_witness() -> None:
    report = _confined_state(True)
    print(f"\nE-F5-8 (b): {report.result}, claim {report.claim_level}, {report.limitation}")
    assert (report.result, report.witness) == ("pass", None)
    assert (report.claim_level, report.limitation) == ("local", LIMITATION)
    (end,) = report.trials  # the excluded end stays on the record
    assert (end.model, end.w) == ("FLUID", (1.0, 0.0))
    pure = flash_face(_method(True), (1.0, 0.0), "TP", P, T_HOT, xm.CW_M)
    assert pure.signature == (WATER,)  # no FLUID slot rich in water is opened
    assert (pure.stability.claim_level, pure.stability.limitation) == ("local", LIMITATION)


@pytest.mark.parametrize(("dt", "signature"), [(-0.01, "FLUID+FLUID(water)"), (0.01, "FLUID")])
def test_e_f5_8_b_declared_q4_a10_local(dt: float, signature: str) -> None:
    rendered, report = _q4_a10(True, dt)
    assert rendered == signature
    assert (report.result, report.claim_level, report.limitation) == ("pass", "local", LIMITATION)
    jobs = [(o.trial, o.model) for o in report.trials]
    assert ("near_pure[water]", "FLUID") not in jobs
    assert ("near_pure[N2]", "FLUID") in jobs


def test_e_f5_8_b_refusals() -> None:
    with pytest.raises(FlashRefusedError) as unknown:
        flash_face(xm.ConfinedWaterMethod(exclusive=("ice",)), (0.1, 0.9), "TP", P, 300.0, xm.CW_M)
    assert unknown.value.coded.as_document() == {
        "code": "component_unknown",
        "params": {"component": "ice"},
    }
    with pytest.raises(FlashRefusedError) as opening:  # only FLUID holds N2; water leads the feed
        flash_face(_method(True), (0.6, 0.4), "TP", P, 400.0, xm.CW_M)
    assert opening.value.coded.params["construct"] == "flash_face:confined_exclusive_opening"


def test_e_f5_8_a_mutation_exclusion_forced(monkeypatch: pytest.MonkeyPatch) -> None:
    """(a)'s control: the exclusion applied without a declaration hides the witness."""
    monkeypatch.setattr(exclusion, "declared", lambda face: np.array([True, False]))
    report = _confined_state(False)
    assert (report.result, report.limitation) == ("pass", LIMITATION)


def test_e_f5_8_b_mutation_filter_removed(monkeypatch: pytest.MonkeyPatch) -> None:
    """(b)'s control: without the witness filter the excluded FLUID witness fails the point;
    without the trial omission `near_pure[water]` runs on FLUID."""
    monkeypatch.setattr(STABILITY, "_admitted", lambda face, o, r: (list(o), tuple(r)))
    report = _confined_state(True)
    assert report.result == "fail"
    assert report.witness is not None and report.witness.model == "FLUID"
    monkeypatch.setattr(TRIALS, "omits", lambda face, model, trial: False)
    _, q4 = _q4_a10(True, -0.01)
    assert ("near_pure[water]", "FLUID") in [(o.trial, o.model) for o in q4.trials]


def test_f5_w5b_a_water_led_warm_slot_is_dropped() -> None:
    """D6 opens no water-led FLUID slot, warm ones included: the flash is the cold one."""
    z = (0.1, 0.9)
    for dt, admitted in ((-0.01, True), (0.01, False)):
        cold = flash_face(_method(True), z, "TP", P, T_D + dt, xm.CW_M)
        led = Slot(FLUID, "FLUID", 0, (0.9, 0.1))
        for warm in ([led], [led, Slot(WATER, "FLUID(water)", 0, (1.0, 0.0))]):
            found = flash_face(_method(True), z, "TP", P, T_D + dt, xm.CW_M, warm=warm)
            print(f"\nwarm {len(warm)}, dt {dt}: {render_phase_set(found.signature)}")
            assert found.signature == cold.signature == ((FLUID, WATER) if admitted else (FLUID,))
            assert found.slots == cold.slots and found.records == cold.records
    kept = [Slot(FLUID, "FLUID", 0, z), led]
    found = flash_face(_method(True), z, "TP", P, T_D + 0.01, xm.CW_M, warm=kept)
    assert found.signature == (FLUID,)  # the admissible warm slot is kept
    default = flash_face(_method(False), z, "TP", P, T_D - 0.01, xm.CW_M, warm=[led])
    assert default.signature == (FLUID, WATER)


def test_f5_w5b_a_converged_forbidden_slot_is_refused() -> None:
    """MG's miscibility gap with MA declared: the MB-rich witness opens a slot, and the solve
    moves the MB-led feed's slot to the MA-rich phase, which D6 forbids: a typed end."""
    default = flash_face(xm.mg(), (0.45, 0.55), "TP", P, 300.0, xm.MG_M)
    assert sorted(int(np.argmax(s.n)) for s in default.slots) == [0, 1]
    face = xm.mg()
    face.confined_exclusive = ("MA",)  # type: ignore[attr-defined]
    with pytest.raises(FlashRefusedError) as refused:
        flash_face(face, (0.45, 0.55), "TP", P, 300.0, xm.MG_M)
    assert refused.value.coded.as_document() == {
        "code": "construct_unavailable",
        "params": {"construct": "flash_face:confined_exclusive_slot", "foundation": "design-lane"},
    }
    # a claimed state (ADR 0081 D2) opens as it is; the verifier fails it
    claimed = claimed_face(face, default.slots, 300.0, P, (0, 1), xm.MG_M)
    assert len(claimed.slots) == 2
