"""The regime of a loop after a jump is the one that admits the new u (`F7-rulings.md` 1.1;
R-1455), through `submit_run`: the steam drum of `examples/level-loop-*.json`, whose setpoints and
back pressures step at 60 s. A valve that a step shuts has no flow; it does not turn the flow
round."""

from __future__ import annotations

import copy
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any, Final

import pytest
import transient_support as support  # type: ignore[import-not-found]
from document_support import REVISION  # type: ignore[import-not-found]

from openflowsheet.application.local import LocalApplication

LOW, HIGH, TRACKING = "saturated_low", "saturated_high", "tracking"
SETPOINT: Final = {"instance": "lic", "parameter": "sp"}
OUT_MIN: Final = ("/instances/2/parameters/out_min/value", 0.05)
#: The pressure of the drum at rest, about 10 bar, and the level's setpoint.
AT_REST: Final = 1e6


@pytest.fixture
def app(tmp_path: Path) -> Iterator[LocalApplication]:
    yield from support.project(tmp_path / "project")


def _step(target: Mapping[str, str], *values: float, **given: Any) -> dict[str, Any]:
    trajectory = {"kind": "piecewise_constant", "times": [60.0], "values": list(values), **given}
    return {"target": dict(target), "trajectory": trajectory}


def _run(
    app: LocalApplication, *edits: Any, end: Any = None, **scenario: Any
) -> dict[str, dict[str, Any]]:
    """The events by id; the run is certified and ends as `end`."""
    given = support.drum(app, *edits, **{"t_end": 100.0, **scenario})
    job = support.submitted(app, support.request(given))
    assert (job.error, job.status) == (None, "completed")
    result = support.result_of(app, job)
    assert result["end"] == end
    assert result["certificate"]["status"] == "VERIFIED"
    return {event["id"]: event for event in result["events"]}


@pytest.mark.parametrize(
    ("values", "edits", "regime"),
    [
        ((0.5, 0.7), [], None),
        ((0.5, 0.76), [], LOW),
        ((0.5, 0.8), [], LOW),
        ((0.5, 0.9), [], LOW),
        ((0.5, 1.5), [], LOW),
        ((0.5, 0.2), [], HIGH),
        ((0.2, 0.5), [("/instances/2/parameters/sp/value", 0.2)], LOW),
        ((0.5, 0.76), [OUT_MIN], LOW),
        ((0.5, 0.9), [OUT_MIN], LOW),
    ],
)
def test_a_setpoint_step(
    app: LocalApplication, values: Sequence[float], edits: Any, regime: str | None
) -> None:
    events = _run(app, *edits, inputs=[_step(SETPOINT, *values)])
    if regime is None:
        assert events == {}
        return
    (event,) = events.values()
    assert (event["id"], event["t"]) == ("controller_regime:lic", 60.0)
    assert (event["from"], event["to"]) == ({"lic": TRACKING}, {"lic": regime})


@pytest.mark.parametrize(
    ("values", "regimes"),
    [
        ((0.5, 0.0, 1.5), [(TRACKING, HIGH), (HIGH, LOW)]),
        ((0.5, 1.5, 0.0), [(TRACKING, LOW), (LOW, HIGH)]),
        ((0.5, 0.9, 0.5), [(TRACKING, LOW), (LOW, TRACKING)]),
    ],
)
def test_a_second_step(app: LocalApplication, values: Any, regimes: Any) -> None:
    """From one limit to the other in one event, and from a limit to between them."""
    given = support.drum(app, t_end=90.0, inputs=[_step(SETPOINT, *values, times=[60.0, 65.0])])
    result = support.result_of(app, support.submitted(app, support.request(given)))
    assert (result["end"], result["certificate"]["status"]) == (None, "VERIFIED")
    assert [event["t"] for event in result["events"]] == [60.0, 65.0]
    assert [(event["from"]["lic"], event["to"]["lic"]) for event in result["events"]] == regimes


def test_an_event_that_sets_the_setpoint(app: LocalApplication) -> None:
    level = {"kind": "dimensionless", "value": 0.52}
    names = {"variables": {"L": "drum~x[level]"}, "parameters": {"most": level}}
    body = {"op": "sub", "args": [{"v": "L"}, {"p": "most"}]}
    form = {"expression_format": "openflowsheet-expression-v1", "quantity_kind": "dimensionless"}
    over = {"id": "over", "role": "event", "quantity_kind": "dimensionless"}
    program = {
        "program_format": "openflowsheet-functional-v1",
        "names": names,
        "outputs": [{**over, "expression": {**form, "body": body}}],
        "parameters_from": [],
    }
    raised = {
        "id": "raised",
        "function": {"program": "level", "output": "over"},
        "direction": "rising",
        "priority": 1,
        "actions": [{"set": SETPOINT, "value": 0.9}],
    }
    events = _run(app, t_end=200.0, events=[raised], programs={"level": program})
    assert events["raised"]["t"] == pytest.approx(165.83, abs=0.01)
    assert events["controller_regime:lic"]["t"] == events["raised"]["t"]
    assert events["controller_regime:lic"]["to"] == {"lic": LOW}


def _with_a_pressure_loop() -> dict[str, Any]:
    """The drum with a second loop, on its pressure, that moves the vapour valve."""
    revision: dict[str, Any] = copy.deepcopy(REVISION)
    loop = copy.deepcopy(next(i for i in revision["instances"] if i["id"] == "lic"))
    loop["id"] = "pic"
    bar = {"kind": "pressure", "unit": "Pa", "dimension": [-1, 1, -2, 0, 0, 0, 0]}
    loop["parameters"]["sp"] |= {**bar, "value": AT_REST, "meaning": "pressure setpoint"}
    loop["parameters"]["pv_span"] |= {**bar, "value": 1e6}
    revision["instances"].append(loop)
    level, out = (next(c for c in revision["connections"] if c["id"] == k) for k in ("LT", "LV"))
    probe = {"probe": {"variable": "drum~x[p]"}}
    to = {"instance": "pic", "port": "pv"}
    revision["connections"] += [
        {**level, "id": "PT", "from": probe, "to": to, "quantity_kind": "pressure"},
        {
            **out,
            "id": "PV",
            "from": {"instance": "pic", "port": "out"},
            "to": {"instance": "drum", "parameter": "vapor_opening"},
        },
    ]
    return revision


@pytest.mark.parametrize(
    ("level", "pressure", "regimes"),
    [
        (0.9, 2.0 * AT_REST, {"lic": LOW, "pic": LOW}),
        (0.9, 0.5 * AT_REST, {"lic": LOW, "pic": HIGH}),
        (0.5, 2.0 * AT_REST, {"pic": LOW}),
    ],
)
def test_two_loops_at_once(
    app: LocalApplication, level: float, pressure: float, regimes: dict[str, str]
) -> None:
    inputs = [
        _step(SETPOINT, 0.5, level),
        _step({"instance": "pic", "parameter": "sp"}, AT_REST, pressure),
    ]
    revision = _with_a_pressure_loop()
    edits = [(f"/{member}", revision[member]) for member in ("instances", "connections")]
    events = _run(app, *edits, t_end=62.0, inputs=inputs)
    assert {k: v for event in events.values() for k, v in event["to"].items()} == regimes
    assert {event["t"] for event in events.values()} == {60.0}


BACK: Final = {"specification": "p_liq"}
TURNED: Final = {"code": "outlet_flow_reversal", "params": {"unit": "drum", "port": "liquid"}}


@pytest.mark.parametrize("setpoint", [0.5, 0.7, 0.2])
def test_a_flow_that_turns_still_ends_the_run(app: LocalApplication, setpoint: float) -> None:
    """A back pressure above the vessel's under an open valve, whether the loop tracks or is at
    its upper limit."""
    inputs = [_step(BACK, 5e5, 2e6), _step(SETPOINT, 0.5, setpoint)]
    _run(app, end=TURNED, inputs=inputs)


def test_no_flow_turns_in_a_shut_valve(app: LocalApplication) -> None:
    """The same back pressure while the setpoint shuts the valve."""
    events = _run(app, t_end=65.0, inputs=[_step(BACK, 5e5, 2e6), _step(SETPOINT, 0.5, 0.9)])
    assert events["controller_regime:lic"]["to"] == {"lic": LOW}
