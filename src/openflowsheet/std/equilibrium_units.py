"""The two reactors at chemical equilibrium, `std.gibbs_reactor` and `std.equilibrium_reactor`
(X13-spec 2.1; ADR 0082 D1), on `h_mass`.

Ports `inlet` (material, many), `outlet` (material) and `duty` (energy; positive into the unit);
parameter `p_spec` (Pa); owned Q. The point `rx` takes the amounts of every inlet, one inlet after
the other, and (ĥ, P) of the outlet: the state of largest entropy among all states with that
enthalpy flow and with the conserved amounts of the inlets. Conserved are the elements
(`std.gibbs_reactor`: every reaction they allow), or what the instance's reactions conserve
(`std.equilibrium_reactor`). Rows:

- `route_outlet_<k>`: n_O,c = Σ_p n_p,c(`rx`), the rows `mole[<c>]` of the specification, which the
  compiler writes: every phase of `rx` leaves by the outlet (ADR 0065 D9; DECISION X13-UNITS-ROUTE);
- `rx_p`: P_O = p_spec; `rx_energy`: Q + Ḣ_I = ṁ_O ĥ_O, on the formation datum, so that no row
  holds a heat of reaction;
- `rx_extent[<r>]` (`std.equilibrium_reactor`): ξ_r = Σ_c L_rc (n_O,c - n_I,c), L = (NᵀN)⁻¹Nᵀ in
  exact rationals, N the matrix of ν, whose columns are independent (`reactions_dependent`).

One specification closes Q: `{variable: <U>~Q[duty]}` (0 is adiabatic) or `{derived: T}` on the
outlet. Zero flow: `reactor_dormant`, as `std.conversion_reactor`; the extents are then 0, because
their rows are linear and homogeneous.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from fractions import Fraction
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
from openflowsheet.units_v2.routing import Routing
from openflowsheet.units_v2.types import (
    ContributionV2,
    OpeningView,
    OwnedVariable,
    ReseedValue,
    RowSpecV2,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
    algebraic_row,
)

__all__ = [
    "BUILDERS",
    "EQUILIBRIUM_DESCRIPTOR",
    "GIBBS_DESCRIPTOR",
    "EquilibriumReactor",
    "GibbsReactor",
    "left_inverse",
]

GIBBS: Final = "std.gibbs_reactor"
EQUILIBRIUM: Final = "std.equilibrium_reactor"
ROUTING: Final = {"point": "rx", "vapor": None, "light_to_heavy": ["outlet"], "solids": None}
_MODULES: Final = ["openflowsheet/std/equilibrium_units.py", "openflowsheet/std/reactor_rows.py"]
#: What a method must offer: ln phi, and the entropies of its components' ideal gases.
_REQUIRES: Final = (("conn:mat-v1",), ("vocab:lnphi:1",), ("vocab:s_ig:1",))


def _manifest(basis: str, **members: Any) -> dict[str, Any]:
    return common_manifest(
        ports=PORTS,
        parameters=[P_SPEC],
        state_points=[
            {
                "id": "rx",
                "side": "main",
                "amounts": {"port": "inlet"},
                "spec": [["h", "specific"], ["P", "specific"]],
                "inputs": [{"port": "outlet"}, {"port": "outlet"}],
                "candidates": "method",
                "outputs": ["T", "enthalpy_flow", "h"],
                "formulation": "procedural",
                "basis": basis,
            }
        ],
        zero_flow_forms=[DORMANT],
        reactivation={"outlet": {"kind": "unit_code"}},
        t_seed={"specification": True},
        phase_routing=[ROUTING],
        heat_ports=[heat_port()],
        initialization={
            "strategy": "upstream_propagation",
            "notes": "The equilibrium of the inlets at the specified T or duty.",
        },
        causal_evaluation=False,
        semantic_roles=["reactor"],
        # D16's generated case, on the records with a standard entropy (benchmarks/x13)
        coverage={
            "feed": "vapour",
            "min_components": 2,
            "parameters": {"p_spec": {"value": 1.0, "unit": "1", "of": "feed.P"}},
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
        **members,
    )


GIBBS_MANIFEST: Final = _manifest("elements", rows=ENERGY_ROWS)
EQUILIBRIUM_MANIFEST: Final = _manifest(
    "references",
    reactions={"multiplicity": "many"},
    internal_variables=[
        {"name": "extent", "field": "xi", "quantity_kind": "molar_flow", "index": "reaction"}
    ],
    rows=[
        {**row_entry("rx_extent", "molar_flow", "xi - L (n_out - n_in) = 0"), "index": "reaction"},
        *ENERGY_ROWS,
    ],
)
GIBBS_DESCRIPTOR: Final = descriptor(
    GIBBS, "Standard Gibbs reactor", GIBBS_MANIFEST, _MODULES, factory=__name__, requires=_REQUIRES
)
EQUILIBRIUM_DESCRIPTOR: Final = descriptor(
    EQUILIBRIUM,
    "Standard equilibrium reactor",
    EQUILIBRIUM_MANIFEST,
    _MODULES,
    factory=__name__,
    requires=_REQUIRES,
)


def _weights(names: Sequence[str], row: Sequence[Fraction]) -> dict[str, float]:
    """The non-zero entries of `row` by component."""
    return {c: float(a) for c, a in zip(names, row, strict=True) if a}


def _dot(u: Sequence[Fraction], v: Sequence[Fraction]) -> Fraction:
    return sum((a * b for a, b in zip(u, v, strict=True)), Fraction(0))


def left_inverse(columns: Sequence[Sequence[Fraction]]) -> list[list[Fraction]]:
    """(NᵀN)⁻¹Nᵀ of the matrix N with the given independent columns, exactly."""
    size = len(columns)
    rows = [[_dot(u, v) for v in columns] + list(u) for u in columns]
    for i in range(size):
        at = next((j for j in range(i, size) if rows[j][i]), None)
        if at is None:
            raise ValueError("the reactions are dependent")
        rows[i], rows[at] = rows[at], rows[i]
        rows[i] = [a / rows[i][i] for a in rows[i]]
        for j in (*range(i), *range(i + 1, size)):
            rows[j] = [a - rows[j][i] * b for a, b in zip(rows[j], rows[i], strict=True)]
    return [row[size:] for row in rows]


class GibbsReactor:
    #: The manifest's D8 members (`units_v2.reactivation` reads them).
    reactivation: Final = GIBBS_MANIFEST["reactivation"]
    t_seed: Final = GIBBS_MANIFEST["t_seed"]
    model_id = GIBBS
    version = VERSION
    descriptor_sha256 = descriptor_sha256(GIBBS_DESCRIPTOR)
    self_sha256 = self_sha256(__file__, GIBBS_DESCRIPTOR)
    manifest: Mapping[str, Any] = GIBBS_MANIFEST

    def __init__(self, p_spec: float) -> None:
        self.p_spec = p_spec
        self.routing = Routing.from_manifest(ROUTING)

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        return self._declared(binding, ())

    def _declared(self, binding: UnitBinding, extents: Sequence[str]) -> UnitDeclaration:
        """The declaration with a row and an owned extent per reaction id of `extents`."""
        rows = (*(f"rx_extent[{r}]" for r in extents), "rx_p", "rx_energy")
        found = declaration(self, binding, {**self.manifest, "internal_variables": []}, rows)
        owned = tuple(owned_id(binding.instance, "xi", r) for r in extents)
        return replace(
            found,
            owned_variables=(*owned, *found.owned_variables),
            routing=((self.routing.point, self.routing.ports),),
        )

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        side = ReactorSide(wiring.material)
        *extents, duty = decl.owned_variables
        (p_spec,) = decl.parameters
        return ContributionV2(
            rows=(*self._extent_rows(side, extents), *energy_rows(side, duty, p_spec)),
            owned_variables=(
                *(OwnedVariable(xi, "molar_flow", "extent") for xi in extents),
                OwnedVariable(duty, "heat_rate", "duty"),
            ),
            parameters=((p_spec, self.p_spec),),
            state_points=point_requests(self.manifest),
            forms=(DORMANT_FORM,),
            routing=(self.routing,),
        )

    def _extent_rows(self, side: ReactorSide, extents: Sequence[str]) -> list[RowSpecV2]:
        return []

    def extents(self, change: Mapping[str, float]) -> tuple[float, ...]:
        """ξ of the amounts' change n_O - n_I by component, in the order of the owned extents."""
        return ()

    def reseed(self, decl: UnitDeclaration, port: str, opening: OpeningView) -> ReseedValue:
        return outlet_enthalpy(decl.owned_variables[-1], opening)


class EquilibriumReactor(GibbsReactor):
    model_id = EQUILIBRIUM
    descriptor_sha256 = descriptor_sha256(EQUILIBRIUM_DESCRIPTOR)
    self_sha256 = self_sha256(__file__, EQUILIBRIUM_DESCRIPTOR)
    manifest = EQUILIBRIUM_MANIFEST

    def __init__(self, p_spec: float) -> None:
        super().__init__(p_spec)
        #: Per reaction the row of L by component, the doubles nearest the rationals; `declare`
        #: sets it (the declaration holds no coefficient, as `std.conversion_reactor`'s ν).
        self._inverse: tuple[Mapping[str, float], ...] = ()

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        nu = [{c: Fraction(p, q) for c, p, q in r.stoichiometry} for r in binding.reactions]
        names = list(dict.fromkeys(c for row in nu for c in row))
        columns = [[row.get(c, Fraction(0)) for c in names] for row in nu]
        try:
            inverse = left_inverse(columns)
        except ValueError:  # refused typed where the point is bound (`units_v2.reacting`)
            inverse = [[Fraction(0)] * len(names) for _ in nu]
        self._inverse = tuple(_weights(names, row) for row in inverse)
        return self._declared(binding, [r.id for r in binding.reactions])

    def _extent_rows(self, side: ReactorSide, extents: Sequence[str]) -> list[RowSpecV2]:
        def extent(xi: str, weights: Mapping[str, float]) -> Any:
            def row(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
                found = x[xi]
                for c, weight in weights.items():
                    found = found - weight * (x[side.outlet[c]] - side.amount_in(x, c))
                return found

            return row

        return [
            algebraic_row(
                f"rx_extent[{xi[xi.index('[') + 1 : -1]}]",
                extent(xi, weights),
                "molar_flow",
                dimension("molar_flow"),
            )
            for xi, weights in zip(extents, self._inverse, strict=True)
        ]

    def extents(self, change: Mapping[str, float]) -> tuple[float, ...]:
        return tuple(sum(w * change[c] for c, w in row.items()) for row in self._inverse)


#: D7's factory of the descriptors: model id -> constructor from the instance's parameters (SI).
BUILDERS: Final[Mapping[str, Callable[[Mapping[str, Any]], GibbsReactor]]] = {
    GIBBS: lambda p: GibbsReactor(p["p_spec"]),
    EQUILIBRIUM: lambda p: EquilibriumReactor(p["p_spec"]),
}
