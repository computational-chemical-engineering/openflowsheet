"""Appearance indicators at C = 1, in closed form (ADR 0064 D5; LINE07-slice SL-13).

D5's indicator of an inactive candidate p is ι_p = tm*(W_p) for the next slot of its family and
qualifier. With one component every phase has x = 1 and there is no trial composition to track, so
ι_p is closed form: the Gibbs energy of p against the active phase at the point's (T, P),

    ι_p = (g_p − g_active)/RT = ln f_p − ln f_active = ln φ_p − ln φ_active,

the scalar tm* of `phase.stability` (the reference is the first active phase in signature order).
The attempt contract (`phase/contract.py`) screens every trial with it and closes with
`stability`, and both read `lnphi_<c>` by the same evaluation and subtract in the same order, so a
screen and a closure at one state agree to the bit (ADR 0005 D3: the screen is the closure's
function). A candidate the method refuses at (T, P) (outside the legacy guard's band a metastable
phase is `phase_not_stable`) is the method's admissibility decision (Q5.R5): it is `unanswered`, not
an indicator. At π = 2 = C + 1 every candidate is active and there is no indicator.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.phase_id import PhaseId, PhaseSet
from openflowsheet.material.point_eval import evaluate_state
from openflowsheet.phase.types import FlashError

if TYPE_CHECKING:
    from openflowsheet.methods.compose import ComposedProvider

__all__ = ["Indicators", "indicators"]


@dataclass(frozen=True, slots=True)
class Indicators:
    """ι_p of each inactive candidate the method answers at (T, P), in candidate order, and the
    candidates it refuses there with its reason. `flagged` when some ι_p < 0 (ADR 0005 D3: the
    trial asks the kernel for its set)."""

    temperature: float
    pressure: float
    iota: tuple[tuple[PhaseId, float], ...]
    unanswered: tuple[tuple[PhaseId, str], ...] = ()

    @property
    def flagged(self) -> bool:
        return any(value < 0.0 for _, value in self.iota)


def indicators(
    method: ComposedProvider,
    n: tuple[float, ...],
    temperature: float,
    pressure: float,
    active: PhaseSet,
    candidates: PhaseSet,
    context: EvaluationContext,
) -> Indicators:
    """ι of `candidates` outside `active` at (T, P) (module docstring). Raises `FlashError` when
    the method refuses the reference phase there or does not offer `lnphi_<c>`."""
    (component,) = [c for c, amount in zip(method.describe().components, n, strict=True) if amount]
    item = f"lnphi_{component}"
    if item not in method.describe().properties:
        raise FlashError(f"indicators: {item} is not offered by the method")

    def ln_phi(phase: PhaseId) -> float | str:
        found = evaluate_state(method, phase.family, n, temperature, pressure, (item,), context)
        return found if isinstance(found, str) else float(found.values[item])

    reference = ln_phi(active[0])
    if isinstance(reference, str):
        raise FlashError(f"indicators: {active[0].render()} refused: {reference}")
    iota: list[tuple[PhaseId, float]] = []
    unanswered: list[tuple[PhaseId, str]] = []
    for phase in candidates:
        if phase in active:
            continue
        value = ln_phi(phase)
        if isinstance(value, str):
            unanswered.append((phase, value))
        else:
            iota.append((phase, value - reference))
    return Indicators(temperature, pressure, tuple(iota), tuple(unanswered))
