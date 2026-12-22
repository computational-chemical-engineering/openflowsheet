"""`std.conversion_reactor` (W3 registration §2.1 as amended by W3-S1; ADR 0065 Amendment 9-7) on
`h_mass`: one reaction at a given conversion of its key reactant.

Ports `inlet` (material, many: K >= 1 connections, binding order k = 1..K), `outlet` (material)
and `duty` (energy, inlet; unconnected here, so its variable is the unit-owned `Q[duty]`, D4,
positive into the unit). Manifest `reactions: {multiplicity: 1}` (Amendment 9-1): the reaction is
the revision's, the one reaction of the set the instance's `references` names, bound as
`UnitBinding.reactions`; ν_c is the double p / q of its coefficient (absent, and no term, where
ν_c = 0). Parameters `key` (a component parameter, `values_from: reactants`, Amendment 9-2: a
component with ν_key < 0; structural, so a declared structural parameter and no parameter id),
`conversion` X in [0, 1] and `p_spec` (Pa). Owned: the extent ξ = `xi[<reaction id>]`
(`molar_flow`) and Q. No point, no owned T: the outlet's thermal state is a specification
(sheet C3: `{derived: T}` on the outlet, as `std.heater`'s T mode, or `{variable: <U>~Q[duty]}`
for a fixed duty; DECISION W3-S1-2). Inlet sums run over the port's connections in connection
order, from +0.0: n_I,c = Σ_k n_k,c (over the connections that carry c) and ṁ_I ĥ_I = Σ_k ṁ_k ĥ_k.
Rows (C + 3, C the carried amounts):

- `rx_extent`: (−ν_key)·ξ − X·n_I,key;
- `mole[<c>]`: n_O,c − n_I,c − ν_c·ξ (the last term absent where ν_c = 0), one per carried amount
  of the outlet, in its carried order (as `std.heater`);
- `rx_p`: P_O − p_spec;
- `rx_energy`: Q + ṁ_I ĥ_I − ṁ_O ĥ_O (a total-enthalpy balance on the run's convention; its Q is
  a reaction heat only where every reacting component carries a formation datum, Amendment 9-6).

Form `reactor_dormant`: trigger `{port: outlet}`, swap `[rx_energy]`, label of U (ĥ_O = ĥ_1). With
the T specification the compiler's C5 swaps the specification's X-form row instead (reported
`not_applicable(zero_flow)`) and `rx_energy` stays, so Q = 0 at a dormant root; with the duty
specified `rx_energy` leaves and is tested at closure (`zero_flow_conflict(rx_energy)` for a
dormant inlet with Q_spec != 0). Reactivation `unit_code` (`reseed`): (ṁ_I ĥ_I + Q)/ṁ_O in every
mode (the X-form seed Ḣ^TP(n_O, T_spec, P_O)/ṁ_O is not built: `OpeningView.point` evaluates the
unit's own points, not a specification's, DECISION F6-W5b2b-5 for the heater; W3-WO2b-3).
`t_seed` `{specification}`.

ν reaches `contribute` from `declare` (the binding's reactions; the declaration carries no
coefficient): `declare` keeps them on the instance, which the route builds per unit instance
(DECISION W3-WO2b-1).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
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
    heat_port,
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

__all__ = ["BUILDERS", "DESCRIPTOR", "MANIFEST", "ConversionReactor"]

MODEL_ID: Final = "std.conversion_reactor"
#: The component parameter (Amendment 9-2): read from the instance, never a parameter id.
KEY: Final = "key"
MANIFEST: Final = common_manifest(
    ports=[
        {**material_port("inlet", "inlet"), "multiplicity": "many"},
        material_port("outlet", "outlet"),
        {
            "name": "duty",
            "kind": "energy",
            "direction": "inlet",
            "multiplicity": 1,
            "subset_fill": False,
        },
    ],
    reactions={"multiplicity": 1},
    parameters=[
        {
            "name": KEY,
            "quantity_kind": "dimensionless",
            "structural": True,
            "domain": {"integer": False, "values_from": "reactants"},
            "manipulable": False,
        },
        {
            "name": "conversion",
            "quantity_kind": "dimensionless",
            "structural": False,
            "domain": {"min": 0, "max": 1, "integer": False},
            "manipulable": False,
        },
        {
            "name": "p_spec",
            "quantity_kind": "pressure",
            "structural": False,
            "domain": {"min": 0, "integer": False},
            "manipulable": False,
        },
    ],
    internal_variables=[
        {"name": "extent", "field": "xi", "quantity_kind": "molar_flow", "index": "reaction"}
    ],
    rows=[
        row_entry("rx_extent", "molar_flow", "-nu_key xi - X n_in[key] = 0"),
        row_entry("mole", "molar_flow", "n_out - n_in - nu xi = 0", "carried"),
        row_entry("rx_p", "pressure", "P_out - p_spec = 0"),
        row_entry("rx_energy", "heat_rate", "Q + mdot_in h_in - mdot_out h_out = 0"),
    ],
    zero_flow_forms=[
        {
            "id": "reactor_dormant",
            "trigger": {"port": "outlet"},
            "swap": ["rx_energy"],
            "labels": [{"row": "h_label", "field": "h", "label": "first_inlet"}],
        }
    ],
    reactivation={"outlet": {"kind": "unit_code"}},
    heat_ports=[heat_port()],
    t_seed={"specification": True},
    initialization={"strategy": "upstream_propagation", "notes": "The outlet from the inlets."},
    causal_evaluation=False,
    semantic_roles=["reactor"],
    # D16's generated case (scripts/coverage_matrix.py; X10G registration §5.1, §5.3; ADR 0065
    # Amendment 9-8: the reaction and `key` from the method's bases sub-entry)
    coverage={
        "feed": "vapour",
        "min_components": 2,
        "parameters": {
            KEY: {"from": "bases"},
            "conversion": {"value": 0.05, "unit": "1"},
            "p_spec": {"value": 1.0, "unit": "1", "of": "feed.P"},  # r x P_feed (X08-R11b)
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
                "provenance": "ADR 0065 D16 coverage case (W3-WO2b; Amendment 9 A9-Q5)",
            }
        ],
    },
)
#: The declaration's manifest: `key` is a structural parameter (`structural_parameters`), not a
#: parameter id; the extent's id is indexed by the reaction (D4: `xi[<reaction id>]`).
_DECLARED: Final = {
    **MANIFEST,
    "parameters": [p for p in MANIFEST["parameters"] if p["name"] != KEY],
    "internal_variables": [],
}

#: The unit's `unit_model` descriptor, registered in the built-in table `std.json`.
DESCRIPTOR: Final = descriptor(
    MODEL_ID,
    "Standard conversion reactor",
    MANIFEST,
    ["openflowsheet/std/conversion_reactor.py"],
    factory=__name__,
)


def _components(connection: Any) -> tuple[str, ...]:
    """The carried components of `connection` (a `material.layout.ConnectionLayout`, read by its
    members: the repo-layers rule keeps the import out of `std.*` units) in its carried order: the
    binding's carried index of a one-substream connection, as `BoundConnection.carried` renders
    it."""
    (substream,) = connection.substreams
    return tuple(
        "][".join(str(part) for part in connection.slots[i].index) for i in substream.carried
    )


class ConversionReactor:
    #: The manifest's D8 members (`units_v2.reactivation` reads them).
    reactivation: Final = MANIFEST["reactivation"]
    t_seed: Final = MANIFEST["t_seed"]
    model_id = MODEL_ID
    version = VERSION
    descriptor_sha256 = descriptor_sha256(DESCRIPTOR)
    self_sha256 = self_sha256(__file__, DESCRIPTOR)

    def __init__(self, key: str, conversion: float, p_spec: float) -> None:
        if not isinstance(key, str):
            raise ValueError(f"{MODEL_ID}: key {key!r} is not a component")
        self.key = key
        self.conversion = conversion
        self.p_spec = p_spec
        #: ν by component of the one reaction (the doubles p / q), set by `declare`.
        self._nu: Mapping[str, float] | None = None

    def _moles(self, binding: UnitBinding) -> tuple[str, ...]:
        """The mole rows' ids, `mole[<c>]` per carried amount of the outlet's first connection,
        in its carried order (F5-WO2b Q5 (a); ruling 6)."""
        return tuple(f"mole[{c}]" for c in binding.ports["outlet"][0].carried)

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        (reaction,) = binding.reactions  # multiplicity 1; `references_invalid(count)` otherwise
        self._nu = {c: p / q for c, p, q in reaction.stoichiometry}
        rows = ("rx_extent", *self._moles(binding), "rx_p", "rx_energy")
        found = declaration(self, binding, _DECLARED, rows)
        return replace(
            found,
            structural_parameters={KEY: self.key},
            owned_variables=(
                owned_id(binding.instance, "xi", reaction.id),
                *found.owned_variables,
            ),
        )

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        if self._nu is None:
            raise ValueError(f"{decl.instance}: contribute before declare (ν unbound)")
        nu, key = self._nu, self.key
        inlets, (outlet,) = wiring.material["inlet"], wiring.material["outlet"]
        intos = [stream(c) for c in inlets]
        out = stream(outlet)
        feeds = _inlet_amounts(inlets)
        xi, duty = decl.owned_variables
        conversion, p_spec = decl.parameters
        minus_nu_key = -nu[key]

        def n_in(x: Mapping[str, Any], c: str) -> Any:
            total: Any = 0.0
            for amount in feeds.get(c, ()):
                total = total + x[amount]
            return total

        def rx_extent(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            return minus_nu_key * x[xi] - p[conversion] * n_in(x, key)

        def mole(k: int, c: str) -> Any:
            coefficient = nu.get(c)

            def row(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
                found = x[out.amounts[k]] - n_in(x, c)
                return found if coefficient is None else found - coefficient * x[xi]

            return row

        def rx_p(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            return x[out.pressure] - p[p_spec]

        def rx_energy(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            return x[duty] + _enthalpy_in(intos, x) - out.mass_flow(x) * x[out.h]

        molar = dimension("molar_flow")
        names = tuple(row for row in decl.rows if row.startswith("mole["))
        rows = [algebraic_row("rx_extent", rx_extent, "molar_flow", molar)]
        rows.extend(
            algebraic_row(name, mole(k, name[len("mole[") : -1]), "molar_flow", molar)
            for k, name in enumerate(names)
        )
        rows.append(algebraic_row("rx_p", rx_p, "pressure", dimension("pressure")))
        rows.append(algebraic_row("rx_energy", rx_energy, "heat_rate", dimension("heat_rate")))
        return ContributionV2(
            rows=tuple(rows),
            owned_variables=(
                OwnedVariable(xi, "molar_flow", "extent"),
                OwnedVariable(duty, "heat_rate", "duty"),
            ),
            parameters=((conversion, self.conversion), (p_spec, self.p_spec)),
            forms=(
                ZeroFlowFormInstance(
                    "reactor_dormant",
                    ("port", "outlet"),
                    ("rx_energy",),
                    (("h_label", "h", "first_inlet"),),
                ),
            ),
        )

    def reseed(self, decl: UnitDeclaration, port: str, opening: OpeningView) -> ReseedValue:
        """D8 `unit_code` (registration §2.1): ĥ_O = (ṁ_I ĥ_I + Q)/ṁ_O at the opening, in every
        mode (DECISION W3-WO2b-3). A quotient only of a flowing ṁ (sheet C6): at a dormant
        outlet the seed is the form's label, ĥ_1 (as DECISION F6-W5b2-7)."""
        intos = [stream(c) for c in opening.material["inlet"]]
        (outlet,) = opening.material["outlet"]
        out = stream(outlet)
        values = opening.values
        if port_dormant(tuple(values[a] for a in out.amounts)):
            return ReseedValue(values[intos[0].h])
        duty = decl.owned_variables[1]
        return ReseedValue((_enthalpy_in(intos, values) + values[duty]) / out.mass_flow(values))


def _inlet_amounts(inlets: Sequence[Any]) -> dict[str, tuple[str, ...]]:
    """Component -> its amount variable on each inlet connection that carries it, in connection
    order."""
    found: dict[str, list[str]] = {}
    for connection in inlets:
        for c, amount in zip(_components(connection), stream(connection).amounts, strict=True):
            found.setdefault(c, []).append(amount)
    return {c: tuple(amounts) for c, amounts in found.items()}


def _enthalpy_in(intos: Sequence[Stream], x: Mapping[str, Any]) -> Any:
    """ṁ_I ĥ_I = Σ_k ṁ_k ĥ_k over the inlet connections in connection order, from +0.0."""
    total: Any = 0.0
    for into in intos:
        total = total + into.mass_flow(x) * x[into.h]
    return total


#: D7's factory of the descriptor (`implementation.factory`, key the model id): model id ->
#: constructor from the instance's parameters (`key` a component string, Amendment 9-2; the rest
#: in SI; LINE07 SL-18-R §5.1; DECISION F8-SL18c-1).
BUILDERS: Final[Mapping[str, Callable[[Mapping[str, Any]], ConversionReactor]]] = {
    MODEL_ID: lambda p: ConversionReactor(p[KEY], p["conversion"], p["p_spec"]),
}
