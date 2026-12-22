"""The method sets of a v2-compiled run (F4-BND §4.2; ADR 0063 D5 at run level).

A revision's `property_methods.overrides` assigns a registered method to an instance (admitted by
`revision_v2.validate.method_overrides` and `units_v2.binding.admit`); every other instance takes
the default. `resolve_overrides` maps each overridden instance to its method's descriptor, an
override naming the default dropped (same digest: no second composition, no boundary).
`distinct_methods` lists the override methods without repeats, sorted by id (UTF-8 bytes), the
order the run composes them in after the default. `lock_rows` is the data lock's `methods` rows:
one per (substream, method), so a revision with no override locks exactly the rows it did before.

A connection between two method sets is a method boundary (§4.5, §4.6): `boundary_keys` gives each
its producer and consumer side keys (§4.4), `admit_boundaries` its `BoundaryReport` (D5 (ii),
(iii) on the composed consumer; only the identity C is admitted), and `boundary_jumps` the
converged run's temperature jump, each side re-flashed at the carried (n, ĥ, P).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import TYPE_CHECKING, Any, Protocol

from openflowsheet.compile.spec import DomainError
from openflowsheet.material.basis import SpeciesBasis
from openflowsheet.material.boundary import (
    BoundaryRefusedError,
    BoundaryReport,
    BoundarySide,
    admit_composed,
)
from openflowsheet.material.model import StatePointRefusedError
from openflowsheet.records.lock import method_entry
from openflowsheet.registry.tokens import Coded
from openflowsheet.revision_v2.validate import method_overrides
from openflowsheet.units_v2.compile import UnitToCompile, unit_methods
from openflowsheet.verify.stream_point import StreamPointInput, reflash

if TYPE_CHECKING:
    from openflowsheet.material.layout import MaterialFacts
    from openflowsheet.material.model import MaterialModel
    from openflowsheet.registry import Registry
    from openflowsheet.registry.descriptor import Registered
    from openflowsheet.verify.v2_certificate import V2Evidence

__all__ = [
    "admit_boundaries",
    "boundary_jumps",
    "boundary_keys",
    "distinct_methods",
    "lock_rows",
    "resolve_overrides",
]

#: By boundary connection, its producer side's and its consumer side's `state_point` keys.
Keys = Mapping[str, tuple[str, str]]


class _Seam(Protocol):
    """What `boundary_keys` reads of the run's topology."""

    @property
    def boundaries(self) -> tuple[str, ...]: ...

    @property
    def units(self) -> tuple[UnitToCompile, ...]: ...

    @property
    def stream_methods(self) -> Mapping[str, str]: ...


def resolve_overrides(
    document: Mapping[str, Any], registry: Registry, default: Registered
) -> dict[str, Registered]:
    """Instance id -> the registered method of each admitted override whose id is not the
    default's (admission refused every other, so each id resolves)."""
    admitted, _ = method_overrides(document)
    return {
        instance: registry.resolve("property_method", method)
        for instance, method in admitted.items()
        if method != default.id
    }


def distinct_methods(overrides: Mapping[str, Registered]) -> tuple[Registered, ...]:
    """The override methods, each once, sorted by id in UTF-8 byte order."""
    by_id = {descriptor.id: descriptor for descriptor in overrides.values()}
    return tuple(by_id[i] for i in sorted(by_id, key=lambda i: i.encode("utf-8")))


def lock_rows(
    substreams: Iterable[str], default: Registered, overrides: Mapping[str, Registered]
) -> list[dict[str, str]]:
    """The lock's `methods` rows: per substream, the default's then each distinct override's."""
    methods = (default, *distinct_methods(overrides))
    return [
        method_entry(substream, descriptor) for substream in substreams for descriptor in methods
    ]


def _substream(document: Mapping[str, Any], connection: Mapping[str, Any]) -> Mapping[str, Any]:
    """The connection's substream entry (the slice: its definition's first)."""
    (definition,) = (
        d for d in document["materials"]["definitions"] if d["id"] == connection["definition"]
    )
    substream: Mapping[str, Any] = definition["substreams"][0]
    return substream


def boundary_keys(document: Mapping[str, Any], topology: _Seam) -> dict[str, tuple[str, str]]:
    """By boundary connection in id order (UTF-8): its producer side's key (`stream_methods`)
    and its consumer side's, the key of the unit at its `to` end (`unit_methods`)."""
    connections = {c["id"]: c for c in document["connections"]}
    units = {unit.binding.instance: unit for unit in topology.units}
    found = {}
    for c in sorted(topology.boundaries, key=lambda c: c.encode("utf-8")):
        consumer = units[connections[c]["to"]["instance"]]
        substream = _substream(document, connections[c])["id"]
        found[c] = (topology.stream_methods[c], unit_methods(consumer, substream))
    return found


def admit_boundaries(
    document: Mapping[str, Any], keys: Keys, model: MaterialModel, facts: MaterialFacts
) -> tuple[BoundaryReport, ...]:
    """D5 at each boundary of `keys` (F4-BND §4.5): (i) is the consumer's composition's, (ii)
    and (iii) `admit_composed` on the true bases of the connection's substream (charges from
    `facts`). Raises `BoundaryRefusedError` for `species_basis_incompatible` and, where C is
    not the identity, `construct_unavailable(method_boundary_conversion:<c>, F4)`: one layout
    per connection cannot carry b′ = C b."""
    connections = {c["id"]: c for c in document["connections"]}
    found = []
    for c, (producer, consumer) in keys.items():
        entry = _substream(document, connections[c])
        components = tuple(entry["components"])
        charges = [facts.component_facts[i].charge for i in components]
        basis = SpeciesBasis.true_basis(components, charges)
        produced, consumed = (
            BoundarySide(model.composition(key).method, basis) for key in (producer, consumer)
        )
        bridges = model.composition(consumer).provider.describe_method().bridges
        report = admit_composed(
            c,
            produced,
            consumed,
            bridges,
            definition=connections[c]["definition"],
            substream=entry["id"],
        )
        if not report.identity:
            construct = {"construct": f"method_boundary_conversion:{c}", "foundation": "F4"}
            coded = Coded("construct_unavailable", construct)
            raise BoundaryRefusedError(coded, f"/connections/{c}")
        found.append(report)
    return tuple(found)


def boundary_jumps(
    reports: Sequence[BoundaryReport], keys: Keys, evidence: V2Evidence, converged: bool
) -> tuple[BoundaryReport, ...]:
    """Each report with its jump (F4-BND §4.6): at a converged state where the connection's
    amounts are not all exactly 0.0, T_A and T_B of `reflash` at the carried (n, ĥ, P) under
    the producer's and the consumer's key, each on its own `detached()` solver model; else, or
    where either side refuses, the reason the jump is absent."""
    index = {v: i for i, v in enumerate(evidence.variable_ids)}
    slots = {stream.connection: stream for stream in evidence.streams}
    found = []
    for report in reports:
        stream = slots[report.connection]
        n = tuple(evidence.x[index[a]] for a in stream.amounts)
        if not converged or all(amount == 0.0 for amount in n):
            found.append(report.with_unevaluated("zero_flow" if converged else "not_converged"))
            continue
        h, pressure = evidence.x[index[stream.h]], evidence.x[index[stream.pressure]]
        try:
            t_a, t_b = (
                _temperature(
                    evidence.solver_model, StreamPointInput(stream.connection, n, h, pressure, key)
                )
                for key in keys[report.connection]
            )
        except (DomainError, StatePointRefusedError):
            found.append(report.with_unevaluated("refused"))
            continue
        found.append(report.with_jump(t_a, t_b))
    return tuple(found)


def _temperature(model: MaterialModel, stream: StreamPointInput) -> float:
    """The mixture T of `stream` re-flashed on a detached copy of `model`."""
    _, evaluation, _ = reflash(model.detached(), stream)
    return float(evaluation.values[0])
