"""The operations table and the one dispatch every binding goes through (§4.3, §10.4, §11.6).

`OPERATIONS` is the only routing source: one row per protocol method — `Application`'s four,
`JobControl`'s eight (`submit_run` is ADR 0019 Amendment 11's), `Inspection`'s fourteen
(`list_audit` is ADR 0019 Amendment 3's, `explain`
ADR 0058 D7's, `get_stream_table` ADR 0068's, `get_trajectory` ADR 0066 Amendment 5's,
`list_capabilities` and `check_admission` ADR 0060
D11's), `Records`' five (ADR 0061 D13, ADR 0019 Amendment 8), `Branches`' three (ADR 0078 D2,
ADR 0019 Amendment 18), `SolvePolicies`' two (ADR 0078 D4), `Administration`'s four (ADR 0078
D5) — and `artifact_bytes`, the raw export. A row names its method, the right it needs, its
request and response schemas, its HTTP verb and path, its MCP tool, the transports that carry it
and its tool description. Python (through `dispatch`), the CLI, HTTP and MCP read this table and
nothing else, and add nothing to what it says.

`dispatch(app, name, request)` does, in this order:

1. the canonical form (R-088 Q29, §12.5) — a NaN, an infinity, an integer that is not the
   canonical spelling of a binary64 (ADR 0002 Amendment 1), a node outside JSON or a string
   holding a lone surrogate is refused `document_not_canonical` with its pointer
   (`canonical.first_noncanonical`);
2. the operation's request schema — `invalid_request` with the pointer of the first error;
3. the decoding into typed arguments, with the rules no schema states — an idempotency key with
   the reserved prefix `auto:` (§5.1: in-process `solve` and `reproduce` only) is refused here;
4. the method itself, which authorizes from the credential and nothing else (§10.1);
5. `project_response`: every `ApiError` the result holds explained (MSG §3.3), then every string
   and key of the result bounded (§10.4).

A refusal at steps 1–3 is audited (§10.7) and raised; a refusal from the method was audited
there. Every `ApiError` leaves `dispatch` bounded like a response. The Python methods themselves
return raw typed objects — bounding is a contract function the transports share, not something
each adds (§10.4).

**Schemas.** A request with a published schema uses it (`change-set`, `job_request`). The others
are the method's parameters as one flat object, stated here and `$ref`-ing the published
patterns (§5.1 ids, job ids, artifact ids); a path parameter is a member like any other (§11.3).
The JobControl and Inspection results with no schema of their own (`SubmitResult`, `JobWait`,
the pages, `Projection`, …) are the `$defs` of `schemas/application-results.schema.json`
(ruling round 4, W5a-Q2; ADR 0019 Amendment 1), which each row `$ref`s; the tests hold every
produced response to its operation's response schema.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from functools import cache
from typing import Any, Final, Literal, Protocol, get_args

from openflowsheet.application.contract import (
    Administration,
    Application,
    Branches,
    Inspection,
    JobControl,
    Page,
    Records,
    SolvePolicies,
)
from openflowsheet.application.documents import published_schemas, validate_inline
from openflowsheet.application.errors import ApiError, ApiErrorCode, ApplicationError, api_error
from openflowsheet.application.inspection_types import AuditRecord, RevisionSummary
from openflowsheet.application.job_records import Job, JobEvent
from openflowsheet.application.job_requests import JobRequest
from openflowsheet.application.policy_types import ReplayPolicy, Right
from openflowsheet.application.projection import (
    MAX_DEPTH,
    MAX_PAGE,
    TEXT_LIMIT,
    bound_document,
    bound_text,
)
from openflowsheet.application.transaction_types import Branch, Change
from openflowsheet.application.validation_report import Task
from openflowsheet.canonical import first_noncanonical
from openflowsheet.schema_check import SCHEMA_BASE, DocumentSchemaError

Transport = Literal["python", "cli", "http", "mcp"]
ALL_TRANSPORTS: Final[tuple[Transport, ...]] = ("python", "cli", "http", "mcp")
#: §5.1: the idempotency-key prefix of in-process `solve` and `reproduce`; transports refuse it.
RESERVED_KEY_PREFIX: Final[str] = "auto:"
#: §4.2, §11.3: `wait_job`'s time-out over a transport is capped at this.
TRANSPORT_WAIT_CAP_S: Final[float] = 30.0
#: §11.4: event pages (default 100, at most 500).
MAX_EVENT_PAGE: Final[int] = 500


class Dispatchable(
    Application,
    JobControl,
    Inspection,
    Records,
    Branches,
    SolvePolicies,
    Administration,
    Protocol,
):
    """What `dispatch` calls: the seven protocols, the raw export, and the audit of a refusal
    made before a method was reached (`LocalApplication`)."""

    def artifact_bytes(self, artifact_id: str) -> bytes: ...

    def audit_refusal(self, operation: str, code: ApiErrorCode) -> None: ...


@dataclass(frozen=True)
class Operation:
    """One row of §4.3's table."""

    name: str
    #: The `LocalApplication` method, which is also the protocol method's name.
    method: str
    right: Right
    request_schema: Mapping[str, Any]
    #: `None` for the raw export, whose response is bytes, not a document.
    response_schema: Mapping[str, Any] | None
    #: `(verb, path)`, or `None` where HTTP does not carry the operation.
    http: tuple[str, str] | None
    mcp_tool: str | None
    transports: tuple[Transport, ...]
    #: `bindings/descriptions/<operation>.md` for an MCP tool (W6c writes and reviews them).
    description_file: str | None
    #: The request document as the method's keyword arguments, after the schema accepted it.
    decode: Callable[[Mapping[str, Any]], dict[str, Any]]
    #: The method's result as its response document (before bounding).
    encode: Callable[[Any], Any]


# ================================================================================== schemas


def _ref(reference: str) -> dict[str, str]:
    return {"$ref": SCHEMA_BASE + reference}


#: The replay report's schema is published under its own base (K05).
REPLAY_REPORT_SCHEMA: Final[str] = (
    "https://raw.githubusercontent.com/computational-chemical-engineering/clearsheet/main/"
    "schemas/replay-report.schema.json"
)
ID: Final = _ref("job.schema.json#/$defs/id")
JOB_ID: Final = _ref("job.schema.json#/$defs/job_id")
ARTIFACT_ID: Final = _ref("job.schema.json#/$defs/artifact_id")
CURSOR: Final = {"type": ["string", "null"], "maxLength": 1024}
POINTER: Final = {"type": "string", "maxLength": 8192}
#: ADR 0075 D8: a display preference's text; its grammar is `units.display.parse_display_units`'s.
DISPLAY_UNITS: Final = {"type": "string", "minLength": 1, "maxLength": 1024}
#: ADR 0058 D7: a message code as `explain` takes it (MSG §3.5).
MESSAGE_CODE: Final = {
    "type": "string",
    "minLength": 1,
    "maxLength": 128,
    "pattern": "^[A-Za-z0-9][A-Za-z0-9_.-]*$",
}


#: ADR 0060 D11: an extension's kind, id and version as the registry's descriptor states them.
EXTENSION_KIND: Final = _ref("extension-descriptor.schema.json#/properties/kind")
EXTENSION_ID: Final = _ref("extension-descriptor.schema.json#/$defs/id")
EXTENSION_VERSION: Final = _ref("extension-descriptor.schema.json#/properties/version")


def _limit(maximum: int) -> dict[str, Any]:
    return {"type": "integer", "minimum": 1, "maximum": maximum}


def _object(
    required: Mapping[str, Any], optional: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    """A closed object schema: `required` members and `optional` ones."""
    return {
        "type": "object",
        "additionalProperties": False,
        "required": sorted(required),
        "properties": {**required, **(optional or {})},
    }


VIEW_MEMBERS: Final[Mapping[str, Any]] = {
    "pointer": POINTER,
    "depth": {"type": "integer", "minimum": 1, "maximum": MAX_DEPTH},
    "cursor": CURSOR,
    "limit": _limit(MAX_PAGE),
}


def _run_member(name: str) -> dict[str, str]:
    return _ref(f"job.schema.json#/$defs/run_body/properties/{name}")


#: ADR 0066 Amendment 3 C-1: `run_body`'s documents, and the scenario also as the document itself.
#: No `oneOf` for it: an error below one has the pointer and the text of the whole member. The
#: document's own schema is judged at submission (`run_documents.given`).
_RUN_DOCUMENTS: Final[Mapping[str, Any]] = {
    "type": "object",
    "properties": {
        "dynamic_scenario": {
            "type": "object",
            "additionalProperties": False,
            "minProperties": 1,
            "maxProperties": 1,
            "properties": {"artifact_id": ARTIFACT_ID, "document": {"type": "object"}},
        }
    },
    "additionalProperties": _ref(
        "job.schema.json#/$defs/run_body/properties/documents/additionalProperties"
    ),
}
#: ADR 0066 D11: `submit_run`'s request, `run_body`'s members and the idempotency key.
SUBMIT_RUN_REQUEST: Final = _object(
    {
        "run_kind": _run_member("run_kind"),
        "documents": _RUN_DOCUMENTS,
        "idempotency_key": ID,
    },
    {name: _run_member(name) for name in ("policy_id", "options", "resume_from")},
)


def _change_set_member(name: str) -> dict[str, str]:
    return _ref(f"change-set.schema.json#/properties/{name}")


#: §4.3: `preview_change`'s body is the ChangeSet without its idempotency key.
PREVIEW_REQUEST: Final = _object(
    {
        "edits": _change_set_member("edits"),
        "expected_revision": _change_set_member("expected_revision"),
    },
    {
        name: _change_set_member(name)
        for name in ("new_revision_id", "restore_from", "task", "author", "branch")
    },
)
#: ADR 0078 D2.3: a branch's public name.
BRANCH_NAME: Final = _ref("change-set.schema.json#/$defs/branch_name")


def _grant_member(name: str) -> dict[str, str]:
    return _ref(f"capability-reference.schema.json#/properties/{name}")


#: ADR 0078 D5.2: `grant_capability`'s request; an absent member takes `project grant`'s default.
GRANT_REQUEST: Final = _object(
    {"principal_id": _grant_member("principal_id"), "idempotency_key": ID},
    {
        name: _grant_member(name)
        for name in ("rights", "limits", "expires_at", "note", "capability_id")
    },
)
#: ADR 0078 D5.2: `set_ambient_pressure`'s request: a value in `unit` (Pa when absent; the
#: units `project ambient` takes, judged as it judges them), or null to clear the declaration.
AMBIENT_REQUEST: Final = _object(
    {"value": {"type": ["number", "null"]}, "idempotency_key": ID},
    {"unit": {"type": "string", "minLength": 1, "maxLength": 32}},
)


def _result(name: str) -> dict[str, str]:
    """A JobControl or Inspection response shape: `$defs/<name>` of
    `application-results.schema.json` (ADR 0019 Amendment 1)."""
    return _ref(f"application-results.schema.json#/$defs/{name}")


#: ADR 0060 D11: `list_capabilities`. `kind` is one kind or several: over HTTP a query member
#: carries one value (a repeated one is refused, §11.3), so one kind travels as a string.
LIST_CAPABILITIES_REQUEST: Final = _object(
    {},
    {
        "kind": {
            "anyOf": [
                EXTENSION_KIND,
                {"type": "array", "minItems": 1, "uniqueItems": True, "items": EXTENSION_KIND},
            ]
        },
        "id_prefix": {"type": "string", "minLength": 1, "maxLength": 128},
        "cursor": CURSOR,
        "limit": _limit(MAX_PAGE),
    },
)
#: ADR 0060 D11: `check_admission`, exactly one of the pair form and the draft form (a revision
#: document, whose members `capabilities.admission_report` reads; this schema asks only for an
#: object), and ADR 0065 D5's per-side form (ADR 0019 Amendment 10; R-1079): a unit and a
#: (method, definition) per side, the side ids checked against the unit's manifest.
CHECK_ADMISSION_REQUEST: Final = {
    **_object(
        {},
        {
            "pair": _object(
                {"unit": EXTENSION_ID, "method": EXTENSION_ID},
                {
                    "definition": EXTENSION_ID,
                    "unit_version": EXTENSION_VERSION,
                    "method_version": EXTENSION_VERSION,
                },
            ),
            "revision": {"type": "object"},
            "sides": _object(
                {
                    "unit": EXTENSION_ID,
                    "sides": {
                        "type": "object",
                        "minProperties": 1,
                        "additionalProperties": _object(
                            {"method": EXTENSION_ID, "definition": EXTENSION_ID}
                        ),
                    },
                }
            ),
        },
    ),
    "minProperties": 1,
    "maxProperties": 1,
}


#: ADR 0061 D1, D9, D12: a record SHA, a lookup scheme, a record type, a user-file format and
#: the five `defaults` of a v1 user file (F3 decision WO5a-7: exactly these, `origin` a list).
RECORD_SHA: Final = _ref("record-v2.schema.json#/$defs/sha256")
RECORD_SCHEMES: Final = ("sha256", "inchikey", "inchi", "cas", "id", "name", "formula")
RECORD_TYPE: Final = _ref("record-v2.schema.json#/properties/record_type")
USER_FILE_FORMATS: Final = ("component-record-v1-yaml", "record-v2-json", "record-v2-yaml")
#: The largest user file's text a request carries (characters).
MAX_FILE_TEXT: Final[int] = 8 * 1024 * 1024
_TEXT: Final = {"type": "string", "minLength": 1, "maxLength": 4096}
RECORD_DEFAULTS: Final = _object(
    {
        "origin": {"type": "array", "maxItems": 64, "items": _TEXT},
        "derivation": _TEXT,
        "source_id": _TEXT,
        "source_version": _TEXT,
        "citation": _TEXT,
    }
)
#: ADR 0061 D13 `search_records`: a key, optionally in one scheme (which needs the key).
SEARCH_RECORDS_REQUEST: Final = {
    **_object(
        {},
        {
            "key": {"type": "string", "minLength": 1, "maxLength": 1024},
            "scheme": {"enum": list(RECORD_SCHEMES)},
            "record_type": RECORD_TYPE,
            "cursor": CURSOR,
            "limit": _limit(MAX_PAGE),
        },
    ),
    "dependentRequired": {"scheme": ["key"]},
}
#: ADR 0061 D13 `register_record`: a record, or a user file with its optional `defaults`
#: (F3 decision WO5b-3: and the client's optional `local_path`, which only the volatile block
#: carries).
REGISTER_RECORD_REQUEST: Final = {
    **_object(
        {},
        {
            "record": {"type": "object"},
            "file": _object(
                {
                    "format": {"enum": list(USER_FILE_FORMATS)},
                    "content": {"type": "string", "maxLength": MAX_FILE_TEXT},
                },
                {"local_path": {"type": "string", "minLength": 1, "maxLength": 4096}},
            ),
            "defaults": RECORD_DEFAULTS,
        },
    ),
    # Exactly one of `record` and `file`, `defaults` only with `file`, and no top-level
    # combinator (MCP clients refuse one, W6e).
    "minProperties": 1,
    "dependentRequired": {"defaults": ["file"]},
    "dependentSchemas": {"record": {"maxProperties": 1}},
}
#: X11 registration 1.5 `fit_record`: the stored component to fit onto, the correlation (its
#: property and form), the table (judged by `records.fit`, which names the first defect by its
#: pointer: only an object is required here), the origins and the source (id, version and
#: citation required; `licence_stated` and `url` optional), and the optional rounding (null, or
#: `{decimals}`, judged by `records.fit`).
FIT_RECORD_REQUEST: Final = _object(
    {
        "record_sha256": RECORD_SHA,
        "property": _TEXT,
        "form": _TEXT,
        "table": {"type": "object"},
        "origin": {"type": "array", "maxItems": 64, "items": _TEXT},
        "source": _object(
            {"id": _TEXT, "version": _TEXT, "citation": {"type": "string", "maxLength": 4096}},
            {
                "licence_stated": {"type": ["string", "null"], "maxLength": 4096},
                "url": {"type": ["string", "null"], "maxLength": 4096},
            },
        ),
    },
    {"rounding": {"type": ["object", "null"]}},
)
#: ADR 0061 D13 `validate_record`. A reaction's ν is a JSON number, never a boolean, and every
#: stoichiometry key must be a `components` key (checked by the operation; F3 decision WO5a-3).
VALIDATE_RECORD_REQUEST: Final = {
    **_object(
        {},
        {
            "record": {"type": "object"},
            "records": {
                "type": "array",
                "maxItems": MAX_PAGE,
                "items": {"anyOf": [RECORD_SHA, {"type": "object"}]},
            },
            "components": {
                "type": "object",
                "maxProperties": MAX_PAGE,
                "propertyNames": {"minLength": 1, "maxLength": 256},
                "additionalProperties": RECORD_SHA,
            },
            "reactions": {
                "type": "array",
                "maxItems": MAX_PAGE,
                "items": _object(
                    {
                        "id": {"type": "string", "minLength": 1, "maxLength": 256},
                        "stoichiometry": {
                            "type": "object",
                            "minProperties": 1,
                            "maxProperties": MAX_PAGE,
                            "propertyNames": {"minLength": 1, "maxLength": 256},
                            "additionalProperties": {"type": "number"},
                        },
                    }
                ),
            },
        },
    ),
    "minProperties": 1,
    "dependentRequired": {"reactions": ["components"]},
}
#: ADR 0061 D13 `assess_rights`: one D11 row for (source, record) or for the whole source.
ASSESS_RIGHTS_REQUEST: Final = _object(
    {
        "source_id": _TEXT,
        "record_sha256": RECORD_SHA,
        "scope": {"enum": ["record", "source"]},
        "assessment": {"enum": ["permitted", "unknown", "refused"]},
        "basis": _TEXT,
    },
    {"conditions": {"anyOf": [_TEXT, {"type": "null"}]}},
)


# ================================================================================= decoding


def _members(*names: str) -> Callable[[Mapping[str, Any]], dict[str, Any]]:
    """The request members named, those present, as keyword arguments of the same names."""

    def decode(document: Mapping[str, Any]) -> dict[str, Any]:
        return {name: document[name] for name in names if name in document}

    return decode


def _unreserved(key: str, name: str) -> None:
    if key.startswith(RESERVED_KEY_PREFIX):
        raise DocumentSchemaError(
            name,
            "/idempotency_key",
            f"the key prefix {RESERVED_KEY_PREFIX!r} is reserved for in-process solve and "
            "reproduce; choose another key",
        )


def _decode_commit(document: Mapping[str, Any]) -> dict[str, Any]:
    change, expected_revision, idempotency_key = Change.from_change_set(document)
    _unreserved(idempotency_key, "commit_change")
    return {
        "change": change,
        "expected_revision": expected_revision,
        "idempotency_key": idempotency_key,
    }


#: §4.2: a preview has no key of its own; this placeholder completes the ChangeSet to build it.
PREVIEW_KEY: Final[str] = "preview"


def _decode_preview(document: Mapping[str, Any]) -> dict[str, Any]:
    change, expected_revision, _ = Change.from_change_set(
        {**document, "idempotency_key": PREVIEW_KEY}
    )
    return {"change": change, "expected_revision": expected_revision}


def _decode_keyed(name: str, *names: str) -> Callable[[Mapping[str, Any]], dict[str, Any]]:
    """A keyed write's members, its idempotency key outside the reserved prefix."""
    members = _members(*names, "idempotency_key")

    def decode(document: Mapping[str, Any]) -> dict[str, Any]:
        _unreserved(document["idempotency_key"], name)
        return members(document)

    return decode


def _decode_branch_write(name: str) -> Callable[[Mapping[str, Any]], dict[str, Any]]:
    """ADR 0078 D2.5: a branch write's members, its idempotency key outside the reserved prefix."""
    members = _members("name", "revision_id", "expected_revision", "idempotency_key")

    def decode(document: Mapping[str, Any]) -> dict[str, Any]:
        _unreserved(document["idempotency_key"], name)
        return members(document)

    return decode


def _decode_submit(document: Mapping[str, Any]) -> dict[str, Any]:
    request = JobRequest.from_document(document)
    _unreserved(request.idempotency_key, "submit_job")
    return {"request": request}


def _decode_reproduce(document: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "bundle_path": document["bundle_path"],
        "policy": ReplayPolicy.from_document(document["policy"]),
    }


def _decode_wait(document: Mapping[str, Any]) -> dict[str, Any]:
    arguments = _members("job_id", "after_sequence", "timeout_s")(document)
    if "timeout_s" in arguments:
        arguments["timeout_s"] = min(float(arguments["timeout_s"]), TRANSPORT_WAIT_CAP_S)
    return arguments


def _document(result: Any) -> Any:
    return result.as_document()


def _page_of(item: Callable[[Any], Any]) -> Callable[[Page[Any]], dict[str, Any]]:
    return lambda page: page.as_document(item)


def _raw(result: bytes) -> bytes:
    return result


# ================================================================================== the table


def _row(
    name: str,
    right: Right,
    request_schema: Mapping[str, Any],
    response_schema: Mapping[str, Any] | None,
    http: tuple[str, str] | None,
    *,
    decode: Callable[[Mapping[str, Any]], dict[str, Any]],
    encode: Callable[[Any], Any] = _document,
    mcp_tool: str | None = None,
    transports: tuple[Transport, ...] = ALL_TRANSPORTS,
) -> Operation:
    if "mcp" in transports and mcp_tool is None:
        mcp_tool = name
    return Operation(
        name=name,
        method=name,
        right=right,
        request_schema=request_schema,
        response_schema=response_schema,
        http=http,
        mcp_tool=mcp_tool,
        transports=transports,
        description_file=f"descriptions/{name}.md" if "mcp" in transports else None,
        decode=decode,
        encode=encode,
    )


_VIEW = ("pointer", "depth", "cursor", "limit")

#: §4.3, in its order. The right of each row is §10.1's and equals `authz.OPERATION_RIGHTS`
#: (a test pins the two together; this module imports nothing outside the contract).
OPERATIONS: Final[Mapping[str, Operation]] = {
    row.name: row
    for row in (
        # Application (frozen)
        _row(
            "validate",
            "read",
            _object(
                {"revision_id": ID, "task": {"enum": list(get_args(Task))}},
                {"optimization": _ref("optimization-request.schema.json")},
            ),
            _ref("validation-report.schema.json"),
            ("POST", "/v1/revisions/{revision_id}/validate"),
            decode=_members("revision_id", "task", "optimization"),
            mcp_tool="validate_revision",
        ),
        _row(
            "commit_change",
            "draft",
            _ref("change-set.schema.json"),
            _ref("transaction-result.schema.json"),
            ("POST", "/v1/changes"),
            decode=_decode_commit,
        ),
        _row(
            "solve",
            "execute",
            _object({"revision_id": ID, "policy_id": ID}),
            _ref("run-result.schema.json"),
            None,
            decode=_members("revision_id", "policy_id"),
            transports=("python", "cli"),
        ),
        _row(
            "reproduce",
            "execute",
            _object(
                {
                    "bundle_path": {"type": "string", "minLength": 1, "maxLength": 4096},
                    "policy": _object({"rerun": {"type": "boolean"}}),
                }
            ),
            {"$ref": REPLAY_REPORT_SCHEMA},
            None,
            decode=_decode_reproduce,
            transports=("python", "cli"),
        ),
        # JobControl
        _row(
            "submit_job",
            "execute",
            _ref("job.schema.json#/$defs/job_request"),
            _result("submit_result"),
            ("POST", "/v1/jobs"),
            decode=_decode_submit,
        ),
        # ADR 0066 D11 (ADR 0019 Amendment 11): a run by its kind; the job is the response.
        _row(
            "submit_run",
            "execute",
            SUBMIT_RUN_REQUEST,
            _ref("job.schema.json"),
            ("POST", "/v1/runs"),
            decode=_decode_keyed(
                "submit_run", "run_kind", "documents", "policy_id", "options", "resume_from"
            ),
        ),
        _row(
            "get_job",
            "read",
            _object({"job_id": JOB_ID}),
            _ref("job.schema.json"),
            ("GET", "/v1/jobs/{job_id}"),
            decode=_members("job_id"),
        ),
        _row(
            "list_jobs",
            "read",
            _object(
                {},
                {
                    "status": {
                        "anyOf": [_ref("job.schema.json#/$defs/job_status"), {"type": "null"}]
                    },
                    "cursor": CURSOR,
                    "limit": _limit(MAX_PAGE),
                },
            ),
            _result("job_page"),
            ("GET", "/v1/jobs"),
            decode=_members("status", "cursor", "limit"),
            encode=_page_of(Job.as_document),
        ),
        _row(
            "list_job_events",
            "read",
            _object(
                {"job_id": JOB_ID},
                {
                    "after_sequence": {"type": "integer", "minimum": -1},
                    "limit": _limit(MAX_EVENT_PAGE),
                },
            ),
            _result("job_event_page"),
            ("GET", "/v1/jobs/{job_id}/events"),
            decode=_members("job_id", "after_sequence", "limit"),
            encode=_page_of(JobEvent.as_document),
        ),
        _row(
            "wait_job",
            "read",
            _object(
                {"job_id": JOB_ID},
                {
                    "after_sequence": {"type": "integer", "minimum": -1},
                    "timeout_s": {"type": "number", "minimum": 0},
                },
            ),
            _result("job_wait"),
            ("GET", "/v1/jobs/{job_id}/wait"),
            decode=_decode_wait,
        ),
        _row(
            "cancel_job",
            "execute",
            _object({"job_id": JOB_ID}),
            _ref("job.schema.json"),
            ("POST", "/v1/jobs/{job_id}/cancel"),
            decode=_members("job_id"),
        ),
        # ADR 0075 D8 (ADR 0019 Amendment 17): an optional display preference, echoed.
        _row(
            "get_job_result",
            "read",
            _object({"job_id": JOB_ID}, {"display_units": DISPLAY_UNITS}),
            _ref("job.schema.json#/$defs/job_result"),
            ("GET", "/v1/jobs/{job_id}/result"),
            decode=_members("job_id", "display_units"),
        ),
        # Inspection
        _row(
            "get_project",
            "read",
            _object({}),
            _result("project_summary"),
            ("GET", "/v1/project"),
            decode=_members(),
        ),
        _row(
            "list_models",
            "read",
            _object({}),
            _result("model_registry_view"),
            ("GET", "/v1/models"),
            decode=_members(),
        ),
        _row(
            "list_revisions",
            "read",
            _object({}, {"cursor": CURSOR, "limit": _limit(MAX_PAGE)}),
            _result("revision_page"),
            ("GET", "/v1/revisions"),
            decode=_members("cursor", "limit"),
            encode=_page_of(RevisionSummary.as_document),
        ),
        _row(
            "get_revision",
            "read",
            _object({"revision_id": ID}, VIEW_MEMBERS),
            _result("projection"),
            ("GET", "/v1/revisions/{revision_id}"),
            decode=_members("revision_id", *_VIEW),
        ),
        _row(
            "diff_revisions",
            "read",
            _object({"from_revision": ID, "to_revision": ID}),
            _result("semantic_diff"),
            ("GET", "/v1/revisions/{from_revision}/diff/{to_revision}"),
            decode=_members("from_revision", "to_revision"),
        ),
        _row(
            "inspect_structure",
            "read",
            _object({"revision_id": ID}, VIEW_MEMBERS),
            _result("projection"),
            ("GET", "/v1/revisions/{revision_id}/structure"),
            decode=_members("revision_id", *_VIEW),
        ),
        _row(
            "preview_change",
            "read",
            PREVIEW_REQUEST,
            _ref("transaction-result.schema.json"),
            ("POST", "/v1/changes/preview"),
            decode=_decode_preview,
        ),
        _row(
            "get_artifact",
            "read",
            _object({"artifact_id": ARTIFACT_ID}, VIEW_MEMBERS),
            _result("projection"),
            ("GET", "/v1/artifacts/{artifact_id}"),
            decode=_members("artifact_id", *_VIEW),
        ),
        # ADR 0068 (ST, ADR 0019 Amendment 13): an ended job's stream table, computed on read;
        # ADR 0075 D8 (ADR 0019 Amendment 17): an optional display preference, echoed.
        # ADR 0068 Amendment X17-A3 (ADR 0019 Amendment 20): `transport`, each phase's transport
        # object (registration X17 decision 4).
        _row(
            "get_stream_table",
            "read",
            _object(
                {"job_id": ID},
                {**VIEW_MEMBERS, "display_units": DISPLAY_UNITS, "transport": {"type": "boolean"}},
            ),
            _result("projection"),
            ("GET", "/v1/jobs/{job_id}/stream-table"),
            decode=_members("job_id", *_VIEW, "display_units", "transport"),
        ),
        # ADR 0066 Amendment 5 (E-2): the stored rows of a run in time. A `POST`, since over HTTP a
        # query member carries one value and `variables` is a list.
        _row(
            "get_trajectory",
            "read",
            _object(
                {"job_id": ID},
                {
                    "variables": {
                        "type": "array",
                        "maxItems": 100,
                        "uniqueItems": True,
                        "items": {"type": "string", "minLength": 1, "maxLength": 1024},
                    },
                    "t_from": {"type": ["number", "null"]},
                    "t_to": {"type": ["number", "null"]},
                    "max_rows": {"type": "integer", "minimum": 2, "maximum": 2000},
                    "every": {"type": "boolean"},
                    "cursor": CURSOR,
                },
            ),
            _result("trajectory_view"),
            ("POST", "/v1/jobs/{job_id}/trajectory"),
            decode=_members("job_id", "variables", "t_from", "t_to", "max_rows", "every", "cursor"),
        ),
        # ADR 0019 Amendment 3 (A3.3): the audit, by `seq`. Python, CLI and HTTP; no MCP tool
        # (an MCP tool needs a reviewed description). `order` is a string, not a boolean: the
        # HTTP binding converts only numeric query values.
        _row(
            "list_audit",
            "read",
            _object(
                {},
                {
                    "principal_id": {"anyOf": [ID, {"type": "null"}]},
                    "operation": {"type": ["string", "null"], "minLength": 1, "maxLength": 128},
                    "order": {"enum": ["ascending", "descending"]},
                    "cursor": CURSOR,
                    "limit": _limit(MAX_PAGE),
                },
            ),
            _result("audit_page"),
            ("GET", "/v1/audit"),
            decode=_members("principal_id", "operation", "order", "cursor", "limit"),
            encode=_page_of(AuditRecord.as_document),
            transports=("python", "cli", "http"),
        ),
        # ADR 0058 D7 (MSG §3.5): a message-catalogue entry; it reads no project state.
        _row(
            "explain",
            "read",
            _object({"code": MESSAGE_CODE}),
            _result("message_entry"),
            ("GET", "/v1/explain/{code}"),
            decode=_members("code"),
        ),
        # ADR 0060 D11 (F1, ADR 0019 Amendment 7): the extension registry; neither reads the
        # project.
        _row(
            "list_capabilities",
            "read",
            LIST_CAPABILITIES_REQUEST,
            _result("capability_page"),
            ("GET", "/v1/capabilities"),
            decode=_members("kind", "id_prefix", "cursor", "limit"),
        ),
        _row(
            "check_admission",
            "read",
            CHECK_ADMISSION_REQUEST,
            _result("admission_report"),
            ("POST", "/v1/admission/check"),
            decode=_members("pair", "revision", "sides"),
        ),
        # Records: ADR 0061 D13 (F3, ADR 0019 Amendment 8), the record store and its rights
        _row(
            "search_records",
            "read",
            SEARCH_RECORDS_REQUEST,
            _result("record_page"),
            ("POST", "/v1/records/search"),
            decode=_members("key", "scheme", "record_type", "cursor", "limit"),
        ),
        _row(
            "get_record",
            "read",
            _object({"record_sha256": RECORD_SHA}),
            _result("record_view"),
            ("GET", "/v1/records/{record_sha256}"),
            decode=_members("record_sha256"),
        ),
        _row(
            "register_record",
            "draft",
            REGISTER_RECORD_REQUEST,
            _result("record_registration_result"),
            ("POST", "/v1/records"),
            decode=_members("record", "file", "defaults"),
        ),
        _row(
            "fit_record",
            "draft",
            FIT_RECORD_REQUEST,
            _result("record_registration_result"),
            ("POST", "/v1/records/fit"),
            decode=_members(
                "record_sha256", "property", "form", "table", "origin", "source", "rounding"
            ),
        ),
        _row(
            "validate_record",
            "read",
            VALIDATE_RECORD_REQUEST,
            _result("record_validation_report"),
            ("POST", "/v1/records/validate"),
            decode=_members("record", "records", "components", "reactions"),
        ),
        _row(
            "assess_rights",
            "policy",
            ASSESS_RIGHTS_REQUEST,
            _result("rights_assessment_result"),
            ("POST", "/v1/records/rights"),
            decode=_members(
                "source_id", "record_sha256", "scope", "assessment", "conditions", "basis"
            ),
        ),
        # Branches: ADR 0078 D2.5 (X06, ADR 0019 Amendment 18), named refs of the project store
        _row(
            "list_branches",
            "read",
            _object({}, {"cursor": CURSOR, "limit": _limit(MAX_PAGE)}),
            _result("branch_page"),
            ("GET", "/v1/branches"),
            decode=_members("cursor", "limit"),
            encode=_page_of(Branch.as_document),
        ),
        _row(
            "create_branch",
            "draft",
            _object({"name": BRANCH_NAME, "revision_id": ID, "idempotency_key": ID}),
            _result("branch_result"),
            ("POST", "/v1/branches"),
            decode=_decode_branch_write("create_branch"),
        ),
        _row(
            "delete_branch",
            "draft",
            _object({"name": BRANCH_NAME, "expected_revision": ID, "idempotency_key": ID}),
            _result("branch_result"),
            ("POST", "/v1/branches/{name}/delete"),
            decode=_decode_branch_write("delete_branch"),
        ),
        # SolvePolicies: ADR 0078 D4.5 (X06, ADR 0019 Amendment 18), project solve policies
        _row(
            "register_solve_policy",
            "draft",
            _object({"policy": _ref("solve-policy.schema.json"), "idempotency_key": ID}),
            _result("solve_policy_registration"),
            ("POST", "/v1/solve-policies"),
            decode=_decode_keyed("register_solve_policy", "policy"),
        ),
        _row(
            "get_solve_policy",
            "read",
            _object({"policy_id": ID}),
            _result("solve_policy_view"),
            ("GET", "/v1/solve-policies/{policy_id}"),
            decode=_members("policy_id"),
        ),
        # Administration: ADR 0078 D5.2 (X06, ADR 0019 Amendment 18), in-band policy administration
        _row(
            "get_policy",
            "policy",
            _object({}),
            _ref("project-policy.schema.json"),
            ("GET", "/v1/policy"),
            decode=_members(),
        ),
        _row(
            "grant_capability",
            "policy",
            GRANT_REQUEST,
            _result("grant_result"),
            ("POST", "/v1/policy/grants"),
            decode=_decode_keyed(
                "grant_capability",
                "principal_id",
                "rights",
                "limits",
                "expires_at",
                "note",
                "capability_id",
            ),
        ),
        _row(
            "revoke_capability",
            "policy",
            _object({"capability_id": ID, "idempotency_key": ID}),
            _result("revoke_result"),
            ("POST", "/v1/policy/grants/{capability_id}/revoke"),
            decode=_decode_keyed("revoke_capability", "capability_id"),
        ),
        _row(
            "set_ambient_pressure",
            "policy",
            AMBIENT_REQUEST,
            _result("ambient_pressure_result"),
            ("POST", "/v1/policy/ambient-pressure"),
            decode=_decode_keyed("set_ambient_pressure", "value", "unit"),
        ),
        # The raw export (Python, CLI, HTTP; never MCP)
        _row(
            "artifact_bytes",
            "read",
            _object({"artifact_id": ARTIFACT_ID}),
            None,
            ("GET", "/v1/artifacts/{artifact_id}/raw"),
            decode=_members("artifact_id"),
            encode=_raw,
            transports=("python", "cli", "http"),
        ),
    )
}

#: An unknown operation's name, as the audit records it: bounded, since it is request text.
_UNKNOWN_NAME_LIMIT: Final[int] = 128


# ================================================================================= dispatch


def project_error(error: ApiError) -> ApiError:
    """§10.4 over an error: its explanation attached as `detail.explanation` (MSG §3.3), then its
    message and every string and key of its detail bounded. Idempotent: an error projected
    once keeps the explanation it carries."""
    explained = explained_detail(error.as_document())
    return ApiError(
        code=error.code,
        message=bound_text(error.message, TEXT_LIMIT),
        retryable=error.retryable,
        detail=bound_document(explained["detail"]),
    )


def project_response(operation: Operation, document: Any) -> Any:
    """§10.4: the response every transport carries for `document` (`operation.encode` of the
    method's result) — every `ApiError` document it holds explained (MSG §3.3), then bounded;
    the raw export's bytes pass as they are."""
    if operation.response_schema is None:
        return document
    for location in error_locations(operation.name):
        document = _explained_at(document, location)
    return bound_document(document)


# ============================================================== explanations (MSG §3.3, §4.7)

_ERROR_SCHEMA: Final[str] = SCHEMA_BASE + "api-error.schema.json#"
#: A location's step into any array item or any member of a map.
ANY: Final[str] = "*"


def explained_detail(document: Mapping[str, Any]) -> dict[str, Any]:
    """An `ApiError` document with `detail.explanation` (surface null) attached, unless it
    carries one already. The explanation is rendered on the way out and stored nowhere (I2)."""
    from openflowsheet.messages.render import render_error

    detail = document.get("detail")
    if not isinstance(detail, Mapping):
        return dict(document)
    if isinstance(detail.get("explanation"), Mapping):
        return {**document, "detail": dict(detail)}
    return {**document, "detail": {**detail, "explanation": render_error(document)}}


@cache
def error_locations(name: str) -> tuple[tuple[str, ...], ...]:
    """Where `name`'s response schema `$ref`s `api-error.schema.json`: member names, and `ANY`
    for an array item or a map member. Read from the resolved response schema, so a new
    `ApiError` member of a result is explained without being listed anywhere."""
    schema = OPERATIONS[name].response_schema
    found: set[tuple[str, ...]] = set()
    if schema is not None:
        _error_refs(schema, published_schemas(), None, (), (), found)
    return tuple(sorted(found))


def _error_refs(
    node: Any,
    documents: Mapping[str, Mapping[str, Any]],
    base: str | None,
    path: tuple[str, ...],
    active: tuple[str, ...],
    found: set[tuple[str, ...]],
) -> None:
    """Add to `found` the location of every `$ref` to `_ERROR_SCHEMA` under `node`: a `$ref` is
    followed into its published document unless it is in `active` (a cycle), then every
    `_subschemas` member is walked at its location. Raises `ValueError` for a `$ref` into a
    document that is not in `documents` (a schema that is not published)."""
    if not isinstance(node, Mapping):
        return
    reference = node.get("$ref")
    if isinstance(reference, str):
        address, _, fragment = reference.partition("#")
        document_id = address or base
        if document_id is None or document_id not in documents:
            raise ValueError(f"$ref {reference!r} is not into a published schema")
        if f"{document_id}#{fragment}" == _ERROR_SCHEMA:
            found.add(path)
        elif f"{document_id}#{fragment}" not in active:
            target = _pointer_target(documents[document_id], fragment)
            _error_refs(
                target, documents, document_id, path, (*active, f"{document_id}#{fragment}"), found
            )
    for schema, location in _subschemas(node, path):
        _error_refs(schema, documents, base, location, active, found)


def _pointer_target(document: Mapping[str, Any], fragment: str) -> Any:
    """The value the JSON pointer `fragment` names in `document`: an array step is an index, an
    object step a member name, `~1` and `~0` unescaped. A lax subset of RFC 6901, enough for the
    published schemas: a fragment without a leading `/` names the whole document, `int` accepts a
    sign or leading zeros, there is no percent-decoding, and stepping into a scalar raises
    `TypeError`. The strict form is `projection.resolve`; `bindings/mcp.py`'s `_resolve` repeats
    this walk with its prologue (S17 review 9: not merged, the accepted inputs and exceptions
    differ)."""
    target: Any = document
    for token in fragment.split("/")[1:]:
        token = token.replace("~1", "/").replace("~0", "~")
        target = target[int(token)] if isinstance(target, list) else target[token]
    return target


def _subschemas(
    node: Mapping[str, Any], path: tuple[str, ...]
) -> Iterator[tuple[Any, tuple[str, ...]]]:
    """`node`'s subschemas in walking order, each with its location: `allOf`, `anyOf`, `oneOf`,
    `if`, `then` and `else` at `path`; `properties` at `path` and the member name;
    `patternProperties`, `additionalProperties`, `items` and `prefixItems` at `path` and `ANY`.
    An absent `if`, `then`, `else`, `additionalProperties` or `items` comes as `None`. Lazy, so
    each member is read when the walk reaches it."""
    for keyword in ("allOf", "anyOf", "oneOf"):
        for branch in node.get(keyword, ()):
            yield branch, path
    for keyword in ("if", "then", "else"):
        yield node.get(keyword), path
    for member, schema in (node.get("properties") or {}).items():
        yield schema, (*path, member)
    for schema in (node.get("patternProperties") or {}).values():
        yield schema, (*path, ANY)
    for keyword in ("additionalProperties", "items"):
        yield node.get(keyword), (*path, ANY)
    for schema in node.get("prefixItems", ()):
        yield schema, (*path, ANY)


def _explained_at(document: Any, location: tuple[str, ...]) -> Any:
    """`document` with the `ApiError` documents at `location` explained (new containers along
    the location; nothing the caller holds is mutated)."""
    if not location:
        if isinstance(document, Mapping) and isinstance(document.get("code"), str):
            return explained_detail(document)
        return document
    step, rest = location[0], location[1:]
    if step == ANY:
        if isinstance(document, list):
            return [_explained_at(item, rest) for item in document]
        if isinstance(document, Mapping):
            return {key: _explained_at(value, rest) for key, value in document.items()}
        return document
    if isinstance(document, Mapping) and step in document:
        return {**document, step: _explained_at(document[step], rest)}
    return document


def dispatch(app: Dispatchable, name: str, request: Any) -> Any:
    """§4.3: the one path from a request document to a response, for every binding.

    Raises `ApplicationError` carrying a bounded `ApiError` for every refusal; returns the
    bounded response document (the raw export: bytes).
    """
    operation = OPERATIONS.get(name) if isinstance(name, str) else None
    if operation is None:
        shown = bound_text(str(name), _UNKNOWN_NAME_LIMIT)
        app.audit_refusal(shown, "invalid_request")
        raise ApplicationError(
            project_error(
                ApiError(
                    code="invalid_request",
                    message="no such operation",
                    retryable=False,
                    detail={"operation": shown, "operations": sorted(OPERATIONS)},
                )
            )
        )
    arguments = _decoded(app, operation, request)
    try:
        result = getattr(app, operation.method)(**arguments)
    except ApplicationError as refused:
        raise ApplicationError(project_error(refused.error)) from None
    return project_response(operation, operation.encode(result))


def _decoded(app: Dispatchable, operation: Operation, request: Any) -> dict[str, Any]:
    """Steps 1–3: canonical form, schema, typed arguments; a refusal is audited and raised."""
    pointer = first_noncanonical(request)
    if pointer is not None:
        app.audit_refusal(operation.name, "document_not_canonical")
        raise ApplicationError(
            project_error(
                ApiError(
                    code="document_not_canonical",
                    message="a value has no canonical JSON form (NaN, an infinity, an integer "
                    "beyond 2^53 that is not a binary64's canonical spelling, or not JSON at "
                    "all)",
                    retryable=False,
                    detail={"pointer": pointer},
                )
            )
        )
    try:
        validate_inline(operation.name, operation.request_schema, request)
        return operation.decode(request)
    except DocumentSchemaError as error:
        app.audit_refusal(operation.name, "invalid_request")
        refused = api_error("invalid_request", error.message, pointer=error.pointer)
        raise ApplicationError(project_error(refused.error)) from None
