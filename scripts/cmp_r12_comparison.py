"""CMP-R12: the registered comparisons, recomputed from the committed records alone.

Authority: `docs/derivations/CMP-R12-registration.md`, sections 5 to 7 with Amendment 1 (section
15). Every tolerance and every limit is `benchmarks/cmp/r12_registration.json`'s. No tool runs here.

    python scripts/cmp_r12_comparison.py --rules [--probes] | --ours | --write | --check

`--rules` applies rules 0 to 2d, which read tool records only: it recomputes every check from the
raw numbers of each record and prints, per case and control, the class so far, the largest
check of each rule as a fraction of its limit, and the largest |A - B| in tolerances. It computes
no difference to an expectation or to a value of this project. `--probes` does so for the probes.

`--ours` solves the six cases with this project (`scripts/cmp_r12_ours.py`) and writes `ours.json`.
`--write` applies all rules in their order to the tool records and `ours.json` and writes
`comparison.json`, which `--check` recomputes and compares byte for byte.
"""

from __future__ import annotations

import argparse
import json
import math
import re
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any, NamedTuple

ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = ROOT / "benchmarks" / "cmp" / "r12_registration.json"
PROBES = ROOT / "benchmarks" / "cmp" / "r12_probes.json"
ENVIRONMENTS = ROOT / "docs" / "reference-environments.md"
EVIDENCE = ROOT / "evidence" / "CMP-R12"
TOOL = EVIDENCE / "tool"
OURS = EVIDENCE / "ours.json"
COMPARISON = EVIDENCE / "comparison.json"
#: The sentence that goes with every TESPy pair of row 1 (section 13, Q4).
SHARED_WATER = "TESPy's water is CoolProp's, whose constants we share"

R_GAS = 8.31446261815324
#: `rule_limits` names the energy limit of each kind of case.
ENERGY = {
    "cycle": "energy of the cycle, W",
    "turbine": "energy of the turbine, W",
    "reactor": "energy of a reactor, W",
}
#: A1.2: the entries that the residual history of TESPy's `B` must have where |A - B| is 0.
ENTRIES_OF_B = 10
#: Rule 3: the largest distance of ours to the expectation, in tolerances.
OURS_IN_TOLERANCES = 0.1
#: CMP.A9: a control's difference is its registered size within this part of it, or within this
#: many tolerances, whichever is larger.
SIZE_RELATIVE, SIZE_IN_TOLERANCES = 0.05, 0.1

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


class Rules(NamedTuple):
    """What the registration fixes for rules 2c and 2d."""

    limits: dict[str, float]
    first_residual: float
    #: Case -> input -> d of A1.1, K, for C-IF97 in TESPy.
    read_back: dict[str, dict[str, float]]
    #: The component records of the reactors.
    records: dict[str, Any]

    @classmethod
    def of(cls, registration: dict[str, Any]) -> Rules:
        return cls(
            {name: float(found["limit"]) for name, found in registration["rule_limits"].items()},
            float(registration["first_residual_of_TESPy_B_above"]),
            registration["given_temperature_read_back_K_in_C-IF97-TESPy"],
            registration["records"],
        )

    def check(self, rule: str, what: str, value: float, limit: str) -> Check:
        return Check(rule, what, value, self.limits[limit])


def on_if97(record: dict[str, Any]) -> bool:
    """C-IF97 as a run of the tool itself; for IDAES it is a substitution without a record."""
    return bool(record["control"] == "C-IF97" and record["tool"] == "TESPy")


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


def water_states(case: Case, run: Run, offset: dict[str, float], rules: Rules) -> Iterator[Check]:
    """Rule 2c for the flow, the pressures and the given temperatures; `offset` is d of A1.1."""
    raw, streams = run["raw"], run["raw"]["streams"]
    molar = raw["basis"].startswith("mol")
    flow = float(case["inputs"]["n"] if molar else case["mass_flow_kg_per_s"])
    for name, p in pressures(case).items():
        off = relative(streams[name]["flow"], flow)
        yield rules.check("2c", f"flow {name}", off, "flow, relative")
        yield rules.check("2c", f"P {name}", abs(streams[name]["P"] - p), "pressure, Pa")
    single = case["kind"] == "turbine"
    given = {"turbine.in": "T_in"} if single else {"pump.in": "T_feed", "boiler.out": "T_boiler"}
    for name, key in given.items():
        off = abs(streams[name]["T"] - (float(case["inputs"][key]) + offset.get(key, 0.0)))
        yield rules.check("2c", f"T {name}", off, "given temperature, K")


def water_machines(case: Case, run: Run, control: str | None, rules: Rules) -> Iterator[Check]:
    """Rule 2c for the machines' powers and the condensate."""
    i, raw, streams = case["inputs"], run["raw"], run["raw"]["streams"]
    single = case["kind"] == "turbine"
    factor = {"turbine": float(i["eta"] if single else i["eta_turbine"])}
    if not single and control != "C-PUMP":  # its planted error would be caught here
        factor["pump"] = 1 / float(i["eta_pump"])
    for unit, eta in factor.items():
        inlet = streams[f"{unit}.in"]
        work = inlet["flow"] * eta * (raw["h_s"][unit] - inlet["h"])
        off = abs(run["quantities"][WORK[unit]] - work) / float(case["tolerance"][WORK[unit]])
        what = f"power {unit}, in tolerances"
        yield rules.check("2c", what, off, "power of a machine, in tolerances")
    if not single:
        out = streams["condenser.out"]
        off = abs(out["flow"] * (out["h"] - raw["h_liquid_sat"]))
        limit = "saturation of the condensate, W"
        yield rules.check("2c", limit, off, limit)


def water_balances(case: Case, run: Run, rules: Rules) -> Iterator[Check]:
    """Rule 2d: the energy of every unit, and of the whole between its first and last stream."""
    streams, limit = run["raw"]["streams"], ENERGY[case["kind"]]
    units = [name.removesuffix(".in") for name in streams if name.endswith(".in")]
    total = 0.0
    for unit in units:
        received = run["quantities"][WORK[unit]]
        total += received
        a, b = streams[f"{unit}.in"], streams[f"{unit}.out"]
        off = abs(received - a["flow"] * (b["h"] - a["h"]))
        yield rules.check("2d", f"energy {unit}, W", off, limit)
    first, last = streams[f"{units[0]}.in"], streams[f"{units[-1]}.out"]
    off = abs(total - first["flow"] * (last["h"] - first["h"]))
    yield rules.check("2d", "energy of the whole, W", off, limit)


def reactor_specifications(case: Case, run: Run, rules: Rules) -> Iterator[Check]:
    """Rule 2c for a reactor."""
    streams = run["raw"]["streams"]
    for c, n in zip(case["species"], case["feed"], strict=True):
        off = relative(streams["in"]["flow"][c], float(n))
        yield rules.check("2c", f"feed {c}", off, "flow, relative")
    for side in ("in", "out"):
        off = abs(streams[side]["P"] - float(case["P"]))
        yield rules.check("2c", f"P {side}", off, "pressure, Pa")
    off = abs(streams["in"]["T"] - float(case["T_in"]))
    yield rules.check("2c", "T in", off, "given temperature, K")
    if case["T_out"] is None:
        yield rules.check("2c", "adiabatic Q, W", abs(run["raw"]["Q"]), "adiabatic Q, W")
    else:
        off = abs(streams["out"]["T"] - float(case["T_out"]))
        yield rules.check("2c", "T out", off, "given temperature, K")


def reactions(species: list[str]) -> dict[str, dict[str, int]]:
    known = {"reforming": REFORMING, "shift": SHIFT, "ammonia": AMMONIA}
    return {name: nu for name, nu in known.items() if set(nu) <= set(species)}


def reactor_balances(case: Case, run: Run, rules: Rules) -> Iterator[Check]:
    """Rule 2d: energy, elements and the equilibrium of every independent reaction."""
    raw = run["raw"]
    a, b = raw["streams"]["in"], raw["streams"]["out"]
    change = math.fsum(b["flow"].values()) * b["h"] - math.fsum(a["flow"].values()) * a["h"]
    yield rules.check("2d", "energy, W", abs(raw["Q"] - change), ENERGY["reactor"])
    feed = math.fsum(float(n) for n in case["feed"])
    atoms = {c: rules.records[c]["elements"] for c in case["species"]}
    for e in sorted({e for found in atoms.values() for e in found}):
        off = math.fsum(
            atoms[c].get(e, 0) * x for c in atoms for x in (b["flow"][c], -a["flow"][c])
        )
        what = f"element {e}, of the feed"
        yield rules.check("2d", what, abs(off) / feed, "element, of the total feed")
    for name, nu in reactions(case["species"]).items():
        affinity = abs(math.fsum(x * raw["g"][c] for c, x in nu.items())) / (R_GAS * b["T"])
        yield rules.check("2d", f"equilibrium of {name}", affinity, "affinity over RT")


def run_checks(case: Case, run: Run, record: dict[str, Any], rules: Rules) -> Iterator[Check]:
    if case["kind"] == "reactor":
        yield from reactor_specifications(case, run, rules)
        yield from reactor_balances(case, run, rules)
    else:
        offset = rules.read_back[record["case"]] if on_if97(record) else {}
        yield from water_states(case, run, offset, rules)
        yield from water_machines(case, run, record["control"], rules)
        yield from water_balances(case, run, rules)


def floor(case: Case, record: dict[str, Any]) -> dict[str, float]:
    """|A - B| of every compared quantity, in tolerances."""
    a, b = (record["runs"][label]["quantities"] for label in "AB")
    return {k: abs(a[k] - b[k]) / float(tau) for k, tau in case["tolerance"].items()}


def void_floor(case: Case, record: dict[str, Any], rules: Rules) -> bool:
    """A1.2: |A - B| is 0 throughout, and TESPy's `B` did not iterate from another state."""
    if record["tool"] != "TESPy" or any(floor(case, record).values()):
        return False
    history = record["runs"]["B"].get("residual_history", [])
    return len(history) < ENTRIES_OF_B or not history[0] > rules.first_residual


def checks_of(case: Case, record: dict[str, Any], rules: Rules) -> list[Check]:
    """Rules 2c and 2d, of both settings."""
    found = [
        check._replace(what=f"{label}: {check.what}")
        for label, run in record["runs"].items()
        for check in run_checks(case, run, record, rules)
    ]
    found += [
        rules.check("2d", f"|A - B| of {k}, in tolerances", x, "|A - B|, in tolerances")
        for k, x in floor(case, record).items()
    ]
    return found


def tool_class(case: Case, record: dict[str, Any], rules: Rules) -> dict[str, Any]:
    """Rules 0 to 2d in their order: the class if one applies, and what was measured."""
    if record.get("cannot_state"):
        return refused("0", f"capability: {record['cannot_state']}")
    if record["fingerprint"] != documented(record["tool"]):
        return refused("1", "access: the environment is not the documented one")
    for label, run in record["runs"].items():
        if not solved(record["tool"], run):
            return refused("2", "no_convergence", setting=label)
    checks = checks_of(case, record, rules)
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
    if void_floor(case, record, rules):
        return refused("2d", "reference_accuracy: void floor", measured=measured)
    return {"class": None, "rule": None, "measured": measured}


def refused(rule: str, reason: str, **more: Any) -> dict[str, Any]:
    return {"class": f"NOT_COMPARABLE({reason})", "rule": rule, **more}


# -- Rules 3 and 4, with our values ---------------------------------------------------------------


def our_class(case: Case, ours: dict[str, Any]) -> dict[str, Any] | None:
    """Rule 3: ours converged, accepted by its own verifier, and at the expectation."""
    if (ours["outcome"], ours["verification"]) != ("CONVERGED", "VERIFIED"):
        return refused("3", "ours_not_verified")
    away = {
        k: abs(ours["quantities"][k] - float(x)) / float(case["tolerance"][k])
        for k, x in case["expected"].items()
    }
    far = {k: x for k, x in away.items() if not x <= OURS_IN_TOLERANCES}
    return refused("3", "ours_not_verified", off_in_tolerances=far) if far else None


def table(case: Case, ours: dict[str, float], tool: dict[str, float]) -> dict[str, Any]:
    """Per quantity of the case: ours, the tool's, the expectation, the tolerance, |ours - tool|."""
    return {
        k: {
            "ours": ours[k],
            "tool": tool[k],
            "expected": case["expected"][k],
            "tolerance": tau,
            "ours_minus_tool": ours[k] - tool[k],
            "in_tolerances": abs(ours[k] - tool[k]) / float(tau),
        }
        for k, tau in case["tolerance"].items()
    }


def rule_4(rows: dict[str, Any], judged: Iterable[str]) -> dict[str, Any]:
    """AGREE if every judged quantity is within its tolerance; with the largest |ours - tool|."""
    sizes = {k: rows[k]["in_tolerances"] for k in judged}
    largest = max(sizes, key=lambda k: sizes[k])
    agree = all(x <= 1.0 for x in sizes.values())
    return {
        "class": "AGREE" if agree else "DISAGREE",
        "rule": "4",
        "largest": {"quantity": largest, "in_tolerances": sizes[largest]},
    }


def judge_pair(
    case: Case,
    record: dict[str, Any],
    ours: dict[str, Any],
    controls: Iterable[dict[str, Any]],
    rules: Rules,
) -> dict[str, Any]:
    """The class of a pair. `controls` are the tool's records of the same case's controls: one
    that fails rules 0 to 2d takes the pair with it (section 6)."""
    found = tool_class(case, record, rules)
    if found["class"]:
        return found
    measured = {"measured": found["measured"]}
    for control in controls:
        if tool_class(case, control, rules)["class"]:
            return refused("control", "control", control=control["control"], **measured)
    rows = table(case, ours["quantities"], record["runs"]["A"]["quantities"])
    decided = our_class(case, ours) or rule_4(rows, rows)
    return {**decided, **measured, "quantities": rows}


def sizes_met(
    case: Case, registered: dict[str, Any], tool: dict[str, float], sign: int
) -> dict[str, Any]:
    """CMP.A9: each registered difference, tool minus expectation, against the one found. Where
    the IF97 numbers stand in the place of ours (`sign` -1) it is tool minus those numbers."""
    met = {}
    for k, size in registered.items():
        expected, tau = sign * size["difference"], float(case["tolerance"][k])
        reference = float(case["expected"][k]) + (size["difference"] if sign < 0 else 0.0)
        found = tool[k] - reference
        allowed = max(SIZE_RELATIVE * abs(expected), SIZE_IN_TOLERANCES * tau)
        met[k] = {
            "registered": expected,
            "found": found,
            "allowed_error": allowed,
            "met": abs(found - expected) <= allowed,
        }
    return met


def judge_control(
    case: Case,
    record: dict[str, Any],
    ours: dict[str, Any],
    registered: dict[str, Any],
    rules: Rules,
) -> dict[str, Any]:
    """The class of a control, with its registered sizes. A record without a control is C-IF97
    for IDAES: the IF97 numbers stand in the place of ours, and rule 3 is left out (section 7).
    C-IF97 in TESPy is judged on its registered quantities only (A1.1)."""
    found = tool_class(case, record, rules)
    if found["class"]:
        return found
    tool = record["runs"]["A"]["quantities"]
    substituted = record["control"] is None
    values = ours["quantities"]
    if substituted:
        values = {k: float(x) + registered[k]["difference"] for k, x in case["expected"].items()}
    rows = table(case, values, tool)
    judged = registered if on_if97(record) else rows
    decided = None if substituted else our_class(case, ours)
    return {
        **(decided or rule_4(rows, judged)),
        "judged": list(judged),
        "sizes": sizes_met(case, registered, tool, -1 if substituted else 1),
        "measured": found["measured"],
        "quantities": rows,
    }


# -- The comparison ------------------------------------------------------------------------------


def read(path: Path) -> dict[str, Any]:
    found: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return found


def largest(found: Iterable[tuple[str, dict[str, float]]]) -> dict[str, Any]:
    """Of (record, quantity -> size in tolerances): the largest size and where it is."""
    size, name, quantity = max((x, name, k) for name, sizes in found for k, x in sizes.items())
    return {"in_tolerances": size, "record": name, "quantity": quantity}


def probe_distances(tool: str) -> Iterator[tuple[str, dict[str, float]]]:
    """Each probe of the tool at each setting: its distance to the closed form, in tolerances."""
    cases = read(PROBES)["probes"]
    for name, record in read(TOOL / tool.lower() / "probes.json")["probes"].items():
        case = cases[record["case"]]
        expected = case["control"] if record["control"] else case["expected"]
        for run in record["runs"].values():
            yield (
                name,
                {
                    k: abs(run["quantities"][k] - float(x)) / float(case["tolerance"][k])
                    for k, x in expected.items()
                },
            )


def floors(tool: str, cases: dict[str, Case], records: dict[str, Any]) -> dict[str, Any]:
    """A1.2: the error of the iteration, |A - B|, and of the whole, on the probes."""
    between = [(name, floor(cases[r["case"]], r)) for name, r in records.items()]
    probes = list(probe_distances(tool))
    controls = {name for name, _ in (*between, *probes) if name.startswith("C-")}
    found: dict[str, Any] = {}
    for what, sizes in (("A_minus_B", between), ("probes_to_closed_form", probes)):
        split = {
            "pairs": [item for item in sizes if item[0] not in controls],
            "controls": [item for item in sizes if item[0] in controls],
        }
        found[what] = {of: largest(items) for of, items in split.items() if items}
    return found


def controls_of(
    registration: dict[str, Any], records: dict[str, dict[str, Any]]
) -> Iterator[tuple[str, dict[str, Any], dict[str, Any]]]:
    """Every control as (name, its record, its registered differences); for C-IF97 in IDAES the
    record is that of the pair (section 6)."""
    registered = registration["controls"]
    for tool, found in records.items():
        for name, record in found.items():
            if record["control"]:
                key = "C-IF97-TESPy" if on_if97(record) else record["control"]
                yield f"{tool} {name}", record, registered[key][record["case"]]
    for case, differences in registered["C-IF97"].items():
        yield f"IDAES C-IF97-{case}", records["IDAES"][case], differences


def compared(
    registration: dict[str, Any], records: dict[str, dict[str, Any]], ours: dict[str, Any]
) -> dict[str, Any]:
    """`comparison.json`: every pair and every control, and the floors of each tool."""
    rules, cases = Rules.of(registration), registration["cases"]
    pairs = {}
    for pair in registration["pairs"]:
        case, found = pair["case"], records[pair["tool"]]
        planted = [r for r in found.values() if r["control"] and r["case"] == case]
        judged = judge_pair(cases[case], found[case], ours[case], planted, rules)
        note = {"note": SHARED_WATER} if pair["tool"] == "TESPy" else {}
        pairs[pair["id"]] = {"case": case, "tool": pair["tool"], **note, **judged}
    controls = {
        name: judge_control(cases[record["case"]], record, ours[record["case"]], sizes, rules)
        for name, record, sizes in controls_of(registration, records)
    }
    return {
        "what": "CMP-R12: the class of every registered pair and control, rules 0 to 4",
        "authority": "docs/derivations/CMP-R12-registration.md, sections 5 to 7 and 15",
        "generator": "scripts/cmp_r12_comparison.py --write",
        "floors": {tool: floors(tool, cases, found) for tool, found in records.items()},
        "pairs": pairs,
        "controls": controls,
    }


def tool_records() -> dict[str, dict[str, Any]]:
    """Tool -> name -> record, of the registered cases and controls."""
    return {
        tool: {
            p.stem: read(p)
            for p in sorted((TOOL / tool.lower()).glob("*.json"))
            if p.stem != "probes"
        }
        for tool in ("IDAES", "TESPy")
    }


def dumps(document: dict[str, Any]) -> str:
    return json.dumps(document, indent=1) + "\n"


def write_ours() -> int:
    import cmp_r12_ours  # noqa: PLC0415 - it imports the whole package and the tests' support

    what = "CMP-R12: this project's values for the six registered cases"
    cases = cmp_r12_ours.values()
    document = {"what": what, "generator": "scripts/cmp_r12_comparison.py --ours", "cases": cases}
    OURS.write_text(dumps(document), encoding="utf-8")
    print({name: (c["outcome"], c["verification"]) for name, c in cases.items()})
    return 0


def summary(document: dict[str, Any]) -> None:
    for name, found in {**document["pairs"], **document["controls"]}.items():
        most = found.get("largest", {"quantity": "-", "in_tolerances": math.nan})
        line = f"{name}: {found['class']}, {most['quantity']} {most['in_tolerances']:.3g} tau"
        sizes = found.get("sizes", {})
        missed = [k for k, size in sizes.items() if not size["met"]]
        print(line + (f"; registered sizes missed: {missed or 'none'}" if sizes else ""))


def write_or_check(check: bool) -> int:
    document = compared(read(REGISTRATION), tool_records(), read(OURS)["cases"])
    if check:
        same = COMPARISON.is_file() and COMPARISON.read_text(encoding="utf-8") == dumps(document)
        print(f"comparison.json {'is' if same else 'IS NOT'} what the committed records give")
        return 0 if same else 1
    COMPARISON.write_text(dumps(document), encoding="utf-8")
    summary(document)
    return 0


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
    registration = read(REGISTRATION)
    limits = Rules.of(registration)
    if probes:
        cases = read(PROBES)["probes"]
        found = {t: read(TOOL / t.lower() / "probes.json")["probes"] for t in ("IDAES", "TESPy")}
    else:
        cases, found = registration["cases"], tool_records()
    for tool, records in found.items():
        for name, record in records.items():
            report(f"{tool} {name}", tool_class(cases[record["case"]], record, limits))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    for name in ("--rules", "--ours", "--write", "--check"):
        mode.add_argument(name, action="store_true")
    parser.add_argument("--probes", action="store_true", help="with --rules: the probes")
    arguments = parser.parse_args()
    if arguments.rules:
        return rules(arguments.probes)
    return write_ours() if arguments.ours else write_or_check(arguments.check)


if __name__ == "__main__":
    raise SystemExit(main())
