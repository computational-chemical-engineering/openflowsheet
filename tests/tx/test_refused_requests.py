"""What `submit_run` refuses of a run in time and how it says so (TX-REVIEW-C2: M3, M5, S3, S8).
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import transient_support as support  # type: ignore[import-not-found]

from openflowsheet.application.local import LocalApplication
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
    job = _ended(app, t_end=-1.0)
    assert job.error.message == "schema_invalid(/t_end) at scenario#/t_end"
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
