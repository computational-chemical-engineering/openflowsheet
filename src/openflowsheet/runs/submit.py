"""`submit_run`'s request and the job request it makes (ADR 0066 D11, Amendment 1 A-7, A-9).

`job_request(request)` judges the request against the run kind's descriptor and returns the
`job_request` document `submit_job` would take. A kind whose `job_operation` is `solve` or
`optimize` gives exactly that operation's request, so the job, its SHA and its artifacts are the
ones `submit_job` makes: `documents.revision` is the body's `revision_id`, `policy_id` its
`policy_id`, and `options` are the body's other members, judged by the body's own schema. Every
other kind gives the operation `run`, whose body is the request less `idempotency_key`, with the
kind's version filled in: the stored job then names the version that was admitted, whatever is
registered later.

`admit_run_body(body)` is the same judgement on a `run` body, which `submit_job` reaches too.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from openflowsheet.application.errors import ApplicationError, api_error
from openflowsheet.registry import Registry, default_registry
from openflowsheet.registry.descriptor import Registered
from openflowsheet.runs.registry import run_kind
from openflowsheet.runs.route import default_route
from openflowsheet.schema_check import DocumentSchemaError, validate_document

RUN_BODY_SCHEMA: Final[str] = "job.schema.json#/$defs/run_body"
#: The body schema of the other operations a run kind may name.
_BODY_SCHEMAS: Final[Mapping[str, str]] = {
    "solve": "job.schema.json#/$defs/solve_body",
    "optimize": "optimization-request.schema.json#/$defs/optimize_body",
}
#: The role that gives the one stored revision of those bodies.
REVISION_ROLE: Final[str] = "revision"
#: The members of those bodies that `submit_run` states outside `options`, and where.
_STATED: Final[Mapping[str, str]] = {
    "revision_id": f"/documents/{REVISION_ROLE}/revision_id",
    "policy_id": "/policy_id",
    "resume_from": "/resume_from",
}


def job_request(request: Mapping[str, Any], *, registry: Registry | None = None) -> dict[str, Any]:
    """The `job_request` document of a `submit_run` request (its `idempotency_key` and the members
    of `run_body`). Records the kind's use once (ADR 0060 D8). Raises `DocumentSchemaError` for a
    request outside the schema and the refusals of `run_kind_of`; a member of `options` that the
    request states elsewhere, or a document the job has no member for, is `invalid_request`."""
    body = {name: value for name, value in request.items() if name != "idempotency_key"}
    found = registry if registry is not None else default_registry()
    entry = run_kind_of(body, registry=found)
    operation = entry.payload["job_operation"]
    if operation == "run":
        body["run_kind"] = {"id": entry.id, "version": entry.version}
    else:
        body = _revision_body(entry, body)
    found.resolve("run_kind", entry.id, entry.version)
    return {"operation": operation, "idempotency_key": request["idempotency_key"], "body": body}


def run_kind_of(body: Mapping[str, Any], *, registry: Registry | None = None) -> Registered:
    """The run kind a `run_body` document names, its `documents` judged against the kind's
    `inputs` and its `resume_from` against the kind's `checkpoint_schema`. Raises
    `DocumentSchemaError`, `not_found` or `run_kind_unavailable` (`runs.registry.run_kind`),
    `invalid_request` at the document's pointer, or `checkpoint_unsupported` (Amendment 1 A-9)."""
    validate_document(RUN_BODY_SCHEMA, body)
    named = body["run_kind"]
    entry = run_kind(named["id"], named.get("version"), registry=registry)
    roles = {item["role"]: item["required"] for item in entry.payload["inputs"]}
    for role in body["documents"]:
        if role not in roles:
            raise _invalid(
                f"/documents/{role}", f"the run kind {entry.id} takes the documents {list(roles)}"
            )
    for role, required in roles.items():
        if required and role not in body["documents"]:
            raise _invalid("/documents", f"the run kind {entry.id} needs the document {role!r}")
    if body.get("resume_from") is not None and entry.payload["checkpoint_schema"] is None:
        code = "checkpoint_unsupported"
        raise api_error(
            "unsupported", f"{code}({entry.id})", code=code, kind=entry.id, pointer="/resume_from"
        )
    return entry


def admit_run_body(body: Mapping[str, Any], *, registry: Registry | None = None) -> Registered:
    """`run_kind_of` for the body of a `run` job, whoever submitted it: the kind is one whose
    `job_operation` is `run`, its version is stated and its default route is built."""
    entry = run_kind_of(body, registry=registry)
    operation = entry.payload["job_operation"]
    if operation != "run":
        raise _invalid(
            "/run_kind/id",
            f"the run kind {entry.id} is the operation {operation!r}; submit it with submit_run",
        )
    if "version" not in body["run_kind"]:
        raise _invalid(
            "/run_kind/version", "a run job states its kind's version; submit_run fills it in"
        )
    default_route(entry, registry=registry)
    return entry


def request_pointer(pointer: str, operation: str) -> str:
    """A pointer into the job request of `job_request` as one into the `submit_run` request."""
    if pointer != "/body" and not pointer.startswith("/body/"):
        return pointer
    inner = pointer.removeprefix("/body")
    if operation == "run":
        return inner
    return _STATED.get(inner.removeprefix("/"), f"/options{inner}")


def _revision_body(entry: Registered, body: Mapping[str, Any]) -> dict[str, Any]:
    """The `solve` or `optimize` body of a `submit_run` request for `entry`."""
    options = body.get("options", {})
    for name, pointer in _STATED.items():
        if name in options:
            raise _invalid(f"/options/{name}", f"{name} is stated at {pointer}")
    for role, reference in body["documents"].items():
        if role != REVISION_ROLE:
            raise _invalid(
                f"/documents/{role}",
                f"the job of the run kind {entry.id} has no member for the document {role!r}",
            )
        if "revision_id" not in reference:
            raise _invalid(
                f"/documents/{role}", f"the run kind {entry.id} takes a stored revision_id"
            )
    stated = {"policy_id": body["policy_id"]} if "policy_id" in body else {}
    if body.get("resume_from") is not None:
        stated["resume_from"] = body["resume_from"]
    made = {"revision_id": body["documents"][REVISION_ROLE]["revision_id"], **stated, **options}
    operation = entry.payload["job_operation"]
    try:
        validate_document(_BODY_SCHEMAS[operation], made)
    except DocumentSchemaError as error:
        pointer = request_pointer(f"/body{error.pointer}", operation)
        raise DocumentSchemaError(error.schema, pointer, error.message) from None
    return made


def _invalid(pointer: str, message: str) -> ApplicationError:
    return api_error("invalid_request", message, pointer=pointer)
