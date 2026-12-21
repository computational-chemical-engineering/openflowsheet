"""PrISMa registration 14.4 (ADR 0061 Amendment 2): the structure of an isotherm parameter set.

A parameter set with any `isotherm_*` entry names one sorbent (the index of its `isotherm_t_ref`)
and, for each adsorbate, three entries `[sorbent, adsorbate]`: `isotherm_q_sat`, `isotherm_b_ref`
and `isotherm_q`. `isotherm_errors` returns each breach as `isotherm_parameter_invalid(<set id>,
<key>, <property>)` in the entries' normalised order; the set's own validity rule (14.4 (vi)) is
`validity_range_invalid` and lives with the generic set rules."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any, Final

from openflowsheet.registry.tokens import Coded

#: The adsorbate entries in table order: the one named for a missing entry is the first absent.
ADSORBATE_PROPERTIES: Final = ("isotherm_q_sat", "isotherm_b_ref", "isotherm_q")
T_REF: Final = "isotherm_t_ref"
ISOTHERM_PROPERTIES: Final = (*ADSORBATE_PROPERTIES, T_REF)
#: The properties whose value must be above zero (the heat of adsorption may have either sign).
POSITIVE: Final = frozenset({"isotherm_q_sat", "isotherm_b_ref", T_REF})


def has_isotherm(record: Mapping[str, Any]) -> bool:
    """Whether a parameter set carries an `isotherm_*` entry (an isotherm set)."""
    return any(entry["property"] in ISOTHERM_PROPERTIES for entry in record["entries"])


def isotherm_sorbents(record: Mapping[str, Any]) -> frozenset[str]:
    """The keys of the sorbents of an isotherm set: the index of each `isotherm_t_ref` entry
    (registration 14.4 (i) reads exactly one; a set that breaks that rule is not registered)."""
    return frozenset(
        entry["indices"][0]
        for entry in record["entries"]
        if entry["property"] == T_REF and entry.get("indices")
    )


def isotherm_errors(record: Mapping[str, Any]) -> list[Coded]:
    """Rules (i) to (v) of registration 14.4 for an isotherm set (none for any other)."""
    entries = [entry for entry in record["entries"] if entry["property"] in ISOTHERM_PROPERTIES]
    if not entries:
        return []
    found: list[tuple[str, str]] = []
    sorbent = _t_ref_errors(entries, found)
    adsorbates = _adsorbate_errors(entries, sorbent, found)
    found += _missing(entries, adsorbates)
    found += [(_last(entry), entry["property"]) for entry in entries if entry.get("validity")]
    found += _value_errors(entries)
    unique = dict.fromkeys(found)
    return [
        Coded("isotherm_parameter_invalid", {"set": record["id"], "key": key, "property": name})
        for key, name in unique
    ]


def _last(entry: Mapping[str, Any]) -> str:
    """The entry's last index, the key a breach names when it has no better one."""
    indices: Sequence[str] = entry.get("indices", ())
    return indices[-1] if indices else ""


def _t_ref_errors(entries: Sequence[Mapping[str, Any]], found: list[tuple[str, str]]) -> str | None:
    """Rule (i): exactly one `isotherm_t_ref`, with one index (the sorbent). Returns the sorbent
    when there is exactly one, well formed. A missing one is keyed on the first index of the first
    isotherm entry, a second or further one on its own index."""
    given = [entry for entry in entries if entry["property"] == T_REF]
    if not given:
        indices = entries[0].get("indices", ())
        found.append((indices[0] if indices else "", T_REF))
        return None
    found += [(_last(entry), T_REF) for entry in given[1:]]
    if len(given) > 1:
        return None  # which one names the sorbent is for rule (i) to settle first
    first = given[0]
    if len(first.get("indices", ())) != 1:
        found.append((_last(first), T_REF))
        return None
    return str(first["indices"][0])


def _adsorbate_errors(
    entries: Sequence[Mapping[str, Any]], sorbent: str | None, found: list[tuple[str, str]]
) -> list[str]:
    """Rule (ii): every other entry has indices `[sorbent, adsorbate]` with the two distinct.
    Returns the adsorbates of the entries that do, in order of first appearance."""
    adsorbates: dict[str, None] = {}
    for entry in entries:
        if entry["property"] == T_REF:
            continue
        indices = entry.get("indices", ())
        well_formed = len(indices) == 2 and indices[0] != indices[1]
        if well_formed and sorbent is not None and indices[0] != sorbent:
            well_formed = False
        if well_formed:
            adsorbates[indices[1]] = None
        else:
            found.append((_last(entry), entry["property"]))
    return list(adsorbates)


def _missing(
    entries: Sequence[Mapping[str, Any]], adsorbates: Sequence[str]
) -> list[tuple[str, str]]:
    """Rule (iii): each adsorbate has all three entries; the first one missing is named."""
    present = {
        (entry["property"], entry["indices"][1])
        for entry in entries
        if entry["property"] != T_REF and len(entry.get("indices", ())) == 2
    }
    found = []
    for adsorbate in adsorbates:
        name = next((n for n in ADSORBATE_PROPERTIES if (n, adsorbate) not in present), None)
        if name is not None:
            found.append((adsorbate, name))
    return found


def _value_errors(entries: Sequence[Mapping[str, Any]]) -> list[tuple[str, str]]:
    """Rule (iv): a constant's value is finite, and above zero where the table says so. A value
    that is no number is the form's, not this rule's."""
    found = []
    for entry in entries:
        value = entry.get("value")
        if isinstance(value, bool) or not isinstance(value, int | float):
            continue
        name = entry["property"]
        if not math.isfinite(value) or (name in POSITIVE and not value > 0):
            found.append((_last(entry), name))
    return found
