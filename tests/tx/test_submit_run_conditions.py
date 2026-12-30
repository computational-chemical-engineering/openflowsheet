"""Conditions that the scenario holds itself (ADR 0066 Amendment 3, C-2 and C-3; TX-design 14.2),
through `submit_run`: the steam drum of `examples/level-loop-*.json`, whose pressure falls after
its feed steps up at 60 s, and an event at "P less a limit"."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import transient_support as support  # type: ignore[import-not-found]
from test_dynamic_document import limits  # type: ignore[import-not-found]

from openflowsheet.application.local import LocalApplication
from openflowsheet.dynamic.options import options_of

FEED_PRESSURE = "/instances/0/parameters/p_spec/value"


@pytest.fixture
def app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[LocalApplication]:
    support.offer(monkeypatch)
    yield from support.project(tmp_path / "project")


def _pressure(value: float) -> dict[str, Any]:
    return {"kind": "pressure", "value": value}


def _trip(value: Any = None, **members: Any) -> dict[str, Any]:
    """An event where the pressure falls through the limit; with `value`, it sets the duty."""
    duty = {"set": {"specification": "q_drum"}, "value": value}
    return {
        "id": "trip",
        "function": {"program": "limits", "output": "over"},
        "direction": "falling",
        "priority": 1,
        "actions": [] if value is None else [duty],
        **members,
    }


def _run(app: LocalApplication, key: str, *edits: Any, **scenario: Any) -> dict[str, Any]:
    own = ("/revision_id", f"drum-{key}")
    given = support.drum(app, own, *edits, **{"t_end": 200.0, "record": "every_step", **scenario})
    job = support.submitted(app, support.request(given, key))
    assert (job.error, job.status) == (None, "completed")
    result: dict[str, Any] = support.result_of(app, job)
    assert result["certificate"]["status"] == "VERIFIED"
    return result


def _instant(result: dict[str, Any]) -> float:
    (event,) = result["events"]
    assert event["id"] == "trip"
    return float(event["t"])


def test_a_condition_of_the_scenario_trips(app: LocalApplication) -> None:
    """(1), (3): at 9.9 bar, later at 9.85 bar; and with a value that a program computes."""
    without = _run(app, "without")
    assert without["events"] == []
    first, later = (
        _run(app, str(p), events=[_trip()], programs=limits(_pressure(p))) for p in (9.9e5, 9.85e5)
    )
    assert _instant(first) == pytest.approx(96.747, abs=2e-3)
    assert _instant(later) == pytest.approx(156.411, abs=2e-3)
    programs = limits(_pressure(9.9e5))
    names = programs["limits"]["names"]["variables"]
    names["Q"] = "drum~Q[duty]"
    body = {"op": "mul", "args": [{"c": 0.5}, {"v": "Q"}]}
    form = "openflowsheet-expression-v1"
    expression = {"expression_format": form, "quantity_kind": "heat_rate", "body": body}
    half = {"id": "half", "role": "report", "quantity_kind": "heat_rate", "expression": expression}
    programs["limits"]["outputs"].append(half)
    value = {"program": "limits", "output": "half"}
    halved = _run(app, "halved", events=[_trip(value)], programs=programs)
    assert _instant(halved) == _instant(first)
    (event,) = halved["events"]
    assert (event["from"], event["to"]) == ({"q_drum~p": 1.7e6}, {"q_drum~p": 0.85e6})


def test_an_event_without_its_program_is_refused(app: LocalApplication) -> None:
    """The control of the test above: what every such event was before Amendment 3."""
    given = support.drum(app, events=[_trip()])
    error = support.submitted(app, support.request(given)).error
    assert (error.code, error.detail["code"]) == ("unsupported", "functional_program_invalid")
    assert error.detail["pointer"] == "/documents/dynamic_scenario/events/0/function"


def test_a_limit_of_another_kind_is_refused(app: LocalApplication) -> None:
    programs = limits({"kind": "temperature", "value": 450.0})
    given = support.drum(app, events=[_trip()], programs=programs)
    error = support.submitted(app, support.request(given)).error
    where = "/documents/dynamic_scenario/programs/limits/outputs/0/expression/body/args/1"
    assert (error.detail["code"], error.detail["pointer"]) == (
        "expression_dimension_mismatch",
        where,
    )


def test_a_limit_is_a_value_or_a_parameter(app: LocalApplication) -> None:
    """(2): the same instant from the value and from the feed's pressure, set to that value."""
    edit = (FEED_PRESSURE, 9.9e5)
    value, named = (
        _run(app, key, edit, events=[_trip()], programs=limits(limit))
        for key, limit in (("value", _pressure(9.9e5)), ("named", "feed~p[p_spec]"))
    )
    width = options_of({}).rtol * 1e-6 * 200.0
    assert _instant(value) == pytest.approx(_instant(named), abs=width)
