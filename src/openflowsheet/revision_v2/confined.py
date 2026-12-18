"""PrISMa registration 14.5: what a v2 revision may not say of a confined component, a sorbent
(`ValidationContext.confined`, filled from the revision's isotherm sets on the compiled branch).
Both are 0.8 design passes, `construct_unavailable(<construct>, design-lane)`:

- `sorbent_basis:kg:<component>` (A16): a confined component whose facts say the `kg` basis;
- `reaction:confined_sorbent:<reaction set>/<reaction>/<component>` (A17): a reaction whose
  stoichiometry names a confined component, with any coefficient."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any, Final

from openflowsheet.material.layout import ComponentFacts
from openflowsheet.registry.tokens import Coded

#: The foundation of both refusals (not F4, whose previews `v2_admission` drops).
FOUNDATION: Final = "design-lane"


def _unavailable(construct: str) -> Coded:
    return Coded("construct_unavailable", {"construct": construct, "foundation": FOUNDATION})


def sorbent_basis_errors(
    components: Iterable[str],
    facts: Mapping[str, ComponentFacts],
    confined: frozenset[str],
) -> list[Coded]:
    """A16, once per confined component of `components` whose `facts` say `kg`."""
    return [
        _unavailable(f"sorbent_basis:kg:{component}")
        for component in components
        if component in confined and component in facts and facts[component].amount_basis == "kg"
    ]


def confined_reaction_errors(
    reaction_set: str, reaction: Mapping[str, Any], confined: frozenset[str]
) -> list[Coded]:
    """A17, once per confined component in the stoichiometry of `reaction` of `reaction_set`."""
    return [
        _unavailable(f"reaction:confined_sorbent:{reaction_set}/{reaction['id']}/{component}")
        for component in reaction["stoichiometry"]
        if component in confined
    ]
