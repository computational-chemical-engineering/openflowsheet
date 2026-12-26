"""What the rows of the reactor units share (X13-spec 2.1, 3.2, 3.3): the inlet sums over a port of
several connections, the pressure and energy rows, the zero-flow form and the reactivation.

    side = ReactorSide(wiring.material)               # the inlets and the one outlet
    side.amount_in(x, "CO"), side.enthalpy_in(x)      # n_I,c and Σ_k ṁ_k ĥ_k, from +0.0

The sums run over the connections in the port's order. `std.conversion_reactor` has its own copies:
its module is the implementation set of a shipped descriptor.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from openflowsheet.std import (
    dimension,
    material_port,
    row_entry,
    stream,
)
from openflowsheet.units_v2.forms import port_dormant
from openflowsheet.units_v2.types import (
    OpeningView,
    ReseedValue,
    RowSpecV2,
    ZeroFlowFormInstance,
    algebraic_row,
)

__all__ = [
    "DORMANT",
    "DORMANT_FORM",
    "ENERGY_ROWS",
    "PORTS",
    "P_SPEC",
    "ReactorSide",
    "components_of",
    "energy_rows",
    "outlet_enthalpy",
]

PORTS: Final = [
    {**material_port("inlet", "inlet"), "multiplicity": "many"},
    material_port("outlet", "outlet"),
    {
        "name": "duty",
        "kind": "energy",
        "direction": "inlet",
        "multiplicity": 1,
        "subset_fill": False,
    },
]
P_SPEC: Final = {
    "name": "p_spec",
    "quantity_kind": "pressure",
    "structural": False,
    "domain": {"min": 0, "integer": False},
    "manipulable": False,
}
#: The rows every reactor has: P_O = p_spec and Q + Ḣ_I = ṁ_O ĥ_O.
ENERGY_ROWS: Final = [
    row_entry("rx_p", "pressure", "P_out - p_spec = 0"),
    row_entry("rx_energy", "heat_rate", "Q + mdot_in h_in - mdot_out h_out = 0"),
]
#: The manifest's zero-flow form of a reactor without rates, as `std.conversion_reactor`'s.
DORMANT: Final = {
    "id": "reactor_dormant",
    "trigger": {"port": "outlet"},
    "swap": ["rx_energy"],
    "labels": [{"row": "h_label", "field": "h", "label": "first_inlet"}],
}
DORMANT_FORM: Final = ZeroFlowFormInstance(
    "reactor_dormant", ("port", "outlet"), ("rx_energy",), (("h_label", "h", "first_inlet"),)
)


def components_of(connection: Any) -> tuple[str, ...]:
    """The carried components of a one-substream connection, in its carried order."""
    (substream,) = connection.substreams
    return tuple(
        "][".join(str(part) for part in connection.slots[i].index) for i in substream.carried
    )


class ReactorSide:
    """The material side of a reactor: its inlets and its outlet as the rows read them."""

    def __init__(self, material: Mapping[str, Any]) -> None:
        (outlet,) = material["outlet"]
        self.intos = [stream(c) for c in material["inlet"]]
        self.out = stream(outlet)
        #: The outlet's amount variables by component.
        self.outlet = dict(zip(components_of(outlet), self.out.amounts, strict=True))
        self._feeds: dict[str, list[str]] = {}
        for connection, into in zip(material["inlet"], self.intos, strict=True):
            for c, amount in zip(components_of(connection), into.amounts, strict=True):
                self._feeds.setdefault(c, []).append(amount)

    def amount_in(self, x: Mapping[str, Any], component: str) -> Any:
        """n_I,c, over the inlets that carry c."""
        total: Any = 0.0
        for amount in self._feeds.get(component, ()):
            total = total + x[amount]
        return total

    def enthalpy_in(self, x: Mapping[str, Any]) -> Any:
        """Ḣ_I = Σ_k ṁ_k ĥ_k."""
        total: Any = 0.0
        for into in self.intos:
            total = total + into.mass_flow(x) * x[into.h]
        return total


def energy_rows(side: ReactorSide, duty: str, p_spec: str) -> list[RowSpecV2]:
    """`ENERGY_ROWS` built on `side`, with the ids of the duty and of the parameter `p_spec`."""

    def rx_p(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
        return x[side.out.pressure] - p[p_spec]

    def rx_energy(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
        return x[duty] + side.enthalpy_in(x) - side.out.mass_flow(x) * x[side.out.h]

    return [
        algebraic_row("rx_p", rx_p, "pressure", dimension("pressure")),
        algebraic_row("rx_energy", rx_energy, "heat_rate", dimension("heat_rate")),
    ]


def outlet_enthalpy(duty: str, opening: OpeningView) -> ReseedValue:
    """D8 `unit_code` of every reactor: ĥ_O = (Ḣ_I + Q)/ṁ_O at the opening; at a dormant outlet the
    form's label, ĥ of the first inlet (as `std.conversion_reactor`)."""
    side, values = ReactorSide(opening.material), opening.values
    if port_dormant(tuple(values[a] for a in side.out.amounts)):
        return ReseedValue(values[side.intos[0].h])
    flow = side.enthalpy_in(values) + values[duty]
    return ReseedValue(flow / side.out.mass_flow(values))
