"""The declared tears of a v2 revision (W3-cycle-start W4-D1, W4-D2, W4-D5): the start a material
connection's `initialization_hint` gives, read once for `application.v2_compiled_run`'s topology.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from openflowsheet.material.layout import ConnectionLayout
from openflowsheet.material.vid import VariableId
from openflowsheet.registry.tokens import Coded
from openflowsheet.units import UnitConversionError, convert_input_value, normalize_zero

__all__ = ["TearSeed", "hint_seeds"]


@dataclass(frozen=True)
class TearSeed:
    """A declared tear's start (W3-cycle-start W4-D2): the hint's carried amounts in carried order
    (`+0.0` where omitted), T and P, in SI."""

    amounts: tuple[float, ...]
    t: float
    p: float


def _seedable(layout: ConnectionLayout) -> bool:
    """A layout a tear seed can represent (W4-D5): one substream, no attribute slot, `h` then
    `P` after the carried amounts."""
    return (
        len(layout.substreams) == 1
        and len(layout.slots) == sum(len(sub.carried) for sub in layout.substreams) + 2
        and layout.slots[-2].field == "h"
        and layout.slots[-1].field == "P"
    )


def hint_seeds(
    document: Mapping[str, Any], layouts: Mapping[str, ConnectionLayout]
) -> tuple[dict[str, TearSeed], list[Coded]]:
    """The declared tears (W3-cycle-start W4-D1, W4-D2, §4.1): every material connection whose
    `initialization_hint` is a non-empty object, its seed read from the hint. The keys are the
    connection's rendered variable ids, matched by equality: each carried amount's (omitted:
    `+0.0`), `<connection>~T` and `<connection>~P` (both required), each read in SI as an
    instance parameter is. A connection the seed cannot represent is
    `construct_unavailable(initialization_hint:<connection>, unassigned)`; each key it cannot
    read (unknown, absent, of another kind, unconvertible, non-finite, an amount < 0, T or P
    <= 0) is one `initialization_hint_invalid(<connection>, <key>)`, in key order."""
    seeds: dict[str, TearSeed] = {}
    refusals: list[Coded] = []
    for connection in document["connections"]:
        hint = connection.get("initialization_hint")
        if not hint:
            continue  # None or {}: no hint
        c = connection["id"]
        layout = layouts.get(c)
        if connection["kind"] != "material" or layout is None or not _seedable(layout):
            params = {"construct": f"initialization_hint:{c}", "foundation": "unassigned"}
            refusals.append(Coded("construct_unavailable", params))
            continue
        seed, bad = _hint_seed(c, hint, layout)
        refusals.extend(
            Coded("initialization_hint_invalid", {"connection": c, "key": key}) for key in bad
        )
        if seed is not None:
            seeds[c] = seed
    return seeds, refusals


def _hint_seed(
    connection: str, hint: Mapping[str, Any], layout: ConnectionLayout
) -> tuple[TearSeed | None, list[str]]:
    """The seed of a `_seedable` connection's `hint`, or `None` and the keys it cannot read."""
    slots = [layout.slots[i] for sub in layout.substreams for i in sub.carried]
    amounts = [layout.variable_id(slot) for slot in slots]
    t_id = VariableId(tuple(connection.split("/")), "T", (), None).render()
    p_id = layout.variable_id(layout.slots[-1])
    expected = {a: slot.quantity_kind for a, slot in zip(amounts, slots, strict=True)}
    expected.update({t_id: "temperature", p_id: "pressure"})
    found: dict[str, float] = {}
    bad = [
        key
        for key in sorted(set(hint) | {t_id, p_id})
        if not _hint_value(key, hint.get(key), expected.get(key), found, key in (t_id, p_id))
    ]
    if bad:
        return None, bad
    return TearSeed(tuple(found.get(a, 0.0) for a in amounts), found[t_id], found[p_id]), bad


def _hint_value(
    key: str,
    entry: Any,
    kind: str | None,
    found: dict[str, float],
    positive: bool,
) -> bool:
    """Reads one hint key into `found` (SI, signed zero normalised); `False` when it cannot."""
    if kind is None or not isinstance(entry, Mapping) or entry.get("kind") != kind:
        return False
    value = entry.get("value")
    if isinstance(value, bool) or not isinstance(value, int | float):
        return False
    try:
        converted, _ = convert_input_value(
            key, float(value), entry.get("unit"), kind, kind, "", None, {}
        )
    except UnitConversionError:
        return False
    if converted is None or not math.isfinite(converted):
        return False
    si = normalize_zero(float(converted))
    if si <= 0.0 if positive else si < 0.0:
        return False
    found[key] = si
    return True
