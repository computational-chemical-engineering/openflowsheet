"""`std.mixer` (sheet §4.3, C1, C2) on `h_mass`; restates `thermal.mixer` (`TM-*`) and
`syn001.adiabatic_mixer` (`MIX-*`).

Ports `inlet` (many: K >= 1 connections, binding order k = 1..K) and `outlet`. No point, no
parameter. Rows:

- `mole`: Σ_k n_k - n_O, summed in connection order (C1; `TM-mole`, `MIX-mole`; one carried
  amount, as `std.valve`: DECISION S2-4);
- `mix_p`: P_1 - P_O, the first inlet's (C1 on `TM-pressure:<k>` at k = 1; the legacy rows for
  k >= 2 would over-determine the simultaneous system, whose inlet pressures are fixed upstream:
  DECISION F6-W5b2-3, finding F6-W5b2-F2);
- `mix_energy`: Σ_k ṁ_k ĥ_k - ṁ_O ĥ_O, summed in connection order (C2, `MIX-energy`). A dormant
  inlet contributes exactly ±0.0; its Jacobian entries M_c ĥ_k carry its label as a coefficient.

Form `mixer_dormant`: trigger `{port: outlet}` (the labelled ĥ_O's own port, LINE07-X08 ruling 1),
swap `[mix_energy]`, label of U (ĥ_O = ĥ_1). Reactivation `unit_code` (`reseed`): one flowing inlet,
its ĥ (a bitwise copy); several, Σ_k ṁ_k ĥ_k / Σ_k ṁ_k over the flowing inlets in connection
order.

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
    ReseedValue,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
    ZeroFlowFormInstance,
    algebraic_row,
)

__all__ = ["BUILDERS", "DESCRIPTOR", "MANIFEST", "Mixer"]

MODEL_ID: Final = "std.mixer"
MANIFEST: Final = common_manifest(
    ports=[
        {**material_port("inlet", "inlet"), "multiplicity": "many"},
        material_port("outlet", "outlet"),
    ],
    rows=[
        row_entry("mole", "molar_flow", "sum_k n_k - n_out = 0", "carried"),
        row_entry("mix_p", "pressure", "P_in_1 - P_out = 0"),
        row_entry("mix_energy", "heat_rate", "sum_k mdot_k h_k - mdot_out h_out = 0"),
    ],
    zero_flow_forms=[
        {
            "id": "mixer_dormant",
            "trigger": {"port": "outlet"},
            "swap": ["mix_energy"],
            "labels": [{"row": "h_label", "field": "h", "label": "first_inlet"}],
        }
    ],
    reactivation={"outlet": {"kind": "unit_code"}},
    initialization={"strategy": "upstream_propagation", "notes": "The outlet from the inlets."},
    causal_evaluation=False,
    semantic_roles=["mixer"],
    # D16's generated case (scripts/coverage_matrix.py; DECISION F6-W5b6a-2)
    coverage={
        "feed": "vapour",
        "parameters": {},
        "specifications": [],
    },
)

#: The unit's `unit_model` descriptor, registered in the built-in table `std.json`.
DESCRIPTOR: Final = descriptor(
    MODEL_ID, "Standard mixer", MANIFEST, ["openflowsheet/std/mixer.py"], factory=__name__
)


class Mixer:
    #: The manifest's D8 members (`units_v2.reactivation` reads them).
    reactivation: Final = MANIFEST["reactivation"]
    t_seed: Final = MANIFEST["t_seed"]
    model_id = MODEL_ID
    version = VERSION
    descriptor_sha256 = descriptor_sha256(DESCRIPTOR)
    self_sha256 = self_sha256(__file__, DESCRIPTOR)

    def _moles(self) -> tuple[str, ...]:
        """The mole rows' ids, one per carried amount (DECISION S2-4: one, `mole`)."""
        return ("mole",)

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        return declaration(self, binding, MANIFEST, (*self._moles(), "mix_p", "mix_energy"))

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        inlets, (outlet,) = wiring.material["inlet"], wiring.material["outlet"]
        intos, out = [stream(c) for c in inlets], stream(outlet)

        def mole(k: int) -> Any:
            def row(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
                total = x[intos[0].amounts[k]]
                for into in intos[1:]:
                    total = total + x[into.amounts[k]]
                return total - x[out.amounts[k]]

            return row

        def mix_p(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            return x[intos[0].pressure] - x[out.pressure]

        def mix_energy(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            total = intos[0].mass_flow(x) * x[intos[0].h]
            for into in intos[1:]:
                total = total + into.mass_flow(x) * x[into.h]
            return total - out.mass_flow(x) * x[out.h]

        names = self._moles()
        if any(len(into.amounts) != len(names) for into in intos):
            # D2's `carried` row index has no compiled-id rule from the binding yet (module
            # docstring); the route's phase service is C = 1 (`flash:multicomponent`, F5-WO2)
            raise ValueError(f"{decl.instance}: std.mixer carries {len(names)} amount(s)")
        rows = [
            algebraic_row(name, mole(k), "molar_flow", dimension("molar_flow"))
            for k, name in enumerate(names)
        ]
        rows.append(algebraic_row("mix_p", mix_p, "pressure", dimension("pressure")))
        rows.append(algebraic_row("mix_energy", mix_energy, "heat_rate", dimension("heat_rate")))
        return ContributionV2(
            rows=tuple(rows),
            forms=(
                ZeroFlowFormInstance(
                    "mixer_dormant",
                    ("port", "outlet"),
                    ("mix_energy",),
                    (("h_label", "h", "first_inlet"),),
                ),
            ),
        )

    def reseed(self, decl: UnitDeclaration, port: str, opening: OpeningView) -> ReseedValue:
        """D8 `unit_code` (sheet §4.3): one flowing inlet, its ĥ (bitwise); several, Σ_k ṁ_k ĥ_k
        / Σ_k ṁ_k over the flowing inlets in connection order. A quotient only of a flowing ṁ
        (sheet C6): with no flowing inlet (an outlet seeded flowing at a start whose inlets are
        all dormant) the seed is the form's label, ĥ_1 (DECISION F6-W5b2-7)."""
        intos = [stream(c) for c in opening.material["inlet"]]
        flowing = [
            into
            for into in intos
            if not port_dormant(tuple(opening.values[a] for a in into.amounts))
        ]
        if len(flowing) <= 1:
            return ReseedValue(opening.values[(flowing or intos)[0].h])
        flow, mass = 0.0, 0.0
        for into in flowing:
            m = into.mass_flow(opening.values)
            flow, mass = flow + m * opening.values[into.h], mass + m
        return ReseedValue(flow / mass)


#: D7's factory of the descriptor (`implementation.factory`, key the model id): model id ->
#: constructor from the instance's SI parameters (LINE07 SL-18-R §5.1; DECISION F8-SL18c-1).
BUILDERS: Final[Mapping[str, Callable[[Mapping[str, float]], Mixer]]] = {
    MODEL_ID: lambda p: Mixer(),
}
