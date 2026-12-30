"""The run kind `transient` through `submit_run` (`docs/design/TX-design.md` section 7, TX-WO6): the
request, its refusals and the documents of a job. The registered cases are in
`test_submit_run_cases.py`."""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import transient_support as support  # type: ignore[import-not-found]
from documents import bound, scenario  # type: ignore[import-not-found]

from openflowsheet import __version__
from openflowsheet.application import v2_time_route as transient
from openflowsheet.application.local import LocalApplication
from openflowsheet.application.operations import dispatch
from openflowsheet.dynamic.checkpoint import program_sha256
from openflowsheet.dynamic.trajectory import TrajectoryReader
from openflowsheet.messages.render import render_code
from openflowsheet.runs.time_files import TimeFiles
from openflowsheet.schema_check import validate_document

SHORT = 30.0
BACK = {"target": {"specification": "p_vap"}}


@pytest.fixture
def app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[LocalApplication]:
    support.offer(monkeypatch)
    yield from support.project(tmp_path / "project")


def _pressed(app: LocalApplication) -> dict[str, Any]:
    """The steam drum whose vapour side goes above its pressure at 20 s."""
    trajectory = {"kind": "piecewise_constant", "times": [20.0], "values": [5e5, 1.5e6]}
    given: dict[str, Any] = support.drum(
        app, t_end=60.0, record="every_step", inputs=[{**BACK, "trajectory": trajectory}]
    )
    return given


def test_a_run_from_the_request_to_the_result(app: LocalApplication) -> None:
    given = support.case(app, "TX-4", t_end=SHORT, inputs=[])
    job = support.submitted(app, support.request(given))
    assert (job.error, job.status) == (None, "completed")
    made, result = support.files(app, job), support.result_of(app, job)
    validate_document("transient-result.schema.json", result)
    assert (result["t_reached"], result["end"], result["checkpoints"]) == (SHORT, None, [])
    answer = dispatch(app, "get_job_result", {"job_id": job.job_id})
    assert answer["result"]["artifact_id"] == f"{job.job_id}:run/result.json"
    # the certificate's status is the job's, and nothing here says more than it does
    assert answer["verification_status"] == result["certificate"]["status"]
    assert result["statistics"]["steps"] == sum(result["statistics"]["order_histogram"].values())
    assert result["statistics"]["jacobians"] >= result["statistics"]["steps"]
    manifest = json.loads(made["trajectory/manifest.json"])
    assert manifest["complete"] and manifest["fields"] == ["t", "s", "order", "slope_length", "x"]
    times = [
        e.progress.time_s for e in app.list_job_events(job.job_id, limit=500).items if e.progress
    ]
    told = [t for t in times if t is not None]
    assert told == sorted(told) and told[0] == 0.0 and told[-1] == SHORT


def test_the_same_request_twice_has_the_same_bits(app: LocalApplication) -> None:
    """The result too, with checkpoints: what has the job's id are the files that name a run or
    another file."""
    given, options = support.case(app, "TX-4", t_end=SHORT, inputs=[]), {"checkpoint_every": 5}
    asked = [support.request(given, key, options=options) for key in ("a", "b")]
    first, second = (support.submitted(app, one) for one in asked)
    assert first.job_id != second.job_id
    one, other = support.files(app, first), support.files(app, second)
    assert one.keys() == other.keys()
    assert one["result.json"] == other["result.json"]
    own = {n for n in one if one[n] != other[n]}
    named = ("trajectory/manifest", "decision-records/", "checkpoints/")
    assert own == {n for n in one if n.startswith(named)}


def test_the_result_names_its_program_and_its_checkpoints(app: LocalApplication) -> None:
    given, options = support.case(app, "TX-4", t_end=SHORT, inputs=[]), {"checkpoint_every": 5}
    job = support.submitted(app, support.request(given, options=options))
    result, made = support.result_of(app, job), support.files(app, job)
    validate_document("transient-result.schema.json", result)
    assert result["program"] == {"version": __version__, "sha256": program_sha256()}
    assert len(result["checkpoints"]) > 1
    for one in result["checkpoints"]:
        document = json.loads(made[one["name"]])
        body = document["body"]
        assert document["inputs"]["program"] == result["program"]["sha256"]
        assert one["accepted_steps"] == body["counters"]["accepted_steps"]
        assert one["t"] == body["t_r"] + body["history"][0]["s"]


def test_an_item_without_a_finite_value_is_a_failed_certificate(
    app: LocalApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A stored row says an order that the rows before it do not give: the job ends completed."""
    rows = TimeFiles.rows

    def changed(self: TimeFiles) -> Any:
        found = rows(self)
        at = next(k for k, row in enumerate(found) if row.order == 2)
        found[at] = dataclasses.replace(found[at], order=5)
        return found

    monkeypatch.setattr(TimeFiles, "rows", changed)
    given = support.case(app, "TX-4", t_end=SHORT, inputs=[])
    job = support.submitted(app, support.request(given))
    assert (job.error, job.status) == (None, "completed")
    certificate = support.result_of(app, job)["certificate"]
    assert certificate["status"] == "FAILED"
    (item,) = [item for item in certificate["items"] if item["outcome"] == "fail"]
    assert (item["id"], item["value"], item["reason"]) == ("balance_rows", None, "not_finite")


def test_the_default_policy_is_the_kinds_one(app: LocalApplication) -> None:
    """ADR 0066 Amendment 3 C-4: left out, `submit_run` fills in `default`."""
    given = support.case(app, "TX-4", t_end=5.0, inputs=[])
    named = support.request(given, "named")
    left_out = {k: v for k, v in support.request(given, "left-out").items() if k != "policy_id"}
    results = []
    for asked in (named, left_out, {**left_out, "policy_id": "default", "idempotency_key": "d"}):
        job = support.submitted(app, asked)
        assert (job.error, job.status) == (None, "completed")
        results.append(support.files(app, job)["result.json"])
    assert len(set(results)) == 1


def test_a_chunk_closes_at_the_cadence(app: LocalApplication) -> None:
    given = support.case(app, "TX-4", t_end=SHORT, inputs=[])
    job = support.submitted(app, support.request(given, options={"checkpoint_every": 10}))
    result = support.result_of(app, job)
    chunks = result["trajectory"]["chunks"]
    assert len(chunks) == -(-result["statistics"]["steps"] // 10) and chunks[1]["rows"] == 10


def test_a_typed_end_is_a_completed_job(app: LocalApplication) -> None:
    job = support.submitted(app, support.request(_pressed(app)))
    result = support.result_of(app, job)
    assert (job.error, job.status) == (None, "completed")
    assert result["end"] == {
        "code": "outlet_flow_reversal",
        "params": {"unit": "drum", "port": "vapor"},
    }
    assert result["t_reached"] == 20.0
    said = render_code(result["end"]["code"], result["end"]["params"])
    assert "vapor of drum" in said["summary"] and "valve" in said["action"]
    assert sum(c["rows"] for c in result["trajectory"]["chunks"]) > result["statistics"]["steps"]


def test_a_cancelled_job_keeps_its_rows(
    app: LocalApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    given = support.case(app, "TX-4", t_end=SHORT, inputs=[])
    whole = support.files(app, support.submitted(app, support.request(given, "whole")))
    follow, seen = transient._Follow.__call__, []

    def cancelling(self: Any, state: Any) -> None:
        seen.append(state.t)
        if len(seen) == 13:
            app.cancel_job(self._host.job_id)
        follow(self, state)

    monkeypatch.setattr(transient._Follow, "__call__", cancelling)
    asked = support.request(given, "cut", options={"checkpoint_every": 5})
    job = support.submitted(app, asked)
    made = support.files(app, job)
    assert (job.error, job.status) == (None, "cancelled") and "result.json" not in made
    assert "trajectory/manifest.json" not in made
    name = max(n for n in made if n.startswith("trajectory/manifest-"))
    manifest = json.loads(made[name])
    assert not manifest["complete"] and [c["rows"] for c in manifest["chunks"]] == [6, 5, 2]
    kept = b"".join(made[f"trajectory/chunk-{k:06d}.bin"] for k in range(3))
    assert whole["trajectory/chunk-000000.bin"].startswith(kept)
    ids = bound("TX-4").problem.variable_ids
    assert TrajectoryReader(manifest, ids, made.get).rows()[-1].t == seen[-1]


# -- what does not start ---------------------------------------------------------------------------


def _error(app: LocalApplication, asked: dict[str, Any]) -> Any:
    job = support.submitted(app, asked)
    assert job.status == "failed" and support.files(app, job) == {}
    return job.error


@pytest.mark.parametrize(
    ("options", "code", "pointer"),
    [
        ({"rtol": 1e-2}, "schema_invalid", "/options/rtol"),
        ({"rtol": 1e-11}, "schema_invalid", "/options/rtol"),
        ({"atol": {"pressure": 0.0}}, "schema_invalid", "/options/atol/pressure"),
        ({"atol_columns": {"drum~x[p]": -1}}, "schema_invalid", "/options/atol_columns/drum~0x[p]"),
        ({"max_order": 6}, "schema_invalid", "/options/max_order"),
        ({"h_max": 0.0}, "schema_invalid", "/options/h_max"),
        ({"h_initial": 0.0}, "schema_invalid", "/options/h_initial"),
        ({"max_steps": 0}, "schema_invalid", "/options/max_steps"),
        ({"checkpoint_every": 0}, "schema_invalid", "/options/checkpoint_every"),
        ({"forced_replay": True}, "schema_invalid", "/options"),
        ({"atol": {"torque": 1.0}}, "tolerance_target_unknown", "/options/atol/torque"),
        ({"atol_columns": {"x": 1.0}}, "tolerance_target_unknown", "/options/atol_columns/x"),
    ],
)
def test_an_option_that_is_not_one(
    app: LocalApplication, options: dict[str, Any], code: str, pointer: str
) -> None:
    error = _error(app, support.request(support.case(app, "TX-4"), options=options))
    assert (error.detail["code"], error.detail["pointer"]) == (code, pointer)
    assert error.code == ("invalid_request" if code == "schema_invalid" else "unsupported")


def test_another_policy(app: LocalApplication) -> None:
    given = support.case(app, "TX-4", t_end=SHORT, inputs=[])
    asked = {**support.request(given), "policy_id": "F7-dynamic-v1"}
    error = _error(app, asked)
    assert (error.code, error.detail) == ("not_found", {"pointer": "/policy_id"})


def test_documents_that_do_not_run(app: LocalApplication) -> None:
    stale = support.case(app, "TX-4", revision="0" * 64)
    error = _error(app, support.request(stale, "stale"))
    assert error.detail["code"] == "scenario_revision_mismatch"
    assert error.detail["pointer"] == "/documents/dynamic_scenario/revision"
    fills = scenario("TX-4", {})["initial_condition"]  # and nothing of the controller
    empty = support.case(app, "TX-9B", initial_condition=fills)
    error = _error(app, support.request(empty, "empty"))
    assert error.detail["code"] == "initial_state_undetermined"
    assert error.detail["pointer"] == "/documents/dynamic_scenario/initial_condition"


def test_a_start_that_the_kernel_refuses_is_a_refusal(
    app: LocalApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    from openflowsheet.application import v2_time_start
    from openflowsheet.phase.types import FlashError

    def refused(*_: Any) -> Any:
        raise FlashError("no phase split")

    monkeypatch.setattr(v2_time_start, "open_run", refused)
    error = _error(app, support.request(support.case(app, "TX-4")))
    assert (error.code, error.detail["code"]) == ("unsupported", "initial_solve_not_converged")
    assert error.detail["outcome"] == "EVALUATION_ERROR"


def test_a_validation_needs_no_scenario(app: LocalApplication) -> None:
    from t07_corpus import CORPUS

    support.committed(app, {**CORPUS["SYN-001-nominal"](), "revision_id": "steady"})
    given = support.case(app, "TX-9B")
    asked = {"revision_id": given["revision"]["revision_id"], "task": "transient"}
    report = dispatch(app, "validate", asked)
    assert (report["status"], report["checks"][0]["result"]) == ("READY_FOR_TRANSIENT", "PASS")
    assert dispatch(app, "validate", {**asked, "task": "simulation"})["status"] == "INVALID"
    report = dispatch(app, "validate", {"revision_id": "steady", "task": "transient"})
    assert report["status"] == "INVALID"
    assert "mode_unsupported" in report["checks"][0]["message"]


def test_the_shipped_registry_runs_it(tmp_path: Path) -> None:
    """Nothing patched: the built-in registry has the kind and its route, and the steam drum of
    `examples/level-loop-*.json` is on a built-in method."""
    for app in support.project(tmp_path / "project"):
        given = support.drum(app, t_end=SHORT, inputs=[], record="every_step")
        asked = {"revision_id": given["revision"]["revision_id"], "task": "transient"}
        assert dispatch(app, "validate", asked)["status"] == "READY_FOR_TRANSIENT"
        job = support.submitted(app, support.request(given))
        assert (job.error, job.status) == (None, "completed")
        result = support.result_of(app, job)
        assert (result["t_reached"], result["end"]) == (SHORT, None)
        assert result["certificate"]["status"] == "VERIFIED"
