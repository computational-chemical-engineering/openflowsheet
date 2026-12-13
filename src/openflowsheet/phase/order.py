"""The canonical order of active phases (ADR 0064 D3, Q4.R2-R5; ADR 0062 D6).

**Ids** (`canonical`): a set of ids in `PhaseId.sort_key`'s order (family by registration order
`VAPOR`, `LIQUID`, `FLUID`, `SOLID`, then qualifier, then ordinal), whose slots of each family
and qualifier are a prefix 1..k (Q4.R2; `{LIQUID.2}` alone is never constructed, Q4.A6).

**Slots** (`order`, Q4.R3): among interchangeable slots of one family and qualifier the ordinal
follows the key vector, compared **exactly** (IEEE, signed zeros normalised) and ascending, so
the slot richer in the first differing key takes the higher ordinal: x over the declared
`phase_order_keys`, else water first, then every other component in definition order
(`key_components`); for FLUID next v̂ (specific volume); last the slot's mass. Phases tied on
every key are bitwise identical, so the order is total. Thresholds only flag (Q4.R5): for each
pair adjacent in that order the deciding key's |Δx| ≤ 10 τ_comp (for v̂ |Δ ln v̂|) flags
`near_threshold`; max_c |Δx_c| ≤ τ_comp (and, for FLUID, |Δ ln v̂| ≤ τ_comp) flags the pair
`indistinguishable` (Q5.R4's `near_critical` limitation). The mass key decides but never flags.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Final

from openflowsheet.material.phase_id import PhaseId, PhaseSet, phase_set

__all__ = [
    "TAU_COMP",
    "Ordered",
    "PairFlag",
    "SlotKey",
    "canonical",
    "key_components",
    "order",
]

#: Q4.R3's composition tolerance (flags only).
TAU_COMP: Final = 1e-6


def canonical(phases: Iterable[PhaseId]) -> PhaseSet:
    """`phases` in `PhaseId.sort_key`'s order; `ValueError` for an empty set or a family and
    qualifier whose ordinals are not 1..k (Q4.R2's prefix)."""
    ordered = phase_set(phases)
    chains: dict[tuple[str, str | None], list[int]] = {}
    for p in ordered:
        chains.setdefault((p.family, p.qualifier), []).append(p.ordinal)
    for (family, qualifier), ordinals in chains.items():
        if ordinals != list(range(1, len(ordinals) + 1)):
            name = family if qualifier is None else f"{family}({qualifier})"
            raise ValueError(f"{name} ordinals {ordinals} are not a prefix 1..k (Q4.R2)")
    return ordered


@dataclass(frozen=True, slots=True)
class SlotKey:
    """One active slot as Q4.R3 reads it: its family and qualifier, mole fractions `x` on the
    method's composition basis (definition order), specific volume `v_hat` (FLUID only) and
    mass."""

    family: str
    qualifier: str | None
    x: tuple[float, ...]
    v_hat: float | None
    mass: float


@dataclass(frozen=True, slots=True)
class PairFlag:
    """Q4.R5's flag on two slots adjacent in canonical order (`low` < `high`)."""

    low: PhaseId
    high: PhaseId
    key: str
    delta: float
    near_threshold: bool
    indistinguishable: bool


@dataclass(frozen=True, slots=True)
class Ordered:
    """`ids[k]` labels `slots[permutation[k]]`; both run in canonical (`sort_key`) order."""

    permutation: tuple[int, ...]
    ids: PhaseSet
    flags: tuple[PairFlag, ...]


def key_components(
    components: Sequence[str], declared: Sequence[str] | None = None, water: str | None = None
) -> tuple[int, ...]:
    """Q4.R3's composition keys as component indices: `declared` (`phase_order_keys`), else
    `water` (the component whose InChIKey is water's) first, then definition order."""
    if declared:
        return tuple(components.index(c) for c in declared)
    first = [components.index(water)] if water is not None and water in components else []
    return (*first, *(i for i in range(len(components)) if i not in first))


def _normal(value: float) -> float:
    return value + 0.0  # -0.0 -> +0.0


def _vector(slot: SlotKey, keys: Sequence[int]) -> tuple[float, ...]:
    vector = [_normal(slot.x[i]) for i in keys]
    if slot.family == "FLUID" and slot.v_hat is not None:
        vector.append(_normal(slot.v_hat))
    vector.append(_normal(slot.mass))
    return tuple(vector)


def order(slots: Sequence[SlotKey], keys: Sequence[int]) -> Ordered:
    """Q4.R3's labels of `slots` and Q4.R5's flags (module docstring)."""
    chains: dict[tuple[str, str | None], list[int]] = {}
    for index, slot in enumerate(slots):
        chains.setdefault((slot.family, slot.qualifier), []).append(index)
    labelled: list[tuple[PhaseId, int]] = []
    flags: list[PairFlag] = []
    for (family, qualifier), members in chains.items():
        ranked = sorted(members, key=lambda i: _vector(slots[i], keys))
        ids = [PhaseId(family, qualifier, k + 1) for k in range(len(ranked))]
        labelled.extend(zip(ids, ranked, strict=True))
        for k in range(len(ranked) - 1):
            flags.append(_flag(slots[ranked[k]], slots[ranked[k + 1]], ids[k], ids[k + 1], keys))
    labelled.sort(key=lambda item: item[0].sort_key())
    return Ordered(tuple(i for _, i in labelled), canonical(p for p, _ in labelled), tuple(flags))


def _flag(a: SlotKey, b: SlotKey, low: PhaseId, high: PhaseId, keys: Sequence[int]) -> PairFlag:
    fluid = a.family == "FLUID" and a.v_hat is not None and b.v_hat is not None
    d_ln_v = abs(math.log(b.v_hat) - math.log(a.v_hat)) if fluid else math.inf  # type: ignore[arg-type]
    key, delta, near = "mass", abs(b.mass - a.mass), False
    for i in keys:
        if _normal(a.x[i]) != _normal(b.x[i]):
            key, delta = f"x[{i}]", abs(b.x[i] - a.x[i])
            near = delta <= 10.0 * TAU_COMP
            break
    else:
        if fluid and _normal(a.v_hat) != _normal(b.v_hat):  # type: ignore[arg-type]
            key, delta, near = "v_hat", d_ln_v, d_ln_v <= 10.0 * TAU_COMP
    span = max((abs(p - q) for p, q in zip(a.x, b.x, strict=True)), default=0.0)
    same = span <= TAU_COMP and (not fluid or d_ln_v <= TAU_COMP)
    return PairFlag(low, high, key, delta, near or same, same)
