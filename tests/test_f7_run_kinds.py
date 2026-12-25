"""F7-WO7a (ADR 0066 D10, D11; Amendment 1, A-7): the run-kind and solver-route registries, their
typed refusals, the validation tasks and the schema members that name them. No run is dispatched."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, get_args

import pytest

from openflowsheet.application.errors import ApplicationError
from openflowsheet.application.job_requests import JobRequest
from openflowsheet.application.local import LocalApplication
from openflowsheet.application.validation import validate
from openflowsheet.application.validation_report import Task
from openflowsheet.registry import default_registry
from openflowsheet.registry.descriptor import descriptor_problem
from openflowsheet.runs.registry import run_kind, solver_route
from openflowsheet.schema_check import DocumentSchemaError, validate_document

ROOT = Path(__file__).resolve().parent.parent

#: D10's table with A-7: kind -> (status, package, routes, validation task, job operation).
KINDS: dict[str, tuple[str, str | None, list[str], str | None, str]] = {
    "simulation": (
        "implemented",
        None,
        ["steady-eo", "steady-legacy", "steady-coupled", "steady-compiled"],
        "simulation",
        "solve",
    ),
    "optimization": ("implemented", "OPT", ["nlp-ipopt"], "optimization", "optimize"),
    "transient": ("declared", "TX", ["dae-bdf"], "transient", "run"),
    "synthesis": ("declared", "X24", ["loa"], "synthesis", "run"),
    "batch": ("declared", "X25", ["dae-bdf"], "batch", "run"),
    "analysis": ("declared", "X14", ["pinch"], "analysis", "run"),
    "study": ("declared", "unassigned", ["steady-eo"], "simulation", "run"),
    "acquisition": ("declared", "X11 rest", [], None, "run"),
}
ROUTES: dict[str, tuple[str, str | None]] = {
    "steady-eo": ("implemented", None),
    "steady-legacy": ("implemented", None),
    "steady-coupled": ("implemented", None),
    "steady-compiled": ("implemented", None),
    "nlp-ipopt": ("implemented", "OPT"),
    "dae-bdf": ("declared", "TX"),
    "loa": ("declared", "X24"),
    "pinch": ("declared", "X14"),
}


def test_the_eight_kinds_and_every_route_are_listed() -> None:
    registry = default_registry()
    kinds = {entry.id: entry for entry in registry.descriptors(("run_kind",))}
    routes = {entry.id: entry for entry in registry.descriptors(("solver_route",))}
    assert set(kinds) == set(KINDS) and set(routes) == set(ROUTES)
    for identifier, (status, package, listed, task, operation) in KINDS.items():
        payload = kinds[identifier].payload
        assert kinds[identifier].status == status
        assert (payload["package"], list(payload["solver_routes"])) == (package, listed)
        assert (payload["validation_task"], payload["job_operation"]) == (task, operation)
    for identifier, (status, package) in ROUTES.items():
        assert (routes[identifier].status, routes[identifier].payload["package"]) == (
            status,
            package,
        )
    for entry in kinds.values():
        for route in entry.payload["solver_routes"]:
            assert routes[route].payload["problem_form"] == entry.payload["problem_form"]


@pytest.mark.parametrize(
    ("lookup", "table", "code"),
    [
        (run_kind, {k: (v[0], v[1]) for k, v in KINDS.items()}, "run_kind_unavailable"),
        (solver_route, ROUTES, "solver_route_unavailable"),
    ],
)
def test_a_declared_descriptor_is_refused_and_an_implemented_one_returned(
    lookup: Any, table: dict[str, tuple[str, str | None]], code: str
) -> None:
    for identifier, (status, package) in table.items():
        if status == "implemented":
            assert lookup(identifier).id == identifier
            assert lookup(identifier, "1.0.0").version == "1.0.0"
            continue
        with pytest.raises(ApplicationError) as refused:
            lookup(identifier)
        error = refused.value.error
        assert error.code == "unsupported"
        assert error.detail == {"code": code, "kind": identifier, "package": package}
        assert error.message == f"{code}({identifier}, {package})"


@pytest.mark.parametrize("lookup", [run_kind, solver_route])
def test_an_unlisted_id_or_version_is_not_found(lookup: Any) -> None:
    listed = "simulation" if lookup is run_kind else "steady-eo"
    for arguments in (("nothing",), (listed, "9.0.0")):
        with pytest.raises(ApplicationError) as refused:
            lookup(*arguments)
        assert refused.value.error.code == "not_found"


@pytest.mark.parametrize("task", ["transient", "synthesis", "batch", "analysis"])
def test_validate_refuses_a_task_whose_kinds_are_unbuilt(task: str, tmp_path: Path) -> None:
    assert task in get_args(Task)
    package = KINDS[task][1]
    expected = {"code": "run_kind_unavailable", "kind": task, "package": package}
    with pytest.raises(ApplicationError) as library:
        validate({}, task)  # type: ignore[arg-type]
    assert library.value.error.detail == expected
    with LocalApplication.create(tmp_path / "project", project_id="f7-wo7a") as app:
        with pytest.raises(ApplicationError) as served:
            app.validate("no-such-revision", task)  # type: ignore[arg-type]
        assert (served.value.error.code, served.value.error.detail) == ("unsupported", expected)
        rows = [row for row in app.list_audit().items if row.operation != "project_init"]
        assert [(row.operation, row.code) for row in rows] == [("validate", "unsupported")]


def test_the_report_schema_has_the_new_tasks_and_statuses() -> None:
    report = validate({}, "simulation").as_document()
    for task in ("transient", "synthesis", "batch", "analysis"):
        changed = {**report, "task": task, "status": f"READY_FOR_{task.upper()}"}
        validate_document("validation-report.schema.json", changed)


@pytest.mark.parametrize("kind", ["run_kind", "solver_route"])
def test_a_payload_with_an_unknown_member_is_refused(kind: str) -> None:
    document = dict(default_registry().descriptors((kind,))[0].document)
    assert descriptor_problem(document) is None
    document["payload"] = {**document["payload"], "surprise": 1}
    assert descriptor_problem(document) == "/payload"


RUN_REQUEST: dict[str, Any] = {
    "operation": "run",
    "idempotency_key": "run-1",
    "body": {"run_kind": {"id": "transient"}, "documents": {"revision": {"revision_id": "r"}}},
}


def test_the_run_branch_is_in_the_schema_and_is_a_job_request() -> None:
    reference = "job.schema.json#/$defs/job_request"
    validate_document(reference, RUN_REQUEST)
    two = {"revision_id": "r", "sha256": "0" * 64}
    broken = {**RUN_REQUEST, "body": {**RUN_REQUEST["body"], "documents": {"revision": two}}}
    with pytest.raises(DocumentSchemaError):
        validate_document(reference, broken)
    # F7-WO7b runs it; a request keeps its document, the version as it was stated.
    assert JobRequest.from_document(RUN_REQUEST).as_document()["body"] == {
        **RUN_REQUEST["body"],
        "policy_id": "default",
        "options": {},
        "resume_from": None,
    }


def test_the_job_result_of_a_run_has_its_members() -> None:
    document = {
        "operation": "run",
        "run_result": None,
        "replay_report": None,
        "error": None,
        "run_kind": ["transient", "1.0.0"],
        "result": None,
        "verification_status": None,
    }
    validate_document("job.schema.json#/$defs/job_result", document)


def test_a_stored_solve_and_optimize_request_keep_their_sha() -> None:
    """The values were computed before this package's schema change."""
    request = json.loads((ROOT / "benchmarks/opt/requests/OPT-A2.json").read_text("utf-8"))
    stored = {
        "72fde8497fc3dd03d1473f0f61f36827a1a51a2054b481d8839d1bebe366c448": {
            "operation": "solve",
            "idempotency_key": "old-1",
            "body": {"revision_id": "r-old"},
        },
        "d7c104b7841f3373c089116640a0e861edd5dd534a77681cee89b07f9b9a0e51": {
            "operation": "optimize",
            "idempotency_key": "old-2",
            "body": {"revision_id": "r-old", "request": request},
        },
    }
    for digest, document in stored.items():
        validate_document("job.schema.json#/$defs/job_request", document)
        assert JobRequest.from_document(document).request_sha256 == digest
