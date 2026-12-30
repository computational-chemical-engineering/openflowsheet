"""What `submit_run` refuses of a run in time and how it says so (TX-REVIEW-C2: M3, M5, S3, S8)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import transient_support as support  # type: ignore[import-not-found]

from openflowsheet.application.errors import ApplicationError
from openflowsheet.application.local import LocalApplication
from openflowsheet.application.operations import dispatch
from openflowsheet.application.validation import RUNS_IN_TIME
from openflowsheet.messages.render import render_code

WHERE = "/documents/dynamic_scenario"
OPENING = {"instance": "drum", "parameter": "vapor_opening"}


@pytest.fixture
def app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[LocalApplication]:
    support.offer(monkeypatch)
    yield from support.project(tmp_path / "project")


def _input(kind: str, times: list[float], values: list[float]) -> dict[str, Any]:
    return {
        "target": OPENING,
        "trajectory": {"kind": kind, "times": times, "values": values},
    }


def _level_program(role: str = "event") -> dict[str, Any]:
    body = {"op": "sub", "args": [{"v": "L"}, {"p": "h"}]}
    expression = {
        "expression_format": "openflowsheet-expression-v1",
        "quantity_kind": "dimensionless",
        "body": body,
    }
    output = {"id": "o", "role": role, "quantity_kind": "dimensionless", "expression": expression}
    return {
        "program_format": "openflowsheet-functional-v1",
        "names": {
            "variables": {"L": "drum~x[level]"},
            "parameters": {"h": {"kind": "dimensionless", "value": 0.52}},
        },
        "outputs": [output],
        "parameters_from": [],
    }


def _event(*actions: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": "e1",
        "function": {"program": "p", "output": "o"},
        "direction": "rising",
        "priority": 1,
        "actions": list(actions),
    }


def _ended(app: LocalApplication, **scenario: Any) -> Any:
    return support.submitted(app, support.request(support.drum(app, **scenario)))


def _found(app: LocalApplication, **scenario: Any) -> list[tuple[str, str]]:
    error = _ended(app, **scenario).error
    assert error is not None and error.code == "unsupported"
    return [(found["code"], found["pointer"]) for found in error.detail["refusals"]]


# -- M3: a value outside the domain of its parameter -------------------------------------------


@pytest.mark.parametrize(
    ("trajectory", "outside"),
    [
        (_input("piecewise_constant", [60.0], [0.5, 1.7]), [1]),
        (_input("piecewise_constant", [60.0], [-0.3, 0.5]), [0]),
        (_input("piecewise_linear", [60.0, 120.0], [1.2, -0.1]), [0, 1]),
    ],
)
def test_an_input_outside_the_domain_is_refused(
    app: LocalApplication, trajectory: dict[str, Any], outside: list[int]
) -> None:
    assert _found(app, inputs=[trajectory]) == [
        ("parameter_quantity_invalid", f"{WHERE}/inputs/0/trajectory/values/{k}") for k in outside
    ]


def test_a_set_outside_the_domain_is_refused(app: LocalApplication) -> None:
    events = [_event({"set": OPENING, "value": 1.0}), _event({"set": OPENING, "value": 1.7})]
    events[1]["id"] = "e2"
    assert _found(app, inputs=[], events=events, programs={"p": _level_program()}) == [
        ("parameter_quantity_invalid", f"{WHERE}/events/1/actions/0/value")
    ]


def test_the_limits_of_a_domain_are_inside_it(app: LocalApplication) -> None:
    opening = _input("piecewise_constant", [5.0], [0.0, 1.0])
    job = _ended(app, inputs=[opening], t_end=10.0)
    assert job.error is None, job.error


# -- M5: a long refusal -----------------------------------------------------------------------


def _readable(app: LocalApplication, job: Any) -> None:
    assert app.get_job(job.job_id).error == job.error
    assert job.job_id in {found.job_id for found in app.list_jobs().items}


def test_many_findings_give_the_first_and_a_count(app: LocalApplication) -> None:
    steady = ("/instances/1/model/id", "std.flash")
    given = support.drum(app, steady, inputs=[], quasi_steady=["drum"])
    job = support.submitted(app, support.request(given))
    found = job.error.detail["refusals"]
    assert len(found) > 12
    assert job.error.message.endswith(f" and {len(found) - 1} more")
    assert found[0]["code"] in job.error.message and len(job.error.message) <= 2048
    _readable(app, job)


@pytest.mark.parametrize("letter", ["x", "é"])
def test_one_very_long_message_is_cut(app: LocalApplication, letter: str) -> None:
    options = {"atol_columns": {letter * 3000: 1e-9}}
    asked = support.request(support.drum(app), options=options)
    job = support.submitted(app, asked)
    assert job.error is not None and job.error.detail["code"] == "tolerance_target_unknown"
    assert len(job.error.message) == 2048 and job.error.message.endswith("...")
    _readable(app, job)


# -- S3: no Python in a refusal's text --------------------------------------------------------


def test_a_refusal_says_what_and_where_without_python(app: LocalApplication) -> None:
    steady = ("/instances/1/model/id", "std.flash")
    job = support.submitted(app, support.request(support.drum(app, steady, quasi_steady=["drum"])))
    assert "Coded" not in job.error.message and "mappingproxy" not in job.error.message
    explained = app.explain("schema_invalid")
    assert explained.summary != "Refused: schema invalid." and explained.complete


# -- S4: what a `time_step_refused` says ------------------------------------------------------


@pytest.mark.parametrize(
    ("reason", "given", "told"),
    [
        ("step_limit", {}, "max_steps"),
        ("cosimulated_unit_failed", {"unit": "jacket", "detail": "ValueError: none"}, "program"),
        ("exchange_values_invalid", {"unit": "jacket", "detail": "not finite: heat"}, "program"),
    ],
)
def test_each_reason_of_a_refused_step_says_what_to_do(
    reason: str, given: dict[str, str], told: str
) -> None:
    said = render_code("time_step_refused", {"reason": reason, "time": "30", **given})
    assert told in said["action"] and "even the smallest length" not in said["why"]
    for value in given.values():
        assert value in said["summary"]


def test_the_entry_names_each_reason(app: LocalApplication) -> None:
    entry = app.explain("time_step_refused")
    for name in ("step_limit", "cosimulated_unit_failed", "exchange_values_invalid"):
        assert name in entry.why and name in entry.action


# -- S8: the role of an event's function ------------------------------------------------------


@pytest.mark.parametrize("role", ["objective", "constraint", "report"])
def test_an_events_function_has_the_role_event(app: LocalApplication, role: str) -> None:
    events = [_event({"set": OPENING, "value": 1.0})]
    assert _found(app, events=events, programs={"p": _level_program(role)}) == [
        ("functional_program_invalid", f"{WHERE}/events/0/function")
    ]


# -- S5: a flowsheet with a unit that runs in time only ----------------------------------------


def test_the_structure_of_a_flowsheet_in_time_names_the_run(app: LocalApplication) -> None:
    given = support.drum(app)
    found = app.inspect_structure(given["revision"]["revision_id"]).value
    reason = found["not_run_reason"]
    assert "no steady structure" in reason and "submit_run" in reason and "transient" in reason
    assert "well formed" not in reason


# -- C-4, C-5, C-6: what the scenario alone shows is refused before there is a job --------------

DOCUMENT = f"{WHERE}/document"


def _refused(app: LocalApplication, **scenario: Any) -> tuple[str, str]:
    """The pointer and the message of the refusal of a scenario; no job is made."""
    with pytest.raises(ApplicationError) as error:
        dispatch(app, "submit_run", support.request(support.drum(app, **scenario)))
    refusal = error.value.error
    assert refusal.code == "invalid_request" and app.list_jobs().items == ()
    return refusal.detail["pointer"], refusal.message


@pytest.mark.parametrize(
    ("scenario", "pointer", "told"),
    [
        ({"t_end": -1.0}, "/t_end", "t_end is after t0: -1.0, t0 0.0"),
        (
            {"inputs": [_input("piecewise_constant", [60.0], [0.5])]},
            "/inputs/0/trajectory/values",
            "piecewise_constant has one value more than times: 1 time, 1 value",
        ),
        (
            {"inputs": [_input("piecewise_linear", [1.0, 2.0], [0.5])]},
            "/inputs/0/trajectory/values",
            "piecewise_linear has one value per time: 2 times, 1 value",
        ),
        (
            {"inputs": [_input("piecewise_constant", [9.0, 4.0], [0.5, 0.6, 0.7])]},
            "/inputs/0/trajectory/times",
            "the times increase: 4.0 comes after 9.0",
        ),
        (
            {"inputs": [_input("piecewise_constant", [9e9], [0.5, 0.6])]},
            "/inputs/0/trajectory/times/0",
            "every time is before t_end: 9000000000.0",
        ),
        (
            {"inputs": [_input("piecewise_constant", [0.0], [0.5, 0.6])]},
            "/inputs/0/trajectory/times/0",
            "time_input_at_start",
        ),
    ],
)
def test_a_rule_on_the_times_is_stated_at_submission(
    app: LocalApplication, scenario: dict[str, Any], pointer: str, told: str
) -> None:
    where, message = _refused(app, **scenario)
    assert where == DOCUMENT + pointer and told in message


STEP = {"kind": "piecewise_constant", "times": [60.0], "values": [100.0, 120.0]}


@pytest.mark.parametrize(
    ("scenario", "pointer", "told"),
    [
        (
            {"inputs": [{"target": {"id": "n_feed"}, "trajectory": STEP}]},
            "/inputs/0/target",
            "none of the forms fits: `{instance, parameter}`, `{specification}`",
        ),
        (
            {"inputs": [{"target": {"specification": 5}, "trajectory": STEP}]},
            "/inputs/0/target/specification",
            "5 is not of type 'string'",
        ),
        (
            {"initial_condition": {"kind": "steady"}},
            "/initial_condition",
            "none of the forms fits: `{kind: 'steady_at_t0'}`, `{kind: 'specified'}`",
        ),
        ({"initial_condition": {"kind": "specified"}}, "/initial_condition", "`{values}`"),
        ({"record": {"interval_s": 0}}, "/record/interval_s", "0 is less than or equal to"),
        (
            {"events": [_event({"set": OPENING})]},
            "/events/0/actions/0",
            "'value' is a required property",
        ),
        (
            {"events": [{"id": "e1"}]},
            "/events/0",
            "required: 'function', 'direction', 'priority', 'actions'",
        ),
    ],
)
def test_the_schema_points_at_the_member_to_correct(
    app: LocalApplication, scenario: dict[str, Any], pointer: str, told: str
) -> None:
    where, message = _refused(app, **scenario)
    assert where == DOCUMENT + pointer and told in message


def test_a_binder_states_its_rule(app: LocalApplication) -> None:
    twice = [_event(), _event()]
    job = _ended(app, inputs=[], events=twice, programs={"p": _level_program()})
    assert job.error.detail["rule"] == "an event before it has this id"
    assert job.error.detail["pointer"] == f"{WHERE}/events/1/id"


# -- C-7: a flowsheet that runs in time only ---------------------------------------------------


def test_a_steady_check_of_a_flowsheet_in_time_says_where_it_runs(app: LocalApplication) -> None:
    revision_id = support.drum(app)["revision"]["revision_id"]
    asked = {"revision_id": revision_id, "task": "simulation"}
    (check,) = dispatch(app, "validate", asked)["checks"]
    assert check["message"].startswith("mode_unsupported(steady, ")
    assert check["message"].endswith(f"; {RUNS_IN_TIME}")
