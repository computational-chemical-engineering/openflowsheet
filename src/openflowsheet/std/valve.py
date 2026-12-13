"""`std.valve` (sheet §4.6, C1, C2) on `h_mass`; restates `syn001.valve` (`VLV-*`) and
`thermal.valve` (`TV-*`).

Ports `inlet`, `outlet`; parameter `p_spec` (outlet pressure, Pa; R-040). No point. Rows:

- `mole[<c>]`: n_O,c - n_I,c (C1; `VLV-mole`; one per carried amount, ruling 6);
- `vlv_p`: P_O - p[p_spec] (C1; `VLV-P`);
- `vlv_h`: ĥ_O - ĥ_I (C2: `VLV-energy` Ḣ_I - Ḣ_O has ṁ in both terms, and the mole rows make
  ṁ_O = ṁ_I bitwise, so the row is the copy; exact and regular at dormancy, where it is Q1.R4's
  label without a form).

No form; D8 `copy_inlet` from `inlet`. P_spec <= P_I stays a one-sided verifier check (T05 §8),
not a row (finding F6-W5b1-F4: D-S6 (7) has no `std.valve` check yet).

At every C: D1's binding carries each connection's carried index (F5-WO2b Q5 (a); finding
F6-W5b1-F3), `_moles` names the mole rows from the outlet's, and `contribute` builds them in that
order.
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
from openflowsheet.units_v2.types import (
    ContributionV2,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
    algebraic_row,
)

__all__ = ["BUILDERS", "DESCRIPTOR", "MANIFEST", "Valve"]

MODEL_ID: Final = "std.valve"
MANIFEST: Final = common_manifest(
    ports=[material_port("inlet", "inlet"), material_port("outlet", "outlet")],
    parameters=[
        {
            "name": "p_spec",
            "quantity_kind": "pressure",
            "structural": False,
            "domain": {"min": 0, "integer": False},
            "manipulable": True,
        },
    ],
    rows=[
        row_entry("mole", "molar_flow", "n_out - n_in = 0", "carried"),
        row_entry("vlv_p", "pressure", "P_out - p_spec = 0"),
        row_entry("vlv_h", "specific_enthalpy", "h_out - h_in = 0"),
    ],
    reactivation={"outlet": {"kind": "copy_inlet", "inlet": "inlet"}},
    initialization={"strategy": "upstream_propagation", "notes": "The outlet from the inlet."},
    causal_evaluation=False,
    semantic_roles=["valve"],
    # D16's generated case (scripts/coverage_matrix.py; DECISION F6-W5b6a-2)
    coverage={
        "feed": "vapour",
        "parameters": {"p_spec": {"value": 50000.0, "unit": "Pa"}},
        "specifications": [],
    },
)

#: The unit's `unit_model` descriptor, registered in the built-in table `std.json`.
DESCRIPTOR: Final = descriptor(
    MODEL_ID, "Standard valve", MANIFEST, ["openflowsheet/std/valve.py"], factory=__name__
)


class Valve:
    #: The manifest's D8 members (`units_v2.reactivation` reads them).
    reactivation: Final = MANIFEST["reactivation"]
    t_seed: Final = MANIFEST["t_seed"]
    model_id = MODEL_ID
    version = VERSION
    descriptor_sha256 = descriptor_sha256(DESCRIPTOR)
    self_sha256 = self_sha256(__file__, DESCRIPTOR)

    def __init__(self, p_spec: float) -> None:
        self.p_spec = p_spec

    def _moles(self, binding: UnitBinding) -> tuple[str, ...]:
        """The mole rows' ids, `mole[<c>]` per carried amount of the outlet's first connection,
        in its carried order (F5-WO2b Q5 (a); ruling 6)."""
        return tuple(f"mole[{c}]" for c in binding.ports["outlet"][0].carried)

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        return declaration(self, binding, MANIFEST, (*self._moles(binding), "vlv_p", "vlv_h"))

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        (inlet,), (outlet,) = wiring.material["inlet"], wiring.material["outlet"]
        into, out = stream(inlet), stream(outlet)
        (p_spec,) = decl.parameters

        def mole(k: int) -> Any:
            def row(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
                return x[out.amounts[k]] - x[into.amounts[k]]

            return row

        def vlv_p(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            return x[out.pressure] - p[p_spec]

        def vlv_h(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            return x[out.h] - x[into.h]

        names = tuple(row for row in decl.rows if row.startswith("mole["))
        moles = [
            algebraic_row(name, mole(k), "molar_flow", dimension("molar_flow"))
            for k, name in enumerate(names)
        ]
        return ContributionV2(
            rows=(
                *moles,
                algebraic_row("vlv_p", vlv_p, "pressure", dimension("pressure")),
                algebraic_row("vlv_h", vlv_h, "specific_enthalpy", dimension("specific_enthalpy")),
            ),
            parameters=((p_spec, self.p_spec),),
        )


#: D7's factory of the descriptor (`implementation.factory`, key the model id): model id ->
#: constructor from the instance's SI parameters (LINE07 SL-18-R §5.1; DECISION F8-SL18c-1).
BUILDERS: Final[Mapping[str, Callable[[Mapping[str, float]], Valve]]] = {
    MODEL_ID: lambda p: Valve(p["p_spec"]),
}
