"""The conserved rows of a state point with a `basis`, and its refusals at binding (ADR 0082 D1;
X13-spec 2.2, 2.3, section 5).

`"elements"`: the element matrix of the side's records, every reaction it allows. `"references"`:
the instance's own reactions (ADR 0065 Amendment 9-1), as the rationals they are declared by. Every
check reads records and coefficients only, before any property is evaluated:

- a component with a charge: `charged_reaction_unsupported(<instance>, <c>)`;
- `elements: null`: `elements_unknown(<instance>, <c>)`, for every component of an `"elements"`
  point and for a component that a declared reaction names (DECISION X13-WO3b-ELEMENTS: the kernel
  scales by atoms per molecule); an inert of a `"references"` point needs none;
- declared reactions of lower rank than their number: `reactions_dependent(<instance>)`; without a
  positive conserved combination: `reactions_not_conservative(<instance>)`;
- a component that some reaction changes: `condensed_phase_unsupported(<instance>, <c>)` when it is
  anchored on a solid form, `component_not_reaction_consistent(<c>)` without h or s°.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import replace
from fractions import Fraction
from typing import Any, Literal

from openflowsheet.methods.convention import ConventionRefusedError, check_reaction
from openflowsheet.reaction.structure import (
    ReactingSystem,
    conservative,
    echelon,
    exact_rows,
    null_space,
)
from openflowsheet.units_v2.types import UnitBinding

__all__ = ["ReactingSystem", "Records", "Refusal", "reacting_system"]

type Records = Sequence[tuple[str, Mapping[str, Any]]]
#: A refusal at binding: a catalogued code and its params (`compile` raises it as a `Coded`).
type Refusal = tuple[str, Mapping[str, str]]


def reacting_system(
    basis: Literal["elements", "references"], binding: UnitBinding, records: Records
) -> ReactingSystem | tuple[Refusal, ...]:
    """The system of `binding`'s point over `records` (the side's components in the method's
    order), or every refusal that applies."""
    instance = binding.instance
    declared = _reactions(binding, [c for c, _ in records])
    whole = basis == "elements"
    named = [whole or used for used in _touched(declared, len(records))]
    refused = [
        *(
            _of(instance, "charged_reaction_unsupported", c)
            for c, record in records
            if record.get("charge", 0) != 0
        ),
        *(
            _of(instance, "elements_unknown", c)
            for (c, record), used in zip(records, named, strict=True)
            if used and record.get("elements") is None
        ),
    ]
    if refused:
        return tuple(refused)
    elements = _element_rows(records)
    if whole:
        system = ReactingSystem.of_elements(elements)
    else:
        if len(echelon(exact_rows(declared), range(len(records)))[1]) < len(declared):
            return (("reactions_dependent", {"instance": instance}),)
        system = ReactingSystem.of_reactions(declared, elements)
        if not conservative(system.conserved, len(records)):
            return (("reactions_not_conservative", {"instance": instance}),)
        # an inert is alone in its conserved row: any weight serves
        system = replace(system, weights=tuple(w or 1.0 for w in system.weights))
    changed = _touched(null_space(system.conserved, len(records)), len(records))
    refused = list(_records_refused(instance, records, changed))
    return tuple(refused) if refused else system


def _of(instance: str, code: str, component: str) -> Refusal:
    return code, {"instance": instance, "component": component}


def _reactions(binding: UnitBinding, components: Sequence[str]) -> list[list[Fraction]]:
    """One row ν over `components` per reaction of the instance."""
    rows = []
    for reaction in binding.reactions:
        nu = {c: Fraction(p, q) for c, p, q in reaction.stoichiometry}
        rows.append([nu.get(c, Fraction(0)) for c in components])
    return rows


def _touched(reactions: Sequence[Sequence[Fraction]], width: int) -> list[bool]:
    return [any(nu[i] for nu in reactions) for i in range(width)]


def _element_rows(records: Records) -> list[list[int]]:
    """The element matrix, one row per element in alphabetical order."""
    held = [record.get("elements") or {} for _, record in records]
    return [[int(e.get(name, 0)) for e in held] for name in sorted({n for e in held for n in e})]


def _records_refused(instance: str, records: Records, changed: Sequence[bool]) -> Iterator[Refusal]:
    by_id = dict(records)
    for (component, record), reacts in zip(records, changed, strict=True):
        if not reacts:
            continue
        if str(record.get("anchor_phase") or "").startswith("s:"):
            yield _of(instance, "condensed_phase_unsupported", component)
            continue
        try:
            check_reaction(by_id, {component: 1.0}, "g")
        except ConventionRefusedError as error:
            yield error.coded.code, error.coded.params
