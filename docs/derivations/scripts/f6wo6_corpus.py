"""Corpus registration for ADR 0065 D17 equivalence (ruling `docs/derivations/F6WO6-S1-ruling.md`).

Enumerates the equivalence corpus, classifies every case once, and emits
`docs/derivations/scripts/f6wo6_corpus.json`: per case its basis, models, status (`compared` or
`equivalence_pending(<family>)` with the reason), instance and material-connection counts, and its
step-2 expectation (`compare`, `refused:anchor_unavailable`, or none). The corpus is

* every revision of `tests/t07_corpus.py` CORPUS (T07 W0.2; the F0 M1 set), and
* every v1 process revision committed under `benchmarks/` as JSON (an object with `component_set`
  and `instances`, no `std.*` instance).

What is read is the committed documents, the Wilson records' domain and the registry's unit ids;
nothing is run and no number comes from an implementation under test. `generator_claims` re-derives
every count and statement the ruling makes about the corpus; the script refuses to emit when one
fails. `--check` regenerates and compares bytes (exit 1 on a difference).

Run: `PYTHONPATH=src .venv/bin/python docs/derivations/scripts/f6wo6_corpus.py [--check]`.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).with_suffix(".json")

#: Ruling section 3: legacy model -> its `std.*` counterpart (the equivalence map must agree).
COUNTERPARTS: dict[str, str] = {
    "c1.adiabatic_mixer": "std.mixer",
    "c1.feed_source": "std.feed",
    "c1.product_sink": "std.sink",
    "c1.stream_splitter": "std.splitter",
    "c1.tp_flash": "std.flash",
    "c1.tp_heater": "std.heater",
    "syn001.adiabatic_mixer": "std.mixer",
    "syn001.component_separator": "std.component_separator",
    "syn001.conversion_reactor": "std.conversion_reactor",
    "syn001.feed_source": "std.feed",
    "syn001.liquid_pump": "std.pump",
    "syn001.ph_flash": "std.flash",
    "syn001.product_sink": "std.sink",
    "syn001.stream_splitter": "std.splitter",
    "syn001.tp_flash": "std.flash",
    "syn001.tp_heater": "std.heater",
    "syn001.valve": "std.valve",
    "thermal.compressor": "std.compressor",
    "thermal.flash": "std.flash",
    "thermal.heater": "std.heater",
    "thermal.mixer": "std.mixer",
    "thermal.pump": "std.pump",
    "thermal.turbine": "std.turbine",
    "thermal.valve": "std.valve",
}
#: Legacy models of the corpus outside the seed (D17: the case is `equivalence_pending(<family>)`).
OUTSIDE_SEED: frozenset[str] = frozenset(
    {
        "c1.reactor",
        "c1.reactor_standin",
        "c1.reactor_surrogate",
        "syn001.column",
        "syn001.heat_exchanger",
        "syn001.kinetic_cstr",
    }
)
#: record_source -> (basis, delegating method, native convention, step-2 expectation).
BASES: dict[str, tuple[str, str | None, str | None, str | None]] = {
    "benchmarks/s05/components.yaml": (
        "IAPWS-95",
        "composed.iapws95-v1",
        "IAPWS95-ref-v1",
        "compare",
    ),
    "benchmarks/s07/components.yaml": (
        "CoolProp",
        "composed.coolprop-heos-v1",
        "COOLPROP-DEF-ref-v1",
        "compare",
    ),
    "benchmarks/s10/records.yaml": (
        "Wilson",
        "composed.wilson-ig-v2",
        "WILSON-IG-ref-v1",
        "refused:anchor_unavailable",
    ),
    "benchmarks/m01/components.yaml": ("pr-c1", "composed.pr-c1-v1", None, None),
    "benchmarks/syn001/components.yaml": ("SYN-001", None, None, None),
    "syn001": ("SYN-001", None, None, None),
}
STEP1_BASES: frozenset[str] = frozenset({"IAPWS-95", "CoolProp", "Wilson"})
T_STD = 298.15  # K, ADR 0063 D4 step 2 anchors at the double nearest 298.15 K

#: The ruling's numbers (sections 3 and 4); the script refuses to emit when the corpus differs.
EXPECTED: dict[str, int] = {
    "cases": 87,
    "compared": 9,
    "compared_IAPWS-95": 3,
    "compared_CoolProp": 1,
    "compared_Wilson": 5,
    "compared_instances": 47,
    "compared_connections": 39,
    "step2_compare": 4,
    "step2_compare_instances": 26,
    "step2_compare_connections": 23,
    "step2_refused": 5,
    "pending_syn001": 71,
    "pending_c1": 7,
    "flash_instances_compared": 4,
}


def _benchmark_revisions() -> list[tuple[str, dict[str, Any]]]:
    found = []
    for path in sorted((ROOT / "benchmarks").rglob("*.json")):
        try:
            document = json.loads(path.read_text("utf-8"))
        except (ValueError, UnicodeDecodeError):
            continue
        if not (isinstance(document, dict) and "component_set" in document):
            continue
        if not isinstance(document.get("instances"), list):
            continue
        if any(str(i["model"]["id"]).startswith("std.") for i in document["instances"]):
            continue  # a v2 revision of std.* units, not a legacy case
        found.append((path.relative_to(ROOT).as_posix(), document))
    return found


def _t07_revisions() -> list[tuple[str, dict[str, Any]]]:
    sys.path.insert(0, str(ROOT / "tests"))
    from t07_corpus import CORPUS  # noqa: PLC0415 - the test helper is the corpus's definition

    return [(f"t07:{name}", make()) for name, make in sorted(CORPUS.items())]


def _classify(name: str, document: dict[str, Any]) -> dict[str, Any]:
    component_set = document["component_set"]
    source = component_set.get("record_source") or "syn001"
    basis, method, convention, step2 = BASES[source]
    models = sorted({str(i["model"]["id"]) for i in document["instances"]})
    unknown = [m for m in models if (m in COUNTERPARTS) == (m in OUTSIDE_SEED)]
    if unknown:
        raise SystemExit(f"claim failed: {name}: models in neither or both sets {unknown}")
    outside = [m for m in models if m in OUTSIDE_SEED]
    families = sorted({m.split(".")[0] for m in models})
    if basis == "SYN-001":
        status, reason = (
            "equivalence_pending(syn001)",
            "basis SYN-001: no delegating composition (A4-a)",
        )
        if outside:
            reason += f"; outside the seed: {', '.join(outside)}"
    elif outside:
        status = f"equivalence_pending({outside[0].split('.')[0]})"
        reason = f"outside the seed: {', '.join(outside)}"
    elif basis not in STEP1_BASES:
        status = f"equivalence_pending({families[0]})"
        reason = f"basis {basis} is not one of D17 step 1's bases"
    else:
        status, reason = "compared", ""
    compared = status == "compared"
    connections = [c for c in document["connections"] if c.get("kind", "material") == "material"]
    return {
        "case": name,
        "revision_id": document.get("revision_id"),
        "document_sha256": hashlib.sha256(
            json.dumps(document, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest(),
        "basis": basis,
        "components": list(component_set["components"]),
        "models": models,
        "status": status,
        "reason": reason,
        "instances": len(document["instances"]),
        "material_connections": len(connections),
        "flash_instances": sum(
            1 for i in document["instances"] if COUNTERPARTS.get(i["model"]["id"]) == "std.flash"
        ),
        "std_method": method if compared else None,
        "step1_convention": convention if compared else None,
        "step2": step2 if compared else None,
    }


def _claims(cases: list[dict[str, Any]]) -> dict[str, Any]:
    from openflowsheet.registry import default_registry
    from openflowsheet.thermo.iapws95 import REFERENCE_CONVENTION as IAPWS

    def count(predicate: Any, field: str | None = None) -> int:
        chosen = [c for c in cases if predicate(c)]
        return sum(c[field] for c in chosen) if field else len(chosen)

    compared = lambda c: c["status"] == "compared"  # noqa: E731
    step2 = lambda c: c["step2"] == "compare"  # noqa: E731
    got = {
        "cases": len(cases),
        "compared": count(compared),
        "compared_IAPWS-95": count(lambda c: compared(c) and c["basis"] == "IAPWS-95"),
        "compared_CoolProp": count(lambda c: compared(c) and c["basis"] == "CoolProp"),
        "compared_Wilson": count(lambda c: compared(c) and c["basis"] == "Wilson"),
        "compared_instances": count(compared, "instances"),
        "compared_connections": count(compared, "material_connections"),
        "step2_compare": count(step2),
        "step2_compare_instances": count(step2, "instances"),
        "step2_compare_connections": count(step2, "material_connections"),
        "step2_refused": count(lambda c: c["step2"] == "refused:anchor_unavailable"),
        "pending_syn001": count(lambda c: c["status"] == "equivalence_pending(syn001)"),
        "pending_c1": count(lambda c: c["status"] == "equivalence_pending(c1)"),
        "flash_instances_compared": count(compared, "flash_instances"),
    }
    failed = {k: (got[k], v) for k, v in EXPECTED.items() if got[k] != v}
    if failed:
        raise SystemExit(f"claim failed: counts (got, expected) {failed}")
    names = [c["case"] for c in cases]
    digests = [c["document_sha256"] for c in cases]
    if len(set(names)) != len(names) or len(set(digests)) != len(digests):
        raise SystemExit("claim failed: a corpus case is listed twice")
    registry = default_registry()
    for std in sorted(set(COUNTERPARTS.values())):
        registry.resolve("unit_model", std)  # raises when a counterpart is not registered
    if IAPWS != BASES["benchmarks/s05/components.yaml"][2]:
        raise SystemExit("claim failed: IAPWS-95 native convention id")
    records = yaml.safe_load((ROOT / "benchmarks/s10/records.yaml").read_text("utf-8"))
    if records["reference_convention"] != BASES["benchmarks/s10/records.yaml"][2]:
        raise SystemExit("claim failed: Wilson native convention id")
    t_min = float(records["domain"]["T"][0])
    if not t_min > T_STD:
        raise SystemExit("claim failed: Wilson T domain admits the ELEMENTAL anchor temperature")
    if any(
        c["components"] != ["CH3OH", "C2H5OH", "H2O"]
        for c in cases
        if c["basis"] == "Wilson" and compared(c)
    ):
        raise SystemExit("claim failed: Wilson step-1 components")
    return {
        "counts": got,
        "wilson_T_domain_min_K": t_min,
        "anchor_temperature_K": T_STD,
        "counterparts_registered": True,
        "every_case_classified_once": True,
    }


def build() -> str:
    cases = [_classify(n, d) for n, d in _benchmark_revisions() + _t07_revisions()]
    cases.sort(key=lambda c: c["case"])
    document = {
        "format": "f6wo6-corpus-v1",
        "ruling": "docs/derivations/F6WO6-S1-ruling.md",
        "counterparts": COUNTERPARTS,
        "outside_seed": sorted(OUTSIDE_SEED),
        "bases": {k: list(v) for k, v in sorted(BASES.items())},
        "generator_claims": _claims(cases),
        "cases": cases,
    }
    return json.dumps(document, indent=1, sort_keys=True) + "\n"


def main(argv: list[str]) -> int:
    text = build()
    if "--check" in argv:
        same = OUT.exists() and OUT.read_text("utf-8") == text
        print(f"f6wo6_corpus --check: {'PASS' if same else 'FAIL (regenerate)'}")
        return 0 if same else 1
    OUT.write_text(text, encoding="utf-8")
    print(f"f6wo6_corpus: wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
