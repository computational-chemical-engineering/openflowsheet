"""The certificate against the documents (`verify/trajectory_times.py` and `trajectory_events.py`;
TX-design section 7, items 5 to 9): what a sound run may do, and what each check finds."""

from __future__ import annotations

import ast
import dataclasses
import functools
import sys
from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any

sys.path.insert(0, str(Path(__file__).parents[1] / "f7"))

import drum_runs  # type: ignore[import-not-found]
import numpy as np
import pytest
import stored_runs  # type: ignore[import-not-found]
import test_certificate as shared  # type: ignore[import-not-found]

import openflowsheet.dynamic as dynamic
from openflowsheet.application.v2_dynamic_run import run_problem
from openflowsheet.dynamic.inputs import TimeInput
from openflowsheet.dynamic.spec import Horizon
from openflowsheet.dynamic.trajectory import TrajectoryRow
from openflowsheet.orchestrator.dynamic_policy import TX_DYNAMIC_V1
from openflowsheet.verify.trajectory import certify_trajectory
from openflowsheet.verify.trajectory_checks import _AT_AN_EVENT
from openflowsheet.verify.trajectory_steps import step_error
from openflowsheet.verify.trajectory_times import times_found

#: The cubic drum's pressure falls below it at 7.184 s.
LEVEL = 2478988.658577277


# instants and breakpoints, on rows alone ---------------------------------------------------------


def _given(times: tuple[float, ...], exchanges: tuple[float, ...] = ()) -> Any:
    held = TimeInput("a", "piecewise_constant", times, tuple(range(len(times) + 1)))
    spec = SimpleNamespace(horizon=Horizon(0.0, 10.0), time_inputs=(held,))
    exchange = SimpleNamespace(times=exchanges) if exchanges else None
    return SimpleNamespace(spec=spec, exchange=exchange)


def _rows(*places: tuple[float, float]) -> list[TrajectoryRow]:
    """(t, s) of each; s = 0 is a restart."""
    return [TrajectoryRow(t, int(s > 0.0), np.zeros(1), s) for t, s in places]


def _wrong(given: Any, rows: Any, breaks: tuple[float, ...], ended: bool = False) -> set[str]:
    groups = [SimpleNamespace(t=t, breakpoint=True) for t in breaks]
    found = times_found(given, rows, groups, ended)
    return {name for name, worst in found.items() if not worst.holds}


WHOLE = _rows((0.0, 0.0), (4.0, 4.0), (4.0, 0.0), (10.0, 6.0))


def test_a_run_that_meets_its_times() -> None:
    assert _wrong(_given((4.0,)), WHOLE, (4.0,)) == set()
    # one at t0 is of the start, one after the horizon is not met
    assert _wrong(_given((0.0, 4.0, 11.0)), WHOLE, (4.0,)) == set()
    # one at the horizon has its group there
    assert _wrong(_given((4.0, 10.0)), WHOLE, (4.0, 10.0)) == set()
    assert _wrong(_given((4.0, 10.0)), WHOLE, (4.0,)) == {"breakpoints"}


def test_a_typed_end() -> None:
    """The run may stop before the horizon, and at a breakpoint before its group is recorded."""
    half = _rows((0.0, 0.0), (4.0, 4.0))
    assert _wrong(_given((4.0,)), half, (), ended=True) == set()
    assert _wrong(_given((4.0,)), half, ()) == {"instants", "breakpoints"}
    assert _wrong(_given((3.0,)), half, (), ended=True) == {"breakpoints"}


@pytest.mark.parametrize("breaks", [(), (4.0, 4.0), (4.0, 5.0), (5.0,)])
def test_breakpoints_that_are_not_those_of_the_inputs(breaks: tuple[float, ...]) -> None:
    assert _wrong(_given((4.0,)), WHOLE, breaks) == {"breakpoints"}


def test_the_rounding_of_a_stop() -> None:
    """A stop is met at its own time, whatever its restart and its s add up to."""
    r, stop = next(
        (0.1 * j, 0.1 * k)
        for j in range(1, 60)
        for k in range(j + 1, 90)
        if 0.1 * j + (0.1 * k - 0.1 * j) != 0.1 * k
    )
    rows = _rows((0.0, 0.0), (r, r), (r, 0.0), (stop, stop - r), (stop, 0.0), (10.0, 10.0 - stop))
    assert _wrong(_given((r, stop)), rows, (r, stop)) == set()
    assert _wrong(_given((r,), exchanges=(0.0, stop, 10.0)), rows, (r,)) == set()


def test_a_run_that_does_not_begin_at_t0_or_has_a_time_of_its_own() -> None:
    assert _wrong(_given(()), _rows((1.0, 0.0), (10.0, 9.0)), ()) == {"instants"}
    assert _wrong(_given(()), _rows((0.0, 0.0), (4.1, 4.0), (10.0, 10.0)), ()) == {"instants"}


# runs --------------------------------------------------------------------------------------------


def _outcomes(stored: Any) -> dict[str, str]:
    return {item.id: item.outcome for item in certify_trajectory(stored).items}


def test_two_breakpoints_close_together() -> None:
    given = drum_runs.feed([5.0, 5.5], [100.0, 200.0, 150.0])

    def binding() -> Any:
        return dataclasses.replace(drum_runs.drum(0.2, [given], 20.0), policy=TX_DYNAMIC_V1)

    posed = stored_runs.documented(binding(), stored_runs.opened_drum, 1e-6)
    made = stored_runs.made(posed, lambda: run_problem(binding()))
    assert [group.t for group in made.result.groups if group.breakpoint] == [5.0, 5.5]
    found = certify_trajectory(made.stored)
    assert found.clean, found.items


def test_a_record_at_intervals_has_its_times() -> None:
    found = _outcomes(stored_runs.drum(1e-6, 0.2, 60.0, interval=7.0).stored)
    assert {name for name, outcome in found.items() if outcome == "unsupported"} == {
        "balance_rows",
        "start_steps",
        "step_errors",
        "declared_events",
    }
    assert set(found.values()) == {"pass", "unsupported"}


@functools.cache
def _event() -> Any:
    return shared._drum_with(LEVEL)


def _event_time(made: Any) -> float:
    (t,) = [group.t for group in made.stored.groups if group.events]
    return float(t)


def test_an_event_at_the_time_of_a_breakpoint() -> None:
    """The feed gets a value, its own, at the instant of the event."""
    at = _event_time(_event())
    made = shared._drum_with(LEVEL, stop=at)
    assert [g.t for g in made.stored.groups if g.breakpoint] == [at]
    assert any(group.events for group in made.stored.groups)
    found = certify_trajectory(made.stored)
    assert found.clean, found.items


def _written(made: Any, change: Any) -> Any:
    """The stored run with `change(value)` in what its event wrote."""
    groups = [
        dataclasses.replace(
            group,
            events=tuple(
                (name, tuple((target, change(value)) for target, value in writes))
                for name, writes in group.events
            ),
        )
        for group in made.stored.groups
    ]
    return dataclasses.replace(made.stored, groups=groups)


def test_a_value_that_a_program_gives() -> None:
    """The duty becomes the event's own function at the state before the event."""
    made = shared._drum_with(LEVEL, value="low")
    found = certify_trajectory(made.stored)
    assert found.clean, found.items
    assert _outcomes(_written(made, lambda v: v + 1e-3 * abs(v)))["event_values"] == "fail"


def test_an_event_that_the_documents_do_not_have() -> None:
    groups = [
        dataclasses.replace(group, events=tuple(("other", writes) for _, writes in group.events))
        for group in _event().stored.groups
    ]
    found = _outcomes(dataclasses.replace(_event().stored, groups=groups))
    assert found["event_values"] == found["declared_events"] == "fail"


@pytest.mark.parametrize("direction", ["falling", "either"])
def test_the_direction_of_an_event(direction: str) -> None:
    """The pressure falls through the level: an event that is declared `rising` was none."""
    stored = _event().stored

    def bound(way: str) -> Any:
        given = stored.bind()
        (event,) = given.spec.events
        events = (dataclasses.replace(event, direction=way),)
        return dataclasses.replace(given, spec=dataclasses.replace(given.spec, events=events))

    right = dataclasses.replace(stored, bind=lambda: bound(direction))
    assert _outcomes(right)["declared_events"] == "pass"
    wrong = dataclasses.replace(stored, bind=lambda: bound("rising"))
    assert _outcomes(wrong)["declared_events"] == "fail"


@pytest.mark.parametrize("order", [1, 2, 3, 4, 5])
def test_the_error_of_a_step_with_equal_lengths(order: int) -> None:
    """For s^(k+1) with equal steps h the error of BDF k is (k + 1)! h^(k+1) / (k + 1)."""
    h = 0.25
    nodes = [-h * j for j in range(order + 1)]
    values = np.array([[node ** (order + 1)] for node in nodes])
    error = step_error(order, nodes, values, h, np.array([h ** (order + 1)]))
    known = float(np.prod(np.arange(1, order + 2))) * h ** (order + 1) / (order + 1)
    assert error[0] == pytest.approx(known, rel=1e-12)


# the typed ends ----------------------------------------------------------------------------------

#: The errors that end a run, with the coded reason as their argument.
ENDING = {"RunEndError", "EventConflictError", "IndexRefusedError"}
#: The ends that no event gives: the last step that was stored was not ended by one.
WITHOUT_AN_EVENT = {
    "time_step_refused": "the next step has no solution or no length",
    "event_location_failed": "raised before the step is accepted",
    "balance_source_unexplained": "raised before the step is accepted",
    "initial_state_undetermined": "of the opening",
}


def _ends(tree: ast.AST) -> Iterator[str]:
    """The codes in every function of `tree` that makes one of the errors `ENDING`."""
    for function in ast.walk(tree):
        if not isinstance(function, ast.FunctionDef):
            continue
        calls = [node for node in ast.walk(function) if isinstance(node, ast.Call)]
        named = [(node.func.id, node) for node in calls if isinstance(node.func, ast.Name)]
        if any(name in ENDING for name, _ in named):
            codes = [node.args[0] for name, node in named if name == "Coded"]
            yield from (str(code.value) for code in codes if isinstance(code, ast.Constant))


def test_every_typed_end_is_known_as_one_of_an_event_or_not() -> None:
    """A code that is new in the loop has to be put in `_AT_AN_EVENT` or in the list here: else a
    sound run that it ends is `FAILED` by `start_steps`."""
    (directory,) = dynamic.__path__
    found = {
        code
        for path in Path(directory).glob("*.py")
        for code in _ends(ast.parse(path.read_text(encoding="utf-8")))
    }
    assert found == _AT_AN_EVENT | WITHOUT_AN_EVENT.keys()
