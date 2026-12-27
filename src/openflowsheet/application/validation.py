"""Task validation: `DRAFT`, `READY_FOR_SIMULATION`, `INVALID`. K06, blueprint §4.3 and D16.

The sentence that shapes this module is §4.3's: **"These are validation results tied to a
revision and task, not editable badges."** So there is no setter. A status is computed from a
revision and a task every time it is asked for, and a caller that wants a different answer has
to change the revision.

And §4.3's other one: "Physical checks distinguish fixed specifications, tentative initial
guesses, and solved states: a poor guess is not proof that the specified process is
impossible." Nothing here fails a revision for being hard to solve.

**What this validator does not do.** Blueprint §4.3 lists matching and Dulmage–Mendelsohn
decomposition as the structural analysis; that is T01's and does not exist. So the closure
check here is a *count* — variables against equations after fixed-variable elimination — and
`structural_counts_absent_reason` says so when it cannot even do that. A count is not a
matching: it cannot see a structurally singular system whose totals happen to agree, and it
says as much rather than implying otherwise.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Any, Final, Literal, NamedTuple

from openflowsheet.application.validation_report import (
    Check,
    Result,
    Stage,
    Task,
    ValidationReport,
    ValidationStatus,
    utc_timestamp,
)
from openflowsheet.canonical import first_noncanonical

if TYPE_CHECKING:
    from openflowsheet.application.binding_common import Unbound
    from openflowsheet.application.model_builders import SurrogateResolver
    from openflowsheet.graph.process import ProcessGraph
    from openflowsheet.graph.trace import Declaration
    from openflowsheet.models.revision_flowsheet import RevisionError
    from openflowsheet.records.stack import StoreStack
    from openflowsheet.registry import Registry
    from openflowsheet.registry.tokens import Coded
    from openflowsheet.revision_v2 import RevisionV2, ValidationContext
    from openflowsheet.studies.nlp.closure import ReadinessCode
    from openflowsheet.studies.nlp.request import StaticReadiness
    from openflowsheet.units import UnitConversion


#: The keys a revision must carry to be a revision at all (schema `required`).
REQUIRED_KEYS: Final[tuple[str, ...]] = (
    "schema_version",
    "revision_id",
    "component_set",
    "instances",
    "connections",
    "specifications",
    "provenance",
)


#: T07 ruling round 1 R3: `provenance.produced_by` of each path, in the frozen schema's shape.
PRODUCED_BY: Final[str] = "K06 validator; T01 declaration-traced incidence v1, increment 1"
#: Appended when the structural stage analysed the revision binder's flowsheet (§12.4, R1).
FALLBACK_PRODUCED_BY: Final[str] = "; revision binder fallback (T07)"
#: The early returns, which stop before any analysis.
SCHEMA_ONLY_PRODUCED_BY: Final[str] = "K06 validator; schema only"
#: R3: the report's `revision_id` when the document carries none (SCHEMA-01's FAIL names it).
MISSING_REVISION_ID: Final[str] = "(missing)"


def _revision_id(document: Mapping[str, Any]) -> str:
    """R3: the document's `revision_id` when it is non-empty (its `str()` if it is not a
    string), else `"(missing)"` — the frozen schema requires a non-empty string."""
    value = document.get("revision_id")
    text = "" if value is None else str(value)
    return text or MISSING_REVISION_ID


def validate(
    document: Mapping[str, Any],
    task: Task = "simulation",
    *,
    now: Callable[[], str] = utc_timestamp,
    surrogates: SurrogateResolver | None = None,
    optimization: Mapping[str, Any] | None = None,
    solver_probe: Callable[[], Any] | None = None,
    records: StoreStack | None = None,
) -> ValidationReport:
    """Blueprint §4.3's order: schema (`_schema_stage`), dimensions, connectivity, components,
    then structural analysis. `COND-01` and the status it implies before the structural
    findings come from `_specification_readiness`.

    `now` is read once, when the report is made, for `provenance.timestamp` (T07 ruling round 1
    R3); it is injectable so that a test can fix it. Nothing else in the report depends on it.

    `surrogates` is the project's SurrogateManifest resolver, which the structural stage hands the
    revision binder (M04 spec §8.2); without one a surrogate-bound revision is not READY.

    `task="optimization"` (OPT design §4.11, ADR 0071 D8, lifting R-129): the solver probe first
    (`solver_probe`, default `closure.audited_solver`) — unavailable raises `unsupported`
    `nlp_solver_unavailable` and builds no report; then a missing `optimization`
    raises `invalid_request` at `/optimization`; then this revision's simulation validation and
    the request's static readiness (`studies.nlp.request.static_readiness`) as checks `OPT.<CODE>`.
    Nothing is solved.

    `records` is the project's record stack: with it, a v2 revision on D-S5's compiled branch
    also knows each component the v1 bases lack from its component record there (`v2_admission`;
    R-1084). Without it a record-defined component stays `component_unknown`.

    The tasks of ADR 0066 D11 that no built run kind checks raise `unsupported`
    (`runs.registry.check_task`).
    """
    from openflowsheet.runs.registry import check_task  # noqa: PLC0415

    check_task(task)  # ADR 0066 D11: an unbuilt task raises before any report
    if task == "optimization":
        return _validate_optimization(
            document, optimization, now, surrogates, solver_probe, records
        )
    schema_outcome = _schema_stage(document, task, now)
    if isinstance(schema_outcome, ValidationReport):
        return schema_outcome
    if task == "transient":
        return _transient_report(document, now, records)
    if document.get("schema_version") == 2:
        # ADR 0062 D12 (ADR 0019 Amendment 9): every later stage reads the lowered document.
        lowered = _v2_stage(document, task, now, records)
        if isinstance(lowered, ValidationReport):
            return lowered
        document = lowered
    checks: list[Check] = [schema_outcome]

    instances = list(document.get("instances") or [])
    connections = list(document.get("connections") or [])
    specifications = list(document.get("specifications") or [])

    from openflowsheet.models.revision_flowsheet import RevisionError, component_basis

    # S11 design §4.1: a registered record source whose components it cannot serve (a CoolProp
    # revision with other than one admitted fluid) is COMP-02's FAIL, with the code and hint; no
    # new check id, so every other report is byte-identical. DIM-01 then has no molar masses.
    basis_error: RevisionError | None = None
    try:
        molecular_weights = component_basis(document).molecular_weights
    except RevisionError as error:
        basis_error, molecular_weights = error, {}
    checks.append(
        _dimensions(
            list((document.get("component_set") or {}).get("components") or []),
            instances,
            specifications,
            molecular_weights,
        )
    )
    checks.append(
        Check(
            id="GRAPH-01",
            stage="graph_connectivity",
            result="PASS" if instances else "FAIL",
            message=f"{len(instances)} instances",
        )
    )
    checks += _connectivity(instances, connections)
    checks += _components(document, instances, basis_error)

    # Task-specific structure. A draft is not a failure: D16 makes an incomplete revision
    # persistable and committable, and only a *run* requires a revision validated for its task.
    conditional, status = _specification_readiness(specifications)
    checks.append(conditional)

    structural, counts, absent_reason, fallback = _structural(document, surrogates)
    checks += structural

    failed = {check.id for check in checks if check.result == "FAIL"}
    if failed == {"STR-02"}:
        # Structural under-specification and nothing else wrong: a specification the flowsheet
        # needs is missing, which R-022 maps to `DRAFT` (blueprint §4.3: "`DRAFT` revisions may
        # be incomplete or under-specified"). T01 §12.3 read any STR-02 FAIL as `INVALID`; T02
        # A26 is the first registered revision to reach it through `validate()` — the A02
        # revision with the heater's temperature freed and no duty specification — and a
        # revision one specification short is incomplete, not defective. The check stays `FAIL`:
        # the finding is real, only the status it implies differs.
        status = "DRAFT"
    elif failed:
        status = "INVALID"
    elif (
        any(check.result == "NOT_RUN" for check in structural) and status == "READY_FOR_SIMULATION"
    ):
        # **A revision is not ready because nobody could look at it — and it is not wrong
        # either.** Blueprint §4.3 makes `READY_FOR_SIMULATION` conditional on an appropriately
        # closed system, so an analysis that did not run withdraws the ready verdict (M3 of the
        # Fable review of T01). What replaces it depends on *why* it did not run, decided by Frank
        # on 2026-09-24 (register R-022):
        #
        # - a revision missing a specification is incomplete, and §4.3 says in so many words that
        #   "`DRAFT` revisions may be incomplete or under-specified";
        # - a revision this tool cannot read may be perfectly fine, and `INVALID` would state a
        #   defect nobody found. `DRAFT` is the only status that claims neither closure nor a
        #   fault, and it blocks a run exactly as `INVALID` does. A fourth status (T01 Q1) is
        #   the accurate answer and needs an ADR, because the schema is frozen;
        # - a revision whose specifications contradict each other *is* wrong, and reaches here
        #   as an `STR-04 FAIL`, so the branch above has already made it `INVALID`.
        status = "DRAFT"

    return ValidationReport(
        revision_id=_revision_id(document),
        task=task,
        status=status,
        checks=tuple(checks),
        structural_counts=counts,
        structural_counts_absent_reason=absent_reason,
        provenance={
            "produced_by": PRODUCED_BY + (FALLBACK_PRODUCED_BY if fallback else ""),
            "timestamp": now(),
        },
    )


#: OPT design §4.11: the request schema's check, at stage `schema`.
REQUEST_CHECK_ID: Final[str] = "OPT.REQUEST_SCHEMA"
#: OPT design §4.11: the static checks reported at stage `capability` (the solver, the route, the
#: assessment binding and the Hessian policy); every other one at `structural_analysis`.
OPTIMIZATION_CAPABILITY_CODES: Final[frozenset[str]] = frozenset(
    {
        "REVISION_UNBOUND",
        "OPTIMIZATION_ROUTE_UNAVAILABLE",
        "ASSESSMENT_OUTPUT_UNKNOWN",
        "ASSESSMENT_PARAMETER_STRUCTURAL",
        "ASSESSMENT_PARAMETER_DECISION",
        "HESSIAN_UNAVAILABLE",
        "NLP_SOLVER_UNAVAILABLE",
    }
)
#: What a passing static check established (design §4.5's static row).
OPTIMIZATION_PASSED: Final[Mapping[str, str]] = {
    "REVISION_MISMATCH": "the request names no other revision",
    "REVISION_UNBOUND": "the revision binds",
    "OPTIMIZATION_ROUTE_UNAVAILABLE": "the revision solves on revision_eo",
    "UNKNOWN_DECISION": "every decision is a role: fixed specification with a value",
    "DECISION_UNIT_NOT_INTERNAL": "every decision box is in its kind's internal SI unit",
    "DECISION_NOT_CONTINUOUS": "every decision binds to exactly one parameter (bind probes)",
    "BOUNDS_UNDECLARED": "every decision has a finite box with lower < upper",
    "START_OUTSIDE_BOUNDS": "every start given or taken from the revision is inside the box",
    "TOO_MANY_STARTS": "1 to 32 starts",
    "UNKNOWN_VARIABLE": "every state and decision name is known",
    "ASSESSMENT_OUTPUT_UNKNOWN": "no assessment output is named without an assessment",
    "ASSESSMENT_PARAMETER_STRUCTURAL": "no assessment is given",
    "ASSESSMENT_PARAMETER_DECISION": "no assessment is given",
    "HESSIAN_UNAVAILABLE": "the Hessian policy is the limited-memory approximation",
    "NLP_SOLVER_UNAVAILABLE": "an audited NLP solver is available on this platform",
}
#: OPT D-18: with an assessment, what E01 decides on the program is judged at the first certified
#: start, where the program is planned (`AssessmentProgram.build` takes a solved state). Nothing is
#: judged statically, so the check is `WARN` (review S2, D-83), as STR-06 reports what it did not
#: establish; readiness stands (`NOT_RUN` would withdraw it, R-022).
ASSESSMENT_AT_START: Final[str] = (
    "not established statically: an assessment is given; its program is planned at a solved "
    "state, so this is judged at the first certified start"
)


def _validate_optimization(
    document: Mapping[str, Any],
    optimization: Mapping[str, Any] | None,
    now: Callable[[], str],
    surrogates: SurrogateResolver | None,
    solver_probe: Callable[[], Any] | None,
    records: StoreStack | None = None,
) -> ValidationReport:
    """OPT design §4.11: see `validate`."""
    from openflowsheet.application.errors import (
        nlp_solver_unavailable,
        optimization_request_missing,
    )
    from openflowsheet.application.revision_routes import REVISION_ROUTES
    from openflowsheet.studies.nlp.closure import audited_solver
    from openflowsheet.studies.nlp.request import STATIC_CODES, static_readiness

    availability = (solver_probe or audited_solver)()
    if not availability.available:
        raise nlp_solver_unavailable()
    if optimization is None:
        raise optimization_request_missing()
    simulation = validate(document, "simulation", now=now, surrogates=surrogates, records=records)
    checks = list(simulation.checks)
    if simulation.status != "READY_FOR_SIMULATION":
        from openflowsheet.studies.nlp.request import request_problems

        problems = request_problems(optimization)
        checks.append(_request_check(problems))
        why = f"the revision is {simulation.status}"
        checks += [_optimization_check(code, "NOT_RUN", why) for code in STATIC_CODES]
        status: ValidationStatus = "DRAFT" if simulation.status == "DRAFT" else "INVALID"
    else:
        found = static_readiness(
            optimization,
            document,
            routes=REVISION_ROUTES,
            surrogates=surrogates,
            solver_probe=lambda: availability,
        )
        checks.append(_request_check(found.problems))
        assessed = found.request is not None and found.request.assessment is not None
        for code in STATIC_CODES:
            checks.append(_static_check(code, found, assessed))
        status = "READY_FOR_OPTIMIZATION" if found.ready else "INVALID"
    return ValidationReport(
        revision_id=simulation.revision_id,
        task="optimization",
        status=status,
        checks=tuple(checks),
        structural_counts=simulation.structural_counts,
        structural_counts_absent_reason=simulation.structural_counts_absent_reason,
        provenance=dict(simulation.provenance),
    )


def _request_check(problems: Sequence[tuple[str, str]]) -> Check:
    if not problems:
        return Check(REQUEST_CHECK_ID, "schema", "PASS", "the optimization request is well formed")
    return Check(
        REQUEST_CHECK_ID,
        "schema",
        "FAIL",
        "; ".join(f"request_invalid({pointer or '/'}): {message}" for pointer, message in problems),
        tuple(dict.fromkeys(pointer for pointer, _ in problems if pointer)),
    )


def _optimization_check(
    code: str, result: Result, message: str, implicated: tuple[str, ...] = ()
) -> Check:
    stage: Stage = "capability" if code in OPTIMIZATION_CAPABILITY_CODES else "structural_analysis"
    return Check(f"OPT.{code}", stage, result, message, implicated)


def _static_check(code: ReadinessCode, found: StaticReadiness, assessed: bool) -> Check:
    """Design §4.5's static row for one `code` of `found`: `FAIL` with every failing reason,
    `NOT_RUN` with why it could not run, `WARN` for an `ASSESSMENT_` check when an assessment is
    given (OPT D-18, `assessed`), and `PASS` otherwise."""
    failing = [reason for reason in found.reasons if reason.code == code]
    if failing:
        return _optimization_check(
            code,
            "FAIL",
            "; ".join(reason.detail for reason in failing),
            tuple(dict.fromkeys(r.subject for r in failing if r.subject)),
        )
    if code in found.not_run:
        return _optimization_check(code, "NOT_RUN", found.not_run[code])
    if assessed and code.startswith("ASSESSMENT_"):
        return _optimization_check(code, "WARN", ASSESSMENT_AT_START)
    return _optimization_check(code, "PASS", OPTIMIZATION_PASSED[code])


def _schema_stage(
    document: Mapping[str, Any], task: Task, now: Callable[[], str]
) -> Check | ValidationReport:
    """Blueprint §4.3's schema stage of `validate`: `SCHEMA-01`'s `PASS`, or the schema-only
    `INVALID` report of the first refusal, in this order: a document with no canonical JSON form,
    a missing required key, the frozen revision schema's first error. `now` is read only for a
    refusal's report."""
    # R-088 Q29 (T07 design note §12.5): a document with no canonical JSON form — a NaN, an
    # infinity, an integer that is not the canonical spelling of a binary64 (ADR 0002
    # Amendment 1) anywhere, read or not — is refused here, naming the node,
    # before any later stage can reach a digest that would raise untyped. A canonical document
    # never enters this branch, so its report is unchanged byte for byte.
    pointer = first_noncanonical(document)
    if pointer is not None:
        return ValidationReport(
            revision_id=_revision_id(document),
            task=task,
            status="INVALID",
            checks=(
                Check(
                    id="SCHEMA-01",
                    stage="schema",
                    result="FAIL",
                    message=f"document_not_canonical({pointer})",
                    implicated_objects=(pointer,),
                ),
            ),
            structural_counts=None,
            structural_counts_absent_reason="the revision is not well formed",
            provenance={"produced_by": SCHEMA_ONLY_PRODUCED_BY, "timestamp": now()},
        )

    missing = [key for key in REQUIRED_KEYS if key not in document]
    required = Check(
        id="SCHEMA-01",
        stage="schema",
        result="PASS" if not missing else "FAIL",
        message="every required key present" if not missing else f"missing {missing}",
        implicated_objects=tuple(missing),
    )
    if missing:
        return ValidationReport(
            revision_id=_revision_id(document),
            task=task,
            status="INVALID",
            checks=(required,),
            structural_counts=None,
            structural_counts_absent_reason="the revision is not well formed",
            provenance={"produced_by": SCHEMA_ONLY_PRODUCED_BY, "timestamp": now()},
        )

    # T07 ruling round 5, S3: the frozen revision schema, applied. A document it refuses has a
    # shape the later stages were never written for, and reached them untyped (review S3). The
    # first error in `schema_errors`' order (by path, `_raise_first`'s rule) is reported. The PASS
    # message above stays: every required key is still present.
    schema_error = _first_schema_error(document)
    if schema_error is not None:
        pointer, message = schema_error
        return ValidationReport(
            revision_id=_revision_id(document),
            task=task,
            status="INVALID",
            checks=(
                Check(
                    id="SCHEMA-01",
                    stage="schema",
                    result="FAIL",
                    message=f"schema_invalid({pointer}): {message}",
                    # The root's pointer is empty and names no object; the report's own schema
                    # requires a non-empty id.
                    implicated_objects=(pointer,) if pointer else (),
                ),
            ),
            structural_counts=None,
            structural_counts_absent_reason="the revision is not well formed",
            provenance={"produced_by": SCHEMA_ONLY_PRODUCED_BY, "timestamp": now()},
        )
    return required


def _first_schema_error(document: Mapping[str, Any]) -> tuple[str, str] | None:
    """The first `process-revision.schema.json` error of a canonical `document`, as `(pointer,
    message)`, or `None`; for a `schema_version` 2 document, the first error of
    `process-revision-v2.schema.json` (ADR 0062 D11; ADR 0002 D7.5: never read as the other). The
    document is read as JSON reads it (a tuple is an array, any mapping an object): the schema
    judges the document's canonical form, not its Python spelling."""
    from openflowsheet.schema_check import schema_errors

    name = V2_SCHEMA if document.get("schema_version") == 2 else "process-revision.schema.json"
    errors = schema_errors(name, _as_json(document))
    if not errors:
        return None
    pointer, _, message = errors[0].partition(": ")
    return pointer, message


#: ADR 0062 D11: the schema of a `schema_version` 2 revision.
V2_SCHEMA: Final[str] = "process-revision-v2.schema.json"


def _transient_report(
    document: Mapping[str, Any], now: Callable[[], str], records: StoreStack | None
) -> ValidationReport:
    """TX-design section 7: a schema-valid `document` as a run in time binds it, without a scenario.
    `v2_admission` is of the steady run and refuses such a revision for its mode. A revision of an
    earlier schema has no unit that runs in time."""
    from openflowsheet.application.v2_dynamic import check_revision
    from openflowsheet.application.v2_scenario import DynamicRefusedError
    from openflowsheet.records.stack import INSTALLATION_LEGACY, StoreStack
    from openflowsheet.records.store import RecordStore
    from openflowsheet.registry.tokens import Coded
    from openflowsheet.revision_v2 import parse

    refused: list[str] = []
    if document.get("schema_version") != 2:
        refused = [rendered_coded(Coded("mode_unsupported", {"mode": "dynamic"}))]
    else:
        store = records or StoreStack(RecordStore.in_memory(), INSTALLATION_LEGACY)
        try:
            check_revision(parse(document), store)
        except DynamicRefusedError as error:
            refused = [rendered_coded(refusal.coded) for refusal in error.refusals]
    return ValidationReport(
        revision_id=_revision_id(document),
        task="transient",
        status="INVALID" if refused else "READY_FOR_TRANSIENT",
        checks=(
            Check(
                id="SCHEMA-01",
                stage="schema",
                result="FAIL" if refused else "PASS",
                message="; ".join(refused) or TRANSIENT_MESSAGE,
                implicated_objects=(),
            ),
        ),
        structural_counts=None,
        structural_counts_absent_reason=TRANSIENT_COUNTS_ABSENT,
        provenance={"produced_by": TRANSIENT_PRODUCED_BY, "timestamp": now()},
    )


#: The report of `_transient_report`.
TRANSIENT_MESSAGE: Final[str] = "every required key present; compiled for a run in time"
TRANSIENT_COUNTS_ABSENT: Final[str] = (
    "the start of a run in time decides which equations hold, and it is in the scenario"
)
TRANSIENT_PRODUCED_BY: Final[str] = "K06 validator; binding of a run in time (TX-WO6)"


def _v2_stage(
    document: Mapping[str, Any],
    task: Task,
    now: Callable[[], str],
    records: StoreStack | None = None,
) -> Mapping[str, Any] | ValidationReport:
    """ADR 0062 D12 (ADR 0019 Amendment 9) for a schema-valid v2 `document`, by LINE07-slice
    D-S5's dispatch (`v2_admission`): its lowering, which every later stage reads; for a revision
    the v2 compiler admits instead, `V2_COMPILED_REPORT`'s report; or the schema-only `INVALID`
    report of every refusal, sorted, in `SCHEMA-01`'s message (F2 decision WO6b-3). The
    validator's notices are not reported here: the report has no field for them, and
    `check_admission` reports them. `records`: see `v2_admission`."""
    from openflowsheet.revision_v2 import parse

    admission = v2_admission(parse(document), records)
    if admission.lowered is not None:
        return admission.lowered
    if admission.outcome == "compiled":
        return ValidationReport(
            revision_id=_revision_id(document),
            task=task,
            status="READY_FOR_SIMULATION",
            checks=(
                Check(
                    id="SCHEMA-01",
                    stage="schema",
                    result="PASS",
                    message=V2_COMPILED_MESSAGE,
                    implicated_objects=(),
                ),
            ),
            structural_counts=None,
            structural_counts_absent_reason=V2_COMPILED_COUNTS_ABSENT,
            provenance={"produced_by": V2_COMPILED_PRODUCED_BY, "timestamp": now()},
        )
    rendered = [rendered_coded(coded) for coded in admission.refusals]
    return ValidationReport(
        revision_id=_revision_id(document),
        task=task,
        status="INVALID",
        checks=(
            Check(
                id="SCHEMA-01",
                stage="schema",
                result="FAIL",
                message="; ".join(rendered),
                implicated_objects=(),
            ),
        ),
        structural_counts=None,
        structural_counts_absent_reason="the revision is not well formed",
        provenance={"produced_by": SCHEMA_ONLY_PRODUCED_BY, "timestamp": now()},
    )


#: DECISION F8-SL18b-2: the report of a revision on the v2-compiled route. Its structural
#: analysis is the compiler's (`units_v2.compile`), which runs with the solve; no v1 stage reads it.
V2_COMPILED_MESSAGE: Final[str] = "every required key present; admitted by the v2 compiler (D-S5)"
V2_COMPILED_COUNTS_ABSENT: Final[str] = (
    "the revision runs on the v2-compiled route; its structure is analysed by the compiler"
)
V2_COMPILED_PRODUCED_BY: Final[str] = "K06 validator; v2 compiler admission (LINE07 D-S5)"

#: D-S5's outcomes of a v2 revision.
V2Outcome = Literal["lowered", "compiled", "refused"]


class V2Admission(NamedTuple):
    """`v2_admission`'s result: the outcome, the lowering (`lowered` only), the refusals
    (`refused` only; sorted, unique) and F2's notices."""

    outcome: V2Outcome
    lowered: Mapping[str, Any] | None
    refusals: tuple[Coded, ...]
    notices: tuple[Coded, ...]


def v2_admission(revision: RevisionV2, records: StoreStack | None = None) -> V2Admission:
    """ADR 0062 D12 for a parsed v2 `revision`, by LINE07-slice D-S5's dispatch.

    (1) F2's errors and notices (`revision_v2.validate` against
    `units_v2.binding.validation_context`: F2's context plus the registry's v2 units); (2) the
    lowering: a revision that lowers is `lowered`, the v1 path, unchanged (with any F2 error,
    `refused` with F2's errors, as before); (3) else the compiler's admission
    (`units_v2.binding.admit`, and `plugin_identity.selection_refusals` for an installed plugin's
    unit or method): `compiled` when it admits and F2 has no error but its
    `construct_unavailable(<construct>, F4)` previews, which the compiler now judges (DECISION
    F8-SL18b-1); else `refused`, with F2's other errors and the compiler's, unique and sorted (a
    preview beside a real refusal named constructs that are built; DECISION F6-PUB-2). The
    lowering's `construct_unavailable` list is dropped (the compiler's refusals are the
    authoritative ones), and with it F2 decision WO4-6's filter, which dropped F2's
    `component_unknown(c)` where the lowering reported `construct_unavailable(component:c, F4)`:
    F2's refusal is now that fault's one refusal (DECISION F8-SL18b-1).

    On the compiled branch only (a revision `lower` refuses), with the project's record stack
    `records`, F2 runs again against its context widened by each component the v1 bases lack, from
    its component record there (`units_v2.binding.with_record_components`, the facts the run reads;
    X08 design round 5 ruling 1, R-1084, narrowing F2 decision WO6b-4). The basis comes first: a
    revision whose components the bases know keeps its context, and F2 runs once. A record the
    stack lacks, or one that is not a component record, stays `component_unknown`. The lowered
    branch, the v1 `record_source` route and R-569 are unchanged.

    On the compiled branch, F2's `specification_target_unknown(<S>)` of a `{variable}` target
    that names an instance of a v2 unit is dropped: F2 renders connection variables only, and
    `admit` judges such a target against the variables the instance owns
    (`units_v2.binding.unit_field_targets`), refusing an unknown one with the compiler's same
    code (DECISION LINE07-X08-WO3a-ii, as F8-SL18b-1 does for F4 previews). An instance the run
    does not build keeps F2's refusal. Connection targets and the lowered branch: F2's.

    A revision with template instances is flattened first, from the revisions of `records`
    (`v2_templates.flattened`, ADR 0065 D13); what does not flatten is `refused`. Every step reads
    the flattened revision, which never lowers (its ids are not v1 ids; ADR 0062 D12).

    A revision with a unit that has no steady mode is refused for that alone
    (`units_v2.binding.steady_refusals`): what such a unit owns, only a run in time binds, so the
    steady checks would call its variables unknown."""
    from openflowsheet.application.plugin_identity import selection_refusals
    from openflowsheet.application.v2_controllers import loop_refusals
    from openflowsheet.application.v2_templates import flattened
    from openflowsheet.revision_v2 import validate as v2_validate
    from openflowsheet.units_v2.binding import admit, steady_refusals, validation_context
    from openflowsheet.units_v2.templates import TemplateRefusedError

    try:
        revision, templates = flattened(revision, records)
    except TemplateRefusedError as refused:
        return V2Admission("refused", None, refused.refusals, ())
    unsteady = steady_refusals(revision.document)
    if unsteady:
        return V2Admission("refused", None, tuple(unsteady), ())
    context = validation_context(revision)
    errors, notices = v2_validate(revision, context)
    lowered = None if templates else _lowering(revision)
    if lowered is None:
        errors, notices = _compiled_findings(revision, context, records, (errors, notices))
        judged = tuple(coded for coded in errors if not _f4_preview(coded))
        compiler = (*admit(revision), *selection_refusals(revision))
        errors = (*judged, *compiler, *loop_refusals(revision.document))
        if not errors:
            return V2Admission("compiled", None, (), notices)
    elif not errors:
        return V2Admission("lowered", lowered, (), notices)
    unique = {coded.sort_key(): coded for coded in errors}
    return V2Admission("refused", None, tuple(unique[key] for key in sorted(unique)), notices)


def _compiled_findings(
    revision: RevisionV2,
    context: ValidationContext,
    records: StoreStack | None,
    found: tuple[tuple[Coded, ...], tuple[Coded, ...]],
    registry: Registry | None = None,
) -> tuple[tuple[Coded, ...], tuple[Coded, ...]]:
    """F2's `(errors, notices)` on the compiled branch (`v2_admission`): `found`, or F2's again
    against `context` widened from `records`, without the targets `admit` judges."""
    from openflowsheet.application.confinement import with_confined
    from openflowsheet.revision_v2 import validate as v2_validate
    from openflowsheet.units_v2.binding import unit_field_targets, with_record_components

    errors, notices = found
    if records is not None:
        widened = with_confined(
            with_record_components(context, revision, records), revision, records
        )
        if widened is not context:
            errors, notices = v2_validate(revision, widened)
    judged = unit_field_targets(revision, registry)
    return tuple(coded for coded in errors if not _judged_target(coded, judged)), notices


def compiled_errors(
    revision: RevisionV2, records: StoreStack, registry: Registry
) -> tuple[Coded, ...]:
    """F2's refusals of a flattened `revision` that the compiled route keeps, against the units of
    `registry` (the binder of a dynamic document, `v2_dynamic`)."""
    from openflowsheet.revision_v2 import validate as v2_validate
    from openflowsheet.units_v2.binding import validation_context

    context = validation_context(revision, registry)
    found = v2_validate(revision, context)
    errors, _ = _compiled_findings(revision, context, records, found, registry)
    return tuple(coded for coded in errors if not _f4_preview(coded))


def _lowering(revision: RevisionV2) -> Mapping[str, Any] | None:
    """`revision`'s v1 document (ADR 0062 D12), or `None` when it is not v1-expressible."""
    from openflowsheet.models.revision_flowsheet import legacy_providers
    from openflowsheet.revision_v2 import LoweringError, lower

    try:
        return lower(revision, legacy_providers())
    except LoweringError:
        return None


def _judged_target(coded: Coded, judged: Mapping[str, Coded | None]) -> bool:
    """F2's `specification_target_unknown(<S>)` for a specification whose target names an
    instance of a v2 unit, which `admit` judges (DECISION LINE07-X08-WO3a-ii)."""
    return coded.code == "specification_target_unknown" and coded.params["specification"] in judged


def _f4_preview(coded: Coded) -> bool:
    """F2's `construct_unavailable(<construct>, F4)`: a construct F2 previews as F4's."""
    return coded.code == "construct_unavailable" and coded.params["foundation"] == "F4"


def rendered_coded(coded: Coded) -> str:
    """A typed refusal as `<code>(<param values, in order>)`, as `revision_v2` renders it."""
    return f"{coded.code}({', '.join(coded.params.values())})"


def revision_context(revision: RevisionV2) -> ValidationContext:
    """The `revision_v2.ValidationContext` of a parsed v2 `revision`, from what this build holds
    (ADR 0062 D12; F2 decision WO6b-4): each component whose record is a legacy component record
    (ADR 0061 D12), with the molar mass its file's basis gives it, a molar amount basis and no
    charge; the attribute kinds the registry holds; each model of the builder table with its
    ports, a material port taking its `state_definition` (`nTP-v1`); the legacy providers and
    their native conventions. No property method confines a component or forms a solid (ADR-F4,
    F5), and no model declares a manipulable parameter (D9, F6)."""
    from openflowsheet.application.model_signatures import MODEL_SIGNATURES
    from openflowsheet.material.layout import AttributeKind, ComponentFacts
    from openflowsheet.models.revision_flowsheet import (
        RevisionError,
        component_basis,
        legacy_providers,
    )
    from openflowsheet.registry import default_registry
    from openflowsheet.revision_v2 import ModelFacts, PortFacts, ValidationContext
    from openflowsheet.revision_v2.lower import legacy_records

    records = legacy_records()
    components: dict[str, ComponentFacts] = {}
    for entry in revision.document["component_set"]["components"]:
        found = records.get(entry["record"])
        if found is None:
            continue
        selection = {
            "component_set": {"record_source": found.file, "components": [found.component]}
        }
        try:
            masses = component_basis(selection).molecular_weights
        except RevisionError:
            continue
        if found.component in masses:
            components[entry["id"]] = ComponentFacts("mol", masses[found.component])
    attribute_kinds = {
        registered.document["id"]: AttributeKind(
            *(registered.document["payload"][key] for key in _ATTRIBUTE_FIELDS)
        )
        for registered in default_registry().descriptors(["attribute_kind"])
    }
    models = {
        model: ModelFacts(
            {
                port.name: PortFacts(
                    port.kind,
                    port.direction,
                    frozenset(() if port.state_definition is None else (port.state_definition,)),
                )
                for port in signature.ports
            }
        )
        for model, signature in MODEL_SIGNATURES.items()
    }
    providers = legacy_providers()
    known = (*providers.registered.values(), providers.otherwise)
    return ValidationContext(
        components,
        attribute_kinds,
        models,
        frozenset(provider.provider for provider in known),
        frozenset(provider.convention for provider in known),
    )


#: `AttributeKind`'s fields, in order, as an `attribute_kind` descriptor's payload names them.
_ATTRIBUTE_FIELDS: Final = ("scope", "partition", "classed", "quantity_kind")


def _as_json(node: Any) -> Any:
    """A canonical document's JSON data model in the types a JSON parser returns."""
    if isinstance(node, Mapping):
        return {key: _as_json(value) for key, value in node.items()}
    if isinstance(node, list | tuple):
        return [_as_json(item) for item in node]
    return node


#: T07 ruling round 1 R1.2: when both binders refuse, the refusal of higher rank is reported.
#: Ruling round 5 S3 adds `inadmissible` between `conflict` and `incomplete`.
_REFUSAL_RANK: Final[Mapping[str, int]] = {
    "conflict": 3,
    "inadmissible": 2,
    "incomplete": 1,
    "unsupported": 0,
}


def _not_run(reason: str, hint: str | None) -> str:
    """A structural check's `NOT_RUN` message for a refusal: its reason, then the refusal's hint,
    what would be accepted (ruling round 6, B2). `structural_counts_absent_reason` stays the
    reason alone."""
    return f"not run: {reason}" if hint is None else f"not run: {reason}. {hint}"


class StructuralAnalysis(NamedTuple):
    """`_structural`'s choice of binder and what it analysed."""

    #: The analysed report, if any.
    report: Any
    #: The refusal it reports, if any, which then decides the checks.
    refusal: Unbound | None
    #: The specification labels of the revision binder's columns.
    pins: Mapping[str, tuple[str, ...]]
    #: Whether the revision binder was the one analysed.
    fallback: bool
    #: The binding analysed, the declaration its report was analysed from and its process graph
    #: (M06 design note §4.1: `inspect_structure`'s index on the unroutable branch). `None` where
    #: no report was analysed; the declaration is `None` too when it could not be traced.
    binding: Any = None
    declaration: Declaration | None = None
    graph: ProcessGraph | None = None


def _analysed(
    document: Mapping[str, Any], surrogates: SurrogateResolver | None = None
) -> StructuralAnalysis:
    """`_structural`'s choice of binder: the analysed report, if any; the refusal it reports, if
    any (which then decides the checks); the specification labels of the revision binder's
    columns; whether that binder was the one analysed; and the binding, declaration and graph the
    report came from. When neither binder binds, `_reported_refusal` picks the refusal reported."""
    from openflowsheet.application.binding import (
        Binding,
        bind_revision_or_reason,
        legacy_admission,
    )
    from openflowsheet.application.revision_binding import (
        RevisionBinding,
        bind_revision_flowsheet,
    )
    from openflowsheet.application.revision_run import traced_analysis
    from openflowsheet.models.revision_flowsheet import pin_specifications
    from openflowsheet.orchestrator.execution import declaration_identity

    binding = bind_revision_or_reason(document)
    refusal: Unbound | None = None
    report: Any = None
    pins: Mapping[str, tuple[str, ...]] = {}
    fallback = False
    analysed: Any = None
    declaration: Declaration | None = None
    if isinstance(binding, Binding):
        report, declaration = traced_analysis(
            binding.spec,
            binding.graph,
            model_version=binding.model_version,
            constants_sha256=binding.constants_sha256,
            specification_ids=binding.specification_ids,
            row_units=binding.row_units,
        )
        analysed = binding
        if report.finding == "STRUCTURALLY_CLOSED":
            # Ruling rounds 6 (B1) and 7 (M1, M2): a closed legacy analysis is READY only if
            # `legacy_eo` may solve the revision. When `legacy_admission` refuses it, the legacy
            # binder would solve a different problem, so its refusal is the one reported, through
            # the refusal path below. A legacy finding that is not closed stands: it is already
            # not READY.
            revision = bind_revision_flowsheet(document, surrogates=surrogates)
            if not isinstance(revision, RevisionBinding):
                refusal = legacy_admission(document, revision, binding)
    elif binding.kind in ("conflict", "inadmissible"):
        refusal = binding
    else:
        revision = bind_revision_flowsheet(document, surrogates=surrogates)
        if not isinstance(revision, RevisionBinding):
            revision = _free_class_refusal(document, revision, surrogates)
        if isinstance(revision, RevisionBinding):
            model_version, constants = declaration_identity(revision.spec)
            report, declaration = traced_analysis(
                revision.spec,
                revision.graph,
                model_version=model_version,
                constants_sha256=constants,
                specification_ids={},
                row_units=revision.row_units,
            )
            analysed = revision
            pins = pin_specifications(document)
            fallback = True
        else:
            refusal = _reported_refusal(binding, revision)

    return StructuralAnalysis(
        report,
        refusal,
        pins,
        fallback,
        analysed,
        declaration,
        None if analysed is None else analysed.graph,
    )


def _free_class_refusal(
    document: Mapping[str, Any],
    refusal: Unbound,
    surrogates: SurrogateResolver | None = None,
) -> Unbound:
    """The revision side of the rank-and-tie comparison when the legacy binder refuses (T07
    design note, ruling round 7, S1, amending round 3's Q2). In the free class (`legacy_answers`),
    `refusal` says only that the binder cannot read the free role; with every free specification
    carrying a value, the probe's `incomplete` or `unsupported` refusal — what the binder says of
    the rest of the document, read with `free` as `fixed` — is compared instead. A probe
    `inadmissible` or `conflict` may be a start, which is never a finding, and without a value
    there is no start to probe with: `refusal` stands."""
    from openflowsheet.application.binding import legacy_answers, revision_probe

    if not legacy_answers(document, refusal):
        return refusal
    free = [e for e in document.get("specifications") or () if e.get("role") == "free"]
    if any(entry.get("value") is None for entry in free):
        return refusal
    probed, _ = revision_probe(document, None, surrogates=surrogates)
    if probed is not None and probed.kind in ("incomplete", "unsupported"):
        return probed
    return refusal


def _reported_refusal(binding: Unbound, revision: Unbound) -> Unbound:
    """The refusal `_analysed` reports when neither binder binds: the legacy binder's `binding` or
    the revision binder's `revision`, whichever ranks higher in `_REFUSAL_RANK`, the revision
    binder's on an `unsupported` tie and the legacy binder's on any other tie."""
    if (
        _REFUSAL_RANK[revision.kind] > _REFUSAL_RANK[binding.kind]
        or revision.kind == binding.kind == "unsupported"
    ):
        return revision
    # T07 design note, ruling round 3, Q2 (amending R1.2): a tie is split by kind. An
    # `incomplete` tie reports the legacy refusal, which names and implicates the quantity
    # in the declaration's words (T06 A04, STR-02); an `unsupported` tie reports the
    # revision binder's, since the legacy one speaks only of SYN-001's declaration. In the
    # free class the revision side is the probe's refusal (ruling round 7, S1).
    return binding


def structural_refusal(
    document: Mapping[str, Any], *, surrogates: SurrogateResolver | None = None
) -> Unbound | None:
    """The binder refusal `validate()`'s structural stage reports for `document`, or `None` when
    it analyses one (T07 ruling round 6, B1: `inspect_structure`'s `hint` is this refusal's)."""
    return _analysed(document, surrogates).refusal


def structural_analysis(
    document: Mapping[str, Any], *, surrogates: SurrogateResolver | None = None
) -> StructuralAnalysis:
    """What `validate()`'s structural stage analysed for `document` (`_analysed`): the report,
    the refusal, and the binding, declaration and graph the report came from (M06 design note
    §4.1, `inspect_structure`'s unroutable branch)."""
    return _analysed(document, surrogates)


def _structural(
    document: Mapping[str, Any], surrogates: SurrogateResolver | None = None
) -> tuple[list[Check], Mapping[str, int] | None, str | None, bool]:
    """T01's checks `STR-01`..`STR-05` (specification §12.3), or the reason there are none; and
    whether the revision binder's flowsheet was the one analysed.

    The analysis needs a compiled declaration. The legacy binder (`bind_revision_or_reason`, the
    registered SYN-001 declaration) is tried first, so every SYN-001-topology report is unchanged.
    When it binds and its analysis is closed, the revision binder is asked too, and when it refuses,
    `legacy_admission`'s refusal is reported unless it admits the legacy route (ruling rounds 6,
    B1, and 7, M1 and M2): READY promises a route that solves the problem the document states.
    When it refuses with `unsupported` or `incomplete` — statements about that binder's one
    declaration, not about the document — the revision binder's flowsheet is analysed with the
    inputs `plan_revision` passes (T07 design note §12.4 as amended by ruling round 1 R1; ADR 0020
    D5), and implicated columns are labelled with the specification ids that pin them. A legacy
    `conflict` is a statement about the document and never falls back, and neither does an
    `inadmissible` one (ruling round 5, S3): the revision binder would build the same model with
    the same value and refuse it too. When both binders refuse, the higher-ranked refusal is
    reported (`conflict`, `inadmissible`, `incomplete`, `unsupported`; see the tie below).

    An `inadmissible` refusal — a value the document fixes that the model it names refuses at
    construction — is `CAP-01`'s finding (stage `capability`), with the structural checks
    `NOT_RUN`; so the revision is `INVALID`, as a `conflict` is. `_refused_checks` builds the
    checks of any refusal.

    A revision no binder reads gets `NOT_RUN` checks and a named reason rather than a silent pass
    — a validator that reported `READY_FOR_SIMULATION` because it could not look would be the
    placeholder success the repository's rules forbid.
    """
    report, refusal, pins, fallback, *_ = _analysed(document, surrogates)

    if refusal is not None:
        checks, reason = _refused_checks(refusal)
        return checks, None, reason, fallback

    if report.finding == "UNSUPPORTED":
        detail = report.unsupported[0].detail if report.unsupported else "the trace failed"
        row = report.unsupported[0].row_id if report.unsupported else None
        reason = f"the structural trace could not read row {row!r}: {detail}"
        return (
            [
                Check(
                    id=check_id,
                    stage="structural_analysis",
                    result="NOT_RUN",
                    message=f"not run: {reason}",
                    implicated_objects=() if row is None else (row,),
                )
                for check_id in ("STR-01", "STR-02", "STR-03", "STR-04", "STR-05")
            ],
            None,
            reason,
            fallback,
        )

    # §12.4: the labels do not change the finding; a column a specification pins is named by that
    # specification's id, as the legacy binder's `specification_ids` names its rows.
    checks = [
        replace(
            check,
            implicated_objects=tuple(
                label for item in check.implicated_objects for label in (pins.get(item) or (item,))
            ),
        )
        for check in structural_checks(report)
    ]
    return checks, report.structural_counts, None, fallback


def _refused_checks(refusal: Unbound) -> tuple[list[Check], str]:
    """`_structural`'s checks when a binder refused, and the reason the analysis did not run: a
    `conflict` is `STR-04`'s `FAIL`; an `inadmissible` value is `CAP-01`'s `FAIL` before the
    structural checks; any other refusal (`incomplete`, `unsupported`) leaves them `NOT_RUN`."""
    if refusal.kind == "conflict":
        # A real defect, found before any analysis: two specifications fix one quantity to
        # different values. It is `STR-04`'s finding, reported as one.
        reason = f"the structural analysis did not run: {refusal.detail}"
        return (
            [
                Check(
                    id=check_id,
                    stage="structural_analysis",
                    result="FAIL" if check_id == "STR-04" else "NOT_RUN",
                    message=refusal.detail
                    if check_id == "STR-04"
                    else _not_run(reason, refusal.hint),
                    implicated_objects=refusal.implicated if check_id == "STR-04" else (),
                )
                for check_id in ("STR-01", "STR-02", "STR-03", "STR-04", "STR-05")
            ],
            reason,
        )
    if refusal.kind == "inadmissible":
        # Ruling round 5, S3: the document asks the model it names for a value outside that
        # model's declared domain. A finding about the document, as `DIM-01`'s is.
        reason = f"the structural analysis did not run: {refusal.detail}"
        capability = Check(
            id="CAP-01",
            stage="capability",
            result="FAIL",
            message=refusal.detail,
            implicated_objects=refusal.implicated,
        )
        return (
            [
                capability,
                *(
                    Check(
                        id=check_id,
                        stage="structural_analysis",
                        result="NOT_RUN",
                        message=_not_run(reason, refusal.hint),
                    )
                    for check_id in ("STR-01", "STR-02", "STR-03", "STR-04", "STR-05")
                ),
            ],
            reason,
        )
    reason = (
        f"the revision is incomplete: {refusal.detail}"
        if refusal.kind == "incomplete"
        else f"this revision cannot be analysed by T01's binding: {refusal.detail}"
    )
    return (
        [
            Check(
                id=check_id,
                stage="structural_analysis",
                result="NOT_RUN",
                message=_not_run(reason, refusal.hint),
                implicated_objects=refusal.implicated,
            )
            for check_id in ("STR-01", "STR-02", "STR-03", "STR-04", "STR-05")
        ],
        reason,
    )


def structural_checks(report: Any) -> list[Check]:
    """`STR-01`..`STR-06` from a `StructuralReport` (T01 §12.3).

    Separated from `_structural` so that a check reachable only by a synthetic declaration — the
    `STR-06` warning, which no registered revision provokes — can still be exercised by a test
    rather than recorded as untested (M5(b) of the Fable review of T01).

    One helper per check, in rule order: `_check_rank` (`STR-01`), `_check_under_specification`
    (`STR-02`), `_check_over_specification` (`STR-03`), `_check_conflicts` (`STR-04`),
    `_block_metrics` (`STR-05`) and, when the report has uncertified affine rows,
    `_check_uncertified_rows` (`STR-06`).
    """
    from openflowsheet.application.binding import instance_named

    counts = report.structural_counts
    assert counts is not None
    # T08 D1: a message names what the user wrote. `over_specified_units` holds the declaration's
    # unit ids (the legacy binder's `U-HEAT`; T01's registered field, unchanged); each is named by
    # the revision instance that authored it, as `implicated_objects` already is. The T08 review's
    # §3.3 extends the rule to `STR-04`'s row ids and `STR-05`'s units, through one helper.
    instance_of = {entry.unit_id: entry.instance_id for entry in report.unit_degrees_of_freedom}

    def named(identifiers: Sequence[str]) -> list[str]:
        return [instance_named(identifier, instance_of) for identifier in identifiers]

    over_specified = named(report.over_specified_units)
    checks = [
        _check_rank(report, counts),
        _check_under_specification(report),
        _check_over_specification(report, over_specified),
        _check_conflicts(report, named, instance_of),
        _block_metrics(report, named),
    ]
    if report.uncertified_affine_rows:
        checks.append(_check_uncertified_rows(report))
    return checks


def _check_rank(report: Any, counts: Mapping[str, int]) -> Check:
    """`STR-01`: the finding, the equation and free-variable counts, the structural rank and the
    declared incidences, with statements S1 to S3. Always a `PASS`."""
    from openflowsheet.graph.report import STATEMENTS

    return Check(
        id="STR-01",
        stage="structural_analysis",
        result="PASS",
        message=(
            f"{report.finding}: {counts['equations']} equations over "
            f"{counts['free_variables']} free variables, structural rank {counts['matched']}, "
            f"{report.nnz} declared incidences. {STATEMENTS['S1']} {STATEMENTS['S2']} "
            f"{STATEMENTS['S3']}"
        ),
    )


def _check_under_specification(report: Any) -> Check:
    """`STR-02`: a `FAIL` with the deficit and statement S4, implicating the under-determined
    columns after certified redundancy, when the deficit is not zero."""
    from openflowsheet.graph.report import STATEMENTS

    return Check(
        id="STR-02",
        stage="structural_analysis",
        result="PASS" if report.deficit == 0 else "FAIL",
        message=(
            "no structural under-specification"
            if report.deficit == 0
            else (f"STRUCTURAL_UNDER_SPECIFICATION: deficit {report.deficit}. {STATEMENTS['S4']}")
        ),
        implicated_objects=(
            ()
            if report.deficit == 0
            else report.dm_after_certificates.under_cols
            if report.dm_after_certificates is not None
            else ()
        ),
    )


def _check_over_specification(report: Any, over_specified: list[str]) -> Check:
    """`STR-03`: a `FAIL` with the excess, the over-specified units (`over_specified`, named by
    their revision instances), the candidate specifications and statements S4 and S5 when the
    excess is not zero."""
    from openflowsheet.graph.report import STATEMENTS

    return Check(
        id="STR-03",
        stage="structural_analysis",
        result="PASS" if report.excess == 0 else "FAIL",
        message=(
            "no structural over-specification after certified redundancy"
            if report.excess == 0
            else (
                f"STRUCTURAL_OVER_SPECIFICATION: excess {report.excess}; "
                f"over-specified units {over_specified}; candidate "
                f"specifications {list(report.candidate_specifications)}. "
                f"{STATEMENTS['S4']} {STATEMENTS['S5']}"
            )
        ),
        implicated_objects=() if report.excess == 0 else report.implicated_objects,
    )


def _check_conflicts(
    report: Any, named: Callable[[Sequence[str]], list[str]], instance_of: Mapping[str, str]
) -> Check:
    """`STR-04`: the certified redundant rows with statement S6, or a `FAIL` naming each
    conflicting row (by its revision instance, `instance_of`) and the rows it repeats (`named`).
    """
    from openflowsheet.application.binding import instance_named
    from openflowsheet.graph.report import STATEMENTS

    return Check(
        id="STR-04",
        stage="structural_analysis",
        result="PASS" if not report.conflicts else "FAIL",
        message=(
            f"{len(report.certificates)} certified redundant rows, all consistent. "
            f"{STATEMENTS['S6']}"
            if not report.conflicts
            else (
                "SPECIFICATION_CONFLICT: "
                + "; ".join(
                    f"{instance_named(entry.row_id, instance_of)} repeats "
                    f"{named([name for name, _ in entry.equals])} but "
                    f"disagrees by {entry.constant_mismatch:g}, beyond {entry.tolerance:g}"
                    for entry in report.conflicts
                )
            )
        ),
        implicated_objects=() if not report.conflicts else report.implicated_objects,
    )


def _block_metrics(report: Any, named: Callable[[Sequence[str]], list[str]]) -> Check:
    """`STR-05`: the block-triangular form and the tear. Informational; it never fails.

    T08 D1, extended to `STR-05` (Frank, 2026-09-29, Q-P1-2): a loop's units and the attempt
    signature are named by the revision instances that authored them (`named`, as `STR-03`'s
    over-specified units are), not by the declaration's unit ids.

    A declaration that is not structurally closed has no square system to decompose, so this
    reports `NOT_RUN` with that as the reason rather than a partial decomposition of something
    that does not decompose (T01 §7.1).
    """
    form, tear = report.block_triangular_form, report.tear
    if form is None:
        return Check(
            id="STR-05",
            stage="structural_analysis",
            result="NOT_RUN",
            message=(
                f"not run: the block-triangular form and the tear are defined on a structurally "
                f"closed system, and the finding is {report.finding}"
            ),
        )
    largest = max(form.block_sizes_sorted) if form.block_sizes_sorted else 0
    total = sum(form.block_sizes_sorted)
    loops = () if tear is None else tear.loops
    torn = "; ".join(
        f"loop {named(loop.units)} torn at {loop.chosen_stream} "
        f"({len(loop.tear_variables)} variables, by {loop.tie_break_used})"
        if loop.chosen_stream is not None
        else f"loop {named(loop.units)}: {loop.unsupported}"
        for loop in loops
    )
    return Check(
        id="STR-05",
        stage="structural_analysis",
        result="PASS",
        message=(
            f"{form.block_count} blocks, largest {largest}/{total}; "
            + (torn or "no process loop")
            + (
                ""
                if tear is None
                else f"; inner {len(tear.inner_rows)}x{len(tear.inner_variables)}, "
                f"attempt signature {named(tear.signature_units)}"
            )
        ),
    )


def _check_uncertified_rows(report: Any) -> Check:
    """`STR-06`: a `WARN` naming the affine rows the certification policy does not read; they are
    retained, neither certified nor discarded."""
    return Check(
        id="STR-06",
        stage="structural_analysis",
        result="WARN",
        message=(
            "consistency not established for affine rows this policy does not read: "
            f"{list(report.uncertified_affine_rows)}. They are retained, not certified "
            "and not discarded"
        ),
        implicated_objects=report.uncertified_affine_rows,
    )


def _connectivity(
    instances: Sequence[Mapping[str, Any]], connections: Sequence[Mapping[str, Any]]
) -> list[Check]:
    known = {str(instance.get("id")) for instance in instances}
    dangling: list[str] = []
    for connection in connections:
        for end in ("from", "to"):
            reference = connection.get(end)
            target = reference.get("instance") if isinstance(reference, Mapping) else reference
            if target is not None and str(target) not in known:
                dangling.append(f"{connection.get('id', '?')}.{end} -> {target}")
    return [
        Check(
            id="GRAPH-02",
            stage="graph_connectivity",
            result="PASS" if not dangling else "FAIL",
            message=(
                f"{len(connections)} connections resolve"
                if not dangling
                else f"dangling references: {dangling}"
            ),
            implicated_objects=tuple(dangling),
        )
    ]


def _dimensions(
    components: Sequence[str],
    instances: Sequence[Mapping[str, Any]],
    specifications: Sequence[Mapping[str, Any]],
    molecular_weights: Mapping[str, float],
) -> Check:
    """`DIM-01` (ADR 0016; T06 spec §8.5, reader R4; register R-077): `unit-conversion-v2`
    applied to every specification value and, through R6, to every instance parameter.

    A unit `unit-conversion-v2` does not convert for its target is a defect found, `FAIL` and
    `INVALID`, not R-022's "cannot read". The codes are the revision binding's, which both
    bindings also refuse with. A specification whose component is outside the component set is
    not judged: `COMP-03` fails it, and the unit never changes the diagnosis of a component error
    (ADR 0016 D5); the message says which were skipped. Specifications are judged first, in
    document order, then parameters by instance declaration order and, within an instance, by
    parameter name in code-point order (ADR 0016 D6): `_judged_specifications`, then
    `_judged_parameters`. `_dimensions_check` then builds the check from what was judged.
    """
    specification_conversions, specification_refusals, skipped = _judged_specifications(
        components, specifications, molecular_weights
    )
    parameter_conversions, parameter_refusals = _judged_parameters(instances, molecular_weights)
    return _dimensions_check(
        specification_conversions + parameter_conversions,
        specification_refusals + parameter_refusals,
        skipped,
    )


def _judged_specifications(
    components: Sequence[str],
    specifications: Sequence[Mapping[str, Any]],
    molecular_weights: Mapping[str, float],
) -> tuple[list[UnitConversion], list[tuple[str, str]], list[str]]:
    """`_dimensions`' first phase: every specification value, in document order, through
    `unit-conversion-v2`. Returns the conversions, the refusals as `(specification id, code with
    hint)`, and the ids of specifications skipped for a component outside `components`."""
    from openflowsheet.models.revision_flowsheet import RevisionError, convert_specification
    from openflowsheet.units import read_number

    conversions: list[UnitConversion] = []
    refusals: list[tuple[str, str]] = []
    skipped: list[str] = []
    for entry in specifications:
        name = str(entry.get("id", ""))
        component = (entry.get("target") or {}).get("component")
        if component is not None and component not in components:
            skipped.append(name)
            continue
        raw = entry.get("value")
        # A value that is not a number is not a unit's fault; the binding refuses it on its own
        # code. Its unit and kind are still judged.
        value = read_number(raw)
        try:
            _, conversion = convert_specification(entry, value, molecular_weights)
        except RevisionError as error:
            refusals.append((name, _code_with_hint(error)))
            continue
        if conversion is not None:
            conversions.append(conversion)
    return conversions, refusals, skipped


def _judged_parameters(
    instances: Sequence[Mapping[str, Any]], molecular_weights: Mapping[str, float]
) -> tuple[list[UnitConversion], list[tuple[str, str]]]:
    """`_dimensions`' second phase: every instance parameter through R6, by instance declaration
    order and, within an instance, by parameter name in code-point order. Returns the
    conversions and the refusals as `(<instance>.<parameter>, code with hint)`."""
    from openflowsheet.models.revision_flowsheet import RevisionError, read_parameter

    conversions: list[UnitConversion] = []
    refusals: list[tuple[str, str]] = []
    for instance in instances:
        unit = str(instance.get("id", ""))
        parameters = instance.get("parameters") or {}
        for parameter in sorted(str(name) for name in parameters):
            try:
                _, conversion = read_parameter(
                    unit, parameter, parameters[parameter], molecular_weights
                )
            except RevisionError as error:
                refusals.append((f"{unit}.{parameter}", _code_with_hint(error)))
                continue
            if conversion is not None:
                conversions.append(conversion)
    return conversions, refusals


def _code_with_hint(error: RevisionError) -> str:
    """The code, then its hint (ruling round 6, B2), bounded as an `Unbound`'s is."""
    from openflowsheet.application.binding_common import HINT_LIMIT
    from openflowsheet.application.projection import bound_text

    if error.hint is None:
        return error.code
    return f"{error.code}. {bound_text(error.hint, HINT_LIMIT)}"


def _dimensions_check(
    conversions: Sequence[UnitConversion],
    refusals: Sequence[tuple[str, str]],
    skipped: Sequence[str],
) -> Check:
    """`DIM-01` from what `_dimensions` judged: `FAIL` with every refusal's code and its name
    (`refusals`, as `(name, code)`), else `PASS` naming every conversion (or that there was none),
    and the specifications not judged for a component outside the set (`skipped`)."""
    from openflowsheet.units import UNIT_CONVERSION_ID

    if refusals:
        return Check(
            id="DIM-01",
            stage="dimensions",
            result="FAIL",
            message="; ".join(code for _, code in refusals),
            implicated_objects=tuple(name for name, _ in refusals),
        )
    unjudged = (
        f"; not judged for a component outside the set: {', '.join(skipped)}" if skipped else ""
    )
    if not conversions:
        return Check(
            id="DIM-01",
            stage="dimensions",
            result="PASS",
            message=(
                "every judged specification and parameter is in its kind's internal SI unit"
                + unjudged
                if skipped
                else "every specification and parameter is in its kind's internal SI unit"
            ),
        )
    return Check(
        id="DIM-01",
        stage="dimensions",
        result="PASS",
        message=f"converted by {UNIT_CONVERSION_ID}: "
        + "; ".join(
            f"{c.input_id} {c.value!r} {c.unit} -> {c.si_value!r} {c.si_unit}"
            + (f" (M_{c.component} = {c.molar_mass!r} kg/mol)" if c.rule == "mass_to_molar" else "")
            for c in conversions
        )
        + unjudged,
        implicated_objects=tuple(c.input_id for c in conversions),
    )


#: The parameter families keyed by component id (`nu.<c>`, `conversion.<c>`, `split.<c>`).
_COMPONENT_KEYED_PARAMETERS: Final[frozenset[str]] = frozenset({"nu", "conversion", "split"})


def _component_references(
    components: Sequence[str],
    instances: Sequence[Mapping[str, Any]],
    specifications: Sequence[Mapping[str, Any]],
) -> Check:
    """`COMP-03` (T06 spec §8.5, register R-071): every specification's `target.component`, and
    every component-keyed parameter name — declared on an instance or pinned through a
    specification's `parameters.<name>` path — names a member of the component set.

    The unknown references are the instances' (`_unknown_instance_components`) followed by the
    specifications' (`_unknown_specification_components`), each in document order."""
    unknown = _unknown_instance_components(components, instances)
    unknown += _unknown_specification_components(components, specifications)

    return Check(
        id="COMP-03",
        stage="component_reference_compatibility",
        result="FAIL" if unknown else "PASS",
        message=(
            "; ".join(
                f"{name} names component {component!r}, which is not in the component set "
                f"{list(components)}"
                for name, component in unknown
            )
            if unknown
            else f"every component reference names a member of the component set {list(components)}"
        ),
        implicated_objects=tuple(name for name, _ in unknown),
    )


def _unknown_instance_components(
    components: Sequence[str], instances: Sequence[Mapping[str, Any]]
) -> list[tuple[str, str]]:
    """`COMP-03`'s instance half: `(<unit>.<parameter>, component)` for every component-keyed
    parameter declared on an instance whose component is not in `components`, in instance and
    then parameter order."""
    unknown: list[tuple[str, str]] = []
    for instance in instances:
        unit = str(instance.get("id", ""))
        for parameter in instance.get("parameters") or {}:
            component = _outside_component(str(parameter), components)
            if component is not None:
                unknown.append((f"{unit}.{parameter}", component))
    return unknown


def _unknown_specification_components(
    components: Sequence[str], specifications: Sequence[Mapping[str, Any]]
) -> list[tuple[str, str]]:
    """`COMP-03`'s specification half: `(<specification id>, component)` for every specification
    whose `target.component` is not in `components`, or else whose `parameters.<name>` target
    path names a component-keyed parameter outside it; in specification order."""
    unknown: list[tuple[str, str]] = []
    for entry in specifications:
        name = str(entry.get("id", ""))
        target = entry.get("target") or {}
        component = target.get("component")
        if component is not None and component not in components:
            unknown.append((name, str(component)))
            continue
        path = str(target.get("path", ""))
        if path.startswith("parameters."):
            named = _outside_component(path.removeprefix("parameters."), components)
            if named is not None:
                unknown.append((name, named))
    return unknown


def _outside_component(parameter: str, components: Sequence[str]) -> str | None:
    """The component a component-keyed parameter name (`nu.<c>`, `conversion.<c>`, `split.<c>`)
    names when it is not in `components`; `None` for any other name, a family with no component
    part, or a member of `components`."""
    family, _, component = parameter.partition(".")
    if family in _COMPONENT_KEYED_PARAMETERS and component and component not in components:
        return component
    return None


def _components(
    document: Mapping[str, Any],
    instances: Sequence[Mapping[str, Any]],
    basis_error: Exception | None = None,
) -> list[Check]:
    component_set = document.get("component_set") or {}
    components = list(component_set.get("components") or [])
    specifications = list(document.get("specifications") or [])
    record_check = Check(
        id="COMP-02",
        stage="component_reference_compatibility",
        result="PASS" if component_set.get("record_source") else "FAIL",
        message=str(component_set.get("record_source") or "no record source declared"),
    )
    if basis_error is not None:
        code = getattr(basis_error, "code", str(basis_error))
        hint = getattr(basis_error, "hint", None)
        record_check = replace(
            record_check,
            result="FAIL",
            message=f"{record_check.message}: {code}" + (f" ({hint})" if hint else ""),
        )
    return [
        Check(
            id="COMP-01",
            stage="component_reference_compatibility",
            result="PASS" if components else "FAIL",
            message=f"{len(components)} components: {components}" if components else "none",
        ),
        record_check,
        _component_references(components, instances, specifications),
    ]


def _specification_readiness(
    specifications: Sequence[Mapping[str, Any]],
) -> tuple[Check, ValidationStatus]:
    """`validate`'s `COND-01` check and the status it implies before the structural findings: a
    `WARN` and `DRAFT` when the revision declares no specifications, else a `PASS` and
    `READY_FOR_SIMULATION`."""
    if not specifications:
        return (
            Check(
                id="COND-01",
                stage="conditional_classification",
                result="WARN",
                message="no specifications; the system is under-determined and this is a draft",
            ),
            "DRAFT",
        )
    return (
        Check(
            id="COND-01",
            stage="conditional_classification",
            result="PASS",
            message=f"{len(specifications)} specifications declared",
        ),
        "READY_FOR_SIMULATION",
    )
