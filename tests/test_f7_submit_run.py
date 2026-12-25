"""F7-WO7b (ADR 0066 D11; Amendment 1, A-7 and A-9; exit E-F7-8): `submit_run`, the job operation
`run` and the resume member."""

from __future__ import annotations

from typing import Any

import pytest

from openflowsheet.application.errors import ApplicationError
from openflowsheet.application.job_requests import JobRequest
from openflowsheet.registry import default_registry, usage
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
    study = {"any": "request"}  # judged by the optimize body's own schema
    made = job_request(_request("optimization", options={"request": study}))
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
            _request("optimization", {**REVISION, "economics": {"sha256": "0" * 64}}),
            "/documents/economics",
        ),
    ],
)
def test_the_kinds_inputs_judge_the_request(request_: dict[str, Any], pointer: str) -> None:
    error = _refused(request_)
    assert (error.code, error.detail["pointer"]) == ("invalid_request", pointer)


def test_a_request_outside_the_schema_or_the_registry_is_refused() -> None:
    two = {"revision": {"revision_id": "r", "sha256": "0" * 64}}
    with pytest.raises(DocumentSchemaError):
        job_request(_request("simulation", two))
    assert _refused(_request("nothing")).code == "not_found"
    unlisted = {**_request("simulation"), "run_kind": {"id": "simulation", "version": "9.0.0"}}
    assert _refused(unlisted).code == "not_found"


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
