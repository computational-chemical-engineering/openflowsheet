"""What the step loop (`dynamic/stepper.py`) needs of a compiled dynamic problem and cannot see: the
control volumes with their molar masses, and the terms of each balance that the volume's
connections carry (ADR 0066 Amendment 1, A-8: `net_inflow` apart from `sources`).

The terms come from the topology, not from the rows: a compiled row gives only the sum. A unit's
declared volume exchanges with all its connections, so a unit of two volumes, or a held attribute,
has no split that the topology could give, and is refused `construct_unavailable`.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from typing import TYPE_CHECKING, Any

from openflowsheet.dynamic.ledger import Balance, ConnectionTerm
from openflowsheet.dynamic.reader import Volume
from openflowsheet.dynamic.reopening import as_declared
from openflowsheet.dynamic.stepper import RunProblem
from openflowsheet.registry.tokens import Coded

if TYPE_CHECKING:
    from openflowsheet.application.v2_dynamic import DynamicBinding
    from openflowsheet.compiled import DifferentialPair
    from openflowsheet.material.layout import ConnectionLayout
    from openflowsheet.units_v2.compile import UnitToCompile
    from openflowsheet.units_v2.types import HoldupDecl

__all__ = ["LedgerRefusedError", "balances_of", "outlets_of", "run_problem", "volumes_of"]


class LedgerRefusedError(Exception):
    """`construct_unavailable`: a balance whose connections cannot be told from its sources."""

    def __init__(self, construct: str) -> None:
        super().__init__(f"construct_unavailable({construct}, X26)")
        params = {"construct": construct, "foundation": "X26"}
        self.coded = Coded("construct_unavailable", params)


def run_problem(binding: DynamicBinding) -> RunProblem:
    """`binding` as the step loop reads it, its problem as it was bound: a run leaves in it its
    last inputs and what its events wrote, and the next start would be solved with them. Raises
    `LedgerRefusedError`."""
    problem, holdups = binding.problem, binding.spec.holdups
    t0 = binding.spec.horizon.t0
    written = {s.id: float(s.initial) for s in binding.spec.discrete_states if s.values is None}
    problem.set_values(written | {i.target: i.value(0, t0) for i in binding.spec.time_inputs})
    as_declared(problem)
    pairs = binding.spec.differential_map
    return RunProblem(
        problem,
        binding.spec,
        binding.policy,
        volumes_of(problem, holdups),
        balances_of(problem, holdups, pairs),
        outlets_of(problem),
    )


def outlets_of(problem: Any) -> dict[str, tuple[str, str]]:
    """The (unit, port) that each carried amount of an outlet connection leaves by."""
    layouts = problem.topology.layouts
    return {
        layouts[name].variable_id(layouts[name].slots[i]): (unit.binding.instance, port)
        for unit in problem.topology.units
        for name, port in _outlet_ports(unit).items()
        for sub in layouts[name].substreams
        for i in sub.carried
    }


def _outlet_ports(unit: UnitToCompile) -> dict[str, str]:
    """The port of each outlet connection."""
    ports = {c.connection: port for port, found in unit.wiring.material.items() for c in found}
    return {name: ports[name] for name in unit.outlets if name in ports}


def volumes_of(problem: Any, holdups: Mapping[str, Sequence[HoldupDecl]]) -> tuple[Volume, ...]:
    """The volumes that hold amounts, each with its contents' molar masses."""
    found = []
    for unit, decl in _declared(problem, holdups):
        layouts = [layout for _, layout in _connections(problem, unit)]
        masses = next(
            sub.molar_masses
            for c in layouts
            for sub in c.substreams
            if sub.substream == decl.substream
        )
        name = unit.binding.instance
        volume = Volume(f"{name}#{decl.cv}", name, decl.amounts, tuple(map(float, masses)))
        found.append(volume)
    return tuple(found)


def balances_of(
    problem: Any, holdups: Mapping[str, Sequence[HoldupDecl]], pairs: Sequence[DifferentialPair]
) -> tuple[Balance, ...]:
    """The balance of every conserved holdup column, in the differential map's order."""
    terms: dict[str, tuple[ConnectionTerm, ...]] = {}
    for unit, decl in _declared(problem, holdups):
        connections = _connections(problem, unit)
        for k, column in enumerate(decl.amounts):
            terms[column] = tuple(_amount_terms(connections, decl.substream, k))
        for pair in pairs:
            if pair.holdup_kind == "internal_energy" and _of(pair.column, unit, decl):
                terms[pair.column] = tuple(_energy_terms(connections))
    held = [pair for pair in pairs if pair.kind == "holdup"]
    for pair in held:
        if pair.column not in terms:
            raise LedgerRefusedError(f"ledger_of_{pair.holdup_kind}")
    closed = _closed(problem, holdups)
    return tuple(
        Balance(p.column, p.row, str(p.holdup_kind), terms[p.column], p.column in closed)
        for p in held
    )


def _closed(problem: Any, holdups: Mapping[str, Sequence[HoldupDecl]]) -> set[str]:
    """The held amounts that only connections change: those of units without reactions. Transfers
    are refused at compilation (A-5)."""
    declared = _declared(problem, holdups)
    return {name for unit, d in declared if not unit.binding.reactions for name in d.amounts}


def _declared(
    problem: Any, holdups: Mapping[str, Sequence[HoldupDecl]]
) -> Iterator[tuple[UnitToCompile, HoldupDecl]]:
    units = {unit.binding.instance: unit for unit in problem.topology.units}
    for instance, volumes in holdups.items():
        if len({decl.cv for decl in volumes}) > 1:
            raise LedgerRefusedError("ledger_of_several_volumes")
        for decl in volumes:
            yield units[instance], decl


def _of(column: str, unit: UnitToCompile, decl: HoldupDecl) -> bool:
    return column.startswith(f"{unit.binding.instance}#{decl.cv}~")


def _connections(problem: Any, unit: UnitToCompile) -> list[tuple[int, ConnectionLayout]]:
    layouts = problem.topology.layouts
    signed = [(1, name) for name in unit.inlets] + [(-1, name) for name in unit.outlets]
    return [(sign, layouts[name]) for sign, name in signed]


def _amount_terms(
    connections: Sequence[tuple[int, ConnectionLayout]], substream: str, k: int
) -> Iterator[ConnectionTerm]:
    for sign, layout in connections:
        for sub in layout.substreams:
            if sub.substream == substream:
                slot = layout.slots[sub.carried[k]]
                yield ConnectionTerm(sign, (layout.variable_id(slot),), (1.0,))


def _energy_terms(connections: Sequence[tuple[int, ConnectionLayout]]) -> Iterator[ConnectionTerm]:
    """m h of each connection, m over all its substreams."""
    for sign, layout in connections:
        amounts = [
            layout.variable_id(layout.slots[i]) for s in layout.substreams for i in s.carried
        ]
        masses = [float(m) for s in layout.substreams for m in s.molar_masses]
        (h,) = (layout.variable_id(slot) for slot in layout.slots if slot.field == "h")
        yield ConnectionTerm(sign, tuple(amounts), tuple(masses), h)
