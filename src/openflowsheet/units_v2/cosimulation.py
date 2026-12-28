"""A unit that integrates itself, execution class `cosimulation` (ADR 0065 D14; ADR 0083 D8).

What such a unit keeps in time is not in x but in its *child* (`dynamic.exchange.Child`), an object
that the unit's model makes for a run (`CosimulatedUnit.child`). Its manifest names in `exchange`
the signal inlets whose values the child `receives` and the energy ports of which it `gives` the
mean flow over an interval. Each such flow is a real discrete state of the unit, `z[<port>]`
(`given_flow`), which an exchange writes and the unit's row for the port reads.

**What can be connected.** The child is an object in the run's process, so this version connects a
unit written in Python and no FMU or other program. Model exchange is the preferred form: a unit
that can give its states as columns of x does so, because the certificate then reaches them. The
documentation of a co-simulated unit says why it is not that. An event of the flowsheet's state
that falls on an exchange fires just after it, so the child gets the values from after the event
one interval later.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Final, Protocol

from openflowsheet.material.vid import VariableId
from openflowsheet.units_v2.types import DiscreteState, UnitModelV2

if TYPE_CHECKING:
    from openflowsheet.dynamic.exchange import Child
    from openflowsheet.registry.descriptor import Registered

__all__ = ["COSIMULATION", "CosimulatedUnit", "exchange_problem", "exchanges", "given_flow"]

COSIMULATION: Final = "cosimulation"


class CosimulatedUnit(UnitModelV2, Protocol):
    """A v2 unit whose manifest has an `exchange`."""

    def child(self) -> Child:
        """A new child for one run. The run closes it."""


def given_flow(instance: str, port: str, quantity_kind: str = "heat_rate") -> DiscreteState:
    """The state that holds what the child gives at `port`, 0 until the first exchange. A unit
    contributes it with its parameter `(id, initial)`."""
    name = VariableId(tuple(instance.split("/")), "z", (port,)).render()
    return DiscreteState(name, instance, None, 0.0, quantity_kind=quantity_kind)


def exchanges(unit: Registered) -> bool:
    """Whether `unit` is co-simulated and says what it exchanges."""
    manifest = unit.payload
    return manifest["execution"]["class"] == COSIMULATION and manifest.get("exchange") is not None


def exchange_problem(manifest: Mapping[str, Any]) -> str | None:
    """The pointer of the first member of `exchange` that is not as it must be: only a co-simulated
    unit has one; it receives by signal inlets and gives by energy ports."""
    exchange = manifest.get("exchange")
    if exchange is None:
        return None
    if manifest["execution"]["class"] != COSIMULATION:
        return "/exchange"
    ports = manifest["ports"]
    signals = {p["name"] for p in ports if (p["kind"], p["direction"]) == ("signal", "inlet")}
    known = {"receives": signals, "gives": {p["name"] for p in ports if p["kind"] == "energy"}}
    wrong = (
        f"/exchange/{member}/{at}"
        for member, names in known.items()
        for at, name in enumerate(exchange[member])
        if name not in names
    )
    return next(wrong, None)
