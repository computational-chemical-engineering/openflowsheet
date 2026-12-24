"""`std.flash` (sheet §4.7, C1 to C6) on `h_mass`; restates `syn001.ph_flash` (`PHF-*`) and
`thermal.flash` (`TF-*`); `syn001.tp_flash` is its T specification (sheet C3).

Ports `inlet` (one connection: the point's amounts are a port's, DECISION F6-W5b4a-1), the
routed outlets `vapor` and `liquid` (ADR 0065 D9, `phase_routing` of the point `drum`) and `duty`
(energy, inlet; unconnected here, so its variable is the unit-owned `Q[duty]`, positive into the
unit); parameter `pressure_drop` ΔP >= 0. Owned: ĥ_D `x[h]` (`specific_enthalpy`). Point `drum`:
PH(n_D, ĥ_D, P_D), n_D the inlet's amounts, P_D the `vapor` port's P (FLS-P makes it P_1 - ΔP),
the method's candidates, no declared phase. Rows:

- `fls_energy`: ṁ_1 ĥ_1 + Q - ṁ_D ĥ_D (`FLS-energy`; ṁ_D is the inlet's sum, the point's);
- `fls_h_<port>`: ṁ_port ĥ_port - Σ_{p -> port} n_p h_p (`FLS-h:<port>`). The phase sum depends
  on the opening's assignment, so the declared form is ṁ_port ĥ_port and the route subtracts the
  routed phases' enthalpy flows per opening, as it writes the amount rows
  (`application.v2_compiled_run`, DECISION F6-W5b4a-2);
- `fls_p_<port>`: P_port - P_1 + ΔP (`FLS-P:<port>`).

`FLS-n:<port>:<c>` are the framework's routed rows `route_<port>_<k>` (ADR 0065 D9), so the unit
writes no amount row and builds at any C. Duty is a specification Q - Q_spec = 0 (`{energy:
...}`); a T specification is sheet C3's X-form row on the drum (`units_v2.compile`). Forms:
`flash_dormant` (trigger `{port: inlet}`, swap `[fls_energy]`, label of U on ĥ_D) and
`flash_outlet_<port>` (trigger `{port: <port>}`, swap `[fls_h_<port>]`, label of U on the port's
ĥ). Reactivation: outlets `phase_outlet` from the opening's drum point; `t_seed` T_spec.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable, Mapping
from typing import Any, Final

from openflowsheet.std import (
    HEAT_CURVE,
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

__all__ = ["BUILDERS", "DESCRIPTOR", "MANIFEST", "Flash"]

MODEL_ID: Final = "std.flash"
#: The routed outlet ports, `vapor` first (sheet §4.7; D9's `vapor`, `light_to_heavy`).
PORTS: Final = ("vapor", "liquid")
ROUTING: Final = {"point": "drum", "vapor": "vapor", "light_to_heavy": ["liquid"], "solids": None}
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
        row_entry("fls_energy", "heat_rate", "mdot_in h_in + Q - mdot_D h_D = 0"),
        *(
            row_entry(
                f"fls_h_{port}", "heat_rate", f"mdot_{port} h_{port} - sum_(p->{port}) H_p = 0"
            )
            for port in PORTS
        ),
        *(row_entry(f"fls_p_{port}", "pressure", f"P_{port} - P_in + dp = 0") for port in PORTS),
    ],
    zero_flow_forms=[
        {
            "id": "flash_dormant",
            "trigger": {"port": "inlet"},
            "swap": ["fls_energy"],
            "labels": [{"row": "h_label_drum", "field": "h", "label": "first_inlet"}],
        },
        *(
            {
                "id": f"flash_outlet_{port}",
                "trigger": {"port": port},
                "swap": [f"fls_h_{port}"],
                "labels": [{"row": f"h_label_{port}", "field": "h", "label": "first_inlet"}],
            }
            for port in PORTS
        ),
    ],
    reactivation={port: {"kind": "phase_outlet", "point": "drum"} for port in PORTS},
    t_seed={"specification": True},
    phase_routing=[ROUTING],
    heat_ports=[heat_port("drum")],
    heat_curve=HEAT_CURVE,
    initialization={
        "strategy": "upstream_propagation",
        "notes": "ĥ_D = (ṁ_1 ĥ_1 + Q)/ṁ_D; outlets from the opening's drum point.",
    },
    causal_evaluation=False,
    semantic_roles=["flash"],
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
                "provenance": "ADR 0065 D16 coverage case (F6-W5b6a)",
            }
        ],
    },
)

#: The unit's `unit_model` descriptor, registered in the built-in table `std.json`.
DESCRIPTOR: Final = descriptor(
    MODEL_ID, "Standard flash drum", MANIFEST, ["openflowsheet/std/flash.py"], factory=__name__
)


class Flash:
    #: The manifest's D8 members (`units_v2.reactivation` reads them).
    reactivation: Final = MANIFEST["reactivation"]
    t_seed: Final = MANIFEST["t_seed"]
    model_id = MODEL_ID
    version = VERSION
    descriptor_sha256 = descriptor_sha256(DESCRIPTOR)
    self_sha256 = self_sha256(__file__, DESCRIPTOR)

    #: The routed enthalpy rows `FLS-h:<port>` by port (the route's, DECISION F6-W5b4a-2).
    routed_enthalpy_rows: Final = {port: f"fls_h_{port}" for port in PORTS}

    def __init__(self, pressure_drop: float = 0.0) -> None:
        self.pressure_drop = pressure_drop
        self.routing = Routing.from_manifest(ROUTING)

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        rows = ("fls_energy", *(f"fls_h_{p}" for p in PORTS), *(f"fls_p_{p}" for p in PORTS))
        found = declaration(self, binding, MANIFEST, rows)
        return dataclasses.replace(found, routing=((self.routing.point, self.routing.ports),))

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        (inlet,) = wiring.material["inlet"]
        into = stream(inlet)
        h_drum, duty = decl.owned_variables
        (pressure_drop,) = decl.parameters

        def fls_energy(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            mass = into.mass_flow(x)
            return mass * x[into.h] + x[duty] - mass * x[h_drum]

        rows = [algebraic_row("fls_energy", fls_energy, "heat_rate", dimension("heat_rate"))]
        pressures = []
        for port in PORTS:
            (connection,) = wiring.material[port]
            out = stream(connection)

            def fls_h(x: Mapping[str, Any], o: Any, p: Any, a: Any, out: Any = out) -> Any:
                return out.mass_flow(x) * x[out.h]

            def fls_p(x: Mapping[str, Any], o: Any, p: Any, a: Any, out: Any = out) -> Any:
                return x[out.pressure] - x[into.pressure] + p[pressure_drop]

            rows.append(algebraic_row(f"fls_h_{port}", fls_h, "heat_rate", dimension("heat_rate")))
            pressures.append(
                algebraic_row(f"fls_p_{port}", fls_p, "pressure", dimension("pressure"))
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
BUILDERS: Final[Mapping[str, Callable[[Mapping[str, float]], Flash]]] = {
    MODEL_ID: lambda p: Flash(p["pressure_drop"]),
}
