"""D6's `confined_exclusive` (ADR 0064 D6, the X21 free-water choice; E-F5-8; F5-W5).

By default a phase rich in a confined component has two representations, the confined model
`<FAMILY>(<k>)` and the family's unconfined model, both admitted: the stability test decides by
Gibbs energy, and a lower-Gibbs unconfined witness fails the point. A face may declare
`confined_exclusive`, a sequence of component names (beside `supports`, Q4.R8; DECISION
F5-W5-1). For each declared k the unconfined models then omit the `near_pure[<k>]` trial
(`omits`), no unconfined slot or trial end whose largest mole fraction is k (ties by definition
order) is a witness or opened (`excluded`), and every pass is at most `local` with the
limitation `confined_exclusion(<k>)` (`limitation`). A declared name that is not a component of
the face is refused `component_unknown(<component>)` (`declared`).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

import numpy as np
from numpy.typing import NDArray

from openflowsheet.methods.phase_model import PhaseModelEvaluator
from openflowsheet.phase.labels import FLUID_FAMILIES
from openflowsheet.phase.types import FlashRefusedError

if TYPE_CHECKING:
    from openflowsheet.phase.multiphase import Slot


def declared(face: PhaseModelEvaluator) -> NDArray[np.bool_]:
    """The components the face declares `confined_exclusive` (C,); all False without it."""
    names = tuple(getattr(face, "confined_exclusive", ()))
    for name in names:
        if name not in face.components:
            raise FlashRefusedError.of("component_unknown", component=str(name))
    return np.array([c in names for c in face.components], dtype=bool)


def unconfined(face: PhaseModelEvaluator, model: str) -> bool:
    """`model` is a fluid family's model whose declared support (Q4.R8) holds every component
    some fluid model of the face holds: a sorbent, outside every fluid model (Q8.R7), does not
    count (F5 review M-3)."""
    supports = getattr(face, "supports", {})
    fluids = {
        m: set(supports.get(m, face.components))
        for m in face.phase_models
        if m.partition("(")[0] in FLUID_FAMILIES
    }
    return model in fluids and fluids[model] >= set().union(*fluids.values())


def omits(face: PhaseModelEvaluator, model: str, trial: str) -> bool:
    """The trial set leaves out `trial` on `model`: `near_pure[<k>]` for a declared k on an
    unconfined model."""
    mask = declared(face)
    if not mask.any() or not unconfined(face, model):
        return False
    return trial in {
        f"near_pure[{c}]" for c, held in zip(face.components, mask, strict=True) if held
    }


def excluded(
    face: PhaseModelEvaluator, model: str, w: Sequence[float] | NDArray[np.float64]
) -> bool:
    """An unconfined `model` at amounts `w` whose largest mole fraction is a declared component
    (the first largest by definition order) is no witness and is not opened."""
    mask = declared(face)
    if not mask.any() or not unconfined(face, model):
        return False
    return bool(mask[int(np.argmax(np.asarray(w, dtype=float)))])


def refusal(where: str) -> FlashRefusedError:
    """The typed refusal of a flash D6 leaves without an admissible `opening`, or whose converged
    set holds a forbidden `slot` (DECISIONs F5-W5-3, F5-W5b-5)."""
    construct = f"flash_face:confined_exclusive_{where}"
    return FlashRefusedError.of(
        "construct_unavailable", construct=construct, foundation="design-lane"
    )


def refuse_slots(face: PhaseModelEvaluator, slots: Sequence[Slot]) -> None:
    """Refuses a converged set that holds a slot D6 forbids (`excluded`)."""
    if any(excluded(face, s.model, s.n) for s in slots):
        raise refusal("slot")


def limitation(face: PhaseModelEvaluator) -> str | None:
    """`confined_exclusion(<k>)` for each declared k ("; "-joined), `None` without a declaration."""
    mask = declared(face)
    if not mask.any():
        return None
    return "; ".join(
        f"confined_exclusion({c})" for c, held in zip(face.components, mask, strict=True) if held
    )
