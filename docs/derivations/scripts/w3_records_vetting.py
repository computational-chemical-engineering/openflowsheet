"""T08.A32's vetting of the W3 real records (W3 row-5 panel section 7 (a); R5.A18).

Normative text: ``docs/derivations/W3-row5-panel.md`` section 7 (a) items 3 and 4. Output:
``benchmarks/w3/records-vetting.json``, the file T08.A32 (iv) reads for ``benchmarks/w3/components.yaml``
(``tests/test_t08_w2_inventory.py``, ``_w3_vetted``).

For each of the five records (C2H4, Cl2, EDC, VC, HCl) it evaluates twelve equalities, against CoolProp
8.0.0 unless stated otherwise (never ``openflowsheet``):

* ``molar_mass_coolprop``: M equals ``PropsSI("M", fluid)`` (float equality);
* ``critical_temperature``, ``critical_pressure``, ``acentric_factor``: equal the rounding (0.001 K,
  100 Pa, 4 decimals) of the values ``w3_vcm_reference.derive_data`` computes from the reference
  equation of state (its ``REG``, W3.1a section 3);
* ``ideal_gas_cp_b0_b4``: b_0..b_4 equal ``REG_CP`` (``derive_data`` refuses unless each is the
  rounding, to 6 decimals, of its own least-squares fit); ``ideal_gas_cp_range``: 240 and 800 K;
* ``cas``, ``inchi``: equal the fluid JSON's ``CAS`` and ``INCHI_STRING``;
* ``inchikey_of_inchi``: the InChIKey is the one of the record's own InChI (``inchikey`` of
  ``x13_records_vetting``; R-1463). CoolProp's ``INCHI_KEY`` of VinylChloride is not, so it is not the
  source; those of the other four fluids are;
* ``elemental_composition_formula``: the composition equals the parse of ``identifiers.formula``;
* ``molar_mass_iupac_interval``: M lies in sum_e n_e [A_e,min, A_e,max], the IUPAC standard atomic
  weights (Meija et al., Pure Appl. Chem. 88 (2016) 265), the bar of R5.A18;
* ``rights_eos_source``: ``rights.source`` contains the fluid JSON's ``EOS[0].BibTeX_EOS``.

Run from the repository root::

    python docs/derivations/scripts/w3_records_vetting.py          # write the file
    python docs/derivations/scripts/w3_records_vetting.py --check  # recompute and compare byte for byte

Dependencies: Python 3.11+, PyYAML, mpmath and CoolProp 8.0.0 (``w3_vcm_reference`` imports them).
"""

# ruff: noqa: E501, N813 - long prose lines as in the registration; CoolProp's own module name
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[3]
RECORDS = "benchmarks/w3/components.yaml"
INPUT = "benchmarks/w3/reference.json"
OUT = ROOT / "benchmarks" / "w3" / "records-vetting.json"

#: IUPAC standard atomic weights as intervals, g/mol (Meija et al., Pure Appl. Chem. 88 (2016) 265).
IUPAC = {"H": (1.00784, 1.00811), "C": (12.0096, 12.0116), "Cl": (35.446, 35.457)}
CP_RANGE_K = (240.0, 800.0)


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _script(name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(f"{name}.py"))
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def parse_formula(formula: str) -> dict[str, int]:
    """Hill-style element counts of a formula such as ``C2H3Cl``."""
    counts: dict[str, int] = {}
    for element, number in re.findall(r"([A-Z][a-z]?)(\d*)", formula):
        counts[element] = counts.get(element, 0) + int(number or 1)
    return counts


def build() -> dict[str, Any]:
    import CoolProp.CoolProp as cpl

    ref = _script("w3_vcm_reference")
    inchikey = _script("x13_records_vetting").inchikey
    derived = ref.derive_data()  # refuses (Claim) unless CoolProp is 8.0.0 and REG, REG_CP hold
    records = {
        r["id"]: r
        for r in yaml.safe_load((ROOT / RECORDS).read_text(encoding="utf-8"))["components"]
    }
    retrieval: dict[str, Any] = {}
    failures: list[str] = []
    for cid in ref.COMP:
        fluid = ref.COOLPROP[cid]
        js = json.loads(cpl.get_fluid_param_string(fluid, "JSON"))
        js = js[0] if isinstance(js, list) else js
        info = js["INFO"]
        record = records[cid]
        params = record["parameters"]
        ident = record.get("identifiers") or {}
        mass = record["molecular_weight"]["value"]
        grams = mass * 1000
        comp = record["elemental_composition"]
        low = sum(IUPAC[e][0] * n for e, n in comp.items())
        high = sum(IUPAC[e][1] * n for e, n in comp.items())
        d = derived[cid]
        reg = ref.REG[cid]
        equal = {
            "molar_mass_coolprop": mass == cpl.PropsSI("M", fluid),
            "critical_temperature": params["critical_temperature"]["value"]
            == float(f"{float(d['Tc_K']):.3f}")
            == float(reg["Tc"]),
            "critical_pressure": params["critical_pressure"]["value"]
            == float(f"{round(float(d['Pc_Pa']), -2):.0f}")
            == float(reg["Pc"]),
            "acentric_factor": params["acentric_factor"]["value"]
            == float(f"{float(d['omega_definition']):.4f}")
            == float(reg["w"]),
            "ideal_gas_cp_b0_b4": all(
                params[f"ideal_gas_cp_b{k}"]["value"] == float(ref.REG_CP[cid][k]) for k in range(5)
            ),
            "ideal_gas_cp_range": (
                params["ideal_gas_cp_lower_temperature"]["value"],
                params["ideal_gas_cp_upper_temperature"]["value"],
            )
            == CP_RANGE_K,
            "cas": ident.get("cas") == info["CAS"],
            "inchi": ident.get("inchi") == info["INCHI_STRING"],
            "inchikey_of_inchi": ident.get("inchikey") == inchikey(ident["inchi"]),
            "elemental_composition_formula": comp == parse_formula(str(ident.get("formula"))),
            "molar_mass_iupac_interval": low <= grams <= high,
            "rights_eos_source": js["EOS"][0]["BibTeX_EOS"] in record["rights"]["source"],
        }
        equal = {key: bool(flag) for key, flag in equal.items()}
        if not all(equal.values()):
            failures.append(cid)
        retrieval[cid] = {
            "equal": equal,
            "coolprop_fluid": fluid,
            "molar_mass_g_mol": grams,
            "iupac_interval_g_mol": [low, high],
            "eos_bibtex": js["EOS"][0]["BibTeX_EOS"],
        }
    return {
        "schema_version": 1,
        "what": (
            "T08.A32 (iv) for benchmarks/w3/components.yaml: twelve equalities per record against "
            "CoolProp 8.0.0, the record's own InChI and the IUPAC standard atomic weight intervals (W3 "
            "row-5 panel section 7 (a); R-1463). Vetting of these bytes; it decides no rights question and no shipping."
        ),
        "generator": "docs/derivations/scripts/w3_vcm_reference.py",
        "vetting_script": "docs/derivations/scripts/w3_records_vetting.py",
        "specification": "docs/derivations/W3-row5-panel.md section 7 (a), (b)",
        "coolprop_version": "8.0.0",
        "records_sha256": sha256_of(ROOT / RECORDS),
        "inputs_sha256": {INPUT: sha256_of(ROOT / INPUT)},
        "iupac_atomic_weights_g_mol": {e: list(v) for e, v in IUPAC.items()},
        "retrieval": retrieval,
        "retrieval_all_equal": not failures,
        "retrieval_failures": failures,
    }


def emit() -> bytes:
    return (json.dumps(build(), indent=1, sort_keys=False) + "\n").encode()


def main(argv: list[str]) -> int:
    new = emit()
    if "--check" in argv:
        old = OUT.read_bytes() if OUT.exists() else b""
        if old != new:
            print(f"FAIL: {OUT.relative_to(ROOT)} differs from the recomputation")
            return 1
        print(f"PASS: {OUT.relative_to(ROOT)} reproduced byte for byte")
        return 0
    OUT.write_bytes(new)
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
