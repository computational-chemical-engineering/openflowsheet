"""The client's three tasks (`docs/reviews/LINE08-TX-review-C2.md`, question 0) with the served
operations alone (TX-WO17). Everything the client sends comes from an answer: the scenario is the
example of the served schema, changed; the numbers are read with `get_trajectory`.

The expected numbers are the review's, measured before the corrector's repair (R-1453)."""

from __future__ import annotations

import copy
from collections.abc import Iterator
from typing import Any

import pytest
import transient_support as support  # type: ignore[import-not-found]

from openflowsheet.application.local import LocalApplication
from openflowsheet.application.operations import OPERATIONS, dispatch

TO = 3e-4
LEVEL, PRESSURE = "drum~x[level]", "drum~x[p]"


class Client:
    """A caller that has the served tools and nothing else."""

    def __init__(self, app: LocalApplication) -> None:
        self._app = app
        (revision,) = self.call("list_revisions")["items"]
        self._revision = revision
        example = {"artifact_id": "schema:dynamic-scenario", "pointer": "/examples/0", "depth": 12}
        self._example = self.call("get_artifact", **example)["value"]

    def call(self, name: str, **request: Any) -> dict[str, Any]:
        assert "mcp" in OPERATIONS[name].transports
        answer: dict[str, Any] = dispatch(self._app, name, request)
        return answer

    def scenario(self, **changes: Any) -> dict[str, Any]:
        """The example for 30 minutes from the steady state, its feed step kept, with `changes`."""
        quiet = {"t_end": 1800.0, "events": [], "programs": {}}
        revision = {"revision": self._revision["content_sha256"]}
        return {**copy.deepcopy(self._example), **quiet, **revision, **changes}

    def run(self, key: str, scenario: dict[str, Any]) -> str:
        job = self.call(
            "submit_run",
            run_kind={"id": "transient"},
            documents={
                "revision": {"revision_id": self._revision["revision_id"]},
                "dynamic_scenario": {"document": scenario},
            },
            idempotency_key=key,
        )
        job_id: str = job["job_id"]
        while not self.call("wait_job", job_id=job_id, timeout_s=30)["ended"]:
            pass
        assert self.call("get_job_result", job_id=job_id)["verification_status"] == "VERIFIED"
        return job_id

    def summary(self, job_id: str) -> dict[str, dict[str, Any]]:
        listed = self.call("get_trajectory", job_id=job_id)["variables"]
        units = {variable["id"]: variable["unit"] for variable in listed}
        assert (units[LEVEL], units[PRESSURE]) == ("1", "Pa")
        found = self.call("get_trajectory", job_id=job_id, variables=[LEVEL, PRESSURE])
        assert found["complete"] and found["span"] == [0.0, 1800.0]
        return {row["id"]: row for row in found["summary"]}


@pytest.fixture(scope="module")
def client(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Client]:
    for app in support.project(tmp_path_factory.mktemp("tools") / "plant"):
        support.drum(app)
        yield Client(app)


def _at_the_end(found: dict[str, dict[str, Any]]) -> tuple[float, float]:
    return found[LEVEL]["last"]["value"], found[PRESSURE]["last"]["value"]


def test_the_feed_rises_by_a_fifth(client: Client) -> None:
    found = client.summary(client.run("feed", client.scenario()))
    assert _at_the_end(found) == pytest.approx((0.49340, 981.28e3), rel=TO)
    highest = found[LEVEL]["greatest"]
    assert (highest["value"], highest["t"]) == pytest.approx((0.54358, 453.3), rel=TO)


def test_the_set_point_rises_too(client: Client) -> None:
    scenario = client.scenario()
    step = {"kind": "piecewise_constant", "times": [600.0], "values": [0.5, 0.6]}
    target = {"instance": "lic", "parameter": "sp"}
    scenario["inputs"].append({"target": target, "trajectory": step})
    found = client.summary(client.run("set-point", scenario))
    assert _at_the_end(found) == pytest.approx((0.60660, 980.73e3), rel=TO)


def _passes(example: dict[str, Any], limit: float) -> dict[str, Any]:
    """The example's program and event, for the level in place of the pressure."""
    made = copy.deepcopy({name: example[name] for name in ("programs", "events")})
    names, (output,) = made["programs"]["limits"]["names"], made["programs"]["limits"]["outputs"]
    names["variables"] = {"P": LEVEL}
    names["parameters"]["low"] = {"kind": "dimensionless", "value": limit}
    output["quantity_kind"] = output["expression"]["quantity_kind"] = "dimensionless"
    made["events"][0] |= {"direction": "rising", "actions": []}
    return made


@pytest.mark.parametrize(("limit", "instant"), [(0.54, 336.33), (0.55, None)])
def test_when_the_level_passes_a_limit(client: Client, limit: float, instant: float | None) -> None:
    job_id = client.run(f"level-{limit}", client.scenario(**_passes(client._example, limit)))
    result = client.call("get_job_result", job_id=job_id)["result"]["artifact_id"]
    events = client.call("get_artifact", artifact_id=result, pointer="/events", depth=6)["value"]
    if instant is None:
        assert events == []
        return
    (event,) = events
    assert event["t"] == pytest.approx(instant, rel=TO)
    # The limit is only recorded, so the run does not start again there: the rows on both sides.
    near = {"t_from": instant - 60.0, "t_to": instant + 60.0}
    rows = client.call("get_trajectory", job_id=job_id, variables=[LEVEL], **near)["rows"]
    assert all((row[0] < event["t"]) == (row[-1] < limit) for row in rows) and len(rows) > 1


def test_the_client_uses_served_tools_only() -> None:
    pytest.importorskip("mcp")  # the server extra; `default-install` has none
    from openflowsheet.application.bindings import mcp

    served = {tool.name for tool in mcp.tools()}
    used = {"list_revisions", "get_artifact", "submit_run", "wait_job", "get_job_result"}
    assert used | {"get_trajectory"} <= served
