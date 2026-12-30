"""F7-WO5 group 2: time inputs, event groups and functional programs (ADR 0066 D5, D9; E-F7-11,
E-F7-13; Q1.A13 (a), (b), (g))."""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from openflowsheet.compile.casadi_backend import compile_problem
from openflowsheet.compile.spec import EquationSpec, ProblemSpec
from openflowsheet.dynamic.events import Assigned, Event, EventConflictError, applied, group
from openflowsheet.dynamic.functional import (
    FunctionalProblem,
    FunctionalRefusedError,
    program_outputs,
)
from openflowsheet.dynamic.inputs import (
    TimeInput,
    advanced,
    breakpoints,
    input_values,
    segments_at,
)
from openflowsheet.orchestrator.dynamic_policy import F7_DYNAMIC_V1
from openflowsheet.units_v2.types import DiscreteState, EventAction

PRESSURE, SETPOINT = "V1~x[p]", "V1~p[sp]"
MARGIN: dict[str, Any] = {
    "expression_format": "openflowsheet-expression-v1",
    "quantity_kind": "dimensionless",
    "body": {
        "op": "sub",
        "args": [{"op": "div", "args": [{"v": "p"}, {"p": "sp"}]}, {"c": 1.0}],
    },
}
PROGRAM: dict[str, Any] = {
    "program_format": "openflowsheet-functional-v1",
    "names": {"variables": {"p": PRESSURE}, "parameters": {"sp": SETPOINT}},
    "outputs": [
        {
            "id": "over",
            "role": "event",
            "quantity_kind": "dimensionless",
            "expression": MARGIN,
        },
        {
            "id": "clock",
            "role": "event",
            "quantity_kind": "time",
            "expression": {"builtin": "time"},
        },
    ],
    "parameters_from": [],
}
KINDS = ({PRESSURE: "pressure"}, {SETPOINT: "pressure"})


def _outputs(program: Any) -> Any:
    return program_outputs(program, *KINDS)


def _problem() -> ProblemSpec:
    row = EquationSpec("row", lambda x, o, p, a: x[PRESSURE] - p[SETPOINT], "algebraic")
    return ProblemSpec("probe", (PRESSURE,), (row,), (SETPOINT,), {SETPOINT: 2.0e6})


# -- time inputs --


def test_a_constant_trajectory_has_the_old_value_up_to_its_breakpoint() -> None:
    step = TimeInput("a", "piecewise_constant", (60.0, 90.0), (1.0, 2.0, 4.0))
    ramp = TimeInput("b", "piecewise_linear", (100.0, 200.0), (10.0, 13.0))
    inputs = (step, ramp)
    assert breakpoints(inputs) == (60.0, 90.0, 100.0, 200.0)
    held = segments_at(inputs, 0.0)
    assert input_values(inputs, held, 60.0) == {"a": 1.0, "b": 10.0}
    for t in breakpoints(inputs):
        held = advanced(inputs, held, t)
        assert held == segments_at(inputs, t)
        assert step.value(held["a"], t) == {60.0: 2.0}.get(t, 4.0)
    assert [ramp.value(1, t) for t in (100.0, 150.0, 200.0)] == [10.0, 11.5, 13.0]
    assert ramp.value(0, 100.0) == 10.0
    assert ramp.value(2, 500.0) == 13.0


@pytest.mark.parametrize("values", [(0.0, 50.0), (50.0, 0.0), (0.0, -50.0)])
def test_a_line_to_or_from_zero_stays_off_it(values: tuple[float, float]) -> None:
    """R-1260: v max(s, 1e-10) at the part s of the segment from its zero end."""
    assert F7_DYNAMIC_V1.locator.c_loc_algebraic == 1e-10
    ramp = TimeInput("a", "piecewise_linear", (0.0, 1.0), values)
    v = values[0] + values[1]
    parts = {0.0: 1e-10, 1e-11: 1e-10, 0.5: 0.5, 1.0: 1.0}
    if values[0] == 0.0:
        assert {s: ramp.value(1, s) for s in parts} == {s: v * part for s, part in parts.items()}
    else:
        assert {s: ramp.value(1, 1.0 - s) for s in parts} == {s: v * p for s, p in parts.items()}
    # the constant pieces, and a line between two zeros, are exactly 0
    assert ramp.value(0, 0.0) == values[0] and ramp.value(2, 1.0) == values[1]
    assert TimeInput("a", "piecewise_linear", (0.0, 1.0), (0.0, 0.0)).value(1, 0.5) == 0.0


@pytest.mark.parametrize(
    ("kind", "times", "values", "member"),
    [
        ("piecewise_constant", (1.0, 1.0), (1.0, 2.0, 3.0), "times"),
        ("piecewise_constant", (1.0,), (1.0,), "values"),
        ("piecewise_linear", (1.0,), (1.0,), "times"),
        ("piecewise_linear", (1.0, 2.0), (1.0, 2.0, 3.0), "values"),
    ],
)
def test_an_inconsistent_trajectory_names_its_member(
    kind: Any, times: Any, values: Any, member: str
) -> None:
    assert TimeInput("a", kind, times, values).problem()[0] == member


# -- E-F7-11 --

STATES = (
    DiscreteState("d_a", "probe", (0, 1, 2), 0),
    DiscreteState("d_b", "probe", (0, 1), 0),
)
START = Assigned({"d_a": 0, "d_b": 0}, {"q": 5.0})


def _event(name: str, priority: int, *actions: EventAction) -> Event:
    return Event(name, "f", "rising", priority, actions)


def _run(*events: Event, outputs: Any = None) -> Any:
    located = [(0.95, event) for event in events]
    return applied(group(located, 1e-13), START, outputs or {}, STATES)


def test_simultaneous_events_apply_in_priority_then_id_order() -> None:
    write_a, write_b = EventAction("assign", "d_a", 1), EventAction("assign", "d_b", 1)

    def sequence(first: int, second: int, turned: bool = False) -> Any:
        events = [_event("a", first, write_a), _event("b", second, write_b)]
        return _run(*(events[::-1] if turned else events)).sequence

    equal = sequence(0, 0)
    assert equal == (("a", (("d_a", 1.0),)), ("b", (("d_b", 1.0),)))
    assert sequence(0, 0, turned=True) == equal
    # control: with the two priorities exchanged the sequence, an R0 fact, is another one
    assert sequence(0, 1) == equal
    assert sequence(1, 0) == equal[::-1]
    assert sequence(1, 0) != sequence(0, 1)


def test_every_value_is_read_before_the_group() -> None:
    swap = _run(
        _event("a", 0, EventAction("set", "q", "new")),
        _event("b", 1, EventAction("set", "r", "old")),
        outputs={"new": 7.0, "old": 5.0},
    )
    assert swap.after.parameters == {"q": 7.0, "r": 5.0}
    assert swap.after.states == START.states


def test_two_values_for_one_target_are_a_conflict_and_equal_ones_one_write() -> None:
    one = _event("a", 0, EventAction("assign", "d_a", 1))
    with pytest.raises(EventConflictError) as refused:
        _run(one, _event("b", 0, EventAction("assign", "d_a", 2)))
    assert refused.value.coded.code == "simultaneous_event_conflict"
    assert dict(refused.value.coded.params) == {"target": "d_a", "first": "a", "second": "b"}
    same = _run(one, _event("b", 0, EventAction("assign", "d_a", 1)))
    assert same.after.states == {"d_a": 1, "d_b": 0}


def test_a_value_outside_the_domain_or_the_adjacency_is_refused() -> None:
    states = (DiscreteState("d", "probe", (0, 1, 2), 0, adjacent=((0, 1), (1, 2))),)
    before = Assigned({"d": 0}, {})
    for value in (2, 7):
        event = _event("a", 0, EventAction("assign", "d", value))
        with pytest.raises(EventConflictError) as refused:
            applied([event], before, {}, states)
        assert refused.value.coded.code == "discrete_state_not_adjacent"


def test_a_group_is_what_lies_within_its_width() -> None:
    a, b, c = (_event(name, 0) for name in "abc")
    assert group([(1.0, b), (1.0 + 1e-13, a), (1.1, c)], 1e-12) == (a, b)
    assert group([], 1.0) == ()


# -- functional programs --


def test_values_and_derivatives_come_from_one_graph() -> None:
    functional = FunctionalProblem(_problem(), _outputs(PROGRAM))
    x = np.array([3.0e6])
    over, clock = functional.values(x, 12.5, {SETPOINT: 2.0e6}).values()
    assert (over, clock) == (0.5, 12.5)
    found = functional.gradients(x, 12.5, {SETPOINT: 2.0e6})
    assert found is not None
    by_x, by_p = found
    assert by_x.data == pytest.approx((1 / 2.0e6,), rel=1e-15)
    assert by_x.indices == (0,)  # `clock` reads no column
    assert by_p.col_ids == (SETPOINT, "t")
    assert sorted(by_p.data) == pytest.approx([-3.0e6 / 2.0e6**2, 1.0], rel=1e-15)


def test_a_program_does_not_move_the_problem() -> None:
    """E-F7-13."""
    problem = _problem()
    before = compile_problem(problem).metadata
    FunctionalProblem(problem, _outputs(PROGRAM))
    after = compile_problem(problem).metadata
    assert after.model_version == before.model_version
    assert after.constants_sha256 == before.constants_sha256


def _changed(path: str, value: Any) -> dict[str, Any]:
    program = copy.deepcopy(PROGRAM)
    *parents, last = [int(p) if p.isdigit() else p for p in re.split("/(?![^[]*])", path)[1:]]
    held: Any = program
    for part in parents:
        held = held[part]
    held[last] = value
    return program


@pytest.mark.parametrize(
    ("path", "value", "pointer"),
    [
        ("/code", "import os", ""),
        ("/outputs/0/expression", {"builtin": "eval"}, "/outputs/0/expression/builtin"),
        ("/outputs/0/expression", {"python": "1"}, "/outputs/0/expression"),
        ("/outputs/0/expression", "0" * 64, "/outputs/0/expression"),
        ("/outputs/0/quantity_kind", "pressure", "/outputs/0/quantity_kind"),
        ("/outputs/1/quantity_kind", "pressure", "/outputs/1/quantity_kind"),
        ("/outputs/1/id", "over", "/outputs/1/id"),
        ("/names/variables/p", "V9~x[p]", "/names/variables/p"),
        ("/names/variables/q[a/b]", "V9~x[p]", "/names/variables/q[a~1b]"),
        ("/names/parameters/sp", {"kind": "presure", "value": 1.0}, "/names/parameters/sp"),
        ("/names/parameters/sp", {"value": 1.0}, "/names/parameters/sp"),
    ],
)
def test_a_program_outside_the_schema_is_refused(path: str, value: Any, pointer: str) -> None:
    with pytest.raises(FunctionalRefusedError) as refused:
        _outputs(_changed(path, value))
    assert refused.value.coded.code == "functional_program_invalid"
    assert refused.value.coded.params == {"pointer": pointer}
    assert refused.value.pointer == pointer


def test_what_a_program_does_not_read_is_refused() -> None:
    source = [{"document_kind": "economics", "sha256": "0" * 64}]
    with pytest.raises(FunctionalRefusedError) as refused:
        _outputs(_changed("/parameters_from", source))
    assert refused.value.coded.code == "construct_unavailable"
    assert refused.value.pointer == "/parameters_from"
    point = {**MARGIN, "body": {"q": "vf", "at": "cv"}}
    with pytest.raises(FunctionalRefusedError) as unread:
        _outputs(_changed("/outputs/0/expression", point))
    assert unread.value.coded.code == "expression_invalid"
    assert unread.value.pointer == "/outputs/0/expression/body"


def test_a_value_with_its_kind_is_a_constant_of_the_row() -> None:
    """C-3: the same values as with a parameter of the problem, and no derivative by it."""
    x, given = np.array([3.0e6]), {SETPOINT: 2.0e6}
    held = _changed("/names/parameters/sp", {"kind": "pressure", "value": 2000000})
    by_id, by_value = (FunctionalProblem(_problem(), _outputs(p)) for p in (PROGRAM, held))
    assert [*by_id.values(x, 1.0, given).values()] == [*by_value.values(x, 1.0, given).values()]
    assert [*by_value.values(x, 1.0, {SETPOINT: 1.0}).values()] == [0.5, 1.0]
    found = by_value.gradients(x, 1.0, given)
    assert found is not None and SETPOINT not in {found[1].col_ids[j] for j in found[1].indices}
    # `p / sp - 1` is linear in p with the value, not with the parameter, which may change
    assert [list(f.slopes(x, 1.0, given).values())[0] for f in (by_id, by_value)] == [
        {0: None},
        {0: 5e-7},
    ]


def test_the_two_schemas_are_registered() -> None:
    schemas = Path(__file__).resolve().parents[2] / "schemas"
    registered = json.loads((schemas / "registry.json").read_text(encoding="utf-8"))
    for name in ("dynamic-scenario.schema.json", "functional-program.schema.json"):
        assert name in registered
        assert (schemas / name).is_file()
