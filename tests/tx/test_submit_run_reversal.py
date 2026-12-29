"""A run that comes to the reversal of an outlet's flow, through `submit_run`: the steam drum of
`examples/level-loop-*.json`, whose pressure falls to the back pressure of its two valves (R-1455).
The rows hold where the run ends."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import transient_support as support  # type: ignore[import-not-found]

from openflowsheet.application.local import LocalApplication


@pytest.fixture
def app(tmp_path: Path) -> Iterator[LocalApplication]:
    yield from support.project(tmp_path / "project")


def _step(target: dict[str, str], *values: float) -> dict[str, Any]:
    trajectory = {"kind": "piecewise_constant", "times": [60.0], "values": list(values)}
    return {"target": target, "trajectory": trajectory}


def _run(app: LocalApplication, t_end: float, *inputs: dict[str, Any]) -> dict[str, Any]:
    given = support.drum(app, t_end=t_end, inputs=list(inputs))
    job = support.submitted(app, support.request(given))
    assert (job.error, job.status) == (None, "completed")
    return support.result_of(app, job)


def _duty(value: float) -> dict[str, Any]:
    return _step({"specification": "q_drum"}, 1.7e6, value)


@pytest.mark.parametrize(
    ("duty", "at"), [(-2e6, 101.896932), (-1e6, 128.957341), (-5e5, 165.383518), (-1e5, 275.72237)]
)
def test_the_flow_turns(app: LocalApplication, duty: float, at: float) -> None:
    """Each was `FAILED` by `algebraic_rows`, `drum.route_liquid_0`, up to 1e4 times: the last
    steps were past the reversal, with both flows on 0 against their laws."""
    result = _run(app, 300.0, _duty(duty))
    assert result["end"]["code"] == "outlet_flow_reversal"
    assert result["t_reached"] == pytest.approx(at, abs=1e-5)
    assert result["certificate"]["status"] == "VERIFIED"
    (rows,) = (i for i in result["certificate"]["items"] if i["id"] == "algebraic_rows")
    assert rows["value"] < 1.0


def test_a_vessel_comes_to_rest(app: LocalApplication) -> None:
    """No feed and no duty: the drum blows down to the back pressure, and the flow is 0 there. It
    does not turn round. The run ended `time_step_refused(balance_row_not_closed)` at 3500 s."""
    result = _run(app, 2e4, _duty(0.0), _step({"specification": "n_feed"}, 100.0, 0.0))
    assert (result["t_reached"], result["end"]) == (2e4, None)
    assert result["certificate"]["status"] == "VERIFIED"


@pytest.mark.parametrize("setpoint", [0.7499, 0.74999, 0.7501])
def test_a_valve_that_shuts_from_almost_shut(app: LocalApplication, setpoint: float) -> None:
    """The setpoint leaves the valve open by 1e-4 of its travel or less, and the loop shuts it soon
    after. The first ended `time_step_refused(balance_row_not_closed, drum.u_hold)` at 64.07 s."""
    result = _run(app, 70.0, _step({"instance": "lic", "parameter": "sp"}, 0.5, setpoint))
    assert (result["end"], result["certificate"]["status"]) == (None, "VERIFIED")
    (event,) = result["events"]
    assert (event["id"], event["to"]) == ("controller_regime:lic", {"lic": "saturated_low"})
    assert 63.7 < event["t"] < 64.1
