"""`std.turbine` (sheet §4.8, C8, Amendment 6) on `h_mass`; `std.pump` and `std.compressor` join
here in W5b.

Ports `inlet`, `outlet` (material) and `work` (energy, inlet; unconnected in the slice, so its
variable is the unit-owned `W[work]`, D4); parameters `p_spec` (outlet pressure, Pa) and `eta`.
Points (candidates the method's, no declared phase, ADR 0064 D4): `in` = PH(n_I, ĥ_I, P_I) with
output Ṡ; `isen` = PS(n_I, x[isen_s], P_O), `inputs: [{variable: isen_s}, {port: outlet}]`.
Rows:

- `mole`: n_O - n_I (C1; one carried amount in the slice);
- `mch_p`: P_O - p[p_spec];
- `mch_energy`: W + ṁ_I ĥ_I - ṁ_O ĥ_O;
- `mch_work`: W - η (Ḣ^isen - ṁ_I ĥ_I), Ḣ^isen read `amount_weighted` (the turbine form);
- `tie_isen_s`: x[isen_s] - Ṡ(in) (ruling R3; `+0.0` at dormancy, regular).

Form `machine_dormant`: trigger `{port: inlet}`, swap `[mch_energy]`, label of U (declared; W4b
builds the swap). `initialize` seeds x[isen_s] = Ṡ at the inlet state (ruling F6-S1 §6 item 5),
evaluated on the problem's `MaterialModel` at the point `in`. The bounds and admissibility checks
(P_spec <= P_I, W <= 0, an inlet with LIQUID active) are the verifier's (SL-17).
"""

from __future__ import annotations

import math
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
    OpeningView,
    OwnedVariable,
    ReseedValue,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
    ZeroFlowFormInstance,
    algebraic_row,
)

__all__ = ["BUILDERS", "TURBINE_DESCRIPTOR", "TURBINE_MANIFEST", "Turbine"]

TURBINE_ID: Final = "std.turbine"
_ROWS: Final = ("mch_p", "mch_energy", "mch_work", "tie_isen_s")
_KINDS: Final = {
    "mole": "molar_flow",
    "mch_p": "pressure",
    "mch_energy": "heat_rate",
    "mch_work": "heat_rate",
    "tie_isen_s": "entropy_flow",
}
TURBINE_MANIFEST: Final = common_manifest(
    ports=[
        material_port("inlet", "inlet"),
        material_port("outlet", "outlet"),
        {
            "name": "work",
            "kind": "energy",
            "direction": "inlet",
            "multiplicity": 1,
            "subset_fill": False,
        },
    ],
    parameters=[
        {
            "name": "p_spec",
            "quantity_kind": "pressure",
            "structural": False,
            "domain": {"min": 0, "integer": False},
            "manipulable": True,
        },
        {
            "name": "eta",
            "quantity_kind": "dimensionless",
            "structural": False,
            "domain": {"min": 0, "max": 1, "integer": False},
            "manipulable": True,
        },
    ],
    internal_variables=[
        {"name": "isen_s", "field": "x", "quantity_kind": "entropy_flow"},
    ],
    state_points=[
        {
            "id": "in",
            "side": "main",
            "amounts": {"port": "inlet"},
            "spec": [["h", "specific"], ["P", "specific"]],
            "candidates": "method",
            "outputs": ["entropy_flow"],
            "formulation": "procedural",
        },
        {
            "id": "isen",
            "side": "main",
            "amounts": {"port": "inlet"},
            "spec": [["s", "extensive"], ["P", "specific"]],
            "inputs": [{"variable": "isen_s"}, {"port": "outlet"}],
            "candidates": "method",
            "outputs": ["h"],
            "formulation": "procedural",
        },
    ],
    rows=[
        row_entry("mole", "molar_flow", "n_out - n_in = 0", "carried"),
        row_entry("mch_p", "pressure", "P_out - p_spec = 0"),
        row_entry("mch_energy", "heat_rate", "W + mdot_in h_in - mdot_out h_out = 0"),
        row_entry("mch_work", "heat_rate", "W - eta (H_isen - mdot_in h_in) = 0"),
        row_entry("tie_isen_s", "entropy_flow", "isen_s - S_in = 0"),
    ],
    zero_flow_forms=[
        {
            "id": "machine_dormant",
            "trigger": {"port": "inlet"},
            "swap": ["mch_energy"],
            "labels": [{"row": "h_label", "field": "h", "label": "first_inlet"}],
        }
    ],
    reactivation={"outlet": {"kind": "unit_code"}},
    t_seed="first_flowing_inlet",
    initialization={
        "strategy": "upstream_propagation",
        "notes": "x[isen_s] = S at the inlet state; the outlet from the inlet.",
    },
    causal_evaluation=False,
    semantic_roles=["turbine"],
)

#: The turbine's `unit_model` descriptor, registered in the built-in table `std.json`.
TURBINE_DESCRIPTOR: Final = descriptor(
    TURBINE_ID,
    "Standard turbine",
    TURBINE_MANIFEST,
    ["openflowsheet/std/machines.py"],
    factory=__name__,
)


class Turbine:
    #: The manifest's D8 members (`units_v2.reactivation` reads them).
    reactivation: Final = TURBINE_MANIFEST["reactivation"]
    t_seed: Final = TURBINE_MANIFEST["t_seed"]
    model_id = TURBINE_ID
    version = VERSION
    descriptor_sha256 = descriptor_sha256(TURBINE_DESCRIPTOR)
    self_sha256 = self_sha256(__file__, TURBINE_DESCRIPTOR)

    def __init__(self, p_spec: float, eta: float) -> None:
        self.p_spec = p_spec
        self.eta = eta

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        return declaration(self, binding, TURBINE_MANIFEST, ("mole",) + _ROWS)

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        (inlet,), (outlet,) = wiring.material["inlet"], wiring.material["outlet"]
        into, out = stream(inlet), stream(outlet)
        isen_s, work = decl.owned_variables
        p_spec, eta = decl.parameters

        def mole(k: int) -> Any:
            def row(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
                return x[out.amounts[k]] - x[into.amounts[k]]

            return row

        def mch_p(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            return x[out.pressure] - p[p_spec]

        def mch_energy(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            return x[work] + into.mass_flow(x) * x[into.h] - out.mass_flow(x) * x[out.h]

        def mch_work(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            point = handle(o, "isen")
            return x[work] - p[eta] * (
                enthalpy_flow(point, point.slots) - into.mass_flow(x) * x[into.h]
            )

        def tie_isen_s(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            return x[isen_s] - handle(o, "in").point_output("entropy_flow")

        if len(into.amounts) != 1:
            # D2's `carried` row index has no compiled-id rule yet (F6 decision S2-4); the
            # slice's phase service is C = 1 (`flash:multicomponent`, F5-WO2)
            raise ValueError(f"{decl.instance}: std.turbine carries one amount in the slice")
        moles = ("mole",)
        builders: dict[str, Any] = {row: mole(k) for k, row in enumerate(moles)}
        builders.update(
            mch_p=mch_p, mch_energy=mch_energy, mch_work=mch_work, tie_isen_s=tie_isen_s
        )
        rows = tuple(
            algebraic_row(
                row,
                builders[row],
                _KINDS["mole" if row in moles else row],
                dimension(_KINDS["mole" if row in moles else row]),
            )
            for row in moles + _ROWS
        )
        return ContributionV2(
            rows=rows,
            owned_variables=(
                OwnedVariable(isen_s, "entropy_flow", "isentropic_entropy_flow"),
                OwnedVariable(work, "power", "work"),
            ),
            parameters=((p_spec, self.p_spec), (eta, self.eta)),
            state_points=point_requests(TURBINE_MANIFEST),
            forms=(
                ZeroFlowFormInstance(
                    "machine_dormant",
                    ("port", "inlet"),
                    ("mch_energy",),
                    (("h_label", "h", "first_inlet"),),
                ),
            ),
        )

    def reseed(self, decl: UnitDeclaration, port: str, opening: OpeningView) -> ReseedValue:
        """D8 `unit_code` (sheet §4.8): ĥ_O = ĥ_I + W/ṁ_I with W from `MCH-work` at the
        opening's points, `isen_s` from `tie_isen_s` there (`in`'s Ṡ), both re-seeded with it
        (sheet C6). A refused point raises (the framework refuses the opening)."""
        (inlet,) = opening.material["inlet"]
        into = stream(inlet)
        isen_s, work = decl.owned_variables
        entropy = opening.point("in", {})["entropy_flow"]
        isen = opening.point("isen", {isen_s: entropy})
        slots = [name[: -len(".n")] for name in isen if name.endswith(".n")]
        h_isen = math.fsum(isen[f"{slot}.n"] * isen[f"{slot}.h"] for slot in slots)
        mass = into.mass_flow(opening.values)
        h_in = opening.values[into.h]
        w = self.eta * (h_isen - mass * h_in)
        return ReseedValue(h_in + w / mass, {isen_s: entropy, work: w})

    def initialize(
        self, decl: UnitDeclaration, inlets: Mapping[str, Sequence[Any]], material: Any
    ) -> Mapping[str, float]:
        """The owned seed x[isen_s] = Ṡ(in) at the inlet state (ruling F6-S1 §6 item 5):
        `inlets["inlet"]` holds the inlet point's input values (amounts, ĥ, P) and `material`
        the problem's `MaterialModel`, where `<instance>#in` is opened there first."""
        (values,) = inlets["inlet"]
        point = f"{decl.instance}#in"
        material.open(point, tuple(values))  # the opening the contract repeats at x0
        found = material.evaluate(point, tuple(values))
        return {owned_id(decl.instance, "x", "isen_s"): float(found.values[0])}


#: D7's factory of the descriptor (`implementation.factory`, key the model id): model id ->
#: constructor from the instance's SI parameters (LINE07 SL-18-R §5.1; DECISION F8-SL18c-1).
BUILDERS: Final[Mapping[str, Callable[[Mapping[str, float]], Turbine]]] = {
    TURBINE_ID: lambda p: Turbine(p["p_spec"], p["eta"]),
}
