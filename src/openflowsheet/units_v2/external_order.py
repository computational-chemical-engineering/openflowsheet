"""The order in which a start opens the external units of a flowsheet, and the closed rings that
have none (ADR 0084; `docs/design/X27-external-models.md`, section 5.3).

Only a direct connection counts, from an outlet of one external unit to an inlet of another: the
outlets of any other unit are its own, and the opening rule does not move them. Each unit is given
as its (inlets, outlets), the names of its material connections.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping

__all__ = ["Ends", "closed_rings", "flow_order"]

#: The connections that enter a unit, and those that leave it.
type Ends = tuple[Collection[str], Collection[str]]


def flow_order(units: Mapping[str, Ends]) -> tuple[str, ...]:
    """`units` so that each comes after every unit that feeds it directly, else in the order given.
    Raises `ValueError` for a closed ring, which the check of the revision refuses."""
    left, order = dict(units), list[str]()
    while left:
        made = {c for _, outlets in left.values() for c in outlets}
        ready = next((name for name, (inlets, _) in left.items() if made.isdisjoint(inlets)), None)
        if ready is None:
            raise ValueError(f"a closed ring of external units: {', '.join(left)}")
        order.append(ready)
        del left[ready]
    return tuple(order)


def closed_rings(units: Mapping[str, Ends]) -> list[tuple[str, tuple[str, ...]]]:
    """Each closed ring once: its first unit in the order given, and the connections between its
    units, as the outlets name them. A unit that only hangs on a ring is not in it."""
    reached = {name: _reached(units, name) for name in units}
    rings = (
        tuple(other for other in units if other in reached[name] and name in reached[other])
        for name in units
    )
    return [(ring[0], _between(units, ring)) for ring in dict.fromkeys(rings) if ring]


def _between(units: Mapping[str, Ends], ring: Collection[str]) -> tuple[str, ...]:
    """The connections from a unit of `ring` to one of it."""
    into = {c for name in ring for c in units[name][0]}
    return tuple(c for name in ring for c in units[name][1] if c in into)


def _reached(units: Mapping[str, Ends], name: str) -> set[str]:
    """The units that `name` feeds, directly or through others."""
    found, out = set[str](), set(units[name][1])
    while new := {u for u, (into, _) in units.items() if u not in found and out & set(into)}:
        found |= new
        out = {c for unit in new for c in units[unit][1]}
    return found
