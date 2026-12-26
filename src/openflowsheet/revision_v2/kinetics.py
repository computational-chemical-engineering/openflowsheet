"""The body of a reaction set's `kinetics` whose kind a schema closes (ADR 0082 D6).

`power_law` 1.0.0 is the one such kind: `schemas/kinetics-power-law-v1.schema.json`, and here the
rules a schema cannot state. A body that breaks one is `schema_invalid(<pointer>)`, so that no
misspelled member enters a revision's `content_hash`. Another kind or version has no reader here:
its envelope is core and its body is refused where a unit would use it (`units_v2.binding`).
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from typing import Any, Final

from openflowsheet.registry.tokens import Coded
from openflowsheet.schema_check import DocumentSchemaError, validate_document
from openflowsheet.units import UnitConversionError, convert_input_value

__all__ = ["POWER_LAW", "body_problem", "body_refusals", "is_power_law"]

#: The kind and version of the closed body.
POWER_LAW: Final = ("power_law", "1.0.0")
_SCHEMA: Final = "kinetics-power-law-v1.schema.json"
#: The quantity kind of each constant of a rate; none is negative, and T_ref is not zero.
_KINDS: Final = {
    "k_ref": "volumetric_reaction_rate",
    "T_ref": "temperature",
    "E_a": "molar_enthalpy",
}


def is_power_law(kinetics: Mapping[str, Any] | None) -> bool:
    return kinetics is not None and (kinetics.get("kind"), kinetics.get("version")) == POWER_LAW


def body_problem(
    kinetics: Mapping[str, Any] | None, reactions: Collection[str], components: Collection[str]
) -> str | None:
    """The pointer, relative to the `kinetics` object, of the first problem of a `power_law` body
    of a set with `reactions` in a revision with `components`; `None` for a valid body, for another
    kind and for a set without kinetics."""
    if kinetics is None or not is_power_law(kinetics):
        return None
    try:
        validate_document(_SCHEMA, kinetics)
    except DocumentSchemaError as error:
        return error.pointer
    if set(kinetics["rates"]) != set(reactions):
        return "/rates"
    for reaction, rate in kinetics["rates"].items():
        member = _rate_problem(rate, components)
        if member is not None:
            return f"/rates/{reaction}/{member}"
    return None


def body_refusals(document: Mapping[str, Any]) -> list[Coded]:
    """`schema_invalid(/reaction_sets/<i>/kinetics...)` for each set of a v2 revision whose body
    has a problem: one rule for `validate` and for the compiled route's admission."""
    components = [entry["id"] for entry in document["component_set"]["components"]]
    found = []
    for i, listed in enumerate(document.get("reaction_sets", ())):
        named = [reaction["id"] for reaction in listed["reactions"]]
        problem = body_problem(listed.get("kinetics"), named, components)
        if problem is not None:
            pointer = f"/reaction_sets/{i}/kinetics{problem}"
            found.append(Coded("schema_invalid", {"pointer": pointer}))
    return found


def _rate_problem(rate: Mapping[str, Any], components: Collection[str]) -> str | None:
    for member, kind in _KINDS.items():
        given = rate[member]
        try:
            value, _ = convert_input_value(
                member, given["value"], given["unit"], given["kind"], kind, "", None, {}
            )
        except UnitConversionError as error:
            return f"{member}/{error.reason}"
        if value < 0.0 or (value == 0.0 and member == "T_ref"):
            return f"{member}/value"
    return next((f"orders/{c}" for c in rate["orders"] if c not in components), None)
