"""ADR 0065 D10's energy connections on the compiled route (LINE07 F6-WO7c; ruling L07-SPEC1 S1).

An energy connection `<c>` is one variable, `<c>~Q` (`heat-v1`) or `<c>~W` (`work-v1`): the energy
flow from its `from` unit to its `to` unit (S1-R1). Each endpoint unit reads `sigma` times it in
place of its port variable `Q[<port>]` or `W[<port>]`, in the port's own convention (S1-R2). An
energy port's direction is that convention only, so any port may be at either end (S1-R3).

The unit's code knows none of this. It declares and contributes with the port unconnected; the
compiler then has its rows read the port variable as `+<c>~Q` or `-<c>~Q` (`connected`) and drops
the port variable from the problem, so the unit owns none and no coupling row exists. The
declaration D3 records is the connected one (`connected_binding`). The starts and the re-seeds use
the same port readings (`port_values`, `connection_values`). The ids are spelled here as
`material.vid` renders them (as `units_v2.signals` does; the module imports no compiler layer).
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Final

from openflowsheet.units_v2.types import BoundConnection, ContributionV2, UnitBinding
from openflowsheet.units_v2.unit_blocks import connected_blocks

if TYPE_CHECKING:
    from openflowsheet.compile.spec import RowBuilder

__all__ = [
    "EnergyConnection",
    "EnergyPort",
    "connected",
    "connected_binding",
    "connection_values",
    "energy_variable_id",
    "port_reads",
    "port_values",
    "sigma",
]

#: Each energy definition's variable field (D4) and quantity kind.
_DEFINITIONS: Final[Mapping[str, tuple[str, str]]] = {
    "heat-v1": ("Q", "heat_rate"),
    "work-v1": ("W", "power"),
}


def sigma(end: str, direction: str) -> float:
    """S1-R2: +1.0 when the positive direction of a port of `direction` (`inlet`: into the unit;
    `outlet`: out of it) at `end` (`from`, `to`) is the connection's, -1.0 otherwise."""
    return 1.0 if (end == "to") == (direction == "inlet") else -1.0


def energy_variable_id(connection: str, definition: str) -> str:
    """D10: an energy connection's variable, `<c>~Q` or `<c>~W`."""
    return f"{connection}~{_DEFINITIONS[definition][0]}"


@dataclass(frozen=True)
class EnergyPort:
    """One end of an energy connection: the unit's port and its `sigma`."""

    instance: str
    port: str
    sigma: float

    @property
    def variable(self) -> str:
        """D4's id of the port's variable, the unit's own while the port is unconnected."""
        return f"{self.instance}~{'W' if self.port == 'work' else 'Q'}[{self.port}]"


@dataclass(frozen=True)
class EnergyConnection:
    """One energy connection resolved (module docstring): its id, its definition and its ends."""

    id: str
    definition: str
    ends: tuple[EnergyPort, ...]

    @property
    def variable(self) -> str:
        return energy_variable_id(self.id, self.definition)

    @property
    def kind(self) -> str:
        return _DEFINITIONS[self.definition][1]


#: An instance's connected port variables: port variable id -> (connection variable id, sigma).
PortReads = Mapping[str, tuple[str, float]]


def port_reads(energies: Sequence[EnergyConnection], instance: str) -> PortReads:
    return {
        end.variable: (energy.variable, end.sigma)
        for energy in energies
        for end in energy.ends
        if end.instance == instance
    }


def port_values(reads: PortReads, values: Mapping[str, float]) -> dict[str, float]:
    """Each connected port variable's value, where `values` holds its connection's."""
    return {
        port: _signed(sign, values[variable])
        for port, (variable, sign) in reads.items()
        if variable in values
    }


def connection_values(reads: PortReads, values: Mapping[str, float]) -> dict[str, float]:
    """`values` with each connected port variable replaced by its connection's (sigma is its own
    inverse); every other entry as it is, in order."""
    found = {}
    for vid, value in values.items():
        variable, sign = reads.get(vid, (vid, None))
        found[variable] = value if sign is None else _signed(sign, value)
    return found


def _signed(sign: float, value: float) -> float:
    """`sign * value`, a zero as +0.0."""
    return sign * value + 0.0


def connected_binding(binding: UnitBinding, energies: Sequence[EnergyConnection]) -> UnitBinding:
    """`binding` with the instance's energy connections on their ports (D3: `declare` then owns
    no variable for them)."""
    ports = {
        end.port: (BoundConnection(energy.id, None, ()),)
        for energy in energies
        for end in energy.ends
        if end.instance == binding.instance
    }
    return replace(binding, ports={**binding.ports, **ports}) if ports else binding


class _PortSymbols(Mapping[str, Any]):
    """A row's symbols with each connected port variable read as sigma times its connection's."""

    def __init__(self, symbols: Mapping[str, Any], reads: PortReads) -> None:
        self._symbols, self._reads = symbols, reads

    def __getitem__(self, key: str) -> Any:
        read = self._reads.get(key)
        if read is None:
            return self._symbols[key]
        variable, sign = read
        return self._symbols[variable] if sign > 0.0 else -self._symbols[variable]

    def __iter__(self) -> Iterator[str]:
        return iter(self._symbols)

    def __len__(self) -> int:
        return len(self._symbols)


def _reading(build: RowBuilder, reads: PortReads) -> RowBuilder:
    def read(symbols, outputs, parameters, algebra):  # type: ignore[no-untyped-def]
        return build(_PortSymbols(symbols, reads), outputs, parameters, algebra)

    return read


def connected(contribution: ContributionV2, reads: PortReads) -> ContributionV2:
    """`contribution` with its rows and blocks reading the connections and without the connected
    port variables; itself when no port is connected."""
    if not reads:
        return contribution
    unowned = set(reads) - {v.vid for v in contribution.owned_variables}
    if unowned:
        raise ValueError(f"connected energy ports without a variable: {sorted(unowned)}")
    blocks, block_inputs = connected_blocks(contribution, reads)
    return replace(
        contribution,
        blocks=blocks,
        block_inputs=block_inputs,
        rows=tuple(
            replace(row, equation=replace(row.equation, build=_reading(row.equation.build, reads)))
            for row in contribution.rows
        ),
        owned_variables=tuple(v for v in contribution.owned_variables if v.vid not in reads),
    )
