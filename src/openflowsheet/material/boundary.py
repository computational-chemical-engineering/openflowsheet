"""Method boundaries (ADR 0063 D5; foundation rulings Q2.R2, Q2.R8, Q3.R5; Q1.A6), F4-WO4b.

A connection whose two endpoint sides carry different method sets is a **method boundary**. The
consumer m′ evaluates the producer's stream iff

(i) every component of its side is anchored or bridged in m′ on the convention (`shifts`, ADR
    0063 D4; refusals `anchor_unavailable`, `convention_mismatch`, `anchor_undetermined`);
(ii) Q3.R5's integer C solves C A = A′ Π (`basis.boundary`, ADR 0062), and m′ evaluates
     `b′ = C b` in a fixed order (`convert`); with no integer C the boundary is refused
     `species_basis_incompatible`;
(iii) each dropped species is reported (`solid_candidate_dropped`, `species_dropped`), as
      `basis.Limitation`s on the report.

The anchor of a component is its record's (Q2.R2): no method enters it, so `method_set_shifts`
gives each method of a set the shifts it has alone, in any set order. Energy closes with no
boundary term (Q1 argument 2): the connection carries ĥ on the common convention and both sides
read the same Ḣ = ṁ ĥ. The report carries the temperature jump `T_B(ĥ) − T_A(ĥ)` as a non-R0
float, the consumer's PH temperature minus the producer's (`BoundaryReport.with_jump`).

`method_boundaries` is the run's seam: it pairs each connection's endpoint sides and returns the
connections whose method sets differ (DECISION F4-WO4b-1).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, Protocol

from openflowsheet.material.basis import Limitation, SpeciesBasis, boundary
from openflowsheet.methods.convention import (
    AnchorEvaluator,
    ConventionRefusedError,
    Record,
    Shifts,
    shifts,
)
from openflowsheet.registry.tokens import Coded

__all__ = [
    "Binding",
    "BoundaryAt",
    "BoundaryRefusedError",
    "BoundaryReport",
    "BoundarySide",
    "admit",
    "admit_composed",
    "convert",
    "method_boundaries",
    "method_set_shifts",
    "record_anchor",
]

#: An anchor rule: the record a method set's compositions read for one component (Q2.R2).
AnchorRule = Callable[[Record, Sequence[AnchorEvaluator]], Record]


class _Connection(Protocol):
    @property
    def connection(self) -> str: ...


class Binding(Protocol):
    """What the seam reads of a unit's binding (`units_v2.types.UnitBinding`, a layer above)."""

    @property
    def instance(self) -> str: ...

    @property
    def ports(self) -> Mapping[str, Sequence[_Connection]]: ...

    @property
    def method_sets(self) -> Mapping[str, str]: ...


class BoundaryRefusedError(Exception):
    """A refused method boundary: the typed refusal, the JSON pointer of the connection, and the
    reason the C solve gave (`species_basis_incompatible` only)."""

    def __init__(self, coded: Coded, pointer: str, reason: str = "") -> None:
        super().__init__(coded.code)
        self.coded = coded
        self.pointer = pointer
        self.reason = reason


@dataclass(frozen=True, slots=True)
class BoundaryAt:
    """Where a boundary is: the connection, its connection definition and the substream whose
    bases are compared, as the refusals name them."""

    connection: str
    definition: str
    substream: str

    @property
    def pointer(self) -> str:
        """The connection's JSON pointer."""
        return f"/connections/{self.connection}"


@dataclass(frozen=True, slots=True)
class BoundarySide:
    """One endpoint side: its method set's id, its conserved basis (S, A, z, R) and the solid
    candidates of its method (species -> phase rendering; the producer's only)."""

    method: str
    basis: SpeciesBasis
    solid_candidates: Mapping[str, str] | None = None


@dataclass(frozen=True, slots=True)
class BoundaryReport:
    """An admitted boundary (D5): the integer C (consumer groups × producer groups), the
    structural limitations, the consumer's bridges, and `T_B(ĥ) − T_A(ĥ)` (K) once known."""

    connection: str
    producer: str
    consumer: str
    conversion: tuple[tuple[int, ...], ...]
    limitations: tuple[Limitation, ...]
    bridges: tuple[Coded, ...]
    temperature_jump: float | None = None
    #: Why the jump is absent (`not_converged`, `zero_flow`, `refused`; F4-BND §4.6).
    unevaluated: str = "not_converged"

    @property
    def identity(self) -> bool:
        """C square and the identity, and no limitation: b′ = b, so the connection's one layout
        carries the stream on both sides (F4-BND §4.5)."""
        width = len(self.conversion)
        return not self.limitations and all(
            len(row) == width and all(entry == int(g == s) for s, entry in enumerate(row))
            for g, row in enumerate(self.conversion)
        )

    def with_jump(self, producer_temperature: float, consumer_temperature: float) -> BoundaryReport:
        """The report with `T_B(ĥ) − T_A(ĥ)`: the consumer's PH temperature at the carried ĥ
        minus the producer's, one rounding; a non-R0 float (never compared bitwise)."""
        return replace(self, temperature_jump=consumer_temperature - producer_temperature)

    def with_unevaluated(self, reason: str) -> BoundaryReport:
        """The report whose jump was not evaluated, and why (F4-BND §4.6)."""
        return replace(self, temperature_jump=None, unevaluated=reason)

    def as_notice(self) -> Coded:
        """The run's catalogued notice (F4-BND D6): `method_boundary` with `repr` of the jump
        when it is known, else `method_boundary_unevaluated` with the reason."""
        sides = {
            "connection": self.connection,
            "producer": self.producer,
            "consumer": self.consumer,
        }
        if self.temperature_jump is None:
            return Coded("method_boundary_unevaluated", {**sides, "reason": self.unevaluated})
        return Coded("method_boundary", {**sides, "temperature_jump": repr(self.temperature_jump)})

    def as_document(self) -> dict[str, Any]:
        return {
            "connection": self.connection,
            "producer": self.producer,
            "consumer": self.consumer,
            "conversion": [list(row) for row in self.conversion],
            "limitations": [
                {"code": item.code, "method": self.consumer, "subject": item.subject}
                for item in self.limitations
            ],
            "bridges": [coded.as_document() for coded in self.bridges],
            "temperature_jump": self.temperature_jump,
        }


def record_anchor(record: Record, methods: Sequence[AnchorEvaluator]) -> Record:
    """Q2.R2 (Amendment 2): the anchor is the record's own; the method set does not enter it."""
    del methods
    return record


def method_set_shifts(
    methods: Sequence[AnchorEvaluator],
    convention: str,
    components: Sequence[tuple[str, Record]],
    anchor_rule: AnchorRule = record_anchor,
) -> dict[str, Shifts]:
    """Each method's D4 constants within the set `methods` (in set order), by method id.
    `anchor_rule` is Q2.R2's; it is a parameter only for Q2.A9's mutation control (the former
    method-set clause). Raises `ConventionRefusedError` for the first refused method."""
    anchored = [(c, anchor_rule(record, methods)) for c, record in components]
    return {m.method: shifts(m, convention, anchored) for m in methods}


def admit(
    at: BoundaryAt,
    producer: BoundarySide,
    consumer: BoundarySide,
    evaluator: AnchorEvaluator,
    convention: str,
    components: Sequence[tuple[str, Record]],
) -> BoundaryReport:
    """D5's admission of the boundary `at` from `producer` to `consumer`: (i) the
    consumer's method `evaluator` anchors or bridges every component of its side (`components`,
    (id, record) in the consumer's order) on `convention`; (ii) the integer C of Q3.R5; (iii)
    the dropped species. Raises `BoundaryRefusedError` with the connection's pointer."""
    try:
        constants = shifts(evaluator, convention, components)
    except ConventionRefusedError as refused:
        raise BoundaryRefusedError(refused.coded, at.pointer) from refused
    return admit_composed(at, producer, consumer, constants.bridges)


def admit_composed(
    at: BoundaryAt,
    producer: BoundarySide,
    consumer: BoundarySide,
    bridges: tuple[Coded, ...],
) -> BoundaryReport:
    """D5 (ii) and (iii) where the consumer's composition already established (i) (the run:
    composing shifted every component onto the convention or was refused, F4-BND §4.5), with
    that composition's `bridges`: the integer C of Q3.R5 and the dropped species, as `admit`.
    Raises `BoundaryRefusedError` (`species_basis_incompatible`) with the connection's
    pointer."""
    found = boundary(producer.basis, consumer.basis, producer.solid_candidates)
    if not found.admitted or found.conversion is None:
        coded = Coded(
            "species_basis_incompatible", {"definition": at.definition, "substream": at.substream}
        )
        raise BoundaryRefusedError(coded, at.pointer, found.reason)
    return BoundaryReport(
        at.connection,
        producer.method,
        consumer.method,
        found.conversion,
        found.limitations,
        bridges,
    )


def convert(conversion: Sequence[Sequence[int]], amounts: Sequence[float]) -> tuple[float, ...]:
    """`b′ = C b` in a fixed order: per consumer group, b′ = 0.0, then b′ = b′ + C[g′][g]·b_g in
    producer group order, one rounding per product and per sum (no fma), each sum normalised to
    `+0.0`; an integer entry multiplies its double exactly where the product is representable."""
    found = []
    for row in conversion:
        total = 0.0
        for entry, amount in zip(row, amounts, strict=True):
            total = total + float(entry) * amount
        found.append(total + 0.0)
    return tuple(found)


def method_boundaries(
    bindings: Iterable[Binding], side_of: Callable[[str, str], str] | None = None
) -> tuple[str, ...]:
    """The seam: the connections whose endpoint sides carry different method sets, in first-seen
    order. A port's side is `side_of(instance, port)` (default: the binding's one side; ADR 0065
    D5's manifest port groups pass their own)."""
    seen: dict[str, set[str]] = {}
    for binding in bindings:
        for port, connections in binding.ports.items():
            side = side_of(binding.instance, port) if side_of else _only_side(binding)
            for bound in connections:
                seen.setdefault(bound.connection, set()).add(binding.method_sets[side])
    return tuple(connection for connection, sets in seen.items() if len(sets) > 1)


def _only_side(binding: Binding) -> str:
    (side,) = binding.method_sets
    return side
