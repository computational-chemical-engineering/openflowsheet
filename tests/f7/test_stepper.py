"""The step loop against closed forms and registered values (ADR 0066 Amendment 1, A-8, A-10;
design note F7-refresh 3.2 and 3.6; `docs/roadmap/foundation-rulings.md` Q1.A11 (b), Q1.A13)."""

from __future__ import annotations

import dataclasses
import math
from types import SimpleNamespace
from typing import Any, cast

import numpy as np
import pytest
from loop_support import (
    SpecProblem,
    bdf,
    loop_problem,
    opened,
    output,
)

from openflowsheet.dynamic.control import FixedControl
from openflowsheet.dynamic.corrector import CorrectorSettings
from openflowsheet.dynamic.events import Event
from openflowsheet.dynamic.inputs import TimeInput
from openflowsheet.dynamic.ledger import Balance, ConnectionTerm
from openflowsheet.dynamic.reader import Volume
from openflowsheet.dynamic.resume import Checkpoints
from openflowsheet.dynamic.run_state import RunState
from openflowsheet.dynamic.search import Found, Reopen, StepSearch
from openflowsheet.dynamic.stepper import Along, RunResult, StepSettings, run
from openflowsheet.orchestrator.dynamic_policy import F7_DYNAMIC_V1
from openflowsheet.schema_check import validate_document
from openflowsheet.units_v2.types import DiscreteState, EventAction

# -- the linear tank: dN/dt = F - k N, N(t) = F/k + (N0 - F/k) exp(-k t) --------------------------

FEED, RATE, START, END = 2.0, 0.1, 5.0, 20.0


def linear_tank(h: float, integrator: Any = None, **settings: Any) -> RunResult:
    problem = SpecProblem(
        ["N", "out"],
        [
            ("n_hold", lambda x, p: p["feed"] - x["out"], "N"),
            ("outlet", lambda x, p: x["out"] - p["k"] * x["N"], None),
        ],
        {"feed": FEED, "k": RATE},
        lower={"N": 0.0},
    )
    terms = (ConnectionTerm(-1, ("out",), (1.0,)),)
    given = loop_problem(problem, END, balances=[Balance("N", "n_hold", "amount", terms)])
    chosen = StepSettings(h, **settings)
    if integrator is not None:
        chosen = dataclasses.replace(chosen, integrator=integrator)
    return run(given, opened(problem, {"N": START, "out": RATE * START}), chosen)


def test_the_linear_tank_converges_at_first_order() -> None:
    exact = FEED / RATE + (START - FEED / RATE) * math.exp(-RATE * END)
    errors = [abs(linear_tank(h).rows[-1].x[0] - exact) for h in (1.0, 0.5, 0.25, 0.125)]
    ratios = [a / b for a, b in zip(errors, errors[1:], strict=False)]
    assert all(1.8 <= ratio <= 2.2 for ratio in ratios), ratios


def test_one_step_is_the_implicit_euler_step() -> None:
    row = linear_tank(0.5).rows[1]
    assert row.order == 1
    assert row.x[0] == pytest.approx((START + 0.5 * FEED) / (1.0 + 0.5 * RATE), rel=1e-15)


@pytest.mark.parametrize("tolerance", [1e-13, 1e-6])
@pytest.mark.parametrize("order", [1, 2, 3])
def test_the_ledger_closes(order: int, tolerance: float) -> None:
    corrector = CorrectorSettings(tolerance=tolerance)
    result = linear_tank(0.5, bdf(order), corrector=corrector)
    document = result.ledger_document()
    validate_document("balance-ledger.schema.json", document)
    (entry,) = document["balances"]
    assert max(row.order for row in result.rows) == order
    assert abs(entry["closure"]) <= 1e-12 * entry["throughput"]
    # the split: the outlet is the connection, the feed parameter is not
    assert entry["sources"] == pytest.approx(FEED * END, rel=1e-3)


def test_booking_h_times_the_row_is_wrong_above_order_1() -> None:
    for order, wrong in ((1, False), (2, True)):
        result = linear_tank(0.5, bdf(order))
        booked = sum(
            (after.t - before.t) * (FEED - after.x[1])
            for before, after in zip(result.rows, result.rows[1:], strict=False)
        )
        (entry,) = result.ledger_document()["balances"]
        gap = abs(entry["end"] - entry["start"] - booked) / entry["throughput"]
        assert (gap >= 1e-5) == wrong, gap


# -- the drained vessel, Q1.A11 (b) ----------------------------------------------------------------

MOLAR, GAS = 0.028, 8.314462618
SPECIFIC = GAS / MOLAR


def _drained(*volumes: Volume) -> RunResult:
    """1 kg of ideal gas at 300 K, outflow 0.01 kg/s, the duty that holds T: empty at 100 s."""
    cv, cp, t0, flow = 2.5 * SPECIFIC, 3.5 * SPECIFIC, 300.0, 0.01
    problem = SpecProblem(
        ["m", "U", "T"],
        [
            ("m_hold", lambda x, p: -p["flow"], "m"),
            ("u_hold", lambda x, p: p["duty"] - p["flow"] * cp * x["T"], "U"),
            ("state", lambda x, p: x["U"] - x["m"] * cv * x["T"], None),
        ],
        {"flow": flow, "duty": flow * SPECIFIC * t0},
        kinds={"U": "internal_energy"},
        lower={"m": 0.0},
        scales={"U": 1e5, "T": 300.0},
    )
    balances = [Balance("m", "m_hold", "amount", ()), Balance("U", "u_hold", "internal_energy", ())]
    given = loop_problem(problem, 200.0, volumes=volumes, balances=balances)
    start = opened(problem, {"m": 1.0, "U": cv * t0, "T": t0})
    return run(given, start, StepSettings(7.0))


def test_a_drained_vessel_ends_at_its_event() -> None:
    t0 = 300.0
    result = _drained(Volume("V#cv", "V", ("m",), (1.0,)))
    assert result.end is not None
    assert (result.end.code, dict(result.end.params)) == (
        "holdup_dormancy_unsupported",
        {"unit": "V"},
    )
    last = result.rows[-1]
    assert abs(last.t - 100.0) <= 1e-9 * 100.0
    assert 0.0 < last.x[0] <= 1e-8
    assert max(abs(row.x[2] - t0) for row in result.rows) <= 1e-8 * t0
    for entry in result.ledger_document()["balances"]:
        assert abs(entry["closure"]) <= 1e-12 * entry["throughput"]
    ((_, solves),) = result.groups[-1].solves
    assert solves <= 12


# -- simultaneous events, Q1.A13 -------------------------------------------------------------------

STEP, AT = 0.125, 0.95
TAU_LOC = 1e-14 * 1.075


def test_a_vessel_without_its_watch_does_not_pass_the_drain() -> None:
    """Q1.A11's mutation control: without the event the step below m = 0 is not a valid trial."""
    result = _drained()
    assert result.end is not None
    assert (result.end.code, result.end.params["reason"]) == ("time_step_refused", "below_bound")
    last = result.rows[-1]
    assert 100.0 - 1e-7 <= last.t < 100.0 and 0.0 < last.x[0] <= 1e-9


def real(name: str, initial: float = 0.0) -> DiscreteState:
    return DiscreteState(name, "probe", None, initial)


def simultaneous(
    delta: float, priorities: tuple[int, int] = (0, 0), *, reverse: bool = False, **change: Any
) -> RunResult:
    """Q1.A13's probe: x' = 1; a reads t, b reads x. `change`: b's action, further events."""
    problem = SpecProblem(["x"], [("rate", lambda x, p: 1.0 + 0.0 * x["x"], "x")],
                          {"d_a": 0.0, "d_b": 0.0, "p": 0.0})  # fmt: skip
    write_b = change.get("write_b", EventAction("assign", "d_b", 1.0))
    write_a = [EventAction("assign", "d_a", 1.0), *change.get("also_a", ())]
    events = [
        Event("a", "g_a", "rising", priorities[0], tuple(write_a)),
        Event("b", "g_b", "rising", priorities[1], (write_b,)),
        *change.get("more", ()),
    ]
    outputs = [
        output("g_a", lambda x, p: p["t"] - AT),
        output("g_b", lambda x, p: x["x"] - (AT + delta)),
        output("g_c", lambda x, p: p["p"] - 0.5),
        output("g_d", lambda x, p: 0.5 - p["p"]),
    ]
    given = loop_problem(
        problem,
        1.5,
        events=events[::-1] if reverse else events,
        outputs=outputs,
        states=[real("d_a"), real("d_b"), real("p")],
    )
    return run(given, opened(problem, {"x": 0.0}), StepSettings(STEP))


def sequence(result: RunResult) -> list[list[str]]:
    return [[name for name, _ in record.events] for record in result.groups]


def test_two_events_at_one_instant_are_one_group() -> None:
    result = simultaneous(0.0)
    (record,) = result.groups
    assert record.events == (("a", (("d_a", 1.0),)), ("b", (("d_b", 1.0),)))
    assert abs(record.t - AT) <= TAU_LOC and not record.near_threshold
    assert [row.order for row in result.rows].count(0) == 2  # the start and one re-initialisation
    assert simultaneous(0.0, reverse=True).groups == result.groups


def test_the_priority_goes_before_the_id() -> None:
    assert sequence(simultaneous(0.0, (1, 0))) == [["b", "a"]]


@pytest.mark.parametrize(
    ("delta", "groups", "near"),
    [
        (5e-15, [["a", "b"]], [False]),
        (5e-14, [["a", "b"]], [True]),
        (5e-13, [["a"], ["b"]], [True, False]),
        (1e-6, [["a"], ["b"]], [False, False]),
    ],
)
def test_events_a_little_apart(delta: float, groups: list[list[str]], near: list[bool]) -> None:
    result = simultaneous(delta)
    assert sequence(result) == groups
    assert [record.near_threshold for record in result.groups] == near
    assert abs(result.groups[0].t - AT) <= TAU_LOC
    band = 10.0 * F7_DYNAMIC_V1.event_floor("time")
    if len(groups) == 2:
        late = result.groups[1].t - (AT + delta)
        assert -TAU_LOC <= late <= TAU_LOC + band


def test_two_writes_of_one_target() -> None:
    result = simultaneous(0.0, write_b=EventAction("assign", "d_a", 2.0))
    assert result.end is not None and result.end.code == "simultaneous_event_conflict"
    assert dict(result.end.params) == {"target": "d_a", "first": "a", "second": "b"}
    assert abs(result.rows[-1].t - AT) <= TAU_LOC
    same = simultaneous(0.0, write_b=EventAction("assign", "d_a", 1.0))
    assert same.end is None and sequence(same) == [["a", "b"]]


def test_a_cascade_and_its_chattering() -> None:
    raised = (EventAction("assign", "p", 1.0),)
    c = Event("c", "g_c", "rising", 0, (EventAction("assign", "d_b", 3.0),))
    result = simultaneous(1.0, also_a=raised, more=(c,))
    assert result.end is None and sequence(result) == [["a"], ["c"]]
    assert result.groups[0].t == result.groups[1].t
    down = dataclasses.replace(c, actions=(EventAction("assign", "p", 0.0),))
    up = Event("c'", "g_d", "rising", 0, (EventAction("assign", "p", 1.0),))
    ended = simultaneous(1.0, also_a=raised, more=(down, up)).end
    assert ended is not None and ended.code == "event_chattering"
    assert dict(ended.params) == {"event": "c"}


def _ramped(*events: Event) -> RunResult:
    """x' = 1 and y' = d from 0, with the line r = 1 + t; h = 1 s, 2 s."""
    problem = SpecProblem(
        ["x", "y"],
        [
            ("rx", lambda x, p: 1.0 + 0.0 * x["x"], "x"),
            ("ry", lambda x, p: p["d"] + 0.0 * x["y"], "y"),
        ],
        {"r": 1.0, "d": 0.0},
    )
    given = loop_problem(
        problem,
        2.0,
        events=events,
        outputs=[
            output("g_a", lambda x, p: x["x"] - 0.3),
            output("g_b", lambda x, p: x["x"] - 0.7),
            output("line", lambda x, p: p["r"]),
        ],
        states=[real("d")],
        inputs=[TimeInput("r", "piecewise_linear", (0.0, 1.9), (1.0, 2.9))],
    )
    return run(given, opened(problem, {"x": 0.0, "y": 0.0}), StepSettings(1.0))


def test_an_action_reads_a_line_at_its_own_instant() -> None:
    """F7-REVIEW-B, B1: d := r at x = 0.3 is 1.3, so y(2 s) = 1.3 * 1.7. The event at 0.7 s, in the
    same step, is located later and left the line at 1.7."""
    writes = Event("a", "g_a", "rising", 0, (EventAction("assign", "d", "line"),))
    for others in ((), (Event("b", "g_b", "rising", 0, ()),)):
        result = _ramped(writes, *others)
        assert result.end is None
        assert result.rows[-1].x[1] == pytest.approx(2.21, abs=1e-6)


@pytest.mark.parametrize("h", [0.1, 1.0, 5.0])
def test_a_cycle_of_two_events_is_not_a_slide_at_any_step(h: float) -> None:
    """F7-REVIEW-B, B4: x' = d with d := -1 at x = 1 and +1 at x = 0, from 0.5: 40 firings in 40 s,
    1 s apart. At 5 s each one ends a step."""
    problem = SpecProblem(["x"], [("rx", lambda x, p: p["d"] + 0.0 * x["x"], "x")], {"d": 1.0})
    given = loop_problem(
        problem,
        40.0,
        events=[
            Event("full", "high", "rising", 0, (EventAction("assign", "d", -1.0),)),
            Event("empty", "low", "falling", 0, (EventAction("assign", "d", 1.0),)),
        ],
        outputs=[output("high", lambda x, p: x["x"] - 1.0), output("low", lambda x, p: x["x"])],
        states=[real("d", 1.0)],
    )
    result = run(given, opened(problem, {"x": 0.5}), StepSettings(h))
    assert result.end is None
    assert [record.t for record in result.groups] == pytest.approx([k + 0.5 for k in range(40)])


def test_an_event_that_another_one_prevents_is_not_recorded() -> None:
    """x' = v. The event at x = 0.3 stops x, so the one at 0.7, found past it in the same trial,
    does not happen."""
    problem = SpecProblem(["x"], [("rx", lambda x, p: p["v"] + 0.0 * x["x"], "x")], {"v": 1.0})
    given = loop_problem(
        problem,
        2.0,
        events=[
            Event("a", "g_a", "rising", 0, (EventAction("assign", "v", 0.0),)),
            Event("b", "g_b", "rising", 0, ()),
        ],
        outputs=[
            output("g_a", lambda x, p: x["x"] - 0.3),
            output("g_b", lambda x, p: x["x"] - 0.7),
        ],
        states=[real("v", 1.0)],
    )
    result = run(given, opened(problem, {"x": 0.0}), StepSettings(1.0))
    assert result.end is None and sequence(result) == [["a"]]


def test_a_bounded_column_against_its_row_ends_the_run() -> None:
    """w = 0.5 - x with w >= 0 and x' = 1: past x = 0.5 the bound holds w, not its row.
    No outlet and no event is there to say what happens."""
    problem = SpecProblem(
        ["x", "w"],
        [
            ("rx", lambda x, p: p["v"] + 0.0 * x["x"], "x"),
            ("rest", lambda x, p: x["w"] + x["x"] - 0.5, None),
        ],
        {"v": 1.0},
        lower={"w": 0.0},
    )
    given = loop_problem(problem, 2.0)
    result = run(given, opened(problem, {"x": 0.0, "w": 0.5}), StepSettings(0.4))
    assert result.end is not None
    assert (result.end.code, result.end.params["reason"]) == ("time_step_refused", "below_bound")
    assert [row.t for row in result.rows] == [0.0, 0.4]


@pytest.mark.parametrize("witness", [None, "another phase"])
def test_a_prescribed_set_is_tested_at_the_end_of_its_first_step(witness: str | None) -> None:
    """With a witness the step is not made and the point opens by its flash there."""
    model = SimpleNamespace(stability=lambda point, given: SimpleNamespace(witness=witness))
    problem = SimpleNamespace(model=model, point_inputs=lambda point, x: (float(x[0]),))
    state = SimpleNamespace(problem=problem, unproven={"p"})
    state.witnessed = lambda x: RunState.witnessed(cast(Any, state), x)
    given = cast(Any, state), cast(Any, None), bdf(1), F7_DYNAMIC_V1.locator
    search = StepSearch(*given, FixedControl(1.0, 1, 2.0**-30))
    trial = cast(Any, SimpleNamespace(solved=SimpleNamespace(x=np.array([3.0]))))
    found = search._proven(Found(trial, 1))
    if witness is None:
        assert found.trial is trial and found.reopen is None
    else:
        assert found.trial is None and found.reopen == Reopen("kernel", {"p": (3.0,)})


def _tied(row: Any, k: float) -> RunResult:
    """x' = 1, y = x and `row` for z; an event writes k at x = 0.3."""
    problem = SpecProblem(
        ["x", "y", "z"],
        [
            ("rx", lambda x, p: 1.0 + 0.0 * x["x"], "x"),
            ("same", lambda x, p: x["y"] - x["x"], None),
            ("tie", row, None),
        ],
        {"k": 1.0},
    )
    writes = Event("a", "g_a", "rising", 0, (EventAction("assign", "k", k),))
    given = loop_problem(
        problem,
        1.0,
        events=[writes],
        outputs=[output("g_a", lambda x, p: x["x"] - 0.3)],
        states=[real("k", 1.0)],
    )
    return run(given, opened(problem, {"x": 0.0, "y": 0.0, "z": 0.0}), StepSettings(0.25))


@pytest.mark.parametrize(
    ("row", "named"),
    [
        (lambda x, p: p["k"] * (x["z"] - x["y"]), "tie"),
        (lambda x, p: p["k"] * x["z"] - x["y"], "same, tie"),
    ],
    ids=["holds", "fails"],
)
def test_a_block_that_an_event_makes_singular_ends_the_run_by_its_cause(
    row: Any, named: str
) -> None:
    """F7-REVIEW-B, B3. With k = 0 the first row holds for every z, so the held solve converges; the
    second for none, so the solve fails on the singular matrix."""
    result = _tied(row, 0.0)
    assert result.end is not None
    assert (result.end.code, dict(result.end.params)) == ("dae_index_unsupported", {"rows": named})
    assert result.rows[-1].t == pytest.approx(0.3, abs=1e-6)


def test_a_block_that_an_event_makes_nearly_singular_is_noted() -> None:
    result = _tied(lambda x, p: p["k"] * (x["z"] - x["y"]), 3e-9)
    assert result.end is None
    ((at, notice),) = result.limitations
    assert result.groups[0].limitation == notice and at == result.groups[0].t
    assert notice.code == "dae_index_near_singular"
    assert 1e-9 < float(notice.params["rcond"]) < 1e-8
    assert _tied(lambda x, p: p["k"] * (x["z"] - x["y"]), 0.5).limitations == []


# -- F7 rulings R4-7: a closed outlet --------------------------------------------------------------


@pytest.mark.parametrize("rise", [4e-7, 1e-5])
def test_the_checkpoints_cadence_does_not_decide_when_an_outlet_reverses(rise: float) -> None:
    """N' = -y, P = N^1.4, y = (P - p_b) sqrt(P) >= 0. p_b is 1 to 40 s and 1 + `rise` at 200 s, so
    behind the closed outlet a flow inward is asked for. The run ends where that is 1e-6 of the
    outlet's largest flow, y(0) = 2.6627: at 112.4 s with 1e-5, and never with 4e-7."""

    def runs(every: int | None) -> RunResult:
        problem = SpecProblem(
            ["N", "y"],
            [
                ("hold", lambda x, p: -x["y"], "N"),
                ("valve", lambda x, p: x["y"] - (x["N"] ** 1.4 - p["back"]) * x["N"] ** 0.7, None),
            ],
            {"back": 1.0},
            lower={"y": 0.0},
        )
        back = TimeInput("back", "piecewise_linear", (0.0, 40.0, 200.0), (1.0, 1.0, 1.0 + rise))
        given = loop_problem(problem, 150.0, inputs=[back])
        given = dataclasses.replace(given, outlets={"y": ("tank", "out")})
        checkpoints = None if every is None else Checkpoints(lambda body: None, every)
        start = opened(problem, {"N": 2.0, "y": (2.0**1.4 - 1.0) * 2.0**0.7})
        return run(given, start, StepSettings(0.5), Along(checkpoints=checkpoints))

    results = [runs(every) for every in (None, 10, 100)]
    for result in results:
        last = result.rows[-1]
        print(f"\n{rise}: ends {result.end} at {last.t:.7f} s, N {last.x[0]:.12f}")
    for result in results:
        if rise == 4e-7:
            assert result.end is None
            assert result.rows[-1].x == pytest.approx(results[0].rows[-1].x, rel=0, abs=1e-10)
        else:
            assert result.end is not None and result.end.code == "outlet_flow_reversal"
            assert dict(result.end.params) == {"unit": "tank", "port": "out"}
            assert result.rows[-1].t == pytest.approx(112.0, abs=0.5)


# -- inputs ----------------------------------------------------------------------------------------


@pytest.mark.parametrize("h", [0.3, 0.7])
def test_a_breakpoint_ends_a_step_and_the_value_before_it_holds_to_it(h: float) -> None:
    """N' = f(t), f from 1 to 3 at t = 1: N(2) = 4 exactly at order 1, at any length."""
    problem = SpecProblem(["N"], [("n", lambda x, p: p["f"] + 0.0 * x["N"], "N")], {"f": 1.0})
    given = loop_problem(
        problem, 2.0, inputs=[TimeInput("f", "piecewise_constant", (1.0,), (1.0, 3.0))]
    )
    result = run(given, opened(problem, {"N": 0.0}), StepSettings(h))
    assert result.end is None and result.rows[-1].t == 2.0
    assert result.rows[-1].x[0] == pytest.approx(4.0, abs=1e-14)
    assert [record.breakpoint for record in result.groups] == [True]
    assert np.count_nonzero([row.t == 1.0 for row in result.rows]) == 2
