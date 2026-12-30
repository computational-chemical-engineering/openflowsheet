"""A flow that an event or an exchange takes to or from 0 has the form of its new value at once
(DECISION TX-WO8b-8), as at a breakpoint of an input (DECISION LINE08-F7-ZERO).

The feed of the steam drum is 5e-10 or 5e-12 mol/s, within the tolerance of its specification
(1e-9), so the held solve does not see that it starts or stops. Before the repair a start of either
size ended the run `time_step_refused(domain)`, by an event at 4.9995 s, by an exchange at 5 s."""

from __future__ import annotations

import dataclasses
import sys
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parents[1] / "f7"))

import numpy as np
import pytest
from document_support import REVISION, SCENARIO, bound, changed
from drum_runs import AMOUNT, DUTY, ENERGY, FEED, INTEGRAL, at_rest, drum, feed

from openflowsheet.application.v2_dynamic_run import run_problem
from openflowsheet.dynamic.exchange import Exchange, Flow, Given, joined
from openflowsheet.dynamic.ledger import ConnectionTerm
from openflowsheet.dynamic.opening import open_run
from openflowsheet.dynamic.stepper import RunResult, StepSettings, run

COLUMN = "I@mixed~n[H2O]"


def _event(before: float, after: float) -> Any:
    """The drum bound with an event at about 5 s that sets the feed to `after`: the duty takes the
    content from 4952.88 mol at 0 s to 4461.92 mol then."""
    body = {"op": "sub", "args": [{"v": "N"}, {"p": "n"}]}
    expression = {"expression_format": "openflowsheet-expression-v1", "quantity_kind": "amount"}
    output = {"id": "o", "role": "event", "quantity_kind": "amount"}
    names = {
        "variables": {"N": AMOUNT},
        "parameters": {"n": {"kind": "amount", "value": 4461.9157}},
    }
    program = {
        "program_format": "openflowsheet-functional-v1",
        "names": names,
        "outputs": [{**output, "expression": {**expression, "body": body}}],
        "parameters_from": [],
    }
    event = {
        "id": "e",
        "function": {"program": "p", "output": "o"},
        "direction": "falling",
        "priority": 1,
        "actions": [{"set": {"specification": "n_feed"}, "value": after}],
    }
    state = "/instances/0/parameters"
    revision = [
        ("/instances/1/parameters/volume/value", 0.2),
        ("/specifications/0/value", before),
        ("/specifications/1/value", DUTY),
        (f"{state}/t_spec/value", FEED[0]),
        (f"{state}/p_spec/value", FEED[1]),
    ]
    members = [("/t_end", 12.0), ("/inputs", []), ("/events", [event])]
    scenario = changed(SCENARIO, [*members, ("/programs", {"p": program})])
    return bound(changed(REVISION, revision), scenario)


class _Child:
    """Gives the values in turn."""

    def __init__(self, values: Iterator[float]) -> None:
        self._values = values

    def start(self, t0: float, received: Mapping[str, float]) -> None: ...

    def advance(self, t: float, h: float, received: Mapping[str, float]) -> Given:
        return Given({"feed": next(self._values)}, {})

    def export_state(self) -> bytes | None:
        return None

    def restore(self, state: bytes) -> None: ...

    def close(self) -> None: ...


def _run(found: Any, given: Any) -> tuple[Any, RunResult]:
    problem, state = given.problem, at_rest(found)
    pairs = given.spec.differential_map
    held = {name: state[name] for name in (AMOUNT, ENERGY, INTEGRAL)}
    x = np.array([state[v] for v in problem.variable_ids])
    opening = open_run(problem, pairs, found.policy.solve, x, held)
    return problem, run(given, opening, StepSettings(1.0))


def _by_event(before: float, after: float) -> tuple[Any, RunResult]:
    found = _event(before, after)
    return _run(found, run_problem(found))


def _by_exchange(before: float, after: float) -> tuple[Any, RunResult]:
    found = drum(0.2, [feed([5.0], [before, before])], 15.0)
    given = run_problem(found)
    given = dataclasses.replace(given, spec=dataclasses.replace(given.spec, time_inputs=()))
    flow = Flow("n_feed~p", ConnectionTerm(1, (COLUMN,), (1.0,)))
    child = _Child(iter([before, after, after]))
    return _run(found, joined(given, Exchange("feeder", 5.0, child, {}, {"feed": flow})))


@pytest.mark.parametrize("starts", [False, True])
@pytest.mark.parametrize("size", [1e-2, 5e-10, 5e-12])
@pytest.mark.parametrize("by", [_by_event, _by_exchange], ids=["event", "exchange"])
def test_a_written_flow_has_the_form_of_its_value(by: Any, size: float, starts: bool) -> None:
    before, after = (0.0, size) if starts else (size, 0.0)
    problem, result = by(before, after)
    assert result.end is None
    forms = [
        (old, new)
        for group in result.groups
        for coordinate, _, old, new in group.changes
        if coordinate == "zero_flow_form"
    ]
    assert forms == [("present", "absent") if starts else ("absent", "present")]
    at = problem.variable_ids.index(COLUMN)
    assert result.rows[-1].x[at] == after
