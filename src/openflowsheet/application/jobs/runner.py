"""The operation bodies of a job: `solve`, `reproduce`, `experiment` and `surrogate_study` (T07
design note §5.4, §6.2–§6.4, §8; M02 design note §3.5; M04 spec §10.3).

`execute(context, job, check=…, cancel=…)` runs one job's operation and returns its
`WorkerResult` — the termination the owner turns into the one `ended` event (§6.2: a body never
writes `ended`). Along the way it writes the job's `progress` and `output` events, fenced on its
owner (§9.3), and the files its outputs name. It is the same code under every executor: inline
here (W4a) and in a spawned worker (W4c).

**Stages (§6.4).** Progress is emitted at the *start* of each stage with `completed` = the stage's
index in the operation's fixed list, so the counts are deterministic and a skipped stage emits
nothing. `solve`: `resolve` (the request against the stored revision: the route, the effective
solve and check policies), `bind` (the route's binder, afresh for this run), `plan`, `solve`,
`verify`, `bundle` — the last four called back from `revision_run.run_revision_session`, the same
function a direct caller uses, so a job's bundle *is* that function's bundle (gate G6).
`reproduce`: `integrity`, `rerun` (only when `rerun`), `compare`. `experiment`: `resolve` (the
variant and the inlet), `evaluate` (`adapters.experiments`' runner: key, lock, cache, attempts,
records), `record` (the outputs). `surrogate_study`: `resolve` (the variant), `study`
(`studies.surrogate.study.run_study`: the plan, the budget, the experiments one by one, the
evidence), `record` (the manifest and the evidence). `optimize` (OPT design §4.10): `resolve`,
`starts` (one progress event per start, `starts:<k>`), `optimize` (`optimize:<k>`), `record`.
`run` (ADR 0066 D11): `resolve` (the run kind's route), `run` (the route, its progress in time).

**Optimisations (ADR 0071, OPT design §4.10).** An `optimize` job calls
`studies.nlp.revision.optimize_revision` — the library entry, so the job's record is that
function's (G12) — with the record directory `<job dir>/optimization`. It ends `completed`
whatever the report's status, its answer the report (`job_result.optimization`); its outputs are
the report and then the manifest, and every other record file is an artifact of the job
(`<job_id>:optimization/<path>`, each start's and re-solve's bundle registered as a bundle). The
interruption check also runs in every Ipopt iteration; an interrupted job keeps the files it wrote
as artifacts and outputs nothing.

**Experiments (ADR 0033 D9, M02 design note §3.5).** An `experiment` job evaluates one request and
ends `completed` whatever the experiment's outcome — a refusal or a transient failure is a result,
recorded; `failed` is kept for a defect. Its outputs are the records it wrote, as the store's sink
registered them — the request, the attempts, the result, or a cache hit's row whose parent is the
producing result — and, for a deterministic outcome it did not write (a bypassed repeat), the
producing result's row. The body is read here and by the runner only: nothing in it reaches a
solve (R-235). Its property calls are its own and unmetered (R-233).

**Surrogate studies (ADR 0037 D6, M04 spec §10.3).** A `surrogate_study` ends `completed`
whatever its verdict, with its answer (`job_result.surrogate_study`) in `worker_result.study`. Its
outputs are the manifest and then the evidence that names it (none for a budget refusal; spec §18
A1.4); its experiment records are artifacts of the job, not outputs. A cancellation recorded by
another caller is honoured between experiments. A cancelled study keeps its records; a new job
re-reads them through the cache.

**Interruption (§8.1).** `check` raises `JobInterrupted` once cancellation is requested or the
wall-time deadline has passed; it runs at every `Trace.record` (installed by the executor) and at
every stage boundary here. An interrupted solve writes `partial-solve-events.json` — the events its
trace holds, if any — and **nothing else**: no certificate, no failure bundle, no solver outcome,
even when the interruption came at `verify` or `bundle`. A cancellation another caller recorded in
the store reaches the body at its next stage boundary.

**Outputs (§5.4).** A written solve bundle gives exactly three outputs, in order: the certificate
xor the failure bundle, the run manifest, the bundle. Every file of a bundle is registered as the
artifact `<bundle id>/<file>` with its kind, and only those three are outputs. A job's bundle id is
`<job_id>:bundle` (a solve) or `<job_id>:rerun` (a reproduce's rerun, §12.3), as an import's is
`import-<ordinal>:bundle`; a job's other files are `<job_id>:<file>`.

**Typed ends without a bundle (§12.3).** A record with no registered bundle mapping
(`RunUnsupportedError`) ends `failed(operation_error)` with `unsupported(<code>)`; a
`VerifierError` or the region's `AdmissibilityRefusal` (ADR 0076 I-15) ends
`failed(verifier_refused)`; a judged state that is not the certificate's ends
`failed(operation_error)` with `internal_error(solution_state_mismatch)`. None writes a bundle.

**`retryable` (§5.8 as amended by ruling round 4, W4c-Q2).** On an error recorded on a job it
means that a *new* job for the same request may succeed with nothing changed; re-submitting the
same key returns this job whatever the flag says. Every error a body returns here —
`operation_error` with any code, and `verifier_refused` — is `retryable: false`. The executor's
own ends (`jobs.executor`) carry the transient cases.
"""

from __future__ import annotations

import json
import logging
import sqlite3
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path
from typing import Any, Final, Self

from openflowsheet.adapters import variants
from openflowsheet.adapters.experiments.runner import ExperimentRunner
from openflowsheet.adapters.experiments.store import ArtifactSink, ExperimentStore
from openflowsheet.application import solve_policy_registry
from openflowsheet.application.admission import (
    resolve_policies,
    stored_surrogate_manifests,
    surrogate_resolver,
    v2_compiled_request_refusal,
)
from openflowsheet.application.coupled_run import (
    COUPLING_NAME,
    CoupledStart,
    LiveExperiments,
    external_starts,
    external_units,
    iterate_start,
    job_coupling_start,
    unit_variant,
)
from openflowsheet.application.errors import ApiError, ApiErrorCode, ApplicationError
from openflowsheet.application.job_records import ArtifactRef, Job, JobEnding, Progress
from openflowsheet.application.job_requests import (
    ExperimentBody,
    OptimizeBody,
    ReproduceBody,
    RunBody,
    SolveBody,
    SurrogateStudyBody,
    WarmStartDeclaration,
)
from openflowsheet.application.jobs.artifact_rows import KIND_OF_FILE, bundle_rows
from openflowsheet.application.jobs.interrupt import CancelReason, JobInterrupted
from openflowsheet.application.jobs.model import (
    ARTIFACT_FILE_NAMES,
    EndingReason,
    Interruption,
    TerminalStatus,
)
from openflowsheet.application.jobs.run_host import JobRunHost
from openflowsheet.application.model_builders import SurrogateResolver
from openflowsheet.application.revision_binding import RevisionBinding
from openflowsheet.application.revision_continuation import (
    ContinuationSource,
    continues_revisions,
    find_source,
)
from openflowsheet.application.revision_replay import reproduce_bundle
from openflowsheet.application.revision_routes import REVISION_ROUTES
from openflowsheet.application.revision_run import (
    Route,
    RunUnsupportedError,
    SolutionStateMismatchError,
    bind_route,
    run_revision_session,
    run_v2_compiled_session,
    select_solve_route,
)
from openflowsheet.application.store import JOBS_DIR, ProjectStore
from openflowsheet.application.store_records import ArtifactRow, ArtifactTableSink
from openflowsheet.application.v2_templates import stored_revision
from openflowsheet.canonical import canonical_json, file_sha256
from openflowsheet.compiled import EvaluationContext
from openflowsheet.models.lifted import AdmissibilityRefusal
from openflowsheet.models.revision_flowsheet import lowered_document
from openflowsheet.numerics.solve_record import SolvePolicy, Trace
from openflowsheet.orchestrator.policy_validation import is_project_policy_id
from openflowsheet.orchestrator.warm_start import EXPLICIT, WARM_START_SOURCE, WarmStartCandidate
from openflowsheet.records.stack import INSTALLATION_LEGACY, StoreStack
from openflowsheet.records.store import RecordStore
from openflowsheet.registry import FactoryRefusedError
from openflowsheet.run.bundle import MANIFEST_NAME, BundleError, read_artifact
from openflowsheet.run.manifest import RunManifest, policy_sha256
from openflowsheet.runs.route import load_route
from openflowsheet.studies.nlp.replay import is_optimization_record, replay_optimization
from openflowsheet.studies.surrogate.iterations import predecessors as iteration_predecessors
from openflowsheet.studies.surrogate.plan import REGISTERED_PLANS, PlanRefusedError
from openflowsheet.studies.surrogate.study import run_study
from openflowsheet.thermo import StreamState
from openflowsheet.thermo.pr_c1 import PrC1Provider
from openflowsheet.verify.checks import VerifierError
from openflowsheet.verify.verdict import CheckPolicy

__all__ = [
    "EXPERIMENT_STAGES",
    "REPRODUCE_STAGES",
    "SOLVE_STAGES",
    "OPTIMIZE_STAGES",
    "RUN_STAGES",
    "SURROGATE_STUDY_STAGES",
    "RunContext",
    "WorkerResult",
    "bundle_rows",
    "execute",
]

_LOG = logging.getLogger(__name__)

#: The evaluation context of a coupled job's experiments (the provider reads none of it).
COUPLING_CONTEXT: Final[str] = "revision_coupled-experiments"

#: §6.4.
SOLVE_STAGES: Final[tuple[str, ...]] = ("resolve", "bind", "plan", "solve", "verify", "bundle")
REPRODUCE_STAGES: Final[tuple[str, ...]] = ("integrity", "rerun", "compare")
EXPERIMENT_STAGES: Final[tuple[str, ...]] = ("resolve", "evaluate", "record")
SURROGATE_STUDY_STAGES: Final[tuple[str, ...]] = ("resolve", "study", "record")
#: OPT design §4.10; `starts` and `optimize` are emitted once per start, as `<stage>:<k>`.
OPTIMIZE_STAGES: Final[tuple[str, ...]] = ("resolve", "starts", "optimize", "record")
#: ADR 0066 D11: a `run` job's; `run` is emitted again at each progress in time of its route.
RUN_STAGES: Final[tuple[str, ...]] = ("resolve", "run")
#: An `optimize` job's record directory under the job's, and its artifact id prefix.
OPTIMIZATION_DIR: Final[str] = "optimization"
PARTIAL_TRACE: Final[str] = ARTIFACT_FILE_NAMES["partial_solve_trace"] or ""
REPLAY_REPORT: Final[str] = ARTIFACT_FILE_NAMES["replay_report"] or ""
CERTIFICATE: Final[str] = ARTIFACT_FILE_NAMES["solution_certificate"] or ""
FAILURE: Final[str] = ARTIFACT_FILE_NAMES["failure_bundle"] or ""
MANIFEST_FILE: Final[str] = ARTIFACT_FILE_NAMES["surrogate_manifest"] or ""
EVIDENCE_FILE: Final[str] = ARTIFACT_FILE_NAMES["model_evidence"] or ""
REPORT_FILE: Final[str] = ARTIFACT_FILE_NAMES["optimization_report"] or ""
OPT_MANIFEST_FILE: Final[str] = ARTIFACT_FILE_NAMES["optimization_manifest"] or ""
#: OPT design §4.8: the kind of each record member outside its bundles (the base revision's
#: copy is a `revision_document`, whose bundle file name is `revision.json`).
OPTIMIZATION_KIND_OF_FILE: Final[Mapping[str, str]] = {
    **{
        name: kind
        for kind in (
            "optimization_request",
            "optimization_report",
            "optimization_manifest",
            "optimizer_record",
            "candidate_revision",
            "candidate_verification",
        )
        if (name := ARTIFACT_FILE_NAMES[kind]) is not None
    },
    "revision-document.json": "revision_document",
}


def record_stack(directory: Path | None, store: ProjectStore | None = None) -> StoreStack:
    """D8's stack of a project: its `<directory>/records/` store, opened at its first operation
    (never at project open), or an in-memory store for an in-memory project; then the legacy
    store. With the project's `store`, also its v2 revisions, read as templates (ADR 0065 D13)."""
    project = RecordStore.in_memory() if directory is None else RecordStore.at(directory)
    revisions = None if store is None else partial(stored_revision, store)
    return StoreStack(project, INSTALLATION_LEGACY, revisions)


@dataclass(frozen=True)
class RunContext:
    """Where a job runs: the project's store, the root its files live under, and its owner."""

    store: ProjectStore
    root: Path
    owner_instance: str
    #: The caller's record stack (`ServiceCore.records`) when the job runs in its process; a
    #: worker process opens the project's (`record_stack`).
    records: StoreStack | None = None

    def job_directory(self, job_id: str) -> Path:
        return self.root / JOBS_DIR / job_id

    def record_stack(self) -> StoreStack:
        """The project's record stack, read by a v2-compiled solve and by a reproduce's rerun
        alike (LINE07 SL-18-R §6): one accessor, so the write and the rerun read through the
        same base."""
        if self.records is not None:
            return self.records
        return record_stack(self.store.directory, self.store)


@dataclass(frozen=True)
class WorkerResult:
    """§6.2's `worker_result`: how the body intends the job to end, and — for a solve — the
    resolution and run facts `RunResult` is read from (`run`, `None` before `resolve` ended)."""

    status: TerminalStatus
    reason: EndingReason
    interruption: Interruption | None
    error: ApiError | None
    run: Mapping[str, Any] | None = None
    #: A `surrogate_study` job's answer (M04 spec §10.3), written only when the study ended; the
    #: member is absent from the document otherwise, so the other operations' are unchanged.
    study: Mapping[str, Any] | None = None
    #: A `run` job's answer (ADR 0066 D11), as `study`: `{result, verification_status}`.
    answer: Mapping[str, Any] | None = None

    @property
    def ending(self) -> JobEnding:
        return JobEnding(status=self.status, reason=self.reason, interruption=self.interruption)

    def as_document(self) -> dict[str, Any]:
        document = {
            "status": self.status,
            "reason": self.reason,
            "interruption": self.interruption,
            "error": self.error.as_document() if self.error is not None else None,
            "run": dict(self.run) if self.run is not None else None,
        }
        if self.study is not None:
            document["study"] = dict(self.study)
        if self.answer is not None:
            document["answer"] = dict(self.answer)
        return document

    @classmethod
    def from_document(cls, document: Mapping[str, Any]) -> Self:
        error = document["error"]
        return cls(
            status=document["status"],
            reason=document["reason"],
            interruption=document["interruption"],
            error=ApiError._build(error) if error is not None else None,
            run=document["run"],
            study=document.get("study"),
            answer=document.get("answer"),
        )


def defect_result(error: Exception) -> WorkerResult:
    """An exception that escaped the operation body: `failed`, with no text of it in the error
    (D9 (4): the traceback goes to the log)."""
    store = isinstance(error, sqlite3.Error)
    return WorkerResult(
        status="failed",
        reason="store_error" if store else "operation_error",
        interruption=None,
        error=ApiError(
            code="internal_error",
            message=f"the job runner raised {type(error).__name__}; see the log",
            retryable=store,
            detail={"exception": type(error).__name__},
        ),
    )


def warm_start_candidate(
    context: RunContext, job_id: str, revision_id: str
) -> WarmStartCandidate | None:
    """ADR 0024 D2 (T08 build-first spec §B1): the source-2 candidate of `job_id`, a solve of
    `revision_id`, by `store-latest-verified-lineage-v1`, as the store is when the job starts;
    `None` when there is none. A file that does not parse is a candidate with no document, which
    the orchestrator's `integrity` check rejects. Any principal's job counts: `read` on the
    project covers all its jobs (T07 §10.1; `authz.OPERATION_RIGHTS`)."""
    store = context.store
    with store.reading() as connection:
        found = store.latest_verified_solution(
            connection, store.lineage(connection, revision_id), excluding=job_id
        )
    if found is None:
        return None
    source_job_id, source_revision_id, relpath = found
    try:
        document = json.loads((context.root / relpath).read_bytes())
    except (OSError, ValueError):
        document = None
    return WarmStartCandidate(document, source_job_id, source_revision_id)


def explicit_warm_start_candidate(context: RunContext, job_id: str) -> WarmStartCandidate:
    """ADR 0070 D1–D2 (X02 design note §5.2): the candidate a solve request names by
    `warm_start.job_id` — that solve job's `solution-state.json`, whatever its certificate
    status, with `selection` `explicit-v1`. Admission checked that the job holds one (A1); a
    file that does not parse, or a source no longer found, is a candidate with no document,
    which the orchestrator's `integrity` check rejects (recorded, never a silent cold start)."""
    store = context.store
    with store.reading() as connection:
        found = store.solution_of_job(connection, job_id)
    if found is None:
        return WarmStartCandidate(None, job_id, None, EXPLICIT)
    source_revision_id, relpath = found
    try:
        document = json.loads((context.root / relpath).read_bytes())
    except (OSError, ValueError):
        document = None
    return WarmStartCandidate(document, job_id, source_revision_id, EXPLICIT)


def declared_coupled_start(
    context: RunContext, declaration: WarmStartDeclaration | None, bound: Route
) -> CoupledStart | None:
    """ADR 0070 D2–D3 (X02 design note §5.2): the declared outer start w₀, with its integrity
    outcome. A `coupling` iterate is w₀ on any route (the routes without an outer iteration
    record it rejected); otherwise, on `revision_coupled`, a declared `job_id` gives the last
    iterate of that job's `external-coupling.json`, the sibling of its `solution-state.json`.
    `None` when nothing was declared that the route reads. On `revision_coupled` a `job_id` also
    gives the k = 0 child starts of the start-capable units (ADR 0070 D2, the `external`
    sub-record), from that record's last iterate and the project's profile store."""
    if declaration is None:
        return None
    path: Path | None = None
    job = bound.solve_path == "revision_coupled" and declaration.job_id is not None
    if job:
        assert declaration.job_id is not None
        store = context.store
        with store.reading() as connection:
            found = store.solution_of_job(connection, declaration.job_id)
        path = None if found is None else (context.root / found[1]).with_name(COUPLING_NAME)
    if declaration.coupling is not None:
        start = iterate_start(declaration.coupling)
    elif job:
        start = job_coupling_start(path)
    else:
        return None
    if job:
        assert isinstance(bound.binding, RevisionBinding)
        targets = {unit.unit_id: unit_variant(unit) for unit in external_units(bound.binding)}
        profiles = external_starts(path, targets, ExperimentStore(context.root).profile)
        start = replace(start, profiles=profiles)
    return start


@dataclass
class _SolveState:
    """What a solve's typed end names, as far as the solve got: the run's summary once its
    policies resolved, and the route once selected (then re-bound)."""

    run: dict[str, Any] | None = None
    selected: Route | None = None


@dataclass(frozen=True)
class _Resolved:
    """A solve's `resolve` stage: the revision's document, its surrogates, the route and the
    effective solve and check policies."""

    document: dict[str, Any]
    surrogates: SurrogateResolver
    route: Route
    policy: SolvePolicy
    check_policy: CheckPolicy


class _RecordingSink:
    """An `ArtifactSink` that forwards to the project's and keeps a reference to each record it
    made, in order: an experiment job's outputs (R-237)."""

    def __init__(self, inner: ArtifactSink) -> None:
        self.inner = inner
        self.refs: list[ArtifactRef] = []

    def record(
        self,
        *,
        job_id: str | None,
        kind: str,
        name: str,
        relpath: str,
        sha256: str,
        size_bytes: int,
        parent_artifact_id: str | None,
    ) -> str:
        artifact_id = self.inner.record(
            job_id=job_id,
            kind=kind,
            name=name,
            relpath=relpath,
            sha256=sha256,
            size_bytes=size_bytes,
            parent_artifact_id=parent_artifact_id,
        )
        self.refs.append(ArtifactRef(kind, artifact_id, sha256, size_bytes, name))
        return artifact_id


class _FenceLost(Exception):  # noqa: N818 - a signal inside this module, not an error type
    """The job is no longer running under this owner (§9.3): stop writing at once."""


def _error(code: ApiErrorCode, message: str, **detail: Any) -> ApiError:
    return ApiError(code=code, message=message, retryable=False, detail=detail)


def _failed(
    error: ApiError, run: Mapping[str, Any] | None, reason: EndingReason = "operation_error"
) -> WorkerResult:
    return WorkerResult(status="failed", reason=reason, interruption=None, error=error, run=run)


def _project_policies(
    store: ProjectStore, root: Path, policy_id: str
) -> Mapping[str, SolvePolicy] | WorkerResult:
    """ADR 0078 D4.6: the project's registered solve policies for re-resolving `policy_id` at
    the `resolve` stage (read only for a project policy's id), or the job's end `store_error`
    when a registration is damaged."""
    if not is_project_policy_id(policy_id):
        return {}
    try:
        return solve_policy_registry.load(store, root)
    except solve_policy_registry.SolvePolicyStoreError as error:
        return _failed(_error("internal_error", str(error)), None, "store_error")


def _policies(
    store: ProjectStore, root: Path, route: Route, body: SolveBody
) -> tuple[SolvePolicy, CheckPolicy] | WorkerResult:
    """A solve's effective solve and check policies on `route`, re-resolved at the `resolve`
    stage (a project policy read from the store, ADR 0078 D4.6), or the job's end."""
    project = _project_policies(store, root, body.policy_id)
    if isinstance(project, WorkerResult):
        return project
    resolved = resolve_policies(route, body, project)
    return _failed(resolved, None) if isinstance(resolved, ApiError) else resolved


def _weakening_refused(check_policy: CheckPolicy) -> ApiError | None:
    """Ruling round 1 R5: the worker's own assertion that nothing loosens verification; the
    refusal, or `None`."""
    if not check_policy.relaxations():
        return None
    kinds = sorted(item.detail["check"] for item in check_policy.relaxations())
    return _error(
        "verification_weakening_refused",
        f"verification_weakening_refused({','.join(kinds)})",
        kind=kinds[0],
    )


def _interrupted(interrupted: JobInterrupted, run: Mapping[str, Any] | None) -> WorkerResult:
    """§8.1: a cooperative stop is `timed_out` for the deadline, `cancelled` otherwise."""
    status: TerminalStatus = (
        "timed_out" if interrupted.reason == "wall_time_exhausted" else "cancelled"
    )
    return WorkerResult(
        status=status, reason=interrupted.reason, interruption="cooperative", error=None, run=run
    )


#: The errors `_typed_end` ends a job on, each with its registered typed failure.
_TYPED_ENDS = (
    RunUnsupportedError,
    VerifierError,
    AdmissibilityRefusal,
    SolutionStateMismatchError,
)


def _typed_end(
    error: Exception, run: Mapping[str, Any] | None, route: Route | None = None
) -> WorkerResult:
    """§12.3's typed ends without a bundle, shared by both operations. A solve's end names the
    route it ran on, `detail.solve_path` and `detail.route_reason` (ruling round 6, B1 item 4):
    no bundle carries them on these ends."""
    where: dict[str, Any] = (
        {} if route is None else {"solve_path": route.solve_path, "route_reason": route.reason}
    )
    if isinstance(error, RunUnsupportedError):
        # W3-Q1: a record with no registered mapping is `unsupported(<code>)`, never a bundle.
        detail = {**error.detail, "reason": error.code, **where}
        return _failed(_error("unsupported", error.code, **detail), run)
    if isinstance(error, VerifierError | AdmissibilityRefusal):
        # The verifier, or the region's admissibility test, refused to judge; its text may carry
        # revision ids, so it goes to the log only (D9 (4)).
        _LOG.warning("verifier refused: %s", error)
        return _failed(
            _error("unsupported", "verifier_refused", exception=type(error).__name__, **where),
            run,
            "verifier_refused",
        )
    assert isinstance(error, SolutionStateMismatchError)
    # Ruling round 2 F1.1: a producer defect, escalated to the design lane; no bundle.
    return _failed(_error("internal_error", error.code, reason=error.code, **where), run)


class _Body:
    """One job's operation body: its stage boundaries, its fenced events and its files."""

    def __init__(
        self,
        context: RunContext,
        job: Job,
        check: Callable[[], None],
        cancel: Callable[[CancelReason], None],
        on_stage: Callable[[str], None] | None = None,
    ) -> None:
        self.context = context
        self.job = job
        self.check = check
        self.cancel = cancel
        self.on_stage = on_stage
        self.directory = context.job_directory(job.job_id)
        self.stages: tuple[str, ...] = ()

    # -- events -------------------------------------------------------------------------------

    def at(self, stage: str) -> None:
        """A stage boundary (§6.4, §8.1): the executor's `on_stage` (a worker's test hook, §15
        W4c), then honour a cancellation recorded in the store, check, and emit the stage's
        progress."""
        if self.on_stage is not None:
            self.on_stage(stage)
        self._honour_interruption()
        self._emit(
            progress=Progress(
                completed=self.stages.index(stage), total=len(self.stages), stage=stage
            )
        )

    def _honour_interruption(self) -> None:
        """Raise `JobInterrupted` for a cancellation recorded in the store, a signalled one, or
        a passed deadline."""
        if self.context.store.cancel_requested(self.job.job_id):
            self.cancel("cancel_requested")
        self.check()

    def _emit(self, *, progress: Progress | None = None, output: ArtifactRef | None = None) -> None:
        written = self.context.store.append_job_event(
            self.job.job_id,
            owner_instance=self.context.owner_instance,
            progress=progress,
            output=output,
        )
        if not written:
            raise _FenceLost(self.job.job_id)

    def _register(self, rows: list[ArtifactRow]) -> None:
        store = self.context.store
        with store.writing() as connection:
            store.register_artifacts(connection, rows)

    def _file_output(self, name: str, document: Any) -> ArtifactRow:
        """Write one of the job's own files, register it as `<job_id>:<name>` and emit it."""
        self.directory.mkdir(parents=True, exist_ok=True)
        path = self.directory / name
        path.write_bytes(canonical_json(document))
        row = ArtifactRow(
            artifact_id=f"{self.job.job_id}:{name}",
            job_id=self.job.job_id,
            kind=KIND_OF_FILE[name],
            name=name,
            sha256=file_sha256(path),
            size_bytes=path.stat().st_size,
            relpath=path.relative_to(self.context.root).as_posix(),
        )
        self._emit_row(row)
        return row

    def _bundle(self, directory: Path, bundle_id: str) -> tuple[ArtifactRow, list[ArtifactRow]]:
        bundle, members = bundle_rows(
            self.context.root, directory, bundle_id, self.job.job_id, producer=True
        )
        self._register([bundle, *members])
        return bundle, members

    def partial_trace(self, trace: Trace) -> None:
        """§8.1: the events recorded so far, as `partial-solve-events.json`, if there are any."""
        if len(trace.events) > 0:
            self._file_output(PARTIAL_TRACE, [event.as_document() for event in trace.events])

    # -- solve --------------------------------------------------------------------------------

    def solve(self) -> WorkerResult:
        """Run a solve job: resolve and bind its route, then the start sources (`_warm_start`,
        `declared_coupled_start`, `_continuation`) and the experiments (`_experiments`), the
        session, and the bundle (`_bundled_end`); a typed error ends it typed."""
        body = self.job.request.body
        assert isinstance(body, SolveBody)
        self.stages = SOLVE_STAGES
        store = self.context.store
        trace = Trace()
        #: The run's summary and the route the solve runs on, as far as it got: named by a
        #: typed end.
        state = _SolveState()
        #: `revision_coupled`'s experiment records, emitted as outputs as they are written (M02
        #: design note §4.4).
        sink = _RecordingSink(ArtifactTableSink(store))
        emitted = 0
        #: MSG §4.6: the failure bundle's sidecar, if the run wrote one (`run["diagnosis"]`).
        diagnoses: list[dict[str, Any]] = []

        def emit_records() -> None:
            nonlocal emitted
            for ref in sink.refs[emitted:]:
                self._emit(output=ref)
            emitted = len(sink.refs)

        try:
            resolved = self._resolve(body, state)
            if isinstance(resolved, WorkerResult):
                return resolved
            document, surrogates, policy = resolved.document, resolved.surrogates, resolved.policy
            self.at("bind")
            bound = bind_route(
                resolved.route.solve_path,
                document,
                surrogates=surrogates,
                records=self.context.record_stack(),
            )
            if not isinstance(bound, Route):
                return _failed(
                    _error(
                        "revision_unsupported",
                        f"route {resolved.route.solve_path} no longer binds revision "
                        f"{body.revision_id!r}",
                        unbound=f"{bound.kind}({bound.detail})",
                    ),
                    state.run,
                )
            state.selected = bound
            directory = self.directory / "bundle"
            manifest: RunManifest
            if bound.solve_path == "v2_compiled":
                # LINE07 SL-18-R §6: no start source, no plan and no separate verify stage
                # (DECISION F8-SL18e-3); the session stages `solve` and `bundle`.
                manifest = run_v2_compiled_session(
                    document,
                    directory,
                    run_id=f"run-{self.job.job_id}",
                    store=self.context.record_stack(),
                    policy=policy,
                    check_policy=resolved.check_policy,
                    policy_requested=body.policy_id,
                    stage=self.at,
                )
            else:
                warm_start = self._warm_start(body, bound, policy)
                coupled_start = declared_coupled_start(self.context, body.warm_start, bound)
                continuation = self._continuation(body, bound, policy, document, surrogates)
                experiments = None
                if bound.solve_path == "revision_coupled":
                    experiments = self._experiments(sink, emit_records)
                manifest = run_revision_session(
                    bound,
                    document,
                    directory,
                    run_id=f"run-{self.job.job_id}",
                    policy=policy,
                    check_policy=resolved.check_policy,
                    policy_requested=body.policy_id,
                    trace=trace,
                    stage=self.at,
                    warm_start=warm_start,
                    coupled_start=coupled_start,
                    experiments=experiments,
                    on_iteration=self._outer_iteration,
                    on_diagnosis=diagnoses.append,
                    revision_continuation=continuation,
                )
        except JobInterrupted as interrupted:
            # M02 design note §4.4: an interrupted coupled job keeps the experiment records it
            # wrote (retained facts, not solve artifacts) beside the partial trace.
            try:
                emit_records()
            except _FenceLost:
                return _failed(_error("internal_error", "fence_lost"), state.run, "owner_lost")
            self.partial_trace(trace)
            return _interrupted(interrupted, state.run)
        except KeyboardInterrupt:
            self.partial_trace(trace)
            raise
        except _TYPED_ENDS as error:
            return _typed_end(error, state.run, state.selected)
        except _FenceLost:
            return _failed(_error("internal_error", "fence_lost"), state.run, "owner_lost")
        return self._bundled_end(directory, manifest, state.run, diagnoses)

    def _resolve(self, body: SolveBody, state: _SolveState) -> _Resolved | WorkerResult:
        """The `resolve` stage: the stored revision, its route, the project's policies and the
        effective solve and check policies, `state` filled as they are found (a typed end names
        them); a refusal is the job's end."""
        self.at("resolve")
        store = self.context.store
        with store.reading() as connection:
            revision = store.get_revision(connection, body.revision_id)
        if revision is None:
            return _failed(_error("not_found", "no such revision"), state.run)
        document = revision.as_document()
        # M04 spec §8.2: a surrogate's manifest resolves from this project's artifacts.
        surrogates = surrogate_resolver(store, self.context.root)
        route = select_solve_route(
            document, surrogates=surrogates, records=self.context.record_stack()
        )
        if not isinstance(route, Route):
            return _failed(
                _error(
                    "revision_unsupported",
                    f"no solve route binds revision {body.revision_id!r}",
                    unbound=route.reason,
                    hint=route.hint,
                ),
                state.run,
            )
        state.selected = route
        if route.solve_path == "v2_compiled":
            # LINE07 SL-18-R §8.3: the v2 revision runs as itself; admission's step 3a again.
            refused_request = v2_compiled_request_refusal(body)
            if refused_request is not None:
                return _failed(refused_request, state.run)
        else:
            # ADR 0062 D8, D12: a v2 revision runs as its lowering (it lowers: it was routed),
            # so the warm start, the continuation and the bundle read the v1 document; the
            # run's record keeps the v2 revision's id and content hash.
            document = dict(lowered_document(document))
        resolved = _policies(store, self.context.root, route, body)
        if isinstance(resolved, WorkerResult):
            return resolved
        policy, check_policy = resolved
        state.run = {
            "solve_path": route.solve_path,
            "policy_id": policy.policy_id,
            "policy_sha256": policy_sha256(policy),
            "check_policy_sha256": check_policy.sha256,
            "run_id": None,
            "outcome": None,
            "verification_status": None,
            "structural_sha256": None,
        }
        refused = _weakening_refused(check_policy)
        if refused is not None:
            return _failed(refused, state.run)
        return _Resolved(document, surrogates, route, policy, check_policy)

    def _warm_start(
        self, body: SolveBody, bound: Route, policy: SolvePolicy
    ) -> WarmStartCandidate | None:
        """The solve's warm-start candidate on the route `bound`. ADR 0024 D2: the lookup is
        here, where the store is, and only when `policy` opts in on the route that reads it; the
        orchestrator never reads the store. ADR 0070 D2: a declared `warm_start.job_id` is the
        candidate instead, on every route (the legacy route records it rejected). `None` when
        nothing is declared and the policy does not opt in on a route that reads it, or when the
        opted-in lineage has no verified solution (`warm_start_candidate`)."""
        declared = body.warm_start.job_id if body.warm_start is not None else None
        if declared is not None:
            return explicit_warm_start_candidate(self.context, declared)
        if (
            bound.solve_path in ("revision_eo", "revision_coupled")
            and WARM_START_SOURCE in policy.initializer_chain
        ):
            return warm_start_candidate(self.context, self.job.job_id, body.revision_id)
        return None

    def _continuation(
        self,
        body: SolveBody,
        bound: Route,
        policy: SolvePolicy,
        document: dict[str, Any],
        surrogates: SurrogateResolver,
    ) -> ContinuationSource | None:
        """ADR 0072 (RRC design note §5.3): the continuation source of the revision `document`
        (the nearest verified ancestor, or the refusal §5.3 records in its `found`), found and
        assembled here, where the store is, as the warm-start lookup is (ADR 0024 D2), iff the
        policy's edge 3 continues revisions on `revision_eo`; `None` otherwise."""
        if bound.solve_path == "revision_eo" and continues_revisions(policy):
            return find_source(
                self.context.store,
                self.context.root,
                self.job.job_id,
                body.revision_id,
                document,
                surrogates=surrogates,
            )
        return None

    def _experiments(self, sink: ArtifactSink, emit: Callable[[], None]) -> LiveExperiments:
        """The coupled route's experiments (M02 design note §4.3, §6.1): one runner for the job —
        one handshake per variant, frozen — recording into the project's experiment store through
        the job's sink, its records emitted as outputs after each experiment. The provider is a
        fresh, unmetered one: an experiment's property calls are its own (R-233)."""
        runner = ExperimentRunner(
            ExperimentStore(self.context.root, sink),
            PrC1Provider(),
            EvaluationContext(model_version=COUPLING_CONTEXT, constants_sha256="0" * 64),
            job_id=self.job.job_id,
            check=self.check,
        )
        return LiveExperiments(runner, on_evaluated=emit)

    def _outer_iteration(self, k: int, max_outer: int) -> None:
        """M02 design note §4.4: one progress event per outer iteration. Its counts are the
        `solve` stage's — a job's progress total is fixed and its count never goes back (§6.3
        rule 7) — and the iteration is named in `stage` (build log D54)."""
        self._honour_interruption()
        self._emit(
            progress=Progress(
                completed=self.stages.index("solve"),
                total=len(self.stages),
                stage=f"solve:outer {k + 1}/{max_outer}",
            )
        )

    def _bundled_end(
        self,
        directory: Path,
        manifest: RunManifest,
        run: dict[str, Any] | None,
        diagnoses: list[dict[str, Any]],
    ) -> WorkerResult:
        """A solve's end with a bundle, once its session has run into `directory`: register the
        bundle, emit its judged artifact (the certificate, else the failure), its manifest and
        the bundle itself as outputs, and complete the run record `run` from `manifest`, the
        certificate's verdict and the last of `diagnoses` (MSG §4.6). A lost fence ends the job
        `failed(owner_lost)`."""
        bundle, members = self._bundle(directory, f"{self.job.job_id}:bundle")
        by_name = {member.name: member for member in members}
        judged = by_name.get(CERTIFICATE) or by_name[FAILURE]
        try:
            for row in (judged, by_name[MANIFEST_NAME], bundle):
                self._emit(output=row.as_ref())
        except _FenceLost:
            return _failed(_error("internal_error", "fence_lost"), run, "owner_lost")
        assert run is not None
        verdict = None
        if CERTIFICATE in by_name:
            verdict = read_artifact(directory, CERTIFICATE)["verification_status"]
        run.update(
            run_id=manifest.run_id,
            outcome=manifest.outcome,
            verification_status=verdict,
            structural_sha256=manifest.structural_sha256,
            policy_sha256=manifest.policy_sha256,
            check_policy_sha256=manifest.check_policy_sha256,
        )
        if diagnoses:
            run["diagnosis"] = diagnoses[-1]
        return WorkerResult(
            status="completed",
            reason="operation_completed",
            interruption=None,
            error=None,
            run=run,
        )

    # -- reproduce ----------------------------------------------------------------------------

    def reproduce(self) -> WorkerResult:
        body = self.job.request.body
        assert isinstance(body, ReproduceBody)
        self.stages = REPRODUCE_STAGES if body.rerun else ("integrity", "compare")
        store = self.context.store
        archive = store.artifact(body.bundle_artifact_id)
        if archive is None or archive.kind != "replay_bundle":
            return _failed(
                _error(
                    "not_found",
                    f"no replay bundle {body.bundle_artifact_id!r}",
                    artifact_id=body.bundle_artifact_id,
                ),
                None,
            )
        source = self.context.root / archive.relpath
        if is_optimization_record(source):
            return self._reproduce_optimization(source, rerun=body.rerun)
        rerun_directory = self.directory / "rerun"
        rerun_id = f"{self.job.job_id}:rerun"

        def at(stage: str) -> None:
            # The rerun's bundle is complete by `compare`; it is the rerun stage's output (J2).
            if stage == "compare" and (rerun_directory / MANIFEST_NAME).is_file():
                # §8.1: an interruption that came during the rerun's verify or bundle, where no
                # trace record checks it, must not register or emit a certificate (T07 review S2).
                self._honour_interruption()
                bundle, _ = self._bundle(rerun_directory, rerun_id)
                self._emit(output=bundle.as_ref())
            self.at(stage)

        try:
            reproduction = reproduce_bundle(
                source,
                rerun=body.rerun,
                rerun_directory=rerun_directory,
                run_id=f"run-{self.job.job_id}",
                stage=at,
                store=self.context.record_stack(),
            )
            self._file_output(REPLAY_REPORT, reproduction.report.as_document())
        except JobInterrupted as interrupted:
            return _interrupted(interrupted, None)
        except _TYPED_ENDS as error:
            return _typed_end(error, None)
        except BundleError as error:
            _LOG.warning("job %s: unreadable bundle: %s", self.job.job_id, error)
            return _failed(
                _error(
                    "invalid_request",
                    "the bundle cannot be read (bundle_unreadable)",
                    pointer="/body/bundle_artifact_id",
                ),
                None,
            )
        except _FenceLost:
            return _failed(_error("internal_error", "fence_lost"), None, "owner_lost")
        return WorkerResult(
            status="completed", reason="operation_completed", interruption=None, error=None
        )

    def _reproduce_optimization(self, record: Path, *, rerun: bool) -> WorkerResult:
        """OPT design §4.9: an optimisation record is replayed by `replay_optimization`, at this
        job's stage boundaries. Its re-run bundles are artifacts of the job
        (`<job_id>:rerun/starts/<k>/<start|resolve>`), registered once `compare` is passed; the
        replay report is the one output."""
        rerun_directory = self.directory / "rerun"
        try:
            report = replay_optimization(
                record,
                routes=REVISION_ROUTES,
                rerun=rerun,
                rerun_directory=rerun_directory,
                stage=self.at,
            )
            rows: list[ArtifactRow] = []
            for directory in sorted(rerun_directory.glob("starts/*/*/")):
                if not (directory / MANIFEST_NAME).is_file():
                    continue
                relative = directory.relative_to(rerun_directory).as_posix()
                bundle, members = bundle_rows(
                    self.context.root,
                    directory,
                    f"{self.job.job_id}:rerun/{relative}",
                    self.job.job_id,
                    producer=True,
                )
                rows.extend([bundle, *members])
            if rows:
                self._register(rows)
            self._file_output(REPLAY_REPORT, report.as_document())
        except JobInterrupted as interrupted:
            return _interrupted(interrupted, None)
        except _TYPED_ENDS as error:
            return _typed_end(error, None)
        except BundleError as error:
            _LOG.warning("job %s: unreadable record: %s", self.job.job_id, error)
            return _failed(
                _error(
                    "invalid_request",
                    "the bundle cannot be read (bundle_unreadable)",
                    pointer="/body/bundle_artifact_id",
                ),
                None,
            )
        except _FenceLost:
            return _failed(_error("internal_error", "fence_lost"), None, "owner_lost")
        return WorkerResult(
            status="completed", reason="operation_completed", interruption=None, error=None
        )

    # -- experiment ---------------------------------------------------------------------------

    def experiment(self) -> WorkerResult:
        body = self.job.request.body
        assert isinstance(body, ExperimentBody)
        self.stages = EXPERIMENT_STAGES
        sink = _RecordingSink(ArtifactTableSink(self.context.store))
        records = ExperimentStore(self.context.root, sink)
        emitted = 0

        def emit_records() -> None:
            nonlocal emitted
            for ref in sink.refs[emitted:]:
                self._emit(output=ref)
            emitted = len(sink.refs)

        try:
            self.at("resolve")
            model = body.model
            variant = variants.resolve(model.id, model.version, model.artifact_ref)
            if variant is None:  # admitted, and registered variants are package data: a defect
                return _failed(_error("internal_error", "variant_unresolved"), None)
            runner = ExperimentRunner(
                records,
                PrC1Provider(),
                EvaluationContext(
                    model_version=variant.variant_id, constants_sha256=variant.sha256
                ),
                job_id=self.job.job_id,
                check=self.check,
            )
            inlet = StreamState(
                n=body.inlet.n,
                temperature=body.inlet.temperature,
                pressure=body.inlet.pressure,
            )
            self.at("evaluate")
            outcome = runner.run(
                variant, inlet, body.inlet.components, body.n_tubes, cache=body.cache
            )
            self.at("record")
            emit_records()
            if outcome.result is not None and not any(
                ref.kind == "experiment_result" for ref in sink.refs
            ):
                producing = records.producing_artifact_id(outcome.key)
                row = self.context.store.artifact(producing) if producing is not None else None
                if row is not None:
                    self._emit(output=row.as_ref())
        except JobInterrupted as interrupted:
            try:
                emit_records()  # the attempts written before the interruption (§3.3)
            except _FenceLost:
                return _failed(_error("internal_error", "fence_lost"), None, "owner_lost")
            return _interrupted(interrupted, None)
        except _FenceLost:
            return _failed(_error("internal_error", "fence_lost"), None, "owner_lost")
        return WorkerResult(
            status="completed", reason="operation_completed", interruption=None, error=None
        )

    # -- surrogate study ----------------------------------------------------------------------

    def surrogate_study(self) -> WorkerResult:
        """M04 spec §10.3: the registered plan through the experiment runner, cache first, then
        the evidence; the manifest and then the evidence that names it by SHA-256 are the job's
        two outputs (spec §18 A1.4). The experiment records are registered as artifacts of the
        job (R-237's sink) but are not outputs: a study writes hundreds. A budget refusal writes
        nothing. The job ends `completed` whatever the verdict; the answer is `study`."""
        body = self.job.request.body
        assert isinstance(body, SurrogateStudyBody)
        self.stages = SURROGATE_STUDY_STAGES
        records = ExperimentStore(self.context.root, ArtifactTableSink(self.context.store))
        try:
            self.at("resolve")
            parent = body.parent
            variant = variants.resolve(parent.model_id, parent.variant_id, parent.variant_sha256)
            if variant is None:  # admitted, and registered variants are package data: a defect
                return _failed(_error("internal_error", "variant_unresolved"), None)
            runner = ExperimentRunner(
                records,
                PrC1Provider(),
                EvaluationContext(
                    model_version=variant.variant_id, constants_sha256=variant.sha256
                ),
                job_id=self.job.job_id,
                check=self.check,
            )
            # Spec §18 A1.2: admission judged the earlier iterations; their manifests are the
            # predecessors (an `it<i>` refused here was permitted at admission: a defect).
            predecessors = iteration_predecessors(
                variant,
                body.plan_id,
                stored_surrogate_manifests(self.context.store, self.context.root)
                if REGISTERED_PLANS[body.plan_id][0] > 1
                else (),
            )
            self.at("study")
            outcome = run_study(
                runner,
                variant,
                body.plan_id,
                body.max_cold_experiments,
                predecessors=predecessors,
                between=self._honour_interruption,
            )
            self.at("record")
            manifest_sha256 = evidence_sha256 = None
            if outcome.manifest is not None and outcome.evidence is not None:
                manifest_sha256 = self._file_output(MANIFEST_FILE, outcome.manifest).sha256
                evidence_sha256 = self._file_output(EVIDENCE_FILE, outcome.evidence).sha256
        except PlanRefusedError as refused:  # admission checked the plan: a defect if reached
            return _failed(_error("internal_error", f"plan_refused({refused.code})"), None)
        except JobInterrupted as interrupted:
            return _interrupted(interrupted, None)
        except _FenceLost:
            return _failed(_error("internal_error", "fence_lost"), None, "owner_lost")
        answer = {
            "verdict": outcome.verdict,
            "insufficient": list(outcome.insufficient),
            "not_promotable": list(outcome.not_promotable),
            "surrogate_id": outcome.surrogate_id,
            "manifest_sha256": manifest_sha256,
            "evidence_sha256": evidence_sha256,
            "cold_experiments": outcome.cold_experiments,
            "cache_hits": outcome.cache_hits,
            "cache_misses": outcome.cache_misses,
        }
        return WorkerResult(
            status="completed",
            reason="operation_completed",
            interruption=None,
            error=None,
            study=answer,
        )

    # -- optimize -----------------------------------------------------------------------------

    def optimize(self) -> WorkerResult:
        """OPT design §4.10: the revision, the solver probe, the request's form and the policies
        (a `solve`'s, on `revision_eo`) here; everything else is `optimize_revision`'s, whose
        report says it."""
        body = self.job.request.body
        assert isinstance(body, OptimizeBody)
        self.stages = OPTIMIZE_STAGES
        store = self.context.store
        began = time.monotonic()
        budget = self.job.effective_budgets.wall_time_s
        record_dir = self.directory / OPTIMIZATION_DIR

        def remaining() -> float | None:
            return None if budget is None else budget - (time.monotonic() - began)

        try:
            self.at("resolve")
            with store.reading() as connection:
                revision = store.get_revision(connection, body.revision_id)
            if revision is None:
                return _failed(_error("not_found", "no such revision"), None)
            from openflowsheet.studies.nlp.closure import audited_solver  # noqa: PLC0415
            from openflowsheet.studies.nlp.request import request_problems  # noqa: PLC0415
            from openflowsheet.studies.nlp.revision import optimize_revision  # noqa: PLC0415
            from openflowsheet.studies.nlp.revision_host import ROUTE  # noqa: PLC0415

            # §4.10: the extra vanished between admission and the job.
            if not audited_solver().available:
                return _failed(
                    ApiError(
                        code="unsupported",
                        message="nlp_solver_unavailable",
                        retryable=False,
                        detail={"code": "nlp_solver_unavailable"},
                    ),
                    None,
                )
            problems = request_problems(body.request)
            if problems:
                pointer, message = problems[0]
                return _failed(
                    _error(
                        "invalid_request",
                        f"request_invalid({pointer}): {message}",
                        pointer=f"/body/request{pointer}",
                    ),
                    None,
                )
            resolved = _policies(store, self.context.root, Route(ROUTE, None), body.solve_body())
            if isinstance(resolved, WorkerResult):
                return resolved
            policy, check_policy = resolved
            # Ruling round 1 R5, as `solve`.
            refused = _weakening_refused(check_policy)
            if refused is not None:
                return _failed(refused, None)
            optimize_revision(
                revision.as_document(),
                body.request,
                directory=record_dir,
                routes=REVISION_ROUTES,
                solve_policy=policy,
                check_policy=check_policy,
                policy_requested=body.policy_id,
                check=self._honour_interruption,
                interruptions=(JobInterrupted,),
                progress=self._optimize_progress,
                surrogates=surrogate_resolver(store, self.context.root),
                wall_time_remaining=remaining,
            )
            for row in self._optimization_record(record_dir):
                self._emit(output=row.as_ref())
        except JobInterrupted as interrupted:
            # §4.10 (as `surrogate_study`): the files already written stay, as artifacts only.
            try:
                self._optimization_record(record_dir, finished=False)
            except _FenceLost:
                return _failed(_error("internal_error", "fence_lost"), None, "owner_lost")
            return _interrupted(interrupted, None)
        except _TYPED_ENDS as error:
            return _typed_end(error, None)
        except _FenceLost:
            return _failed(_error("internal_error", "fence_lost"), None, "owner_lost")
        return WorkerResult(
            status="completed", reason="operation_completed", interruption=None, error=None
        )

    def _optimize_progress(self, stage: str, info: Mapping[str, Any]) -> None:
        """`optimize_revision`'s progress callback (§4.10): a per-start event (`_step`) as a
        start begins and as its optimisation begins, and the `record` stage boundary (`at`);
        any other stage emits nothing."""
        if stage == "start":
            self._step(1, f"starts:{info['start']}")
        elif stage == "optimize":
            self._step(2, f"optimize:{info['start']}")
        elif stage == "record":
            self.at("record")

    def _step(self, completed: int, stage: str, **times: Any) -> None:
        """A per-start progress event (§4.10), or a run's progress in time (ADR 0066 D12),
        honouring an interruption first as `at` does."""
        if self.on_stage is not None:
            self.on_stage(stage)
        self._honour_interruption()
        self._emit(
            progress=Progress(completed=completed, total=len(self.stages), stage=stage, **times)
        )

    def _optimization_record(self, record_dir: Path, *, finished: bool = True) -> list[ArtifactRow]:
        """Register every file of the record as an artifact of the job: each complete bundle
        under `starts/<k>/` as a bundle (`bundle_rows`), every other file by its kind. Returns
        the outputs, the report and then the manifest, when `finished`; none otherwise (an
        interrupted job's are not written, §4.10)."""
        if not record_dir.is_dir():
            return []
        prefix = f"{self.job.job_id}:{OPTIMIZATION_DIR}"
        rows: list[ArtifactRow] = []
        bundles = sorted(path for path in record_dir.glob("starts/*/*/") if path.is_dir())
        for directory in bundles:
            if not (directory / MANIFEST_NAME).is_file():
                continue  # interrupted before the bundle was complete
            relative = directory.relative_to(record_dir).as_posix()
            bundle, members = bundle_rows(
                self.context.root, directory, f"{prefix}/{relative}", self.job.job_id, producer=True
            )
            rows.extend([bundle, *members])
        by_path: dict[str, ArtifactRow] = {}
        for path in sorted(record_dir.rglob("*")):
            if not path.is_file() or any(path.is_relative_to(b) for b in bundles):
                continue
            kind = OPTIMIZATION_KIND_OF_FILE.get(path.name)
            if kind is None:
                raise ValueError(f"producer defect: {path.name!r} has no artifact kind (§4.10)")
            relative = path.relative_to(record_dir).as_posix()
            by_path[relative] = ArtifactRow(
                artifact_id=f"{prefix}/{relative}",
                job_id=self.job.job_id,
                kind=kind,
                name=path.name,
                sha256=file_sha256(path),
                size_bytes=path.stat().st_size,
                relpath=path.relative_to(self.context.root).as_posix(),
            )
        self._register([*rows, *by_path.values()])
        if not finished:
            return []
        return [by_path[name] for name in (REPORT_FILE, OPT_MANIFEST_FILE) if name in by_path]

    # -- run ----------------------------------------------------------------------------------

    def run(self) -> WorkerResult:
        """ADR 0066 D11: the run kind's route (its descriptor's factory) on this job; its outputs
        and its progress in time are the job's events as they happen."""
        body = self.job.request.body
        assert isinstance(body, RunBody) and body.version is not None  # admission's
        self.stages = RUN_STAGES
        host = JobRunHost(
            self.context.store,
            self.context.root,
            self.directory,
            body,
            check=self._honour_interruption,
            step=partial(self._step, 1, "run"),
            emit=self._emit_row,
        )
        try:
            self.at("resolve")
            route = load_route(body.kind, body.version)
            self.at("run")
            answer = host.answer(route(host))
        except JobInterrupted as interrupted:
            return _interrupted(interrupted, None)
        except ApplicationError as refused:
            return _failed(refused.error, None)
        except FactoryRefusedError as refused:
            detail = {"code": refused.reason.code, **refused.reason.params}
            return _failed(ApiError("unsupported", refused.reason.code, False, detail), None)
        except _TYPED_ENDS as error:
            return _typed_end(error, None)
        except _FenceLost:
            return _failed(_error("internal_error", "fence_lost"), None, "owner_lost")
        return WorkerResult(
            status="completed",
            reason="operation_completed",
            interruption=None,
            error=None,
            answer=answer,
        )

    def _emit_row(self, row: ArtifactRow) -> None:
        self._register([row])
        self._emit(output=row.as_ref())


def execute(
    context: RunContext,
    job: Job,
    *,
    check: Callable[[], None],
    cancel: Callable[[CancelReason], None],
    on_stage: Callable[[str], None] | None = None,
) -> WorkerResult:
    """Run `job`'s operation body (the job is `running` under `context.owner_instance`).

    `check` is the installed interruption check (§8.1), called again at every stage boundary;
    `cancel` sets the job's cancel token, so that a cancellation recorded in the store by another
    caller stops the body at its next boundary. `on_stage`, when given, is called with the stage's
    name at the start of every stage boundary, before the check (a worker's pause hook, §15 W4c).
    `JobInterrupted` never escapes; a `KeyboardInterrupt` does, after the partial trace is
    written.
    """
    body = _Body(context, job, check, cancel, on_stage)
    if job.operation == "solve":
        return body.solve()
    if job.operation == "experiment":
        return body.experiment()
    if job.operation == "surrogate_study":
        return body.surrogate_study()
    if job.operation == "optimize":
        return body.optimize()
    if job.operation == "run":
        return body.run()
    return body.reproduce()
