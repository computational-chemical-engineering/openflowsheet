"""Port routing of a state point's phases (ADR 0065 D9; Q4.R9, Q4.R13; F6-W4b2).

`route` is a pure function of a unit's `phase_routing` entry (`Routing`) and the point's active
phases (`Phase`: id, family, character, q, mass density) at a state. It calls no property method.

- **Groups.** The vapour group is every VAPOR phase and every FLUID phase whose `character` is
  `vapour_like`; the liquid group is the other fluid phases (confined ones included); SOLID phases
  stand apart.
- **Ports.** The vapour group leaves by `vapor`, or by the first port of `light_to_heavy` when
  `vapor` is null. The liquid group is ordered by mass density, ascending, an exact tie by canonical
  ordinal (the input order); its k-th phase leaves by the k-th port of `light_to_heavy`, phases
  beyond the last port by the last port. SOLID phases leave by `solids`, else by the last port.
  With one fluid phase this is Q4.R9 (`liquid_like` to the first liquid port, `vapour_like` to
  `vapor`); with two `split` candidates it is the legacy routing.
- **Flags** (ADR 0007 D2.4's `near_threshold`): every FLUID phase with |q - q*| <= 10 tau_char
  |q*| (`q(<phase>)`), and every adjacent liquid-group pair with |ln rho_a - ln rho_b| <= 10
  tau_rho, exact ties included (`rho(<a>|<b>)`); tau_char = tau_rho = 1e-6 (O-14), q* = 1
  (Venkatarathnam and Oellrich). Inside the vapour group nothing is ordered or flagged.

**The assignment** (`Assignment`) is the F1 discrete coordinate `phase_routing`'s value: the
groups, the liquid order and the port map. Its rendering lists every declared port as
`<port>=<phases>`, `+`-joined in routing order (vapour-group members first, in canonical order,
marked `*` when they leave by a port other than `vapor`; then the liquid-group members in density
order; then SOLID phases), `-` for a port with none, ports `;`-joined in declaration order. It is
injective on (groups, liquid order). **Adjacency** (`distance`): one transposition of
density-adjacent liquid-group phases, or one fluid phase moved between the groups, is one step.
`toward` is the controller's adjacent assignment on the way from a frozen assignment to a
recomputed one (DECISION F6-W4b2-5).
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Final

__all__ = [
    "Q_STAR",
    "TAU_CHAR",
    "TAU_RHO",
    "Assignment",
    "Phase",
    "Routed",
    "Routing",
    "distance",
    "port_amounts",
    "route",
    "toward",
]

#: O-14's thresholds and the identification rule's q* (Q4.R9, Q4.R13).
TAU_CHAR: Final = 1e-6
TAU_RHO: Final = 1e-6
Q_STAR: Final = 1.0
#: The flag band, in units of tau (D9: 10 tau).
_BAND: Final = 10.0


@dataclass(frozen=True, slots=True)
class Routing:
    """A unit's `phase_routing` entry (model manifest v2): the routed point and its ports."""

    point: str
    vapor: str | None
    light_to_heavy: tuple[str, ...]
    solids: str | None = None

    def __post_init__(self) -> None:
        if not self.light_to_heavy:
            raise ValueError(f"{self.point}: phase_routing needs a liquid port")

    @classmethod
    def from_manifest(cls, entry: Mapping[str, Any]) -> Routing:
        return cls(
            entry["point"], entry["vapor"], tuple(entry["light_to_heavy"]), entry.get("solids")
        )

    @property
    def ports(self) -> tuple[str, ...]:
        """Every declared port, in declaration order (`vapor`, `light_to_heavy`, `solids`)."""
        return tuple(p for p in (self.vapor, *self.light_to_heavy, self.solids) if p is not None)


@dataclass(frozen=True, slots=True)
class Phase:
    """One active phase as the router reads it: its id rendering (`FLUID.2`), family, character
    and q (FLUID only, else `None`) and mass density (kg/m3)."""

    id: str
    family: str
    character: str | None
    q: float | None
    rho: float


@dataclass(frozen=True, slots=True)
class Assignment:
    """`phase_routing`'s value (module docstring): the vapour group in canonical order, the liquid
    group in density order, the SOLID phases, and each declared port's phases."""

    vapour: tuple[str, ...]
    liquid: tuple[str, ...]
    solid: tuple[str, ...]
    ports: tuple[tuple[str, tuple[str, ...]], ...]
    #: Every phase in canonical order (the router's input order); the same at every assignment
    #: of one opening's phase set, so out of the comparison.
    order: tuple[str, ...] = field(default=(), compare=False)
    #: The routing entry the ports are of (renders the value; `toward` reassigns with it).
    routing: Routing | None = field(default=None, compare=False, repr=False)

    def port(self, name: str) -> tuple[str, ...]:
        return dict(self.ports)[name]

    def render(self) -> str:
        vapor = None if self.routing is None else self.routing.vapor

        def shown(phase: str, port: str) -> str:
            return f"{phase}*" if phase in self.vapour and port != vapor else phase

        return ";".join(
            f"{port}={'+'.join(shown(p, port) for p in phases) or '-'}"
            for port, phases in self.ports
        )


@dataclass(frozen=True, slots=True)
class Routed:
    """The router's answer: the assignment and its `near_threshold` flags."""

    assignment: Assignment
    near_threshold: tuple[str, ...] = ()


def _vapour_like(phase: Phase) -> bool:
    return phase.family == "VAPOR" or (phase.family == "FLUID" and phase.character == "vapour_like")


def _groups(phases: Sequence[Phase]) -> tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]:
    """(vapour group, liquid group by ascending density with the ordinal tie-break, SOLID)."""
    vapour = tuple(p.id for p in phases if _vapour_like(p))
    solid = tuple(p.id for p in phases if p.family == "SOLID")
    liquid = [(p.rho, k, p.id) for k, p in enumerate(phases) if p.id not in (*vapour, *solid)]
    return vapour, tuple(i for _, _, i in sorted(liquid)), solid


def assign(
    routing: Routing,
    vapour: Sequence[str],
    liquid: Sequence[str],
    solid: Sequence[str],
    order: Sequence[str] = (),
) -> Assignment:
    """The port map of the groups and the liquid order (module docstring)."""
    ports: dict[str, list[str]] = {port: [] for port in routing.ports}
    last = routing.light_to_heavy[-1]
    ports[routing.vapor or routing.light_to_heavy[0]].extend(vapour)
    for k, phase in enumerate(liquid):
        ports[routing.light_to_heavy[min(k, len(routing.light_to_heavy) - 1)]].append(phase)
    ports[routing.solids or last].extend(solid)
    return Assignment(
        tuple(vapour),
        tuple(liquid),
        tuple(solid),
        tuple((port, tuple(found)) for port, found in ports.items()),
        tuple(order),
        routing,
    )


def _flags(phases: Sequence[Phase], liquid: Sequence[str]) -> tuple[str, ...]:
    flags = [
        f"q({p.id})"
        for p in phases
        if p.family == "FLUID"
        and p.q is not None
        and abs(p.q - Q_STAR) <= _BAND * TAU_CHAR * abs(Q_STAR)
    ]
    rho = {p.id: p.rho for p in phases}
    for a, b in zip(liquid, liquid[1:], strict=False):
        if abs(math.log(rho[a]) - math.log(rho[b])) <= _BAND * TAU_RHO:
            flags.append(f"rho({a}|{b})")
    return tuple(flags)


def route(routing: Routing, phases: Sequence[Phase]) -> Routed:
    """Q4.R13 (module docstring); `phases` in canonical order (the flash's signature order)."""
    vapour, liquid, solid = _groups(phases)
    order = tuple(p.id for p in phases)
    return Routed(assign(routing, vapour, liquid, solid, order), _flags(phases, liquid))


def distance(a: Assignment, b: Assignment) -> int:
    """Adjacency (module docstring): 0 equal, 1 adjacent, 2 farther."""
    if a == b:
        return 0
    if a.solid != b.solid:
        return 2
    moved = set(a.vapour) ^ set(b.vapour)
    if len(moved) == 1:
        (phase,) = moved
        rest_a = tuple(p for p in a.liquid if p != phase)
        rest_b = tuple(p for p in b.liquid if p != phase)
        return 1 if rest_a == rest_b else 2
    if moved:
        return 2
    swaps = [k for k in range(len(a.liquid)) if a.liquid[k] != b.liquid[k]]
    if len(swaps) == 2 and swaps[1] == swaps[0] + 1:
        k = swaps[0]
        return 1 if (a.liquid[k], a.liquid[k + 1]) == (b.liquid[k + 1], b.liquid[k]) else 2
    return 2


def toward(frozen: Assignment, target: Assignment) -> Assignment:
    """The adjacent assignment on the way from `frozen` to `target` (DECISION F6-W4b2-5): `target`
    when adjacent; else, when the groups differ, the first phase in canonical order whose group
    changed moves, a
    phase entering the liquid group at its position in `target`'s order among the frozen liquid
    phases; else the first density-adjacent liquid pair that `target` orders the other way is
    transposed."""
    if distance(frozen, target) <= 1:
        return target
    routing = frozen.routing
    assert routing is not None
    moved = set(frozen.vapour) ^ set(target.vapour)
    if moved:
        phase = next(p for p in frozen.order if p in moved)
        if phase in frozen.vapour:
            vapour = tuple(p for p in frozen.vapour if p != phase)
            rank = {p: k for k, p in enumerate(target.liquid)}
            at = sum(1 for p in frozen.liquid if rank.get(p, -1) < rank[phase])
            liquid = (*frozen.liquid[:at], phase, *frozen.liquid[at:])
        else:
            vapour = tuple(p for p in frozen.order if p in (*frozen.vapour, phase))
            liquid = tuple(p for p in frozen.liquid if p != phase)
        return assign(routing, vapour, liquid, frozen.solid, frozen.order)
    rank = {p: k for k, p in enumerate(target.liquid)}
    order = list(frozen.liquid)
    for k in range(len(order) - 1):
        if rank[order[k]] > rank[order[k + 1]]:
            order[k], order[k + 1] = order[k + 1], order[k]
            break
    return assign(routing, frozen.vapour, order, frozen.solid, frozen.order)


def port_amounts(
    assignment: Assignment, amounts: Mapping[str, Sequence[float]]
) -> dict[str, tuple[float, ...]]:
    """Each declared port's per-component amounts: the sum, accumulated from +0.0 in the port's
    routing order, of its phases' `amounts` (phase id -> per-component amounts); a port with no
    phase is all +0.0 (dormant: the zero-flow machinery applies)."""
    width = len(next(iter(amounts.values()))) if amounts else 0
    found: dict[str, tuple[float, ...]] = {}
    for port, phases in assignment.ports:
        total = [0.0] * width
        for phase in phases:
            total = [t + a for t, a in zip(total, amounts[phase], strict=True)]
        found[port] = tuple(total)
    return found
