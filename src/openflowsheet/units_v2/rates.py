"""What a unit with reaction rates needs of its point's method and records, checked where the
point is bound (ADR 0082 D6; X13-spec 3.1, section 5):

- a component with a charge: `charged_reaction_unsupported(<instance>, <c>)`;
- a rate driven by fugacities on a method without `lnphi`, and a reversible one on a method without
  `s_ig`: `capability_missing(<model>, <method>, vocab:...)`, as at admission;
- a component of a reversible reaction without h or s°: `component_not_reaction_consistent(<c>)`.
  An irreversible rate needs neither (check (4) then says so: `reaction_heat_datum`).

`single_phase_refusals` is the rule that a kinetic point has one phase.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from openflowsheet.methods.convention import ConventionRefusedError, check_reaction
from openflowsheet.units_v2.reacting import Records, Refusal
from openflowsheet.units_v2.types import BoundReaction, UnitBinding

__all__ = ["is_kinetic", "rates_refused", "single_phase_refusals"]


def is_kinetic(binding: UnitBinding) -> bool:
    return any(reaction.kinetics is not None for reaction in binding.reactions)


def _needs(reactions: Sequence[BoundReaction]) -> tuple[str, ...]:
    """The method properties the rates of `reactions` read beside T, P and x."""
    rates = [reaction.kinetics for reaction in reactions if reaction.kinetics is not None]
    fugacity = any(rate.driving == "fugacity" for rate in rates)
    volume = any(rate.driving == "concentration" for rate in rates)
    reversible = any(rate.reversible for rate in rates)
    wanted = {"vocab:v:1": volume, "vocab:lnphi:1": fugacity, "vocab:s_ig:1": reversible}
    return tuple(token for token, used in wanted.items() if used)


def _unserved(model_id: str, needs: Sequence[str], method: str) -> list[Refusal]:
    from openflowsheet.registry import default_registry
    from openflowsheet.registry.tokens import satisfied

    provided = default_registry().resolve("property_method", method).provides
    return [
        ("capability_missing", {"unit": model_id, "method": method, "capability": need})
        for need in needs
        if not satisfied(need, provided, lambda _: True)
    ]


def rates_refused(
    model_id: str, binding: UnitBinding, records: Records, method: str
) -> list[Refusal]:
    """The refusals of the module docstring for `binding`, an instance of `model_id`, on
    `method` and the side's `records`."""
    if not is_kinetic(binding):
        return []
    instance = binding.instance
    charged: list[Refusal] = [
        ("charged_reaction_unsupported", {"instance": instance, "component": c})
        for c, record in records
        if record.get("charge", 0) != 0
    ]
    return (
        charged
        or _unserved(model_id, _needs(binding.reactions), method)
        or _inconsistent(binding.reactions, records)
    )


def _inconsistent(reactions: Sequence[BoundReaction], records: Records) -> list[Refusal]:
    """One refusal per component of a reversible reaction without h or s°, in the records'
    order."""
    reversible = [r for r in reactions if r.kinetics is not None and r.kinetics.reversible]
    named = {c for reaction in reversible for c, _, _ in reaction.stoichiometry}
    found: list[Refusal] = []
    for component, _ in records:
        try:
            check_reaction(dict(records), {component: float(component in named)}, "g")
        except ConventionRefusedError as error:
            found.append((error.coded.code, error.coded.params))
    return found


def single_phase_refusals(
    signatures: Mapping[str, Sequence[str] | None],
) -> tuple[Refusal, ...]:
    """`reaction_phase_ambiguous(<instance>, <signature>)` for each opened point of `signatures`,
    the points of the kinetic units, with more than one phase; once per signature."""
    named = {
        (point.partition("#")[0], "+".join(signature)): None
        for point, signature in signatures.items()
        if signature is not None and len(signature) > 1
    }
    return tuple(
        ("reaction_phase_ambiguous", {"instance": instance, "signature": signature})
        for instance, signature in named
    )
