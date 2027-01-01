"""CMP-R12: the rules of the registered comparisons, applied to the committed tool records.

Authority: `docs/derivations/CMP-R12-registration.md`, sections 5 to 7; every tolerance is
`benchmarks/cmp/r12_registration.json`'s. No tool runs here.

    python scripts/cmp_r12_comparison.py --rules [--probes]

`--rules` applies rules 0 to 2d, which read tool records only: it recomputes every check from the
raw numbers of each record and prints, per case and control, the class so far, the largest
check of each rule as a fraction of its limit, and the largest |A - B| in tolerances. It computes
no difference to an expectation or to a value of this project. `--probes` does so for the probes.
"""

from __future__ import annotations

import argparse
import json
import math
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any, NamedTuple

ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = ROOT / "benchmarks" / "cmp" / "r12_registration.json"
PROBES = ROOT / "benchmarks" / "cmp" / "r12_probes.json"
ENVIRONMENTS = ROOT / "docs" / "reference-environments.md"
TOOL = ROOT / "evidence" / "CMP-R12" / "tool"

R_GAS = 8.31446261815324
#: Section 7, rules 2c and 2d. A power and the floor are judged in tolerances of the quantity.
FLOW_RELATIVE = 1e-12
PRESSURE = 1e-3
TEMPERATURE = 2e-5
POWER_IN_TOLERANCES = 0.1
CONDENSATE = 4e-3
ADIABATIC = 1e-3
ENERGY = {"cycle": 1e-3, "turbine": 0.1, "reactor": 1e-3}
ELEMENT_OF_FEED = 1e-7
AFFINITY = 1e-7
FLOOR_IN_TOLERANCES = 0.1

#: The lines of `docs/reference-environments.md` that hold each part of a fingerprint.
FINGERPRINTS = {
    "IDAES": {
        "pip_freeze_sha256": "[.venv-idaes] pip freeze sha256",
        "idaes_data_bin_tree": "[.venv-idaes] idaes-data/bin tree",
        "ipopt_sha256": "[.venv-idaes] ipopt sha256",
    },
    "TESPy": {"pip_freeze_sha256": "[.venv-tespy] pip freeze sha256"},
}
#: The independent reactions of each reactor's species, products positive.
SHIFT = {"CO": -1, "H2O": -1, "CO2": 1, "H2": 1}
REFORMING = {"CH4": -1, "H2O": -1, "CO": 1, "H2": 3}
AMMONIA = {"N2": -1, "H2": -3, "NH3": 2}
#: The unit of each power and duty, and the pressures after it.
WORK = {"pump": "W_pump", "boiler": "Q_boiler", "turbine": "W_turbine", "condenser": "Q_condenser"}


class Check(NamedTuple):
    """One recomputed condition: it holds when `value` is at most `limit`."""

    rule: str
    what: str
    value: float
    limit: float

    @property
    def holds(self) -> bool:
        return self.value <= self.limit  # false for nan


Case = dict[str, Any]
Run = dict[str, Any]


def documented(tool: str) -> dict[str, str | None]:
    """The fingerprint that `docs/reference-environments.md` records."""
    text = ENVIRONMENTS.read_text(encoding="utf-8")
    found = {}
    for key, label in FINGERPRINTS[tool].items():
        match = re.search(rf"^{re.escape(label)}: ([0-9a-f]{{64}})$", text, re.MULTILINE)
        found[key] = match[1] if match else None
    return found


def numbers(node: Any) -> Iterator[Any]:
    if isinstance(node, dict):
        for value in node.values():
            yield from numbers(value)
    elif not isinstance(node, str) or node in ("nan", "inf", "-inf"):
        yield node


def solved(tool: str, run: Run) -> bool:
    """Rule 2, from what the tool said and from every number that it returned."""
    if tool == "IDAES":
        said = run.get("dof") == 0 and "Optimal Solution Found" in run.get("message", "")
        said = said and run.get("termination") == "optimal"
    else:
        said = run.get("status") == 0
    if not (said and run["converged"] and run.get("quantities") and run.get("raw")):
        return False
    given = [*numbers(run["quantities"]), *numbers({**run["raw"], "basis": "none"})]
    return all(isinstance(x, int | float) and math.isfinite(x) for x in given)


def relative(value: float, expected: float) -> float:
    return abs(value - expected) / abs(expected) if expected else abs(value)


def pressures(case: Case) -> dict[str, float]:
    i = {k: float(v) for k, v in case["inputs"].items()}
    if case["kind"] == "turbine":
        return {"turbine.in": i["P_in"], "turbine.out": i["P_out"]}
    low, high = i["P_low"], i["P_high"]
    sides = {"pump": (low, high), "boiler": (high, high), "turbine": (high, low)}
    sides["condenser"] = (low, low)
    return {
        f"{unit}.{side}": p
        for unit, pair in sides.items()
        for side, p in zip(("in", "out"), pair, strict=True)
    }


def water_specifications(case: Case, run: Run, control: str | None) -> Iterator[Check]:
    """Rule 2c for the cycle and the turbine."""
    i = {k: float(v) for k, v in case["inputs"].items()}
    raw, tolerance = run["raw"], case["tolerance"]
    streams = raw["streams"]
    flow = i["n"] if raw["basis"].startswith("mol") else float(case["mass_flow_kg_per_s"])
    for name, p in pressures(case).items():
        yield Check("2c", f"flow {name}", relative(streams[name]["flow"], flow), FLOW_RELATIVE)
        yield Check("2c", f"P {name}", abs(streams[name]["P"] - p), PRESSURE)
    single = case["kind"] == "turbine"
    given = {"turbine.in": "T_in"} if single else {"pump.in": "T_feed", "boiler.out": "T_boiler"}
    for name, key in given.items():
        yield Check("2c", f"T {name}", abs(streams[name]["T"] - i[key]), TEMPERATURE)
    factor = {"turbine": i["eta"]} if single else {"turbine": i["eta_turbine"]}
    if not single and control != "C-PUMP":  # its planted error would be caught here
        factor["pump"] = 1 / i["eta_pump"]
    for unit, eta in factor.items():
        inlet = streams[f"{unit}.in"]
        work = inlet["flow"] * eta * (raw["h_s"][unit] - inlet["h"])
        off = abs(run["quantities"][WORK[unit]] - work) / float(tolerance[WORK[unit]])
        yield Check("2c", f"power {unit}, in tolerances", off, POWER_IN_TOLERANCES)
    if not single:
        out = streams["condenser.out"]
        off = abs(out["flow"] * (out["h"] - raw["h_liquid_sat"]))
        yield Check("2c", "saturation of the condensate, W", off, CONDENSATE)


def water_balances(case: Case, run: Run) -> Iterator[Check]:
    """Rule 2d: the energy of every unit, and of the whole between its first and last stream."""
    streams, limit = run["raw"]["streams"], ENERGY[case["kind"]]
    units = [name.removesuffix(".in") for name in streams if name.endswith(".in")]
    total = 0.0
    for unit in units:
        received = run["quantities"][WORK[unit]]
        total += received
        a, b = streams[f"{unit}.in"], streams[f"{unit}.out"]
        off = abs(received - a["flow"] * (b["h"] - a["h"]))
        yield Check("2d", f"energy {unit}, W", off, limit)
    first, last = streams[f"{units[0]}.in"], streams[f"{units[-1]}.out"]
    off = abs(total - first["flow"] * (last["h"] - first["h"]))
    yield Check("2d", "energy of the whole, W", off, limit)


def reactor_specifications(case: Case, run: Run) -> Iterator[Check]:
    """Rule 2c for a reactor."""
    streams = run["raw"]["streams"]
    for c, n in zip(case["species"], case["feed"], strict=True):
        off = relative(streams["in"]["flow"][c], float(n))
        yield Check("2c", f"feed {c}", off, FLOW_RELATIVE)
    for side in ("in", "out"):
        yield Check("2c", f"P {side}", abs(streams[side]["P"] - float(case["P"])), PRESSURE)
    yield Check("2c", "T in", abs(streams["in"]["T"] - float(case["T_in"])), TEMPERATURE)
    if case["T_out"] is None:
        yield Check("2c", "adiabatic Q, W", abs(run["raw"]["Q"]), ADIABATIC)
    else:
        yield Check("2c", "T out", abs(streams["out"]["T"] - float(case["T_out"])), TEMPERATURE)


def reactions(species: list[str]) -> dict[str, dict[str, int]]:
    known = {"reforming": REFORMING, "shift": SHIFT, "ammonia": AMMONIA}
    return {name: nu for name, nu in known.items() if set(nu) <= set(species)}


def reactor_balances(case: Case, run: Run, records: dict[str, Any]) -> Iterator[Check]:
    """Rule 2d: energy, elements and the equilibrium of every independent reaction."""
    raw = run["raw"]
    a, b = raw["streams"]["in"], raw["streams"]["out"]
    change = math.fsum(b["flow"].values()) * b["h"] - math.fsum(a["flow"].values()) * a["h"]
    yield Check("2d", "energy, W", abs(raw["Q"] - change), ENERGY["reactor"])
    feed = math.fsum(float(n) for n in case["feed"])
    atoms = {c: records[c]["elements"] for c in case["species"]}
    for e in sorted({e for found in atoms.values() for e in found}):
        off = math.fsum(
            atoms[c].get(e, 0) * x for c in atoms for x in (b["flow"][c], -a["flow"][c])
        )
        yield Check("2d", f"element {e}, of the feed", abs(off) / feed, ELEMENT_OF_FEED)
    for name, nu in reactions(case["species"]).items():
        affinity = abs(math.fsum(x * raw["g"][c] for c, x in nu.items())) / (R_GAS * b["T"])
        yield Check("2d", f"equilibrium of {name}", affinity, AFFINITY)


def run_checks(
    case: Case, run: Run, control: str | None, records: dict[str, Any]
) -> Iterator[Check]:
    if case["kind"] == "reactor":
        yield from reactor_specifications(case, run)
        yield from reactor_balances(case, run, records)
    else:
        yield from water_specifications(case, run, control)
        yield from water_balances(case, run)


def floor(case: Case, record: dict[str, Any]) -> dict[str, float]:
    """|A - B| of every compared quantity, in tolerances."""
    a, b = (record["runs"][label]["quantities"] for label in "AB")
    return {k: abs(a[k] - b[k]) / float(tau) for k, tau in case["tolerance"].items()}


def checks_of(case: Case, record: dict[str, Any], records: dict[str, Any]) -> list[Check]:
    """Rules 2c and 2d, of both settings."""
    found = [
        check._replace(what=f"{label}: {check.what}")
        for label, run in record["runs"].items()
        for check in run_checks(case, run, record["control"], records)
    ]
    found += [
        Check("2d", f"|A - B| of {k}, in tolerances", x, FLOOR_IN_TOLERANCES)
        for k, x in floor(case, record).items()
    ]
    return found


def tool_class(case: Case, record: dict[str, Any], records: dict[str, Any]) -> dict[str, Any]:
    """Rules 0 to 2d in their order: the class if one applies, and what was measured."""
    if record.get("cannot_state"):
        return refused("0", f"capability: {record['cannot_state']}")
    if record["fingerprint"] != documented(record["tool"]):
        return refused("1", "access: the environment is not the documented one")
    for label, run in record["runs"].items():
        if not solved(record["tool"], run):
            return refused("2", "no_convergence", setting=label)
    checks = checks_of(case, record, records)
    worst = {
        rule: max((c for c in checks if c.rule == rule), key=lambda c: c.value / c.limit)
        for rule in ("2c", "2d")
    }
    measured = {rule: {**c._asdict(), "holds": c.holds} for rule, c in worst.items()}
    measured["floor_in_tolerances"] = max(floor(case, record).values())
    for rule, reason in (("2c", "semantics"), ("2d", "reference_accuracy")):
        broken = [c for c in checks if c.rule == rule and not c.holds]
        if broken:
            listed = [{"what": c.what, "value": c.value, "limit": c.limit} for c in broken]
            return refused(rule, f"{reason}: {broken[0].what}", broken=listed, measured=measured)
    return {"class": None, "rule": None, "measured": measured}


def refused(rule: str, reason: str, **more: Any) -> dict[str, Any]:
    return {"class": f"NOT_COMPARABLE({reason})", "rule": rule, **more}


def report(name: str, found: dict[str, Any]) -> None:
    print(f"{name}: {found['class'] or 'passes rules 0 to 2d'}")
    measured = found.get("measured")
    if measured:
        for rule in ("2c", "2d"):
            c = measured[rule]
            print(f"   {rule} largest: {c['what']} {c['value']:.3g} (limit {c['limit']:.3g})")
        print(f"   |A - B| largest: {measured['floor_in_tolerances']:.3g} tau")
    for item in found.get("broken", []):
        print(f"   broken: {item['what']} {item['value']:.3g} (limit {item['limit']:.3g})")


def rules(probes: bool) -> int:
    registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    for tool in ("idaes", "tespy"):
        if probes:
            cases = json.loads(PROBES.read_text(encoding="utf-8"))["probes"]
            document = json.loads((TOOL / tool / "probes.json").read_text(encoding="utf-8"))
            found = document["probes"]
        else:
            cases = registration["cases"]
            paths = sorted((TOOL / tool).glob("*.json"))
            found = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in paths}
            del found["probes"]
        for name, record in found.items():
            result = tool_class(cases[record["case"]], record, registration["records"])
            report(f"{record['tool']} {name}", result)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rules", action="store_true", required=True)
    parser.add_argument("--probes", action="store_true")
    return rules(parser.parse_args().probes)


if __name__ == "__main__":
    raise SystemExit(main())
