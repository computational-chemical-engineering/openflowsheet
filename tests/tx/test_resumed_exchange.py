"""TX-A12 at an exchange of TX-8, on the level of the problem: a run with a co-simulated unit that
goes on from a checkpoint has the bits of the run that was not interrupted (`dynamic/stepper.py`,
`dynamic/resume.py`), and so has its forced replay (`dynamic/forced_replay.py`)."""

from __future__ import annotations

import dataclasses
import functools
import json
import math
import multiprocessing
import struct
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from typing import Any, Final

import numpy as np
import pytest
from cases import (  # type: ignore[import-not-found]
    BDF_VARIABLE,
    Case,
    control_settings,
    corrector_settings,
    opened,
)
from jacket import DATA, Jacket, posed, tank  # type: ignore[import-not-found]
from loop_support import output  # type: ignore[import-not-found]
from test_exchange import LEVEL, _step_at  # type: ignore[import-not-found]
from test_resumed import facts  # type: ignore[import-not-found]

from openflowsheet.canonical import canonical_json
from openflowsheet.dynamic.checkpoint import CheckpointError, decoded, encoded
from openflowsheet.dynamic.control import ErrorControl
from openflowsheet.dynamic.decisions import DecisionLog
from openflowsheet.dynamic.events import Event
from openflowsheet.dynamic.exchange import Deferred
from openflowsheet.dynamic.exchange_record import ExchangeLog
from openflowsheet.dynamic.forced_replay import Replayed, forced_replay, recorded
from openflowsheet.dynamic.resume import Checkpoints
from openflowsheet.dynamic.stepper import Along, RunResult, StepSettings, resume, run
from openflowsheet.schema_check import validate_document
from openflowsheet.units_v2.types import DiscreteState, EventAction

H: Final = DATA["H"]
#: So many steps that only an event or a breakpoint makes a checkpoint due.
NEVER: Final = 10**6


def _breakpoint() -> Case:
    return tank(_step_at(500.0))


def _event(level: float, of: str, power: Any = None) -> Case:
    """The tank with an event that raises the heater's power when the column `of` passes `level`."""
    act = EventAction("assign", "more", 1e4)
    found: Case = dataclasses.replace(
        tank(power),
        events=(Event("high", "high", "rising", 0, (act,)),),
        outputs=(output("high", lambda x, p: x[of] - level, "power"),),
        states=(DiscreteState("more", "test", None, 0.0),),
    )
    return found


CASES: Final[dict[str, Callable[[], Case]]] = {
    "breakpoint": _breakpoint,
    "event with the breakpoint": lambda: _event(7e4, "power", _step_at(500.0)),
    "event inside an interval": lambda: _event(LEVEL, "T"),
}


@dataclasses.dataclass
class Made:
    """A run of `CASES[name]` with a checkpoint at each (body, state of the child)."""

    result: RunResult
    child: Any
    control: ErrorControl
    kept: list[tuple[str, bytes]]

    def at(self, t: float) -> tuple[Any, bytes]:
        return next((body, state) for body, state in self.bodies if _time(body) == t)

    @property
    def bodies(self) -> list[tuple[Any, bytes]]:
        return [(json.loads(text), state) for text, state in self.kept]


def _time(body: Any) -> float:
    return float(body["t_r"] + body["history"][0]["s"])


def _posed(name: str, child: Any) -> tuple[Any, Any, Any, Any]:
    case = CASES[name]()
    norm = case.norm(rtol=1e-6)
    settings = StepSettings(1.0, corrector=corrector_settings(norm), integrator=BDF_VARIABLE)
    given = posed(case, child, H)
    return given, opened(case.problem, case.start), settings, control_settings(norm)


def _run(name: str, every: int, body: Any = None, state: bytes | None = None) -> Made:
    child, kept, states = Jacket(), [], []  # type: ignore[var-annotated]

    def put(made: Any) -> None:
        validate_document("transient-checkpoint.schema.json", made)
        kept.append((canonical_json(made).decode(), states[-1]))

    given, opening, settings, numbers = _posed(name, child)
    control = ErrorControl(numbers)
    keep = Checkpoints(put, every, put_child=states.append)
    along = Along(None, keep, control, None, state)
    if body is None:
        result = run(given, opening, settings, along)
    else:
        result = resume(given, body, settings, along)
    return Made(result, child, control, kept)


@functools.cache
def _whole(name: str, every: int) -> Made:
    return _run(name, every)


def _shown(made: Made, rows: int, groups: int, exchanges: int) -> dict[str, Any]:
    """The last `rows` rows, what follows the first groups and exchanges, and the totals."""
    found = facts(made.result, len(made.result.rows) - rows, groups)
    found["exchanges"] = made.result.exchanges[exchanges:]
    return {**found, "child": made.child.export_state(), "control": made.control.memory()}


def _rest(name: str, every: int, body: Any, state: bytes) -> tuple[int, Any, list[Any], Any]:
    """The resumed run: how many rows it has, what it shows, its child's calls and its bodies."""
    made = _run(name, every, body, state)
    rows = len(made.result.rows)
    return rows, _shown(made, rows, 0, 0), made.child.calls, made.kept


def _differing(name: str, every: int, body: Any, rest: Any) -> list[str]:
    """What of `rest` is not that of the uninterrupted run."""
    whole = _whole(name, every)
    rows, shown, calls, kept = rest
    before = round(_time(body) / H)
    one = _shown(whole, rows, body["events"]["groups"], before)
    found = [key for key in one if one[key] != shown[key]]
    found += ["calls"] if calls != whole.child.calls[before:] else []
    return found + (["bodies"] if kept != whole.kept[len(whole.kept) - len(kept) :] else [])


# (a), (g) ----------------------------------------------------------------------------------------


@pytest.mark.parametrize("n", [1, 37, 50, 99])
def test_a_run_goes_on_from_an_exchange(n: int) -> None:
    """The first exchange that can have a checkpoint, two in the middle, of which one is at a
    breakpoint, and the last: in this process and in a new one. The child is called once for each
    interval that is left."""
    whole = _whole("breakpoint", 1)
    assert [_time(body) for body, _ in whole.bodies] == [k * H for k in range(1, 100)]
    body, state = whole.at(n * H)
    assert (len(body["history"]) == 1) == (n == 50)
    rest = _rest("breakpoint", 1, body, state)
    assert _differing("breakpoint", 1, body, rest) == []
    assert len(rest[2]) == 100 - n and rest[2][0][0] == n * H
    with ProcessPoolExecutor(1, multiprocessing.get_context("spawn")) as pool:
        again = pool.submit(_rest, "breakpoint", 1, body, state).result()
    assert _differing("breakpoint", 1, body, again) == []


def test_the_exchanges_with_a_checkpoint_name_the_state_of_the_child() -> None:
    whole = _whole("breakpoint", 100)
    named = {made.t: made.snapshot for made in whole.result.exchanges if made.snapshot}
    assert named == {_time(body): body["child_state"] for body, _ in whole.bodies}
    assert 5 < len(named) < 20


# (c) ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "places"),
    [
        ("breakpoint", [500.0]),
        ("event with the breakpoint", [510.0]),
        ("event inside an interval", [250.0]),
    ],
)
def test_what_restarts_the_run_makes_a_checkpoint_due(name: str, places: list[float]) -> None:
    """The restart of an exchange makes none due. A breakpoint at an exchange has its checkpoint
    there, before the child; an event that fires there has it at the next exchange."""
    whole = _whole(name, NEVER)
    assert [_time(body) for body, _ in whole.bodies] == places
    for body, state in whole.bodies:
        assert _differing(name, NEVER, body, _rest(name, NEVER, body, state)) == []


# what the body needs, and the refusals ------------------------------------------------------------


def _refused(body: Any, state: bytes | None) -> str:
    with pytest.raises(CheckpointError) as caught:
        _run("breakpoint", 1, body, state)
    return str(caught.value.coded.params["field"])


def test_what_is_changed_changes_a_digit(monkeypatch: pytest.MonkeyPatch) -> None:
    """The child's temperature one ulp off, given with its own hash, and the sums of the ledger."""
    whole = _whole("breakpoint", 1)
    body, state = whole.at(370.0)
    body["ledger"]["given"] = encoded(np.zeros(2))
    found = _differing("breakpoint", 1, body, _rest("breakpoint", 1, body, state))
    assert found == ["ledger", "bodies"]

    body, state = whole.at(370.0)
    restore = Jacket.restore

    def other(self: Any, given: bytes) -> None:
        restore(self, given)
        self.temperature = math.nextafter(self.temperature, math.inf)

    monkeypatch.setattr(Jacket, "restore", other)
    found = _differing("breakpoint", 1, body, _rest("breakpoint", 1, body, state))
    assert {"rows", "exchanges", "child"} <= set(found)


def test_both_sums_go_on_with_their_corrections() -> None:
    """R10-A4: at an exchange where no correction is 0 the run goes on bit for bit, and one that is
    set to 0 or left out shows."""
    sums = ("given", "received")
    found = [
        _time(body)
        for body, _ in _whole("breakpoint", 1).bodies
        if all(decoded(body["ledger"][name])[1] for name in sums)
    ]
    assert len(found) > 20
    for name in (None, *sums):
        body, state = _whole("breakpoint", 1).at(found[len(found) // 2])
        if name is not None:
            total, _ = decoded(body["ledger"][name])
            body["ledger"][name] = encoded(np.array([total, 0.0]))
        differing = _differing("breakpoint", 1, body, _rest("breakpoint", 1, body, state))
        assert ("bodies" in differing) == (name is not None), (name, differing)
        assert name is not None or differing == []


def test_a_state_of_another_child_is_refused() -> None:
    body, state = _whole("breakpoint", 1).at(370.0)
    temperature, lost = struct.unpack(">dd", state)
    other = struct.pack(">dd", math.nextafter(temperature, math.inf), lost)
    assert _refused(body, other) == _refused(body, None) == "child_state"
    without = {name: value for name, value in body.items() if name != "child_state"}
    assert _refused(without, state) == "child_state"


def test_a_body_that_is_not_of_an_exchange_is_refused() -> None:
    body, state = _whole("breakpoint", 1).at(370.0)
    for left_out in ("given", "received"):
        ledger = {name: value for name, value in body["ledger"].items() if name != left_out}
        assert _refused({**body, "ledger": ledger}, state) == "body"
        ledger[left_out] = encoded(np.zeros(1))  # a sum without its correction
        assert _refused({**body, "ledger": ledger}, state) == "body"
    body["history"][0]["s"] *= 0.5
    assert _refused(body, state) == "body"


def test_checkpoints_need_a_place_for_the_state() -> None:
    given, opening, settings, numbers = _posed("breakpoint", Jacket())
    along = Along(checkpoints=Checkpoints(print), control=ErrorControl(numbers))
    with pytest.raises(CheckpointError, match="child_state"):
        run(given, opening, settings, along)
    body, state = _whole("breakpoint", 1).at(370.0)
    with pytest.raises(CheckpointError, match="child_state"):
        resume(given, body, settings, dataclasses.replace(along, child_state=state))


def test_the_sums_in_the_body() -> None:
    whole = _whole("breakpoint", 1)
    body, _ = whole.at(990.0)
    given = [made.mean["duty"] * (made.until - made.t) for made in whole.result.exchanges[:-1]]
    total, correction = decoded(body["ledger"]["given"])
    assert total + correction == math.fsum(given)


# (f): the forced replay ---------------------------------------------------------------------------


@functools.cache
def _recorded(name: str) -> tuple[RunResult, Any, Any]:
    """A run without checkpoints, its decision record and its exchange record, as read back."""
    given, opening, settings, numbers = _posed(name, Jacket())
    control = ErrorControl(numbers)
    control.log = DecisionLog(given.spec.assigned.values)
    result = run(given, opening, settings, Along(control=control))
    record = ExchangeLog(given.exchange, result.exchanges).document()
    entries = canonical_json(control.log.entries)
    return result, json.loads(entries), json.loads(canonical_json(record))


def _replayed(name: str, record: Any) -> tuple[Replayed, list[Any]]:
    """The replay, and the children that were made for it."""
    made: list[Any] = []

    def make() -> Any:
        made.append(Jacket())
        return made[-1]

    given, opening, settings, numbers = _posed(name, Deferred(make))
    served = recorded(given, record)
    return forced_replay(served, opening, settings, numbers, _recorded(name)[1]), made


@pytest.mark.parametrize("name", CASES)
def test_the_replay_has_every_bit_and_makes_no_child(name: str) -> None:
    whole, _, record = _recorded(name)
    again, children = _replayed(name, record)
    assert again.divergence is None and children == []
    assert facts(again.result) == facts(whole)
    assert again.result.exchanges == whole.exchanges and len(whole.exchanges) == 100


@pytest.mark.parametrize("of", ["received", "t", "until"])
def test_a_replay_that_asks_for_something_else_ends_there(of: str) -> None:
    """One recorded number is one ulp off at exchange 37."""
    record = json.loads(json.dumps(_recorded("breakpoint")[2]))
    entry = record["exchanges"][37]
    place, name = (entry["received"], "T") if of == "received" else (entry, of)
    place[name] = math.nextafter(place[name], math.inf)
    again, children = _replayed("breakpoint", record)
    end = again.result.end
    assert end is not None and children == []
    assert (end.code, end.params["reason"]) == ("time_step_refused", "exchange_differs_from_record")
    assert end.params["detail"].startswith("exchange 37 at t = 370.0 s differs from the record")
    assert (end.params["time"], len(again.result.exchanges)) == ("370", 37)
    entries = _recorded("breakpoint")[1]
    there = [e["seq"] for e in entries if e["kind"] == "exchange"][37]
    assert again.divergence is not None
    assert again.divergence.params == {"seq": str(there - 1)}  # the group that has the exchange


def test_a_replay_with_a_record_that_is_too_short_ends_there() -> None:
    record = json.loads(json.dumps(_recorded("breakpoint")[2]))
    del record["exchanges"][99:]
    end = _replayed("breakpoint", record)[0].result.end
    assert end is not None and end.params["reason"] == "exchange_differs_from_record"
    assert end.params["detail"] == "exchange 99 at t = 990.0 s is not in the record"


def test_a_replay_does_not_take_the_unit_s_own_child() -> None:
    given, opening, settings, numbers = _posed("breakpoint", Deferred(Jacket))
    with pytest.raises(ValueError, match="from their record"):
        forced_replay(given, opening, settings, numbers, [])
