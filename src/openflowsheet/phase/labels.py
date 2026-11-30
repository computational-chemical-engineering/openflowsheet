"""Phase labels at openings (ADR 0064 D3; LINE07-slice D-S3): the method's candidates as ids.

A method declaring `fluid_model: split` has the candidates VAPOR and LIQUID, one slot each at
C = 1; the provider names them as the legacy `Phase` values, which are the first slot's rendering
(ADR 0062 D6), so the label of a provider answer is `PhaseId(<family>, None, 1)`. FLUID slots
(`single`) need F5-WO1's root rule and are refused until it is built. Within an attempt labels
never change; `relabel(...)` and `root_switch(...)` records arise only with more than one slot of
a family (C > 1) or FLUID, neither of which this service admits yet, so it records none.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from openflowsheet.material.phase_id import PhaseId, PhaseSet
from openflowsheet.phase.order import canonical
from openflowsheet.phase.types import FlashRefusedError
from openflowsheet.registry.tokens import Coded

if TYPE_CHECKING:
    from openflowsheet.methods.compose import ComposedProvider

__all__ = ["SPLIT_FAMILIES", "candidates_of", "label"]

#: The families of a `split` method's fluid candidates (target architecture §3, Q4.R6).
SPLIT_FAMILIES: Final = ("VAPOR", "LIQUID")


def label(phase: str) -> PhaseId:
    """The id of the provider's phase name `phase` (`VAPOR` or `LIQUID`), the first slot."""
    if phase not in SPLIT_FAMILIES:
        raise ValueError(f"no label for the provider phase {phase!r}")
    return PhaseId(phase, None, 1)


def candidates_of(method: ComposedProvider) -> PhaseSet:
    """The method's candidate phases (D4: candidates = the method's phase models), canonical."""
    description = method.describe_method()
    if description.fluid_model != "split":
        raise FlashRefusedError(
            Coded(
                "construct_unavailable",
                {"construct": f"fluid_model:{description.fluid_model}", "foundation": "F5-WO1"},
            )
        )
    return canonical(label(model.phase) for model in description.phase_models)
