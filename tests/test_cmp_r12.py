"""CMP-R12: the registered comparisons of a steam cycle and of equilibrium reactors
(`docs/derivations/CMP-R12-registration.md`, section 10 with Amendment 1). Each test names its
assertion. No test runs a tool."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import math
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

import pytest
import yaml

ROOT: Final = Path(__file__).resolve().parents[1]
SCRIPTS: Final = ("cmp_r12_idaes.py", "cmp_r12_tespy.py", "cmp_r12_tool_common.py")


def _comparison() -> Any:
    path = ROOT / "scripts" / "cmp_r12_comparison.py"
    spec = importlib.util.spec_from_file_location("cmp_r12_comparison", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


CMP: Final = _comparison()
REGISTRATION: Final = json.loads(CMP.REGISTRATION.read_text(encoding="utf-8"))
RULES: Final = CMP.Rules.of(REGISTRATION)
LIMITS: Final = RULES.limits
R_GAS: Final = 8.31446261815324


def _record(tool: str, name: str) -> dict[str, Any]:
    found: dict[str, Any] = json.loads((CMP.TOOL / tool / f"{name}.json").read_text("utf-8"))
    return found


def _case(record: dict[str, Any]) -> dict[str, Any]:
    found: dict[str, Any] = copy.deepcopy(REGISTRATION["cases"][record["case"]])
    return found


REGISTERED: Final = tuple(
    (tool, path.stem)
    for tool in ("idaes", "tespy")
    for path in sorted((CMP.TOOL / tool).glob("*.json"))
    if path.stem != "probes"
)


# -- CMP.A2 ----------------------------------------------------------------------------------------


#: The two case files, and what the scripts write.
MAY_NAME: Final = {"r12_inputs.json", "r12_probes.json", "probes.json", "{key}.json"}


def _reads_an_expectation(text: str) -> list[str]:
    forbidden = ("r12_registration", "x13_reference", "thermal_reference", "fb04/reference")
    found = [word for word in forbidden if word in text]
    imports = re.findall(r"^\s*(?:from|import)\s+(openflowsheet)\b", text, re.MULTILINE)
    files = set(re.findall(r'"([^"/]+\.(?:json|yaml))"', text))
    return found + imports + sorted(files - MAY_NAME)


@pytest.mark.parametrize("name", SCRIPTS)
def test_a2_a_tool_script_sees_no_expectation(name: str) -> None:
    text = (ROOT / "scripts" / name).read_text(encoding="utf-8")
    assert _reads_an_expectation(text) == []
    for planted in (
        'X = ROOT / "r12_registration.json"',
        "from openflowsheet.thermo import iapws95",
        'X = ROOT / "ours.json"',
    ):
        assert _reads_an_expectation(f"{text}\n{planted}\n"), planted


# -- CMP.A6 ----------------------------------------------------------------------------------------


def test_a6_every_registered_record_is_there() -> None:
    water, reactors = ("TH-C1", "FB-04"), ("EQ3", "AD2", "AD1", "EQ4")
    idaes = {*water, *reactors, "C-PUMP-TH-C1", *(f"C-PHI-{name}" for name in reactors)}
    tespy = {*water, *(f"C-IF97-{name}" for name in water)}
    assert set(REGISTERED) == {("idaes", n) for n in idaes} | {("tespy", n) for n in tespy}


@pytest.mark.parametrize(("tool", "name"), REGISTERED)
def test_a6_every_registered_record_passes_rules_0_to_2d(tool: str, name: str) -> None:
    record = _record(tool, name)
    found = CMP.tool_class(_case(record), record, RULES)
    assert (found["class"], found["rule"]) == (None, None)


@pytest.mark.parametrize(("tool", "name"), REGISTERED)
def test_a6_every_registered_record_is_of_this_case_file_and_settings(tool: str, name: str) -> None:
    record = _record(tool, name)
    inputs = ROOT / "benchmarks" / "cmp" / "r12_inputs.json"
    assert record["case_file_sha256"] == hashlib.sha256(inputs.read_bytes()).hexdigest()
    registered = REGISTRATION["settings"][record["tool"]]
    registered = registered.get(record["row"], registered)
    assert {label: run["setting"] for label, run in record["runs"].items()} == registered


@pytest.mark.parametrize("name", [name for tool, name in REGISTERED if tool == "idaes"])
def test_a6_no_floor_of_idaes_is_void(name: str) -> None:
    """R 5: IDAES's check is void when both settings end at the same bits; A1.2 names TESPy."""
    record = _record("idaes", name)
    assert any(CMP.floor(_case(record), record).values())


def _raw_of(run: dict[str, Any], quantity: str) -> float | None:
    """The raw number that a compared quantity repeats, if the record has it."""
    raw, streams = run["raw"], run["raw"]["streams"]
    if quantity == "Q":
        return float(raw["Q"])
    if quantity.startswith("beta_"):
        return float(streams[f"{quantity.split('_')[1]}.out"]["x"])
    if quantity == "efficiency":  # of the powers, which rule 2d ties to the streams
        w = run["quantities"]
        return float((-w["W_turbine"] - w["W_pump"]) / w["Q_boiler"])
    if quantity.startswith("n_"):
        return float(streams["out"]["flow"][quantity.removeprefix("n_")])
    if quantity.startswith("T_"):
        unit = quantity.removeprefix("T_").removesuffix("_outlet")
        return float(streams["out" if quantity == "T_outlet" else f"{unit}.out"]["T"])
    return None


@pytest.mark.parametrize(("tool", "name"), REGISTERED)
def test_the_compared_quantities_are_those_of_the_checked_streams(tool: str, name: str) -> None:
    """Rules 2c and 2d read the streams, rule 4 the quantities: one and the same number."""
    record = _record(tool, name)
    for run in record["runs"].values():
        assert set(run["quantities"]) == set(_case(record)["tolerance"])
        for k, x in run["quantities"].items():
            assert _raw_of(run, k) in (None, x), k


# -- CMP.A10: each limit at 0.5 and 2 times itself on mutated copies -------------------------------

Mutation = Callable[[dict[str, Any], dict[str, Any], float], None]


def _run(record: dict[str, Any]) -> dict[str, Any]:
    found: dict[str, Any] = record["runs"]["A"]
    return found


def _flow(record: dict[str, Any], case: dict[str, Any], off: float) -> None:
    _run(record)["raw"]["streams"]["turbine.in"]["flow"] *= 1 + off


def _pressure(record: dict[str, Any], case: dict[str, Any], off: float) -> None:
    _run(record)["raw"]["streams"]["turbine.in"]["P"] += off


def _temperature(record: dict[str, Any], case: dict[str, Any], off: float) -> None:
    streams = _run(record)["raw"]["streams"]
    streams["in" if case["kind"] == "reactor" else "turbine.in"]["T"] += off


def _h_s(record: dict[str, Any], case: dict[str, Any], off: float) -> None:
    """The isentropic enthalpy enters nothing but the power recomputed from it."""
    raw = _run(record)["raw"]
    watt = off * float(case["tolerance"]["W_turbine"])
    eta = float(case["inputs"].get("eta", case["inputs"].get("eta_turbine")))
    raw["h_s"]["turbine"] += watt / (raw["streams"]["turbine.in"]["flow"] * eta)


def _condensate(record: dict[str, Any], case: dict[str, Any], off: float) -> None:
    raw = _run(record)["raw"]
    raw["h_liquid_sat"] += off / raw["streams"]["condenser.out"]["flow"]


def _duty(record: dict[str, Any], case: dict[str, Any], off: float) -> None:
    _run(record)["raw"]["Q"] += off


def _boiler(record: dict[str, Any], case: dict[str, Any], off: float) -> None:
    _run(record)["quantities"]["Q_boiler"] += off


def _outlet(record: dict[str, Any], case: dict[str, Any], off: float) -> None:
    outlet = _run(record)["raw"]["streams"]["turbine.out"]
    outlet["h"] += off / outlet["flow"]


def _argon(record: dict[str, Any], case: dict[str, Any], off: float) -> None:
    feed = math.fsum(map(float, case["feed"]))
    _run(record)["raw"]["streams"]["out"]["flow"]["Ar"] += off * feed


def _chemical_potential(record: dict[str, Any], case: dict[str, Any], off: float) -> None:
    raw = _run(record)["raw"]
    raw["g"]["CO"] += off * R_GAS * raw["streams"]["out"]["T"]


def _setting_b(record: dict[str, Any], case: dict[str, Any], off: float) -> None:
    k, tau = next((k, tau) for k, tau in case["tolerance"].items() if k.startswith("T_"))
    record["runs"]["B"]["quantities"][k] = _run(record)["quantities"][k] + off * float(tau)


#: Limit -> the records that carry its mutation, the mutation, the rule, and the check's name.
MUTATIONS: Final[dict[str, tuple[tuple[tuple[str, str], ...], Mutation, str, str]]] = {
    "flow, relative": (
        (("idaes", "TH-C1"), ("tespy", "FB-04")), _flow, "2c", "flow turbine.in",
    ),
    "pressure, Pa": ((("idaes", "TH-C1"), ("tespy", "FB-04")), _pressure, "2c", "P turbine.in"),
    "given temperature, K": (
        (("idaes", "FB-04"), ("tespy", "FB-04"), ("tespy", "C-IF97-FB-04"), ("idaes", "EQ4")),
        _temperature, "2c", "T ",
    ),
    "power of a machine, in tolerances": (
        (("idaes", "TH-C1"), ("tespy", "TH-C1"), ("tespy", "FB-04")), _h_s, "2c", "power turbine",
    ),
    "saturation of the condensate, W": (
        (("idaes", "TH-C1"), ("tespy", "TH-C1")), _condensate, "2c", "saturation",
    ),
    "adiabatic Q, W": ((("idaes", "AD1"), ("idaes", "AD2")), _duty, "2c", "adiabatic Q"),
    "energy of the cycle, W": (
        (("idaes", "TH-C1"), ("tespy", "TH-C1")), _boiler, "2d", "energy boiler",
    ),
    "energy of the turbine, W": (
        (("idaes", "FB-04"), ("tespy", "FB-04")), _outlet, "2d", "energy turbine",
    ),
    "energy of a reactor, W": ((("idaes", "EQ3"), ("idaes", "EQ4")), _duty, "2d", "energy, W"),
    "element, of the total feed": ((("idaes", "EQ4"),), _argon, "2d", "element Ar"),
    "affinity over RT": (
        (("idaes", "EQ3"), ("idaes", "AD1")), _chemical_potential, "2d", "equilibrium of",
    ),
    "|A - B|, in tolerances": (
        (("idaes", "TH-C1"), ("tespy", "TH-C1"), ("idaes", "AD2")), _setting_b, "2d", "|A - B| of",
    ),
}  # fmt: skip


def test_a10_every_limit_has_a_mutated_copy() -> None:
    assert set(MUTATIONS) == set(LIMITS)


@pytest.mark.parametrize(
    ("limit", "tool", "name"),
    [(limit, *where) for limit, found in MUTATIONS.items() for where in found[0]],
)
def test_a10_rules_2c_and_2d_at_half_and_twice_the_limit(limit: str, tool: str, name: str) -> None:
    _, mutate, rule, what = MUTATIONS[limit]
    below, above = _record(tool, name), _record(tool, name)
    case = _case(below)
    mutate(below, case, 0.5 * LIMITS[limit])
    assert CMP.tool_class(case, below, RULES)["class"] is None
    mutate(above, case, 2 * LIMITS[limit])
    found = CMP.tool_class(case, above, RULES)
    reason = {"2c": "semantics", "2d": "reference_accuracy"}[rule]
    assert found["rule"] == rule and found["class"].startswith(f"NOT_COMPARABLE({reason}: ")
    assert any(what in item["what"] for item in found["broken"])


@pytest.mark.parametrize("name", ["C-IF97-TH-C1", "C-IF97-FB-04"])
def test_a10_if97_read_back_at_the_given_temperature_is_refused(name: str) -> None:
    """A1.1: a control that ran on `water` by mistake has T_record = T_given."""
    record = _record("tespy", name)
    case = _case(record)
    given = {"turbine.in": "T_in", "pump.in": "T_feed", "boiler.out": "T_boiler"}
    for run in record["runs"].values():
        for stream, key in given.items():
            if key in case["inputs"]:
                run["raw"]["streams"][stream]["T"] = float(case["inputs"][key])
    found = CMP.tool_class(case, record, RULES)
    assert found["rule"] == "2c" and found["class"].startswith("NOT_COMPARABLE(semantics: A: T ")
    assert all(item["value"] > 20 * item["limit"] for item in found["broken"])


def _history(record: dict[str, Any], first: float, entries: int) -> dict[str, Any]:
    record["runs"]["B"]["residual_history"] = [first, *[0.0] * (entries - 1)]
    return record


@pytest.mark.parametrize("name", ["TH-C1", "FB-04"])
def test_a10_a_floor_that_did_not_iterate_is_void(name: str) -> None:
    """A1.2: |A - B| = 0 counts only if `B` began away from the solution and went on."""
    record = _record("tespy", name)
    case, first = _case(record), RULES.first_residual
    assert not any(CMP.floor(case, record).values())
    for begin, entries, void in (
        (0.0, 10, True), (0.5 * first, 10, True), (2 * first, 9, True), (2 * first, 10, False),
        (math.nan, 10, True),
    ):  # fmt: skip
        found = CMP.tool_class(case, _history(record, begin, entries), RULES)
        expected = "NOT_COMPARABLE(reference_accuracy: void floor)" if void else None
        assert found["class"] == expected, (begin, entries)
    record["runs"]["B"]["quantities"]["T_turbine_outlet"] += 1e-9
    assert CMP.tool_class(case, _history(record, 0.0, 10), RULES)["class"] is None


@pytest.mark.parametrize(("tool", "name"), [("idaes", "AD2"), ("tespy", "TH-C1")])
@pytest.mark.parametrize("value", [math.nan, "nan"])
def test_a10_one_nan_is_no_convergence(tool: str, name: str, value: Any) -> None:
    for place in ("quantities", "raw"):
        record = _record(tool, name)
        run = record["runs"]["B"]
        if place == "raw":
            next(iter(run["raw"]["streams"].values()))["T"] = value
        else:
            run["quantities"][next(iter(run["quantities"]))] = value
        found = CMP.tool_class(_case(record), record, RULES)
        assert (found["rule"], found["class"]) == ("2", "NOT_COMPARABLE(no_convergence)")


def test_a10_rules_1_and_2_by_what_the_tool_said() -> None:
    record = _record("tespy", "FB-04")
    record["runs"]["A"]["status"] = 1  # "some results violate physical limits"
    assert CMP.tool_class(_case(record), record, RULES)["rule"] == "2"
    record = _record("idaes", "FB-04")
    record["runs"]["A"]["dof"] = 1
    assert CMP.tool_class(_case(record), record, RULES)["rule"] == "2"
    record = _record("idaes", "FB-04")
    record["fingerprint"]["ipopt_sha256"] = "0" * 64
    assert CMP.tool_class(_case(record), record, RULES)["rule"] == "1"


# -- CMP.A10: rules 3 and 4. The expectation here is the record itself, so that these tests compute
# no difference between a tool and the registered expectation -------------------------------------


def _closed(tool: str, name: str) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """A record, its case with the record's numbers as expectation, and "ours" equal to them."""
    record = _record(tool, name)
    case = _case(record)
    numbers = dict(_run(record)["quantities"])
    case["expected"] = {k: repr(x) for k, x in numbers.items()}
    ours = {"outcome": "CONVERGED", "verification": "VERIFIED", "quantities": numbers}
    return record, case, ours


PAIRS: Final = tuple((p["tool"].lower(), p["case"]) for p in REGISTRATION["pairs"])


@pytest.mark.parametrize(("tool", "name"), PAIRS)
def test_a10_rule_4_at_half_and_twice_the_tolerance(tool: str, name: str) -> None:
    for k, tau in REGISTRATION["cases"][name]["tolerance"].items():
        for factor in (0.5, -0.5, 2, -2):
            expected = "AGREE" if abs(factor) < 1 else "DISAGREE"
            record, case, ours = _closed(tool, name)
            ours["quantities"][k] += factor * float(tau)
            case["expected"][k] = repr(ours["quantities"][k])
            found = CMP.judge_pair(case, record, ours, [], RULES)
            assert (found["rule"], found["class"]) == ("4", expected), (k, factor)
            assert found["largest"]["quantity"] == k
            assert found["largest"]["in_tolerances"] == pytest.approx(abs(factor), rel=1e-3)


@pytest.mark.parametrize(("tool", "name"), PAIRS)
def test_a10_rule_3_at_half_and_twice_its_limit(tool: str, name: str) -> None:
    for k, tau in REGISTRATION["cases"][name]["tolerance"].items():
        for factor, rule in ((0.5, "4"), (2, "3")):
            record, case, ours = _closed(tool, name)
            ours["quantities"][k] += factor * 0.1 * float(tau)
            assert CMP.judge_pair(case, record, ours, [], RULES)["rule"] == rule, (k, factor)


@pytest.mark.parametrize("key", ["outcome", "verification"])
def test_a10_rule_3_needs_our_own_verifier(key: str) -> None:
    record, case, ours = _closed("idaes", "EQ3")
    ours[key] = "NOT_CHECKED"
    found = CMP.judge_pair(case, record, ours, [], RULES)
    assert (found["rule"], found["class"]) == ("3", "NOT_COMPARABLE(ours_not_verified)")


def test_a_control_that_is_not_comparable_takes_the_pair_with_it() -> None:
    record, case, ours = _closed("tespy", "FB-04")
    control = _record("tespy", "C-IF97-FB-04")
    assert CMP.judge_pair(case, record, ours, [control], RULES)["class"] == "AGREE"
    _run(control)["status"] = 3
    found = CMP.judge_pair(case, record, ours, [control], RULES)
    assert found["class"] == "NOT_COMPARABLE(control)"


CONTROLS: Final = {
    name: (record, registered)
    for name, record, registered in CMP.controls_of(REGISTRATION, CMP.tool_records())
}


@pytest.mark.parametrize("name", sorted(CONTROLS))
def test_a9_a_size_that_is_off_by_twice_its_allowed_error_is_not_met(name: str) -> None:
    record, registered = CONTROLS[name]
    case, tool = _case(record), _run(record)["quantities"]
    sign = -1 if record["control"] is None else 1
    as_recorded = CMP.sizes_met(case, registered, tool, sign)
    for k, size in as_recorded.items():
        assert size["met"], k
        moved = {**tool, k: tool[k] + 2 * size["allowed_error"]}
        assert not CMP.sizes_met(case, registered, moved, sign)[k]["met"], k


def test_a10_a_failed_control_record_reaches_its_pair_in_the_comparison() -> None:
    records = CMP.tool_records()
    _run(records["TESPy"]["C-IF97-FB-04"])["status"] = 3
    pairs = CMP.compared(REGISTRATION, records, OURS)["pairs"]
    for name, found in pairs.items():
        failed = name == "R1-FB-04-TESPy"
        assert found["class"] == ("NOT_COMPARABLE(control)" if failed else "AGREE"), name


def test_a10_a_control_needs_our_own_verifier_too() -> None:
    """Rule 3, which only the substituted C-IF97 of IDAES leaves out (section 7)."""
    ours = {name: {**found, "verification": "NOT_CHECKED"} for name, found in OURS.items()}
    controls = CMP.compared(REGISTRATION, CMP.tool_records(), ours)["controls"]
    for name, found in controls.items():
        substituted = CONTROLS[name][0]["control"] is None
        assert found["rule"] == ("4" if substituted else "3"), name


def test_a9_only_the_registered_quantities_of_if97_in_tespy_count() -> None:
    """A1.1: an IF97 run that is off in T after the pump alone is an AGREE, not a DISAGREE."""
    registered = REGISTRATION["controls"]["C-IF97-TESPy"]["TH-C1"]
    for k, expected in (("T_pump_outlet", "AGREE"), ("W_turbine", "DISAGREE")):
        record, case, ours = _closed("tespy", "C-IF97-TH-C1")
        ours["quantities"][k] += 50 * float(case["tolerance"][k])
        case["expected"][k] = repr(ours["quantities"][k])
        found = CMP.judge_control(case, record, ours, registered, RULES)
        assert found["class"] == expected
        assert set(found["judged"]) == set(registered)


# -- CMP.A1, A3, A5 --------------------------------------------------------------------------------


def test_a1_and_a11_the_generator_checks_are_listed() -> None:
    listed = yaml.safe_load((ROOT / "scripts" / "generator_checks.yaml").read_text("utf-8"))
    argv = {check["id"]: check["argv"] for check in listed["checks"]}
    generator = "docs/derivations/scripts/cmp_r12_reference.py"
    assert argv["cmp_r12_reference"] == ["python", generator, "--check"]
    assert argv["cmp_r12_comparison"] == ["python", "scripts/cmp_r12_comparison.py", "--check"]


@pytest.mark.parametrize("tool", ["IDAES", "TESPy"])
def test_a3_the_probes_are_within_a_tenth_of_a_tolerance(tool: str) -> None:
    distances = list(CMP.probe_distances(tool))
    assert distances
    assert all(x <= 0.1 for _, sizes in distances for x in sizes.values())


def _git(*arguments: str) -> str:
    found = subprocess.run(
        ["git", *arguments], cwd=ROOT, capture_output=True, text=True, check=False
    )
    if found.returncode:
        pytest.fail(f"CMP.A5 needs the git history: git {' '.join(arguments)}: {found.stderr}")
    return found.stdout.strip()


def _first(path: str) -> str:
    """The commit that added the file."""
    commits = _git("log", "--diff-filter=A", "--format=%H", "--", path).split()
    assert commits, f"CMP.A5 needs the git history: no commit adds {path}"
    return commits[-1]


def test_a5_registration_then_tool_run_then_comparison() -> None:
    assert _git("rev-parse", "--is-shallow-repository") == "false", "CMP.A5 needs the history"
    document = "docs/derivations/CMP-R12-registration.md"
    numbers = "benchmarks/cmp/r12_registration.json"
    registered = _first(document)
    compared = _first("evidence/CMP-R12/comparison.json")
    for tool, name in REGISTERED:
        ran = _first(f"evidence/CMP-R12/tool/{tool}/{name}.json")
        assert len({registered, ran, compared}) == 3
        _git("merge-base", "--is-ancestor", registered, ran)
        _git("merge-base", "--is-ancestor", ran, compared)
    changes = _git("log", "--format=%H", f"{registered}..{compared}", "--", numbers).split()
    for commit in changes:  # by an amendment of the document only
        assert document in _git("show", "--name-only", "--format=", commit).splitlines()


# -- CMP.A7 to A9, A11: our values and the comparison ----------------------------------------------

OURS: Final = json.loads(CMP.OURS.read_text(encoding="utf-8"))["cases"]
COMPARISON: Final = json.loads(CMP.COMPARISON.read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", sorted(REGISTRATION["cases"]))
def test_a7_ours_is_verified_and_at_the_expectation(name: str) -> None:
    assert set(OURS[name]["quantities"]) == set(REGISTRATION["cases"][name]["tolerance"])
    assert CMP.our_class(REGISTRATION["cases"][name], OURS[name]) is None


def test_a7_a_live_solve_of_ours_gives_the_same_classes() -> None:
    """Floats of a live solve are compared by class only."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import cmp_r12_ours  # type: ignore[import-not-found]  # noqa: PLC0415

    live = CMP.compared(REGISTRATION, CMP.tool_records(), cmp_r12_ours.values())
    for block in ("pairs", "controls"):
        classes = {name: found["class"] for name, found in live[block].items()}
        assert classes == {name: found["class"] for name, found in COMPARISON[block].items()}


def test_a8_the_class_of_each_pair() -> None:
    classes = {name: (found["rule"], found["class"]) for name, found in COMPARISON["pairs"].items()}
    assert classes == {pair["id"]: ("4", "AGREE") for pair in REGISTRATION["pairs"]}
    for found in COMPARISON["pairs"].values():
        assert found["largest"]["in_tolerances"] <= 1.0
        assert found.get("note") == (CMP.SHARED_WATER if found["tool"] == "TESPy" else None)


def test_a9_every_control_disagrees_with_its_registered_size() -> None:
    assert set(COMPARISON["controls"]) == {
        *(f"IDAES C-PHI-{name}" for name in ("EQ3", "AD2", "AD1", "EQ4")),
        "IDAES C-PUMP-TH-C1",
        *(f"{tool} C-IF97-{name}" for tool in ("IDAES", "TESPy") for name in ("TH-C1", "FB-04")),
    }
    for name, found in COMPARISON["controls"].items():
        assert (found["rule"], found["class"]) == ("4", "DISAGREE"), name
        assert found["sizes"] and all(size["met"] for size in found["sizes"].values()), name


def test_a11_the_comparison_is_what_the_committed_records_give() -> None:
    found = CMP.dumps(CMP.compared(REGISTRATION, CMP.tool_records(), OURS))
    assert found == CMP.COMPARISON.read_text(encoding="utf-8")


# -- CMP.A13 ---------------------------------------------------------------------------------------


def test_a13_the_census_has_one_comparison_per_agree() -> None:
    census = yaml.safe_load((ROOT / "benchmarks" / "case-census.yaml").read_text("utf-8"))
    source = CMP.COMPARISON.relative_to(ROOT).as_posix()
    lines = CMP.COMPARISON.read_text(encoding="utf-8").splitlines()
    booked = {
        (row["id"], item["implementation"]): (row["status"], item["verdict"], item["source"])
        for row in census["rows"]
        for item in row.get("comparisons", [])
        if item["source"].startswith(source)
    }
    agreeing = {
        (found["case"], found["tool"]): name
        for name, found in COMPARISON["pairs"].items()
        if found["class"] == "AGREE"
    }
    assert set(booked) == set(agreeing)
    for pair, (status, verdict, where) in booked.items():
        assert (status, verdict) == ("counted", "AGREE")
        assert f'"{agreeing[pair]}": {{' in lines[int(where.rpartition(":")[2]) - 1]
