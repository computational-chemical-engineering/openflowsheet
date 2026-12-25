"""`std.pfr` 1.0.0: a plug-flow reactor with reaction rates (ADR 0082 D3, D4; X13-spec 3.3).

Steady, one phase, isobaric at `p_spec`. Along the volume fraction z the extents follow
dξ_r/dz = V r_r(T, P, n), ξ(0) = 0, n = n_I + N ξ, by 3-stage Radau IIA collocation (Hairer and
Wanner, Solving ODEs II, IV.5; order 5) on `elements` N equal elements. The node k = 3(e - 1) + i
is stage i of element e, at z = (e - 1 + c_i)/N; the last is the outlet. Rows:

    colloc[<r>][<k>]:  ξ_r,k - ξ_r,(e-1,3) - (V/N) Σ_j a_ij r_r(e,j) = 0
    node_h[<k>]:       H_k - Ḣ_I - z_k Q = 0              `thermal` = `uniform_flux`
    iso:               ṁ_O ĥ_O - Ḣ(n_O, T_R, P_O) = 0     `thermal` = `isothermal`
    mole[<c>]:         n_O,c - n_I,c - Σ_r ν_cr ξ_r,3N = 0
    rx_p, rx_energy:   P_O = p_spec; Q + Ḣ_I = ṁ_O ĥ_O

Each node is a point of the flowsheet's system: `node.<k>` at (H_k, P_O), or `node_t.<k>` at
(T_R, P_O). At a dormant inlet the form `reactor_at_rest` swaps `colloc` for ξ = 0 and `iso` for
T_R = 0; at a dormant outlet `reactor_dormant` swaps `rx_energy` for ĥ_O of the first inlet, or
`iso` where a specification fixes T_R (ADR 0082 Amendment 1-2).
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
    heat_port,
    owned_id,
    row_entry,
    self_sha256,
)
from openflowsheet.std.rate_law import RateState, mean_output, quotient, rate_of, rate_outputs
from openflowsheet.std.reactor_rows import (
    DORMANT,
    DORMANT_FORM,
    ENERGY_ROWS,
    P_SPEC,
    PORTS,
    ReactorSide,
    energy_rows,
    outlet_enthalpy,
)
from openflowsheet.units_v2.nodes import node_ids, point_node
from openflowsheet.units_v2.points import handle
from openflowsheet.units_v2.types import (
    BoundReaction,
    ContributionV2,
    Label,
    OpeningView,
    OwnedVariable,
    ReseedValue,
    RowSpecV2,
    StatePointRequest,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
    ZeroFlowFormInstance,
    algebraic_row,
)

__all__ = ["BUILDERS", "DESCRIPTOR", "RADAU_A", "RADAU_C", "STAGES", "Pfr"]

MODEL_ID: Final = "std.pfr"
STAGES: Final = 3
_S: Final = math.sqrt(6.0)
RADAU_C: Final = ((4.0 - _S) / 10.0, (4.0 + _S) / 10.0, 1.0)
RADAU_A: Final = (
    ((88.0 - 7.0 * _S) / 360.0, (296.0 - 169.0 * _S) / 1800.0, (-2.0 + 3.0 * _S) / 225.0),
    ((296.0 + 169.0 * _S) / 1800.0, (88.0 + 7.0 * _S) / 360.0, (-2.0 - 3.0 * _S) / 225.0),
    ((16.0 - _S) / 36.0, (16.0 + _S) / 36.0, 1.0 / 9.0),
)
UNIFORM_FLUX: Final = "uniform_flux"
ISOTHERMAL: Final = "isothermal"


def _point(name: str, spec: Sequence[str], variable: str) -> dict[str, Any]:
    return {
        "id": name,
        "index": "node",
        "side": "main",
        "amounts": {"reacted": {"port": "inlet", "extent": "extent"}},
        "spec": [list(spec), ["P", "specific"]],
        "inputs": [{"variable": variable}, {"port": "outlet"}],
        "candidates": "method",
        "outputs": ["T"],
        "formulation": "procedural",
    }


_XI_LABEL: Final = {"row": "xi_label", "field": "xi", "label": "zero", "variable": "extent"}
_T_LABEL: Final = {"row": "t_label", "field": "x", "label": "zero", "variable": "t_reactor"}
MANIFEST: Final = common_manifest(
    ports=PORTS,
    parameters=[
        {
            "name": "volume",
            "quantity_kind": "volume",
            "structural": False,
            "domain": {"min": 0, "integer": False},
            "manipulable": False,
        },
        P_SPEC,
        {
            "name": "elements",
            "quantity_kind": "dimensionless",
            "structural": True,
            "domain": {"min": 1, "max": 256, "integer": True},
            "manipulable": False,
        },
        {
            "name": "thermal",
            "quantity_kind": "dimensionless",
            "structural": True,
            "domain": {"values": [UNIFORM_FLUX, ISOTHERMAL], "integer": False},
            "manipulable": False,
        },
    ],
    reactions={"multiplicity": "many", "kinetics": "required"},
    nodes={"parameter": "elements", "per": STAGES},
    internal_variables=[
        {
            "name": "extent",
            "field": "xi",
            "quantity_kind": "molar_flow",
            "index": ["reaction", "node"],
        },
        {"name": "h_node", "field": "x", "quantity_kind": "enthalpy_flow", "index": "node"},
        {"name": "t_reactor", "field": "x", "quantity_kind": "temperature"},
    ],
    # `node` with `uniform_flux`, `node_t` with `isothermal`; beside T, the outputs the reactions'
    # rates read (`rate_law.rate_outputs`)
    state_points=[
        _point("node", ("h", "extensive"), "h_node"),
        _point("node_t", ("T", "specific"), "t_reactor"),
    ],
    rows=[
        {
            **row_entry("colloc", "molar_flow", "xi - xi_prev - volume/N sum_j a_ij r_j = 0"),
            "index": ["reaction", "node"],
        },
        {
            **row_entry("node_h", "heat_rate", "uniform_flux: H - mdot_in h_in - z Q = 0"),
            "index": "node",
        },
        row_entry("iso", "heat_rate", "isothermal: mdot_out h_out - H(n_out, T_R, P_out) = 0"),
        row_entry("mole", "molar_flow", "n_out - n_in - sum_r nu xi_last = 0", "carried"),
        *ENERGY_ROWS,
    ],
    zero_flow_forms=[
        {
            "id": "reactor_at_rest",
            "trigger": {"port": "inlet"},
            "swap": ["colloc", "iso"],
            "labels": [_XI_LABEL, _T_LABEL],
        },
        DORMANT,
    ],
    reactivation={"outlet": {"kind": "unit_code"}},
    t_seed={"specification": True},
    heat_ports=[heat_port()],
    initialization={
        "strategy": "upstream_propagation",
        "notes": "A march of the same equations, element by element, from the inlet state.",
    },
    causal_evaluation=False,
    semantic_roles=["reactor"],
    coverage={
        "feed": "vapour",
        "min_components": 2,
        "parameters": {
            "volume": {"value": 1.0, "unit": "m3"},
            "p_spec": {"value": 1.0, "unit": "1", "of": "feed.P"},
            "elements": {"value": 2, "unit": "1"},
            "thermal": UNIFORM_FLUX,
        },
        "specifications": [
            {
                "id": "q_unit",
                "target": {"variable": "unit~Q[duty]"},
                "kind": "heat_rate",
                "unit": "W",
                "value": 0.0,
                "tolerance": {"absolute": 1e-9},
                "role": "fixed",
                "provenance": "ADR 0065 D16 coverage case (X13)",
            }
        ],
    },
)
DESCRIPTOR: Final = descriptor(
    MODEL_ID,
    "Standard plug-flow reactor with reaction rates",
    MANIFEST,
    [
        "openflowsheet/std/pfr.py",
        "openflowsheet/std/rate_law.py",
        "openflowsheet/std/reactor_rows.py",
    ],
    factory=__name__,
)


class Pfr:
    #: The manifest's D8 members (`units_v2.reactivation` reads them).
    reactivation: Final = MANIFEST["reactivation"]
    t_seed: Final = MANIFEST["t_seed"]
    model_id = MODEL_ID
    version = VERSION
    descriptor_sha256 = descriptor_sha256(DESCRIPTOR)
    self_sha256 = self_sha256(__file__, DESCRIPTOR)

    def __init__(self, volume: float, p_spec: float, elements: float, thermal: str) -> None:
        self.volume = volume
        self.p_spec = p_spec
        self.elements = int(elements)
        self.thermal = thermal
        self.nodes = STAGES * self.elements
        #: Set by `declare` (the declaration holds no coefficient, as `std.conversion_reactor`'s ν).
        self._reactions: tuple[BoundReaction, ...] = ()

    @property
    def isothermal(self) -> bool:
        return self.thermal == ISOTHERMAL

    @property
    def point(self) -> str:
        """The indexed point of `thermal`."""
        return "node_t" if self.isothermal else "node"

    def _declared(self) -> dict[str, Any]:
        """The manifest of this instance: its point's members, its parameters with a value."""
        (point,) = (p for p in MANIFEST["state_points"] if p["id"] == self.point)
        points = [{**point, "id": point_node(self.point, k)} for k in range(1, self.nodes + 1)]
        valued = [p for p in MANIFEST["parameters"] if not p["structural"]]
        return {
            **MANIFEST,
            "internal_variables": [],
            "state_points": points,
            "parameters": valued,
        }

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        self._reactions = binding.reactions
        reactions = [r.id for r in binding.reactions]
        instance = binding.instance
        thermal_rows = ("iso",) if self.isothermal else node_ids("node_h", self.nodes)
        rows = (
            *node_ids("colloc", self.nodes, reactions),
            *thermal_rows,
            *(f"mole[{c}]" for c in binding.ports["outlet"][0].carried),
            "rx_p",
            "rx_energy",
        )
        found = declaration(self, binding, self._declared(), rows)
        extents = (i for r in reactions for i in node_ids(owned_id(instance, "xi", r), self.nodes))
        heat = owned_id(instance, "x", "t_reactor" if self.isothermal else "h_node")
        states = (heat,) if self.isothermal else node_ids(heat, self.nodes)
        return replace(
            found,
            owned_variables=(*extents, *states, *found.owned_variables),
            structural_parameters={"elements": self.elements, "thermal": self.thermal},
        )

    def unpacked(self, owned: Sequence[str]) -> tuple[list[tuple[str, ...]], tuple[str, ...], str]:
        """The owned variables: each reaction's extents by node, H by node or T_R, and Q."""
        count = len(self._reactions) * self.nodes
        extents = [tuple(owned[j : j + self.nodes]) for j in range(0, count, self.nodes)]
        return extents, tuple(owned[count:-1]), owned[-1]

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        rows = _Rows(self, ReactorSide(wiring.material), self._reactions, decl)
        heat = ("temperature", "temperature") if self.isothermal else ("enthalpy_flow", "internal")
        return ContributionV2(
            rows=(
                *rows.collocation(),
                *(rows.isothermal() if self.isothermal else rows.enthalpies()),
                *rows.balances(),
                *energy_rows(rows.side, rows.duty, decl.parameters[1]),
            ),
            owned_variables=(
                *(OwnedVariable(xi, "molar_flow", "extent") for xis in rows.extents for xi in xis),
                *(OwnedVariable(v, *heat) for v in rows.heat),
                OwnedVariable(rows.duty, "heat_rate", "duty"),
            ),
            parameters=((decl.parameters[0], self.volume), (decl.parameters[1], self.p_spec)),
            state_points=self._requests(),
            forms=(_at_rest_form(self.isothermal), DORMANT_FORM),
        )

    def _requests(self) -> tuple[StatePointRequest, ...]:
        """One request per node; an isothermal one also asks for the enthalpy flow (`iso`)."""
        outputs = rate_outputs(self._reactions)
        spec, source = ("h", "extensive"), "h_node"
        if self.isothermal:
            outputs, spec, source = (*outputs, "enthalpy_flow"), ("T", "specific"), "t_reactor"
        return tuple(
            StatePointRequest(
                point_node(self.point, k),
                "main",
                ("reacted", "inlet", "extent"),
                (spec, ("P", "specific")),
                outputs,
                inputs=(("variable", source), ("port", "outlet")),
                node=k,
            )
            for k in range(1, self.nodes + 1)
        )

    def reseed(self, decl: UnitDeclaration, port: str, opening: OpeningView) -> ReseedValue:
        return outlet_enthalpy(decl.owned_variables[-1], opening)


def _at_rest_form(isothermal: bool) -> ZeroFlowFormInstance:
    middle = [("iso", Label("t_label", "x", "zero", "t_reactor"))] if isothermal else []
    pairs = [("colloc", Label("xi_label", "xi", "zero", "extent")), *middle]
    swap, labels = zip(*pairs, strict=True)
    return ZeroFlowFormInstance("reactor_at_rest", ("port", "inlet"), swap, labels)


class _Rows:
    """The rows of one instance (module docstring); nodes are counted from 0 here."""

    def __init__(
        self,
        unit: Pfr,
        side: ReactorSide,
        reactions: Sequence[BoundReaction],
        decl: UnitDeclaration,
    ) -> None:
        self.unit, self.side, self.reactions = unit, side, reactions
        self.extents, self.heat, self.duty = unit.unpacked(decl.owned_variables)
        self.volume = decl.parameters[0]

    def amount(self, x: Mapping[str, Any], component: str, node: int) -> Any:
        """n_c at `node`: n_I,c + Σ_r ν_cr ξ_r."""
        found = self.side.amount_in(x, component)
        for reaction, extents in zip(self.reactions, self.extents, strict=True):
            for c, p, q in reaction.stoichiometry:
                if c == component:
                    found = found + p / q * x[extents[node]]
        return found

    def state(self, x: Mapping[str, Any], o: Mapping[str, Any], node: int) -> RateState:
        point = handle(o, point_node(self.unit.point, node + 1))
        amounts = {c: self.amount(x, c, node) for c in self.side.outlet}
        total = sum(amounts.values())
        return RateState(
            point.point_output("T"),
            x[self.side.out.pressure],
            {c: quotient(n, total) for c, n in amounts.items()},
            lambda output: mean_output(point, output),
        )

    def collocation(self) -> list[RowSpecV2]:
        elements = self.unit.elements

        def colloc(reaction: BoundReaction, extents: Sequence[str], node: int) -> Any:
            stage = node % STAGES
            first = node - stage

            def row(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
                rise: Any = 0.0
                for j, weight in enumerate(RADAU_A[stage]):
                    rise = rise + weight * rate_of(reaction, self.state(x, o, first + j), a)
                before = x[extents[first - 1]] if first else 0.0
                return x[extents[node]] - before - p[self.volume] / elements * rise

            return row

        return [
            _row(f"colloc[{r.id}][{node + 1}]", colloc(r, extents, node), "molar_flow")
            for r, extents in zip(self.reactions, self.extents, strict=True)
            for node in range(self.unit.nodes)
        ]

    def enthalpies(self) -> list[RowSpecV2]:
        def node_h(node: int) -> Any:
            reached = (node // STAGES + RADAU_C[node % STAGES]) / self.unit.elements

            def row(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
                return x[self.heat[node]] - self.side.enthalpy_in(x) - reached * x[self.duty]

            return row

        rows = range(self.unit.nodes)
        return [_row(f"node_h[{node + 1}]", node_h(node), "heat_rate") for node in rows]

    def isothermal(self) -> list[RowSpecV2]:
        last = point_node(self.unit.point, self.unit.nodes)

        def iso(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            out = self.side.out
            return out.mass_flow(x) * x[out.h] - handle(o, last).point_output("enthalpy_flow")

        return [_row("iso", iso, "heat_rate")]

    def balances(self) -> list[RowSpecV2]:
        def mole(component: str) -> Any:
            def row(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
                return x[self.side.outlet[component]] - self.amount(x, component, -1)

            return row

        return [_row(f"mole[{c}]", mole(c), "molar_flow") for c in self.side.outlet]


def _row(name: str, build: Any, kind: str) -> RowSpecV2:
    return algebraic_row(name, build, kind, dimension(kind))


#: D7's factory of the descriptor: model id -> constructor from the instance's parameters (SI).
BUILDERS: Final[Mapping[str, Callable[[Mapping[str, Any]], Pfr]]] = {
    MODEL_ID: lambda p: Pfr(p["volume"], p["p_spec"], p["elements"], p["thermal"]),
}
