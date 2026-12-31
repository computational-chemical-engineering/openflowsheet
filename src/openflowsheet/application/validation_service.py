"""`ValidationService`: validation, the admission check and structure inspection of a stored
revision, and the job admission they share with the job service (ADR 0076 I-12d, above
`RevisionService`).

`LocalApplication` delegates `validate`, `check_admission` and `inspect_structure` here; their
contract documentation is the facade's. A job's semantic admission (`admit`, §5.3) is shared
with the job service above.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import Any, get_args

from openflowsheet.application import capabilities, validation
from openflowsheet.application.admission import (
    admit_budgets,
    admit_experiment,
    admit_optimize,
    admit_reproduce,
    admit_solve,
    admit_surrogate_study,
    stored_surrogate_manifests,
)
from openflowsheet.application.contract import Projection
from openflowsheet.application.errors import ApiError, ApplicationError, api_error
from openflowsheet.application.inspection_types import AdmissionReport
from openflowsheet.application.job_records import EffectiveBudgets
from openflowsheet.application.job_requests import (
    ExperimentBody,
    JobRequest,
    OptimizeBody,
    ReproduceBody,
    RunBody,
    SolveBody,
    SurrogateStudyBody,
)
from openflowsheet.application.jobs.run_host import (
    CheckpointReferenceError,
    stored_checkpoint,
    stored_document,
)
from openflowsheet.application.policy_types import CapabilityReference
from openflowsheet.application.revision_service import RevisionService
from openflowsheet.application.service_core import ServiceCore
from openflowsheet.application.solve_policy_service import SolvePolicyService
from openflowsheet.application.structure_inspection import route_structure
from openflowsheet.application.v2_scenario import DynamicRefusedError, parsed_revision
from openflowsheet.application.validation_report import Task, ValidationReport
from openflowsheet.canonical import document_sha256
from openflowsheet.registry import default_registry
from openflowsheet.runs.registry import check_task
from openflowsheet.runs.submit import REVISION_ROLE, admit_run_body

TASKS: tuple[str, ...] = get_args(Task)


class ValidationService:
    """The validation operations over one caller's `ServiceCore`. Each public method is the
    `LocalApplication` method of the same name, documented there; it takes every argument
    explicitly (the defaults are the facade's). Public methods without a facade namesake serve the
    services above this one."""

    def __init__(
        self, core: ServiceCore, revisions: RevisionService, policies: SolvePolicyService
    ) -> None:
        self._core = core
        self._revisions = revisions
        self._policies = policies

    def validate(
        self, revision_id: str, task: Task, optimization: Mapping[str, Any] | None
    ) -> ValidationReport:
        self._core.authorize("validate")
        if task not in TASKS:
            self._core.refuse(
                "invalid_request",
                f"task is one of {list(TASKS)}",
                operation="validate",
                pointer="/task",
            )
        if task == "optimization":
            # OPT design §4.11 (ADR 0071 D8, lifting R-129 and U05's refusal): the solver probe
            # first, at U05's place, before the revision is read; then the request.
            from openflowsheet.studies.nlp.closure import audited_solver

            availability = audited_solver()
            if not availability.available:
                self._core.refuse(
                    "unsupported",
                    "nlp_solver_unavailable",
                    operation="validate",
                    pointer="/task",
                )
            if optimization is None:
                self._core.refuse(
                    "invalid_request",
                    "task optimization needs an optimization request",
                    operation="validate",
                    pointer="/optimization",
                )
        try:
            check_task(task)  # ADR 0066 D11: at U05's place, before the revision is read
        except ApplicationError as refused:
            self._core.refuse_error(refused.error, "validate", None)
        with self._core.store.reading() as connection:
            revision = self._core.store.get_revision(connection, revision_id)
        if revision is None:
            self._core.refuse(
                "not_found", "no such revision", operation="validate", revision_id=revision_id
            )
        if task != "optimization":
            return validation.validate(
                revision.as_document(),
                task,
                surrogates=self._core.surrogates(),
                records=self._core.records,
            )
        return validation.validate(
            revision.as_document(),
            task,
            surrogates=self._core.surrogates(),
            optimization=optimization,
            records=self._core.records,
            solver_probe=lambda: availability,
        )

    def admit(
        self,
        request: JobRequest,
        caller: CapabilityReference,
        operation: str,
        request_sha256: str,
        held: frozenset[str] = frozenset(),
    ) -> EffectiveBudgets:
        """§5.3's semantic admission; a refusal creates no job and no ledger row, and is
        audited. The effective budgets the job will run under. `held` are the ids of the artifacts
        that the caller has and will store once the job is admitted; they are not looked up.

        One admission per job family: `_solve_admission`, `_experiment_admission`,
        `_surrogate_study_admission`, `_optimize_admission`, `_run_admission` and
        `_reproduce_admission`. Raised: the family's refusal (`ServiceCore.refuse_error`)."""
        active = self._core.store.active_job_count(caller.principal_id)
        body = request.body
        budgets: EffectiveBudgets | ApiError
        if isinstance(body, SolveBody):
            budgets = self._solve_admission(body, request, caller, active, operation)
        elif isinstance(body, ExperimentBody):
            budgets = self._experiment_admission(body, request, caller, active)
        elif isinstance(body, SurrogateStudyBody):
            budgets = self._surrogate_study_admission(body, request, caller, active)
        elif isinstance(body, OptimizeBody):
            budgets = self._optimize_admission(body, request, caller, active)
        elif isinstance(body, RunBody):
            budgets = self._run_admission(body, request, caller, active, held)
        else:
            budgets = self._reproduce_admission(body, request, caller, active)
        if isinstance(budgets, ApiError):
            self._core.refuse_error(budgets, operation, request_sha256)
        return budgets

    def _solve_admission(
        self,
        body: SolveBody,
        request: JobRequest,
        caller: CapabilityReference,
        active: int,
        operation: str,
    ) -> EffectiveBudgets | ApiError:
        """`admit_solve` on the revision and the declared warm-start source as the store is at
        admission: the solve's budgets, or the refusal."""
        store = self._core.store
        declared = body.warm_start.job_id if body.warm_start is not None else None
        with store.reading() as connection:
            revision = store.get_revision(connection, body.revision_id)
            # ADR 0070 A1: the declared source, as the store is at admission.
            source = store.solution_of_job(connection, declared) if declared is not None else None
        admission = admit_solve(
            body.revision_id,
            revision.as_document() if revision is not None else None,
            body,
            budgets=request.budgets,
            limits=caller.limits,
            active_jobs=active,
            surrogates=self._core.surrogates(),
            records=self._core.records,
            warm_source_found=source is not None,
            project_policies=self._policies.project_policies(operation, body.policy_id),
        )
        if isinstance(admission, ApiError):
            return admission
        return EffectiveBudgets(
            wall_time_s=admission.wall_time_s,
            max_property_calls=admission.policy.max_property_calls,
        )

    def _experiment_admission(
        self, body: ExperimentBody, request: JobRequest, caller: CapabilityReference, active: int
    ) -> EffectiveBudgets | ApiError:
        """`admit_experiment`: the experiment's budgets, or the refusal."""
        admitted = admit_experiment(
            body, budgets=request.budgets, limits=caller.limits, active_jobs=active
        )
        if isinstance(admitted, ApiError):
            return admitted
        # R-233: an experiment's property calls are its own, never a solve's budget.
        return EffectiveBudgets(wall_time_s=admitted[1], max_property_calls=None)

    def _surrogate_study_admission(
        self,
        body: SurrogateStudyBody,
        request: JobRequest,
        caller: CapabilityReference,
        active: int,
    ) -> EffectiveBudgets | ApiError:
        """`admit_surrogate_study` against the stored surrogate manifests: the study's budgets,
        or the refusal."""
        store = self._core.store
        study = admit_surrogate_study(
            body,
            budgets=request.budgets,
            limits=caller.limits,
            active_jobs=active,
            manifests=lambda: stored_surrogate_manifests(store, self._core.files_root),
        )
        if isinstance(study, ApiError):
            return study
        # R-233 again: a study's experiments are experiments; their calls are their own.
        return EffectiveBudgets(wall_time_s=study, max_property_calls=None)

    def _optimize_admission(
        self, body: OptimizeBody, request: JobRequest, caller: CapabilityReference, active: int
    ) -> EffectiveBudgets | ApiError:
        """`admit_optimize`: the optimization's budgets, or the refusal."""
        self._check_checkpoint(body.resume_from, "/body/resume_from")
        optimize = admit_optimize(
            body, budgets=request.budgets, limits=caller.limits, active_jobs=active
        )
        if isinstance(optimize, ApiError):
            return optimize
        # OPT §4.10: the property-call budget is each production solve's (its policy's), as
        # requested; the policies resolve in the job.
        return EffectiveBudgets(wall_time_s=optimize, max_property_calls=body.max_property_calls)

    def _run_admission(
        self,
        body: RunBody,
        request: JobRequest,
        caller: CapabilityReference,
        active: int,
        held: frozenset[str],
    ) -> EffectiveBudgets | ApiError:
        """ADR 0066 D11: the run kind, its inputs and its route, then the documents as the project
        holds them, then the budgets every job has; or the refusal."""
        try:
            kind = admit_run_body(body.as_document())
            for role, reference in body.documents.items():
                if reference.get("artifact_id") in held:
                    continue
                pointer = f"/documents/{role}"
                document = self._stored_document(pointer, reference)
                if (kind.id, role) == (_IN_TIME, REVISION_ROLE):
                    _check_runs_in_time(document, pointer)
            self._check_checkpoint(body.resume_from)
        except ApplicationError as refused:
            error = refused.error
            where = error.detail.get("pointer")
            if where is None:
                return error
            return replace(error, detail={**error.detail, "pointer": f"/body{where}"})
        wall_time_s = admit_budgets(request.budgets, caller.limits, active)
        if isinstance(wall_time_s, ApiError):
            return wall_time_s
        return EffectiveBudgets(wall_time_s=wall_time_s, max_property_calls=None)

    def _check_checkpoint(
        self, reference: Mapping[str, Any] | None, pointer: str = "/resume_from"
    ) -> None:
        """Raise unless `resume_from`, when given, names a checkpoint of this project."""
        if reference is None:
            return
        try:
            stored_checkpoint(self._core.store, self._core.files_root, reference)
        except CheckpointReferenceError as error:
            raise api_error(error.code, str(error), pointer=pointer) from None

    def _stored_document(self, pointer: str, reference: Mapping[str, str]) -> Mapping[str, Any]:
        """The JSON document `reference` names; raises unless the project stores it."""
        try:
            found = stored_document(self._core.store, self._core.files_root, reference)
        except CheckpointReferenceError as error:
            raise api_error(error.code, str(error), pointer=pointer) from None
        except (OSError, ValueError):
            raise api_error(
                "invalid_request", "the artifact is not a JSON document", pointer=pointer
            ) from None
        if found is None:
            raise api_error("not_found", "no such document", pointer=pointer)
        return found

    def _reproduce_admission(
        self, body: ReproduceBody, request: JobRequest, caller: CapabilityReference, active: int
    ) -> EffectiveBudgets | ApiError:
        """`admit_reproduce` on the kind of the archive the body names: the rerun's budgets, or
        the refusal."""
        archive = self._core.store.artifact(body.bundle_artifact_id)
        wall_time_s = admit_reproduce(
            archive.kind if archive is not None else None,
            body,
            budgets=request.budgets,
            limits=caller.limits,
            active_jobs=active,
        )
        if isinstance(wall_time_s, ApiError):
            return wall_time_s
        return EffectiveBudgets(wall_time_s=wall_time_s, max_property_calls=None)

    def inspect_structure(
        self, revision_id: str, *, pointer: str, depth: int, cursor: str | None, limit: int
    ) -> Projection:
        operation = "inspect_structure"
        self._core.authorize(operation)
        self._revisions.check_view(operation, pointer, depth, cursor, limit)
        revision = self._revisions.revision(revision_id, operation)
        document = route_structure(
            revision.as_document(), surrogates=self._core.surrogates(), records=self._core.records
        )
        return self._revisions.project(
            operation,
            document,
            revision_id,
            document_sha256(document),
            pointer,
            depth,
            cursor,
            limit,
        )

    def check_admission(
        self,
        *,
        pair: Mapping[str, Any] | None,
        revision: Mapping[str, Any] | None,
        sides: Mapping[str, Any] | None = None,
    ) -> AdmissionReport:
        name = "check_admission"
        self._core.authorize(name)
        try:
            return capabilities.admission_report(
                default_registry(), pair=pair, revision=revision, sides=sides
            )
        except ApplicationError as refused:
            self._core.refuse_error(refused.error, name, None)


#: The run kind whose route reads a version 2 revision only; another kind's route judges its own.
_IN_TIME = "transient"

#: What a user does about a version 1 revision in a run in time.
_TAKES_VERSION_2 = (
    "a run in time takes a version 2 revision (`schema_version` 2) whose units run in time, such "
    "as `std.flash.dynamic`, and this one is version 1. Commit the flowsheet as a version 2 "
    "revision and submit that one, or solve this one at steady state (run kind `simulation`)"
)


def _check_runs_in_time(document: Any, pointer: str) -> None:
    """Raise unless the revision `document`, the request's member at `pointer`, is one that a run in
    time reads: refused before there is a job, not in it (REL080 F-1)."""
    try:
        parsed_revision(document)
    except DynamicRefusedError as error:
        (refusal,) = error.refusals
        coded = refusal.coded
        shown: dict[str, Any] = {
            **coded.params,
            "code": coded.code,
            "pointer": pointer + refusal.pointer,
        }
        if coded.code == "mode_unsupported":
            raise api_error("unsupported", f"{error}: {_TAKES_VERSION_2}", **shown) from error
        raise api_error("invalid_request", str(error), **shown) from error
