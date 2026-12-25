"""The separating drum of design note F7-refresh 3.7 on `cubic.pr-v1` in the step loop (E-F7 6b):
liquid appears and leaves; the outlets' rows; a drum that empties; an absent component (F7.AB8)."""

from __future__ import annotations

import functools
import os
from typing import Any

import numpy as np
import pytest
from cubic_drum import (
    COMPONENTS,
    DRUM,
    P0,
    P_OUT,
    RATE,
    SHARES,
    documents,
    duty,
    filled,
    molar_volume,
    opened,
    outlet_pressures,
    prototype,
    resting,
)
from drum_problem import separated
from drum_runs import at_rest, drum, feed
from loop_support import bdf, over_limit

from openflowsheet.dynamic.opening import OpeningRefusedError, open_run
from openflowsheet.dynamic.stepper import RunResult, StepSettings, run

POINT = "drum#contents"
#: Runs of more than a minute on one core.
long_run = pytest.mark.skipif(
    os.environ.get("OPENFLOWSHEET_F7_LONG") != "1", reason="OPENFLOWSHEET_F7_LONG=1 runs it"
)


@functools.cache
def _run(order: int, h: float) -> tuple[Any, RunResult]:
    found: tuple[Any, RunResult] = prototype(StepSettings(h, integrator=bdf(order)))
    return found


def _changes(result: RunResult) -> list[Any]:
    return [r for r in result.groups if r.changes]


#: Design note 3.2's table: the prototype's instants and solves. It is another code of the same
#: balances: its own rows, corrector and locator.
TABLE = [
    (1, 2.0, (11.35218, 6), (62.15253, 9)),
    (2, 2.0, (11.15192, 6), (62.24489, 9)),
]


@pytest.mark.parametrize(("order", "h", "appears", "leaves"), TABLE)
def test_liquid_appears_and_leaves(order: int, h: float, appears: Any, leaves: Any) -> None:
    problem, result = _run(order, h)
    assert result.end is None and result.rows[-1].t == 80.0
    assert over_limit(result, h) == []
    born, gone = _changes(result)
    assert born.changes == (("phase_set", POINT, "FLUID", "FLUID+FLUID.2"),)
    assert gone.changes == (("phase_set", POINT, "FLUID+FLUID.2", "FLUID"),)
    for event, (t, solves), attempts in ((born, appears, 0), (gone, leaves, 1)):
        assert event.t == pytest.approx(t, abs=6e-6)
        assert dict(event.solves)[POINT] == solves
        assert event.attempts == attempts  # no held solve for a phase that appears (R-1265)
    for entry in result.ledger_document()["balances"]:
        assert abs(entry["closure"]) <= 1e-14 * entry["throughput"]
    at = problem.variable_ids.index
    amounts = [k for k, v in enumerate(problem.variable_ids) if v.startswith("L@mixed~n[")]
    level, flow = at("drum~x[level]"), at("drum~x[flow_liquid]")
    for row in result.rows:
        assert [row.x[k] for k in (*amounts, flow)] == [0.0] * 6  # a closed valve
        last = row.t == gone.t and row.order > 0
        assert (row.x[level] > 0.0) == (born.t < row.t < gone.t or last)


def test_each_function_is_within_its_band_at_its_event() -> None:
    """iota of the new liquid at the first event, on the set without it; the liquid's part of the
    contents at the second, where the next evaluation refuses it."""
    problem, result = _run(1, 2.0)
    born, gone = _changes(result)
    model = problem.model
    row = next(r for r in result.rows if r.t == born.t)
    inputs = problem.point_inputs(POINT, row.x)
    before = [r for r in result.rows if r.t < born.t][-1]
    model.open(POINT, problem.point_inputs(POINT, before.x))
    assert model.signature(POINT) == ("FLUID",)
    ((_, iota),) = model.indicators(POINT, inputs).iota
    assert -1e-8 <= iota <= 1e-8
    row = next(r for r in result.rows if r.t == gone.t)
    assert 0.0 < row.x[problem.variable_ids.index("drum~x[level]")] <= 1e-10


def test_the_outlet_rows_are_those_of_the_unit_for_one_component() -> None:
    """`DrumProblem` against the compiled rows, on water with both phases and a controller."""
    compiled = drum(0.2, [feed([5.0], [100.0, 150.0])], 60.0)
    state = at_rest(compiled)
    a, b = compiled.problem, separated(compiled).problem
    x = np.array([state[v] for v in a.variable_ids])
    x *= 1.0 + 1e-3 * np.sin(np.arange(len(x)))
    for problem in (a, b):
        problem.model.open(POINT, problem.point_inputs(POINT, x))
    assert b.residual(x) == a.residual(x)
    full, own = a.jacobian(x).toarray(), b.jacobian(x).toarray()
    assert np.all(np.abs(own - full) <= 1e-13 * np.abs(full).max(axis=1, keepdims=True))
    entries = set(b.pattern())
    cells = zip(*np.nonzero(own), strict=True)
    assert {(b.row_ids[i], b.variable_ids[j]) for i, j in cells} <= entries


def test_the_outlet_rows_derivatives_with_every_law() -> None:
    """Five components, two phases: the Jacobian of the drum's rows against central
    differences, with `valve_void` above and `valve` below."""
    laws = [(f"{DRUM}/vapor_outlet", "valve_void"), (f"{DRUM}/liquid_opening/value", 0.4)]
    volume = (f"{DRUM}/volume/value", 100.0 * molar_volume())
    found = filled(outlet_pressures(documents([*laws, volume]), P_OUT), [], 1.0)
    problem: Any = found.problem
    held = dict(found.spec.initial_condition.values) | dict(found.guess)
    start = {v: 0.3 for v in problem.variable_ids} | held
    start |= {"V~P": P_OUT, "L~P": P_OUT, "drum~x[flow_liquid]": 1.3, "drum~x[flow_vapor]": 0.7}
    start |= {f"I@mixed~n[{c}]": RATE * s for c, s in zip(COMPONENTS, SHARES, strict=True)}
    start |= {"I~h": start["drum~x[h]"], "I~P": P0}
    start["drum~x[h]"] -= 5e4  # into the two-phase region
    x = np.array([start[v] for v in problem.variable_ids])
    for point in ("feed#feed", POINT):
        problem.model.open(point, problem.point_inputs(point, x))
    assert len(problem.model.signature(POINT)) == 2
    jacobian = problem.jacobian(x).toarray()
    rows = [k for k, row in enumerate(problem.row_ids) if row.startswith("drum.")]
    for name in ("drum~x[h]", "drum~x[p]", "drum@mixed#cv~N[EDC]", "drum~x[flow_liquid]", "V~P"):
        j = problem.variable_ids.index(name)
        step = 1e-5 * abs(x[j])
        up, down = x.copy(), x.copy()
        up[j], down[j] = x[j] + step, x[j] - step
        slope = (np.array(problem.residual(up)) - problem.residual(down)) / (2.0 * step)
        for k in rows:
            largest = np.abs(jacobian[k] * x).max() / abs(x[j])
            assert jacobian[k, j] == pytest.approx(slope[k], abs=1e-6 * largest)


def _vessel(changes: Any, inputs: Any) -> RunResult:
    """The prototype's vessel with other outlets and inputs, 80 s with steps of 2 s."""
    volume = (f"{DRUM}/volume/value", 100.0 * molar_volume())
    revision = outlet_pressures(documents([volume, *changes]), P_OUT)
    given, opening = opened(filled(revision, inputs, 80.0))
    return run(given, opening, StepSettings(2.0))


@long_run
def test_a_liquid_drained_faster_than_it_forms_ends_the_run() -> None:
    """The liquid valve fully open under `valve` (`F7-rulings.md` 3.2): 108 mol/s leave as soon as
    there is liquid. Neither set holds, and the slide guard ends the run at the fifth firing."""
    result = _vessel([(f"{DRUM}/liquid_opening/value", 1.0)], [duty([40.0], [-1.4e4, 1.0e4])])
    assert result.end is not None and result.end.code == "event_chattering"
    assert dict(result.end.params) == {"event": f"phase_set:{POINT}"}
    appears = [r for r in _changes(result) if r.changes[0][3] == "FLUID+FLUID.2"]
    assert len(appears) == 4
    assert appears[0].t == pytest.approx(11.35218, abs=6e-6)
    assert result.rows[-1].t - appears[0].t < 1e-6 and len(result.rows) > 10


def test_with_a_void_valve_the_same_liquid_does_not_slide() -> None:
    """The control: `valve_void` draws nothing from no liquid."""
    result = _vessel(
        [(f"{DRUM}/liquid_opening/value", 1.0), (f"{DRUM}/liquid_outlet", "valve_void")],
        [duty([40.0], [-1.4e4, 1.0e4])],
    )
    assert result.end is None and result.rows[-1].t == 80.0
    born, gone = _changes(result)
    assert born.t == pytest.approx(11.35218, abs=6e-6) and gone.t < 62.15


def test_a_drum_that_is_pumped_empty_ends_typed() -> None:
    """No feed from 1 s on and 2 mol/s out of 100 mol: empty at 51 s. The method refuses the last
    1e-9 mol, whose pressure is 1e-4 Pa."""
    feed = [
        {
            "target": {"specification": f"n_{c}"},
            "trajectory": {
                "kind": "piecewise_constant", "times": [1.0], "values": [RATE * share, 0.0],
            },
        }
        for c, share in zip(COMPONENTS, SHARES, strict=True)
    ]  # fmt: skip
    result = _vessel([(f"{DRUM}/vapor_outlet", "pump")], [*feed, duty([1.0], [0.0, 7.5e3])])
    assert result.end is not None and result.end.code == "holdup_dormancy_unsupported"
    assert dict(result.end.params) == {"unit": "drum"}
    assert 0.0 <= 51.0 - result.rows[-1].t <= 1e-10 * 53.0


@pytest.mark.parametrize("entering", [True, False])
def test_a_steady_start_with_absent_components(entering: bool) -> None:
    """F7.AB8: C2H4 and Cl2 are in neither the feed nor the contents. With the entering columns the
    start is determined; without them (the control) it is refused, and names both."""
    found, state = resting(SHARES)
    problem: Any = found.problem
    problem.model.entering = entering
    x = np.array([state[v] for v in problem.variable_ids])
    pairs, absent = found.spec.differential_map, ("C2H4", "Cl2")
    columns = [f"drum@mixed#cv~N[{c}]" for c in absent]
    if not entering:
        with pytest.raises(OpeningRefusedError) as refused:
            open_run(problem, pairs, found.policy.solve, x)
        assert refused.value.coded.code == "initial_state_undetermined"
        assert dict(refused.value.coded.params) == {"columns": ", ".join(columns)}
        return
    opening = open_run(problem, pairs, found.policy.solve, x)
    assert opening.x == pytest.approx(x, rel=1e-9, abs=1e-9)
    assert [opening.x[problem.variable_ids.index(v)] for v in columns] == [0.0, 0.0]
    assert opening.record.steady is not None
