"""F7-WO8 (ADR 0066 D12 to D14, Amendment 1 A-9; exits E-F7-9, E-F7-10): a run in time inside a
`run` job, shown with the probe kind of `f7_run_probe`, a kind of this file's own and not
`transient`: its chunks and checkpoints are output events before the job ends, and another job
resumes from one."""

from __future__ import annotations

import json
import sys
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path
from typing import Any

import f7_run_probe as probe
import pytest
from t07_corpus import CORPUS
from t07_jobs_support import commit, lifecycle_violations, response_schema_violations

import openflowsheet.registry
from openflowsheet.application.errors import ApplicationError
from openflowsheet.application.job_records import Job
from openflowsheet.application.local import LocalApplication
from openflowsheet.application.operations import dispatch
from openflowsheet.canonical import document_sha256
from openflowsheet.dynamic.checkpoint import Envelope
from openflowsheet.dynamic.stepper import Along, StepSettings, resume, run
from openflowsheet.dynamic.trajectory import TrajectoryReader
from openflowsheet.runs.route import RunHost
from openflowsheet.runs.time_files import TimeFiles
from openflowsheet.schema_check import SCHEMA_BASE

sys.path.insert(0, str(Path(__file__).parent / "f7"))
from resume_runs import opened_at, tank  # type: ignore[import-not-found]  # noqa: E402

IDS = ("N", "y")


def _tank_route(host: RunHost) -> None:
    """The tank of `f7/resume_runs.py`, as a route runs it; `options.stop` ends it early."""
    given, options = tank(), host.request["options"]
    envelope = Envelope(
        (probe.KIND, "1.0.0"),
        ("probe.route", "1.0.0"),
        {"revision": document_sha256(host.document("revision"))},
        options.get("model", "m-1"),
        options.get("extensions", []),
        "transient-checkpoint.schema.json",
    )
    policy = replace(given.policy, **options.get("policy", {}))
    every, optional = options.get("every", 9), options.get("optional", ())
    files = TimeFiles(host, envelope, given.problem.variable_ids, policy, every, optional)
    settings = StepSettings(0.25)

    def on_row(state: Any) -> None:
        if state.t > options.get("stop", 1e9):
            host.progress(time_s=state.t, time_end_s=20.0)
            raise RuntimeError("the machine went away")
        files.recorder(state)

    if files.body is None:
        start = opened_at(given.problem, {"N": 1.0, "y": 2.0})
        run(given, start, settings, Along(on_row, files.checkpoints))
    else:
        resume(given, files.body, settings, Along(on_row, files.checkpoints))
    files.finish()


@pytest.fixture
def app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[LocalApplication]:
    registry = probe.probe_registry(
        checkpoint_schema=SCHEMA_BASE + "transient-checkpoint.schema.json"
    )
    monkeypatch.setattr(openflowsheet.registry, "_process_registry", registry)
    monkeypatch.setitem(probe.CALLS, "tank", _tank_route)
    with LocalApplication.create(tmp_path / "project", project_id="f7-wo8") as application:
        commit(application, CORPUS["SYN-001-nominal"](), "r")
        yield application
        assert lifecycle_violations(application) == {}
        assert response_schema_violations(application) == []


def _submit(app: LocalApplication, key: str, resume_from: Any = None, **options: Any) -> Job:
    request = {
        "run_kind": {"id": probe.KIND},
        "documents": {"revision": {"revision_id": options.pop("revision", "r")}},
        "options": {"plan": [["call", "tank"]], **options},
        "resume_from": resume_from,
        "idempotency_key": key,
    }
    return app.get_job(dispatch(app, "submit_run", request)["job_id"])


def _files(app: LocalApplication, job: Job, kind: str) -> dict[str, bytes]:
    prefix = f"{job.job_id}:run/"
    return {
        o.artifact_id.removeprefix(prefix): app.artifact_bytes(o.artifact_id)
        for o in job.outputs
        if o.kind == kind
    }


def test_chunks_and_checkpoints_are_events_and_another_job_goes_on(app: LocalApplication) -> None:
    whole = _submit(app, "whole")
    assert whole.status == "completed"
    events = list(app.list_job_events(whole.job_id, limit=500).items)
    named = [e.output.kind for e in events if e.output is not None]
    assert named[:3] == ["trajectory_chunk", "trajectory_manifest", "run_checkpoint"]
    assert named[-2:] == ["trajectory_chunk", "trajectory_manifest"]
    assert events[-1].ends_job and events[-1].output is None
    chunks = _files(app, whole, "trajectory_chunk")
    checkpoints = [o for o in whole.outputs if o.kind == "run_checkpoint"]
    assert len(chunks) == len(checkpoints) + 1 > 5
    for reference in checkpoints:
        document = json.loads(app.artifact_bytes(reference.artifact_id))
        written = next(e.sequence for e in events if e.output == reference)
        assert document["job_sequence"] == written

    # the machine goes away; a second job goes on, is lost as well, and a third ends the run
    first = _submit(app, "first", stop=6.5)
    assert first.status == "failed"
    last = [o for o in first.outputs if o.kind == "run_checkpoint"][-1]
    second = _submit(app, "second", last.as_document(), stop=15.0)
    last = [o for o in second.outputs if o.kind == "run_checkpoint"][-1]
    third = _submit(app, "third", last.as_document())
    assert third.status == "completed"
    parts = [_files(app, job, "trajectory_chunk") for job in (first, second, third)]
    assert all(parts) and {**parts[0], **parts[1], **parts[2]} == chunks
    manifests = [
        json.loads(_files(app, job, "trajectory_manifest")["trajectory/manifest.json"])
        for job in (whole, third)
    ]
    assert manifests[1] == {**manifests[0], "run_id": third.job_id}
    read = {**parts[0], **parts[1], **parts[2]}.get
    assert TrajectoryReader(manifests[1], IDS, read).rows()[-1].t == 20.0


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"revision": "s"}, "revision"),
        ({"every": 23}, "time_files"),  # F7-REVIEW-C, C-6: these three are TimeFiles' own
        ({"policy": {"theta": 0.25}}, "time_files"),
        ({"optional": ["xdot"]}, "time_files"),
        ({"model": "m-2"}, "model_version"),
        ({"extensions": [["unit", "x", "1.0.0"]]}, "extensions_used_sha256"),
    ],
)
def test_a_job_of_another_run_is_refused_by_field(
    app: LocalApplication, change: dict[str, Any], field: str
) -> None:
    commit(app, CORPUS["T05b:SC-1"](), "s")
    whole = _submit(app, "whole")
    reference = next(o for o in whole.outputs if o.kind == "run_checkpoint").as_document()
    job = _submit(app, "other", reference, **change)
    assert (job.status, job.outputs) == ("failed", ())
    assert job.error is not None
    assert job.error.message == f"checkpoint_incompatible({field})"
    assert job.error.detail == {
        "code": "checkpoint_incompatible",
        "field": field,
        "pointer": "/body/resume_from",
    }


def test_resume_from_names_a_checkpoint_of_this_project(app: LocalApplication) -> None:
    whole = _submit(app, "whole")
    good = next(o for o in whole.outputs if o.kind == "run_checkpoint").as_document()
    chunk = next(o for o in whole.outputs if o.kind == "trajectory_chunk").as_document()

    def refused(reference: Any) -> tuple[str, str]:
        with pytest.raises(ApplicationError) as caught:
            _submit(app, "x", reference)
        assert caught.value.error.detail["pointer"] == "/resume_from"
        return caught.value.error.code, caught.value.error.message

    absent = {**good, "artifact_id": f"{whole.job_id}:run/checkpoints/none.json"}
    assert refused(absent) == ("not_found", "no such artifact")
    assert refused(chunk) == ("invalid_request", "a trajectory_chunk is no run_checkpoint")
    other = {**good, "sha256": "0" * 64}
    assert refused(other) == ("invalid_request", "sha256 is not the artifact's")

    row = app.store.artifact(good["artifact_id"])
    assert row is not None
    path = app.files_root / row.relpath
    outside = app.files_root.parent / "outside.json"
    outside.write_bytes(path.read_bytes())
    path.unlink()
    path.symlink_to(outside)
    assert refused(good) == ("invalid_request", "the artifact is outside the project")
    path.unlink()
    path.write_bytes(outside.read_bytes() + b" ")
    assert refused(good) == ("invalid_request", "the artifact's file has changed")
