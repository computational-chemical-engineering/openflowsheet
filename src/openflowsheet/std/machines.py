"""`std.pump`, `std.compressor` and `std.turbine` (sheet §4.8, C8, Amendment 6) on `h_mass`;
restate `PUMP-*`, `TPU-*`, `TCO-*`, `TTU-*`. One class, `Machine`, with the kind fixing the side
of η in `MCH-work` (DECISION F6-W5b3-1).

Ports `inlet`, `outlet` (material) and `work` (energy, inlet; unconnected in the slice, so its
variable is the unit-owned `W[work]`, D4); parameters `p_spec` (outlet pressure, Pa) and `eta`;
the pump's structural `work_model` (`isentropic` | `incompressible`). Points (candidates the
method's, no declared phase, ADR 0064 D4): `in` = PH(n_I, ĥ_I, P_I) with output Ṡ (and, for the
`incompressible` pump, the per-phase v instead); `isen` = PS(n_I, x[isen_s], P_O), `inputs:
[{variable: isen_s}, {port: outlet}]`, for every isentropic machine. Rows:

- `mole[<c>]`: n_O,c - n_I,c (C1; one per carried amount, as `std.valve`);
- `mch_p`: P_O - p[p_spec];
- `mch_energy`: W + ṁ_I ĥ_I - ṁ_O ĥ_O;
- `mch_work`, Ḣ^isen read `amount_weighted`: pump and compressor η W - (Ḣ^isen - ṁ_I ĥ_I),
  turbine W - η (Ḣ^isen - ṁ_I ĥ_I); the `incompressible` pump η W - (P_O - P_I) V̇^in with
  V̇^in = Σ_p n_p v_p of `in`, read `amount_weighted` (DECISION F6-W5b3-2);
- `tie_isen_s`: x[isen_s] - Ṡ(in) (ruling R3; `+0.0` at dormancy, regular); not for the
  `incompressible` pump, which has no `isen` and no `isen_s`.

Form `machine_dormant`: trigger `{port: outlet}` (LINE07-X08 ruling 1), swap `[mch_energy]`,
label of U. At a dormant root `in` and `isen` are dormant (C4) and `mch_work` gives W = 0.
`initialize` seeds x[isen_s] = Ṡ at the inlet state (ruling F6-S1 §6 item 5), evaluated on the
problem's `MaterialModel` at the point `in`. The bounds and admissibility checks are the
verifier's (SL-17; check (7)): pump and compressor P_spec >= P_I and W >= 0, turbine
P_spec <= P_I and W <= 0; a pump inlet with VAPOR active, a compressor or turbine inlet with
LIQUID active.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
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
from openflowsheet.units_v2.forms import port_dormant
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

__all__ = [
    "BUILDERS",
    "COMPRESSOR_DESCRIPTOR",
    "COMPRESSOR_MANIFEST",
    "PUMP_DESCRIPTOR",
    "PUMP_MANIFEST",
    "TURBINE_DESCRIPTOR",
    "TURBINE_MANIFEST",
    "Compressor",
    "Machine",
    "Pump",
    "Turbine",
]

PUMP_ID: Final = "std.pump"
COMPRESSOR_ID: Final = "std.compressor"
TURBINE_ID: Final = "std.turbine"
WORK_MODELS: Final = ("isentropic", "incompressible")
_ROWS: Final = ("mch_p", "mch_energy", "mch_work", "tie_isen_s")
_KINDS: Final = {
    "mole": "molar_flow",
    "mch_p": "pressure",
    "mch_energy": "heat_rate",
    "mch_work": "heat_rate",
    "tie_isen_s": "entropy_flow",
}
#: `MCH-work`'s statement per kind and work model (sheet §4.8).
_TURBINE_WORK: Final = "W - eta (H_isen - mdot_in h_in) = 0"
_ISENTROPIC_WORK: Final = "eta W - (H_isen - mdot_in h_in) = 0"
_INCOMPRESSIBLE_WORK: Final = "eta W - (P_out - P_in) Vdot_in = 0"
_WORK_MODEL: Final = {
    "name": "work_model",
    "quantity_kind": "dimensionless",
    "structural": True,
    "domain": {"values": list(WORK_MODELS), "integer": False},
    "manipulable": False,
}


def _manifest(
    role: str,
    work: str,
    *,
    in_outputs: Sequence[str] = ("entropy_flow",),
    isentropic: bool = True,
    structural: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """A machine's D2 manifest: `role` its semantic role, `work` `MCH-work`'s statement,
    `in_outputs` the point `in`'s outputs, `isentropic` whether it has `isen`, `isen_s` and
    `tie_isen_s`, `structural` its structural parameters (after `p_spec` and `eta`)."""
    in_point = {
        "id": "in",
        "side": "main",
        "amounts": {"port": "inlet"},
        "spec": [["h", "specific"], ["P", "specific"]],
        "candidates": "method",
        "outputs": list(in_outputs),
        "formulation": "procedural",
    }
    isen_point = {
        "id": "isen",
        "side": "main",
        "amounts": {"port": "inlet"},
        "spec": [["s", "extensive"], ["P", "specific"]],
        "inputs": [{"variable": "isen_s"}, {"port": "outlet"}],
        "candidates": "method",
        "outputs": ["h"],
        "formulation": "procedural",
    }
    rows = [
        row_entry("mole", "molar_flow", "n_out - n_in = 0", "carried"),
        row_entry("mch_p", "pressure", "P_out - p_spec = 0"),
        row_entry("mch_energy", "heat_rate", "W + mdot_in h_in - mdot_out h_out = 0"),
        row_entry("mch_work", "heat_rate", work),
    ]
    if isentropic:
        rows.append(row_entry("tie_isen_s", "entropy_flow", "isen_s - S_in = 0"))
    return common_manifest(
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
            *(dict(p) for p in structural),
        ],
        internal_variables=[{"name": "isen_s", "field": "x", "quantity_kind": "entropy_flow"}]
        if isentropic
        else [],
        state_points=[in_point, isen_point] if isentropic else [in_point],
        rows=rows,
        zero_flow_forms=[
            {
                "id": "machine_dormant",
                "trigger": {"port": "outlet"},
                "swap": ["mch_energy"],
                "labels": [{"row": "h_label", "field": "h", "label": "first_inlet"}],
            }
        ],
        reactivation={"outlet": {"kind": "unit_code"}},
        t_seed="first_flowing_inlet",
        initialization={
            "strategy": "upstream_propagation",
            "notes": "x[isen_s] = S at the inlet state; the outlet from the inlet."
            if isentropic
            else "The outlet from the inlet.",
        },
        causal_evaluation=False,
        semantic_roles=[role],
    )


TURBINE_MANIFEST: Final = _manifest("turbine", _TURBINE_WORK) | {
    # D16's generated case (scripts/coverage_matrix.py; DECISION F6-W5b6a-2)
    "coverage": {
        "feed": "vapour",
        "parameters": {
            "p_spec": {"value": 0.5, "unit": "1", "of": "feed.P"},  # r x P_feed (X08-R11b)
            "eta": {"value": 0.85, "unit": "1"},
        },
        "specifications": [],
    },
}
COMPRESSOR_MANIFEST: Final = _manifest("compressor", _ISENTROPIC_WORK) | {
    # D16's generated case (scripts/coverage_matrix.py; DECISION F6-W5b6a-2)
    "coverage": {
        "feed": "vapour",
        "parameters": {
            "p_spec": {"value": 1.5, "unit": "1", "of": "feed.P"},  # r x P_feed (X08-R11b)
            "eta": {"value": 0.75, "unit": "1"},
        },
        "specifications": [],
    },
}
#: The pump's registered manifest: both work models' members (`in` with Ṡ and v, `isen`,
#: `isen_s`, `tie_isen_s`); an instance declares its work model's (DECISION F6-W5b3-3).
PUMP_MANIFEST: Final = _manifest(
    "pump",
    f"{_ISENTROPIC_WORK} (isentropic); {_INCOMPRESSIBLE_WORK} (incompressible)",
    in_outputs=("entropy_flow", "v"),
    structural=(_WORK_MODEL,),
) | {
    # D16's generated case (scripts/coverage_matrix.py; DECISION F6-W5b6a-2)
    "coverage": {
        "feed": "liquid",
        "parameters": {
            "p_spec": {"value": 1.5, "unit": "1", "of": "feed.P"},  # r x P_feed (X08-R11b)
            "eta": {"value": 0.75, "unit": "1"},
            "work_model": "isentropic",  # a choice parameter, as given (LINE07-X08 ruling 6)
        },
        "specifications": [],
    },
}
#: The pump's instance manifests by work model (the parameters without `work_model`).
_PUMP_VARIANTS: Final = {
    "isentropic": _manifest("pump", _ISENTROPIC_WORK),
    "incompressible": _manifest("pump", _INCOMPRESSIBLE_WORK, in_outputs=("v",), isentropic=False),
}

#: The machines' `unit_model` descriptors, registered in the built-in table `std.json`.
TURBINE_DESCRIPTOR: Final = descriptor(
    TURBINE_ID,
    "Standard turbine",
    TURBINE_MANIFEST,
    ["openflowsheet/std/machines.py"],
    factory=__name__,
) | {"requires": [["conn:mat-v1"], ["vocab:s:1"]]}  # F5-WO2b 5.6: the isentropic row reads s
COMPRESSOR_DESCRIPTOR: Final = descriptor(
    COMPRESSOR_ID,
    "Standard compressor",
    COMPRESSOR_MANIFEST,
    ["openflowsheet/std/machines.py"],
    factory=__name__,
) | {"requires": [["conn:mat-v1"], ["vocab:s:1"]]}  # F5-WO2b 5.6: the isentropic row reads s
PUMP_DESCRIPTOR: Final = descriptor(
    PUMP_ID, "Standard pump", PUMP_MANIFEST, ["openflowsheet/std/machines.py"], factory=__name__
)


class Machine:
    """Sheet §4.8's rows for one machine kind; a subclass names the kind's model id, manifest,
    descriptor and the side of η (`expander`: the turbine's W - η (...))."""

    #: The manifest's D8 members (`units_v2.reactivation` reads them); the same for every kind.
    reactivation: Final = TURBINE_MANIFEST["reactivation"]
    t_seed: Final = TURBINE_MANIFEST["t_seed"]
    version = VERSION
    model_id: str
    expander: bool
    manifest: Mapping[str, Any]

    def __init__(self, p_spec: float, eta: float) -> None:
        self.p_spec = p_spec
        self.eta = eta

    @property
    def isentropic(self) -> bool:
        """Whether `MCH-work` reads the isentropic point `isen` (every kind but the
        `incompressible` pump)."""
        return True

    def _manifest(self) -> Mapping[str, Any]:
        """The instance's manifest (the pump's: its work model's)."""
        return self.manifest

    def _moles(self, binding: UnitBinding) -> tuple[str, ...]:
        """The mole rows' ids, `mole[<c>]` per carried amount of the outlet's first connection,
        in its carried order (F5-WO2b Q5 (a); ruling 6)."""
        return tuple(f"mole[{c}]" for c in binding.ports["outlet"][0].carried)

    def _rows(self) -> tuple[str, ...]:
        return _ROWS if self.isentropic else _ROWS[:-1]

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        return declaration(self, binding, self._manifest(), self._moles(binding) + self._rows())

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        (inlet,), (outlet,) = wiring.material["inlet"], wiring.material["outlet"]
        into, out = stream(inlet), stream(outlet)
        *isen_s, work = decl.owned_variables
        p_spec, eta = decl.parameters
        expander = self.expander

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
            ideal = enthalpy_flow(point, point.slots) - into.mass_flow(x) * x[into.h]
            if expander:
                return x[work] - p[eta] * ideal
            return p[eta] * x[work] - ideal

        def mch_work_incompressible(
            x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any
        ) -> Any:
            point = handle(o, "in")
            volume = point.amount_weighted("v", point.slots[0])
            for slot in point.slots[1:]:
                volume = volume + point.amount_weighted("v", slot)
            return p[eta] * x[work] - (x[out.pressure] - x[into.pressure]) * volume

        def tie_isen_s(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            return x[isen_s[0]] - handle(o, "in").point_output("entropy_flow")

        names = tuple(row for row in decl.rows if row.startswith("mole["))
        builders: dict[str, Any] = {row: mole(k) for k, row in enumerate(names)}
        builders.update(
            mch_p=mch_p,
            mch_energy=mch_energy,
            mch_work=mch_work if self.isentropic else mch_work_incompressible,
            tie_isen_s=tie_isen_s,
        )
        rows = tuple(
            algebraic_row(
                row,
                builders[row],
                _KINDS["mole" if row in names else row],
                dimension(_KINDS["mole" if row in names else row]),
            )
            for row in names + self._rows()
        )
        owned: tuple[OwnedVariable, ...] = (OwnedVariable(work, "power", "work"),)
        if self.isentropic:
            owned = (OwnedVariable(isen_s[0], "entropy_flow", "isentropic_entropy_flow"), *owned)
        return ContributionV2(
            rows=rows,
            owned_variables=owned,
            parameters=((p_spec, self.p_spec), (eta, self.eta)),
            state_points=point_requests(self._manifest()),
            forms=(
                ZeroFlowFormInstance(
                    "machine_dormant",
                    ("port", "outlet"),
                    ("mch_energy",),
                    (("h_label", "h", "first_inlet"),),
                ),
            ),
        )

    def reseed(self, decl: UnitDeclaration, port: str, opening: OpeningView) -> ReseedValue:
        """D8 `unit_code` (sheet §4.8): ĥ_O = ĥ_I + W/ṁ_I with W from `MCH-work` at the
        opening's points, `isen_s` from `tie_isen_s` there (`in`'s Ṡ), both re-seeded with it
        (sheet C6). A refused point raises (the framework refuses the opening). A quotient only
        of a flowing ṁ (sheet C6): at a dormant inlet the seed is the form's label, ĥ_I
        (DECISION F6-W5b3-4, as F6-W5b2-7)."""
        (inlet,) = opening.material["inlet"]
        into = stream(inlet)
        *isen_s, work = decl.owned_variables
        h_in = opening.values[into.h]
        if port_dormant(tuple(opening.values[a] for a in into.amounts)):
            return ReseedValue(h_in)
        mass = into.mass_flow(opening.values)
        if not self.isentropic:
            found = opening.point("in", {})
            slots = [name[: -len(".n")] for name in found if name.endswith(".n")]
            volume = math.fsum(found[f"{slot}.n"] * found[f"{slot}.v"] for slot in slots)
            (outlet,) = opening.material["outlet"]
            rise = opening.values[stream(outlet).pressure] - opening.values[into.pressure]
            w = rise * volume / self.eta
            return ReseedValue(h_in + w / mass, {work: w})
        entropy = opening.point("in", {})["entropy_flow"]
        isen = opening.point("isen", {isen_s[0]: entropy})
        slots = [name[: -len(".n")] for name in isen if name.endswith(".n")]
        h_isen = math.fsum(isen[f"{slot}.n"] * isen[f"{slot}.h"] for slot in slots)
        ideal = h_isen - mass * h_in
        w = self.eta * ideal if self.expander else ideal / self.eta
        return ReseedValue(h_in + w / mass, {isen_s[0]: entropy, work: w})

    def initialize(
        self, decl: UnitDeclaration, inlets: Mapping[str, Sequence[Any]], material: Any
    ) -> Mapping[str, float]:
        """The owned seed x[isen_s] = Ṡ(in) at the inlet state (ruling F6-S1 §6 item 5):
        `inlets["inlet"]` holds the inlet point's input values (amounts, ĥ, P) and `material`
        the problem's `MaterialModel`, where `<instance>#in` is opened there first. The
        `incompressible` pump owns no seeded variable."""
        if not self.isentropic:
            return {}
        (values,) = inlets["inlet"]
        point = f"{decl.instance}#in"
        material.open(point, tuple(values))  # the opening the contract repeats at x0
        found = material.evaluate(point, tuple(values))
        return {owned_id(decl.instance, "x", "isen_s"): float(found.values[0])}


class Turbine(Machine):
    model_id = TURBINE_ID
    expander = True
    manifest = TURBINE_MANIFEST
    descriptor_sha256 = descriptor_sha256(TURBINE_DESCRIPTOR)
    self_sha256 = self_sha256(__file__, TURBINE_DESCRIPTOR)


class Compressor(Machine):
    model_id = COMPRESSOR_ID
    expander = False
    manifest = COMPRESSOR_MANIFEST
    descriptor_sha256 = descriptor_sha256(COMPRESSOR_DESCRIPTOR)
    self_sha256 = self_sha256(__file__, COMPRESSOR_DESCRIPTOR)


class Pump(Machine):
    model_id = PUMP_ID
    expander = False
    manifest = PUMP_MANIFEST
    descriptor_sha256 = descriptor_sha256(PUMP_DESCRIPTOR)
    self_sha256 = self_sha256(__file__, PUMP_DESCRIPTOR)

    def __init__(self, p_spec: float, eta: float, work_model: str) -> None:
        if work_model not in WORK_MODELS:
            raise ValueError(f"std.pump: work_model {work_model!r} not in {WORK_MODELS}")
        super().__init__(p_spec, eta)
        self.work_model = work_model

    @property
    def isentropic(self) -> bool:
        return self.work_model == "isentropic"

    def _manifest(self) -> Mapping[str, Any]:
        return _PUMP_VARIANTS[self.work_model]

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        return replace(
            super().declare(binding), structural_parameters={"work_model": self.work_model}
        )


#: D7's factory of the descriptor (`implementation.factory`, key the model id): model id ->
#: constructor from the instance's SI parameters (LINE07 SL-18-R §5.1; DECISION F8-SL18c-1).
#: The pump's `work_model` is a choice parameter: a string in the revision, which the route
#: passes as given (LINE07-X08 ruling 6; finding F6-W5b3-F1).
BUILDERS: Final[Mapping[str, Callable[[Mapping[str, Any]], Machine]]] = {
    TURBINE_ID: lambda p: Turbine(p["p_spec"], p["eta"]),
    COMPRESSOR_ID: lambda p: Compressor(p["p_spec"], p["eta"]),
    PUMP_ID: lambda p: Pump(p["p_spec"], p["eta"], p["work_model"]),
}
