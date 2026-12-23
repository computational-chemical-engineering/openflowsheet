"""`std.decanter` (X08 registration §4; E-F6-9): the VLLE drum, sheet §4.7's `std.flash` with the
routed port set {vapor, light, heavy} on `h_mass`; its rows restate `FLS-*` verbatim as `DEC-*`.

Ports `inlet` (one connection, as `std.flash`'s: the point's amounts are a port's, DECISION
F6-W5b4a-1; DECISION X08-WO2-1), the routed outlets `vapor`, `light` and `heavy` (ADR 0065 D9,
`phase_routing` of the point `drum`: `vapor` the vapour family, `light_to_heavy` the liquids by
density, Q4.A16's T3) and `duty` (energy, inlet; unconnected, so its variable is the unit-owned
`Q[duty]`, positive into the unit); parameter `pressure_drop` ΔP >= 0. Owned: ĥ_D `x[h]`
(`specific_enthalpy`). Point `drum`: PH(n_D, ĥ_D, P_D), n_D the inlet's amounts, P_D the `vapor`
port's P (DEC-P makes it P_1 - ΔP), the method's candidates, no declared phase. Rows:

- `dec_energy`: ṁ_1 ĥ_1 + Q - ṁ_D ĥ_D (`DEC-energy` = `FLS-energy`);
- `dec_h_<port>`: ṁ_port ĥ_port - Σ_{p -> port} n_p h_p (`DEC-h:<port>` = `FLS-h:<port>`),
  declared ṁ_port ĥ_port, the route subtracting the routed phases' enthalpy flows per opening
  (DECISION F6-W5b4a-2);
- `dec_p_<port>`: P_port - P_1 + ΔP (`DEC-P:<port>` = `FLS-P:<port>`).

`DEC-n:<port>:<c>` are the framework's routed rows `route_<port>_<k>` (ADR 0065 D9); `DEC-Pin:<k>`
has no row at one inlet connection. Duty is a specification Q - Q_spec = 0; a T specification on
a routed outlet is sheet C3's X-form row on the drum (`units_v2.compile`). Forms (the registration's
names, sheet §4.7's): `flash_dormant` (trigger `{port: inlet}`, swap `[dec_energy]`, label of U on
ĥ_D) and `flash_outlet_<port>` (trigger `{port: <port>}`, swap `[dec_h_<port>]`, label of U on the
port's ĥ). Reactivation: outlets `phase_outlet` from the opening's drum point; `t_seed` T_spec.
A lone liquid leaves by `light` whatever its density (D9, Q4.R13; registration finding F4).
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable, Mapping
from typing import Any, Final

from openflowsheet.std import (
    VERSION,
    common_manifest,
    declaration,
    descriptor,
    descriptor_sha256,
    dimension,
    heat_port,
    material_port,
    point_requests,
    row_entry,
    self_sha256,
    stream,
)
from openflowsheet.units_v2.routing import Routing
from openflowsheet.units_v2.types import (
    ContributionV2,
    OwnedVariable,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
    ZeroFlowFormInstance,
    algebraic_row,
)

__all__ = ["BUILDERS", "DESCRIPTOR", "MANIFEST", "Decanter"]

MODEL_ID: Final = "std.decanter"
#: The routed outlet ports, `vapor` first (registration §4; D9's `vapor`, `light_to_heavy`).
PORTS: Final = ("vapor", "light", "heavy")
ROUTING: Final = {
    "point": "drum",
    "vapor": "vapor",
    "light_to_heavy": ["light", "heavy"],
    "solids": None,
}
MANIFEST: Final = common_manifest(
    ports=[
        material_port("inlet", "inlet"),
        *(material_port(port, "outlet") for port in PORTS),
        {
            "name": "duty",
            "kind": "energy",
            "direction": "inlet",
            "multiplicity": 1,
            "subset_fill": False,
        },
    ],
    parameters=[
        {
            "name": "pressure_drop",
            "quantity_kind": "pressure",
            "structural": False,
            "domain": {"min": 0, "integer": False},
            "manipulable": True,
        },
    ],
    internal_variables=[{"name": "h", "field": "x", "quantity_kind": "specific_enthalpy"}],
    state_points=[
        {
            "id": "drum",
            "side": "main",
            "amounts": {"port": "inlet"},
            "spec": [["h", "specific"], ["P", "specific"]],
            "inputs": [{"variable": "h"}, {"port": "vapor"}],
            "candidates": "method",
            "outputs": ["T", "h"],
            "formulation": "procedural",
        }
    ],
    rows=[
        row_entry("dec_energy", "heat_rate", "mdot_in h_in + Q - mdot_D h_D = 0"),
        *(
            row_entry(
                f"dec_h_{port}", "heat_rate", f"mdot_{port} h_{port} - sum_(p->{port}) H_p = 0"
            )
            for port in PORTS
        ),
        *(row_entry(f"dec_p_{port}", "pressure", f"P_{port} - P_in + dp = 0") for port in PORTS),
    ],
    zero_flow_forms=[
        {
            "id": "flash_dormant",
            "trigger": {"port": "inlet"},
            "swap": ["dec_energy"],
            "labels": [{"row": "h_label_drum", "field": "h", "label": "first_inlet"}],
        },
        *(
            {
                "id": f"flash_outlet_{port}",
                "trigger": {"port": port},
                "swap": [f"dec_h_{port}"],
                "labels": [{"row": f"h_label_{port}", "field": "h", "label": "first_inlet"}],
            }
            for port in PORTS
        ),
    ],
    reactivation={port: {"kind": "phase_outlet", "point": "drum"} for port in PORTS},
    t_seed={"specification": True},
    phase_routing=[ROUTING],
    heat_ports=[heat_port("drum")],
    initialization={
        "strategy": "upstream_propagation",
        "notes": "ĥ_D = (ṁ_1 ĥ_1 + Q)/ṁ_D; outlets from the opening's drum point.",
    },
    causal_evaluation=False,
    semantic_roles=["separator"],
    # D16's generated case (scripts/coverage_matrix.py; DECISION F6-W5b6a-2)
    coverage={
        "feed": "liquid",
        "parameters": {"pressure_drop": {"value": 0.0, "unit": "Pa"}},
        "specifications": [
            {
                "id": "q_unit",
                "target": {"variable": "unit~Q[duty]"},
                "kind": "heat_rate",
                "unit": "W",
                "value": 10000.0,
                "tolerance": {"absolute": 1e-9},
                "role": "fixed",
                "provenance": "ADR 0065 D16 coverage case (X08-WO2, as F6-W5b6a)",
            }
        ],
    },
)

#: The unit's `unit_model` descriptor, registered in the built-in table `std.json`.
DESCRIPTOR: Final = descriptor(
    MODEL_ID,
    "Standard decanter (VLLE drum)",
    MANIFEST,
    ["openflowsheet/std/decanter.py"],
    factory=__name__,
)


class Decanter:
    #: The manifest's D8 members (`units_v2.reactivation` reads them).
    reactivation: Final = MANIFEST["reactivation"]
    t_seed: Final = MANIFEST["t_seed"]
    model_id = MODEL_ID
    version = VERSION
    descriptor_sha256 = descriptor_sha256(DESCRIPTOR)
    self_sha256 = self_sha256(__file__, DESCRIPTOR)

    #: The routed enthalpy rows `DEC-h:<port>` by port (the route's, DECISION F6-W5b4a-2).
    routed_enthalpy_rows: Final = {port: f"dec_h_{port}" for port in PORTS}

    def __init__(self, pressure_drop: float = 0.0) -> None:
        self.pressure_drop = pressure_drop
        self.routing = Routing.from_manifest(ROUTING)

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        rows = ("dec_energy", *(f"dec_h_{p}" for p in PORTS), *(f"dec_p_{p}" for p in PORTS))
        found = declaration(self, binding, MANIFEST, rows)
        return dataclasses.replace(found, routing=((self.routing.point, self.routing.ports),))

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        (inlet,) = wiring.material["inlet"]
        into = stream(inlet)
        h_drum, duty = decl.owned_variables
        (pressure_drop,) = decl.parameters

        def dec_energy(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            mass = into.mass_flow(x)
            return mass * x[into.h] + x[duty] - mass * x[h_drum]

        rows = [algebraic_row("dec_energy", dec_energy, "heat_rate", dimension("heat_rate"))]
        pressures = []
        for port in PORTS:
            (connection,) = wiring.material[port]
            out = stream(connection)

            def dec_h(x: Mapping[str, Any], o: Any, p: Any, a: Any, out: Any = out) -> Any:
                return out.mass_flow(x) * x[out.h]

            def dec_p(x: Mapping[str, Any], o: Any, p: Any, a: Any, out: Any = out) -> Any:
                return x[out.pressure] - x[into.pressure] + p[pressure_drop]

            rows.append(algebraic_row(f"dec_h_{port}", dec_h, "heat_rate", dimension("heat_rate")))
            pressures.append(
                algebraic_row(f"dec_p_{port}", dec_p, "pressure", dimension("pressure"))
            )
        return ContributionV2(
            rows=(*rows, *pressures),
            owned_variables=(
                OwnedVariable(h_drum, "specific_enthalpy", "state"),
                OwnedVariable(duty, "heat_rate", "duty"),
            ),
            parameters=((pressure_drop, self.pressure_drop),),
            state_points=point_requests(MANIFEST),
            forms=tuple(
                ZeroFlowFormInstance(
                    f["id"],
                    ("port", f["trigger"]["port"]),
                    tuple(f["swap"]),
                    tuple((e["row"], e["field"], e["label"]) for e in f["labels"]),
                )
                for f in MANIFEST["zero_flow_forms"]
            ),
            routing=(self.routing,),
        )


#: D7's factory of the descriptor (`implementation.factory`, key the model id): model id ->
#: constructor from the instance's SI parameters (LINE07 SL-18-R §5.1; DECISION F8-SL18c-1).
BUILDERS: Final[Mapping[str, Callable[[Mapping[str, float]], Decanter]]] = {
    MODEL_ID: lambda p: Decanter(p["pressure_drop"]),
}
