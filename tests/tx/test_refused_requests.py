"""What `submit_run` refuses of a run in time and how it says so (TX-REVIEW-C2: M3, M5, S3, S8).
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import transient_support as support  # type: ignore[import-not-found]

from openflowsheet.application.local import LocalApplication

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
