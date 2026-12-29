"""The command line: `validate`, `solve`, `optimize`, `inspect`, `replay`, `project`, `api`,
`explain`, `streams`, `trajectory`, `capabilities`, `admission`, `records`, `serve-http`,
`serve-mcp`. K06, gates
G02 and G06; T07 §10.3, §11.5; OPT design §4.12; ADR 0060 D11; ADR 0061 D13.

Blueprint D15: local Python and CLI share one contract and neither requires a network round
trip. So this module is thin on purpose — it parses arguments, calls the application layer,
and prints. Anything it computed for itself would be behaviour a Python caller could not get.

**G06 is "the end-to-end example is inspectable without unrelated code".** That is what
`inspect` is for: point it at a bundle and it prints what the run was, what was checked, what
was found and what was not claimed — without the reader importing anything, reading a test, or
knowing which of eleven modules to start from.

**T07 (design note §11.5): `api` is the CLI binding of the contract.**
`openflowsheet api <operation> --project DIR (--json '<request>' | --json-file F)
[--raw-out FILE]` opens the project as `LOCAL_OWNER` (§10.2), sends the request document through
`operations.dispatch` — the one path every binding takes — and prints the response as canonical
JSON. Exit 0 is a domain result, whatever its status; an `ApiError` is printed the same way and
exits `API_EXIT_CODES[code]`, 2–16 in §5.8's order. Exit 1 means no call was made: the request
file could not be read or the project could not be opened (the message is on stderr).

**MSG §3.7: machine documents on stdout, human text on stderr.** A refused `api` or `validate`
prints the projected `ApiError` document (with `detail.explanation`) on stdout and its layered
text (surface `cli`) on stderr, whether or not stderr is a terminal. An exception no command
handles prints `internal_error`'s layered text, then the traceback, and exits 1.

`api` runs jobs on the inline executor only. §11.5 names `--executor inline|process`, but a
one-shot command closes its project when it returns, and closing a process executor ends every
job it still runs `cancelled(server_shutdown)` (§9.3) — so the process executor belongs to the
servers, which live as long as their jobs (build-lane decision W5b-Q1, `docs/T07_DECISIONS.md`).

**ST §6.3 (ADR 0068): `streams` prints a run's stream table** — a project's ended job through
`get_stream_table` (as `LOCAL_OWNER`, paged and assembled by `stream_table_format.assemble`), or a
bundle directory through `stream_table.from_bundle` — as `text`, `json` or `csv`
(`stream_table_format`). A refusal exits `API_EXIT_CODES[code]` with its layered text on stderr
(and, with `--format json`, the projected `ApiError` document on stdout).

**The servers** (§11.2, §10.2). `serve-http` opens the project with the process executor and
serves it with `serving.serve_http` until interrupted: the REST routes and MCP over streamable
HTTP at `/mcp` (ADR 0078 D1), and with `--ui` the diagnostic web shell at `/ui/` (M06);
`serve-mcp` is `serving.serve_mcp`, over stdio.
Both need the `server` extra; without it, or when the project cannot be opened, or (`--ui`) when
the shell's packaged files are missing, they refuse to start with exit 1 and the reason on stderr.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import os
import sys
import textwrap
import traceback
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final, get_args

from openflowsheet.application.errors import ApiErrorCode
from openflowsheet.application.validation import validate
from openflowsheet.registry import default_registry

if TYPE_CHECKING:
    from openflowsheet.application.errors import ApiError
    from openflowsheet.application.local import LocalApplication

#: §11.5: an `ApiError`'s exit code, 2–16 in §5.8's table order (`ApiErrorCode`'s order). 0 is a
#: domain result; 1 is a call that was never made. argparse's own usage error is also 2.
API_EXIT_CODES: Final[Mapping[str, int]] = {
    code: 2 + index for index, code in enumerate(get_args(ApiErrorCode))
}
#: §10.2: where `serve-mcp` finds its token file when `--token-file` is not given.
TOKEN_FILE_VARIABLE: Final[str] = "OPENFLOWSHEET_TOKEN_FILE"


def _load(path: Path) -> Any:
    import yaml

    text = path.read_text(encoding="utf-8")
    return yaml.safe_load(text) if path.suffix in (".yaml", ".yml") else json.loads(text)


def command_validate(arguments: argparse.Namespace) -> int:
    """Blueprint §4.3: a status is computed from a revision and a task, never set.

    `--task optimization` takes the optimization request as `--request FILE` (OPT design §4.11,
    §4.12). A refusal — no audited NLP solver (`unsupported`, `nlp_solver_unavailable`), or no
    request (`invalid_request`, `/optimization`) — is printed as `api` prints a typed error
    document, and the command exits its §5.8 code.
    """
    from openflowsheet.application.errors import ApplicationError

    request = None if arguments.request is None else _load(Path(arguments.request))
    try:
        report = validate(_load(Path(arguments.revision)), arguments.task, optimization=request)
    except ApplicationError as refused:
        return _print_refusal(refused.error)
    if arguments.json:
        print(json.dumps(report.as_document(), indent=1, sort_keys=True))
        return 0 if report.status != "INVALID" else 1

    print(f"revision  {report.revision_id}")
    print(f"task      {report.task}")
    print(f"status    {report.status}")
    marks = {"PASS": "ok  ", "FAIL": "FAIL", "WARN": "warn", "NOT_RUN": "  - "}
    for check in report.checks:
        print(f"  [{marks[check.result]}] {check.id}: {check.message}")
        if check.implicated_objects:
            print(f"           implicated: {', '.join(check.implicated_objects)}")
        if check.result in ("FAIL", "WARN") and (line := _check_line(check.id)) is not None:
            print(line)
    if report.structural_counts is None:
        print(f"\nstructural counts: not computed — {report.structural_counts_absent_reason}")
    else:
        counts = report.structural_counts
        print(
            f"\nstructural counts: {counts['equations']} equations, "
            f"{counts['free_variables']} free variables, {counts['matched']} matched, "
            f"{counts['unmatched']} unmatched"
        )
    return 0 if report.status != "INVALID" else 1


def _check_line(check_id: str) -> str | None:
    """MSG §3.7: under a FAIL or WARN check whose catalogue entry is complete, its summary and
    action on one line, indented by 8; `None` for a stub or a check id with no entry."""
    from openflowsheet.messages.catalogue import CATALOGUE
    from openflowsheet.messages.render import RenderContext, render_code

    entry = CATALOGUE.entry(check_id)
    if entry is None or not entry.complete:
        return None
    explanation = render_code(check_id, context=RenderContext(surface="cli"))
    return f"        {explanation['summary']} {explanation['action']}"


def command_solve(arguments: argparse.Namespace) -> int:
    """Solve a registered SYN-001 case, verify it, and write a replay bundle."""
    from openflowsheet.application.revision_replay import registered_case, registered_flowsheet
    from openflowsheet.application.run_session import run_session

    case = registered_case(arguments.case)
    if case is None:
        print(f"no registered case {arguments.case!r}", file=sys.stderr)
        return 2

    directory = Path(arguments.out)
    manifest = run_session(registered_flowsheet(case), directory, run_id=arguments.case)

    print(f"case              {arguments.case}")
    print(f"outcome           {manifest.outcome}")
    print(f"verification      {manifest.verification_status}")
    print(f"structural sha256 {manifest.structural_sha256}")
    print(f"bundle            {directory}")
    if "failure-bundle.json" in manifest.artifacts:  # MSG §3.7
        print()
        print(_bundle_failure_text(directory))
    status = manifest.verification_status
    if status is not None and status != "VERIFIED":
        print(f"note              {_status_summary(status)}")
    return 0 if manifest.verification_status == "VERIFIED" else 1


def command_optimize(arguments: argparse.Namespace) -> int:
    """OPT design §4.12: `optimize_revision` on a revision file, no project — the library entry
    the `optimize` job calls, under the policies a `revision_eo` solve uses by default
    (`resolve_policy(DEFAULT_POLICY_ID, "revision_eo")`, `CheckPolicy()`). The record is written
    to `--out`. A request with problems is refused as `api` refuses one (`invalid_request`, the
    pointer under `/request`); without an audited NLP solver the report is `UNSUPPORTED`
    (`NLP_SOLVER_UNAVAILABLE`), and Pyomo and cyipopt are never imported. Exit 0 iff the report
    is `KKT_POINT_VERIFIED`, as `solve` exits 0 iff its run is `VERIFIED`.
    """
    from openflowsheet.application.errors import api_error
    from openflowsheet.application.revision_routes import REVISION_ROUTES
    from openflowsheet.orchestrator.policies import DEFAULT_POLICY_ID, resolve_policy
    from openflowsheet.studies.nlp.request import request_problems
    from openflowsheet.studies.nlp.revision import optimize_revision
    from openflowsheet.studies.nlp.revision_host import ROUTE
    from openflowsheet.verify.verdict import CheckPolicy

    document = _load(Path(arguments.revision))
    request = _load(Path(arguments.request))
    problems = request_problems(request)
    if problems:
        # Printed as every refusal is (MSG §3.7, `_print_refusal`): the document on stdout with
        # `detail.explanation`, the layered text on stderr.
        pointer, message = problems[0]
        text = f"request_invalid({pointer}): {message}"
        refused = api_error("invalid_request", text, pointer=f"/request{pointer}")
        return _print_refusal(refused.error)
    policy = resolve_policy(DEFAULT_POLICY_ID, ROUTE)
    assert policy is not None, ROUTE
    outcome = optimize_revision(
        document,
        request,
        directory=Path(arguments.out),
        routes=REVISION_ROUTES,
        solve_policy=policy,
        check_policy=CheckPolicy(),
    )
    report = outcome.report
    if arguments.json:
        print(json.dumps(report.as_document(), indent=1, sort_keys=True))
    else:
        print(f"status    {report.status}")
        for reason in report.reason_codes:
            print(f"  reason  {reason}")
        for start in report.starts:
            print(f"  start   {start['start']}: {start['classification']}")
        if report.candidate is not None:
            print(f"objective {report.candidate['objective']}")
            for name, value in sorted(report.candidate["decisions"].items()):
                print(f"  decision {name} = {value}")
        print(f"record    {outcome.record_dir}")
    return 0 if report.status == "KKT_POINT_VERIFIED" else 1


def _bundle_failure_text(directory: Path) -> str:
    """MSG §3.7: the layered text (surface `cli`) of the failure bundle `directory` holds;
    `Details:` names the bundle file."""
    from openflowsheet.messages.render import RenderContext, render_failure
    from openflowsheet.messages.text import format_text
    from openflowsheet.run.bundle import ARTIFACT_DIR, read_artifact

    bundle = read_artifact(directory, "failure-bundle.json")
    message = (bundle.get("observations") or {}).get("message")
    message = message if isinstance(message, str) else None
    explanation = render_failure(
        outcome=str(bundle["outcome"]), message=message, context=RenderContext(surface="cli")
    )
    path = directory / ARTIFACT_DIR / "failure-bundle.json"
    return format_text(explanation, f"{message or bundle['outcome']} — {path}")


def _status_summary(status: str) -> str:
    """The catalogue summary of a status code (MSG §3.7's `note` line)."""
    from openflowsheet.messages.render import RenderContext, render_code

    return str(render_code(status, context=RenderContext(surface="cli"))["summary"])


def command_inspect(arguments: argparse.Namespace) -> int:
    """G06: what a run was, what was checked, what was found, what was **not** claimed. The
    certificate's and the failure bundle's sections, each printed when the bundle holds that
    artifact, come from `_print_certificate_section` and `_print_failure_section`."""
    from openflowsheet.run import bundle, bundle_v2
    from openflowsheet.run.bundle import read_artifact
    from openflowsheet.run.manifest_v2 import BUNDLE_FORMAT
    from openflowsheet.run.replay_v2 import bundle_format

    directory = Path(arguments.bundle)
    # ADR 0067 D5 step 2: a v2 bundle is read by the v2 reader (its manifest is a `RunManifest`);
    # any other `bundle_format` is one this build cannot read (review F8 M2).
    value = bundle_format(directory)
    if value is not None and value != BUNDLE_FORMAT:
        print(_bundle_format_unsupported_text(value), file=sys.stderr)
        return 1
    reader = bundle if value is None else bundle_v2
    manifest, _ = reader.read_manifest(directory)
    integrity = reader.verify_bundle(directory)

    print("=== run")
    print(f"  id                {manifest.run_id}")
    print(f"  model             {manifest.model_version}")
    print(f"  outcome           {manifest.outcome}")
    print(f"  verification      {manifest.verification_status}")
    print(f"  structural sha256 {manifest.structural_sha256}")
    print(f"  integrity         {'ok' if integrity.ok else 'FAILED ' + str(integrity)}")

    print("\n=== environment (provenance; recorded, not part of the identity)")
    for key, value in sorted(manifest.environment.as_document().items()):
        print(f"  {key:<22}{value}")

    if "solution-certificate.json" in manifest.artifacts:
        _print_certificate_section(directory)

    if "failure-bundle.json" in manifest.artifacts:
        _print_failure_section(directory)

    if "solve-events.json" not in manifest.artifacts:
        # A v2-compiled bundle records no event trace (LINE07-SL-19b F-3); say so, never fail.
        print("\n=== trace  not recorded (the bundle has no solve-events.json)")
        return 0 if integrity.ok else 1
    events = read_artifact(directory, "solve-events.json")
    print(f"\n=== trace  {len(events)} events")
    for event in events:
        outcome = f" -> {event['outcome']}" if event.get("outcome") else ""
        print(f"  {event['sequence']:>3}  {event['kind']:<16} attempt {event['attempt']}{outcome}")
    return 0 if integrity.ok else 1


def _bundle_format_unsupported_text(value: str) -> str:
    """MSG §3.7: the layered text (surface `cli`) of `bundle_format_unsupported(<value>)`."""
    from openflowsheet.messages.render import RenderContext, render_code
    from openflowsheet.messages.text import format_text
    from openflowsheet.registry.tokens import Coded
    from openflowsheet.run.replay_v2 import coded_reason

    coded = Coded("bundle_format_unsupported", {"value": value})
    explanation = render_code(coded.code, coded.params, context=RenderContext(surface="cli"))
    return format_text(explanation, coded_reason(coded))


def _print_certificate_section(directory: Path) -> None:
    """`inspect`'s certificate section: reads the bundle's `solution-certificate.json` and prints
    its status, check counts, regularity, solution bound, failing checks, what it does not claim
    and its limitations."""
    from openflowsheet.run.bundle import read_artifact

    certificate = read_artifact(directory, "solution-certificate.json")
    checks = certificate["checks"]
    by_result: dict[str, int] = {}
    for check in checks:
        by_result[check["result"]] = by_result.get(check["result"], 0) + 1
    print(f"\n=== certificate  {certificate['verification_status']}")
    print(f"  checks            {len(checks)} ({by_result})")
    print(f"  regularity        {certificate['regularity']['status']}")
    print(f"  solution bound    {certificate['solution_error_bound_scaled']}")
    failing = [check["id"] for check in checks if check["result"] == "fail"]
    if failing:
        print(f"  FAILING           {failing}")
    print("\n=== what this certificate does not claim")
    for statement in certificate["statements"]:
        print(f"  - {statement}")
    if certificate["limitations"]:
        print("\n=== limitations")
        for limitation in certificate["limitations"]:
            print(f"  - {limitation}")


def _print_failure_section(directory: Path) -> None:
    """`inspect`'s failure section: reads the bundle's `failure-bundle.json` and prints its
    outcome, taxonomy, implicated sources, suggested actions and the failure text
    (`_bundle_failure_text`)."""
    from openflowsheet.run.bundle import read_artifact

    bundle = read_artifact(directory, "failure-bundle.json")
    print(f"\n=== failure  {bundle['outcome']}")
    print(f"  taxonomy          {bundle['taxonomy']}")
    print(f"  implicated        {bundle['implicated_sources']}")
    for action in bundle["suggested_actions"]:
        print(f"  suggested         {action['action']} (requires permission)")
    print(textwrap.indent(_bundle_failure_text(directory), "  "))  # MSG §3.7


def command_replay(arguments: argparse.Namespace) -> int:
    """ADR 0007 D4: the mode is decided from the environment before anything runs.

    `--rerun` is the application's `reproduce_bundle` (T08 review 2, Ruling 11, reversing T07
    D-Q6 for the CLI): a bundle with `revision.json` reruns its recorded route, a K05 bundle
    reruns only when its `run_id` is a registered case, and anything else is not rerun —
    `NOT_RUN`, with the reason (`rerun_unsupported(no_revision_document)` for an unknown run id).
    There is no fallback to SYN-001-nominal: a verdict about another problem's rerun is a wrong
    result. An optimisation record (OPT design §4.9: its `optimization-manifest.json` names the
    format) is `replay_optimization`'s, with or without `--rerun`. Exit 0 iff the verdict is
    `MATCH`, or `NOT_RUN` when `--rerun` was not given.
    """
    from openflowsheet.application.revision_routes import REVISION_ROUTES
    from openflowsheet.run.replay import replay
    from openflowsheet.studies.nlp.replay import is_optimization_record, replay_optimization

    directory = Path(arguments.bundle)
    if is_optimization_record(directory):
        import tempfile

        with tempfile.TemporaryDirectory() as scratch:
            report = replay_optimization(
                directory,
                routes=REVISION_ROUTES,
                rerun=arguments.rerun,
                rerun_directory=Path(scratch) / "rerun",
            )
    elif arguments.rerun:
        import tempfile

        from openflowsheet.application.revision_replay import reproduce_bundle

        with tempfile.TemporaryDirectory() as scratch:
            report = reproduce_bundle(
                directory, rerun=True, rerun_directory=Path(scratch) / "rerun", run_id="replay"
            ).report
    else:
        report = replay(directory, None)
    if arguments.json:
        print(json.dumps(report.as_document(), indent=1, sort_keys=True))
    else:
        print(f"mode      {report.mode}")
        print(f"verdict   {report.verdict}")
        print(f"integrity {'ok' if report.integrity.ok else report.integrity.as_document()}")
        print(f"bitwise   {report.bitwise_floats}")
        for reason in report.reasons:
            print(f"  reason  {reason}")
        for difference in report.differences[:20]:
            print(f"  differs {difference}")
    return (
        0
        if report.verdict == "MATCH" or (report.verdict == "NOT_RUN" and not arguments.rerun)
        else 1
    )


def command_project_init(arguments: argparse.Namespace) -> int:
    """T07 §10.3: a new project directory — store, empty policy, owner and job folders. With
    `--exist-ok` (MSG §3.8) a directory that holds a project is opened and reported as on
    creation. A coded refusal prints its layered text (surface `cli`) on stderr."""
    from openflowsheet.application.local import LocalApplication
    from openflowsheet.application.store_records import StoreError

    try:
        application = LocalApplication.create(
            arguments.directory, project_id=arguments.project_id, exist_ok=arguments.exist_ok
        )
    except StoreError as error:
        print(error.text("cli"), file=sys.stderr)
        return 2
    with application:
        print(f"project   {application.project_id}")
        print(f"directory {arguments.directory}")
    return 0


def command_project_grant(arguments: argparse.Namespace) -> int:
    """T07 §10.3: add a grant; print its token once — only the token's SHA-256 is stored.

    The token alone goes to standard output, so `grant ... > token.txt` writes the file
    `serve-mcp --token-file` reads; the capability, principal and rights go to standard error
    (R-1064)."""
    from openflowsheet.application.authz import grant
    from openflowsheet.application.policy_types import Limits
    from openflowsheet.application.store_records import StoreError

    try:
        capability, token = grant(
            Path(arguments.project),
            principal_id=arguments.principal,
            rights=[right.strip() for right in arguments.rights.split(",") if right.strip()],
            limits=Limits(
                default_wall_time_s=arguments.default_wall_time_s,
                max_wall_time_s=arguments.max_wall_time_s,
                max_active_jobs=arguments.max_active_jobs,
            ),
            expires_at=arguments.expires_at,
            note=arguments.note,
            capability_id=arguments.capability_id,
        )
    except (ValueError, StoreError) as error:
        print(_human_text(error), file=sys.stderr)
        return 2
    print(f"capability {capability.capability_id}", file=sys.stderr)
    print(f"principal  {capability.principal_id}", file=sys.stderr)
    print(f"rights     {','.join(capability.rights)}", file=sys.stderr)
    print(
        "(the token, on standard output, is shown once; the project stores only its SHA-256)",
        file=sys.stderr,
    )
    print(token)
    return 0


def command_project_revoke(arguments: argparse.Namespace) -> int:
    """T07 §10.3: remove a grant; servers see it on their next call."""
    from openflowsheet.application.authz import revoke
    from openflowsheet.application.store_records import StoreError

    try:
        capability = revoke(Path(arguments.project), arguments.capability)
    except (ValueError, StoreError) as error:
        print(_human_text(error), file=sys.stderr)
        return 2
    print(f"revoked    {capability.capability_id} (principal {capability.principal_id})")
    return 0


def command_project_ambient(arguments: argparse.Namespace) -> int:
    """ADR 0075 D6.2: declare the project's ambient pressure (`--pressure VALUE --unit UNIT`,
    converted to Pa by ADR 0016's arithmetic) or clear it (`--clear`); audited as
    `project_ambient`. Gauge display units read it; no run does."""
    from openflowsheet.application.authz import ambient_pressure_pa, set_ambient_pressure
    from openflowsheet.application.store_records import StoreError

    if arguments.clear == (arguments.pressure is not None or arguments.unit is not None) or (
        not arguments.clear and (arguments.pressure is None or arguments.unit is None)
    ):
        print("give --pressure VALUE --unit UNIT, or --clear", file=sys.stderr)
        return 2
    try:
        pressure = (
            None
            if arguments.clear
            else ambient_pressure_pa(_cli_float(arguments.pressure), arguments.unit)
        )
        declared = set_ambient_pressure(Path(arguments.project), pressure)
    except (ValueError, StoreError) as error:
        print(_human_text(error), file=sys.stderr)
        return 2
    print("ambient pressure cleared" if declared is None else f"ambient pressure {declared!r} Pa")
    return 0


def command_project_administration(arguments: argparse.Namespace) -> int:
    """ADR 0078 D5.1: switch in-band policy administration on or off for the project; audited
    as `project_administration`. Only the operator sets it; no operation does."""
    from openflowsheet.application.authz import set_administration
    from openflowsheet.application.store_records import StoreError

    try:
        state = set_administration(Path(arguments.project), arguments.state == "on")
    except (ValueError, StoreError) as error:
        print(_human_text(error), file=sys.stderr)
        return 2
    print(f"in-band administration {'on' if state else 'off'}")
    return 0


def _cli_float(text: str) -> float:
    """A command-line number as Python reads it (`nan` and `inf` included: the caller refuses
    them by name, as an out-of-range value, rather than as a malformed one)."""
    from openflowsheet.application.authz import ambient_pressure_invalid

    try:
        return float(text)
    except ValueError:
        raise ambient_pressure_invalid("value", text, "") from None


def _print_document(document: Any) -> None:
    from openflowsheet.canonical import canonical_json

    sys.stdout.write(canonical_json(document).decode("utf-8") + "\n")


def _human_text(error: Exception) -> str:
    """An error as the command line shows it: a coded `StoreError`'s layered text on the
    `cli` surface (MSG §3.7), anything else as `str()`."""
    from openflowsheet.application.store_records import StoreError

    return error.text("cli") if isinstance(error, StoreError) else str(error)


def _print_refusal(error: ApiError, *, document: bool = True) -> int:
    """MSG §3.7: a refusal's projected document on stdout (unless `document` is false), its
    layered text (surface `cli`) on stderr; the exit code is the code's (§5.8)."""
    from openflowsheet.application.operations import project_error
    from openflowsheet.messages.text import format_text

    projected = project_error(error)
    if document:
        _print_document(projected.as_document())
    explanation = projected.render_explanation("cli")
    print(format_text(explanation, f"{projected.code}: {projected.message}"), file=sys.stderr)
    return API_EXIT_CODES[projected.code]


def _print_internal_error() -> None:
    """MSG §3.7: an exception no command handled — `internal_error`'s layered text (kind
    `bug`) on stderr; the caller prints the traceback after it."""
    from openflowsheet.messages.render import RenderContext, render_code
    from openflowsheet.messages.text import format_text

    _, raised, _ = sys.exc_info()
    details = f"{type(raised).__name__}: {raised}" if raised is not None else None
    explanation = render_code("internal_error", context=RenderContext(surface="cli"))
    print(format_text(explanation, details), file=sys.stderr)


def _request_text(arguments: argparse.Namespace) -> str:
    if arguments.json is not None:
        return str(arguments.json)
    if arguments.json_file == "-":
        return sys.stdin.read()
    return Path(arguments.json_file).read_text(encoding="utf-8")


def command_api(arguments: argparse.Namespace) -> int:
    """§11.5: one operation of `OPERATIONS` through `dispatch`, as `LOCAL_OWNER`."""
    from openflowsheet.application.authz import PolicyRefusedError
    from openflowsheet.application.errors import ApplicationError
    from openflowsheet.application.local import LocalApplication
    from openflowsheet.application.operations import OPERATIONS, dispatch
    from openflowsheet.application.store_records import StoreError
    from openflowsheet.messages.text import format_text

    name = arguments.operation
    operation = OPERATIONS.get(name)
    if (
        arguments.raw_out is not None
        and operation is not None
        and operation.response_schema is not None
    ):
        print(f"--raw-out is for an operation whose response is bytes, not {name}", file=sys.stderr)
        return 2
    try:
        text = _request_text(arguments)
    except (OSError, UnicodeDecodeError) as error:
        print(f"cannot read the request: {error}", file=sys.stderr)
        return 1
    try:
        application = LocalApplication.open(arguments.project)
    except (StoreError, PolicyRefusedError) as error:
        print(_human_text(error), file=sys.stderr)
        return 1
    with application:
        try:
            response = dispatch(application, name, _request(application, name, text))
        except ApplicationError as refused:
            return _print_refusal(refused.error)
    if isinstance(response, bytes):
        if arguments.raw_out is None:
            sys.stdout.buffer.write(response)
        else:
            Path(arguments.raw_out).write_bytes(response)
        return 0
    _print_document(response)
    for failure in _failures(response):  # MSG §3.7: a run's failure, as text on stderr
        details = f"{failure['message'] or failure['outcome']} — {failure['failure_bundle']}"
        print(format_text(failure["explanation"], details), file=sys.stderr)
    return 0


def _failures(document: Any) -> list[Mapping[str, Any]]:
    """Every non-null `RunResult.failure` in a response document, at any nesting, in document
    order."""
    found: list[Mapping[str, Any]] = []
    if isinstance(document, Mapping):
        for key, value in document.items():
            if key == "failure" and isinstance(value, Mapping) and "failure_bundle" in value:
                found.append(value)
            else:
                found.extend(_failures(value))
    elif isinstance(document, list):
        for item in document:
            found.extend(_failures(item))
    return found


def _request(application: LocalApplication, name: str, text: str) -> Any:
    """The request document `text` holds, parsed as `canonical.load_document` parses (duplicate
    keys refused). An operation the CLI does not carry is refused as `dispatch` refuses an
    unknown one; a request that does not parse is refused `invalid_request` at the root. Both
    are audited (§10.7). A non-canonical *value* is `dispatch`'s to refuse (§12.5)."""
    import yaml

    from openflowsheet.application.errors import ApiError, ApplicationError
    from openflowsheet.application.operations import OPERATIONS, dispatch, project_error
    from openflowsheet.canonical import load_document

    operation = OPERATIONS.get(name)
    if operation is None:
        dispatch(application, name, {})  # refuses an unknown operation, audited, whatever the body
    assert operation is not None
    if "cli" not in operation.transports:
        application.audit_refusal(name, "invalid_request")
        carried = sorted(row.name for row in OPERATIONS.values() if "cli" in row.transports)
        raise ApplicationError(
            project_error(
                ApiError(
                    code="invalid_request",
                    message="no such operation on the command line",
                    retryable=False,
                    detail={"operation": name, "operations": carried},
                )
            )
        )
    try:
        return load_document(text, source="the request")
    except (ValueError, yaml.YAMLError) as error:
        print(f"the request does not parse: {error}", file=sys.stderr)
        application.audit_refusal(name, "invalid_request")
        raise ApplicationError(
            project_error(
                ApiError(
                    code="invalid_request",
                    message="the request is not one JSON document, or it repeats a key",
                    retryable=False,
                    detail={"pointer": ""},
                )
            )
        ) from None


def _loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def command_serve_http(arguments: argparse.Namespace) -> int:
    """§11.2: `serve-http --project DIR [--host 127.0.0.1] [--port 8765] [--allow-remote]
    [--ui]`, served by `serving.serve_http`: the REST routes and MCP at `/mcp` (ADR 0078 D1).
    `--ui` (M06, ADR 0030 D3) also serves the diagnostic web shell at `/ui/` (`bindings.web`);
    without it `bindings.web` is not even imported."""
    if not _loopback(arguments.host) and not arguments.allow_remote:
        print(
            f"--host {arguments.host} is not loopback: pass --allow-remote (there is no TLS in "
            "v0.1)",
            file=sys.stderr,
        )
        return 2
    from openflowsheet.application.authz import PolicyRefusedError
    from openflowsheet.application.local import LocalApplication
    from openflowsheet.application.serving import serve_http
    from openflowsheet.application.store_records import StoreError

    try:
        from openflowsheet.application.bindings import http, mcp_http  # noqa: F401
    except ImportError:
        print(
            "serve-http: refused to start: the HTTP server needs the `server` extra: "
            "pip install 'openflowsheet[server]'",
            file=sys.stderr,
        )
        return 1
    if arguments.ui:
        from openflowsheet.application.bindings import web

        try:
            web.static_directory()
        except web.WebShellMissingError as error:
            print(f"serve-http: refused to start: {_human_text(error)}", file=sys.stderr)
            return 1
    try:
        application = LocalApplication.open(arguments.project, executor="process")
    except (StoreError, PolicyRefusedError) as error:
        print(f"serve-http: refused to start: {_human_text(error)}", file=sys.stderr)
        return 1
    with application:
        serve_http(
            application,
            host=arguments.host,
            port=arguments.port,
            allow_remote=arguments.allow_remote,
            ui=arguments.ui,
        )
    return 0


def command_serve_mcp(arguments: argparse.Namespace) -> int:
    """§10.2: `serve-mcp --project DIR --token-file FILE` (or `OPENFLOWSHEET_TOKEN_FILE`);
    there is no anonymous server."""
    if arguments.token_file is None and not os.environ.get(TOKEN_FILE_VARIABLE):
        print(
            f"serve-mcp needs --token-file or {TOKEN_FILE_VARIABLE}; there is no anonymous server",
            file=sys.stderr,
        )
        return 2
    from openflowsheet.application.serving import serve_mcp

    return serve_mcp(arguments.project, arguments.token_file)


def command_explain(arguments: argparse.Namespace) -> int:
    """MSG §3.5, §3.7: a message code's catalogue entry, with no project — the same
    `entry_document` the `explain` operation returns. The entry's text on stdout (the
    `message_entry` document with `--json`), exit 0; an unknown code is `not_found` with
    `{code, suggestions}`: its layered text on stderr (with `--json`, the projected `ApiError`
    document on stdout too), exit 6."""
    from openflowsheet.application.errors import api_error
    from openflowsheet.messages.render import entry_document, suggestions
    from openflowsheet.messages.text import format_entry

    code = arguments.code
    document = entry_document(code)
    if document is None:
        refused = api_error(
            "not_found", "no such message code", code=code, suggestions=suggestions(code)
        ).error
        return _print_refusal(refused, document=arguments.json)
    if arguments.json:
        _print_document(document)
    else:
        print(format_entry(document))
    return 0


def _registry_operation(name: str, request: Mapping[str, Any]) -> int:
    """ADR 0060 D11's CLI conveniences: `name` (`list_capabilities`, `check_admission`) with
    `request`, through `dispatch` on a throw-away in-memory application, so the document is the
    operation's on every transport. Neither operation reads the project, so none is named. The
    response as canonical JSON on stdout, exit 0; a refusal as `api` prints it."""
    from openflowsheet.application.errors import ApplicationError
    from openflowsheet.application.local import LocalApplication
    from openflowsheet.application.operations import dispatch

    with LocalApplication.in_memory() as application:
        try:
            response = dispatch(application, name, dict(request))
        except ApplicationError as refused:
            return _print_refusal(refused.error)
    _print_document(response)
    return 0


def command_capabilities(arguments: argparse.Namespace) -> int:
    """ADR 0060 D11: `list_capabilities` — a page of the extension registry's descriptors."""
    request: dict[str, Any] = {"limit": arguments.limit}
    if arguments.kind:
        request["kind"] = list(arguments.kind)
    for member, value in (("id_prefix", arguments.prefix), ("cursor", arguments.cursor)):
        if value is not None:
            request[member] = value
    return _registry_operation("list_capabilities", request)


def command_admission(arguments: argparse.Namespace) -> int:
    """ADR 0060 D11: `check_admission` — the pair form from `--unit` and `--method`, or the
    draft form from `--revision FILE`."""
    import yaml

    if arguments.revision is not None:
        if arguments.unit is not None or arguments.method is not None:
            print("give --revision or --unit and --method, not both", file=sys.stderr)
            return 1
        try:
            revision = _load(Path(arguments.revision))
        except (OSError, ValueError, yaml.YAMLError) as error:
            print(f"cannot read the revision: {error}", file=sys.stderr)
            return 1
        return _registry_operation("check_admission", {"revision": revision})
    if arguments.unit is None or arguments.method is None:
        print("give --unit and --method, or --revision FILE", file=sys.stderr)
        return 1
    pair = {"unit": arguments.unit, "method": arguments.method}
    for member in ("definition", "unit_version", "method_version"):
        value = getattr(arguments, member)
        if value is not None:
            pair[member] = value
    return _registry_operation("check_admission", {"pair": pair})


def _project_operation(project: str, name: str, request: Any) -> int:
    """ADR 0061 D13's CLI conveniences (`records ...`): `name` with `request` through `dispatch`
    on the project opened as `LOCAL_OWNER`, as `api` sends it, so the document is the
    operation's on every transport. The response as canonical JSON on stdout, exit 0; a refusal
    as `api` prints it; exit 1 when the project cannot be opened."""
    from openflowsheet.application.authz import PolicyRefusedError
    from openflowsheet.application.errors import ApplicationError
    from openflowsheet.application.local import LocalApplication
    from openflowsheet.application.operations import dispatch
    from openflowsheet.application.store_records import StoreError

    try:
        application = LocalApplication.open(project)
    except (StoreError, PolicyRefusedError) as error:
        print(_human_text(error), file=sys.stderr)
        return 1
    with application:
        try:
            response = dispatch(application, name, request)
        except ApplicationError as refused:
            return _print_refusal(refused.error)
    _print_document(response)
    return 0


def _present(arguments: argparse.Namespace, *members: str) -> dict[str, Any]:
    """The named arguments that were given, under the same names."""
    return {
        name: getattr(arguments, name) for name in members if getattr(arguments, name) is not None
    }


def _search_request(arguments: argparse.Namespace) -> dict[str, Any]:
    return {
        "limit": arguments.limit,
        **_present(arguments, "key", "scheme", "record_type", "cursor"),
    }


def _register_request(arguments: argparse.Namespace) -> dict[str, Any]:
    """`{record}` from `--record FILE`, or `{file, defaults?}` from `--file FILE --format F`
    (`local_path`: the file's resolved path, F3 decision WO5b-3)."""
    if arguments.record is not None:
        return {"record": _load(Path(arguments.record))}
    path = Path(arguments.file)
    content = path.read_text(encoding="utf-8")
    request: dict[str, Any] = {
        "file": {"format": arguments.format, "content": content, "local_path": str(path.resolve())}
    }
    if arguments.defaults is not None:
        request["defaults"] = _load(Path(arguments.defaults))
    return request


def _validate_request(arguments: argparse.Namespace) -> Any:
    """`{record}` from `--record FILE`, or the whole request document `--request FILE` holds."""
    if arguments.record is not None:
        return {"record": _load(Path(arguments.record))}
    return _load(Path(arguments.request))


def _rights_request(arguments: argparse.Namespace) -> dict[str, Any]:
    return {
        "source_id": arguments.source,
        "record_sha256": arguments.record_sha256,
        "scope": arguments.scope,
        "assessment": arguments.assessment,
        "basis": arguments.basis,
        **_present(arguments, "conditions"),
    }


#: `records <action>`: its operation and the request it sends (ADR 0061 D13).
RECORDS_ACTIONS: Final[Mapping[str, tuple[str, Callable[[argparse.Namespace], Any]]]] = {
    "search": ("search_records", _search_request),
    "get": ("get_record", lambda arguments: {"record_sha256": arguments.record_sha256}),
    "register": ("register_record", _register_request),
    "fit": ("fit_record", lambda arguments: _load(Path(arguments.request))),
    "validate": ("validate_record", _validate_request),
    "rights": ("assess_rights", _rights_request),
}


def command_records(arguments: argparse.Namespace) -> int:
    """ADR 0061 D13: the protocol `Records` on a project — `search`, `get`, `register`, `fit`,
    `validate`, `rights` (`search_records`, `get_record`, `register_record`, `fit_record`,
    `validate_record`, `assess_rights`)."""
    import yaml

    name, build = RECORDS_ACTIONS[arguments.records_command]
    try:
        request = build(arguments)
    except (OSError, UnicodeDecodeError, ValueError, yaml.YAMLError) as error:
        print(f"cannot read the input: {error}", file=sys.stderr)
        return 1
    return _project_operation(arguments.project, name, request)


def _add_records_parser(commands: Any) -> None:
    """`records search|get|register|fit|validate|rights` (ADR 0061 D13, X11)."""
    records_command = commands.add_parser(
        "records",
        help="search, read, register, validate and assess component data records",
        description=(
            "The Records operations of ADR 0061 D13 on a project, as the local owner: each "
            "prints the operation's response as canonical JSON (exit 0), or its ApiError as "
            "`api` does (exit 2-16); 1 means no call was made."
        ),
    )
    actions = records_command.add_subparsers(dest="records_command", required=True)
    search = actions.add_parser("search", help="search_records: records a key matches")
    search.add_argument("--key", default=None, help="an identifier, name, formula or SHA")
    search.add_argument("--scheme", default=None, help="match the key in this scheme only")
    search.add_argument("--type", dest="record_type", default=None, help="a record type")
    search.add_argument("--cursor", default=None, help="a page's next_cursor")
    search.add_argument("--limit", type=int, default=50, help="1 to 200")
    get = actions.add_parser("get", help="get_record: one record, its registrations and rights")
    get.add_argument("record_sha256", help="the record's SHA-256")
    register = actions.add_parser("register", help="register_record: store records")
    registered = register.add_mutually_exclusive_group(required=True)
    registered.add_argument("--record", default=None, help="a record document (JSON or YAML)")
    registered.add_argument("--file", default=None, help="a user data file (with --format)")
    register.add_argument("--format", default=None, help="the user file's format")
    register.add_argument("--defaults", default=None, help="a v1 file's defaults (JSON or YAML)")
    fit = actions.add_parser(
        "fit", help="fit_record: fit a correlation to a table, store the record"
    )
    fit.add_argument("--request", required=True, help="the whole fit_record request (JSON or YAML)")
    validate_records = actions.add_parser("validate", help="validate_record: check records")
    checked = validate_records.add_mutually_exclusive_group(required=True)
    checked.add_argument("--record", default=None, help="a record document (JSON or YAML)")
    checked.add_argument("--request", default=None, help="a whole validate_record request")
    rights = actions.add_parser("rights", help="assess_rights: append a rights row (policy)")
    rights.add_argument("--source", required=True, help="a source id of the record")
    rights.add_argument("--record", dest="record_sha256", required=True, help="the record SHA")
    rights.add_argument("--scope", choices=("record", "source"), default="record")
    rights.add_argument("--assessment", choices=("permitted", "unknown", "refused"), required=True)
    rights.add_argument("--basis", required=True, help="why (a licence, a contract, ...)")
    rights.add_argument("--conditions", default=None, help="conditions of use, if any")
    for action in (search, get, register, fit, validate_records, rights):
        action.add_argument("--project", required=True, help="the project directory")
    records_command.set_defaults(handler=command_records)


#: ST §6.3: the printed forms of `streams`.
STREAM_FORMATS: Final[tuple[str, ...]] = ("text", "json", "csv")


def command_streams(arguments: argparse.Namespace) -> int:
    """ST §6.3: a run's stream table as text, JSON or CSV — of a project's job
    (`--project DIR --job JOB_ID`) or of a bundle directory. Exit 0 with the table on stdout (or
    in `--output`); a refusal exits with its `ApiError` code's number (§11.5); 1 when the project
    cannot be opened; 2 for a usage error. `--display-units TEXT` (ADR 0075 D7.6) prints it in a
    display preference's units, resolved against the project's ambient pressure (a bundle
    directory has none). A job's pages are fetched with `cli_streams.stream_table_request`'s
    requests; the table is printed by `cli_streams.write_stream_table`."""
    from openflowsheet.application import cli_streams, stream_table, stream_table_format
    from openflowsheet.application.authz import PolicyRefusedError
    from openflowsheet.application.errors import ApplicationError
    from openflowsheet.application.local import LocalApplication
    from openflowsheet.application.operations import dispatch
    from openflowsheet.application.store_records import StoreError
    from openflowsheet.units.display import DisplayUnits

    as_json = arguments.format == "json"
    by_job = arguments.project is not None or arguments.job is not None
    if by_job == (arguments.bundle is not None) or (
        by_job and None in (arguments.project, arguments.job)
    ):
        print(
            "streams: give either --project DIR --job JOB_ID or a bundle directory", file=sys.stderr
        )
        return 2
    if by_job:
        try:
            application = LocalApplication.open(arguments.project)
        except (StoreError, PolicyRefusedError) as error:
            print(_human_text(error), file=sys.stderr)
            return 1
        with application:

            def fetch(pointer: str, depth: int, cursor: str | None, limit: int) -> Any:
                request = cli_streams.stream_table_request(arguments, pointer, depth, cursor, limit)
                return dispatch(application, "get_stream_table", request)

            try:
                document = stream_table_format.assemble(fetch)
            except ApplicationError as refused:
                return _print_refusal(refused.error, document=as_json)
    else:
        try:
            document = stream_table.from_bundle(arguments.bundle, transport=arguments.transport)
        except stream_table.StreamTableError as error:
            mapped = cli_streams.stream_table_refusal(error.code, error.message, error.detail)
            return _print_refusal(mapped, document=as_json)
        if arguments.display_units is not None:
            units = cli_streams.bundle_display_units(arguments.display_units)
            if not isinstance(units, DisplayUnits):
                return _print_refusal(units, document=as_json)
            document = stream_table.displayed(document, units)
    cli_streams.write_stream_table(document, arguments)
    return 0


def command_trajectory(arguments: argparse.Namespace) -> int:
    """ADR 0066 Amendment 5: named quantities of a run in time against time, as text, JSON or CSV,
    or the list of them. Exits as `command_streams` does. A refusal has no pages."""
    from openflowsheet.application import cli_trajectory
    from openflowsheet.application.authz import PolicyRefusedError
    from openflowsheet.application.errors import ApplicationError
    from openflowsheet.application.local import LocalApplication
    from openflowsheet.application.operations import dispatch
    from openflowsheet.application.store_records import StoreError

    try:
        application = LocalApplication.open(arguments.project)
    except (StoreError, PolicyRefusedError) as error:
        print(_human_text(error), file=sys.stderr)
        return 1
    with application:
        try:
            document = cli_trajectory.assembled(
                lambda asked: dispatch(application, "get_trajectory", asked),
                cli_trajectory.request(arguments),
            )
        except ApplicationError as refused:
            return _print_refusal(refused.error, document=arguments.format == "json")
    cli_trajectory.write(document, arguments)
    return 0


def build_parser() -> argparse.ArgumentParser:
    """The `openflowsheet` parser. Its subcommands are added in help order, one group per helper:
    `_add_run_parsers`, `_add_project_parser`, `_add_api_parser`, `_add_no_project_parsers`,
    `_add_records_parser`, `_add_streams_parser`, `_add_trajectory_parser` and
    `_add_serve_parsers`."""
    parser = argparse.ArgumentParser(
        prog="openflowsheet",
        description=(
            "The v0.0 local contract: validate a revision, solve a registered case, inspect "
            "a run, replay a bundle. Every command is a thin wrapper over the same "
            "application layer a Python caller uses (blueprint D15)."
        ),
    )
    commands = parser.add_subparsers(dest="command", required=True)

    _add_run_parsers(commands)
    _add_project_parser(commands)
    _add_api_parser(commands)
    _add_no_project_parsers(commands)
    _add_records_parser(commands)
    _add_streams_parser(commands)
    _add_trajectory_parser(commands)
    _add_serve_parsers(commands)
    return parser


def _add_run_parsers(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """`validate`, `optimize`, `solve`, `inspect` and `replay`: the commands on a revision file, a
    registered case or a bundle directory."""
    validate_command = commands.add_parser("validate", help="validate a revision for a task")
    validate_command.add_argument("revision", help="a ProcessRevision YAML or JSON file")
    validate_command.add_argument(
        "--task",
        choices=("simulation", "optimization", "transient", "synthesis", "batch", "analysis"),
        default="simulation",
    )
    validate_command.add_argument(
        "--request", default=None, help="the optimization request (with --task optimization)"
    )
    validate_command.add_argument("--json", action="store_true")
    validate_command.set_defaults(handler=command_validate)

    optimize_command = commands.add_parser(
        "optimize", help="optimise a revision by a request and write the record"
    )
    optimize_command.add_argument("revision", help="a ProcessRevision YAML or JSON file")
    optimize_command.add_argument("--request", required=True, help="the optimization request")
    optimize_command.add_argument("--out", required=True, help="where to write the record")
    optimize_command.add_argument("--json", action="store_true")
    optimize_command.set_defaults(handler=command_optimize)

    solve_command = commands.add_parser("solve", help="solve a registered SYN-001 case")
    solve_command.add_argument("case", help="a registered case id, e.g. SYN-001-nominal")
    solve_command.add_argument("--out", required=True, help="where to write the replay bundle")
    solve_command.set_defaults(handler=command_solve)

    inspect_command = commands.add_parser("inspect", help="inspect a replay bundle")
    inspect_command.add_argument("bundle")
    inspect_command.set_defaults(handler=command_inspect)

    replay_command = commands.add_parser("replay", help="replay a bundle and report")
    replay_command.add_argument("bundle")
    replay_command.add_argument(
        "--rerun", action="store_true", help="solve again and compare, rather than inspect"
    )
    replay_command.add_argument("--json", action="store_true")
    replay_command.set_defaults(handler=command_replay)


def _add_project_parser(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """`project init|grant|revoke|ambient|administration`: a project directory, its capability
    grants, its ambient pressure and its switch for in-band administration."""
    project_command = commands.add_parser(
        "project",
        help="create a project and administer its capability grants and ambient pressure",
    )
    project_commands = project_command.add_subparsers(dest="project_command", required=True)
    init_command = project_commands.add_parser("init", help="create a project directory")
    init_command.add_argument("directory")
    init_command.add_argument("--project-id", default=None)
    init_command.add_argument(
        "--exist-ok",
        action="store_true",
        help="open the project the directory already holds instead of refusing it",
    )
    init_command.set_defaults(handler=command_project_init)

    grant_command = project_commands.add_parser(
        "grant", help="grant rights to a principal and print its token once, alone on stdout"
    )
    grant_command.add_argument("--project", required=True, help="the project directory")
    grant_command.add_argument("--principal", required=True)
    grant_command.add_argument(
        "--rights", default="read,draft,execute", help="comma-separated, of the six rights"
    )
    grant_command.add_argument("--default-wall-time-s", type=float, default=300.0)
    grant_command.add_argument("--max-wall-time-s", type=float, default=1800.0)
    grant_command.add_argument("--max-active-jobs", type=int, default=4)
    grant_command.add_argument("--expires-at", default=None, help="YYYY-MM-DDTHH:MM:SS.ffffffZ")
    grant_command.add_argument("--note", default="", help="a label; never read for authority")
    grant_command.add_argument("--capability-id", default=None)
    grant_command.set_defaults(handler=command_project_grant)

    revoke_command = project_commands.add_parser("revoke", help="remove a grant")
    revoke_command.add_argument("--project", required=True, help="the project directory")
    revoke_command.add_argument("--capability", required=True)
    revoke_command.set_defaults(handler=command_project_revoke)

    ambient_command = project_commands.add_parser(
        "ambient",
        help="declare or clear the project's ambient pressure (read by gauge display units only)",
    )
    ambient_command.add_argument("--project", required=True, help="the project directory")
    ambient_command.add_argument(
        "--pressure", default=None, help="the absolute ambient pressure, in --unit"
    )
    ambient_command.add_argument(
        "--unit", default=None, help="Pa, kPa, MPa, bar, atm or psi (absolute; never gauge)"
    )
    ambient_command.add_argument(
        "--clear", action="store_true", help="remove the declared ambient pressure"
    )
    ambient_command.set_defaults(handler=command_project_ambient)

    administration_command = project_commands.add_parser(
        "administration",
        help="switch in-band policy administration (the Administration operations) on or off",
    )
    administration_command.add_argument("state", choices=("on", "off"))
    administration_command.add_argument("--project", required=True, help="the project directory")
    administration_command.set_defaults(handler=command_project_administration)


def _add_api_parser(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """`api`: one contract operation as the local owner."""
    api_command = commands.add_parser(
        "api",
        help="run one contract operation as the local owner and print its response",
        description=(
            "Send one request document through the operations table, as the in-process "
            "local owner, and print the response as canonical JSON. Exit 0 is a domain "
            f"result; 2-16 is an ApiError, in the order {', '.join(API_EXIT_CODES)}; 1 "
            "means no call was made."
        ),
    )
    api_command.add_argument("operation", help="an operation of the table, e.g. get_project")
    api_command.add_argument("--project", required=True, help="the project directory")
    request_source = api_command.add_mutually_exclusive_group(required=True)
    request_source.add_argument("--json", default=None, help="the request document")
    request_source.add_argument(
        "--json-file", default=None, help="a file holding the request document ('-': stdin)"
    )
    api_command.add_argument(
        "--raw-out", default=None, help="artifact_bytes: write the bytes here, not to stdout"
    )
    api_command.set_defaults(handler=command_api)


def _add_no_project_parsers(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """`explain`, `capabilities` and `admission`: the commands that need no project."""
    explain_command = commands.add_parser(
        "explain",
        help="explain a message code (no project needed)",
        description=(
            "Print a message code's catalogue entry: its title, kind, templates, params, gap "
            "and examples. Exit 0; an unknown code exits 6 (not_found) with close codes."
        ),
    )
    explain_command.add_argument("code", help="a message code, e.g. phase_regime_mismatch")
    explain_command.add_argument(
        "--json", action="store_true", help="print the message_entry document instead"
    )
    explain_command.set_defaults(handler=command_explain)

    capabilities_command = commands.add_parser(
        "capabilities",
        help="list the extension registry's descriptors (no project needed)",
        description=(
            "Print a page of the registered extensions (unit models, property methods, stream "
            "definitions, ...) with what each requires and provides, as the list_capabilities "
            "operation returns it (canonical JSON). Exit 0; a refusal exits with its error "
            "code's number, as `api` does."
        ),
    )
    capabilities_command.add_argument(
        "--kind", action="append", default=None, help="only this kind (repeatable)"
    )
    capabilities_command.add_argument("--prefix", default=None, help="only ids with this prefix")
    capabilities_command.add_argument("--cursor", default=None, help="a page's next_cursor")
    capabilities_command.add_argument("--limit", type=int, default=50, help="1 to 200")
    capabilities_command.set_defaults(handler=command_capabilities)

    admission_command = commands.add_parser(
        "admission",
        help="check whether a unit model is admitted with a property method (no project needed)",
        description=(
            "Print the check_admission operation's report (canonical JSON) for --unit and "
            "--method, on --definition (default: the one stream definition the unit requires), "
            "or for the units of --revision FILE. Exit 0 whatever the verdict (read "
            '"admitted"); a refusal exits with its error code number, as `api` does; 1 '
            "means no call was made."
        ),
    )
    admission_command.add_argument("--unit", default=None, help="a unit model id")
    admission_command.add_argument("--method", default=None, help="a property method id")
    admission_command.add_argument("--definition", default=None, help="a stream definition id")
    admission_command.add_argument("--unit-version", default=None, help="default: the highest")
    admission_command.add_argument("--method-version", default=None, help="default: the highest")
    admission_command.add_argument("--revision", default=None, help="a revision document file")
    admission_command.set_defaults(handler=command_admission)


def _add_trajectory_parser(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """`trajectory`: a run in time's quantities against time (ADR 0066 Amendment 5)."""
    from openflowsheet.application import cli_trajectory

    command = commands.add_parser(
        "trajectory", help="print quantities of a run in time against time"
    )
    cli_trajectory.add_arguments(command)
    command.set_defaults(handler=command_trajectory)


def _add_streams_parser(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """`streams`: a run's stream table and energy summary (ST §6.3)."""
    streams_command = commands.add_parser(
        "streams",
        help="print a run's stream table and energy summary",
        description=(
            "Print the stream table and energy summary of a project's ended job "
            "(--project DIR --job JOB_ID) or of a bundle directory, in SI units, as text, "
            "JSON or CSV. Computed on read from the run's bundle; nothing is stored. Exit 0; "
            "a refusal exits with its error code's number, as `api` does."
        ),
    )
    streams_command.add_argument("bundle", nargs="?", default=None, help="a bundle directory")
    streams_command.add_argument("--project", default=None, help="the project directory")
    streams_command.add_argument("--job", default=None, help="an ended job of the project")
    streams_command.add_argument("--format", choices=STREAM_FORMATS, default="text")
    streams_command.add_argument(
        "--output", default=None, help="write the table to this file and print nothing else"
    )
    streams_command.add_argument(
        "--display-units",
        default=None,
        help=(
            'also show each number in these units, for example "eng" or "eng,pressure=barg" '
            "(ADR 0075); the SI values stay"
        ),
    )
    streams_command.add_argument(
        "--transport",
        action="store_true",
        help="also show each phase's viscosity, thermal conductivity and diffusivities (X17)",
    )
    streams_command.set_defaults(handler=command_streams)


def _add_serve_parsers(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """`serve-http` and `serve-mcp`: the project served over HTTP or MCP stdio."""
    http_command = commands.add_parser(
        "serve-http", help="serve the project over HTTP: the REST routes and MCP at /mcp (§11.2)"
    )
    http_command.add_argument("--project", required=True, help="the project directory")
    http_command.add_argument("--host", default="127.0.0.1")
    http_command.add_argument("--port", type=int, default=8765)
    http_command.add_argument(
        "--allow-remote", action="store_true", help="needed for a non-loopback --host"
    )
    http_command.add_argument(
        "--ui",
        action="store_true",
        help="also serve the diagnostic web shell at /ui/ — static files only; every data "
        "request needs a bearer token",
    )
    http_command.set_defaults(handler=command_serve_http)

    mcp_command = commands.add_parser("serve-mcp", help="serve the project over MCP stdio (§10.2)")
    mcp_command.add_argument("--project", required=True, help="the project directory")
    mcp_command.add_argument(
        "--token-file", default=None, help=f"the capability's token (else ${TOKEN_FILE_VARIABLE})"
    )
    mcp_command.set_defaults(handler=command_serve_mcp)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    arguments = parser.parse_args(argv)
    handler = arguments.handler
    try:
        default_registry()  # ADR 0060 D8: the process registry is built at start
        return int(handler(arguments))
    except Exception:
        _print_internal_error()
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
