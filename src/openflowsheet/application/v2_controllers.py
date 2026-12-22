"""`std.pid` on the compiled route (ADR 0065 D10, LINE07 F6-WO7b): its signal ports' wiring and
its instance refusals.

- **Wiring** (`signal_ports`): each signal connection with a unit port end gives that port its
  `<c>~s`, of the connection's quantity kind and dimension (`WiringV2.kinds`, DECISION
  F6-WO7b-2), and a `BoundConnection` without a definition or carried index (ADR 0065 D1).
- **Refusals** (`controller_refusals`): D2's `out_min <= out_max` is
  `parameter_quantity_invalid(<instance>, out_min)` (Q-F6-WO7b-B); steady mode without integral
  action (`law: p`) is `mode_unsupported(steady, proportional_only)` (Q-F6-WO7b-C).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from openflowsheet.registry.tokens import Coded
from openflowsheet.units import KINDS, convert_input_value
from openflowsheet.units_v2.controller import MODEL
from openflowsheet.units_v2.signals import signal_variable_id
from openflowsheet.units_v2.types import BoundConnection

__all__ = ["PID", "SignalPorts", "controller_refusals", "signal_ports"]

PID: Final = MODEL


class SignalPorts:
    """An instance's signal ports: variables and bound connections by port, and each
    variable's (kind, dimension)."""

    def __init__(self) -> None:
        self.variables: dict[str, tuple[str, ...]] = {}
        self.bound: dict[str, tuple[BoundConnection, ...]] = {}
        self.kinds: dict[str, tuple[str, tuple[int, ...]]] = {}


def signal_ports(document: Mapping[str, Any], instance: str) -> SignalPorts:
    """The instance's signal port ends, in `connections` order (module docstring)."""
    found = SignalPorts()
    for connection in document["connections"]:
        if connection["kind"] != "signal":
            continue
        for end in ("from", "to"):
            point = connection[end]
            if point.get("instance") != instance or "port" not in point:
                continue
            port, kind = point["port"], connection["quantity_kind"]
            variable = signal_variable_id(connection["id"])
            found.variables[port] = (*found.variables.get(port, ()), variable)
            bound = BoundConnection(connection["id"], None, ())
            found.bound[port] = (*found.bound.get(port, ()), bound)
            found.kinds[variable] = (kind, tuple(KINDS[kind]))
    return found


def controller_refusals(instance: Mapping[str, Any]) -> list[Coded]:
    """A `std.pid` instance's refusals (module docstring); none for another model."""
    if instance["model"]["id"] != PID:
        return []
    parameters = instance["parameters"]
    refusals = []
    low, high = parameters.get("out_min"), parameters.get("out_max")
    if isinstance(low, Mapping) and isinstance(high, Mapping) and _si(low) > _si(high):
        refusals.append(
            Coded(
                "parameter_quantity_invalid", {"instance": instance["id"], "parameter": "out_min"}
            )
        )
    if parameters.get("law") == "p":
        refusals.append(
            Coded("mode_unsupported", {"mode": "steady", "reason": "proportional_only"})
        )
    return refusals


def _si(entry: Mapping[str, Any]) -> float:
    kind = entry["kind"]
    value, _ = convert_input_value("limit", entry["value"], entry["unit"], kind, kind, "", None, {})
    return float(value)
