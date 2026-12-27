"""`std.cstr` 1.0.0: an ideally mixed reactor with reaction rates (ADR 0082; X13-spec 3.2).

The rates are those of the instance's reaction set (`power_law`, `std/rate_law.py`) at the outlet
state, per volume of the reactor. Point `rx` is the outlet's (n_O, ĥ_O, P_O) and has one phase: two
are refused `reaction_phase_ambiguous(<instance>, <signature>)` where the point opens, since the
model does not say which phase reacts and in what volume. Rows:

    rate[<r>]:  ξ_r - V r_r = 0
    mole[<c>]:  n_O,c - n_I,c - Σ_r ν_cr ξ_r = 0
    rx_p:       P_O - p_spec = 0
    rx_energy:  Q + Σ_k ṁ_k ĥ_k - ṁ_O ĥ_O = 0

Dependent reactions are allowed: the rates fix each extent. At a dormant outlet a rate is undefined,
and the form `reactor_dormant` swaps each `rate[<r>]` for ξ_r = 0. A result says nothing of other
steady states (`steady_state_not_unique_checked`).
"""

from __future__ import annotations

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
    point_requests,
    row_entry,
    self_sha256,
)
from openflowsheet.std.rate_law import RateState, mean_output, quotient, rate_of, rate_outputs
from openflowsheet.std.reactor_rows import (
    DORMANT,
    ENERGY_ROWS,
    P_SPEC,
    PORTS,
    ReactorSide,
    energy_rows,
    outlet_enthalpy,
)
from openflowsheet.units_v2.points import handle
from openflowsheet.units_v2.types import (
    BoundReaction,
    ContributionV2,
    Label,
    OpeningView,
    OwnedVariable,
    ReseedValue,
    RowSpecV2,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
    ZeroFlowFormInstance,
    algebraic_row,
)

__all__ = ["BUILDERS", "DESCRIPTOR", "Cstr"]

MODEL_ID: Final = "std.cstr"
VOLUME: Final = {
    "name": "volume",
    "quantity_kind": "volume",
    "structural": False,
    "domain": {"min": 0, "integer": False},
    "manipulable": False,
}
XI_LABEL: Final = Label("xi_label", "xi", "zero", "extent")

MANIFEST: Final = common_manifest(
    ports=PORTS,
    parameters=[VOLUME, P_SPEC],
    reactions={"multiplicity": "many", "kinetics": "required"},
    internal_variables=[
        {"name": "extent", "field": "xi", "quantity_kind": "molar_flow", "index": "reaction"}
    ],
    # beside T, the outputs the reactions' rates read (`rate_law.rate_outputs`)
    state_points=[
        {
            "id": "rx",
            "side": "main",
            "amounts": {"port": "outlet"},
            "spec": [["h", "specific"], ["P", "specific"]],
            "inputs": [{"port": "outlet"}, {"port": "outlet"}],
            "candidates": "method",
            "outputs": ["T"],
            "formulation": "procedural",
        }
    ],
    rows=[
        {**row_entry("rate", "molar_flow", "xi - volume r = 0"), "index": "reaction"},
        row_entry("mole", "molar_flow", "n_out - n_in - sum_r nu xi = 0", "carried"),
        *ENERGY_ROWS,
    ],
    zero_flow_forms=[
        {
            **DORMANT,
            "swap": ["rate", "rx_energy"],
            "labels": [
                {"row": "xi_label", "field": "xi", "label": "zero", "variable": "extent"},
                *DORMANT["labels"],
            ],
        }
    ],
    reactivation={"outlet": {"kind": "unit_code"}},
    t_seed={"specification": True},
    heat_ports=[heat_port()],
    initialization={
        "strategy": "upstream_propagation",
        "notes": "The inlet state with extents 0, at the specified T or duty.",
    },
    causal_evaluation=False,
    semantic_roles=["reactor"],
    coverage={
        "feed": "vapour",
        "min_components": 2,
        "parameters": {
            "volume": {"value": 1.0, "unit": "m3"},
            "p_spec": {"value": 1.0, "unit": "1", "of": "feed.P"},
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
    "Standard ideally mixed reactor with reaction rates",
    MANIFEST,
    [
        "openflowsheet/std/cstr.py",
        "openflowsheet/std/rate_law.py",
        "openflowsheet/std/reactor_rows.py",
    ],
    factory=__name__,
)
_DORMANT_FORM: Final = ZeroFlowFormInstance(
    "reactor_dormant",
    ("port", "outlet"),
    ("rate", "rx_energy"),
    (XI_LABEL, Label("h_label", "h", "first_inlet")),
)


class Cstr:
    #: The manifest's D8 members (`units_v2.reactivation` reads them).
    reactivation: Final = MANIFEST["reactivation"]
    t_seed: Final = MANIFEST["t_seed"]
    model_id = MODEL_ID
    version = VERSION
    descriptor_sha256 = descriptor_sha256(DESCRIPTOR)
    self_sha256 = self_sha256(__file__, DESCRIPTOR)

    def __init__(self, volume: float, p_spec: float) -> None:
        self.volume = volume
        self.p_spec = p_spec
        #: Set by `declare` (the declaration holds no coefficient, as `std.conversion_reactor`'s ν).
        self._reactions: tuple[BoundReaction, ...] = ()

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        self._reactions = binding.reactions
        rows = (
            *(f"rate[{r.id}]" for r in binding.reactions),
            *(f"mole[{c}]" for c in binding.ports["outlet"][0].carried),
            "rx_p",
            "rx_energy",
        )
        found = declaration(self, binding, {**MANIFEST, "internal_variables": []}, rows)
        extents = tuple(owned_id(binding.instance, "xi", r.id) for r in binding.reactions)
        return replace(found, owned_variables=(*extents, *found.owned_variables))

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        side = ReactorSide(wiring.material)
        *extents, duty = decl.owned_variables
        volume, p_spec = decl.parameters
        (request,) = point_requests(MANIFEST)
        return ContributionV2(
            rows=(
                *self._rate_rows(side, extents, volume),
                *self._mole_rows(side, extents),
                *energy_rows(side, duty, p_spec),
            ),
            owned_variables=(
                *(OwnedVariable(xi, "molar_flow", "extent") for xi in extents),
                OwnedVariable(duty, "heat_rate", "duty"),
            ),
            parameters=((volume, self.volume), (p_spec, self.p_spec)),
            state_points=(replace(request, outputs=rate_outputs(self._reactions)),),
            forms=(_DORMANT_FORM,),
        )

    def _rate_rows(self, side: ReactorSide, extents: Sequence[str], volume: str) -> list[RowSpecV2]:
        def rate(xi: str, reaction: BoundReaction) -> Any:
            def row(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
                return x[xi] - p[volume] * rate_of(reaction, _outlet_state(side, x, o), a)

            return row

        return [
            algebraic_row(
                f"rate[{reaction.id}]",
                rate(xi, reaction),
                "molar_flow",
                dimension("molar_flow"),
            )
            for xi, reaction in zip(extents, self._reactions, strict=True)
        ]

    def _mole_rows(self, side: ReactorSide, extents: Sequence[str]) -> list[RowSpecV2]:
        formed: dict[str, list[tuple[float, str]]] = {}
        for xi, reaction in zip(extents, self._reactions, strict=True):
            for c, p, q in reaction.stoichiometry:
                formed.setdefault(c, []).append((p / q, xi))

        def mole(component: str) -> Any:
            def row(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
                found = x[side.outlet[component]] - side.amount_in(x, component)
                for coefficient, xi in formed.get(component, ()):
                    found = found - coefficient * x[xi]
                return found

            return row

        return [
            algebraic_row(f"mole[{c}]", mole(c), "molar_flow", dimension("molar_flow"))
            for c in side.outlet
        ]

    def reseed(self, decl: UnitDeclaration, port: str, opening: OpeningView) -> ReseedValue:
        return outlet_enthalpy(decl.owned_variables[-1], opening)


def _outlet_state(side: ReactorSide, x: Mapping[str, Any], o: Mapping[str, Any]) -> RateState:
    """The outlet's state as a rate reads it, its phase outputs from the point `rx`."""
    point = handle(o, "rx")
    total: Any = 0.0
    for amount in side.outlet.values():
        total = total + x[amount]
    return RateState(
        point.point_output("T"),
        x[side.out.pressure],
        {c: quotient(x[amount], total) for c, amount in side.outlet.items()},
        lambda output: mean_output(point, output),
    )


#: D7's factory of the descriptor: model id -> constructor from the instance's parameters (SI).
BUILDERS: Final[Mapping[str, Callable[[Mapping[str, Any]], Cstr]]] = {
    MODEL_ID: lambda p: Cstr(p["volume"], p["p_spec"]),
}
