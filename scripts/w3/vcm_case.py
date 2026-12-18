"""W3-WO6 step 1: the Seider VCM case (`docs/derivations/W3-seider-vcm-registration.md` §2, §8).

    PYTHONPATH=src:. python scripts/w3/vcm_case.py --write | --check

`case_revision()` is §2's flowsheet as a v2 revision on the five W3 records
(`benchmarks/w3/components.yaml`, imported under profile `w3`) with `cubic.pr-v1`: connections
`S1` to `S16` in stream order (so R-100's inlets are 1 then 2 and the mixer's 3 then 16, F3), the
outlet states as specifications (`{derived: T}` on 3, 6, 7, 8, 9, 16; `{derived: vapor_fraction}`
1 on 11 and 14, 0 on 12 and 15), and the declared tear at stream 16 (W3-cycle-start §4.5) with §8's
seed: pure EDC at n_F = 201.59660888888889 mol/s, 363.15 K, 4.8 atm. The book's values are never a
seed; the only amounts given are the two feeds'. `case_change_set()` is one `set` per top-level
member (X08's `changeset.json` form). `--write` writes `benchmarks/w3/revision.json` and
`changeset.json`; `--check` compares them and the record SHAs against the import of
`components.yaml`. One summary line.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parents[2]
W3: Final = ROOT / "benchmarks" / "w3"
REVISION_ID: Final = "w3-seider-vcm-r1"
PROVENANCE: Final = {"actor": "W3-WO6", "operation": "create", "timestamp": "2026-12-18T00:00:00Z"}
IDS: Final = ("C2H4", "Cl2", "EDC", "VC", "HCl")
#: The five records of profile `w3` (`records/legacy_index.json`), in Table 2.7's order.
RECORDS: Final = {
    "C2H4": "e0deaeb69b2227639dd4718aaa46f6cd26246323d6310735680386df4c197353",
    "Cl2": "a1cd2c3ec28e4880e7d056751a99e99f8979fe7bc6cf858b1d785588096e993e",
    "EDC": "55dbd8e0343bbc76c255ec0181d3c59fc53e4790ce9055ae51438a0ce0464acc",
    "VC": "609b5cfe65f773cb429ee6d81f0ac8df028e3127d1d30a6ec70e0f7b398116b0",
    "HCl": "fb2c3a0ef7910631371aa531a1ff864fef100ee1cdcb8a0dc38c68ceac97a12a",
}
DEFINITION: Final = "vcm"
SUBSTREAM: Final = "mixed"
#: §2's exact conversions: 1 atm, 0 C, and n_F = 1600 lbmol/h.
ATM: Final = 101325.0
ZERO_C: Final = 273.15
N_F: Final = 201.59660888888889
DIMENSIONS: Final = {
    "temperature": [0, 0, 0, 1, 0, 0, 0],
    "pressure": [-1, 1, -2, 0, 0, 0, 0],
    "molar_flow": [0, 0, -1, 0, 1, 0, 0],
    "dimensionless": [0] * 7,
}
#: (stream, from (instance, port), to (instance, port)), stream order 1 to 16 (registration §2).
CONNECTIONS: Final = (
    (1, ("feed-1", "outlet"), ("R-100", "inlet")),
    (2, ("feed-2", "outlet"), ("R-100", "inlet")),
    (3, ("R-100", "outlet"), ("mixer", "inlet")),
    (4, ("mixer", "outlet"), ("P-100", "inlet")),
    (5, ("P-100", "outlet"), ("E-101", "inlet")),
    (6, ("E-101", "outlet"), ("F-100", "inlet")),
    (7, ("F-100", "outlet"), ("V-100", "inlet")),
    (8, ("V-100", "outlet"), ("E-103", "inlet")),
    (9, ("E-103", "outlet"), ("valve-10", "inlet")),
    (10, ("valve-10", "outlet"), ("T-100", "inlet")),
    (11, ("T-100", "top"), ("product-11", "inlet")),
    (12, ("T-100", "bottom"), ("valve-13", "inlet")),
    (13, ("valve-13", "outlet"), ("T-101", "inlet")),
    (14, ("T-101", "top"), ("product-14", "inlet")),
    (15, ("T-101", "bottom"), ("E-108", "inlet")),
    (16, ("E-108", "outlet"), ("mixer", "inlet")),
)
#: The outlet T specifications (stream: T_out in C, the unit).
T_OUT: Final = {3: (90.0, "R-100"), 6: (242.0, "E-101"), 7: (500.0, "F-100"),
                8: (170.0, "V-100"), 9: (6.0, "E-103"), 16: (90.0, "E-108")}  # fmt: skip
#: The β specifications (stream: vapour fraction, the unit): dew tops, bubble bottoms.
BETA: Final = {11: (1.0, "T-100"), 12: (0.0, "T-100"), 14: (1.0, "T-101"), 15: (0.0, "T-101")}
#: The components each tower sends to its top (ξ_c = 1; the rest 0).
TOPS: Final = {"T-100": ("HCl", "C2H4", "Cl2"), "T-101": ("VC", "HCl", "C2H4", "Cl2")}
REACTIONS: Final = {
    "R-100": ("chlorination", {"C2H4": [-1, 1], "Cl2": [-1, 1], "EDC": [1, 1]}),
    "F-100": ("pyrolysis", {"EDC": [-1, 1], "VC": [1, 1], "HCl": [1, 1]}),
}


def _quantity(kind: str, unit: str, value: float, meaning: str, role: str = "fixed") -> dict:
    return {
        "kind": kind,
        "unit": unit,
        "value": value,
        "dimension": list(DIMENSIONS[kind]),
        "meaning": meaning,
        "role": role,
    }


def _pressure(atm: float, meaning: str) -> dict[str, Any]:
    return _quantity("pressure", "Pa", atm * ATM, f"{meaning} ({atm:g} atm, W3.1a §2)")


def _instance(ident: str, model: str, role: str, parameters: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": ident,
        "model": {"id": model, "version": "1.0.0", "artifact_ref": None},
        "semantic_role": role,
        "parameters": parameters,
        "policy": {"fidelity": "nominal", "validity": "declared"},
    }


def _feed(ident: str) -> dict[str, Any]:
    return _instance(ident, "std.feed", "feed", {
        "t_spec": _quantity("temperature", "K", 25.0 + ZERO_C, "feed T (25 C, W3.1a §2)"),
        "p_spec": _pressure(1.5, "feed P"),
    })  # fmt: skip


def _reactor(ident: str, key: str, conversion: float, atm: float) -> dict[str, Any]:
    reactor = _instance(ident, "std.conversion_reactor", "reactor", {
        "key": key,
        "conversion": _quantity("dimensionless", "1", conversion, f"{ident} conversion of {key}"),
        "p_spec": _pressure(atm, f"{ident} outlet P"),
    })  # fmt: skip
    reactor["references"] = [REACTIONS[ident][0]]
    return reactor


def _heater(ident: str) -> dict[str, Any]:
    drop = _quantity("pressure", "Pa", 0.0, f"{ident} ΔP = 0 (W3.1a §2)")
    return _instance(ident, "std.heater", "heater", {"pressure_drop": drop})


def _separator(ident: str, atm: float) -> dict[str, Any]:
    split = {
        c: _quantity("dimensionless", "1", 1.0 if c in TOPS[ident] else 0.0, f"split_top[{c}]")
        for c in IDS
    }
    return _instance(ident, "std.component_separator", "separator", {
        "split_top": split,
        "p_top": _pressure(atm, f"{ident} top P"),
        "p_bottom": _pressure(atm, f"{ident} bottom P"),
    })  # fmt: skip


def instances() -> list[dict[str, Any]]:
    """§2's units in PFD order."""
    pump = {
        "p_spec": _pressure(26.0, "P-100 outlet P"),
        "eta": _quantity("dimensionless", "1", 1.0, "η = 1 (W3.1a §12 Q1)"),
        "work_model": "isentropic",
    }
    return [
        _feed("feed-1"),
        _feed("feed-2"),
        _reactor("R-100", "C2H4", 1.0, 1.5),
        _instance("mixer", "std.mixer", "mixer", {}),
        _instance("P-100", "std.pump", "pump", pump),
        _heater("E-101"),
        _reactor("F-100", "EDC", 0.6, 26.0),
        _heater("V-100"),
        _heater("E-103"),
        _instance("valve-10", "std.valve", "valve", {"p_spec": _pressure(12.0, "valve 9-10 P")}),
        _separator("T-100", 12.0),
        _instance("valve-13", "std.valve", "valve", {"p_spec": _pressure(4.8, "valve 12-13 P")}),
        _separator("T-101", 4.8),
        _heater("E-108"),
        _instance("product-11", "std.sink", "product_sink", {}),
        _instance("product-14", "std.sink", "product_sink", {}),
    ]


def tear_hint() -> dict[str, Any]:
    """W3-cycle-start §4.5 at stream 16: §8's seed (the other four amounts omitted, +0.0)."""
    meaning = "W3.1a §8 tear seed at stream 16: pure EDC at n_F, 90 C, 4.8 atm, liquid"
    return {
        f"S16@{SUBSTREAM}~n[EDC]": _quantity("molar_flow", "mol/s", N_F, meaning, "free"),
        "S16~T": _quantity("temperature", "K", 90.0 + ZERO_C, meaning, "free"),
        "S16~P": _quantity("pressure", "Pa", 4.8 * ATM, meaning, "free"),
    }


def connections() -> list[dict[str, Any]]:
    found = []
    for stream, source, target in CONNECTIONS:
        connection = {
            "id": f"S{stream}",
            "kind": "material",
            "from": {"instance": source[0], "port": source[1]},
            "to": {"instance": target[0], "port": target[1]},
            "definition": DEFINITION,
        }
        if stream == 16:
            connection["initialization_hint"] = tear_hint()
        found.append(connection)
    return found


def _spec(ident: str, target: dict[str, Any], kind: str, unit: str, value: float) -> dict:
    return {
        "id": ident,
        "target": target,
        "kind": kind,
        "unit": unit,
        "value": value,
        "tolerance": {"absolute": 1e-09},
        "role": "fixed",
        "provenance": "W3.1a §2 (W3-WO6)",
    }


def specifications() -> list[dict[str, Any]]:
    """The two feeds' amounts (n_F of C2H4 on 1, of Cl2 on 2, every other amount 0), then the
    outlet states in stream order."""
    found = [
        _spec(f"n_{s}_{c}", {"variable": f"S{s}@{SUBSTREAM}~n[{c}]"}, "molar_flow", "mol/s",
              N_F if c == fed else 0.0)
        for s, fed in ((1, "C2H4"), (2, "Cl2"))
        for c in IDS
    ]  # fmt: skip
    for stream in sorted({*T_OUT, *BETA}):
        target = {"version": "1.0.0", "stream": f"S{stream}"}
        if stream in T_OUT:
            celsius, _ = T_OUT[stream]
            target = {"derived": "T", **target}
            found.append(_spec(f"T_{stream}", target, "temperature", "K", celsius + ZERO_C))
        else:
            beta, _ = BETA[stream]
            target = {"derived": "vapor_fraction", **target}
            found.append(_spec(f"beta_{stream}", target, "dimensionless", "1", beta))
    return found


def case_revision() -> dict[str, Any]:
    """§2's case (module docstring)."""
    return {
        "schema_version": 2,
        "revision_id": REVISION_ID,
        "parent_revision": None,
        "convention": "ELEMENTAL-ref-v1",
        "component_set": {
            "components": [{"id": c, "record": RECORDS[c]} for c in IDS],
            "parameter_sets": [],
        },
        "materials": {
            "thermal_coordinate": "h_mass",
            "definitions": [
                {
                    "id": DEFINITION,
                    "template": "mat-v1",
                    "thermal_coordinate": "h_mass",
                    "substreams": [
                        {
                            "id": SUBSTREAM,
                            "kind": "mixed",
                            "components": list(IDS),
                            "conserved_basis": {"preset": "true"},
                            "grids": [],
                            "attributes": [],
                        }
                    ],
                }
            ],
        },
        "reaction_sets": [
            {"id": name, "reactions": [{"id": name, "stoichiometry": nu, "scope": [SUBSTREAM]}]}
            for name, nu in REACTIONS.values()
        ],
        "property_methods": {"default": "cubic.pr-v1", "overrides": []},
        "instances": instances(),
        "connections": connections(),
        "specifications": specifications(),
        "sections": {},
        "provenance": dict(PROVENANCE),
    }


def case_change_set() -> dict[str, Any]:
    """One `set` per top-level member of `case_revision()` (X08's `changeset.json` form)."""
    document = case_revision()
    return {
        "edits": [
            {"operation": "set", "path": [key], "value": value}
            for key, value in document.items()
            if key not in ("revision_id", "parent_revision")
        ],
        "expected_revision": None,
        "idempotency_key": f"{REVISION_ID}-changeset-1",
        "new_revision_id": REVISION_ID,
    }


def _imported_records() -> dict[str, str]:
    """`components.yaml` imported under profile `w3`: {component id: record SHA}."""
    from openflowsheet.records.importers import legacy

    imported = legacy.import_file(legacy.profile_named("w3"), (W3 / "components.yaml").read_bytes())
    return {o.record["id"]: o.record_sha256 for o in imported.records}


def _text(document: Any) -> str:
    return json.dumps(document, indent=2, ensure_ascii=False) + "\n"


def main(argv: list[str]) -> int:
    files = {W3 / "revision.json": case_revision(), W3 / "changeset.json": case_change_set()}
    if argv == ["--write"]:
        for path, document in files.items():
            path.write_text(_text(document), encoding="utf-8")
        print(f"SUMMARY vcm_case WROTE {', '.join(p.name for p in files)}")
        return 0
    if argv != ["--check"]:
        print(__doc__)
        return 2
    problems = [p.name for p, d in files.items() if not p.exists() or p.read_text() != _text(d)]
    if _imported_records() != RECORDS:
        problems.append(f"records {_imported_records()}")
    print(f"SUMMARY vcm_case {'FAIL ' + ', '.join(problems) if problems else 'PASS'}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
