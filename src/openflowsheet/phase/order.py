"""The canonical order of active phases (ADR 0064 D3, Q4.R3; ADR 0062 D6).

Q4.R3 orders a point's active set exactly lexicographically: the family by registration order
(`VAPOR`, `LIQUID`, `FLUID`, `SOLID`), then the qualifier, then, among interchangeable slots of one
family and qualifier, the key vector (declared keys, else water first, then definition order; for
FLUID next v̂; then mass). At C = 1 each of the VAPOR and LIQUID families has at most one slot, so
the order is `PhaseId.sort_key`'s and the slot key vector is never consulted: a set holding two
slots of one family is refused here (it needs F5-WO1's slot ordering).
"""

from __future__ import annotations

from collections.abc import Iterable

from openflowsheet.material.phase_id import PhaseId, PhaseSet, phase_set

__all__ = ["canonical"]


def canonical(phases: Iterable[PhaseId]) -> PhaseSet:
    """`phases` in Q4.R3's order (VAPOR slot, then LIQUID); `ValueError` for two slots of one
    family and qualifier (C > 1's ordering, F5-WO1) or an empty set."""
    ordered = phase_set(phases)
    families = [(p.family, p.qualifier) for p in ordered]
    if len(set(families)) != len(families):
        raise ValueError("two slots of one family: Q4.R3's slot key vector is F5-WO1's")
    return ordered
