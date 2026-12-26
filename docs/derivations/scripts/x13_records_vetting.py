"""T08.A32's vetting of the X13 component records (X13-spec section 13.5; R-1175).

Normative text: ``docs/derivations/X13-spec.md`` section 13.5. Output:
``benchmarks/x13/records-vetting.json``, the file T08.A32 (iv) reads for
``benchmarks/x13/components.yaml`` (``tests/test_t08_w2_inventory.py``, ``_x13_vetted``).

For each of the nine records it evaluates the fourteen equalities of ``FLAGS``. Each expectation is
one of three things, and never the generator (neither ``x13_records.py`` nor ``x13_kernel.py`` nor
``x13_reference.json`` is read, and nothing of ``openflowsheet`` is imported):

* a closed form of the NASA-7 literals of Cantera 3.2.0's ``nasa_gas.yaml`` (b_k, h, s, the range),
  or of the InChI (the InChIKey, the element counts);
* the vetted record of the same substance in ``benchmarks/m01`` and ``benchmarks/l01`` (molar mass,
  critical constants, identifiers), whose SHA-256 the output names; for CO, which neither holds,
  CoolProp 8.0.0's fluid file (Lemmon and Span 2006), with the InChI and InChIKey of the NIST
  Chemistry WebBook registered here;
* a constant registered in section 13.5 (names, compositions, units, atomic-weight intervals,
  texts).

It also runs one negative control per equality on every record and refuses to emit unless each
control turns exactly its own equality false.

Run from the repository root::

    python docs/derivations/scripts/x13_records_vetting.py --check [--nasa-yaml PATH]
    python docs/derivations/scripts/x13_records_vetting.py --emit --nasa-yaml PATH

``--check`` exits 0 when the whole file is recomputed and equal, 1 when anything differs, and 2
when everything is equal but Cantera's file is not available, so that the literals were taken from
the committed output and not read again. ``--emit`` needs that file.
Dependencies: Python 3.11+, PyYAML, CoolProp 8.0.0.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import math
import re
import string
import sys
from decimal import ROUND_HALF_EVEN, Decimal, localcontext
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[3]
RECORDS = "benchmarks/x13/components.yaml"
M01, L01 = "benchmarks/m01/components.yaml", "benchmarks/l01/components.yaml"
OUT = ROOT / "benchmarks" / "x13" / "records-vetting.json"

#: Cantera 3.2.0's data/nasa_gas.yaml (rights rows L01 RC-03, S10-RC-01).
NASA_SHA256 = "4de6199d65d2d3db782e30573720c723130953707336add59713b02d8667e4db"
COOLPROP = "8.0.0"
R_TEXT, T0_TEXT = "8.31446261815324", "298.15"
#: Registered identities: id -> (name, composition, the files that hold its vetted record).
IDENTITY: dict[str, tuple[str, dict[str, int], tuple[str, ...]]] = {
    "H2": ("hydrogen", {"H": 2}, (M01, L01)),
    "N2": ("nitrogen", {"N": 2}, (M01, L01)),
    "NH3": ("ammonia", {"N": 1, "H": 3}, (M01,)),
    "CO": ("carbon monoxide", {"C": 1, "O": 1}, ()),
    "CO2": ("carbon dioxide", {"C": 1, "O": 2}, (L01,)),
    "H2O": ("water", {"H": 2, "O": 1}, (L01,)),
    "CH4": ("methane", {"C": 1, "H": 4}, (M01, L01)),
    "O2": ("oxygen", {"O": 2}, (L01,)),
    "Ar": ("argon", {"Ar": 1}, (M01, L01)),
}
#: CO's InChI and InChIKey: NIST Chemistry WebBook (read 2026-12-25), equal to PubChem CID 281.
CO_INCHI = {"inchi": "InChI=1S/CO/c1-2", "inchikey": "UGFAIRIUMAVXCW-UHFFFAOYSA-N"}
CO_INCHI_SOURCE = "https://webbook.nist.gov/cgi/cbook.cgi?ID=C630080"
CO_PAPER = "Lemmon and Span, J. Chem. Eng. Data 51 (2006) 785"
#: IUPAC standard atomic weights as intervals, g/mol (https://www.ciaaw.org/atomic-weights.htm,
#: table of 2024, read 2026-12-25).
INTERVALS = {
    "H": ("1.00784", "1.00811"),
    "C": ("12.0096", "12.0116"),
    "N": ("14.00643", "14.00728"),
    "O": ("15.99903", "15.99977"),
    "Ar": ("39.792", "39.963"),
}
CRITICAL = ("critical_temperature", "critical_pressure", "acentric_factor")
B_KEYS = tuple(f"ideal_gas_cp_b{k}" for k in range(5))
FORMATION = ("standard_formation_enthalpy", "standard_entropy")
RANGE = ("ideal_gas_cp_lower_temperature", "ideal_gas_cp_upper_temperature")
#: The twelve registered parameters with (unit, kind).
UNITS = {
    "critical_temperature": ("K", "temperature"),
    "critical_pressure": ("Pa", "pressure"),
    "acentric_factor": ("1", "dimensionless"),
    "standard_formation_enthalpy": ("J/mol", "molar_enthalpy"),
    "standard_entropy": ("J/(mol K)", "molar_entropy"),
    **dict.fromkeys(B_KEYS, ("1", "dimensionless")),
    **dict.fromkeys(RANGE, ("K", "temperature")),
}
QUOTES = (
    "NASA TM-4513 (1993), low range 200-1000 K",
    "retrieved from Cantera 3.2.0 data/nasa_gas.yaml",
)
REDISTRIBUTION = "permitted with conditions: cite NASA TM-4513"
NOTES = (
    "NASA TM-4513 (b_0 to b_4, formation enthalpy, standard entropy): work of the US Government, "
    "public use permitted, cite TM-4513 (docs/s10-rights-check.md S10-RC-01; "
    "docs/l01-rights-check.md RC-03). The critical constants, acentric factor, molar mass and "
    "identifiers are not covered by that row: they are published constants quoted with their "
    "citations, assessed as the same values of benchmarks/m01 and benchmarks/l01 are; "
    "docs/l01-rights-check.md RC-01, RC-02, RC-07 and RC-08 leave their terms unresolved "
    "(X13-spec 13.5)."
)
FLAGS = (
    "name",
    "elemental_composition",
    "identifiers_source",
    "inchikey_of_inchi",
    "parameter_keys_units",
    "critical_constants_source",
    "molar_mass_source",
    "molar_mass_iupac_interval",
    "nasa7_low_range_decimal",
    "nasa7_range_200_1000",
    "nasa7_source_quoted",
    "formation_enthalpy_h298",
    "standard_entropy_s298",
    "rights_statement",
)


def sha256(path: str) -> str:
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


# ------------------------------------------------------------------------------- closed forms


def counts(formula: str) -> dict[str, int]:
    found: dict[str, int] = {}
    for element, n in re.findall(r"([A-Z][a-z]?)(\d*)", formula):
        found[element] = found.get(element, 0) + int(n or 1)
    return found


_AZ = string.ascii_uppercase
#: The InChI software's base-26 tables: 2^14 triplets (none beginning with E, none of TAA to TTV)
#: and the doublets.
_TRIPLETS = [
    t
    for t in (a + b + c for a in _AZ for b in _AZ for c in _AZ)
    if t[0] != "E" and not "TAA" <= t <= "TTV"
]
_DOUBLETS = [a + b for a in _AZ for b in _AZ]


def inchikey(inchi: str) -> str:
    """The standard InChIKey of a standard InChI whose layers are the formula, /c and /h only (every
    record here): SHA-256 of those layers in 14 letters, of the empty rest in 8, `SA`, `N`."""
    head, body = inchi[:9], inchi[9:]
    if head != "InChI=1S/" or any(part[0] not in "ch" for part in body.split("/")[1:]):
        raise SystemExit(f"{inchi}: not a standard InChI of formula, /c and /h layers")

    def letters(text: str, triplets: int, doublet_at: int) -> str:
        bits = int.from_bytes(hashlib.sha256(text.encode("ascii")).digest(), "little")
        parts = [_TRIPLETS[bits >> 14 * j & 0x3FFF] for j in range(triplets)]
        return "".join(parts) + _DOUBLETS[bits >> doublet_at & 0x1FF]

    return f"{letters(body, 4, 56)}-{letters('', 2, 28)}SA-N"


def polynomial(a: list[str]) -> tuple[Decimal, Decimal]:
    """H (J/mol) and S (J/(mol K), 1 bar) of the NASA-7 polynomial at 298.15 K, 50 digits."""
    with localcontext() as ctx:
        ctx.prec = 50
        r, t, c = Decimal(R_TEXT), Decimal(T0_TEXT), [Decimal(x) for x in a]
        h = r * (sum(c[k] * t ** (k + 1) / (k + 1) for k in range(5)) + c[5])
        s = r * (c[0] * t.ln() + sum(c[k] * t**k / k for k in range(1, 5)) + c[6])
        return h, s


def rounded(value: Decimal, places: str) -> float:
    return float(value.quantize(Decimal(places), ROUND_HALF_EVEN))


def at_298(species: dict[str, Any]) -> dict[str, dict[str, str]]:
    """H and S before the rounding, 9 decimals. Refuses when a statement of section 13.5 about them
    is false: the element polynomials give H within 2e-5 J/mol of 0, and no value lies closer to a
    rounding boundary than 5e-4 J/mol (H) and 5e-6 J/(mol K) (S)."""
    out = {}
    for cid, nasa in species.items():
        h, s = polynomial(nasa["low_range_a1_a7"])
        if len(IDENTITY[cid][1]) == 1 and abs(h) > Decimal("2e-5"):
            raise SystemExit(f"refused: H(298.15 K) of the element {cid} is {h}")
        for value, unit, least in ((h, "0.01", "5e-4"), (s, "0.0001", "5e-6")):
            scaled = value / Decimal(unit)
            to_half = abs(abs(scaled - scaled.to_integral_value(ROUND_HALF_EVEN)) - Decimal("0.5"))
            if to_half * Decimal(unit) < Decimal(least):
                raise SystemExit(f"refused: {cid}'s {value} lies at a rounding boundary")
        out[cid] = {"h_J_per_mol": f"{h:.9f}", "s_J_per_mol_K": f"{s:.9f}"}
    return out


# ------------------------------------------------------------------------------------ sources


def components(path: str) -> dict[str, dict[str, Any]]:
    document = yaml.safe_load((ROOT / path).read_text(encoding="utf-8"))
    return {record["id"]: record for record in document["components"]}


def carbon_monoxide() -> dict[str, Any]:
    """CO in the form of a vetted record, from CoolProp's fluid file and the registered InChI."""
    import CoolProp
    from CoolProp.CoolProp import get_fluid_param_string

    if CoolProp.__version__ != COOLPROP:
        raise SystemExit(f"CoolProp {CoolProp.__version__} is not {COOLPROP}")
    fluid = json.loads(get_fluid_param_string("CarbonMonoxide", "JSON"))[0]
    info, eos, critical = fluid["INFO"], fluid["EOS"][0], fluid["STATES"]["critical"]
    if eos["BibTeX_EOS"] != "Lemmon-JCED-2006":
        raise SystemExit(f"CoolProp's CO is {eos['BibTeX_EOS']}")
    if CO_INCHI != {"inchi": info["INCHI_STRING"], "inchikey": info["INCHI_KEY"]}:
        raise SystemExit("CoolProp's InChI or InChIKey of CO is not the registered one")
    values = (critical["T"], critical["p"], eos["acentric"])
    return {
        "identifiers": {"cas": info["CAS"], **CO_INCHI, "formula": "CO"},
        "molecular_weight": {"value": eos["molar_mass"], "provenance": CO_PAPER},
        "parameters": {
            key: {"value": value, "provenance": CO_PAPER}
            for key, value in zip(CRITICAL, values, strict=True)
        },
    }


def sources() -> dict[str, list[dict[str, Any]]]:
    """Per id, the records whose constants and identifiers the X13 record must repeat."""
    held = {path: components(path) for path in (M01, L01)}
    return {
        cid: [held[path][cid] for path in files] or [carbon_monoxide()]
        for cid, (_, _, files) in IDENTITY.items()
    }


def nasa_literals(path: Path) -> dict[str, Any] | str:
    """The nine species of Cantera 3.2.0's file as text, or why not."""
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != NASA_SHA256:
        return f"{path}: SHA-256 {digest} is not the vetted {NASA_SHA256}"
    species = {s["name"]: s for s in yaml.load(raw, Loader=yaml.BaseLoader)["species"]}
    out = {}
    for cid in IDENTITY:
        thermo = species[cid]["thermo"]
        if thermo["model"] != "NASA7":
            return f"{cid}: model {thermo['model']}"
        out[cid] = {
            "composition": {e: int(n) for e, n in species[cid]["composition"].items()},
            "note": thermo.get("note", ""),
            "temperature_ranges_K": thermo["temperature-ranges"],
            "low_range_a1_a7": thermo["data"][0],
        }
    return {
        "source_file": "cantera/data/nasa_gas.yaml (Cantera 3.2.0)",
        "source_sha256": digest,
        "species": out,
    }


# ------------------------------------------------------------------------------------ vetting


def _same(quantity: dict[str, Any], source: dict[str, Any]) -> bool:
    """Every field the source states, equal; the provenance as text the record contains."""
    fields = [f for f in ("value", "unit", "dimension", "kind") if f in source]
    return all(quantity[f] == source[f] for f in fields) and (
        source["provenance"] in quantity["provenance"]
    )


def vet_one(
    record: dict[str, Any], nasa: dict[str, Any], held: list[dict[str, Any]]
) -> dict[str, bool]:
    name, composition, _ = IDENTITY[record["id"]]
    params, ids, mass = record["parameters"], record["identifiers"], record["molecular_weight"]
    if not set(UNITS) <= set(params) or not {"cas", "inchi", "inchikey", "formula"} <= set(ids):
        return dict.fromkeys(FLAGS, False)  # a missing entry fails every equality
    a, ranges = nasa["low_range_a1_a7"], nasa["temperature_ranges_K"]
    h, s = polynomial(a)
    low, high = (
        sum(Decimal(INTERVALS[e][end]) * n for e, n in composition.items()) / 1000 for end in (0, 1)
    )
    parsed = (counts(ids["formula"]), counts(ids["inchi"].split("/")[1]), nasa["composition"])
    return {
        "name": record["name"] == name,
        "elemental_composition": record["elemental_composition"] == composition
        and all(found == composition for found in parsed),
        "identifiers_source": all(ids == source["identifiers"] for source in held),
        "inchikey_of_inchi": ids["inchikey"] == inchikey(ids["inchi"]),
        "parameter_keys_units": set(params) == set(UNITS)
        and all((params[key]["unit"], params[key]["kind"]) == u for key, u in UNITS.items()),
        "critical_constants_source": all(
            _same(params[key], source["parameters"][key]) for source in held for key in CRITICAL
        ),
        "molar_mass_source": all(_same(mass, source["molecular_weight"]) for source in held),
        "molar_mass_iupac_interval": mass["unit"] == "kg/mol"
        and low <= Decimal(repr(mass["value"])) <= high,
        "nasa7_low_range_decimal": all(
            params[key]["value"] == float(Decimal(a[k]) * Decimal(1000) ** k)
            for k, key in enumerate(B_KEYS)
        ),
        "nasa7_range_200_1000": [params[key]["value"] for key in RANGE] == [200.0, 1000.0]
        and Decimal(ranges[0]) == 200
        and Decimal(ranges[1]) >= 1000,
        "nasa7_source_quoted": all(
            quote in params[key]["provenance"] for key in (*B_KEYS, *FORMATION) for quote in QUOTES
        ),
        "formation_enthalpy_h298": params[FORMATION[0]]["value"] == rounded(h, "0.01"),
        "standard_entropy_s298": params[FORMATION[1]]["value"] == rounded(s, "0.0001"),
        "rights_statement": record["rights"]["redistribution"] == REDISTRIBUTION
        and record["rights"]["notes"] == NOTES
        and "NASA TM-4513 (1993) by way of Cantera 3.2.0" in record["rights"]["source"],
    }


# -------------------------------------------------------------------------- negative controls


def _controls() -> list[tuple[str, Any]]:
    """One mutation per equality, of (record, NASA species, source records)."""

    def nudge(quantity: dict[str, Any], by: float = 0.0) -> None:
        value = quantity["value"]
        quantity["value"] = round(value + by, 6) if by else math.nextafter(value, math.inf)

    def composition(r: Any, n: Any, h: Any) -> None:
        r["elemental_composition"] = {**r["elemental_composition"], "H": 9}

    def cas(r: Any, n: Any, h: Any) -> None:
        r["identifiers"]["cas"] = r["identifiers"]["cas"][:-1] + "x"

    def key(r: Any, n: Any, h: Any) -> None:  # a wrong key that the source shares
        wrong = "A" + r["identifiers"]["inchikey"][1:]
        for holder in (r, *h):
            holder["identifiers"]["inchikey"] = wrong

    def interval(r: Any, n: Any, h: Any) -> None:  # one more hydrogen, in the source too
        wrong = r["molecular_weight"]["value"] + 0.00100794
        for holder in (r, *h):
            holder["molecular_weight"]["value"] = wrong

    def quote(r: Any, n: Any, h: Any) -> None:
        entropy = r["parameters"]["standard_entropy"]
        entropy["provenance"] = entropy["provenance"].replace("low range", "high range")

    def extra(r: Any, n: Any, h: Any) -> None:
        r["parameters"]["ideal_gas_cp_b5"] = copy.deepcopy(r["parameters"]["ideal_gas_cp_b4"])

    return [
        ("name", lambda r, n, h: r.update(name=r["name"].upper())),
        ("elemental_composition", composition),
        ("identifiers_source", cas),
        ("inchikey_of_inchi", key),
        ("parameter_keys_units", extra),
        ("critical_constants_source", lambda r, n, h: nudge(r["parameters"]["critical_pressure"])),
        ("molar_mass_source", lambda r, n, h: nudge(r["molecular_weight"])),
        ("molar_mass_iupac_interval", interval),
        ("nasa7_low_range_decimal", lambda r, n, h: nudge(r["parameters"]["ideal_gas_cp_b0"])),
        ("nasa7_range_200_1000", lambda r, n, h: n["temperature_ranges_K"].insert(1, "900.0")),
        ("nasa7_source_quoted", quote),
        (
            "formation_enthalpy_h298",
            lambda r, n, h: nudge(r["parameters"]["standard_formation_enthalpy"], 0.01),
        ),
        (
            "standard_entropy_s298",
            lambda r, n, h: nudge(r["parameters"]["standard_entropy"], 0.0001),
        ),
        ("rights_statement", lambda r, n, h: r["rights"].update(redistribution="permitted")),
    ]


def control_problems(
    records: list[dict[str, Any]], nasa: dict[str, Any], held: dict[str, list[dict[str, Any]]]
) -> list[str]:
    """Empty when every control, on every record, turns exactly its own equality false."""
    controls = _controls()
    problems = []
    if tuple(flag for flag, _ in controls) != FLAGS:
        problems.append("the controls do not cover the equalities one to one")
    for flag, mutate in controls:
        for record in records:
            cid = record["id"]
            given = copy.deepcopy((record, nasa[cid], held[cid]))
            before = {f for f, ok in vet_one(*given).items() if not ok}
            mutate(*given)
            after = {f for f, ok in vet_one(*given).items() if not ok}
            if after != before | {flag} or flag in before:
                problems.append(f"control {flag} on {cid}: false {sorted(after)}")
    return problems


# --------------------------------------------------------------------------------------- main


def document(retrieval: dict[str, Any]) -> dict[str, Any]:
    """The output, from the literals of `retrieval`; refuses when a control does not hold, when the
    ids differ from the registered ones, or when the file states a reference convention."""
    given = yaml.safe_load((ROOT / RECORDS).read_text(encoding="utf-8"))
    records, held = given["components"], sources()
    if "reference_convention" in given:
        raise SystemExit("refused: the file states a reference convention (section 13.5, item 1)")
    if [record["id"] for record in records] != list(IDENTITY):
        raise SystemExit("refused: the ids are not the nine registered ones in their order")
    blocks = {r["id"]: vet_one(r, retrieval["species"][r["id"]], held[r["id"]]) for r in records}
    failures = [f"{cid}.{f}" for cid, block in blocks.items() for f, ok in block.items() if not ok]
    problems = control_problems(records, retrieval["species"], held)
    if problems and not failures:
        raise SystemExit("refused: a control fails\n" + "\n".join(problems[:10]))
    return {
        "schema_version": 1,
        "what": "T08.A32 (iv) for benchmarks/x13/components.yaml: fourteen equalities per record "
        "against closed forms of the NASA-7 literals and of the InChI, the vetted records of "
        "benchmarks/m01 and benchmarks/l01 (CO: CoolProp 8.0.0), and constants registered in "
        "X13-spec section 13.5. Vetting of these bytes; it validates no value against measurement "
        "and decides no rights question and no shipping.",
        "generator": "docs/derivations/scripts/x13_records_vetting.py",
        "specification": "docs/derivations/X13-spec.md section 13.5 (R-1175)",
        "datum": "NASA-7 polynomial at 298.15 K, 1 bar; the file states no reference convention",
        "records_sha256": sha256(RECORDS),
        "inputs_sha256": {path: sha256(path) for path in (M01, L01)},
        "constants": {
            "R_J_per_mol_K": R_TEXT,
            "T0_K": T0_TEXT,
            "iupac_atomic_weights_g_per_mol": {e: list(v) for e, v in INTERVALS.items()},
        },
        "carbon_monoxide": {
            "identifiers": {**CO_INCHI, "source": CO_INCHI_SOURCE, "read": "2026-12-25"},
            "constants": f"CoolProp {COOLPROP}, fluid CarbonMonoxide, EOS Lemmon-JCED-2006",
        },
        "nasa7_retrieval": retrieval,
        "polynomial_at_298_15_K": at_298(retrieval["species"]),
        "retrieval": {cid: {"equal": block} for cid, block in blocks.items()},
        "retrieval_all_equal": not failures,
        "retrieval_failures": failures,
    }


def dump(doc: dict[str, Any]) -> str:
    return json.dumps(doc, indent=1) + "\n"


def nasa_path(given: Path | None) -> Path | None:
    if given is not None:
        return given
    spec = importlib.util.find_spec("cantera")
    if spec is None or spec.origin is None:
        return None
    path = Path(spec.origin).parent / "data" / "nasa_gas.yaml"
    return path if path.is_file() else None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--emit", action="store_true")
    ap.add_argument("--nasa-yaml", type=Path, default=None)
    args = ap.parse_args()
    path = nasa_path(args.nasa_yaml)
    retrieval: dict[str, Any] | str = "Cantera 3.2.0's nasa_gas.yaml is not available"
    if path is not None:
        retrieval = nasa_literals(path)
    if args.emit:
        if isinstance(retrieval, str):
            print(f"UNAVAILABLE: {retrieval}; pass --nasa-yaml")
            return 2
        doc = document(retrieval)
        OUT.write_text(dump(doc), encoding="utf-8", newline="\n")
        print(f"wrote {OUT.name}; all equal {doc['retrieval_all_equal']}; {len(FLAGS)} controls")
        return 0 if doc["retrieval_all_equal"] else 1
    if not OUT.is_file():
        print(f"DIFFERS: {OUT.name} is absent")
        return 1
    committed = OUT.read_text(encoding="utf-8")
    partial = isinstance(retrieval, str)
    literals = json.loads(committed)["nasa7_retrieval"] if partial else retrieval
    if dump(document(literals)) != committed:
        print("DIFFERS: records-vetting.json does not reproduce")
        return 1
    if partial:
        print(f"PARTIAL: records-vetting.json matches; its literals were not re-read ({retrieval})")
        return 2
    print(f"{len(FLAGS)} controls hold on each record; records-vetting.json matches")
    return 0


if __name__ == "__main__":
    sys.exit(main())
