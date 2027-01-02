"""FIT: the three hand-written documents and the records they name (work order FIT).

`solids()`: carbonation of lime, a crystalliser whose CaCO3 leaves as crystals in four size classes,
followed by a hydrocyclone. `polymer()`: a stirred tank that makes polystyrene, with the segment
amount, lambda0 and lambda2. `electrolyte()`: a flash of CO2 in aqueous MEA on the apparent basis.

The molar masses follow from the atomic masses below; every other number is a placeholder. Units
and kinds that no build has are named as their package would name them (`x19.*`, `x20.*`, `x18.*`).
"""

from __future__ import annotations

from collections.abc import Mapping
from math import fsum
from typing import Any

from openflowsheet.units import KIND_SI_UNITS, KINDS

MASS = {"H": 1.008, "C": 12.011, "N": 14.007, "O": 15.999, "Ca": 40.078}  # g/mol
STAMP = {"actor": "FIT", "operation": "create", "timestamp": "2027-01-01T00:00:00Z"}

#: id: (elements per amount, charge, amount basis, anchor phase).
SPECIES: dict[str, tuple[dict[str, int], int, str, str]] = {
    "H2O": ({"H": 2, "O": 1}, 0, "mol", "l"),
    "CO2": ({"C": 1, "O": 2}, 0, "mol", "ig"),
    "N2": ({"N": 2}, 0, "mol", "ig"),
    "CaOH2": ({"Ca": 1, "O": 2, "H": 2}, 0, "mol", "s:portlandite"),
    "CaCO3": ({"Ca": 1, "C": 1, "O": 3}, 0, "mol", "s:calcite"),
    "MEA": ({"C": 2, "H": 7, "N": 1, "O": 1}, 0, "mol", "l"),
    "MEAH": ({"C": 2, "H": 8, "N": 1, "O": 1}, 1, "mol", "aq"),
    "MEACOO": ({"C": 3, "H": 6, "N": 1, "O": 3}, -1, "mol", "aq"),
    "HCO3": ({"C": 1, "H": 1, "O": 3}, -1, "mol", "aq"),
    "STY": ({"C": 8, "H": 8}, 0, "mol", "l"),
    "PS": ({"C": 8, "H": 8}, 0, "segment_mol", "l"),
    "COAL": ({"C": 1}, 0, "kg", "s:coal"),
}


def record(name: str) -> dict[str, Any]:
    """The component record of `name` (`record-v2.schema.json`)."""
    elements, charge, basis, anchor = SPECIES[name]
    found: dict[str, Any] = {
        "record_format": "openflowsheet-record-v2",
        "record_type": "component",
        "type_version": "1.0.0",
        "id": f"fit.{name.lower()}",
        "name": name,
        "sources": {"fit": {"version": "1"}},
        "synthetic": True,
        "amount_basis": basis,
        "charge": charge,
        "elements": elements,
        "elemental_verification": "PENDING",
        "anchor_phase": anchor,
    }
    if basis != "kg":  # Q7.R2: a kg-basis component has no molar mass
        found["molar_mass"] = {
            "value": fsum(MASS[e] * k for e, k in elements.items()) / 1000.0,
            "unit": "kg/mol",
            "kind": "molar_mass" if basis == "mol" else "segment_molar_mass",
            "provenance": {"origin": ["computed"], "derivation": "direct", "source": "fit"},
        }
    return found


def quantity(kind: str, value: float, unit: str, dimension: list[int]) -> dict[str, Any]:
    return {
        "kind": kind,
        "value": value,
        "unit": unit,
        "dimension": dimension,
        "meaning": "FIT",
        "role": "fixed",
    }


def known(kind: str, value: float) -> dict[str, Any]:
    """A quantity of a registered kind."""
    return quantity(kind, value, KIND_SI_UNITS[kind], list(KINDS[kind]))


def substream(name: str, components: list[str], **members: Any) -> dict[str, Any]:
    return {
        "id": name,
        "kind": name if name in ("mixed", "solid") else "nonconventional",
        "components": components,
        "conserved_basis": {"preset": "true"},
        "grids": [],
        "attributes": [],
        **members,
    }


def attribute(kind: str, components: list[str] | None, grid: str | None) -> dict[str, Any]:
    return {"kind": kind, "version": "1.0.0", "components": components, "grid": grid}


def definition(name: str, *substreams: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": name,
        "template": "mat-v1",
        "thermal_coordinate": "h_mass",
        "substreams": list(substreams),
    }


def instance(name: str, model: str, role: str, **members: Any) -> dict[str, Any]:
    return {
        "id": name,
        "model": {"id": model, "version": "1.0.0", "artifact_ref": None},
        "semantic_role": role,
        "parameters": {},
        "policy": {"fidelity": "nominal", "validity": "declared"},
        **members,
    }


def stream(name: str, source: str, target: str, used: str) -> dict[str, Any]:
    (a, p), (b, q) = source.split("."), target.split(".")
    return {
        "id": name,
        "kind": "material",
        "from": {"instance": a, "port": p},
        "to": {"instance": b, "port": q},
        "definition": used,
    }


def fixed(variable: str, kind: str, value: float) -> dict[str, Any]:
    return {
        "id": variable.translate(str.maketrans({"~": ".", "[": ".", "@": ".", "]": None})),
        "target": {"variable": variable},
        "kind": kind,
        "unit": KIND_SI_UNITS[kind],
        "value": value,
        "tolerance": {"absolute": 1e-9},
        "role": "fixed",
        "provenance": "FIT",
    }


def document(
    name: str, components: list[str], shas: Mapping[str, str], method: str, **members: Any
) -> dict[str, Any]:
    definitions = members.pop("definitions")
    return {
        "schema_version": 2,
        "revision_id": f"fit-{name}",
        "parent_revision": None,
        "convention": "ELEMENTAL-ref-v1",
        "component_set": {
            "components": [{"id": c, "record": shas[c]} for c in components],
            "parameter_sets": [],
        },
        "materials": {"thermal_coordinate": "h_mass", "definitions": definitions},
        "reaction_sets": [],
        "property_methods": {"default": method, "overrides": []},
        "sections": {},
        "provenance": STAMP,
        **members,
    }


FEED = {"t_spec": known("temperature", 298.15), "p_spec": known("pressure", 1.0e5)}


def solids(shas: Mapping[str, str]) -> dict[str, Any]:
    liquor = ["H2O", "CO2", "CaOH2", "CaCO3"]
    crystals = substream(
        "solid",
        ["CaCO3"],
        grids=[{"id": "L", "quantity_kind": "length", "edges": [0.0, 2e-6, 5e-6, 1e-5, 5e-5]}],
        attributes=[attribute("psd.amount", ["CaCO3"], "L"), attribute("psd.number", None, "L")],
    )
    grade = {"1": 0.2, "2": 0.6, "3": 0.9, "4": 1.0}
    return document(
        "solids",
        liquor,
        shas,
        "cubic.pr-v1",
        definitions=[
            definition("liquor", substream("mixed", liquor)),
            definition("slurry", substream("mixed", liquor), crystals),
        ],
        reaction_sets=[
            {
                "id": "carbonation",
                "reactions": [
                    {
                        "id": "r1",
                        "stoichiometry": {
                            "CaOH2": [-1, 1],
                            "CO2": [-1, 1],
                            "CaCO3": [1, 1],
                            "H2O": [1, 1],
                        },
                        "scope": ["mixed", "solid"],
                    }
                ],
            }
        ],
        instances=[
            instance("feed", "std.feed", "feed", parameters=FEED),
            instance(
                "cryst",
                "x19.crystallizer",
                "reactor",
                references=["carbonation"],
                parameters={
                    "volume": known("volume", 2.0),
                    "growth_rate": quantity("velocity", 1e-8, "m/s", [1, 0, -1, 0, 0, 0, 0]),
                },
            ),
            instance(
                "cyclone",
                "x19.hydrocyclone",
                "separator",
                parameters={"grade": {k: known("dimensionless", v) for k, v in grade.items()}},
            ),
            instance("fines", "std.sink", "product_sink"),
            instance("cake", "std.sink", "product_sink"),
        ],
        connections=[
            stream("F", "feed.outlet", "cryst.inlet", "liquor"),
            stream("S", "cryst.outlet", "cyclone.inlet", "slurry"),
            stream("O", "cyclone.overflow", "fines.inlet", "slurry"),
            stream("U", "cyclone.underflow", "cake.inlet", "slurry"),
        ],
        specifications=[
            fixed(f"F@mixed~n[{c}]", "molar_flow", v)
            for c, v in {"H2O": 50.0, "CO2": 1.0, "CaOH2": 1.0, "CaCO3": 0.0}.items()
        ],
    )


def polymer(shas: Mapping[str, str]) -> dict[str, Any]:
    chains = [attribute("poly.lambda0", ["PS"], None), attribute("poly.lambda2", ["PS"], None)]
    return document(
        "polymer",
        ["STY", "PS"],
        shas,
        "cubic.pr-v1",
        definitions=[definition("melt", substream("mixed", ["STY", "PS"], attributes=chains))],
        reaction_sets=[
            {
                "id": "chain",
                "reactions": [
                    {
                        "id": "propagation",
                        "stoichiometry": {"STY": [-1, 1], "PS": [1, 1]},
                        "scope": ["mixed"],
                    }
                ],
                "kinetics": {"kind": "x20.free_radical", "version": "1.0.0", "closure": "none"},
            }
        ],
        instances=[
            instance("feed", "std.feed", "feed", parameters=FEED),
            instance(
                "tank",
                "x20.polymer_cstr",
                "reactor",
                references=["chain"],
                parameters={"volume": known("volume", 1.0)},
            ),
            instance("prod", "std.sink", "product_sink"),
        ],
        connections=[
            stream("F", "feed.outlet", "tank.inlet", "melt"),
            stream("P", "tank.outlet", "prod.inlet", "melt"),
        ],
        specifications=[
            fixed("F@mixed~n[STY]", "molar_flow", 10.0),
            fixed("F@mixed~n[PS]", "segment_molar_flow", 0.0),
            fixed("F@mixed~a[poly.lambda0][PS]", "molar_flow", 0.0),
            fixed("F@mixed~a[poly.lambda2][PS]", "molar_flow", 0.0),
        ],
    )


AMINE = ["H2O", "CO2", "N2", "MEA", "MEAH", "MEACOO", "HCO3"]
#: The apparent groups (Q3.R2): every ion belongs to the neutral groups it is made of.
GROUPS = {
    "H2O": {"H2O": 1, "HCO3": 1},
    "CO2": {"CO2": 1, "MEACOO": 1, "HCO3": 1},
    "N2": {"N2": 1},
    "MEA": {"MEA": 1, "MEAH": 1, "MEACOO": 1},
}


def electrolyte(shas: Mapping[str, str]) -> dict[str, Any]:
    basis = {
        "preset": "apparent",
        "species": AMINE,
        "groups": [{"id": g, "content": content} for g, content in GROUPS.items()],
        "fast_reactions": "speciation",
    }
    one, two = [1, 1], [-1, 1]
    return document(
        "electrolyte",
        AMINE,
        shas,
        "cubic.pr-v1",
        definitions=[definition("amine", substream("mixed", AMINE, conserved_basis=basis))],
        reaction_sets=[
            {
                "id": "speciation",
                "reactions": [
                    {
                        "id": "carbamate",
                        "stoichiometry": {
                            "CO2": two,
                            "MEA": [-2, 1],
                            "MEAH": one,
                            "MEACOO": one,
                        },
                        "scope": ["mixed"],
                    },
                    {
                        "id": "bicarbonate",
                        "stoichiometry": {
                            "CO2": two,
                            "MEA": two,
                            "H2O": two,
                            "MEAH": one,
                            "HCO3": one,
                        },
                        "scope": ["mixed"],
                    },
                ],
            }
        ],
        instances=[
            instance("feed", "std.feed", "feed", parameters=FEED),
            instance(
                "drum", "std.flash", "flash", parameters={"pressure_drop": known("pressure", 0.0)}
            ),
            instance("gas", "std.sink", "product_sink"),
            instance("rich", "std.sink", "product_sink"),
        ],
        connections=[
            stream("F", "feed.outlet", "drum.inlet", "amine"),
            stream("V", "drum.vapor", "gas.inlet", "amine"),
            stream("L", "drum.liquid", "rich.inlet", "amine"),
        ],
        specifications=[
            *(
                fixed(f"F@mixed~n[{g}]", "molar_flow", v)
                for g, v in {"H2O": 40.0, "CO2": 2.0, "N2": 1.0, "MEA": 5.0}.items()
            ),
            fixed("drum~Q[duty]", "heat_rate", 0.0),
        ],
    )
