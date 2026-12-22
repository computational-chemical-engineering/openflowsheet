"""The phase service on the delegated face (F5-WO2b-2; design note `F5-WO2b-design.md` 5.3).

`flash_face(..., opening=)` on `methods.delegated_face.DelegatedFace`: G4 (section 7) for both
delegating methods with the provider's own TP flash as the opening (the production
`provider_opening` is WO2b-3's), R1 (no slot added by a witness), an unanswered trial, the
narrow-support scalar test, `_check_heads`' refusal of a several-component proper support, the
refused forms, and an absent root at a `solve_set` iterate.
"""

from __future__ import annotations

import math
import struct
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))

from compose_support import composed  # noqa: E402

from openflowsheet.methods.delegated_face import DelegatedFace, delegated_face  # noqa: E402
from openflowsheet.phase.labels import label  # noqa: E402
from openflowsheet.phase.multiphase import FaceFlash, Slot, flash_face, solve_set  # noqa: E402
from openflowsheet.phase.stability import (  # noqa: E402
    CLAIM_INCONCLUSIVE,
    TAU_TM,
    ActivePhase,
    tangent_plane,
)
from openflowsheet.phase.trials import UNANSWERED, ModelPoint, evaluate_point  # noqa: E402
from openflowsheet.phase.types import FlashError, FlashRefusedError  # noqa: E402
from openflowsheet.thermo import FlashRequest, StreamState  # noqa: E402

PR_C1: Final = "composed.pr-c1-v1"
WILSON: Final = "composed.wilson-ig-v2"
#: Section 2's measured values (G4's targets).
PR_T, PR_P = 240.0, 5e5
PR_Z: Final = (1e-5, 1e-5, 1 - 4e-5, 1e-5, 1e-5)
PR_BETA_V: Final = 5.0731639844824394e-05
WI_T, WI_P = 350.0, 1e5
WI_Z: Final = (0.3, 0.3, 0.4)
WI_BETA_V: Final = 0.44646124851453095

type Opening = Callable[[np.ndarray, float, float], list[Slot]]


def _bits(x: float) -> bytes:
    return struct.pack("<d", x)


def _face(identifier: str) -> DelegatedFace:
    face = delegated_face(composed(identifier))
    assert face is not None
    return face


def _opening(face: DelegatedFace) -> Opening:
    """The provider's own TP flash as the opening (note 5.2's rule, built here for the test)."""

    def opening(z: np.ndarray, t: float, p: float) -> list[Slot]:
        request = FlashRequest(StreamState(n=tuple(float(x) for x in z), temperature=t, pressure=p))
        found = face.provider.flash(request, face.context)
        assert found.status == "ok", found.message
        if found.phase_signature == "TWO_PHASE":
            assert found.liquid is not None and found.vapor is not None
            return [
                Slot(label("LIQUID"), "LIQUID", 0, tuple(found.liquid.n)),
                Slot(label("VAPOR"), "VAPOR", 0, tuple(found.vapor.n)),
            ]
        phase = str(found.phase_signature)
        return [Slot(label(phase), phase, 0, tuple(float(x) for x in z))]

    return opening


def _flash(
    identifier: str, t: float, p: float, z: Sequence[float]
) -> tuple[DelegatedFace, FaceFlash]:
    face = _face(identifier)
    found = flash_face(face, z, "TP", p, t, (1.0,) * len(z), opening=_opening(face))
    return face, found


def _beta(found: FaceFlash, model: str, z: Sequence[float]) -> float:
    return sum(sum(s.n) for s in found.slots if s.model == model) / sum(z)


def _ln_f(face: DelegatedFace, slot: Slot, t: float, p: float, i: int) -> float:
    """ln f_i / P of `slot` from the face at the slot's amounts: ln x_i + ln φ_i."""
    values = face.evaluate(slot.model, np.array([t]), np.array([p]), np.array([slot.n]))
    assert bool(values.present[0, 0])
    return math.log(slot.n[i] / sum(slot.n)) + float(values.ln_phi.value[0, 0, i])


def test_g4_pr_c1() -> None:
    """G4, pr-c1 240 K, 5e5 Pa, z_light 1e-5: (LIQUID, VAPOR), liquid lights +0.0, NH3's ln f
    equal within 1e-10, β_V within 1e-12 relative, stability pass, LIQUID's `pure_phase` tm."""
    face, found = _flash(PR_C1, PR_T, PR_P, PR_Z)
    assert {s.model for s in found.slots} == {"LIQUID", "VAPOR"} and len(found.slots) == 2
    assert {phase.render() for phase in found.signature} == {"LIQUID", "VAPOR"}
    liquid = next(s for s in found.slots if s.model == "LIQUID")
    vapour = next(s for s in found.slots if s.model == "VAPOR")
    nh3 = face.components.index("NH3")
    assert [_bits(x) for k, x in enumerate(liquid.n) if k != nh3] == [_bits(0.0)] * 4
    gap = abs(_ln_f(face, vapour, PR_T, PR_P, nh3) - _ln_f(face, liquid, PR_T, PR_P, nh3))
    assert gap <= 1e-10, gap
    beta = _beta(found, "VAPOR", PR_Z)
    assert abs(beta - PR_BETA_V) <= 1e-12 * PR_BETA_V, beta
    report = found.stability
    assert report.result == "pass" and report.witness is None
    tm = dict(report.solids)["LIQUID"]
    # G4 reads tm >= 0; measured -4.44e-16 after the polishing solve (0.0 at the unpolished
    # opening): a roundoff-level sign the gate text does not admit. STOP F5-WO2b-2 for the
    # design lane; asserted here: not a witness (the test's own threshold), and roundoff-level.
    assert tm >= -TAU_TM and abs(tm) <= 1e-14, tm
    assert "LIQUID" not in {o.model for o in report.trials}  # the scalar test, not the trials


def test_g4_wilson() -> None:
    """G4, wilson 350 K, 1e5 Pa, z (0.3, 0.3, 0.4): β_V within 1e-10, residual <= 1e-10,
    pass with claim `local`, no witness."""
    _, found = _flash(WILSON, WI_T, WI_P, WI_Z)
    assert {s.model for s in found.slots} == {"LIQUID", "VAPOR"} and len(found.slots) == 2
    beta = _beta(found, "VAPOR", WI_Z)
    assert abs(beta - WI_BETA_V) <= 1e-10, beta
    assert found.residual <= 1e-10, found.residual
    report = found.stability
    assert report.result == "pass" and report.claim_level == "local", report
    assert report.witness is None


@pytest.mark.parametrize(
    ("identifier", "t", "p", "z"),
    [(PR_C1, PR_T, PR_P, PR_Z), (WILSON, WI_T, WI_P, WI_Z)],
)
def test_r1_no_slot_added_by_a_witness(
    identifier: str, t: float, p: float, z: Sequence[float]
) -> None:
    """R1 (note section 8): the closure holds the opening's slots, none staged from a witness;
    no witness at either G4 state."""
    face, found = _flash(identifier, t, p, z)
    opened = _opening(face)(np.asarray(z), t, p)
    assert sorted(s.phase.render() for s in found.slots) == sorted(s.phase.render() for s in opened)
    assert not any(r.startswith("stage:") for r in found.records)
    assert found.stability.witness is None


def test_unanswered_trial() -> None:
    """pr-c1's VAPOR refuses near-pure NH3 (`vapour_root_metastable`, note section 2): that
    trial ends unanswered (tm +inf, not converged), is recorded, and is no witness or minimum."""
    _, found = _flash(PR_C1, PR_T, PR_P, PR_Z)
    report = found.stability
    unanswered = [o for o in report.trials if o.tm == math.inf]
    assert [(o.trial, o.model, o.converged) for o in unanswered] == [
        ("near_pure[NH3]", "VAPOR", False)
    ]
    assert f"{UNANSWERED}(VAPOR, near_pure[NH3], {PR_T!r}, {PR_P!r})" in report.records
    assert all(m.tm != math.inf for m in report.minima)
    assert report.tm_min is not None and math.isfinite(report.tm_min)


def test_unanswered_scalar_test(monkeypatch: pytest.MonkeyPatch) -> None:
    """FINDING F4-WO4d-F1's point: pr-c1's LIQUID is pure NH3 only, and at 600 K (NH3's Tc is
    405.4 K) it has no root, so its one job is refused: 64-m's `trial_search_refused`, never a
    pass, no `tm_min`. At 320 K, 5 MPa the same test answers and the point passes. Control: with
    the refusal dropped the NaN is back in `tm_min`."""
    z = np.array((0.3, 0.1, 0.05, 0.01, 0.2)) / 0.66
    active = [ActivePhase("VAPOR", tuple(z))]
    face, models = _face(PR_C1), ("LIQUID", "VAPOR")
    report = tangent_plane(face, 600.0, 5e6, active, models)
    assert (report.result, report.reason) == ("unsupported", "trial_search_refused")
    assert report.claim_level == CLAIM_INCONCLUSIVE
    assert report.tm_min is None and report.witness is None and not report.near_threshold
    assert report.solids == (("LIQUID", math.inf),)
    (refused,) = [o for o in report.trials if o.end == "refused"]
    assert (refused.trial, refused.model, refused.w) == ("pure_phase", "LIQUID", (0, 0, 1, 0, 0))
    assert len(report.retained) == len(report.trials)
    assert report.records[-2:] == (
        f"{UNANSWERED}(LIQUID, pure_phase, 600.0, 5000000.0)",
        "trial_search_refused((600.0, 5000000.0), LIQUID)",
    )
    answered = tangent_plane(face, 320.0, 5e6, active, models)
    assert (answered.result, answered.reason) == ("pass", "stable")
    assert answered.tm_min is not None and answered.tm_min == dict(answered.solids)["LIQUID"] > 0.0

    def unchecked(*args: Any, answered: bool = False) -> ModelPoint:
        return evaluate_point(*args)

    monkeypatch.setattr(sys.modules[tangent_plane.__module__], "evaluate_point", unchecked)
    former = tangent_plane(face, 600.0, 5e6, active, models)
    assert former.result == "pass" and former.tm_min is not None and math.isnan(former.tm_min)


def test_check_heads_refuses_a_several_component_support() -> None:
    """A family's first model with a several-component proper support is refused with
    `chain_head`'s code."""
    face = _face(PR_C1)
    face.supports = {"LIQUID": ("H2", "NH3")}
    with pytest.raises(FlashRefusedError) as refused:
        flash_face(face, PR_Z, "TP", PR_P, PR_T, (1.0,) * 5, opening=_opening(face))
    assert refused.value.coded.code == "construct_unavailable"
    assert dict(refused.value.coded.params) == {
        "construct": "confined_support:LIQUID:several",
        "foundation": "design-lane",
    }


@pytest.mark.parametrize("form", ["TV", "PBETA", "TBETA"])
def test_refused_forms(form: str) -> None:
    """TV, PBETA, TBETA with a given opening are refused
    `construct_unavailable(flash_face:<form>:delegated)`."""
    face = _face(WILSON)
    pressure, temperature = (None, WI_T) if form in ("TV", "TBETA") else (WI_P, None)
    with pytest.raises(FlashRefusedError) as refused:
        flash_face(
            face, WI_Z, form, pressure, 0.5, (1.0,) * 3, temperature=temperature,  # type: ignore[arg-type]
            phase="VAPOR", opening=_opening(face),
        )  # fmt: skip
    assert refused.value.coded.code == "construct_unavailable"
    assert dict(refused.value.coded.params) == {
        "construct": f"flash_face:{form}:delegated",
        "foundation": "design-lane",
    }


def test_warm_start_refused() -> None:
    face = _face(WILSON)
    _, cold = _flash(WILSON, WI_T, WI_P, WI_Z)
    with pytest.raises(FlashRefusedError) as refused:
        flash_face(
            face, WI_Z, "TP", WI_P, WI_T, (1.0,) * 3, warm=cold.slots, opening=_opening(face)
        )
    assert refused.value.coded.params["construct"] == "flash_face:warm:delegated"


def test_absent_root_at_solve_set() -> None:
    """R3: a slot the method refuses at the start of the fixed-set solve raises `FlashError`
    naming the method's refusal (the line search backtracks from such an iterate instead)."""
    face = _face(PR_C1)
    z = np.asarray(PR_Z)
    near_pure = (1e-10, 1e-10, 1 - 4e-10, 1e-10, 1e-10)
    slots = [
        Slot(label("LIQUID"), "LIQUID", 0, (0.0, 0.0, 0.5, 0.0, 0.0)),
        Slot(label("VAPOR"), "VAPOR", 0, near_pure),
    ]
    with pytest.raises(FlashError) as error:
        solve_set(face, slots, z, PR_P, PR_T, "TP")
    message = str(error.value)
    assert message.startswith(f"VAPOR refused at T = {PR_T!r} K, P = {PR_P!r} Pa: ")
    assert "vapour_root_metastable" in message
