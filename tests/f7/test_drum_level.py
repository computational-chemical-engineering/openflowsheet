"""The level loop of design note F7-refresh 3.7 in the step loop: the registered example, a larger
step that saturates the controller, a drum that floods, and the convergence to IDAS."""

from __future__ import annotations

from typing import Any

import numpy as np
import pytest
from document_support import REVISION, SCENARIO, bound, changed
from drum_runs import (
    AMOUNT,
    DUTY,
    ENERGY,
    FEED,
    IDAS,
    INTEGRAL,
    PRESSURE,
    Reference,
    at_rest,
    drum,
    drum_run,
    example,
    feed,
)  # fmt: skip
from loop_support import bdf, over_limit
from test_drum_phases import long_run

from openflowsheet.application.v2_dynamic_run import run_problem
from openflowsheet.compile.spec import DomainError
from openflowsheet.dynamic.opening import open_run
from openflowsheet.dynamic.reader import WatchReader
from openflowsheet.dynamic.stepper import RunResult, StepSettings, run

COLUMNS = ("drum~x[p]", "drum~x[level]", "LV~s", "V@mixed~n[H2O]", "L@mixed~n[H2O]")
#: `docs/derivations/F7-rulings.md` 3.3: P in bar, level, valve, vapour and liquid in mol/s.
REGISTERED = {
    60.0: (9.97058, 0.500000, 0.504933, 39.7646, 60.2354),
    120.0: (9.87427, 0.511777, 0.532048, 38.9941, 62.2403),
    300.0: (9.82112, 0.537251, 0.629954, 38.5689, 72.8899),
    600.0: (9.80867, 0.538698, 0.757963, 38.4694, 87.4751),
    1800.0: (9.81284, 0.493398, 0.679889, 38.5027, 78.5327),
}
#: The step's error at h = 10 s and order 2, in the same units; it is largest right after the jump.
ALLOWED = {60.0: 2e-6, 120.0: 1.5e-3, 300.0: 2.5e-4, 600.0: 2.5e-4, 1800.0: 5e-5}


def test_the_example_against_its_registered_solution() -> None:
    problem, opening, result = example({60.0: 120.0}, 1800.0, StepSettings(10.0, integrator=bdf(2)))
    assert opening.record.kind == "steady_at_t0"
    assert result.end is None
    assert [r.t for r in result.groups] == [60.0]  # the breakpoint: no other event
    assert result.groups[0].changes == ()
    at = [problem.variable_ids.index(v) for v in COLUMNS]
    rows = {row.t: row.x[at] / [1e5, 1.0, 1.0, 1.0, 1.0] for row in result.rows}
    for t, expected in REGISTERED.items():
        assert rows[t] == pytest.approx(np.array(expected), rel=ALLOWED[t])
    levels, valves = ([float(row.x[k]) for row in result.rows] for k in (at[1], at[2]))
    assert 0.486 <= min(levels) and max(levels) <= 0.544
    assert 0.504 <= min(valves) and max(valves) <= 0.788
    for entry in result.ledger_document()["balances"]:
        assert abs(entry["closure"]) <= 1e-13 * entry["throughput"]


@long_run
def test_the_example_settles_on_its_steady_state() -> None:
    """At 1800 s the registered level is still 6.6e-3 from the setpoint; at 6000 s it is there."""
    problem, _, result = example({60.0: 120.0}, 6000.0, StepSettings(10.0, integrator=bdf(2)))
    x = result.rows[-1].x[[problem.variable_ids.index(v) for v in (*COLUMNS, INTEGRAL)]]
    assert x[1] == pytest.approx(0.5, abs=1e-3)
    assert x[0] == pytest.approx(9.81102e5, rel=1e-5)
    assert x[2] == pytest.approx(0.705947, abs=1e-3)
    assert x[5] == pytest.approx(-20.5947, abs=0.05)


def test_a_larger_step_saturates_the_controller_once() -> None:
    """The second scenario: the same revision, a step to 138 mol/s in place of 120."""
    _, _, result = example({60.0: 138.0}, 1800.0, StepSettings(10.0))
    assert result.end is None and result.rows[-1].t == 1800.0
    events = [r for r in result.groups if r.changes]
    assert [r.changes[0][2:] for r in events] == [
        ("tracking", "saturated_high"),
        ("saturated_high", "tracking"),
    ]
    # The fifth trial of the first event is within a rounding of the limit (1.1e-16 of it here); on
    # its other side the bracket is still open and takes one trial more, as on macOS and Windows.
    assert all(dict(r.solves)["lic"] in (6, 7) for r in events)


def test_a_drum_that_floods_keeps_its_liquid() -> None:
    """More feed than the open valve passes. The vapour leaves 1 m3 of water so slowly that a
    thousandth of a step past the event the method still answers both phases."""
    found = drum(1.0, [feed([5.0], [100.0, 200.0])], 400.0)
    problem, result = drum_run(found, StepSettings(10.0))
    assert result.end is None and result.rows[-1].t == 400.0
    assert over_limit(result, 10.0) == []
    full, flooded = [r for r in result.groups if r.changes]
    assert full.changes[0][2:] == ("tracking", "saturated_high")
    assert flooded.changes == (
        ("phase_set", "drum#contents", "VAPOR+LIQUID", "LIQUID"),
        ("phase_routing", "drum", "vapor=VAPOR;liquid=LIQUID", "vapor=-;liquid=LIQUID"),
    )
    last = result.rows[-1].x
    at = problem.variable_ids.index
    assert last[at("drum~x[level]")] == pytest.approx(1.0, abs=1e-12)
    assert [last[at(v)] for v in ("V@mixed~n[H2O]", "drum~x[flow_vapor]")] == [0.0, 0.0]


def test_vapour_comes_back_in_a_flooded_drum() -> None:
    """R-1265. At the instant itself no set passes both tests of a held solve: the liquid is 1e-9 of
    the latent heat past saturation, and the vapour that belongs there is 8e-14 of the contents. The
    step after it judges the new set."""
    found = drum(0.5, [feed([5.0], [100.0, 200.0])], 240.0)
    problem, result = drum_run(found, StepSettings(10.0))
    assert result.end is None and result.rows[-1].t == 240.0
    assert over_limit(result, 10.0) == []
    phases = [r for r in result.groups if r.changes and r.changes[0][0] == "phase_set"]
    assert [r.changes[0][3] for r in phases] == ["LIQUID", "VAPOR+LIQUID"]
    left, back = phases
    assert left.t == pytest.approx(185.036, abs=0.1) and back.t == pytest.approx(218.83, abs=0.1)
    assert left.attempts > 0 and back.attempts == 0
    level = problem.variable_ids.index("drum~x[level]")
    assert all((row.x[level] < 1.0) == (row.t > back.t) for row in result.rows if row.t > left.t)
    for entry in result.ledger_document()["balances"]:
        assert abs(entry["closure"]) <= 1e-13 * entry["throughput"]


def test_a_controller_is_read_without_the_point_that_opened_past_the_event() -> None:
    """After a group the water may be open at a set that refuses the event's own state. The point's
    functions then have no value; the controller's is the one from before (R-1222)."""
    found = drum(0.2, [], 10.0)
    given, state = run_problem(found), at_rest(found)
    problem = given.problem
    x = np.array([state[v] for v in problem.variable_ids])
    for point in ("feed#feed", "drum#contents"):
        problem.model.open(point, problem.point_inputs(point, x))
    reader = WatchReader(problem, given.spec, given.policy, given.volumes, 1e-13, (x, 0.0))
    before = reader.readings(x)
    amount, h, p = problem.point_inputs("drum#contents", x)
    problem.model.open("drum#contents", (amount, h - 1.0e5, p))  # J/kg: liquid alone
    held = {("phase_set", "drum#contents"): None, ("controller_regime", "lic"): "tracking"}
    past = ("drum#contents",)
    with pytest.raises(DomainError):
        reader.read(x, 0.0, held, past)
    watches = reader.read(x, 0.0, held, past, before)
    assert sorted(key[0] for key in watches) == ["controller_regime"] * 2 + ["empty"]


# -- against IDAS ----------------------------------------------------------------------------------

BREAKS, FEEDS, T_END = [5.0, 60.0], [100.0, 200.0, 40.0], 180.0


def test_the_reference_is_what_idas_gives() -> None:
    """`IDAS` computed again. The bounds are below the least error the convergence reads."""
    pytest.importorskip("CoolProp")
    from drum_reference import Loop

    again = Loop(0.2, DUTY).run(PRESSURE, 0.5, BREAKS, FEEDS, T_END)
    assert [name for _, name in again.events] == [name for _, name in IDAS.events]
    assert [t for t, _ in again.events] == pytest.approx([t for t, _ in IDAS.events], abs=1e-7)
    assert again.end == pytest.approx(IDAS.end, rel=1e-9, abs=1e-9)


def _errors(h: float, order: int, reference: Reference) -> np.ndarray:
    """Three event instants and P, the level and r at the end, against the reference."""
    found = drum(0.2, [feed(BREAKS, FEEDS)], T_END)
    problem, result = drum_run(found, StepSettings(h, integrator=bdf(order)))
    assert result.end is None
    events = [(r.t, r.changes[0][3]) for r in result.groups if r.changes]
    names = {"high": "saturated_high", "low": "saturated_low", "tracking": "tracking"}
    assert [name for _, name in events] == [names[name] for _, name in reference.events]
    x = result.rows[-1].x[
        [problem.variable_ids.index(v) for v in ("drum~x[p]", "drum~x[level]", INTEGRAL)]
    ]
    for name in ("drum~x[flow_liquid]", "L@mixed~n[H2O]"):  # the closed valve: +0.0
        assert float(result.rows[-1].x[problem.variable_ids.index(name)]).hex() == "0x0.0p+0"
    pressure, level, output, integral = reference.end
    assert output == 0.0
    ends = [x[0] / pressure - 1.0, x[1] - level, x[2] - integral]
    return np.array([t - e for (t, _), (e, _) in zip(events, reference.events, strict=True)] + ends)


@pytest.mark.parametrize(("order", "low", "high"), [(1, 1.9, 2.5), (2, 3.3, 4.4)])
def test_the_events_and_the_end_converge_to_idas(order: int, low: float, high: float) -> None:
    coarse, fine = (_errors(h, order, IDAS) for h in (2.0, 1.0))
    ratios = coarse / fine
    assert np.all((low < ratios) & (ratios < high)), ratios


@long_run
@pytest.mark.parametrize(("order", "low", "high"), [(1, 1.9, 2.5), (2, 3.3, 4.7)])
def test_the_convergence_over_three_halvings(order: int, low: float, high: float) -> None:
    """At the last halving of order 1 the valve closes with its flow on the bound at the event."""
    found = [_errors(h, order, IDAS) for h in (2.0, 1.0, 0.5, 0.25)]
    ratios = np.array([a / b for a, b in zip(found, found[1:], strict=False)])
    assert np.all((low < ratios) & (ratios < high)), ratios
    assert np.all(np.abs(found[-1][:3]) < (0.3 if order == 1 else 1e-3))


def _step(name: str, *values: float) -> dict[str, object]:
    """The specification `name` with a step at 5 s."""
    trajectory = {"kind": "piecewise_constant", "times": [5.0], "values": list(values)}
    return {"target": {"specification": name}, "trajectory": trajectory}


def _cooled(h: float, volume: float = 0.5, duty: float = -2.0e6) -> tuple[Any, RunResult]:
    """A cooled drum: P falls through the 5 bar behind the open valves."""
    found: tuple[Any, RunResult] = drum_run(
        drum(volume, [_step("q_drum", DUTY, duty)], 60.0), StepSettings(h)
    )
    return found


@pytest.mark.parametrize(("h", "volume", "duty"), [(4.0, 0.5, -2.0e6), (1.0, 0.2, -1.0e6)])
def test_a_flow_that_turns_round_ends_the_run(h: float, volume: float, duty: float) -> None:
    """R-1264: the run ends where the flow is 0, at the end of an accepted step, with every flow
    outward and equal to what its port carries."""
    problem, result = _cooled(h, volume, duty)
    assert result.end is not None and result.end.code == "outlet_flow_reversal"
    assert dict(result.end.params) == {"unit": "drum", "port": "vapor"}
    at, last = problem.variable_ids.index, result.rows[-1].x
    assert last[at("V@mixed~n[H2O]")] <= 1e-6 * problem.scaling.column["V@mixed~n[H2O]"]
    assert last[at("drum~x[p]")] == pytest.approx(5.0e5, rel=1e-9)
    for row in result.rows:
        x = row.x
        for flow, port in (("flow_vapor", "V"), ("flow_liquid", "L")):
            carried = x[at(f"{port}@mixed~n[H2O]")]
            assert x[at(f"drum~x[{flow}]")] == pytest.approx(carried, abs=1e-6)
    for entry in result.ledger_document()["balances"]:
        assert abs(entry["closure"]) <= 1e-13 * entry["throughput"]


def _cooled_at(size: float) -> tuple[Any, RunResult]:
    """`_cooled(1.0)` with every extensive quantity times `size`."""
    drum_, first = "/instances/1/parameters", "/instances/0/parameters"
    revision = changed(
        REVISION,
        [
            (f"{drum_}/volume/value", 0.5 * size),
            (f"{drum_}/vapor_capacity/value", 80.0 * size),
            (f"{drum_}/liquid_capacity/value", 120.0 * size),
            ("/specifications/0/value", 100.0 * size),
            ("/specifications/1/value", DUTY * size),
            (f"{first}/t_spec/value", FEED[0]),
            (f"{first}/p_spec/value", FEED[1]),
        ],
    )
    inputs = [_step("q_drum", DUTY * size, -2.0e6 * size)]
    found = bound(revision, changed(SCENARIO, [("/t_end", 60.0), ("/inputs", inputs)]))
    given, state = run_problem(found), at_rest(found)
    for name in state.keys() - {AMOUNT, ENERGY}:  # at_rest scales the contents with the volume
        if any(part in name for part in ("~n[", "flow_", "~Q[")):
            state[name] *= size
    problem: Any = given.problem
    x = np.array([state[v] for v in problem.variable_ids])
    held = {name: state[name] for name in (AMOUNT, ENERGY, INTEGRAL)}
    opening = open_run(problem, found.spec.differential_map, found.policy.solve, x, held)
    return problem, run(given, opening, StepSettings(1.0))


@pytest.mark.parametrize("size", [1.0, 1e-2, 1e-4, 1e-5, 1e-6, 1e-7, 1e-8])
def test_a_small_outlet_that_turns_round_ends_the_run_too(size: float) -> None:
    """F7-REVIEW-B, B2: judged in the column's scale alone, 3 mol/s, the run at 1e-6 ended at 16 s
    by the wrong port, that at 1e-7 at 26 s, and that at 1e-8 never."""
    problem, result = _cooled_at(size)
    assert result.end is not None and result.end.code == "outlet_flow_reversal"
    assert dict(result.end.params) == {"unit": "drum", "port": "vapor"}
    assert result.rows[-1].t == pytest.approx(15.8075, abs=1e-3)
    pressure = result.rows[-1].x[problem.variable_ids.index("drum~x[p]")]
    assert pressure == pytest.approx(5.0e5, rel=1e-6)


def test_the_instant_of_a_reversal_converges_at_first_order() -> None:
    a, b, c = (_cooled(h)[1].rows[-1].t for h in (2.0, 1.0, 0.5))
    assert 1.7 <= (a - b) / (b - c) <= 2.4


@pytest.mark.parametrize("h", [4.0, 1.0])
def test_a_jump_of_the_back_pressure_ends_the_run_at_the_jump(h: float) -> None:
    """From 5 to 20 bar behind a drum at 10 bar: no state with an outward flow at that instant."""
    problem, result = drum_run(drum(0.5, [_step("p_vap", 5.0e5, 2.0e6)], 20.0), StepSettings(h))
    assert result.end is not None and result.end.code == "outlet_flow_reversal"
    assert dict(result.end.params) == {"unit": "drum", "port": "vapor"}
    assert result.rows[-1].t == 5.0
    assert result.rows[-1].x[problem.variable_ids.index("V@mixed~n[H2O]")] == pytest.approx(40.0)
