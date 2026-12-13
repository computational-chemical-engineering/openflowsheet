"""F5-W2a5: Q4.A10, the confined phase `FLUID(water)` (`docs/roadmap/foundation-rulings.md` Q4.R8,
Q4.A10, Q5.R2).

**Q4.A10** on the synthetic `single` method `x08_methods.ConfinedWaterMethod` (the ideal gas as its
fluid model, a confined pure-water liquid with f_w = P_sat(T)); feed water 0.1, N2 0.9 mol at
1e5 Pa. The water phase renders `FLUID(water)`, never `FLUID.k`; its N2 amount is +0.0 bitwise;
its test against the feed is tm_w = ln P_sat(T) − ln(z_w P), claim `exact`, within 1e-12 of that
closed form at T_d ∓ 0.01 K, where it is ∓4.862e-4; the point is {FLUID, FLUID(water)} below T_d
and {FLUID} above. T_d = 317.103 397 758 K (1/T_d = 1/373.15 − (R/40 650) ln(1e4/101 325)) is
found within 1e-9 K by bisection on the flash's phase count, each flash warm-started from the last
two-phase closure (the attempt's slots, as a path continues; DECISION F5-W2a5-4). A cold flash's
count changes τ_tm/(dtm_w/dT) = 2.06e-7 K below T_d instead (finding F5-W2a5-5, pinned here).

Mutation control: the same water model declared unconfined (support {water, N2}) never renders
`FLUID(water)`: it is a second unconfined model of FLUID, which Q4.R8 does not allow, so the flash
and `candidates_of` refuse it (DECISION F5-W2a5-6); declared confined, `candidates_of` gives
{FLUID, FLUID(water)}.
"""

from __future__ import annotations

import math
import struct
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Final

import pytest

from openflowsheet.material.phase_id import PhaseId, render_phase_set
from openflowsheet.methods.description import PhaseModel
from openflowsheet.phase.labels import candidates_of, label
from openflowsheet.phase.multiphase import FaceFlash, Slot, flash_face
from openflowsheet.phase.multiphase import test_set as stability_of
from openflowsheet.phase.stability import TAU_TM

sys.path.insert(0, str(Path(__file__).resolve().parent))

import x08_methods as xm  # noqa: E402

#: Q4.A10's constants, restated from the ruling (not read from the method).
R: Final = 8.314462618
L: Final = 40650.0
Z: Final = (0.1, 0.9)
P: Final = 1e5
T_D: Final = 1.0 / (1.0 / 373.15 - (R / L) * math.log(1e4 / 101325.0))
WATER: Final = PhaseId("FLUID", "water", 1)


def _tm_closed(t: float) -> float:
    """tm_w = ln P_sat(T) − ln(z_w P), Q4.A10's closed form."""
    return math.log(101325.0) - (L / R) * (1.0 / t - 1.0 / 373.15) - math.log(Z[0] * P)


def _flash(t: float, warm: tuple[Slot, ...] | None = None) -> FaceFlash:
    return flash_face(xm.ConfinedWaterMethod(), Z, "TP", P, t, xm.CW_M, warm=warm)


def _bisect(warm_start: bool) -> tuple[float, float]:
    """The flash's phase-count boundary in [T_d − 0.01, T_d + 0.01], to adjacent doubles."""
    lo, hi = T_D - 0.01, T_D + 0.01
    warm = _flash(lo).slots
    while (mid := 0.5 * (lo + hi)) not in (lo, hi):
        found = _flash(mid, warm if warm_start else None)
        if len(found.signature) == 2:
            lo, warm = mid, found.slots
        else:
            hi = mid
    return lo, hi


def test_q4_a10_t_d_closed_form() -> None:
    assert abs(T_D - 317.103397758) <= 1e-9  # the ruling's printed value


@pytest.mark.parametrize("dt", [-0.01, 0.01])
def test_q4_a10_labels(dt: float) -> None:
    found = _flash(T_D + dt)
    if dt < 0.0:
        assert found.signature == (PhaseId("FLUID", None, 1), WATER)
        assert render_phase_set(found.signature) == "FLUID+FLUID(water)"
        assert found.records[0].startswith("stage: FLUID(water) from pure_phase")
        water = found.slots[found.signature.index(WATER)]
        assert water.model == "FLUID(water)"
        assert struct.pack("<d", water.n[1]) == struct.pack("<d", 0.0)  # +0.0 bitwise
        assert found.characters == ("vapour_like", "liquid_like")
    else:
        assert found.signature == (PhaseId("FLUID", None, 1),)
    assert not any(p.family == "FLUID" and p.qualifier is None and p.ordinal > 1
                   for p in found.signature)  # fmt: skip
    assert label("FLUID(water)") == WATER
    assert label("FLUID(water).2") == PhaseId("FLUID", "water", 2)


@pytest.mark.parametrize(("dt", "rounded"), [(-0.01, -4.862e-4), (0.01, 4.862e-4)])
def test_q4_a10_tm_w(dt: float, rounded: float) -> None:
    """The feed's test (the opening's single FLUID slot at n = z): Q5.R2's scalar test."""
    t = T_D + dt
    opening = Slot(PhaseId("FLUID", None, 1), "FLUID", 0, Z)
    report = stability_of(xm.ConfinedWaterMethod(), [opening], t, P)
    (model, tm), = report.solids  # fmt: skip
    assert model == "FLUID(water)"
    assert abs(tm - _tm_closed(t)) <= 1e-12
    assert abs(tm - rounded) <= 5e-8
    assert math.log10(abs(tm) / 1e-7) > 3.6  # 3.7 decades outside the band
    if dt < 0.0:
        assert report.result == "fail"
        assert report.witness is not None
        assert (report.witness.model, report.witness.trial) == ("FLUID(water)", "pure_phase")
        assert report.witness.w == (1.0, 0.0)
    else:
        assert (report.result, report.claim_level) == ("pass", "exact")


def test_q4_a10_boundary() -> None:
    """T_d by bisection on the warm-continued flash's phase count, within 1e-9 K (the τ_β
    removal of the vanishing water slot sets the boundary 1.85e-10 K below T_d)."""
    lo, hi = _bisect(warm_start=True)
    assert abs(0.5 * (lo + hi) - T_D) <= 1e-9


def test_q4_a10_cold_boundary_finding() -> None:
    """Finding F5-W2a5-5: a cold flash adds the water slot only at tm_w < −τ_tm, so its count
    changes τ_tm/(dtm_w/dT) below T_d, dtm_w/dT = L/(R T²)."""
    lo, hi = _bisect(warm_start=False)
    offset = TAU_TM / (L / (R * T_D**2))
    assert abs(0.5 * (lo + hi) - (T_D - offset)) <= 1e-9
    assert offset > 1e-7  # outside Q4.A10's 1e-9 K


def _described(water_support: tuple[str, ...]) -> SimpleNamespace:
    """A stand-in for a composed method: `candidates_of` reads `describe_method()`'s fluid model
    and phase models only."""
    models = (PhaseModel("FLUID", xm.CW_COMPONENTS), PhaseModel("FLUID", water_support))
    description = SimpleNamespace(fluid_model="single", phase_models=models)
    return SimpleNamespace(describe_method=lambda: description)


def test_q4_a10_mutation_unconfined() -> None:
    confined = candidates_of(_described(("water",)))  # type: ignore[arg-type]
    assert render_phase_set(confined) == "FLUID+FLUID(water)"
    with pytest.raises(ValueError, match="Q4.R8"):
        candidates_of(_described(xm.CW_COMPONENTS))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="Q4.R8") as refused:
        flash_face(xm.ConfinedWaterMethod(unconfined=True), Z, "TP", P, T_D - 0.01, xm.CW_M)
    assert "heads FLUID:" in str(refused.value)  # its support heads FLUID, not FLUID(water)
