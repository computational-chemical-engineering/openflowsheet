"""The exchange with a co-simulated unit (`dynamic/exchange.py`): TX-8 on the level of the problem
(TX-A1, A5 without its ratio, A6, A14; `docs/design/TX-design.md` section 6), each check with a
control that fails it."""

from __future__ import annotations

import dataclasses
import functools
import json
from collections.abc import Mapping
from typing import Any

import pytest
from cases import (  # type: ignore[import-not-found]
    BDF_VARIABLE,
    control_settings,
    corrector_settings,
    opened,
)
from jacket import (  # type: ignore[import-not-found]
    DATA,
    TX8,
    Exchanging,
    Jacket,
    cosimulated,
    exchange,
    posed,
    tank,
)
from loop_support import output  # type: ignore[import-not-found]
from registered import IDAS, PROBE  # type: ignore[import-not-found]

from openflowsheet.dynamic import exchange as exchanges
from openflowsheet.dynamic.control import ErrorControl
from openflowsheet.dynamic.decisions import DecisionLog
from openflowsheet.dynamic.events import Event
from openflowsheet.dynamic.exchange import Given, joined, times_of
from openflowsheet.dynamic.index import IndexGuard
from openflowsheet.dynamic.inputs import TimeInput
from openflowsheet.dynamic.regroup import Regroup
from openflowsheet.dynamic.resume import Checkpoints, restored
from openflowsheet.dynamic.run_rows import read_history
from openflowsheet.dynamic.stepper import Along, Beginning, StepSettings, _Loop
from openflowsheet.schema_check import validate_document
from openflowsheet.units_v2.types import DiscreteState, EventAction

H = DATA["H"]
EVENT = "exchange:jacket"


@functools.cache
def tx8(step: float = H, rtol: float = 1e-6) -> Exchanging:
    return cosimulated(step, rtol)


def met(made: Exchanging) -> list[tuple[str, float]]:
    """The groups of the run with a declared or a generated event, in order."""
    return [(name, group.t) for group in made.result.groups for name, _ in group.events]


def got(made: Exchanging, name: str) -> dict[float, float]:
    """The value `name` that the child had from each exchange on."""
    return {t: received[name] for t, _, received in made.child.calls}


# TX-8 -------------------------------------------------------------------------------------------


@pytest.mark.parametrize("rtol", [1e-4, 1e-6, 1e-8])
def test_the_registered_case(rtol: float) -> None:
    """TX-A1, or A5 at 1e-4, A6, and the steps of E-TX-2."""
    made = tx8(rtol=rtol)
    assert made.result.end is None
    assert made.error() <= 100.0 * rtol
    assert made.result.steps <= 5 * IDAS["cases"]["TX-8"][f"{rtol:g}"]["steps"]
    assert made.result.steps <= 1.5 * PROBE["TX-8"][rtol][0]


@pytest.mark.parametrize("rtol", [1e-6, 1e-8])
def test_the_condition_after_every_exchange(rtol: float) -> None:
    """TX-A17."""
    made = tx8(rtol=rtol)
    problem = made.case.problem
    first = IndexGuard(problem, problem.pairs).algebraic_condition(made.result.rows[0].x)
    groups = [group.algebraic for group in made.result.groups]
    assert len(groups) == 100
    for found in (first, *groups):
        assert found.rcond_1 > 1e-7 and found.notice is None


@pytest.mark.parametrize(("part", "name"), [(1, "H"), (2, "H/2"), (4, "H/4")])
def test_the_splitting_error(part: int, name: str) -> None:
    """The distance from the coupled equations is the registered one, first order in H: that of the
    co-simulated system, which the run meets within C rtol. At rtol = 1e-10 the first four digits
    are the registered ones (measured, not tested: H/4 is 3e-9 from the next one)."""
    made = tx8(H / part, 1e-8)
    registered = float(TX8["splitting_error"][name])
    assert abs(made.error("monolithic") - registered) <= 100.0 * 1e-8
    assert len(made.child.calls) == 100 * part


@pytest.mark.parametrize("rtol", [1e-6, 1e-8])
def test_the_interface_keeps_the_heat(rtol: float) -> None:
    """TX-A14."""
    made = tx8(rtol=rtol)
    assert [t for t, _, _ in made.child.calls] == [n * H for n in range(100)]
    assert met(made) == [(EVENT, n * H) for n in range(100)]
    found = made.interface
    assert abs(found["received"] - made.child.lost) <= 1e-12 * made.child.lost
    assert abs(found["closure"]) <= 1e-12 * found["given"]
    assert made.child.lost == pytest.approx(float(TX8["heat_exchanged_J"]), rel=1e-6)


def test_a_flux_from_the_start_of_the_interval() -> None:
    """The control of A1 and A14. The ledger has what the child says, so its closure is blind to
    it."""
    made = cosimulated(H, 1e-6, child=Jacket(sampled=True))
    (mutation,) = TX8["mutations"]
    assert made.error() == pytest.approx(float(mutation["E"]), rel=1e-3)
    found = made.interface
    missed = (found["received"] - made.child.lost) / tx8().child.lost
    assert missed == pytest.approx(float(mutation["interface_defect_relative"]), rel=1e-3)
    assert abs(found["closure"]) <= 1e-12 * found["given"]


def test_an_owner_that_takes_less_than_it_is_given() -> None:
    """The control of the ledger's own closure."""
    found = cosimulated(H, 1e-6, case=tank(taken=0.99)).interface
    assert found["closure"] / found["given"] == pytest.approx(-0.01, rel=1e-9)


def test_the_ledger_has_the_interface() -> None:
    document = tx8().result.ledger_document()
    validate_document("balance-ledger.schema.json", document)
    (found,) = document["interfaces"]
    assert (found["unit"], found["flow"]) == ("jacket", "duty")
    (balance,) = document["balances"]
    assert balance["net_inflow"] == pytest.approx(found["received"], rel=1e-12)


# the child is called once per interval ----------------------------------------------------------

#: The tank reaches it inside an interval.
LEVEL = 306.4


def _with_an_event(*powers: float) -> Any:
    """The heater goes down to 3e4 W when the tank reaches `LEVEL`; `powers` in place of that, one
    of each of so many events."""
    events = [
        Event("hot" + "!" * k, "hot", "rising", 0, (EventAction("assign", "set", power),))
        for k, power in enumerate(powers or (3e4,))
    ]
    return dataclasses.replace(
        tank(),
        events=tuple(events),
        outputs=(output("hot", lambda x, p: x["T"] - LEVEL, "temperature"),),
        states=(DiscreteState("set", "test", None, DATA["q_h"]),),
    )


def test_refused_steps_and_events_do_not_call_the_child() -> None:
    """The first length is too long, so that steps are refused."""
    log = DecisionLog()
    made = cosimulated(H, 1e-6, case=_with_an_event(), log=log, h_initial=H)
    assert made.control.rejected > 0
    assert len(made.child.calls) == 100
    ((_, at),) = [entry for entry in met(made) if entry[0] == "hot"]
    before = H * (at // H)
    assert before + 1.0 < at < before + H - 1.0
    # the interval of the event keeps what it began with, and the next one has the new value
    power = got(made, "power")
    assert (power[before], power[before + H]) == (DATA["q_h"], 3e4)
    assert abs(made.interface["closure"]) <= 1e-12 * made.interface["given"]
    assert abs(made.interface["received"] - made.child.lost) <= 1e-12 * made.child.lost
    logged = [(e["kind"], e["r0"]["id"]) for e in log.entries if e["kind"] in ("event", "exchange")]
    kinds = {"hot": "event"}
    assert logged == [(kinds.get(name, "exchange"), name) for name, _ in met(made)]


def test_a_child_that_a_refused_step_calls_is_counted(monkeypatch: pytest.MonkeyPatch) -> None:
    """The control of the count."""
    child, without = Jacket(), _Loop._without_step

    def again(self: Any, found: Any) -> None:
        child.advance(self.state.t, H, {"T": 300.0, "power": 0.0})
        without(self, found)

    monkeypatch.setattr(_Loop, "_without_step", again)
    made = cosimulated(H, 1e-6, child=child, case=_with_an_event(), h_initial=H)
    assert len(child.calls) == 100 + made.control.rejected + made.control.unsolved > 100


def test_a_run_that_ends_inside_an_interval() -> None:
    """The child is ahead of it, and the result says to which time."""
    made = cosimulated(H, 1e-6, case=_with_an_event(3e4, 2e4))
    assert made.result.end.code == "simultaneous_event_conflict"
    last, t = made.result.exchanges[-1], made.result.rows[-1].t
    assert last.t < t < last.until == last.t + H
    ahead = last.mean["duty"] * (last.until - t)
    assert made.interface["closure"] == pytest.approx(-ahead, rel=1e-6)


# the order of an instant, and its time ----------------------------------------------------------


def _step_at(t: float) -> TimeInput:
    return TimeInput("set", "piecewise_constant", (t,), (5e4, 8e4))


def test_a_set_point_that_steps_at_an_exchange() -> None:
    """The child gets the column solved with the new value; the exchange is the last group."""
    made = cosimulated(H, 1e-6, case=tank(_step_at(500.0)))
    power = got(made, "power")
    assert (power[490.0], power[500.0]) == (5e4, 8e4)
    there = [group for group in made.result.groups if group.t == 500.0]
    assert [(g.breakpoint, [name for name, _ in g.events]) for g in there] == [
        (True, []),
        (False, [EVENT]),
    ]
    assert len(made.child.calls) == 100


def test_an_event_that_follows_a_breakpoint_at_an_exchange() -> None:
    """The step of the set point sets off an event at the same instant: a further group, still
    before the exchange."""
    act = EventAction("assign", "more", 1e4)
    case = dataclasses.replace(
        tank(_step_at(500.0)),
        events=(Event("high", "high", "rising", 0, (act,)),),
        outputs=(output("high", lambda x, p: x["power"] - 7e4, "power"),),
        states=(DiscreteState("more", "test", None, 0.0),),
    )
    made = cosimulated(H, 1e-6, case=case)
    there = [[n for n, _ in g.events] for g in made.result.groups if g.t == 500.0]
    assert there == [[], ["high"], [EVENT]]
    assert got(made, "power")[500.0] == 9e4
    assert len(made.child.calls) == 100


def test_an_event_of_the_state_at_an_exchange() -> None:
    """L-TX-2: the level is the temperature that the undisturbed run has at 500 s, so that the
    event function is 0 there. It fires once the function is past its band, just after the exchange
    (FINDING TX-WO8a-A), which has the old value; the unit gets the new one an interval later."""
    level = tx8().grid[500.0]["T"]
    act = EventAction("assign", "set", 3e4)
    case = dataclasses.replace(
        tank(),
        events=(Event("hot", "hot", "rising", 0, (act,)),),
        outputs=(output("hot", lambda x, p: x["T"] - level, "temperature"),),
        states=(DiscreteState("set", "test", None, DATA["q_h"]),),
    )
    made = cosimulated(H, 1e-6, case=case)
    ((_, at),) = [entry for entry in met(made) if entry[0] == "hot"]
    assert 500.0 <= at < 500.0 + 1e-4
    power = got(made, "power")
    assert (power[500.0], power[500.0 + H]) == (DATA["q_h"], 3e4)
    assert len(made.child.calls) == 100
    assert abs(made.interface["closure"]) <= 1e-12 * made.interface["given"]


def test_an_exchange_before_the_other_groups(monkeypatch: pytest.MonkeyPatch) -> None:
    """The control: the child would hold the old value for the whole interval."""
    at, loops = Regroup.at, []
    begun = _Loop.__init__

    def kept(self: Any, *given: Any, **named: Any) -> None:
        begun(self, *given, **named)
        loops.append(self)

    def exchange_first(self: Regroup, *given: Any) -> None:
        (loop,) = loops
        loop.exchanger.exchange()
        at(self, *given)

    monkeypatch.setattr(_Loop, "__init__", kept)
    monkeypatch.setattr(Regroup, "at", exchange_first)
    made = cosimulated(H, 1e-6, case=tank(_step_at(500.0)))
    assert next(r for t, _, r in made.child.calls if t == 500.0)["power"] == 5e4


def test_a_breakpoint_beside_an_exchange(monkeypatch: pytest.MonkeyPatch) -> None:
    """3 x 0.1 is not 0.3: the breakpoint is at exchange 3 all the same."""
    third = 3 * 0.1
    assert third != 0.3
    made = cosimulated(0.1, 1e-6, case=tank(_step_at(0.3)), t_end=1.0)
    assert [r["power"] for _, _, r in made.child.calls] == [5e4] * 3 + [8e4] * 7
    assert [g.t for g in made.result.groups if g.breakpoint] == [third]

    # the control: a breakpoint a little later than the exchange, kept where it is
    monkeypatch.setattr(exchanges, "_aligned", lambda given, times, step: given)
    after = tank(_step_at(third + 5e-11))
    late = cosimulated(0.1, 1e-6, case=after, t_end=1.0)
    assert [r["power"] for _, _, r in late.child.calls] == [5e4] * 4 + [8e4] * 6


def test_the_last_exchange_is_one_step_before_the_horizon(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ten steps of 0.1 s to 1 s are ten calls."""
    made = cosimulated(0.1, 1e-6, t_end=1.0)
    assert [t for t, _, _ in made.child.calls] == [n * 0.1 for n in range(10)]
    assert made.result.rows[-1].t == made.result.exchanges[-1].until == 1.0

    def added(t0: float, t_end: float, step: float) -> tuple[float, ...]:
        times = [t0]
        while times[-1] < t_end:
            times.append(times[-1] + step)
        return tuple(times)

    # the control: times by adding up, 0.1 ten times is 0.9999999999999999
    monkeypatch.setattr(exchanges, "times_of", added)
    assert len(cosimulated(0.1, 1e-6, t_end=1.0).child.calls) == 11


def test_the_times() -> None:
    assert times_of(5.0, 6.0, 0.25) == (5.0, 5.25, 5.5, 5.75, 6.0)
    assert times_of(0.0, 10.0, 10.0 * (1.0 + 5e-10))[-1] == 10.0
    for t_end, step in ((10.0, 3.0), (10.0, 10.0 * (1.0 + 2e-9)), (1.0, 2.0), (1.0, 0.0)):
        with pytest.raises(ValueError, match="step"):
            times_of(0.0, t_end, step)
    twice = TimeInput("set", "piecewise_constant", (0.3, 3 * 0.1), (1.0, 2.0, 3.0))
    with pytest.raises(ValueError, match="two breakpoints"):
        posed(tank(twice), Jacket(), 0.1, 1.0)


@pytest.mark.parametrize("mean", [{}, {"duty": 1.0, "leak": 2.0}, {"duty": float("nan")}])
def test_a_child_that_gives_other_flows(mean: Mapping[str, float]) -> None:
    class Wrong(Jacket):
        def advance(self, t: float, h: float, received: Mapping[str, float]) -> Given:
            return Given(mean, {})

    end = cosimulated(H, 1e-6, child=Wrong()).result.end
    assert end.code == "time_step_refused"
    assert {**end.params, "detail": None} == {
        "reason": "exchange_values_invalid",
        "time": "0",
        "unit": "jacket",
        "detail": None,
    }


# the place of a checkpoint ----------------------------------------------------------------------


def _parts(child: Jacket, keep: Checkpoints | None) -> tuple[Any, Any, Any]:
    """The problem of the run with a set point that steps at the exchange at 500 s, and what the
    loop is made with."""
    case = tank(_step_at(500.0))
    norm = case.norm(rtol=1e-6)
    settings = StepSettings(1.0, corrector=corrector_settings(norm), integrator=BDF_VARIABLE)
    given = posed(case, child, H)
    start = Beginning.at(given, opened(case.problem, case.start))
    control = ErrorControl(control_settings(norm))
    return given, start, (settings, Along(None, keep, control))


@pytest.mark.parametrize("n", [37, 50])
def test_a_checkpoint_at_an_exchange_is_before_the_child(n: int) -> None:
    """Every body is that of an exchange, after the other groups of its instant and before the child
    advances; with the child's own state and the flows held until then, the run goes on from
    it bit for bit."""
    child, kept = Jacket(), []

    def put(body: dict[str, Any]) -> None:
        ledger = loop.result.ledger
        held = loop.result.exchanges[-1].mean, (ledger.given.copy(), ledger.received.copy())
        kept.append((json.dumps(body), len(child.calls), child.export_state(), held))

    given, start, rest = _parts(child, Checkpoints(put, 1, put_child=lambda state: None))
    loop = _Loop(given, start, *rest)

    def begin() -> None:
        loop.regroup.at_start()
        loop.exchanger.start()

    whole = loop.run(begin)
    assert [calls for _, calls, _, _ in kept] == list(range(1, 100))
    text, _, state, (mean, sums) = kept[n - 1]
    body = json.loads(text)
    assert body["t_r"] + body["history"][0]["s"] == n * H
    assert (len(body["history"]) == 1) == (n == 50)

    again = Jacket()
    given, _, rest = _parts(again, None)
    given.problem.set_values(mean)
    control, history = rest[1].control, read_history(body)
    integrator = body["integrator"]
    control.recall(history[0].order, integrator["ints"], integrator["floats"])
    later = _Loop(given, Beginning(history[0], (), body["t_r"]), *rest)
    restored(later.state, body)
    later.result.ledger.given, later.result.ledger.received = sums
    result = later.run(lambda: later.exchanger.resume(state, body["child_state"]))
    assert later.state.t == DATA["t_end"] and len(again.calls) == 100 - n

    def bits(rows: Any) -> list[Any]:
        return [(row.t, row.s, row.order, row.x.tobytes(), row.q.tobytes()) for row in rows]

    assert bits(result.rows[1:]) == bits(whole.rows[-len(result.rows) + 1 :])
    # the later run has no checkpoints, so its exchanges name no state after the first
    assert result.exchanges[0] == whole.exchanges[n]
    later_ones = [dataclasses.replace(made, snapshot=None) for made in whole.exchanges[n + 1 :]]
    assert result.exchanges[1:] == later_ones
    assert result.ledger.given.tobytes() == whole.ledger.given.tobytes()
    assert again.export_state() == child.export_state()


def test_a_run_without_an_exchange_has_no_interface() -> None:
    given = tank().posed(10.0)
    assert given.interfaces == ()
    assert joined(given, exchange(H, Jacket())).interfaces[0].flow == "duty"
