"""The verifier's own reading of a v2 revision's energy connections (ADR 0062 D9, ADR 0065 D10;
L07-SPEC1 S1-R1, S1-R4), from the connections as the revision writes them.

The connection's variable is the energy its `from` unit gives and its `to` unit receives, so in
ADR 0001 D4.1's sign (into the unit) the one's input is minus the variable and the other's plus
it. No port direction enters. The compiler's sign function (`units_v2.energy`) is not used here:
a reading there that breaks this fails the unit's `energy_balance` row.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Final

__all__ = ["HEAT", "WORK", "connected_inputs", "connection_flow"]

HEAT: Final = "heat-v1"
WORK: Final = "work-v1"
_FIELDS: Final = {HEAT: "Q", WORK: "W"}


def connection_flow(connection: Mapping[str, Any], at: Mapping[str, float]) -> float:
    """The energy the connection's `from` unit gives its `to` unit at the state `at`."""
    return at[f"{connection['id']}~{_FIELDS[connection['definition']]}"]


def connected_inputs(
    connections: Sequence[Mapping[str, Any]],
    at: Mapping[str, float],
    instance: str,
    definition: str,
) -> tuple[float, ...]:
    """`instance`'s D4.1 inputs through its connections of `definition`, in document order, at the
    state `at` (by variable id)."""
    found: list[float] = []
    for connection in connections:
        if connection["definition"] != definition:
            continue
        flow = connection_flow(connection, at)
        if connection["from"]["instance"] == instance:
            found.append(-flow)
        if connection["to"]["instance"] == instance:
            found.append(flow)
    return tuple(found)
