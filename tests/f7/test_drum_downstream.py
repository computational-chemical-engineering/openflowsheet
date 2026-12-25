"""A unit behind a drum's liquid outlet, from no flow: the liquid appears in a `valve_void` drum of
water, and its outlet feeds a heater (rulings R3, section 1, "Not covered")."""

from __future__ import annotations

from typing import Any

import numpy as np
import pytest
from cubic_drum import DRUM
from document_support import REVISION, SCENARIO, bound, changed
from loop_support import over_limit

from openflowsheet.application.v2_dynamic_run import run_problem
from openflowsheet.dynamic.opening import OpeningFailedError, open_run
from openflowsheet.dynamic.stepper import RunResult, StepSettings, run

#: The steam that fills the drum and feeds it, K and Pa, and the pressure behind the outlets.
STEAM, BEHIND = (480.0, 8.0e5), 5.0e5
FEED, COOLING = 10.0, -3.0e5


def _parameter(value: float, like: Any) -> Any:
    return {**like, "value": value, "meaning": "none"}


def _revision(duty: float) -> dict[str, Any]:
    """The level loop's documents without the controller: the liquid valve is `valve_void` and half
    open, and a heater with `duty` is between it and its sink."""
    found: dict[str, Any] = changed(REVISION, ())
    drum = found["instances"][1]["parameters"]
    heater = {
        **found["instances"][3],
        "id": "heater",
        "model": {"id": "std.heater", "version": "1.0.0", "artifact_ref": None},
        "semantic_role": "heater",
        "parameters": {"pressure_drop": _parameter(0.0, drum["dp_nominal"])},
    }
    found["instances"] = [i for i in found["instances"] if i["id"] != "lic"] + [heater]
    streams = [c for c in found["connections"] if c["kind"] == "material"]
    (liquid,) = [c for c in streams if c["id"] == "L"]
    out = {**liquid, "id": "O", "from": {"instance": "heater", "port": "outlet"}}
    liquid["to"] = {"instance": "heater", "port": "inlet"}
    found["connections"] = [*streams, out]
    specifications = {s["id"]: s for s in found["specifications"]}
    specifications["n_feed"]["value"] = FEED
    specifications["q_drum"]["value"] = 0.0
    specifications["p_liq"]["target"] = {"variable": "O~P"}
    heated = {"id": "q_heater", "target": {"variable": "heater~Q[duty]"}, "value": duty}
    found["specifications"].append({**specifications["q_drum"], **heated})
    result: dict[str, Any] = changed(
        found,
        [
            ("/instances/0/parameters/t_spec/value", STEAM[0]),
            ("/instances/0/parameters/p_spec/value", STEAM[1]),
            (f"{DRUM}/volume/value", 0.2),
            (f"{DRUM}/dp_nominal/value", STEAM[1] - BEHIND),
            (f"{DRUM}/vapor_capacity/value", 2.0 * FEED),
            (f"{DRUM}/liquid_outlet", "valve_void"),
        ],
    )
    return result


def _run(duty: float, t_end: float, h: float) -> tuple[Any, RunResult]:
    composition = {"H2O": 1.0}
    fill = {
        "instance": "drum",
        "cv": "cv",
        "T": STEAM[0],
        "P": STEAM[1],
        "composition": composition,
    }
    cooled = {"kind": "piecewise_constant", "times": [1.0], "values": [0.0, COOLING]}
    scenario = changed(
        SCENARIO,
        [
            ("/t_end", t_end),
            ("/inputs", [{"target": {"specification": "q_drum"}, "trajectory": cooled}]),
            ("/initial_condition", {"kind": "specified", "fills": [fill]}),
        ],
    )
    found = bound(_revision(duty), scenario)
    given = run_problem(found)
    problem: Any = given.problem
    held = dict(found.spec.initial_condition.values)
    start = {v: 0.0 for v in problem.variable_ids} | held | dict(found.guess)
    start |= {s.target: float(s.value) for s in problem.topology.specifications}
    h_start = start["drum~x[h]"]
    start["feed~x[feed_t]"] = STEAM[0]
    start |= dict.fromkeys(("I~h", "V~h", "L~h", "O~h"), h_start) | {"I~P": STEAM[1], "L~P": BEHIND}
    x = np.array([start[v] for v in problem.variable_ids])
    opening = open_run(problem, found.spec.differential_map, found.policy.solve, x, held)
    return problem, run(given, opening, StepSettings(h))


def test_a_dormant_heater_wakes_when_the_liquid_appears() -> None:
    """The heater's form ends within tau_loc of the liquid's event, by bisection, and from there on
    it carries what the drum's liquid outlet gives."""
    problem, result = _run(0.0, 6.0, 1.0)
    assert result.end is None and result.rows[-1].t == 6.0
    born, woken = [r for r in result.groups if r.changes]
    assert born.changes == (
        ("phase_set", "drum#contents", "VAPOR", "VAPOR+LIQUID"),
        ("phase_routing", "drum", "vapor=VAPOR;liquid=-", "vapor=VAPOR;liquid=LIQUID"),
    )
    assert born.attempts == 0
    assert woken.changes == (("zero_flow_form", "heater:heater_dormant", "present", "absent"),)
    assert 0.0 < woken.t - born.t <= 2e-10 * (born.t + 1.0)
    assert over_limit(result, 1.0) == []
    at = problem.variable_ids.index
    into, out, h_in, h_out, level = (
        at(v) for v in ("L@mixed~n[H2O]", "O@mixed~n[H2O]", "L~h", "O~h", "drum~x[level]")
    )
    for row in result.rows:
        x = row.x
        assert (x[into] > 0.0) == (x[level] > 0.0) == (row.t >= woken.t)
        assert x[out] == pytest.approx(x[into], rel=1e-12)
        assert x[h_out] == pytest.approx(x[h_in], rel=1e-12)
    for entry in result.ledger_document()["balances"]:
        assert abs(entry["closure"]) <= 1e-13 * entry["throughput"]


def test_a_duty_on_a_heater_without_flow_is_refused_at_the_start() -> None:
    with pytest.raises(OpeningFailedError, match=r"zero_flow_conflict\(heater\.htr_energy\)"):
        _run(2.0e4, 6.0, 1.0)
