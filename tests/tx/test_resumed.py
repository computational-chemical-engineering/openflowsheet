"""TX-A12: a run under error control that goes on from a checkpoint has the bits of the run that was
not interrupted (`dynamic/resume.py`; TX-design sections 2.5 and 7)."""

from __future__ import annotations

import functools
import itertools
import json
from collections.abc import Callable
from typing import Any

import documents  # type: ignore[import-not-found]
import pytest
from flow_cases import cubic_given, numbers  # type: ignore[import-not-found]

from openflowsheet.canonical import canonical_json
from openflowsheet.dynamic.checkpoint import CheckpointError, decoded, encoded
from openflowsheet.dynamic.control import ErrorControl
from openflowsheet.dynamic.formula import BDF_VARIABLE
from openflowsheet.dynamic.resume import Checkpoints
from openflowsheet.dynamic.stepper import Along, RunResult, StepSettings, resume, run
from openflowsheet.orchestrator.dynamic_policy import TX_DYNAMIC_V1

RTOL = 1e-6


def newest(body: Any) -> float:
    """The s of the checkpoint's state."""
    return float(body["history"][0]["s"])


def facts(result: RunResult, first: int = 0, groups: int = 0) -> dict[str, Any]:
    """What the run shows from its row `first` and its group `groups` on, and its totals."""
    return {
        "rows": [
            (row.t, row.s, row.order, row.x.tobytes(), row.q.tobytes())
            for row in result.rows[first:]
        ],
        "starts": [
            (start.t, start.s, start.x.tobytes(), start.slope_length)
            for start in result.starts
            if start.before > first
        ],
        "events": [repr(group) for group in result.groups[groups:]],
        "ledger": canonical_json(result.ledger_document()),
        "end": result.end,
        "counts": (result.steps, result.solves, result.counts.as_document()),
        "notices": (result.limitations, result.notices),
    }


def differing(whole: Any, rest: Any, body: Any) -> list[str]:
    """What of the resumed run `rest` is not that of `whole`; each is (result, control)."""
    made, control = whole
    accepted = [k for k, row in enumerate(made.rows) if row.order]
    first = accepted[body["counters"]["accepted_steps"] - 1]
    one = facts(made, first, body["events"]["groups"])
    other = facts(rest[0])
    found = [name for name in one if one[name] != other[name]]
    return found + (["control"] if control.memory() != rest[1].memory() else [])


# the registered flowsheets ------------------------------------------------------------------------


@functools.cache
def _whole(case_id: str) -> tuple[Any, list[Any]]:
    made, bodies = documents.with_checkpoints(case_id, RTOL, 1)
    return (made.result, made.control), [json.loads(body) for body in bodies]


def _rest(case_id: str, body: Any) -> Any:
    keep = Checkpoints(lambda body: None, 1)
    made = documents.flowsheet(documents.bound(case_id), case_id, RTOL, keep, body)
    return made.result, made.control


def _tracking(body: Any) -> bool:
    return any(entry[1:] == ["lic", "tracking"] for entry in body["signature"])


#: TX-A12's places, but for the exchange of TX-8.
PLACES: dict[str, tuple[str, Callable[[Any], bool]]] = {
    "TX-4, inside the layer of 0.05 s": (
        "TX-4",
        lambda body: body["t_r"] > 2490.0 and 0.0 < newest(body) < 0.05,
    ),
    "TX-9B, tracking": ("TX-9B", lambda body: _tracking(body) and body["t_r"] > 0.0),
    "TX-9B, first saturated segment": ("TX-9B", lambda body: not _tracking(body)),
}


def _place(name: str) -> tuple[str, Any]:
    """The case, and the body in the middle of the first row of consecutive ones at the place."""
    case_id, there = PLACES[name]
    bodies = _whole(case_id)[1]
    first = next(k for k, body in enumerate(bodies) if there(body))
    last = next((k for k in range(first, len(bodies)) if not there(bodies[k])), len(bodies))
    return case_id, bodies[(first + last) // 2]


@pytest.mark.parametrize("name", PLACES)
def test_a_resumed_flowsheet_has_every_later_bit(name: str) -> None:
    case_id, body = _place(name)
    whole, _ = _whole(case_id)
    rest = _rest(case_id, body)
    assert whole[0].end is None and rest[0].end is None
    assert len(rest[0].rows) > 10
    assert differing(whole, rest, body) == []


# the cubic drum, an event on the pressure armed ---------------------------------------------------

type Drum = tuple[Any, Any, Any, Any]


def _posed(level: float | None) -> Drum:
    write = ("q_drum~p", -1.3e4)
    declared = [("low", lambda x: x["drum~x[p]"] - level, "pressure", "falling", write)]
    given, opening, blocks = cubic_given((), declared if level else [], 20.0)
    return (given, opening, *numbers(given, RTOL, blocks))


@functools.cache
def _level() -> float:
    """The pressure eight steps after the liquid appears, in the drum without an event."""
    given, opening, corrector, control = _posed(None)
    settings = StepSettings(1.0, corrector=corrector, integrator=BDF_VARIABLE)
    rows = run(given, opening, settings, Along(control=control)).rows
    born = next(k for k, row in enumerate(rows) if k and row.order == 0)
    k = given.problem.variable_ids.index("drum~x[p]")
    assert rows[born].x[k] > rows[born + 8].x[k] > rows[born + 9].x[k]
    return float(rows[born + 8].x[k])


def _drum() -> Drum:
    """The drum up to 20 s: liquid appears at about 9 s; the duty is lowered when the pressure falls
    below `_level`, which it does some steps later."""
    return _posed(_level())


def _run(body: Any, every: int, bodies: list[Any]) -> tuple[RunResult, ErrorControl]:
    given, opening, corrector, control = _drum()
    settings = StepSettings(1.0, corrector=corrector, integrator=BDF_VARIABLE)
    keep = Checkpoints(lambda made: bodies.append(json.loads(canonical_json(made))), every)
    if body is None:
        return run(given, opening, settings, Along(None, keep, control)), control
    return resume(given, body, settings, Along(None, keep, control)), control


@functools.cache
def _whole_drum(every: int) -> tuple[Any, list[Any]]:
    bodies: list[Any] = []
    return _run(None, every, bodies), bodies


def test_the_checkpoint_at_an_appearance_is_one_step_later() -> None:
    """One is due at every step: at the step that ends at the appearance there is none, the next
    accepted one has it, and a run from there has every bit, the event on the pressure included."""
    whole, bodies = _whole_drum(1)
    result = whole[0]
    born = next(g for g in result.groups if g.changes)
    acted = next(g for g in result.groups if g.events)
    assert result.end is None and born.t < acted.t < 20.0
    at = next(k for k, row in enumerate(result.rows) if row.t == born.t and row.order == 0)
    accepted = [body["counters"]["accepted_steps"] for body in bodies]
    before = sum(1 for row in result.rows[:at] if row.order)
    assert before not in accepted and before + 1 in accepted
    body = bodies[accepted.index(before + 1)]
    assert body["t_r"] == born.t and [row["order"] for row in body["history"]][:2] == [1, 0]
    rest = _run(body, 1, [])
    assert differing(whole, rest, body) == []


def _from(place: Callable[[Any, Any], bool], change: Callable[[Any], None]) -> list[str]:
    """What differs in the run from the first body at `place`, altered by `change`. A place is
    known by the body and the one of the next step."""
    whole, bodies = _whole_drum(1)
    body = next(body for body, after in itertools.pairwise(bodies) if place(body, after))
    altered = json.loads(json.dumps(body))
    change(altered)
    assert altered != body
    return differing(whole, _run(altered, 1, []), body)


def _ints(body: Any) -> dict[str, int]:
    found: dict[str, int] = body["integrator"]["ints"]
    return found


def _raises_next(body: Any, after: Any) -> bool:
    """The next step is the one after which the order rises, by the count of equal steps."""
    ints = _ints(body)
    return (
        not ints["starting"]
        and body["t_r"] == after["t_r"]
        and ints["steps_at_this_order_and_h"] == ints["order"]
        and _ints(after)["order"] == ints["order"] + 1
    )


def _doubles_next(body: Any, after: Any) -> bool:
    """The length is doubled after the next step, at an order that waits for it."""
    ints, waits = _ints(body), TX_DYNAMIC_V1.integrator.steps.waiting_order
    doubled = _ints(after).get("steps_since_doubling") == 0 and not ints["starting"]
    return bool(doubled and _ints(after)["order"] >= waits)


def _starting(body: Any, after: Any) -> bool:
    return bool(_ints(body)["starting"] and _ints(after)["starting"])


@functools.cache
def _columns() -> list[int]:
    given = _drum()[0]
    names = given.problem.variable_ids
    return [names.index(pair.column) for pair in given.spec.differential_map]


def _apart(body: Any, after: Any) -> bool:
    """X and x differ in the newest row, and steps follow it before the next event."""
    row, columns = body["history"][0], _columns()
    return body["t_r"] == after["t_r"] and encoded(decoded(row["x"])[columns]) != row["X"]


def _drop_row(body: Any) -> None:
    del body["history"][-1]


def _x_for_own(body: Any) -> None:
    for row in body["history"]:
        row["X"] = encoded(decoded(row["x"])[_columns()])


def _count(name: str, value: int) -> Callable[[Any], None]:
    return lambda body: _ints(body).__setitem__(name, value)


def _other_length(body: Any) -> None:
    body["integrator"]["floats"]["h_last"] *= 0.5


CONTROLS: dict[str, tuple[Callable[[Any, Any], bool], Callable[[Any], None]]] = {
    "a history row dropped": (lambda body, _: len(body["history"]) == 3, _drop_row),
    "X replaced by x": (_apart, _x_for_own),
    "steps at this order and h": (_raises_next, _count("steps_at_this_order_and_h", 0)),
    "the length of those steps": (_raises_next, _other_length),
    "steps since the last doubling": (_doubles_next, _count("steps_since_doubling", 0)),
    "starting": (_starting, _count("starting", 0)),
}


@pytest.mark.parametrize("name", CONTROLS)
def test_what_is_changed_in_the_body_changes_a_digit(name: str) -> None:
    assert "rows" in _from(*CONTROLS[name])


# another run --------------------------------------------------------------------------------------


@pytest.mark.parametrize("member", ["id", "version", "order", "h_next", "h_last"])
def test_a_control_s_memory_of_another_kind_is_refused(member: str) -> None:
    body = json.loads(json.dumps(_whole_drum(1)[1][0]))
    if member in ("id", "version"):
        body["integrator"][member] = "other"
    else:
        body["integrator"]["ints" if member == "order" else "floats"].pop(member)
    _refused(body)


@pytest.mark.parametrize("member", ["ints", "floats"])
def test_a_name_that_the_control_does_not_know_is_refused(member: str) -> None:
    body = json.loads(json.dumps(_whole_drum(1)[1][0]))
    body["integrator"][member]["another"] = 1
    _refused(body)


def _refused(body: Any) -> None:
    with pytest.raises(CheckpointError) as refused:
        _run(body, 1, [])
    assert refused.value.coded.params == {"field": "integrator"}
