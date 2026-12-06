"""`std.splitter` (sheet §4.4, C1, C2) on `h_mass`; restates `syn001.stream_splitter`
(`SPLIT-*`).

Ports `inlet`, `outlet` (J = 2 branches on the one port, multiplicity 2; DECISION F6-W5b1b-1);
parameter `split_fraction` r, φ_1 = r and φ_2 = 1 - r as the T-form unit. No point. Rows, branch
j = 1, 2 (the port's connections in binding order, 1-based):

- `spl_n[<j>]`: n_Oj - φ_j n_I (C1; `SPLIT-recycle`, `SPLIT-purge`, the same float form: the
  complement `1 - r` is arithmetic on the one parameter, so the outlets sum to the inlet only to
  rounding, as the legacy unit states; one carried amount, as `std.valve`: DECISION S2-4);
- `spl_p[<j>]`: P_Oj - P_I (C1; `SPLIT-P`);
- `spl_h[<j>]`: ĥ_Oj - ĥ_I (C2, `SPL-h:<j>`: the T-form's "same T" restated as "same ĥ"; exact
  and regular at dormancy, where it already is Q1.R4's label: at a dormant inlet and at φ_j = 0).

No form; D8 `copy_inlet` from `inlet` for both branches.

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
from openflowsheet.units_v2.types import (
    ContributionV2,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
    algebraic_row,
)

__all__ = ["BRANCHES", "BUILDERS", "DESCRIPTOR", "MANIFEST", "Splitter"]

MODEL_ID: Final = "std.splitter"
#: J, the outlet port's multiplicity (DECISION F6-W5b1b-1).
BRANCHES: Final = 2
MANIFEST: Final = common_manifest(
    ports=[
        material_port("inlet", "inlet"),
        {**material_port("outlet", "outlet"), "multiplicity": BRANCHES},
    ],
    parameters=[
        {
            "name": "split_fraction",
            "quantity_kind": "dimensionless",
            "structural": False,
            "domain": {"min": 0, "max": 1, "integer": False},
            "manipulable": True,
        },
    ],
    rows=[
        row_entry("spl_n", "molar_flow", "n_out_j - phi_j n_in = 0", "port"),
        row_entry("spl_p", "pressure", "P_out_j - P_in = 0", "port"),
        row_entry("spl_h", "specific_enthalpy", "h_out_j - h_in = 0", "port"),
    ],
    reactivation={"outlet": {"kind": "copy_inlet", "inlet": "inlet"}},
    initialization={"strategy": "upstream_propagation", "notes": "Each branch from the inlet."},
    causal_evaluation=False,
    semantic_roles=["splitter"],
    # D16's generated case (scripts/coverage_matrix.py; DECISION F6-W5b6a-2)
    coverage={
        "feed": "vapour",
        "parameters": {"split_fraction": {"value": 0.25, "unit": "1"}},
        "specifications": [],
    },
)

#: The unit's `unit_model` descriptor, registered in the built-in table `std.json`.
DESCRIPTOR: Final = descriptor(
    MODEL_ID, "Standard splitter", MANIFEST, ["openflowsheet/std/splitter.py"], factory=__name__
)


class Splitter:
    #: The manifest's D8 members (`units_v2.reactivation` reads them).
    reactivation: Final = MANIFEST["reactivation"]
    t_seed: Final = MANIFEST["t_seed"]
    model_id = MODEL_ID
    version = VERSION
    descriptor_sha256 = descriptor_sha256(DESCRIPTOR)
    self_sha256 = self_sha256(__file__, DESCRIPTOR)

    def __init__(self, split_fraction: float) -> None:
        self.split_fraction = split_fraction

    def _moles(self, j: int) -> tuple[str, ...]:
        """Branch `j`'s mole rows' ids, one per carried amount (DECISION S2-4: one)."""
        return (f"spl_n[{j}]",)

    def _rows(self) -> tuple[str, ...]:
        branches = range(1, BRANCHES + 1)
        return (
            *(name for j in branches for name in self._moles(j)),
            *(f"spl_p[{j}]" for j in branches),
            *(f"spl_h[{j}]" for j in branches),
        )

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        return declaration(self, binding, MANIFEST, self._rows())

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        (inlet,), outlets = wiring.material["inlet"], wiring.material["outlet"]
        if len(outlets) != BRANCHES:
            raise ValueError(f"{decl.instance}: std.splitter has {BRANCHES} branches")
        into = stream(inlet)
        branches = [stream(c) for c in outlets]
        (fraction,) = decl.parameters

        def share(j: int, p: Any) -> Any:
            # φ_1 = r, φ_2 = 1 - r: `scaled_row`'s factor (`models/rows.py`), the same float form
            return p[fraction] if j == 1 else 1.0 - p[fraction]

        def spl_n(j: int, k: int) -> Any:
            out = branches[j - 1]

            def row(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
                return x[out.amounts[k]] - share(j, p) * x[into.amounts[k]]

            return row

        def copy(j: int, field: str) -> Any:
            out = branches[j - 1]

            def row(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
                return x[getattr(out, field)] - x[getattr(into, field)]

            return row

        rows = []
        for j in range(1, BRANCHES + 1):
            names = self._moles(j)
            if len(into.amounts) != len(names):
                # D2's `carried` row index has no compiled-id rule from the binding yet (module
                # docstring); the route's phase service is C = 1 (`flash:multicomponent`, F5-WO2)
                raise ValueError(f"{decl.instance}: std.splitter carries {len(names)} amount(s)")
            rows.extend(
                algebraic_row(name, spl_n(j, k), "molar_flow", dimension("molar_flow"))
                for k, name in enumerate(names)
            )
        for j in range(1, BRANCHES + 1):
            rows.append(
                algebraic_row(f"spl_p[{j}]", copy(j, "pressure"), "pressure", dimension("pressure"))
            )
        for j in range(1, BRANCHES + 1):
            rows.append(
                algebraic_row(
                    f"spl_h[{j}]", copy(j, "h"), "specific_enthalpy", dimension("specific_enthalpy")
                )
            )
        return ContributionV2(rows=tuple(rows), parameters=((fraction, self.split_fraction),))


#: D7's factory of the descriptor (`implementation.factory`, key the model id): model id ->
#: constructor from the instance's SI parameters (LINE07 SL-18-R §5.1; DECISION F8-SL18c-1).
BUILDERS: Final[Mapping[str, Callable[[Mapping[str, float]], Splitter]]] = {
    MODEL_ID: lambda p: Splitter(p["split_fraction"]),
}
