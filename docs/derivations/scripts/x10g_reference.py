"""X10G reference: the meaningful-pair rule applied by hand to the registered descriptor facts.

    python docs/derivations/scripts/x10g_reference.py           # writes the .json beside it
    python docs/derivations/scripts/x10g_reference.py --check   # regenerates, compares bytes

Authority: `docs/derivations/X10G-registration.md` (sections 2 to 5). This script is the
registration's independent restatement of the rule. It never calls `admit`, `admit_sides` or
`scripts/coverage_matrix.py`; it reads only descriptor facts (ids, `provides`, `requires`, payload
fields, a delegating method's factory) and the committed table `benchmarks/f6/coverage-matrix.json`,
which it compares against (X10G.C4 at the base). It refuses to emit when a claim the registration
makes about these numbers stops being true (the `_claim` calls).

Projected rows: W3's two units (registration W3 section 2.1, 2.2) are registered since W3-WO2b and
W3-WO3b, but the base is the registry minus them; their declared facts (section 5 of X10G) are
written here and their rows are predicted, marked `projected`. The committed table may differ from
the projection by the move rule (X10G section 6; W3 rulings section 21): a projected `built` row
that is `limitation` with exactly one limitations entry; `counts.committed` and `moved` say
which. The proposed payload field `max_components` (section 3, MP-2) is derived here from a
delegating method's composition rule (`record`, `identity`: exactly one record).
"""

from __future__ import annotations

import argparse
import importlib
import itertools
import json
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).with_suffix(".json")
TABLE = ROOT / "benchmarks" / "f6" / "coverage-matrix.json"
LIMITATIONS = ROOT / "benchmarks" / "f6" / "coverage-limitations.yaml"
FORMAT = "openflowsheet-x10g-reference-v1"
CLASSES = ("built", "not_meaningful", "limitation", "built_as", "internal")
#: The phases a D16 named feed state needs the method to model (FLUID models both).
NEEDS = {
    "liquid": {"LIQUID"},
    "vapour": {"VAPOR"},
    "two_phase": {"LIQUID", "VAPOR"},
    "supercritical": set(),
}
#: X10G section 5: W3's units as the registration declares them (projected until W3-WO2/WO3).
#: Units registered after 0.7.0 (X13, TX). They are not in the 0.7.0 set or in the output; their
#: committed rows are held to the same rule (`build`).
LATER_UNITS = (
    "std.cstr",
    "std.equilibrium_reactor",
    "std.flash.dynamic",
    "std.gibbs_reactor",
    "std.pfr",
)
#: Units without a steady mode: the coverage matrix solves steady cases, so they have none.
IN_TIME_UNITS = ("std.flash.dynamic",)
#: The units without a material port, so without a feed state to cover.
PORTLESS_UNITS = ("std.pid", "std.pid.dynamic")
PROJECTED_UNITS = (
    {
        "id": "std.component_separator",
        "feed": "vapour",
        "min_components": 1,
        "requires": (("conn:mat-v1",),),
    },
    {
        "id": "std.conversion_reactor",
        "feed": "vapour",
        "min_components": 2,
        "requires": (("conn:mat-v1",),),
    },
)
#: X10G section 5.3: coverage reactions over a method's own bases components, or W3's records.
REACTIONS = {
    "composed.pr-c1-v1": ({"N2": -1, "H2": -3, "NH3": 2}, "benchmarks/m01/components.yaml"),
    "composed.wilson-ig-v2": ({"CH3OH": -2, "C2H5OH": 1, "H2O": 1}, "benchmarks/s10/records.yaml"),
}
#: W3 registration section 3's molar masses (kg/mol); records arrive with W3-WO1.
W3_MOLAR_MASS = {"C2H4": 0.02805376, "Cl2": 0.070906, "EDC": 0.098959}
W3_REACTION = {"C2H4": -1, "Cl2": -1, "EDC": 1}
#: X10G.C11's bound on |sum nu M| / sum |nu| M (section 7).
MASS_TOLERANCE = 1e-4


def _claim(ok: bool, what: str) -> None:
    if not ok:
        raise SystemExit(f"x10g_reference: claim failed, refusing to emit: {what}")


def _registry() -> Any:
    sys.path.insert(0, str(ROOT / "src"))
    from openflowsheet.registry import Registry, discovery

    return Registry.build(builtin_tables=discovery.builtin_tables())


def _delegate(method: Any) -> Any:
    factory = method.document["implementation"]["factory"]
    found = getattr(importlib.import_module(factory["module"]), factory["attribute"])
    return found if hasattr(found, "adapter") and hasattr(found, "rule") else None


def _facts(registry: Any) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    from openflowsheet.units_v2.manifest import MANIFEST_FORMAT

    units, no_material = [], set()
    for unit in registry.descriptors(("unit_model",)):
        payload = unit.payload
        if payload.get("manifest_format") != MANIFEST_FORMAT:
            continue
        if payload.get("execution", {}).get("class") != "native":
            continue
        if all(port["kind"] != "material" for port in payload["ports"]):
            no_material.add(unit.id)  # no material port, so no feed state to cover
            continue
        clauses = [*unit.requires, *(c for s in payload.get("sides", ()) for c in s["requires"])]
        units.append(
            {
                "id": unit.id,
                "feed": payload["coverage"]["feed"],
                "min_components": payload["coverage"].get("min_components", 1),
                "requires": tuple(tuple(c) for c in clauses),
                "projected": False,
            }
        )
    _claim(
        no_material == set(PORTLESS_UNITS), f"units with no material port: {sorted(no_material)}"
    )
    methods = []
    for method in registry.descriptors(("property_method",)):
        delegate = _delegate(method) if method.document.get("implementation") else None
        methods.append(
            {
                "id": method.id,
                "provides": tuple(method.provides),
                "legacy": any(t.startswith("legacy:") for t in method.provides),
                "selectable": method.payload.get("selectable", True),
                "phase_models": None
                if "phase_models" not in method.payload
                else sorted(p["phase"] for p in method.payload["phase_models"]),
                "liquid_excludes": list(method.payload.get("liquid_excludes") or ()),
                "delegates_to": None if delegate is None else delegate.adapter.provider_id,
                "max_components": 1
                if delegate is not None and delegate.rule in ("record", "identity")
                else None,
            }
        )
    return units, methods


def predict(unit: dict[str, Any], method: dict[str, Any], counterpart: dict[str, str]) -> dict:
    """Section 3's rule in admission's step order (0a, 0b, 1, 2): the first failing step decides."""

    def row(cls: str, code: str | None = None, capability: str | None = None) -> dict:
        return {"class": cls, "admitted": cls == "built", "code": code, "capability": capability}

    phases = method["phase_models"]
    if phases is not None and not ("FLUID" in phases or NEEDS[unit["feed"]] <= set(phases)):
        return row("not_meaningful", "feed_phase_unmodelled")  # MP-1 (a): no admission step yet
    if unit["feed"] == "liquid" and method["liquid_excludes"]:
        return row("not_meaningful", "liquid_components_excluded")  # MP-1 (b), step 0a
    if method["max_components"] is not None and unit["min_components"] > method["max_components"]:
        return row("not_meaningful", "too_few_components")  # MP-2, proposed step 0b
    if "conn:mat-v1" not in method["provides"]:
        if method["legacy"] and method["id"] in counterpart:
            return row("built_as", "capability_missing", "conn:mat-v1")
        if method["legacy"] and method["selectable"] is False:
            return row("internal", "capability_missing", "conn:mat-v1")
        return row("limitation", "capability_missing", "conn:mat-v1")
    for clause in unit["requires"]:
        if not any(token in method["provides"] for token in clause):
            return row("limitation", "capability_missing", "|".join(clause))
    return row("built")


def _molar_masses(path: str) -> dict[str, float]:
    import yaml

    found: dict[str, float] = {}

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            if "id" in node and "molecular_weight" in node:
                found[node["id"]] = float(node["molecular_weight"]["value"])
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(yaml.safe_load((ROOT / path).read_text(encoding="utf-8")))
    return found


def _imbalance(nu: dict[str, int], mass: dict[str, float]) -> dict[str, float]:
    net = sum(n * mass[c] for c, n in nu.items())
    scale = sum(abs(n) * mass[c] for c, n in nu.items())
    return {"sum_nu_M": net, "relative": abs(net) / scale}


def build() -> dict[str, Any]:
    registry = _registry()
    registered, methods = _facts(registry)
    units = [u for u in registered if u["id"] not in LATER_UNITS]
    later_units = [u for u in registered if u["id"] in LATER_UNITS]
    _claim(len(later_units) == len(LATER_UNITS), f"units after 0.7.0: {later_units}")
    counterpart = {m["delegates_to"]: m["id"] for m in methods if m["delegates_to"]}
    projected_ids = {u["id"] for u in PROJECTED_UNITS}
    base_units = sorted((u for u in units if u["id"] not in projected_ids), key=lambda u: u["id"])
    all_units = sorted(
        [*base_units, *({**u, "projected": True} for u in PROJECTED_UNITS)], key=lambda u: u["id"]
    )
    rows = []
    for unit in all_units:
        for method in sorted(methods, key=lambda m: m["id"]):
            rows.append(
                {
                    "unit": unit["id"],
                    "method": method["id"],
                    "definition": "mat-v1",
                    "projected": unit["projected"],
                    **predict(unit, method, counterpart),
                    "counterpart": counterpart.get(method["id"]),
                }
            )

    def counts(selected: list[dict]) -> dict[str, int]:
        return {c: sum(1 for r in selected if r["class"] == c) for c in CLASSES}

    base = [r for r in rows if not r["projected"]]
    at_070 = rows
    n_u, n_u7 = len(base_units), len(all_units)
    legacy = [m for m in methods if m["legacy"]]
    # Closed forms (section 6): each class count from the unit and method facts alone.
    s_units = sum(1 for u in base_units if ("vocab:s:1",) in u["requires"])
    liquid_units = sum(1 for u in base_units if u["feed"] == "liquid")
    expected_base = {
        "built_as": len(counterpart) * n_u,
        "internal": 2 * n_u,
        "limitation": n_u + s_units,
        "not_meaningful": liquid_units,
        "built": n_u * len(methods) - len(legacy) * n_u - s_units - liquid_units,
    }
    _claim(len(base) == n_u * len(methods) == 132, f"base rows {len(base)} = 11 x 12 = 132")
    _claim(counts(base) == expected_base, f"base counts {counts(base)} == {expected_base}")
    _claim(
        counts(base)
        == {"built": 50, "not_meaningful": 3, "limitation": 13, "built_as": 44, "internal": 22},
        "base counts 50/3/13/44/22",
    )
    _claim(len(at_070) == n_u7 * len(methods) == 156, "0.7.0 rows 13 x 12 = 156")
    _claim(
        counts(at_070)
        == {"built": 58, "not_meaningful": 5, "limitation": 15, "built_as": 52, "internal": 26},
        f"0.7.0 counts {counts(at_070)}",
    )
    _claim(
        sorted(counterpart) == ["coolprop-heos-v1", "iapws95-v1", "pr-c1-v1", "wilson-ig-v2"],
        "four legacy methods have a delegating v2 counterpart",
    )
    _claim(
        sorted(m["id"] for m in legacy if m["id"] not in counterpart and not m["selectable"])
        == ["pr-lib-v1", "wilson-ig-v1"],
        "internal legacy methods: pr-lib-v1, wilson-ig-v1",
    )
    _claim(
        sorted(m["id"] for m in methods if m["max_components"] == 1)
        == ["composed.coolprop-heos-v1", "composed.iapws95-v1"],
        "single-component methods",
    )
    _claim(all(r["code"] != "feed_phase_unmodelled" for r in rows), "MP-1 (a) refuses no row today")
    # X10G.C4 at the base: the rule agrees with the committed admission table on every row.
    table = json.loads(TABLE.read_text(encoding="utf-8"))["rows"]
    committed = {(r["unit"], r["method"], r["definition"]): r for r in table}
    # `PORTLESS_UNITS` (`_facts`) are not in the projection, and their committed rows
    # are one per method, with no case where the method is admitted.
    portless = {(unit, m["id"], "mat-v1") for unit in PORTLESS_UNITS for m in methods}
    later = [
        {"unit": u["id"], "method": m["id"], "definition": "mat-v1", **predict(u, m, counterpart)}
        for u in later_units
        for m in methods
    ]
    _claim(
        set(committed)
        == {(r["unit"], r["method"], r["definition"]) for r in [*rows, *later]} | portless,
        "the committed triples are the 156 of the 0.7.0 set, and one per method for "
        "each unit without a material port and "
        "each unit after 0.7.0",
    )
    for r in later:
        got = committed[(r["unit"], r["method"], r["definition"])]
        _claim(got["class"] == r["class"], f"class at {r['unit']}/{r['method']}")
    for triple in sorted(portless):
        got = committed[triple]
        status = (got["case"] or {}).get("status")
        _claim(status == ("no_material_case" if got["admitted"] else None), f"no case at {triple}")
    for r in [*base, *later]:
        got = committed[(r["unit"], r["method"], r["definition"])]
        refusal = got["refusal"] or {}
        _claim(got["admitted"] == r["admitted"], f"admitted at {r['unit']}/{r['method']}")
        _claim(refusal.get("code") == r["code"], f"code at {r['unit']}/{r['method']}")
        _claim(
            refusal.get("params", {}).get("capability") == r["capability"],
            f"capability at {r['unit']}/{r['method']}",
        )
        if r["admitted"]:
            status = "no_steady_case" if r["unit"] in IN_TIME_UNITS else "VERIFIED"
            _claim(got["case"]["status"] == status, f"{status} at {r['unit']}/{r['method']}")
    # X10G section 6's move rule (W3 rulings section 21): a projected row is committed as
    # projected, or projected `built` and committed `limitation` with one limitations entry.
    entries = yaml.safe_load(LIMITATIONS.read_text(encoding="utf-8"))["limitations"]
    moved, committed_counts = [], {c: 0 for c in CLASSES}
    for r in rows:
        got = committed[(r["unit"], r["method"], r["definition"])]
        committed_counts[got["class"]] += 1
        if got["class"] == r["class"]:
            continue
        capability = (got["refusal"] or {}).get("params", {}).get("capability")
        key = (r["method"], capability)
        matched = [e for e in entries if (e["method"], e["capability"]) == key]
        _claim(
            r["projected"] and r["class"] == "built" and got["class"] == "limitation",
            f"move rule: {r['unit']}/{r['method']} {r['class']} -> {got['class']}",
        )
        _claim(len(matched) == 1, f"one limitations entry for {r['method']}/{capability}")
        moved.append({"unit": r["unit"], "method": r["method"], "capability": capability})
    m = len(moved)
    projected_counts = counts(at_070)
    _claim(
        committed_counts
        == {
            **projected_counts,
            "built": projected_counts["built"] - m,
            "limitation": projected_counts["limitation"] + m,
        },
        f"committed counts {committed_counts} = projection - {m} built + {m} limitation",
    )
    # Section 5.3: the coverage reactions conserve mass; W, H, HO admit none with |nu| <= 6.
    reactions = {}
    for method_id, (nu, path) in REACTIONS.items():
        mass = _molar_masses(path)
        reactions[method_id] = {"nu": nu, "records": path, **_imbalance(nu, mass)}
        _claim(reactions[method_id]["relative"] <= 1e-15, f"{method_id} reaction conserves mass")
    reactions["cubic.pr-v1"] = {
        "nu": W3_REACTION,
        "records": "W3 registration section 3",
        **_imbalance(W3_REACTION, W3_MOLAR_MASS),
    }
    w3 = reactions["cubic.pr-v1"]["relative"]
    _claim(1e-6 < w3 < MASS_TOLERANCE / 10, f"C2H4 + Cl2 -> EDC record rounding {w3!r}")
    whho = _molar_masses("benchmarks/x08/components.yaml")
    best = min(
        _imbalance(dict(zip(("W", "H", "HO"), nu, strict=True)), whho)["relative"]
        for nu in itertools.product(range(-6, 7), repeat=3)
        if any(nu) and min(nu) < 0 < max(nu)
    )
    _claim(best > MASS_TOLERANCE, f"W, H, HO: smallest relative imbalance {best!r} > tolerance")
    one_h = 1.00794e-3 / (W3_MOLAR_MASS["C2H4"] + W3_MOLAR_MASS["Cl2"] + W3_MOLAR_MASS["EDC"])
    _claim(MASS_TOLERANCE * 10 < one_h, f"one H atom's error {one_h!r} is caught with margin")
    return {
        "format": FORMAT,
        "authority": "docs/derivations/X10G-registration.md",
        "counts": {
            "base": counts(base),
            "at_0_7_0": counts(at_070),
            "committed": committed_counts,
        },
        "moved": sorted(moved, key=lambda x: (x["unit"], x["method"])),
        "facts": {"units": all_units, "methods": methods},
        "reactions": reactions,
        "w_h_ho_min_relative_imbalance": best,
        "one_h_atom_relative": one_h,
        "rows": rows,
    }


def render(document: dict[str, Any]) -> str:
    return json.dumps(document, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--check", action="store_true")
    text = render(build())
    if parser.parse_args().check:
        same = OUT.is_file() and OUT.read_text(encoding="utf-8") == text
        print(f"x10g_reference --check: {'PASS' if same else 'FAIL'} ({OUT.name})")
        return 0 if same else 1
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"x10g_reference: written {OUT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
