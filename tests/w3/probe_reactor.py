"""A test-only reacting v2 unit (ADR 0065 Amendment 9 row 1, W3-WO2a): `x.probe_reactor`.

`std.valve`'s manifest with Amendment 9's three forms added: `reactions: {multiplicity: 1}`, an
owned extent `xi` indexed by `reaction`, a component parameter `key` (`domain.values_from:
reactants`) and a carried-indexed parameter `split` (`index: carried`). Rows: `mole[<c>]` (n_out -
n_in - Σ_r ν_c,r ξ_r, ν the binding's `reactions`), `extent[<r>]` (ν_key ξ + split[key]
n_in[key]: the fraction `split[key]` of the key's inlet amount reacts; without `key`, the first
reactant), `vlv_p` (P_out - p_spec) and `vlv_h` (h_out - h_in). Its start copies the inlet
(`std.valve`'s D8 `copy_inlet`, which the descriptor keeps; W3-WO2c's run). Its parameter ids are
`<U>~p[p_spec]`, then `<U>~p[split][<c>]` in the binding's carried order; `key` is read from the
instance, never a parameter id. Served to the route by an extension package whose import
root is this directory (`package`), so the registry imports `probe_reactor.BUILDERS`.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Final

from openflowsheet.std import descriptor_sha256, dimension, owned_id, self_sha256, stream
from openflowsheet.std.valve import DESCRIPTOR as VALVE
from openflowsheet.units_v2.types import (
    ContributionV2,
    OwnedVariable,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
    algebraic_row,
)

MODEL_ID: Final = "x.probe_reactor"
HERE: Final = Path(__file__).resolve().parent


def _descriptor() -> dict[str, Any]:
    document = copy.deepcopy(dict(VALVE))
    document.update(
        id=MODEL_ID,
        implementation={
            "modules": ["probe_reactor.py"],
            "factory": {"module": "probe_reactor", "attribute": "BUILDERS", "key": MODEL_ID},
        },
    )
    payload = document["payload"]
    payload["reactions"] = {"multiplicity": 1}
    payload["semantic_roles"] = ["reactor"]
    payload["internal_variables"] = [
        {"name": "extent", "field": "xi", "quantity_kind": "molar_flow", "index": "reaction"}
    ]
    payload["parameters"] = [
        *payload["parameters"],
        {
            "name": "key",
            "quantity_kind": "dimensionless",
            "structural": True,
            "domain": {"integer": False, "values_from": "reactants"},
            "manipulable": False,
        },
        {
            "name": "split",
            "quantity_kind": "dimensionless",
            "structural": False,
            "domain": {"min": 0, "max": 1, "integer": False},
            "manipulable": False,
            "index": "carried",
        },
    ]
    payload["rows"] = [
        *payload["rows"][:1],
        {
            "id": "extent",
            "accumulation": {"kind": "algebraic"},
            "quantity_kind": "molar_flow",
            "dimension": [0, 0, -1, 0, 1, 0, 0],
            "statement": "nu_key xi + split[key] n_in[key] = 0",
            "index": "reaction",
        },
        *payload["rows"][1:],
    ]
    payload["coverage"]["parameters"] = {}
    return document


DESCRIPTOR: Final = _descriptor()


class ProbeReactor:
    model_id = MODEL_ID
    version = "1.0.0"
    descriptor_sha256 = descriptor_sha256(DESCRIPTOR)
    self_sha256 = self_sha256(__file__, DESCRIPTOR)

    def __init__(self, parameters: Mapping[str, Any]) -> None:
        self.key: str | None = parameters.get("key")
        self.split: Mapping[str, float] = parameters["split"]
        self.p_spec: float = parameters["p_spec"]

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        carried = binding.ports["inlet"][0].carried
        instance = binding.instance
        # a test probe keeps ν for `contribute`, which reads the declaration only
        self.nu = tuple({c: p / q for c, p, q in r.stoichiometry} for r in binding.reactions)
        ports = tuple(
            (port, tuple(c.connection for c in found), found[0].definition_sha256)
            for port, found in sorted(binding.ports.items())
        )
        return UnitDeclaration(
            instance=instance,
            model=(self.model_id, self.version, self.descriptor_sha256, self.self_sha256),
            mode=binding.mode,
            ports=ports,
            sides=tuple(sorted(binding.method_sets.items())),
            structural_parameters={},
            state_points=(),
            control_volumes=(),
            rows=(
                *(f"mole[{c}]" for c in carried),
                *(f"extent[{r.id}]" for r in binding.reactions),
                "vlv_p",
                "vlv_h",
            ),
            owned_variables=tuple(owned_id(instance, "xi", r.id) for r in binding.reactions),
            parameters=(
                owned_id(instance, "p", "p_spec"),
                *(f"{instance}~p[split][{c}]" for c in carried),
            ),
            forms=(),
            routing=(),
        )

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        (inlet,), (outlet,) = wiring.material["inlet"], wiring.material["outlet"]
        into, out = stream(inlet), stream(outlet)
        carried = [row[len("mole[") : -1] for row in decl.rows if row.startswith("mole[")]
        extents = decl.owned_variables
        nu = self.nu
        key = self.key or next(c for c in carried if nu[0].get(c, 0.0) < 0)
        k = carried.index(key)
        p_spec, splits = decl.parameters[0], decl.parameters[1:]

        def mole(i: int) -> Any:
            c = carried[i]

            def row(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
                total = x[out.amounts[i]] - x[into.amounts[i]]
                for xi, coefficients in zip(extents, nu, strict=True):
                    total = total - coefficients.get(c, 0.0) * x[xi]
                return total

            return row

        def extent(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            return nu[0][key] * x[extents[0]] + p[splits[k]] * x[into.amounts[k]]

        def pressure(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            return x[out.pressure] - p[p_spec]

        def enthalpy(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            return x[out.h] - x[into.h]

        molar = dimension("molar_flow")
        rows = [
            algebraic_row(f"mole[{c}]", mole(i), "molar_flow", molar) for i, c in enumerate(carried)
        ]
        rows.append(algebraic_row(decl.rows[len(carried)], extent, "molar_flow", molar))
        rows.append(algebraic_row("vlv_p", pressure, "pressure", dimension("pressure")))
        rows.append(
            algebraic_row("vlv_h", enthalpy, "specific_enthalpy", dimension("specific_enthalpy"))
        )
        return ContributionV2(
            rows=tuple(rows),
            owned_variables=tuple(OwnedVariable(xi, "molar_flow", "extent") for xi in extents),
            parameters=(
                (p_spec, self.p_spec),
                *((pid, self.split[c]) for pid, c in zip(splits, carried, strict=True)),
            ),
        )

    #: The manifest's D8 members (the route's start reads them; W3-WO2c).
    reactivation: Final = DESCRIPTOR["payload"]["reactivation"]
    #: ν by component per reaction (the doubles p / q), set by `declare` from the binding.
    nu: tuple[Mapping[str, float], ...] = ()


def _build(parameters: Mapping[str, Any]) -> ProbeReactor:
    return ProbeReactor(parameters)


BUILDERS: Final = {MODEL_ID: _build, f"{MODEL_ID}_many": _build}
