"""A reaction set's kinetics as a unit binds them, on the v2-compiled route (ADR 0082 D6; X13-spec
3.1 and section 5).

- `required_rates`: what is wrong with the sets of a unit that computes rates, as reasons of
  `references_invalid` and as refusals of their own;
- `bound_rate`: one reaction's `BoundRate`, in SI, the orders in the unit's carried order.
- `rate_refusals`: for a unit that computes rates, the orders outside {0} and [1, inf) (for a
  reversible reaction also those of the reverse rate, order + nu): `rate_order_unsupported(<set>,
  <r>, <c>)`; and `rate_equilibrium_inconsistent(<set>, <r>)` for a reversible reaction that is not
  driven by fugacities.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from fractions import Fraction
from typing import Any

from openflowsheet.registry.tokens import Coded
from openflowsheet.revision_v2 import is_power_law
from openflowsheet.units import convert_input_value
from openflowsheet.units_v2.types import BoundRate

__all__ = ["bound_rate", "rate_refusals", "required_rates"]


def _si(name: str, quantity: Mapping[str, Any]) -> float:
    kind = quantity["kind"]
    unit, value = quantity["unit"], quantity["value"]
    return float(convert_input_value(name, value, unit, kind, kind, "", None, {})[0])


def bound_rate(
    kinetics: Mapping[str, Any] | None, reaction: str, order: Sequence[str]
) -> BoundRate | None:
    """The rate of `reaction` in a set's `kinetics` (`None` without), its non-zero orders in
    `order`."""
    if kinetics is None or not is_power_law(kinetics):
        return None
    rate = kinetics["rates"][reaction]
    orders = rate["orders"]
    return BoundRate(
        kinetics["driving"],
        _si(f"{reaction}.k_ref", rate["k_ref"]),
        _si(f"{reaction}.T_ref", rate["T_ref"]),
        _si(f"{reaction}.E_a", rate["E_a"]),
        tuple((c, float(orders[c])) for c in order if orders.get(c)),
        rate["reversible"],
    )


def required_rates(
    sets: Sequence[Mapping[str, Any]], carried: Sequence[Sequence[str]]
) -> tuple[set[str], list[Coded]]:
    """For the `sets` of a unit that requires kinetics: `kinetics` when a set states none,
    `not_carried` when a rate has a non-zero order in a component that a connection of the unit
    (its carried index in `carried`) does not carry; and the sets' `rate_refusals`."""
    reasons = set()
    if any("kinetics" not in found for found in sets):
        reasons.add("kinetics")
    rates = [r for s in sets for r in s.get("kinetics", {}).get("rates", {}).values()]
    named = {c for rate in rates for c, order in rate["orders"].items() if order}
    if any(not named <= set(index) for index in carried):
        reasons.add("not_carried")
    return reasons, [coded for found in sets for coded in rate_refusals(found)]


def rate_refusals(reaction_set: Mapping[str, Any]) -> list[Coded]:
    """The refusals of a set's rates (module docstring), in the set's order of reactions."""
    kinetics = reaction_set.get("kinetics")
    if kinetics is None or not is_power_law(kinetics):
        return []
    found: list[Coded] = []
    for reaction in reaction_set["reactions"]:
        named = {"set": reaction_set["id"], "reaction": reaction["id"]}
        rate = kinetics["rates"][reaction["id"]]
        found.extend(
            Coded("rate_order_unsupported", {**named, "component": c})
            for c in _unsupported(rate, reaction["stoichiometry"])
        )
        if rate["reversible"] and kinetics["driving"] != "fugacity":
            found.append(Coded("rate_equilibrium_inconsistent", named))
    return found


def _unsupported(rate: Mapping[str, Any], nu: Mapping[str, Sequence[int]]) -> Iterator[str]:
    """The components with an order the rate law has no derivative for at an absent component."""
    orders = {c: Fraction(order) for c, order in rate["orders"].items()}
    for c in dict.fromkeys((*orders, *nu)):
        forward = orders.get(c, Fraction(0))
        used = [forward]
        if rate["reversible"]:
            used.append(forward + Fraction(*nu.get(c, (0, 1))))
        if any(order != 0 and order < 1 for order in used):
            yield c
