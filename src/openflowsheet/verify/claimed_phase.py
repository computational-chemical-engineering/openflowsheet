"""ln φ and the molar volume of a claimed phase, as the reactor checks V2, V6 and V7 read them
(X13-spec section 4; D08-X13-R5, rulings 3 and 8a).

    reads = read_claim(provider, context, claim, {LN_PHI})       # one per claimed slot

On a method with a phase face a held root is a density branch, not a storage index: the row that
the root holds on the fresh face is `methods.phase_model.held_root`'s, the rule by which
`verify.audit.on_branches` maps a claim. On a method without a face `served` asks the fresh provider
at the claimed phase. What cannot be read is `None` with the reason in `refused`, and the check that
needs it is `unsupported`.
"""

from __future__ import annotations

import math
from collections.abc import Collection
from dataclasses import dataclass
from typing import Any, Final

import numpy as np

from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.model import ClaimedState
from openflowsheet.material.point_eval import evaluate_state
from openflowsheet.methods.phase_model import held_root

__all__ = ["LN_PHI", "VOLUME", "PhaseRead", "read_claim", "served"]

LN_PHI: Final = "ln_phi"
VOLUME: Final = "volume"


@dataclass(frozen=True)
class PhaseRead:
    """ln φ_c in the method's component order and v, m³/mol; `None` for what was not asked, and
    for what could not be read, which `refused` explains."""

    ln_phi: tuple[float, ...] | None = None
    volume: float | None = None
    refused: str = ""


def _on_face(
    face: Any, state: ClaimedState, amounts: tuple[float, ...], root: int, wanted: Collection[str]
) -> PhaseRead:
    at = np.array([state.temperature]), np.array([state.pressure])
    values = face.evaluate("FLUID", *at, np.array([amounts]))
    row = held_root(values, root)
    if row is None:
        return PhaseRead(refused="the claimed root is not on the fresh phase model")
    ln_phi = tuple(float(f) for f in np.asarray(values.ln_phi.value)[row, 0])
    volume = float(np.asarray(values.v.value)[row, 0])
    return PhaseRead(ln_phi if LN_PHI in wanted else None, volume if VOLUME in wanted else None)


def served(
    provider: Any,
    context: EvaluationContext,
    phase: str,
    at: tuple[tuple[float, ...], float, float],
    wanted: Collection[str],
) -> PhaseRead:
    """The `wanted` properties of `phase` at (n, T, P) from the provider's own evaluation."""
    names = provider.describe().components
    items = tuple(f"lnphi_{c}" for c in names) if LN_PHI in wanted else ()
    items += ("v",) if VOLUME in wanted else ()
    if not items:
        return PhaseRead()
    found = evaluate_state(provider, phase, *at, items, context)
    if isinstance(found, str):
        return PhaseRead(refused=found)
    values = [float(found.values[item]) for item in items]
    if not all(map(math.isfinite, values)):
        return PhaseRead(refused="the method serves no finite fugacity or volume")
    return PhaseRead(
        tuple(values[: len(names)]) if LN_PHI in wanted else None,
        values[-1] if VOLUME in wanted else None,
    )


def read_claim(
    provider: Any, context: EvaluationContext, state: ClaimedState, wanted: Collection[str]
) -> tuple[PhaseRead, ...]:
    """The `wanted` properties of each claimed slot of `state`, on the fresh `provider`."""
    face = getattr(provider, "face", None)
    found = []
    for label, slot in zip(state.signature, state.slots, strict=True):
        if face is None:
            at = (slot.n, state.temperature, state.pressure)
            found.append(served(provider, context, label.partition(".")[0], at, wanted))
        elif not wanted:
            found.append(PhaseRead())
        elif slot.root is None:
            found.append(PhaseRead(refused="the claimed phase holds no root"))
        else:
            found.append(_on_face(face, state, slot.n, slot.root, wanted))
    return tuple(found)
