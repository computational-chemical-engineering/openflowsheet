"""Phase labels at openings (ADR 0064 D3; LINE07-slice D-S3): the method's candidates as ids.

D4: the candidates are the method's phase models, each the head (first slot) of its slot chain
(Q4.R2). A method declaring `fluid_model: split` has the candidates VAPOR and LIQUID; the provider
names them as the legacy `Phase` values, which are the first slot's rendering (ADR 0062 D6), so
the label of a provider answer is `PhaseId(<family>, None, 1)`. A `single` method has the one
candidate FLUID (Q4.R6); its slots FLUID, FLUID.2, ... are interchangeable and each holds the
root it opened on (F5-W2a, `phase/multiphase.py`). At C > 1 a chain holds further slots
(LIQUID.2, FLUID.3) up to the flash's slot limit; their ordinals are Q4.R3's (`phase/order.py`).
Within an attempt labels never change; `relabel(...)` and `root_switch(...)` records are the
flash's (`phase/multiphase.py`).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from openflowsheet.material.phase_id import PhaseId, PhaseSet
from openflowsheet.phase.order import canonical
from openflowsheet.phase.types import FlashRefusedError
from openflowsheet.registry.tokens import Coded

if TYPE_CHECKING:
    from openflowsheet.methods.compose import ComposedProvider

__all__ = ["FLUID_FAMILIES", "SPLIT_FAMILIES", "candidates_of", "label"]

#: The families of a `split` method's fluid candidates (target architecture §3, Q4.R6).
SPLIT_FAMILIES: Final = ("VAPOR", "LIQUID")
#: Every unconfined fluid family a phase model may name (Q4.R6: FLUID under `single`).
FLUID_FAMILIES: Final = (*SPLIT_FAMILIES, "FLUID")


def label(phase: str) -> PhaseId:
    """The id of the phase model `phase` (`VAPOR`, `LIQUID` or `FLUID`), the first slot, or of
    a further slot of its chain rendered `<family>.<k>` (`FLUID.2`, F5-W2a2: an opened native
    point's signature holds its slots' renderings)."""
    family, _, ordinal = phase.partition(".")
    if family not in FLUID_FAMILIES or (ordinal and not ordinal.isdecimal()):
        raise ValueError(f"no label for the provider phase {phase!r}")
    found = PhaseId(family, None, int(ordinal) if ordinal else 1)
    if found.render() != phase:
        raise ValueError(f"no label for the provider phase {phase!r}")
    return found


def candidates_of(method: ComposedProvider) -> PhaseSet:
    """The method's candidate phases (D4: candidates = the method's phase models, each the head
    of its slot chain), canonical. A phase model outside `FLUID_FAMILIES` (a confined or solid
    model) is refused until its chain is built (F5-W2b)."""
    description = method.describe_method()
    families = SPLIT_FAMILIES if description.fluid_model == "split" else ("FLUID",)
    for model in description.phase_models:
        if model.phase not in families:
            raise FlashRefusedError(
                Coded(
                    "construct_unavailable",
                    {"construct": f"phase_model:{model.phase}", "foundation": "F5-W2b"},
                )
            )
    return canonical(label(model.phase) for model in description.phase_models)
