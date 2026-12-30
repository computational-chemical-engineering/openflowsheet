"""The exact zero of a feed that stopped goes through the units behind it (FINDING F7-FIX-A-8; TX
design, section 7): heaters between the feed and the drum of the level loop."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest
from document_support import REVISION, SCENARIO, bound, changed
from drum_runs import AMOUNT, DUTY, ENERGY, INTEGRAL, at_rest, feed
from loop_support import SpecProblem, bdf, loop_problem, opened

from openflowsheet.application.v2_dynamic import TimedProblem
from openflowsheet.application.v2_dynamic_run import run_problem
from openflowsheet.dynamic.formula import BDF_FIXED1
from openflowsheet.dynamic.inputs import TimeInput
from openflowsheet.dynamic.opening import open_run
from openflowsheet.dynamic.record import Recorder
from openflowsheet.dynamic.stepper import Along, RunResult, StepSettings, run
from openflowsheet.dynamic.trajectory import TrajectoryRow
from openflowsheet.dynamic.zero_passing import Passage, zeros_passed


def _revision(listed: Sequence[str]) -> dict[str, Any]:
    """The level loop with the heaters h1, h2, ... in a row between feed and drum, without duty.
    `listed` is their order in the document."""
    found: dict[str, Any] = changed(
        REVISION,
        [("/instances/1/parameters/volume/value", 0.2), ("/specifications/1/value", DUTY)],
    )
    _, drum, _, sink, *_ = found["instances"]
    drop = {**drum["parameters"]["dp_nominal"], "value": 0.0, "meaning": "none"}
    model = {"id": "std.heater", "version": "1.0.0", "artifact_ref": None}
    for name in listed:
        heater = {"id": name, "model": model, "semantic_role": "heater"}
        found["instances"].append({**sink, **heater, "parameters": {"pressure_drop": drop}})
    (last,) = [c for c in found["connections"] if c["id"] == "I"]
    into, duty = last["to"], found["specifications"][1]
    for name in sorted(listed):
        last["to"] = {"instance": name, "port": "inlet"}
        last = {**last, "id": f"J{name}", "from": {"instance": name, "port": "outlet"}, "to": into}
        found["connections"].append(last)
        target = {"variable": f"{name}~Q[duty]"}
        found["specifications"].append({**duty, "id": f"q_{name}", "target": target, "value": 0.0})
    return found


def _run(listed: Sequence[str], trajectory: Any, order: int) -> tuple[Any, RunResult]:
    """20 s in steps of 1 s, from the drum at rest."""
    scenario = changed(SCENARIO, [("/t_end", 20.0), ("/inputs", [trajectory])])
    found = bound(_revision(listed), scenario)
    given, state = run_problem(found), at_rest(found)
    for name in listed:
        stream = {v: value for v, value in state.items() if v.startswith(("I@", "I~"))}
        state |= {f"J{name}{v[1:]}": value for v, value in stream.items()}
        state[f"{name}~Q[duty]"] = 0.0
    problem: Any = given.problem
    x = np.array([state[v] for v in problem.variable_ids])
    held = {name: state[name] for name in (AMOUNT, ENERGY, INTEGRAL)}
    opening = open_run(problem, found.spec.differential_map, found.policy.solve, x, held)
    integrator = BDF_FIXED1 if order == 1 else bdf(order)
    return problem, run(given, opening, StepSettings(1.0, integrator=integrator))


def _forms(result: RunResult, name: str) -> list[tuple[float, str]]:
    return [
        (r.t, to)
        for r in result.groups
        for coordinate, subject, _, to in r.changes
        if coordinate == "zero_flow_form" and subject.startswith(f"{name}:")
    ]


def _flows(problem: Any, result: RunResult, listed: Sequence[str]) -> np.ndarray:
    """By accepted row, the flow of the feed and behind each heater."""
    names = ["I@mixed~n[H2O]", *(f"J{name}@mixed~n[H2O]" for name in listed)]
    return np.array([[row.x[problem.variable_ids.index(v)] for v in names] for row in result.rows])


CHAINS = {"one": ("h1",), "chain": ("h1", "h2"), "chain, listed against the flow": ("h2", "h1")}


@pytest.mark.parametrize("order", [1, 2])
@pytest.mark.parametrize("size", [100.0, 1e-2])
@pytest.mark.parametrize("listed", CHAINS.values(), ids=CHAINS)
def test_a_heater_behind_a_feed_that_stops_stays_dormant(
    listed: Sequence[str], size: float, order: int
) -> None:
    """Without the pass the form of the last heater turns back at 11.0 s (100 mol/s) or 5.62 s
    (0.01 mol/s), and the run takes 81 or 143 solves at order 1."""
    ramp = feed([1.0, 5.0, 10.0], [size, 0.0, 0.0], "piecewise_linear")
    problem, result = _run(listed, ramp, order)
    assert result.end is None
    assert result.steps == result.solves == 20
    for name in ("feed", *listed):
        assert _forms(result, name) == [(5.0, "present")]
    for row, flows in zip(result.rows, _flows(problem, result, listed), strict=True):
        if row.t > 5.0:
            assert flows.tobytes() == bytes(flows.nbytes)  # +0.0, no sign


@pytest.mark.parametrize("ramped", [False, True])
@pytest.mark.parametrize("size", [100.0, 37.0, 1e-2, 1e-6])
def test_three_heaters_behind_a_feed_that_stops(size: float, ramped: bool) -> None:
    """FINDING F7-FIX-B-5: the held solve at 5 s left the feed's own flow at 2.1e-25 (a ramp from
    37 mol/s) or 2.1e-22 (a step from 1e-6 mol/s), and the run ended there."""
    listed = ("h1", "h2", "h3")
    if ramped:
        stop = feed([1.0, 5.0, 10.0], [size, 0.0, 0.0], "piecewise_linear")
    else:
        stop = feed([5.0], [size, 0.0])
    problem, result = _run(listed, stop, 1)
    assert result.end is None
    assert result.steps == result.solves == 20
    after = _flows(problem, result, listed)[[row.t > 5.0 for row in result.rows]]
    assert after.tobytes() == bytes(after.nbytes)


@pytest.mark.parametrize("order", [1, 2])
@pytest.mark.parametrize("size", [100.0, 1e-2])
@pytest.mark.parametrize("ramped", [False, True])
def test_a_feed_that_comes_back_wakes_every_heater(ramped: bool, size: float, order: int) -> None:
    listed = CHAINS["chain, listed against the flow"]
    if ramped:
        back = feed([1.0, 5.0, 10.0, 14.0], [size, 0.0, 0.0, size], "piecewise_linear")
    else:
        back = feed([5.0, 10.0], [size, 0.0, size])
    problem, result = _run(listed, back, order)
    assert result.end is None
    assert result.steps == result.solves == 20
    for name in ("feed", *listed):
        assert _forms(result, name) == [(5.0, "present"), (10.0, "absent")]
    flows = _flows(problem, result, listed)
    assert flows[-1] == pytest.approx([size] * 3, rel=1e-12)


# -- the pass itself -------------------------------------------------------------------------------


def _passage(unit: str, inlets: Sequence[int], outlets: Sequence[int]) -> Passage:
    return Passage(unit, np.array(inlets, dtype=np.int64), np.array(outlets, dtype=np.int64))


def _open(*passages: Passage) -> Any:
    return SimpleNamespace(without_flow=passages)


def test_an_inlet_with_any_amount_is_not_a_zero() -> None:
    problem = _open(_passage("u", [0, 1], [2, 3]))
    x = np.array([0.0, 5e-324, 1e-28, 1e-28])
    assert zeros_passed(problem, x) is x
    x = np.array([0.0, -0.0, 1e-28, -1e-28])
    given = x.copy()
    found = zeros_passed(problem, x)
    assert found[2:].tobytes() == bytes(16) and x.tobytes() == given.tobytes()


def test_the_zero_goes_down_a_chain_in_any_order() -> None:
    chain = [_passage(str(k), [k], [k + 1]) for k in range(4)]
    x = np.array([0.0, 1e-28, 2e-28, 3e-28, 4e-28])
    for passages in (chain, chain[::-1]):
        assert not np.any(zeros_passed(_open(*passages), x))
    # a unit whose form is not open stops it
    assert zeros_passed(_open(chain[0], *chain[2:]), x).tolist() == [0.0, 0.0, 2e-28, 3e-28, 4e-28]


def test_a_problem_without_forms_has_nothing_to_pass() -> None:
    x = np.array([0.0, 1e-28])
    assert zeros_passed(SimpleNamespace(), x) is x


def test_a_step_and_a_held_solve_pass_the_zero_on() -> None:
    """N' = f - N with a stop of f at 1 s. y = z + 1e-3 stands in for the rounding of a flow whose
    inlet z is 0: every state after the start has y at 0, those of the steps and the re-initialised
    one alike. The step's new N comes from the rate f - N - y with y at 0, as the ledger does."""
    problem = SpecProblem(
        ["N", "z", "y"],
        [
            ("hold", lambda x, p: p["f"] - x["N"] - x["y"], "N"),
            ("inlet", lambda x, p: x["z"] * 1.0, None),
            ("outlet", lambda x, p: x["y"] - x["z"] - 1e-3, None),
        ],
        {"f": 1.0},
    )
    problem.without_flow = (_passage("u", [1], [2]),)
    stop = TimeInput("f", "piecewise_constant", (1.0,), (1.0, 0.0))
    given = loop_problem(problem, 2.0, inputs=[stop])
    start = opened(problem, {"N": 0.5, "z": 0.0, "y": 1e-3})
    result = run(given, start, StepSettings(0.5))
    assert result.end is None
    first, *rows = result.rows
    assert first.x[2] == 1e-3
    assert [row.order for row in rows] == [1, 1, 0, 1, 1]
    assert [row.x[2] for row in rows] == [0.0] * 5
    before, after = 0.5, []
    for f in (1.0, 1.0, 0.0, 0.0):
        before = (before + 0.5 * (f - 1e-3)) / 1.5 + 0.5 * 1e-3
        after.append(before)
    held = [row.x[0] for row in rows if row.order]
    assert held == pytest.approx(after, rel=1e-14)


def test_a_record_between_two_steps_passes_the_zero_on() -> None:
    """F7-REVIEW-B, B6: the state of the record is a held solve's too."""
    problem = SpecProblem(
        ["N", "z", "y"],
        [
            ("hold", lambda x, p: -p["k"] * x["N"], "N"),
            ("inlet", lambda x, p: x["z"] * 1.0, None),
            ("outlet", lambda x, p: x["y"] - x["z"] - 1e-3, None),
        ],
        {"k": 1.0},
    )
    problem.without_flow = (_passage("u", [1], [2]),)
    given = loop_problem(problem, 2.0)
    horizon = replace(given.spec.horizon, interval=0.25)
    given = replace(given, spec=replace(given.spec, horizon=horizon))
    rows: list[TrajectoryRow] = []
    recorder = Recorder(rows.append, given.policy)
    run(given, opened(problem, {"N": 0.5, "z": 0.0, "y": 0.0}), StepSettings(1.0), Along(recorder))
    assert [row.t for row in rows] == [0.25 * k for k in range(9)] and not recorder.interpolated
    assert [row.x[2] for row in rows] == [0.0] * 9


def test_a_specified_start_passes_the_zero_on() -> None:
    """The integral stands in for an inlet at 0 and the vapour's sink for an outlet."""
    found = bound(_revision(()), changed(SCENARIO, [("/t_end", 20.0), ("/inputs", [])]))
    problem: Any = found.problem
    state, at = at_rest(found), problem.variable_ids.index
    x = np.array([state[v] for v in problem.variable_ids])
    held = {name: state[name] for name in (AMOUNT, ENERGY, INTEGRAL)}
    given = problem, found.spec.differential_map, found.policy.solve, x, held
    flow = at("V@mixed~n[H2O]")
    assert open_run(*given).x[flow] == pytest.approx(40.0)
    problem.without_flow = (_passage("u", [at(INTEGRAL)], [flow]),)
    assert open_run(*given).x[flow] == 0.0


def test_which_units_pass_a_zero_on() -> None:
    """The feed has no inlet and the drum holds what enters it; a sink has no outlet to set."""
    problem: Any = bound(_revision(("h1",))).problem
    assert isinstance(problem, TimedProblem) and problem.without_flow == ()
    problem.open_forms(frozenset({"feed:feed_dormant", "h1:heater_dormant"}))
    (heater,) = problem.without_flow
    names = [[problem.variable_ids[k] for k in columns] for columns in heater[1:]]
    assert (heater.unit, names) == ("h1", [["I@mixed~n[H2O]"], ["Jh1@mixed~n[H2O]"]])
    assert {p.unit for p in problem._passages} == {"h1", "sv", "sl"}
    problem.open_forms(frozenset())
    assert problem.without_flow == ()
