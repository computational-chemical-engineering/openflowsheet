"""`std.component_separator` (W3 registration §2.2 as amended by W3-S1; ADR 0065 Amendment 9-7) on
`h_mass`: a fixed split of each carried component between two outlets.

Ports `inlet` (material, 1), `top`, `bottom` (material outlets) and `duty` (energy, inlet;
unconnected here, so its variable is the unit-owned `Q[duty]`, D4, positive into the unit: the
net of condenser and reboiler, the split between them not modelled, so ADR 0065 D11's `heat_ports`
has no interval for it). Parameters `split_top` ξ_c
in [0, 1], a carried-indexed parameter (Amendment 9-3: one member per carried amount, ids
`<U>~p[split_top][<c>]` in the binding's carried order), `p_top` and `p_bottom` (Pa); none
structural, none manipulable. No point, no owned T: each outlet's thermal state is a
specification (sheet C3: `{derived: vapor_fraction}` or `{derived: T}` on its connection;
DECISION W3-S1-2). Rows (2C + 3, C the carried amounts):

- `sep_top[<c>]`: n_T,c − ξ_c·n_I,c; `sep_bot[<c>]`: n_B,c − (1 − ξ_c)·n_I,c (1 − ξ_c the one
  double's arithmetic, exact at ξ_c in {0, 1}), each in the binding's carried order;
- `sep_p_top`: P_T − p_top; `sep_p_bot`: P_B − p_bottom;
- `sep_energy`: Q + ṁ_I ĥ_I − ṁ_T ĥ_T − ṁ_B ĥ_B.

Forms `top_dormant` and `bottom_dormant`: trigger `{port: top}` / `{port: bottom}`, swap
`[sep_energy]`, label ĥ = ĥ_I (`first_inlet`) on that outlet. Under C5 a dormant outlet's
specification X-form row leaves instead where it has one (`not_applicable(zero_flow)`); in every
square configuration at most one form leaves `sep_energy` (claim S3). Reactivation `unit_code` on
both outlets (`reseed`): (Q + ṁ_I ĥ_I − ṁ_other ĥ_other)/ṁ in every mode (the X-form seed
Ḣ^XP(n, X_spec, P)/ṁ is the route's start, `v2_compiled_run._separator_start`, not an opening's:
`OpeningView.point` evaluates the unit's own points; as DECISION W3-WO2b-3). `t_seed`
`{specification}`.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import replace
from typing import Any, Final

from openflowsheet.std import (
    VERSION,
    Stream,
    common_manifest,
    declaration,
    descriptor,
    descriptor_sha256,
    dimension,
    material_port,
    owned_id,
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

__all__ = ["BUILDERS", "DESCRIPTOR", "MANIFEST", "ComponentSeparator"]

MODEL_ID: Final = "std.component_separator"
#: The carried-indexed parameter (Amendment 9-3).
SPLIT: Final = "split_top"
#: The two outlet ports, in the manifest's order: (port, its pressure parameter, its rows' stem).
OUTLETS: Final = (("top", "p_top", "sep_top"), ("bottom", "p_bottom", "sep_bot"))


def _form(port: str) -> dict[str, Any]:
    return {
        "id": f"{port}_dormant",
        "trigger": {"port": port},
        "swap": ["sep_energy"],
        "labels": [{"row": f"h_label_{port}", "field": "h", "label": "first_inlet"}],
    }


def _pressure(name: str) -> dict[str, Any]:
    return {
        "name": name,
        "quantity_kind": "pressure",
        "structural": False,
        "domain": {"min": 0, "integer": False},
        "manipulable": False,
    }


MANIFEST: Final = common_manifest(
    ports=[
        material_port("inlet", "inlet"),
        material_port("top", "outlet"),
        material_port("bottom", "outlet"),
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
            "name": SPLIT,
            "quantity_kind": "dimensionless",
            "structural": False,
            "domain": {"min": 0, "max": 1, "integer": False},
            "manipulable": False,
            "index": "carried",
        },
        _pressure("p_top"),
        _pressure("p_bottom"),
    ],
    rows=[
        row_entry("sep_top", "molar_flow", "n_top - split_top n_in = 0", "carried"),
        row_entry("sep_bot", "molar_flow", "n_bottom - (1 - split_top) n_in = 0", "carried"),
        row_entry("sep_p_top", "pressure", "P_top - p_top = 0"),
        row_entry("sep_p_bot", "pressure", "P_bottom - p_bottom = 0"),
        row_entry(
            "sep_energy",
            "heat_rate",
            "Q + mdot_in h_in - mdot_top h_top - mdot_bottom h_bottom = 0",
        ),
    ],
    zero_flow_forms=[_form("top"), _form("bottom")],
    reactivation={port: {"kind": "unit_code"} for port, _, _ in OUTLETS},
    t_seed={"specification": True},
    initialization={
        "strategy": "upstream_propagation",
        "notes": "Each outlet from the inlet by its split rows.",
    },
    causal_evaluation=False,
    semantic_roles=["separator"],
    # D16's generated case (scripts/coverage_matrix.py; X10G registration §5.2, §5.3: `split_top`
    # from the method's bases sub-entry; the top at its dew point, the bottom at its bubble point).
    # The vapor_fraction points are βP state points, so the unit requires `flash:PBETA` (below;
    # W3 rulings §21.3): the four delegating methods are `limitation` rows, `cubic.pr-v1` `built`.
    coverage={
        "feed": "vapour",
        "parameters": {
            SPLIT: {"from": "bases"},
            "p_top": {"value": 1.0, "unit": "1", "of": "feed.P"},
            "p_bottom": {"value": 1.0, "unit": "1", "of": "feed.P"},
        },
        "specifications": [
            {
                "id": f"beta_{port}",
                "target": {"derived": "vapor_fraction", "version": "1.0.0", "stream": stream_id},
                "kind": "dimensionless",
                "unit": "1",
                "value": value,
                "tolerance": {"absolute": 1e-9},
                "role": "fixed",
                "provenance": "ADR 0065 D16 coverage case (W3-WO3b; X10G registration §5.3)",
            }
            for port, stream_id, value in (("top", "O1", 1.0), ("bottom", "O2", 0.0))
        ],
    },
)

#: The unit's `unit_model` descriptor, registered in the built-in table `std.json`.
DESCRIPTOR: Final = descriptor(
    MODEL_ID,
    "Standard component separator",
    MANIFEST,
    ["openflowsheet/std/component_separator.py"],
    factory=__name__,
    requires=(("conn:mat-v1",), ("flash:PBETA",)),
)


class ComponentSeparator:
    #: The manifest's D8 members (`units_v2.reactivation` reads them).
    reactivation: Final = MANIFEST["reactivation"]
    t_seed: Final = MANIFEST["t_seed"]
    model_id = MODEL_ID
    version = VERSION
    descriptor_sha256 = descriptor_sha256(DESCRIPTOR)
    self_sha256 = self_sha256(__file__, DESCRIPTOR)

    def __init__(self, split_top: Any, p_top: float, p_bottom: float) -> None:
        if not isinstance(split_top, Mapping):
            raise ValueError(f"{MODEL_ID}: split_top {split_top!r} is not a component map")
        self.split_top = dict(split_top)
        self.p_top = p_top
        self.p_bottom = p_bottom

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        carried = binding.ports["inlet"][0].carried
        rows = (
            *(f"{stem}[{c}]" for _, _, stem in OUTLETS for c in carried),
            "sep_p_top",
            "sep_p_bot",
            "sep_energy",
        )
        found = declaration(self, binding, MANIFEST, rows)
        # D4 with two indices: one entry of a carried-indexed parameter (Amendment 9-3)
        splits = tuple(f"{owned_id(binding.instance, 'p', SPLIT)}[{c}]" for c in carried)
        return replace(found, parameters=(*splits, *found.parameters[1:]))

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        (inlet,), (top,), (bottom,) = (wiring.material[p] for p in ("inlet", "top", "bottom"))
        into, outs = stream(inlet), {"top": stream(top), "bottom": stream(bottom)}
        (duty,) = decl.owned_variables
        count = len(into.amounts)
        splits, (p_top, p_bottom) = decl.parameters[:count], decl.parameters[count:]
        carried = [row[len("sep_top[") : -1] for row in decl.rows[:count]]

        def sep_top(k: int) -> Any:
            def row(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
                return x[outs["top"].amounts[k]] - p[splits[k]] * x[into.amounts[k]]

            return row

        def sep_bot(k: int) -> Any:
            def row(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
                return x[outs["bottom"].amounts[k]] - (1.0 - p[splits[k]]) * x[into.amounts[k]]

            return row

        def pressure(port: str, parameter: str) -> Any:
            def row(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
                return x[outs[port].pressure] - p[parameter]

            return row

        def sep_energy(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            total = x[duty] + into.mass_flow(x) * x[into.h]
            for out in outs.values():
                total = total - out.mass_flow(x) * x[out.h]
            return total

        molar = dimension("molar_flow")
        rows = [
            algebraic_row(f"{stem}[{c}]", build(k), "molar_flow", molar)
            for stem, build in (("sep_top", sep_top), ("sep_bot", sep_bot))
            for k, c in enumerate(carried)
        ]
        rows.append(
            algebraic_row("sep_p_top", pressure("top", p_top), "pressure", dimension("pressure"))
        )
        rows.append(
            algebraic_row(
                "sep_p_bot", pressure("bottom", p_bottom), "pressure", dimension("pressure")
            )
        )
        rows.append(algebraic_row("sep_energy", sep_energy, "heat_rate", dimension("heat_rate")))
        values = (
            *((pid, self.split_top[c]) for pid, c in zip(splits, carried, strict=True)),
            (p_top, self.p_top),
            (p_bottom, self.p_bottom),
        )
        return ContributionV2(
            rows=tuple(rows),
            owned_variables=(OwnedVariable(duty, "heat_rate", "duty"),),
            parameters=values,
            forms=tuple(
                ZeroFlowFormInstance(
                    f"{port}_dormant",
                    ("port", port),
                    ("sep_energy",),
                    ((f"h_label_{port}", "h", "first_inlet"),),
                )
                for port, _, _ in OUTLETS
            ),
        )

    def reseed(self, decl: UnitDeclaration, port: str, opening: OpeningView) -> ReseedValue:
        """D8 `unit_code` (registration §2.2): ĥ_port = (Q + ṁ_I ĥ_I − ṁ_other ĥ_other)/ṁ_port at
        the opening, in every mode (as DECISION W3-WO2b-3). A quotient only of a flowing ṁ
        (sheet C6): at a dormant port the seed is the form's label, ĥ_I."""
        streams = {p: _one(opening.material[p]) for p in ("inlet", "top", "bottom")}
        values = opening.values
        into, out = streams["inlet"], streams[port]
        if port_dormant(tuple(values[a] for a in out.amounts)):
            return ReseedValue(values[into.h])
        other = streams["bottom" if port == "top" else "top"]
        (duty,) = decl.owned_variables
        flow = values[duty] + into.mass_flow(values) * values[into.h]
        flow = flow - other.mass_flow(values) * values[other.h]
        return ReseedValue(flow / out.mass_flow(values))


def _one(connections: Any) -> Stream:
    (connection,) = connections
    return stream(connection)


#: D7's factory of the descriptor (`implementation.factory`, key the model id): model id ->
#: constructor from the instance's parameters (`split_top` a component map in SI, Amendment 9-3;
#: LINE07 SL-18-R §5.1; DECISION F8-SL18c-1).
BUILDERS: Final[Mapping[str, Callable[[Mapping[str, Any]], ComponentSeparator]]] = {
    MODEL_ID: lambda p: ComponentSeparator(p[SPLIT], p["p_top"], p["p_bottom"]),
}
