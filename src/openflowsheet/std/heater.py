"""`std.heater` (sheet §4.5, C1, C2) on `h_mass`; restates `thermal.heater` (`TH-*`) and
`syn001.tp_heater`. Duty mode only (F6-W5b2); the T and quality modes (sheet C3's X-form rows,
C5's swap of the specification row) are F6-W5b2b's.

Ports `inlet`, `outlet` (material) and `duty` (energy, inlet; unconnected here, so its variable
is the unit-owned `Q[duty]`, D4, positive into the unit); parameter `pressure_drop` ΔP >= 0.
No point. Rows:

- `mole`: n_O - n_I (C1; `TH-mole`; one carried amount, as `std.valve`: DECISION S2-4);
- `htr_p`: P_O - P_I + ΔP (C1; `TH-pressure`);
- `htr_energy`: Q + ṁ_I ĥ_I - ṁ_O ĥ_O (C2, `HTR-energy`).

The duty is a specification Q - Q_spec = 0 (`{energy: ...}`, ADR 0065 D16; its compile is
F6-WO7's). Form `heater_dormant`: trigger `{port: outlet}` (LINE07-X08 ruling 1), swap
`[htr_energy]`, label of U (ĥ_O = ĥ_I). The swapped `htr_energy` is tested at closure: a
dormant inlet with Q_spec != 0 closes `zero_flow_conflict(htr_energy)` (legacy
`duty_into_dormant_stream`). Reactivation
`unit_code` (`reseed`): ĥ_I + Q/ṁ_I. `t_seed` `{specification}` (sheet §4.10: T_spec, the T
mode's; not built, DECISION F6-W5b2-5).

C > 1: as `std.valve` (finding F6-W5b1-F3), `_moles` is the one place that names the mole rows,
and `contribute` refuses an inlet whose carried amounts it does not match.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Final

from openflowsheet.std import (
    VERSION,
    common_manifest,
    declaration,
    descriptor,
    descriptor_sha256,
    dimension,
    material_port,
    row_entry,
    self_sha256,
    stream,
)
from openflowsheet.units_v2.forms import port_dormant
from openflowsheet.units_v2.types import (
    ContributionV2,
    OpeningView,
    OwnedVariable,
    ReseedValue,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
    ZeroFlowFormInstance,
    algebraic_row,
)

__all__ = ["BUILDERS", "DESCRIPTOR", "Heater", "MANIFEST"]

MODEL_ID: Final = "std.heater"
MANIFEST: Final = common_manifest(
    ports=[
        material_port("inlet", "inlet"),
        material_port("outlet", "outlet"),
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
    rows=[
        row_entry("mole", "molar_flow", "n_out - n_in = 0", "carried"),
        row_entry("htr_p", "pressure", "P_out - P_in + dp = 0"),
        row_entry("htr_energy", "heat_rate", "Q + mdot_in h_in - mdot_out h_out = 0"),
    ],
    zero_flow_forms=[
        {
            "id": "heater_dormant",
            "trigger": {"port": "outlet"},
            "swap": ["htr_energy"],
            "labels": [{"row": "h_label", "field": "h", "label": "first_inlet"}],
        }
    ],
    reactivation={"outlet": {"kind": "unit_code"}},
    t_seed={"specification": True},
    initialization={"strategy": "upstream_propagation", "notes": "The outlet from the inlet."},
    causal_evaluation=False,
    semantic_roles=["heater"],
    # D16's generated case (scripts/coverage_matrix.py; DECISION F6-W5b6a-2)
    coverage={
        "feed": "vapour",
        "parameters": {"pressure_drop": {"value": 0.0, "unit": "Pa"}},
        "specifications": [
            {
                "id": "q_unit",
                "target": {"variable": "unit~Q[duty]"},
                "kind": "heat_rate",
                "unit": "W",
                "value": 1000.0,
                "tolerance": {"absolute": 1e-9},
                "role": "fixed",
                "provenance": "ADR 0065 D16 coverage case (F6-W5b6a)",
            }
        ],
    },
)

#: The unit's `unit_model` descriptor, registered in the built-in table `std.json`.
DESCRIPTOR: Final = descriptor(
    MODEL_ID, "Standard heater", MANIFEST, ["openflowsheet/std/heater.py"], factory=__name__
)


class Heater:
    #: The manifest's D8 members (`units_v2.reactivation` reads them).
    reactivation: Final = MANIFEST["reactivation"]
    t_seed: Final = MANIFEST["t_seed"]
    model_id = MODEL_ID
    version = VERSION
    descriptor_sha256 = descriptor_sha256(DESCRIPTOR)
    self_sha256 = self_sha256(__file__, DESCRIPTOR)

    def __init__(self, pressure_drop: float = 0.0) -> None:
        self.pressure_drop = pressure_drop

    def _moles(self) -> tuple[str, ...]:
        """The mole rows' ids, one per carried amount (DECISION S2-4: one, `mole`)."""
        return ("mole",)

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        return declaration(self, binding, MANIFEST, (*self._moles(), "htr_p", "htr_energy"))

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        (inlet,), (outlet,) = wiring.material["inlet"], wiring.material["outlet"]
        into, out = stream(inlet), stream(outlet)
        (duty,) = decl.owned_variables
        (pressure_drop,) = decl.parameters

        def mole(k: int) -> Any:
            def row(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
                return x[out.amounts[k]] - x[into.amounts[k]]

            return row

        def htr_p(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            return x[out.pressure] - x[into.pressure] + p[pressure_drop]

        def htr_energy(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            return x[duty] + into.mass_flow(x) * x[into.h] - out.mass_flow(x) * x[out.h]

        names = self._moles()
        if len(into.amounts) != len(names):
            # D2's `carried` row index has no compiled-id rule from the binding yet (module
            # docstring); the route's phase service is C = 1 (`flash:multicomponent`, F5-WO2)
            raise ValueError(f"{decl.instance}: std.heater carries {len(names)} amount(s)")
        rows = [
            algebraic_row(name, mole(k), "molar_flow", dimension("molar_flow"))
            for k, name in enumerate(names)
        ]
        rows.append(algebraic_row("htr_p", htr_p, "pressure", dimension("pressure")))
        rows.append(algebraic_row("htr_energy", htr_energy, "heat_rate", dimension("heat_rate")))
        return ContributionV2(
            rows=tuple(rows),
            owned_variables=(OwnedVariable(duty, "heat_rate", "duty"),),
            parameters=((pressure_drop, self.pressure_drop),),
            forms=(
                ZeroFlowFormInstance(
                    "heater_dormant",
                    ("port", "outlet"),
                    ("htr_energy",),
                    (("h_label", "h", "first_inlet"),),
                ),
            ),
        )

    def reseed(self, decl: UnitDeclaration, port: str, opening: OpeningView) -> ReseedValue:
        """D8 `unit_code` (sheet §4.5, duty mode): ĥ_O = ĥ_I + Q/ṁ_I at the opening. A quotient
        only of a flowing ṁ (sheet C6): at a dormant inlet (an outlet seeded flowing at a start)
        the seed is the form's label, ĥ_I (DECISION F6-W5b2-7)."""
        (inlet,) = opening.material["inlet"]
        into = stream(inlet)
        (duty,) = decl.owned_variables
        h_in = opening.values[into.h]
        if port_dormant(tuple(opening.values[a] for a in into.amounts)):
            return ReseedValue(h_in)
        return ReseedValue(h_in + opening.values[duty] / into.mass_flow(opening.values))


#: D7's factory of the descriptor (`implementation.factory`, key the model id): model id ->
#: constructor from the instance's SI parameters (LINE07 SL-18-R §5.1; DECISION F8-SL18c-1).
BUILDERS: Final[Mapping[str, Callable[[Mapping[str, float]], Heater]]] = {
    MODEL_ID: lambda p: Heater(p["pressure_drop"]),
}
