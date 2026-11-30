"""Stability at C = 1: the scalar test, claim `exact` (ADR 0064 D2; LINE07-slice D-S3).

With one component every phase has x = 1, so ln f_p = ln φ_p + ln P and the tangent-plane
distance of a trial phase against the reference phase at the same (T, P) is the scalar
tm* = ln φ_trial − ln φ_ref. There is no trial composition to search, so the test is exact: a
candidate the method answers at (T, P) with tm* < 0 is a witness. The reference is the first active
phase in signature order; `active_tm_max` = max |tm*| of the other active phases taken as trials
is O-2's quantity (≤ 1e-10 at a converged equilibrium, E-F5-9). A candidate the method refuses at
(T, P) (outside the legacy guard's band a metastable phase is `phase_not_stable`) is the method's
admissibility decision (Q5.R5): it is recorded as unanswered and is not a witness.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.phase_id import PhaseId, PhaseSet
from openflowsheet.material.point_eval import evaluate_state
from openflowsheet.phase.types import CLAIM_EXACT, FlashError, StabilityReport

if TYPE_CHECKING:
    from openflowsheet.methods.compose import ComposedProvider

__all__ = ["TAU_TM", "TRIAL_SET_SCALAR", "stability"]

#: τ_tm (E-F5-3): |tm*| at or below it flags `near_threshold`.
TAU_TM: Final = 1e-8
#: The trial set of the one-component test (not a registered `stability_trial_set`).
TRIAL_SET_SCALAR: Final = "scalar-c1"


def stability(
    method: ComposedProvider,
    n: tuple[float, ...],
    temperature: float,
    pressure: float,
    active: PhaseSet,
    candidates: PhaseSet,
    context: EvaluationContext,
) -> StabilityReport:
    """The scalar test of `candidates` against `active` at (T, P). Raises `FlashError` when the
    method refuses an active phase there."""
    (component,) = [c for c, amount in zip(method.describe().components, n, strict=True) if amount]
    item = f"lnphi_{component}"
    if item not in method.describe().properties:
        raise FlashError(f"stability: {item} is not offered by the method")

    def ln_phi(phase: PhaseId) -> float | str:
        found = evaluate_state(method, phase.family, n, temperature, pressure, (item,), context)
        return found if isinstance(found, str) else float(found.values[item])

    reference = ln_phi(active[0])
    if isinstance(reference, str):
        raise FlashError(f"stability: {active[0].render()} refused: {reference}")
    active_tm = 0.0
    for phase in active[1:]:
        value = ln_phi(phase)
        if isinstance(value, str):
            raise FlashError(f"stability: {phase.render()} refused: {value}")
        active_tm = max(active_tm, abs(value - reference))
    tm_min: float | None = None
    witness: PhaseId | None = None
    unanswered: list[tuple[PhaseId, str]] = []
    for phase in candidates:
        if phase in active:
            continue
        value = ln_phi(phase)
        if isinstance(value, str):
            unanswered.append((phase, value))
            continue
        tm = value - reference
        if tm_min is None or tm < tm_min:
            tm_min = tm
            witness = phase if tm < 0.0 else None
    near = tm_min is not None and abs(tm_min) <= TAU_TM
    # `verify.phase_report.REASONS`' words (F5 slice review F-5): the witness is in `witness`
    reason = (
        "no_inactive_candidate_answered"
        if tm_min is None
        else "witness"
        if witness is not None
        else "stable"
    )
    return StabilityReport(
        tm_min, witness, active_tm, TRIAL_SET_SCALAR, CLAIM_EXACT, near, reason, tuple(unanswered)
    )
