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

**Confined chains** (Q4.R8; F5-W2a5): a further fluid model whose support is a proper subset of
the unconfined model's heads its own chain, qualified by the component when the support is one
component (`FLUID(water)` under `single`, `LIQUID(water)` under `split`); its amounts outside the
support are +0.0 and never trial variables. The chain sorts after the unconfined chain of its
family (`PhaseId.sort_key`: no qualifier first, ADR 0062 D6), which is Q4.R3's order taken across
chains: Q4.R3 orders the slots within one family and qualifier only. A several-component
confined model (qualified by its model id) needs its own local trial and is refused until built.

**Pure solids** (Q8.R1; F5-W2d): a phase model of the family `SOLID` with a one-component support
{k} is the pure solid `SOLID(<k>)`, the head of its own chain (ADR 0062 D6 qualifier: the
component). It holds k only, its fugacity is the face's, and its trial is the scalar test tm_S
(`stability.tangent_plane`, ADR 0064 D2). It sorts after the fluid chains (`PhaseId.sort_key`,
family by registration order).

**Adsorbed phases** (Q8.R7, Q4.R1): a `SOLID` model whose support holds a component in no
other model's support (the sorbent, *confined* to it, `confined_components`) is the adsorbed phase
`SOLID(model=<id>)` (ADR 0062 D6's model qualifier), its isotherm the phase model. The method names
it by that head (`PhaseModel.phase`), since its qualifier is a model id, not a component. Its
activity is no stability decision: the flash holds it active iff the sorbent's feed amount is
nonzero, with no trial and no tm (`phase/multiphase.py`). A `SOLID` model of several components
without a confined one (a solid solution) and any other family are refused, owner the design
lane.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import TYPE_CHECKING, Final

from openflowsheet.material.phase_id import MODEL_PREFIX, PhaseId, PhaseSet
from openflowsheet.phase.order import canonical
from openflowsheet.phase.types import FlashRefusedError
from openflowsheet.registry.tokens import Coded

if TYPE_CHECKING:
    from openflowsheet.material.point_eval import DescribedMethod
    from openflowsheet.methods.description import MethodDescription

__all__ = [
    "FLUID_FAMILIES",
    "SOLID_FAMILY",
    "SPLIT_FAMILIES",
    "adsorbed",
    "candidates_of",
    "chain_head",
    "confined_components",
    "label",
    "pure_solid",
]

#: The families of a `split` method's fluid candidates (target architecture §3, Q4.R6).
SPLIT_FAMILIES: Final = ("VAPOR", "LIQUID")
#: Every unconfined fluid family a phase model may name (Q4.R6: FLUID under `single`).
FLUID_FAMILIES: Final = (*SPLIT_FAMILIES, "FLUID")
#: The family of a pure solid's phase model `SOLID(<component>)` (Q8.R1; F5-W2d).
SOLID_FAMILY: Final = "SOLID"
#: A fluid phase's rendering: family, optional qualifier in `( )`, optional ordinal.
_RENDERED: Final = re.compile(r"([A-Z]+)(?:\(([^()]+)\))?(?:\.([0-9]+))?")


def pure_solid(model: str) -> str | None:
    """The component k of the pure-solid phase model `SOLID(<k>)` (F5-W2d), else `None`."""
    match = _RENDERED.fullmatch(model)
    if match is None or match.group(1) != SOLID_FAMILY or match.group(3) is not None:
        return None
    qualifier = match.group(2)
    if qualifier is None or "," in qualifier or "=" in qualifier:
        return None
    return qualifier


def adsorbed(model: str) -> str | None:
    """The model id of the adsorbed phase model `SOLID(model=<id>)` (Q8.R7), else
    `None`."""
    match = _RENDERED.fullmatch(model)
    if match is None or match.group(1) != SOLID_FAMILY or match.group(3) is not None:
        return None
    qualifier = match.group(2)
    if qualifier is None or not qualifier.startswith(MODEL_PREFIX):
        return None
    return qualifier[len(MODEL_PREFIX) :]


def confined_components(description: MethodDescription) -> tuple[str, ...]:
    """Q8.R7's sorbents: the components an adsorbed model `SOLID(model=<id>)` holds that no other
    phase model of `description` holds (Q4.R8: outside the support of every phase but one), in
    support order. A pure helper: validation's `ValidationContext.confined` (Q8.R2) and
    `candidates_of` read the same set."""
    models = description.phase_models
    out: list[str] = []
    for k, model in enumerate(models):
        if adsorbed(model.phase) is None:
            continue
        others = {c for j, other in enumerate(models) if j != k for c in other.support}
        out.extend(c for c in model.support if c not in others and c not in out)
    return tuple(out)


def label(phase: str) -> PhaseId:
    """The id of the phase model `phase` (`VAPOR`, `LIQUID` or `FLUID`, a confined chain's
    head `FLUID(<component>)`, a pure solid `SOLID(<component>)` or an adsorbed phase
    `SOLID(model=<id>)`), the first slot, or of a
    further slot of its chain rendered `<family>[(<qualifier>)].<k>` (`FLUID.2`, F5-W2a2: an
    opened native point's signature holds its slots' renderings; `FLUID(water).2`, Q4.R8)."""
    match = _RENDERED.fullmatch(phase)
    if match is None:
        raise ValueError(f"no label for the provider phase {phase!r}")
    head = phase if match.group(3) is None else phase.rpartition(".")[0]
    if match.group(1) not in FLUID_FAMILIES and pure_solid(head) is None and adsorbed(head) is None:
        raise ValueError(f"no label for the provider phase {phase!r}")
    family, qualifier, ordinal = match.groups()
    try:
        found = PhaseId(family, qualifier, int(ordinal) if ordinal else 1)
    except ValueError:
        raise ValueError(f"no label for the provider phase {phase!r}") from None
    if found.render() != phase:
        raise ValueError(f"no label for the provider phase {phase!r}")
    return found


def chain_head(family: str, support: Sequence[str], unconfined: Sequence[str]) -> PhaseId:
    """Q4.R8: the head of the chain a fluid model of `family` with `support` forms, beside the
    family's unconfined model with support `unconfined`: `<family>` when the supports are equal,
    `<family>(<component>)` for a one-component proper subset. `ValueError` for a support that is
    empty or not a subset; a several-component confined model is refused (not built)."""
    held, full = set(support), set(unconfined)
    if not held or not held <= full or len(held) != len(support):
        raise ValueError(f"{family} support {tuple(support)} is not in {tuple(unconfined)}")
    if held == full:
        return PhaseId(family, None, 1)
    if len(held) == 1:
        return PhaseId(family, support[0], 1)
    raise FlashRefusedError(
        Coded(
            "construct_unavailable",
            {"construct": f"confined_support:{family}:several", "foundation": "design-lane"},
        )
    )


def candidates_of(method: DescribedMethod) -> PhaseSet:
    """The method's candidate phases (D4: candidates = the method's phase models, each the head
    of its slot chain), canonical. The first model of a family is its unconfined model; a further
    one heads a confined chain (`chain_head`, Q4.R8), and one with the unconfined support is a
    second unconfined model, which Q4.R8 does not allow (`ValueError`). A `SOLID` model with a
    one-component support {k} heads the pure-solid chain `SOLID(<k>)` (F5-W2d); an adsorbed
    model `SOLID(model=<id>)` holding a confined component (`confined_components`) heads the
    adsorbed phase `SOLID(model=<id>)` (Q8.R7); any other model outside the method's
    fluid families (a solid solution, another family) is refused, owner the design lane."""
    description = method.describe_method()
    families = SPLIT_FAMILIES if description.fluid_model == "split" else ("FLUID",)
    confined = set(confined_components(description))
    unconfined: dict[str, tuple[str, ...]] = {}
    heads: list[PhaseId] = []
    for model in description.phase_models:
        if model.phase == SOLID_FAMILY and len(model.support) == 1:
            head = PhaseId(SOLID_FAMILY, model.support[0], 1)
            if head in heads:
                raise ValueError(f"{head.render()}: a repeated pure-solid phase model")
            heads.append(head)
            continue
        if adsorbed(model.phase) is not None and confined.intersection(model.support):
            head = label(model.phase)
            if head in heads:
                raise ValueError(f"{head.render()}: a repeated adsorbed phase model")
            heads.append(head)
            continue
        if model.phase not in families:
            raise FlashRefusedError(
                Coded(
                    "construct_unavailable",
                    {"construct": f"phase_model:{model.phase}", "foundation": "design-lane"},
                )
            )
        if model.phase not in unconfined:
            unconfined[model.phase] = model.support
            heads.append(label(model.phase))
            continue
        head = chain_head(model.phase, model.support, unconfined[model.phase])
        if head.qualifier is None or head in heads:
            raise ValueError(
                f"{model.phase} support {model.support}: a second unconfined or a repeated "
                "confined phase model (Q4.R8: one unconfined phase model per family)"
            )
        heads.append(head)
    return canonical(heads)
