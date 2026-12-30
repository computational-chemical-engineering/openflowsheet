"""`std.flash.dynamic` and `std.pid.dynamic`, built in: the example of design note F7-refresh 3.7
from its committed documents, the ways to name the units, what a steady run and a manifest without
its holdups say, and three faults that change a result."""

from __future__ import annotations

import copy
import json
import subprocess
import sys
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).parents[1] / "f7"))

import numpy as np
import pytest
from document_support import (  # type: ignore[import-not-found]
    REVISION,
    SCENARIO,
    bound,
    changed,
    stack,
)
from drum_runs import INTEGRAL, at_rest, drum, drum_run, feed  # type: ignore[import-not-found]
from event_cases import level_loop  # type: ignore[import-not-found]
from loop_support import bdf  # type: ignore[import-not-found]
from registered import chosen, events_of  # type: ignore[import-not-found]

from openflowsheet.application import v2_controllers
from openflowsheet.application.v2_dynamic import DynamicBinding
from openflowsheet.application.v2_dynamic_run import run_problem
from openflowsheet.application.v2_scenario import DynamicRefusedError
from openflowsheet.application.validation import v2_admission
from openflowsheet.dynamic.formula import Integrator
from openflowsheet.dynamic.opening import open_run
from openflowsheet.dynamic.stepper import RunResult, StepSettings, run
from openflowsheet.revision_v2.parse import parse
from openflowsheet.std import flash_dynamic
from openflowsheet.units_v2.differential import closure
from openflowsheet.units_v2.manifest import manifest_problem

ROOT: Final = Path(__file__).resolve().parents[2]
CLI: Final = "import sys; from openflowsheet.application.cli import main; sys.exit(main())"
GIVEN: Final = {i["id"]: i["parameters"] for i in REVISION["instances"]}
#: What the steady controller does not have.
IN_TIME: Final = ("tau_i", "pv_span", "out_bias")


def _started(found: DynamicBinding, x: Mapping[str, float], held: Any = None) -> tuple[Any, Any]:
    given = run_problem(found)
    start = np.array([x[v] for v in given.problem.variable_ids])
    pairs = found.spec.differential_map
    return given, open_run(given.problem, pairs, found.policy.solve, start, held)


def _filled(found: DynamicBinding) -> tuple[Any, Any]:
    """`_started` from the scenario's fills of steam, with a value of its kind for all the rest."""
    guess, held = found.guess, dict(found.spec.initial_condition.values)
    of_kind = {
        "molar_flow": 40.0,
        "specific_enthalpy": guess["drum~x[h]"],
        "pressure": 5.0e5,
        "temperature": 600.0,
    }
    kinds = found.problem.topology.kinds
    x = {v: of_kind.get(kinds[v], 0.0) for v in found.problem.variable_ids} | guess | held
    return _started(found, x, held)


def _run(found: DynamicBinding, h: float, integrator: Integrator | None = None) -> RunResult:
    given, opening = _started(found, at_rest(found))
    settings = StepSettings(h) if integrator is None else StepSettings(h, integrator=integrator)
    result: RunResult = run(given, opening, settings)
    return result


def _end(found: DynamicBinding, result: RunResult) -> tuple[str, str, str]:
    """P in bar, the valve and the level at the end, as the note prints them."""
    last = dict(zip(found.problem.variable_ids, result.rows[-1].x, strict=True))
    return (
        f"{last['drum~x[p]'] / 1e5:.5f}",
        f"{last['LV~s']:.6f}",
        f"{last['drum~x[level]']:.6f}",
    )


# -- the example -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("integrator", "end"),
    [
        (None, ("9.81263", "0.682514", "0.493458")),
        (bdf(2), ("9.81284", "0.679875", "0.493377")),
    ],
    ids=["bdf.fixed1", "order 2"],
)
def test_the_example_runs_to_its_end(
    integrator: Integrator | None, end: tuple[str, str, str]
) -> None:
    """At h = 10 s. Order 2 has the numbers F7-WO6b recorded (`docs/F7_DECISIONS.md`) with the
    tests' own units; those of `bdf.fixed1`, of order 1, are a regression pin and come nearer to
    them with a shorter step (0.681229 and 0.680566 for the valve at 5 s and 2.5 s)."""
    found = bound()
    result = _run(found, 10.0, integrator)
    assert result.end is None and result.rows[-1].t == 1800.0
    assert _end(found, result) == end


# -- the ways to name the units --------------------------------------------------------------------


def _variants() -> tuple[dict[str, Any], dict[str, Any]]:
    """The example with the steady units, and the scenario that puts the dynamic ones in."""
    controller = {k: v for k, v in GIVEN["lic"].items() if k not in IN_TIME}
    pressure_drop = {**GIVEN["drum"]["dp_nominal"], "value": 0.0}
    revision = changed(
        REVISION,
        [
            ("/instances/1/model/id", "std.flash"),
            ("/instances/1/parameters", {"pressure_drop": pressure_drop}),
            ("/instances/2/model/id", "std.pid"),
            ("/instances/2/parameters", controller),
        ],
    )
    added = {"drum": GIVEN["drum"], "lic": {name: GIVEN["lic"][name] for name in IN_TIME}}
    chosen_units = {"drum": "std.flash.dynamic", "lic": "std.pid.dynamic"}
    return revision, {**SCENARIO, "variants": chosen_units, "variant_parameters": added}


def _facts(result: RunResult) -> list[Any]:
    rows = [(row.t, row.order, row.x.tobytes(), row.q.tobytes()) for row in result.rows]
    groups = [(group.t, group.changes) for group in result.groups]
    return [rows, groups, result.end, result.solves, result.ledger_document()]


def test_the_variants_give_the_run_of_the_units_named() -> None:
    revision, scenario = _variants()
    named, selected = bound(), bound(revision, scenario)
    assert named.revision.document["instances"] == selected.revision.document["instances"]
    assert [(c.code, dict(c.params)) for c in selected.notices] == [
        ("variant_parameter_unused", {"instance": "drum", "parameter": "pressure_drop"})
    ]
    assert _facts(_run(named, 10.0)) == _facts(_run(selected, 10.0))


# -- a steady run ----------------------------------------------------------------------------------


def _steady(*names: str) -> list[tuple[str, dict[str, str]]]:
    return [("mode_unsupported", {"mode": "steady", "instance": name}) for name in names]


def test_a_steady_admission_names_the_units_that_run_in_time_only() -> None:
    """Note 3.7: `mode_unsupported(steady, drum)`, before anything is compiled."""
    found = v2_admission(parse(REVISION), stack())
    assert [(c.code, dict(c.params)) for c in found.refusals] == _steady("drum", "lic")
    revision, _ = _variants()
    alone = changed(revision, [("/instances/1", REVISION["instances"][1])])
    found = v2_admission(parse(alone), stack())
    assert [(c.code, dict(c.params)) for c in found.refusals] == _steady("drum")


def _command(*arguments: str) -> tuple[int, str]:
    ended = subprocess.run([sys.executable, "-c", CLI, *arguments], capture_output=True, text=True)
    return ended.returncode, ended.stdout + ended.stderr


def test_a_steady_solve_of_the_example_is_refused(tmp_path: Path) -> None:
    project = str(tmp_path / "plant")
    edits = [
        {"operation": "set", "path": [name], "value": value}
        for name, value in REVISION.items()
        if name not in ("revision_id", "parent_revision")
    ]
    change = {"edits": edits, "expected_revision": None, "idempotency_key": "level-loop"}
    path = tmp_path / "change.json"
    path.write_text(json.dumps({**change, "new_revision_id": "level-loop"}), encoding="utf-8")
    api = ("api", "--project", project)
    assert _command("project", "init", project)[0] == 0
    assert _command(*api, "commit_change", "--json-file", str(path))[0] == 0
    request = json.dumps({"revision_id": "level-loop", "policy_id": "default"})
    code, answer = _command(*api, "solve", "--json", request)
    assert code != 0 and "revision_not_ready" in answer
    assert "mode_unsupported(steady, drum); mode_unsupported(steady, lic)" in answer


# -- what the units refuse -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("instance", "parameter", "value"),
    [
        (1, "volume", 0.0),
        (1, "volume", -2.0),
        (1, "dp_nominal", 0.0),
        (1, "vapor_capacity", -80.0),
        (1, "vapor_opening", 1.5),
        (1, "liquid_opening", -0.1),
        (2, "tau_i", -200.0),
        (2, "gain", 0.0),
    ],
)
def test_a_value_outside_its_domain(instance: int, parameter: str, value: float) -> None:
    where = f"/instances/{instance}/parameters/{parameter}"
    with pytest.raises(DynamicRefusedError) as refused:
        bound(changed(REVISION, [(f"{where}/value", value)]))
    (found,) = refused.value.refusals
    name = ("drum", "lic")[instance - 1]
    assert (found.coded.code, dict(found.coded.params), found.pointer) == (
        "parameter_quantity_invalid",
        {"instance": name, "parameter": parameter},
        where,
    )


@pytest.mark.parametrize("value", [0.0, 1.0])
def test_the_ends_of_a_domain_are_in_it(value: float) -> None:
    where = "/instances/1/parameters/vapor_opening/value"
    assert bound(changed(REVISION, [(where, value)])).problem.parameters[
        "drum~p[vapor_opening]"
    ] == (value)


def _without(member: str, keep: Any) -> dict[str, Any]:
    manifest: dict[str, Any] = copy.deepcopy(dict(flash_dynamic.MANIFEST))
    manifest[member] = [entry for entry in manifest[member] if keep(entry)]
    return manifest


@pytest.mark.parametrize(
    ("manifest", "pointer"),
    [
        (_without("control_volumes", lambda v: False), "/state_points/0/amounts/holdup"),
        (_without("rows", lambda r: r["id"] != "u_hold"), "/internal_variables/6"),
        (
            _without("internal_variables", lambda v: v["field"] != "N"),
            "/rows/0/accumulation/holdup/kind",
        ),
    ],
    ids=["the volume", "the energy balance", "the held amounts"],
)
def test_a_manifest_without_the_drums_holdups(manifest: dict[str, Any], pointer: str) -> None:
    assert manifest_problem(flash_dynamic.MANIFEST) is None
    assert manifest_problem(manifest) == pointer


# -- the integral at a limit (TX-A10) --------------------------------------------------------------


def _off_the_closed_form(h: float = 2.0) -> float:
    """The largest distance of r from its closed form over a step at the limit, order 1 and
    tau_t = tau_i, as a part of what r is there."""
    found = drum(0.2, [feed([5.0], [100.0, 200.0])], 60.0)
    problem, result = drum_run(found, StepSettings(h))
    (up,) = [g for g in result.groups if g.changes]
    assert up.changes[0][2:] == ("tracking", "saturated_high")
    at = problem.variable_ids.index(INTEGRAL)
    rows = [row for row in result.rows if row.t >= up.t]
    pairs = [(a, b) for a, b in zip(rows, rows[1:], strict=False) if b.order > 0]
    # r1 = (r0 + h (limit - bias)/K) / (1 + h/tau_i), whatever the level does
    closed = [(a.x[at] - (b.t - a.t) * 0.25) / (1.0 + (b.t - a.t) / 200.0) for a, b in pairs]
    gaps = [abs(b.x[at] - r) / abs(r) for (_, b), r in zip(pairs, closed, strict=True)]
    return float(max(gaps))


class _Frozen:
    """The rate of an integral that is kept while the output is at its limit."""

    def __init__(self, row: str) -> None:
        self.row, self.kept, self.offset, self.tau_t = row, 0.0, 0.0, float("inf")

    def value(self, declared: float, integral: float) -> float:
        return 0.0


def test_the_integral_follows_the_limit_and_a_frozen_one_does_not(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert _off_the_closed_form() <= 1e-12
    monkeypatch.setattr(v2_controllers._Law, "saturated", lambda self, limit: _Frozen(self.rate))
    assert _off_the_closed_form() > 1e-3


@pytest.mark.parametrize(("rule", "holds"), [("back_calculation", True), ("frozen", False)])
def test_tx_a10_tells_the_frozen_integral(rule: str, holds: bool) -> None:
    """The registered case itself (TX-7B): the level at which the output returns."""
    rtol = 1e-6
    made = chosen(level_loop("TX-7B", rule), 200.0, rtol)
    returned = made.events[1][1]
    m = made.case.problem.variable_ids.index("m")
    level = float(events_of("TX-7B")[1]["at"]["m"])
    assert bool(abs(made.at(returned)[m] - level) <= 100.0 * rtol * 1000.0) is holds


# -- the energy in a closed drum -------------------------------------------------------------------


def _closed_drum() -> tuple[float, float]:
    """Steam in a drum with both valves shut and no feed, 100 kW for 10 s: the internal energy at
    the end less that of the fill, from the steam's own state, and the heat put in."""
    shut = [(f"/instances/1/parameters/{q}_opening/value", 0.0) for q in ("vapor", "liquid")]
    duty = 1.0e5
    revision = changed(
        REVISION, [*shut, ("/specifications/0/value", 0.0), ("/specifications/1/value", duty)]
    )
    revision["instances"] = [i for i in revision["instances"] if i["id"] != "lic"]
    revision["connections"] = [c for c in revision["connections"] if c["kind"] == "material"]
    contents = {"T": 600.0, "P": 1.0e6, "composition": {"H2O": 1.0}}
    start = {"kind": "specified", "fills": [{"instance": "drum", "cv": "cv", **contents}]}
    found = bound(revision, {**SCENARIO, "t_end": 10.0, "inputs": [], "initial_condition": start})
    held = dict(found.spec.initial_condition.values)
    given, opening = _filled(found)
    result = run(given, opening, StepSettings(1.0))
    assert result.end is None
    ids = found.problem.variable_ids
    last = dict(zip(ids, result.rows[-1].x, strict=True))
    amount, energy = held
    assert last[amount] == held[amount]
    inputs = (last[amount], last["drum~x[h]"], last["drum~x[p]"])
    at = found.problem.model.evaluate("drum#contents", inputs)
    enthalpy = sum(sum(n) * h for n, h in zip(at.phase_amounts, at.phase_enthalpies, strict=True))
    return enthalpy - 2.0 * last["drum~x[p]"] - held[energy], 10.0 * duty


def _as_enthalpy(at: Any) -> Iterator[Any]:
    """The closures of a drum whose U column is closed as the enthalpy of the contents."""
    held = flash_dynamic._held
    yield closure("energy_state", lambda x, o, p, a: x[at.energy] - held(o, "h"), "energy")
    yield closure("volume_state", lambda x, o, p, a: p[at.volume] - held(o, "v"), "volume")


def test_a_closed_drum_holds_an_internal_energy(monkeypatch: pytest.MonkeyPatch) -> None:
    gained, heat = _closed_drum()
    assert gained == pytest.approx(heat, rel=1e-8)
    monkeypatch.setattr(flash_dynamic, "_closures", _as_enthalpy)
    gained, heat = _closed_drum()
    assert abs(gained - heat) > 0.1 * heat


# -- two drums -------------------------------------------------------------------------------------


def _named(entry: Mapping[str, Any], name: str, **members: Any) -> dict[str, Any]:
    return {**copy.deepcopy(dict(entry)), "id": name, **members}


def _two_drums(inlet: str) -> dict[str, Any]:
    """Steam from one drum into another, whose outlets are at 5 bar; nothing gives the pressure of
    the stream between them."""
    revision: dict[str, Any] = changed(REVISION, [("/instances/0/parameters/t_spec/value", 600.0)])
    units = {i["id"]: i for i in revision["instances"]}
    streams = {c["id"]: c for c in revision["connections"]}
    given = {s["id"]: s for s in revision["specifications"]}
    second = _named(units["drum"], "second")
    second["parameters"]["inlet_pressure"] = inlet
    sinks = [_named(units["sl"], name) for name in ("sv2", "sl2")]
    revision["instances"] = [units["feed"], units["drum"], second, units["sl"], *sinks]

    def stream(name: str, port: str, sink: str) -> dict[str, Any]:
        ends = {
            "from": {"instance": "second", "port": port},
            "to": {"instance": sink, "port": "inlet"},
        }
        return _named(streams["V"], name, **ends)

    between = _named(streams["V"], "V", to={"instance": "second", "port": "inlet"})
    outlets = [stream("V2", "vapor", "sv2"), stream("L2", "liquid", "sl2")]
    revision["connections"] = [streams["I"], between, streams["L"], *outlets]

    def specified(name: str, like: str, target: str, **members: Any) -> dict[str, Any]:
        return _named(given[like], name, target={"variable": target}, **members)

    revision["specifications"] = [
        given["n_feed"],
        {**given["q_drum"], "value": 0.0},
        given["p_liq"],
        specified("q_second", "q_drum", "second~Q[duty]", value=0.0),
        specified("p_vap2", "p_vap", "V2~P"),
        specified("p_liq2", "p_vap", "L2~P"),
    ]
    return revision


def test_a_second_drum_is_the_first_ones_back_pressure() -> None:
    """Note 3.7, `inlet_pressure: vessel`: P_in - P = 0 closes the stream between the drums."""

    def fill(name: str, pressure: float) -> dict[str, Any]:
        contents = {"T": 600.0, "P": pressure, "composition": {"H2O": 1.0}}
        return {"instance": name, "cv": "cv", **contents}

    start = {"kind": "specified", "fills": [fill("drum", 1.2e6), fill("second", 0.8e6)]}
    scenario = {**SCENARIO, "t_end": 5.0, "inputs": [], "initial_condition": start}
    found = bound(_two_drums("vessel"), scenario)
    given, opening = _filled(found)
    result = run(given, opening, StepSettings(0.5))
    assert result.end is None
    ids = found.problem.variable_ids
    assert "second.p_inlet" in found.problem.row_ids and "drum.p_inlet" not in found.problem.row_ids
    p1, p2, between, flow = (
        np.array([row.x[ids.index(name)] for row in result.rows])
        for name in ("drum~x[p]", "second~x[p]", "V~P", "V@mixed~n[H2O]")
    )
    assert between == pytest.approx(p2, rel=1e-12)
    assert flow == pytest.approx(40.0 * (p1 - p2) / 5.0e5, rel=1e-9)
    for entry in result.ledger_document()["balances"]:
        assert abs(entry["closure"]) <= 1e-12 * entry["throughput"]


# -- a controller of a quantity with a unit --------------------------------------------------------


def test_a_controller_takes_the_kinds_of_its_ports() -> None:
    """The drum's pressure held by its vapour valve: sp and pv_span are pressures."""
    pascal = GIVEN["drum"]["dp_nominal"]
    where = "/instances/2/parameters"
    pressure = {"quantity_kind": "pressure", "from": {"probe": {"variable": "drum~x[p]"}}}
    revision = changed(
        REVISION,
        [
            (f"{where}/sp", {**pascal, "value": 1.0e6}),
            (f"{where}/pv_span", {**pascal, "value": 1.0e6}),
            ("/connections/3", {**REVISION["connections"][3], **pressure}),
            ("/connections/4/to/parameter", "vapor_opening"),
        ],
    )
    found = bound(revision, {**SCENARIO, "t_end": 120.0})
    kinds = found.problem.topology.kinds
    assert kinds["lic~r[i]"] == "integral(pressure)" and kinds["LT~s"] == "pressure"
    state = {**at_rest(found), "LT~s": 1.0e6}
    held = {pair.column: state[pair.column] for pair in found.spec.differential_map}
    given, opening = _started(found, state, held)
    result = run(given, opening, StepSettings(5.0))
    ids = found.problem.variable_ids
    p, valve = (np.array([r.x[ids.index(n)] for r in result.rows]) for n in ("drum~x[p]", "LV~s"))
    assert result.end is None
    # the colder feed at 60 s lowers the pressure, and the valve closes to hold it
    assert p[-1] < 1.0e6 and valve[-1] < 0.5
