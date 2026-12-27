"""F7-WO7b (ADR 0066 D11; Amendment 1, A-7 and A-9; exit E-F7-8): `submit_run`, the job operation
`run` and the resume member."""

from __future__ import annotations

import json
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from conftest import REPO_ROOT
from f7_submit_support import as_run
from t07_corpus import CORPUS
from t07_jobs_support import commit
from t07_transport_support import (
    CliClient,
    Client,
    HttpClient,
    McpClient,
    PythonInline,
    ThreadStream,
)
from test_t07_conformance import differences, stable

from openflowsheet.application.authz import grant
from openflowsheet.application.errors import ApplicationError
from openflowsheet.application.job_requests import JobRequest
from openflowsheet.application.local import LocalApplication
from openflowsheet.application.operations import dispatch
from openflowsheet.application.policy_types import CapabilityReference, Limits, Right
from openflowsheet.registry import default_registry, usage
from openflowsheet.runs.registry import run_kind
from openflowsheet.runs.submit import job_request, request_pointer
from openflowsheet.schema_check import DocumentSchemaError

#: The declared kinds of D10 with the package each is refused for.
DECLARED = {
    "transient": "TX",
    "synthesis": "X24",
    "batch": "X25",
    "analysis": "X14",
    "study": "unassigned",
    "acquisition": "X11 rest",
}
REVISION: dict[str, Any] = {"revision": {"revision_id": "r-1"}}


def _request(kind: str, documents: dict[str, Any] | None = None, **members: Any) -> dict[str, Any]:
    return {
        "run_kind": {"id": kind},
        "documents": REVISION if documents is None else documents,
        "idempotency_key": "k-1",
        **members,
    }


def _refused(request: dict[str, Any]) -> Any:
    with pytest.raises(ApplicationError) as refused:
        job_request(request)
    return refused.value.error


@pytest.mark.parametrize("kind", sorted(DECLARED))
def test_a_declared_kind_is_refused_whatever_its_documents(kind: str) -> None:
    for documents in ({}, REVISION, {"nothing": {"revision_id": "r-1"}}):
        error = _refused(_request(kind, documents))
        package = DECLARED[kind]
        assert error.code == "unsupported"
        assert error.detail == {"code": "run_kind_unavailable", "kind": kind, "package": package}


def test_simulation_and_optimization_give_submit_jobs_requests() -> None:
    options = {"check_tolerances": {"balance": 1e-9}, "max_property_calls": 50}
    solve = {"revision_id": "r-1", "policy_id": "F1-newton-v1", **options}
    made = job_request(_request("simulation", policy_id="F1-newton-v1", options=options))
    direct = {"operation": "solve", "idempotency_key": "k-1", "body": solve}
    assert made == direct
    bare = {"operation": "solve", "idempotency_key": "k-1", "body": {"revision_id": "r-1"}}
    assert (
        JobRequest.from_document(job_request(_request("simulation"))).request_sha256
        == JobRequest.from_document(bare).request_sha256
    )
    study = json.loads((REPO_ROOT / "benchmarks/opt/requests/OPT-A2.json").read_text("utf-8"))
    made = job_request(_request("optimization", options={"request": study}))
    null = job_request(_request("optimization", options={"request": study}, resume_from=None))
    assert null == made and "resume_from" not in made["body"]
    resumed = _request("optimization", options={"request": study}, resume_from=CHECKPOINT)
    going_on = JobRequest.from_document(job_request(resumed)).body
    assert going_on.as_document()["resume_from"] == CHECKPOINT
    assert "resume_from" not in JobRequest.from_document(made).body.as_document()
    body = {"revision_id": "r-1", "request": study}
    assert made == {"operation": "optimize", "idempotency_key": "k-1", "body": body}


@pytest.mark.parametrize(
    ("request_", "pointer"),
    [
        (_request("simulation", {}), "/documents"),
        (_request("simulation", {**REVISION, "recipe": {"revision_id": "r"}}), "/documents/recipe"),
        (_request("simulation", {"revision": {"artifact_id": "a:b"}}), "/documents/revision"),
        (_request("simulation", options={"policy_id": "x"}), "/options/policy_id"),
        (_request("simulation", options={"revision_id": "x"}), "/options/revision_id"),
        (
            _request("optimization", {**REVISION, "economics": {"artifact_id": "a:b"}}),
            "/documents/economics",
        ),
    ],
)
def test_the_kinds_inputs_judge_the_request(request_: dict[str, Any], pointer: str) -> None:
    error = _refused(request_)
    assert (error.code, error.detail["pointer"]) == ("invalid_request", pointer)


def test_a_built_kind_lists_only_documents_it_takes() -> None:
    """F7-REVIEW-C, C-5: `optimization` listed `economics`, which was always refused."""
    for kind in ("simulation", "optimization"):
        inputs = run_kind(kind).payload["inputs"]
        assert [(item["role"], item["required"]) for item in inputs] == [("revision", True)]


def test_a_request_outside_the_schema_or_the_registry_is_refused() -> None:
    two = {"revision": {"revision_id": "r", "sha256": "0" * 64}}
    with pytest.raises(DocumentSchemaError):
        job_request(_request("simulation", two))
    assert _refused(_request("nothing")).code == "not_found"
    unlisted = {**_request("simulation"), "run_kind": {"id": "simulation", "version": "9.0.0"}}
    assert _refused(unlisted).code == "not_found"


CHECKPOINT: dict[str, Any] = {
    "kind": "record",
    "artifact_id": "job-000001:run/checkpoint.json",
    "sha256": "0" * 64,
    "size_bytes": 1,
    "name": "checkpoint.json",
}


def test_a_kind_without_checkpoints_refuses_resume_from() -> None:
    error = _refused(_request("simulation", resume_from=CHECKPOINT))
    detail = {"code": "checkpoint_unsupported", "kind": "simulation", "pointer": "/resume_from"}
    assert (error.code, error.detail) == ("unsupported", detail)
    assert error.message == "checkpoint_unsupported(simulation)"
    assert "cannot resume from a checkpoint" in str(ApplicationError(error))
    # A declared kind is refused as unavailable first; null is no resume.
    error = _refused(_request("transient", resume_from=CHECKPOINT))
    assert error.detail["code"] == "run_kind_unavailable"
    assert job_request(_request("simulation", resume_from=None))["operation"] == "solve"


def test_the_kinds_use_is_recorded_once_and_only_when_it_is_accepted() -> None:
    version = default_registry().descriptors(("run_kind",))[0].version
    with usage() as used:
        _refused(_request("simulation", {}))
        assert not used.entries
        job_request(_request("simulation"))
    assert used.entries == {("run_kind", "simulation", version)}


def test_a_pointer_into_the_job_request_is_one_into_the_run_request() -> None:
    assert request_pointer("/body/revision_id", "solve") == "/documents/revision/revision_id"
    assert request_pointer("/body/policy_id", "optimize") == "/policy_id"
    assert request_pointer("/body/check_tolerances/x", "solve") == "/options/check_tolerances/x"
    assert request_pointer("/body/documents/scenario", "run") == "/documents/scenario"
    assert request_pointer("/idempotency_key", "solve") == "/idempotency_key"


# ---------------------------------------------------------------------- E-F7-8, through the service

#: Ten corpus revisions over its families.
TEN = [
    "SYN-001-A02-340-two-phase-guess",
    "SYN-001-A02-360-no-guess",
    "SYN-001-T06-NET03",
    "SYN-001-T06-REF03",
    "SYN-001-T06-STA04",
    "SYN-001-UL-C1",
    "SYN-001-all-liquid-310K",
    "SYN-001-once-through",
    "SYN-001-nominal",
    "T05b:SC-1",
]


@pytest.fixture
def app(tmp_path: Path) -> Iterator[LocalApplication]:
    with LocalApplication.create(tmp_path / "project", project_id="f7-wo7b") as application:
        yield application


@pytest.mark.parametrize("kind", sorted(DECLARED))
def test_the_service_refuses_a_declared_kind_and_makes_no_job(
    app: LocalApplication, kind: str
) -> None:
    with pytest.raises(ApplicationError) as refused:
        dispatch(app, "submit_run", _request(kind))
    assert refused.value.error.code == "unsupported"
    assert refused.value.error.detail["code"] == "run_kind_unavailable"
    assert app.list_jobs().items == ()
    row = app.list_audit().items[-1]
    assert (row.operation, row.outcome, row.code) == ("submit_run", "refused", "unsupported")


def _bundle(app: LocalApplication, job_id: str) -> tuple[str, dict[str, bytes]]:
    """The bundle's `r0_sha256` (its manifest's) and its files' bytes, without the manifest, which
    states the run's own id and times."""
    root = app.files_root / f"jobs/{job_id}/bundle"
    files = {path.relative_to(root).as_posix(): path.read_bytes() for path in root.rglob("*.json")}
    return json.loads(files.pop("run-manifest.json"))["artifact_r0_sha256"], files


@pytest.mark.parametrize("name", TEN)
def test_a_simulation_run_is_the_solve(app: LocalApplication, name: str) -> None:
    revision = commit(app, CORPUS[name](), "c-1")
    solve = {"operation": "solve", "idempotency_key": "a", "body": {"revision_id": revision}}
    direct = dispatch(app, "submit_job", solve)["job"]
    run = dispatch(app, "submit_run", as_run({**solve, "idempotency_key": "b"}))
    assert run["job_id"] != direct["job_id"]
    assert (run["operation"], run["request"]["body"]) == ("solve", direct["request"]["body"])
    (r0, one), (r0_run, two) = (_bundle(app, job["job_id"]) for job in (direct, run))
    assert len(r0) == 64 and r0_run == r0
    state = "artifacts/solution-state.json"
    if state in one:
        assert "artifacts/solution-certificate.json" in one
        assert json.loads(two[state])["state_sha256"] == json.loads(one[state])["state_sha256"]
    else:
        assert "artifacts/failure-bundle.json" in one
    assert two == one


def test_a_repeated_run_returns_the_job_and_shares_submit_jobs_keys(app: LocalApplication) -> None:
    revision = commit(app, CORPUS["SYN-001-nominal"](), "c-1")
    solve = {"operation": "solve", "idempotency_key": "a", "body": {"revision_id": revision}}
    job = dispatch(app, "submit_run", as_run(solve))
    assert dispatch(app, "submit_run", as_run(solve)) == job
    replay = dispatch(app, "submit_job", solve)
    assert replay == {"job": job, "replayed": True}
    with pytest.raises(ApplicationError) as reused:
        dispatch(app, "submit_run", {**as_run(solve), "policy_id": "T06-revision-v2"})
    assert reused.value.error.code == "idempotency_key_reused"


@pytest.mark.parametrize(
    ("changed", "code", "pointer"),
    [
        (
            {"options": {"check_tolerances": {"molar_flow": 1.0}}},
            "verification_weakening_refused",
            None,
        ),
        ({"options": {"surprise": 1}}, "invalid_request", "/options"),
        (
            {"options": {"max_property_calls": "x"}},
            "invalid_request",
            "/options/max_property_calls",
        ),
        ({"policy_id": 3}, "invalid_request", "/policy_id"),
        ({"documents": {"revision": {"revision_id": "absent"}}}, "not_found", None),
        ({"idempotency_key": "auto:x"}, "invalid_request", "/idempotency_key"),
    ],
)
def test_a_refusal_points_into_the_run_request(
    app: LocalApplication, changed: dict[str, Any], code: str, pointer: str | None
) -> None:
    revision = commit(app, CORPUS["SYN-001-nominal"](), "c-1")
    request = {**_request("simulation", {"revision": {"revision_id": revision}}), **changed}
    with pytest.raises(ApplicationError) as refused:
        dispatch(app, "submit_run", request)
    error = refused.value.error
    assert error.code == code
    assert "/body" not in str(error.detail.get("pointer"))
    if pointer is not None:
        assert error.detail["pointer"].startswith(pointer)
    assert app.list_jobs().items == ()


def test_one_request_gives_the_same_job_document_on_the_four_transports(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Python and the CLI (inline executor), HTTP and MCP (worker process): the ended job, less
    clock readings, and one refusal."""
    pytest.importorskip("mcp")
    pytest.importorskip("httpx")
    out, err = ThreadStream(sys.__stdout__), ThreadStream(sys.__stderr__)
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    limits = Limits(default_wall_time_s=600.0, max_wall_time_s=600.0, max_active_jobs=2)
    clients: dict[str, Callable[[Path, CapabilityReference, str], Client]] = {
        "python": lambda p, c, t: PythonInline(p),
        "cli": lambda p, c, t: CliClient(p, tmp_path / "raw.bin", out, err),
        "http": lambda p, c, t: HttpClient(p, t),
        "mcp": lambda p, c, t: McpClient(p, c),
    }
    jobs: dict[str, Any] = {}
    refusals: dict[str, Any] = {}
    for name, client_of in clients.items():
        project = tmp_path / name
        with LocalApplication.create(project, project_id="f7-wo7b") as app:
            commit(app, CORPUS["SYN-001-nominal"](), "r-1")
        rights: tuple[Right, ...] = ("execute", "read")
        capability, token = grant(project, principal_id="agent", rights=rights, limits=limits)
        client = client_of(project, capability, token)
        try:
            error, made = client.call("submit_run", _request("simulation"))
            assert not error, made
            assert (made["operation"], made["request"]["idempotency_key"]) == ("solve", "k-1")
            waited: dict[str, Any] = {"ended": False}
            while not waited["ended"]:
                error, waited = client.call("wait_job", {"job_id": made["job_id"], "timeout_s": 30})
                assert not error, waited
            jobs[name] = stable(client.call("get_job", {"job_id": made["job_id"]})[1])
            refusals[name] = client.call("submit_run", _request("transient"))
        finally:
            client.close()
    assert jobs["python"]["status"] == "completed"
    # The grant's jobs differ from the local owner's in who and under which limits, only.
    who = ("principal_id", "capability_id", "policy_sha256", "effective_budgets")
    for name in ("cli", "http", "mcp"):
        for member in who if name != "cli" else ("policy_sha256",):
            jobs[name][member] = jobs["python"][member]
        assert differences(jobs[name], jobs["python"]) == []
        assert refusals[name] == refusals["python"]
    assert refusals["python"][1]["detail"]["code"] == "run_kind_unavailable"
