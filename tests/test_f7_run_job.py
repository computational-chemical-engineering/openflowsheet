"""F7-WO7b (ADR 0066 D11, D12; exit E-F7-8): the job operation `run`, shown with the probe kind of
`f7_run_probe` in a registry of the tests' own, against ADR 0008's J1 to J3 and J5."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import f7_run_probe as probe
import pytest
from t07_corpus import CORPUS
from t07_jobs_support import commit, lifecycle_violations, response_schema_violations

import openflowsheet.registry
from openflowsheet.application.errors import ApplicationError
from openflowsheet.application.job_records import Job, JobEvent, JobResult
from openflowsheet.application.job_requests import JobRequest
from openflowsheet.application.jobs.model import check_lifecycle
from openflowsheet.application.local import LocalApplication
from openflowsheet.application.operations import dispatch

TIMES = [{"time_s": 0.5 * k, "time_end_s": 1.0, "segment": k // 2} for k in range(3)]


@pytest.fixture
def app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[LocalApplication]:
    """A project with one revision, `r`, in a process whose registry has the probe kind."""
    monkeypatch.setattr(openflowsheet.registry, "_process_registry", probe.probe_registry())
    probe.SEEN.clear()
    with LocalApplication.create(tmp_path / "project", project_id="f7-wo7b") as application:
        commit(application, CORPUS["SYN-001-nominal"](), "r")
        yield application
        assert lifecycle_violations(application) == {}
        assert response_schema_violations(application) == []


def _request(*plan: Any, **members: Any) -> dict[str, Any]:
    return {
        "run_kind": {"id": probe.KIND},
        "documents": {"revision": {"revision_id": "r"}},
        "options": {"plan": list(plan)},
        "idempotency_key": "p-1",
        **members,
    }


def _run(app: LocalApplication, *plan: Any, **members: Any) -> tuple[Job, list[JobEvent], Any]:
    made = dispatch(app, "submit_run", _request(*plan, **members))
    job = app.get_job(made["job_id"])
    events = list(app.list_job_events(job.job_id, limit=500).items)
    return job, events, dispatch(app, "get_job_result", {"job_id": job.job_id})


@pytest.mark.parametrize("count", [0, 1, 3])
def test_j1_j2_the_outputs_are_events_in_order_before_the_end(
    app: LocalApplication, count: int
) -> None:
    named = [probe.RESULT, ("record", "a/one.json"), ("record", "a/two.json")][:count]
    plan: list[Any] = []
    for (kind, name), times in zip(named, TIMES, strict=False):
        plan += [["progress", times], ["output", kind, name]]
    job, events, _ = _run(app, *plan, ["finish", "VERIFIED"])
    assert job.status == "completed"
    outputs = [event.output for event in events if event.kind == "output"]
    assert tuple(outputs) == job.outputs and len(outputs) == count
    kinds = [event.kind for event in events]
    middle = ["progress", "output"] * count
    assert kinds == ["accepted", "started", "progress", "progress", *middle, "ended"]
    assert [event.ends_job for event in events] == [False] * (len(events) - 1) + [True]
    for output, (kind, name) in zip(job.outputs, named, strict=True):
        assert (output.kind, output.artifact_id) == (kind, f"{job.job_id}:run/{name}")
        path = app.files_root / f"jobs/{job.job_id}/run/{name}"
        assert app.artifact_bytes(output.artifact_id) == path.read_bytes()


def test_the_progress_in_time_and_the_answer(app: LocalApplication) -> None:
    plan = [*(["progress", times] for times in TIMES), ["output", *probe.RESULT]]
    job, events, result = _run(app, *plan, ["finish", "UNVERIFIED"])
    progress = [e.as_document()["progress"] for e in events if e.kind == "progress"]
    run = {"completed": 1, "total": 2, "stage": "run"}
    assert progress == [
        {"completed": 0, "total": 2, "stage": "resolve"},
        run,
        *({**run, **times} for times in TIMES),
    ]
    assert result == {
        "operation": "run",
        "run_result": None,
        "replay_report": None,
        "error": None,
        "run_kind": [probe.KIND, "1.0.0"],
        "result": job.outputs[0].as_document(),
        "verification_status": "UNVERIFIED",
    }
    assert JobResult.from_document(result).as_document() == result
    with app.store.reading() as connection:
        revision = app.store.get_revision(connection, "r")
    assert revision is not None and probe.SEEN == [(job.job_id, revision.as_document())]


def test_j3_the_request_is_the_run_branch_and_submit_job_takes_it(app: LocalApplication) -> None:
    job, _, _ = _run(app)
    assert (job.operation, job.request.operation) == ("run", "run")
    body = job.request.as_document()["body"]
    assert body["run_kind"] == {"id": probe.KIND, "version": "1.0.0"}
    direct = {"operation": "run", "idempotency_key": "p-1", "body": body}
    assert dispatch(app, "submit_job", direct) == {"job": job.as_document(), "replayed": True}


def test_a_cancelled_run_keeps_the_outputs_it_made(app: LocalApplication) -> None:
    probe.CALLS["cancel"] = lambda host: app.cancel_job(host.job_id) and None
    plan = [["output", *probe.RESULT], ["call", "cancel"], ["output", "record", "late.json"]]
    job, events, result = _run(app, *plan)
    assert (job.status, job.ending.reason if job.ending else None) == (
        "cancelled",
        "cancel_requested",
    )
    assert [output.name for output in job.outputs] == [probe.RESULT[1]]
    assert events[-1].kind == "ended"
    assert (result["result"], result["verification_status"]) == (None, None)
    assert result["run_kind"] == [probe.KIND, "1.0.0"]


@pytest.mark.parametrize(
    ("step", "code"),
    [
        (["refuse"], "unsupported"),
        (["raise"], "internal_error"),
        (["output", "record", "../out.json"], "internal_error"),
        (["output", "model_evidence", "other.json"], "internal_error"),
    ],
)
def test_a_refusal_and_a_defect_of_a_route_fail_the_job(
    app: LocalApplication, step: list[str], code: str
) -> None:
    job, _, result = _run(app, step)
    assert (job.status, job.outputs) == ("failed", ())
    assert result["error"]["code"] == code
    assert not (app.files_root / f"jobs/{job.job_id}/out.json").exists()


@pytest.mark.parametrize(
    ("members", "code", "pointer"),
    [
        ({"documents": {"revision": {"revision_id": "x"}}}, "not_found", "/documents/revision"),
        ({"documents": {"revision": {"artifact_id": "x:y"}}}, "not_found", "/documents/revision"),
        (
            {"documents": {"revision": {"sha256": "0" * 64}}},
            "invalid_request",
            "/documents/revision",
        ),
        ({"documents": {}}, "invalid_request", "/documents"),
    ],
)
def test_the_documents_are_judged_at_submission(
    app: LocalApplication, members: dict[str, Any], code: str, pointer: str
) -> None:
    with pytest.raises(ApplicationError) as refused:
        dispatch(app, "submit_run", _request(**members))
    assert (refused.value.error.code, refused.value.error.detail["pointer"]) == (code, pointer)
    assert app.list_jobs().items == ()


def test_a_document_whose_file_has_changed_is_refused(app: LocalApplication) -> None:
    """F7-REVIEW-C, C-9: at submission, and in the job when it changes after that."""
    made, _, _ = _run(app, ["output", *probe.RESULT])
    row = app.store.artifact(made.outputs[0].artifact_id)
    assert row is not None
    path = app.files_root / row.relpath
    documents = {"revision": {"artifact_id": row.artifact_id}}

    def changed(host: Any) -> None:
        path.write_bytes(path.read_bytes() + b" ")
        host.document("revision")

    probe.CALLS["change"] = changed
    try:
        late, _, _ = _run(app, ["call", "change"], documents=documents, idempotency_key="p-2")
    finally:
        del probe.CALLS["change"]
    assert late.status == "failed"
    with pytest.raises(ApplicationError) as refused:
        dispatch(app, "submit_run", _request(documents=documents, idempotency_key="p-3"))
    error = refused.value.error
    assert (error.code, error.detail["pointer"]) == ("invalid_request", "/documents/revision")
    assert "changed" in error.message


@pytest.mark.parametrize(
    ("run_kind", "code", "pointer"),
    [
        ({"id": "simulation", "version": "1.0.0"}, "invalid_request", "/body/run_kind/id"),
        ({"id": probe.KIND}, "invalid_request", "/body/run_kind/version"),
        ({"id": "transient", "version": "1.0.0"}, "unsupported", None),
    ],
)
def test_submit_job_judges_a_run_body_as_submit_run_does(
    app: LocalApplication, run_kind: dict[str, str], code: str, pointer: str | None
) -> None:
    body = {"run_kind": run_kind, "documents": {"revision": {"revision_id": "r"}}}
    if run_kind["id"] == "transient":
        body["documents"]["dynamic_scenario"] = {"revision_id": "r"}  # type: ignore[index]
    request = {"operation": "run", "idempotency_key": "b", "body": body}
    with pytest.raises(ApplicationError) as refused:
        dispatch(app, "submit_job", request)
    assert (refused.value.error.code, refused.value.error.detail.get("pointer")) == (code, pointer)


def test_a_kind_whose_route_is_not_built_is_refused(
    app: LocalApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    for routes, code in ((["dae-bdf"], "solver_route_unavailable"), ([], "run_kind_unavailable")):
        registry = probe.probe_registry(solver_routes=routes)
        monkeypatch.setattr(openflowsheet.registry, "_process_registry", registry)
        with pytest.raises(ApplicationError) as refused:
            dispatch(app, "submit_run", _request())
        assert refused.value.error.detail["code"] == code


def test_resume_from_reaches_the_route_of_a_kind_with_checkpoints(
    app: LocalApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    first, _, _ = _run(app, ["output", "run_checkpoint", "checkpoint.json"])
    reference = first.outputs[0].as_document()
    again = {"resume_from": reference, "idempotency_key": "p-2"}
    with pytest.raises(ApplicationError) as refused:
        dispatch(app, "submit_run", _request(**again))
    assert refused.value.error.detail["code"] == "checkpoint_unsupported"
    schema = "https://github.com/frankp/process-runtime/schemas/run-result.schema.json"  # any $id
    registry = probe.probe_registry(checkpoint_schema=schema)
    monkeypatch.setattr(openflowsheet.registry, "_process_registry", registry)
    seen: list[Any] = []
    probe.CALLS["see"] = lambda host: seen.append(host.request["resume_from"])
    job, _, _ = _run(app, ["call", "see"], **again)
    assert job.status == "completed" and seen == [reference]


def test_j5_an_old_client_ignores_the_kinds_and_events_it_does_not_know(
    app: LocalApplication,
) -> None:
    """The job of a run as a later build may write it, read by this build's consumer: an artifact
    kind it does not know stays opaque, an unknown event is passed, and the end is
    read from `ends_job`."""
    job, events, _ = _run(app, ["output", *probe.RESULT], ["finish", "VERIFIED"])
    chunk = {**job.outputs[0].as_document(), "kind": "trajectory_index", "name": "index.bin"}
    document = {**job.as_document(), "outputs": [chunk], "event_count": len(events) + 1}
    stream = [event.as_document() for event in events]
    for item in stream:
        if item["kind"] == "output":
            item["output"] = chunk
    ended = {**stream.pop(), "sequence": len(events)}
    unknown = {key: ended[key] for key in ("job_id", "recorded_at")}
    unknown |= {"sequence": len(events) - 1, "kind": "phase_event", "ends_job": False, "t": 0.5}
    stream += [unknown, ended]
    with pytest.raises(ValueError, match="trajectory_index"):
        Job.from_document(document)  # a producer of this build may not write it
    read = Job.from_document(json.loads(json.dumps(document)), lenient=True)
    seen = [JobEvent.from_document(item, lenient=True) for item in stream]
    assert [output.kind for output in read.outputs] == ["trajectory_index"]
    assert [item.kind for item in seen if not item.known] == ["phase_event"]
    assert [item.kind for item in seen if item.ends_job] == ["ended"]
    assert check_lifecycle(read, seen) == []


def test_a_progress_without_times_keeps_its_document() -> None:
    """The three members of D12 are absent, not null, from the other operations' events."""
    request = {"operation": "solve", "idempotency_key": "k", "body": {"revision_id": "r"}}
    assert JobRequest.from_document(request).operation == "solve"
    from openflowsheet.application.job_records import Progress

    old = {"completed": 1, "total": 6, "stage": "bind"}
    assert Progress._build(old).as_document() == old
