"""`std.feed` (sheet §4.1, Amendment 6), `thermal_spec: T` on `h_mass`.

Port `outlet`; parameters `t_spec` (K) and `p_spec` (Pa); the amounts are fixed by `fixed`
`{variable}` specifications on the outlet's `n` slots (D16's sheet note: D2 parameters are
scalar), whose rows are FEED-n verbatim. Point `feed` = TP at the outlet's amounts with
`inputs: [{variable: feed_t}, {port: outlet}]`. Rows:

- `feed_p`: P - p[p_spec] (FEED-P, C1);
- `feed_h`: ṁ ĥ - Ḣ^TP(n, T, P) (FEED-h, T-form, C2), Ḣ^TP read `amount_weighted`;
- `tie_feed_t`: x[feed_t] - p[t_spec] (ruling R3).

Form `feed_dormant`: trigger `{port: outlet}`, swap `[feed_h]`, label `zero` (declared; its swap
is W4b's). `initialize` seeds x[feed_t] = t_spec. The `h_mass` variant (`thermal_spec: h_mass`)
and `nTP-v1` are not built (F6-WO5).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any, Final

from openflowsheet.std import (
    VERSION,
    common_manifest,
    declaration,
    descriptor,
    descriptor_sha256,
    dimension,
    enthalpy_flow,
    material_port,
    owned_id,
    point_requests,
    row_entry,
    self_sha256,
    stream,
)
from openflowsheet.units_v2.points import handle
from openflowsheet.units_v2.types import (
    ContributionV2,
    OwnedVariable,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
    ZeroFlowFormInstance,
    algebraic_row,
)

__all__ = ["BUILDERS", "DESCRIPTOR", "MANIFEST", "Feed"]

MODEL_ID: Final = "std.feed"
ROWS: Final = ("feed_p", "feed_h", "tie_feed_t")
MANIFEST: Final = common_manifest(
    ports=[material_port("outlet", "outlet")],
    parameters=[
        {
            "name": "t_spec",
            "quantity_kind": "temperature",
            "structural": False,
            "domain": {"min": 0, "integer": False},
            "manipulable": True,
        },
        {
            "name": "p_spec",
            "quantity_kind": "pressure",
            "structural": False,
            "domain": {"min": 0, "integer": False},
            "manipulable": True,
        },
    ],
    internal_variables=[{"name": "feed_t", "field": "x", "quantity_kind": "temperature"}],
    state_points=[
        {
            "id": "feed",
            "side": "main",
            "amounts": {"port": "outlet"},
            "spec": [["T", "specific"], ["P", "specific"]],
            "inputs": [{"variable": "feed_t"}, {"port": "outlet"}],
            "candidates": "method",
            "outputs": ["h"],
            "formulation": "procedural",
        }
    ],
    rows=[
        row_entry("feed_p", "pressure", "P - p_spec = 0"),
        row_entry("feed_h", "heat_rate", "mdot h - H_TP(n, feed_t, P) = 0"),
        row_entry("tie_feed_t", "temperature", "feed_t - t_spec = 0"),
    ],
    zero_flow_forms=[
        {
            "id": "feed_dormant",
            "trigger": {"port": "outlet"},
            "swap": ["feed_h"],
            "labels": [{"row": "h_label", "field": "h", "label": "zero"}],
        }
    ],
    reactivation={"outlet": {"kind": "feed_spec"}},
    t_seed={"parameter": "t_spec"},
    initialization={"strategy": "upstream_propagation", "notes": "x[feed_t] = t_spec."},
    causal_evaluation=False,
    semantic_roles=["feed"],
    # D16's generated case (scripts/coverage_matrix.py; DECISION F6-W5b6a-2)
    coverage={
        "feed": "vapour",
        "parameters": {},
        "specifications": [],
    },
)

#: The unit's `unit_model` descriptor, registered in the built-in table `std.json`.
DESCRIPTOR: Final = descriptor(
    MODEL_ID, "Standard feed", MANIFEST, ["openflowsheet/std/feed.py"], factory=__name__
)


class Feed:
    #: The manifest's D8 members (`units_v2.reactivation` reads them).
    reactivation: Final = MANIFEST["reactivation"]
    t_seed: Final = MANIFEST["t_seed"]
    model_id = MODEL_ID
    version = VERSION
    descriptor_sha256 = descriptor_sha256(DESCRIPTOR)
    self_sha256 = self_sha256(__file__, DESCRIPTOR)

    def __init__(self, t_spec: float, p_spec: float) -> None:
        self.t_spec = t_spec
        self.p_spec = p_spec

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        return declaration(self, binding, MANIFEST, ROWS)

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        (outlet,) = wiring.material["outlet"]
        out = stream(outlet)
        (feed_t,) = decl.owned_variables
        t_spec, p_spec = decl.parameters
        (request,) = point_requests(MANIFEST)

        def feed_p(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            return x[out.pressure] - p[p_spec]

        def feed_h(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            point = handle(o, "feed")
            return out.mass_flow(x) * x[out.h] - enthalpy_flow(point, point.slots)

        def tie_feed_t(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            return x[feed_t] - p[t_spec]

        builders = {"feed_p": feed_p, "feed_h": feed_h, "tie_feed_t": tie_feed_t}
        kinds = {"feed_p": "pressure", "feed_h": "heat_rate", "tie_feed_t": "temperature"}
        return ContributionV2(
            rows=tuple(
                algebraic_row(row, builders[row], kinds[row], dimension(kinds[row])) for row in ROWS
            ),
            owned_variables=(OwnedVariable(feed_t, "temperature", "feed_temperature"),),
            parameters=((t_spec, self.t_spec), (p_spec, self.p_spec)),
            state_points=(request,),
            forms=(
                ZeroFlowFormInstance(
                    "feed_dormant", ("port", "outlet"), ("feed_h",), (("h_label", "h", "zero"),)
                ),
            ),
        )

    def initialize(
        self, decl: UnitDeclaration, inlets: Mapping[str, Sequence[Any]], material: Any
    ) -> Mapping[str, float]:
        """The owned seed: x[feed_t] = t_spec (ruling F6-S1 §6 item 5)."""
        return {owned_id(decl.instance, "x", "feed_t"): self.t_spec}


#: D7's factory of the descriptor (`implementation.factory`, key the model id): model id ->
#: constructor from the instance's SI parameters (LINE07 SL-18-R §5.1; DECISION F8-SL18c-1).
BUILDERS: Final[Mapping[str, Callable[[Mapping[str, float]], Feed]]] = {
    MODEL_ID: lambda p: Feed(p["t_spec"], p["p_spec"]),
}
