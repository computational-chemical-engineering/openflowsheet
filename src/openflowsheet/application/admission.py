"""Semantic admission of a solve (T07 design note §5.3 steps 1–8, as amended by ruling round 1).

`admit_solve` runs after the request has passed its schema, its canonical check and the idempotency
ledger (§4.2 `submit_job` steps 1–6), and before a job exists. Its answer is either a
`SolveAdmission` — the route, the resolved and effective policies and budgets the job will run
under — or the first refusal, as a typed `ApiError` (`schemas/api-error.schema.json`). A refusal
creates no job and no ledger row (§5.3); the caller audits it.

The steps, in order:

1. the revision exists, else `not_found`;
2. `validate(revision, "simulation")` is `READY_FOR_SIMULATION`, else `revision_not_ready` with the
   report in `detail.report`;
3. `select_solve_route` gives a route (`v2_compiled` for a revision the v2 compiler admits,
   LINE07-SL-18-R ruling 1; else `select_route`'s), else `revision_unsupported` with
   `detail.unbound` = `<revision reason>; <legacy reason>` (R2.6) and `detail.hint`, the revision
   binder's hint (ruling round 6, B1);
3a. on `v2_compiled` only, the request names nothing the route does not build
   (`v2_compiled_request_refusal`): a declared `warm_start`, non-empty `check_tolerances` or a
   `max_property_calls` is `unsupported`,
   `construct_unavailable(<member>:v2_compiled, unassigned)` at the member's pointer (SL-18-R
   §8.3; DECISION F8-SL18e-1);
4. `policy_id` is `"default"` or offered; a registered id that is not offered is `unsupported`
   (V17 spec F3), any other `not_found`; a project policy's id (ADR 0078 D4.1, `user.…`) names
   the project's registered policy of that id, else `not_found` with
   `detail.code = solve_policy_not_found`; a resolved policy the route does not admit
   (`policies.route_admits`, LINE07-SL-18-R ruling 1) is refused `unsupported`,
   `policy_unsupported_on_route(<id>,<route>)`: a (policy, route) pair listed in
   `POLICY_UNSUPPORTED_ON_ROUTE` (R2.3; the list is empty — W3a measured no pair that raises
   untyped, `docs/t07-measurements.md` W3a.4), a policy without `F5-phase-contract-v3` and an
   `energy_check` on `v2_compiled`, or one that sets a member that route does not apply to a
   value other than `F6-compiled-v1`'s (`policies.unapplied_on_route`, review F6F8-slice F-7;
   the detail's `members` names them), or `F6-compiled-v1` on a v1 route;
5. each `check_tolerances` value is at most the registered `KIND_TOLERANCE` value, else
   `verification_weakening_refused` naming the kind; an unknown kind is `invalid_request` (I3);
6. `max_property_calls` is at most the resolved policy's, else `budget_exceeds_ceiling`;
6a. a declared `warm_start` (ADR 0070, X02 design note §5.1) names a `solve` job of this project
   that holds a `solution_state` (A1), and each `coupling` key is an instance id of the revision
   (A2), else `invalid_request` at the member's pointer;
7. `wall_time_s` is at most the capability's `max_wall_time_s`, else `budget_exceeds_ceiling`;
8. the caller's active jobs are fewer than `max_active_jobs`, else `limit_exceeded`.

A `reproduce` is admitted by `admit_reproduce`: its bundle artifact exists (`not_found`) and is a
`replay_bundle` (`invalid_request`), then steps 7–8, which bound every job (`admit_budgets`).
An `experiment` (ADR 0033 D9, M02 design note §3.5) by `admit_experiment`: its model reference
resolves to a registered variant whose SHA-256 is `artifact_ref` (`invalid_request` at
`/body/model/artifact_ref`), its components are the variant's boundary's, in order, with one flow
each (`invalid_request` at `/body/inlet/components` or `/body/inlet/n`), then steps 7–8.
A `surrogate_study` (ADR 0037 D6, M04 spec §10.3) by `admit_surrogate_study`: its parent resolves
to a registered variant (`invalid_request` at `/body/parent/variant_sha256`) and its plan is
registered for that parent with every request inside the box, the hard domain and the data domain
(`invalid_request` at `/body/plan_id`, detail `reason` the plan guard's code); an `it<i>`,
i ≥ 2, is admitted only when the project's manifests of `it1` … `it<i−1>` of the same parent each
failed on the coverage test alone (`iteration_not_permitted`, spec §18 A1.2); then steps 7–8.
An `optimize` (ADR 0071, OPT design §4.10) by `admit_optimize`: an audited NLP solver on this
platform (`unsupported`, `detail.code = nlp_solver_unavailable`, pointer `/operation`), then steps
7–8; the revision, the request and the policies are judged in the job, whose report says why.

**Only tightening is admitted** (I3). The effective check policy keeps `REGISTERED_POLICY_ID`, so
tightening factor 1 is the registered policy byte for byte (R5); the effective solve policy is the
resolved one with `max_property_calls` replaced when the request lowers it, and it is the one
hashed and stored (ADR 0020 D3).
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Final

from openflowsheet.adapters import variants
from openflowsheet.application.errors import ApiError
from openflowsheet.application.job_requests import (
    Budgets,
    ExperimentBody,
    OptimizeBody,
    ReproduceBody,
    SolveBody,
    SurrogateStudyBody,
    WarmStartDeclaration,
)
from openflowsheet.application.model_builders import SurrogateResolver
from openflowsheet.application.policy_types import Limits
from openflowsheet.application.revision_run import Route, select_solve_route
from openflowsheet.application.store import ProjectStore
from openflowsheet.application.validation import validate
from openflowsheet.canonical import file_sha256
from openflowsheet.models.c1 import COMPONENTS as C1_COMPONENTS
from openflowsheet.numerics.solve_record import SolvePolicy
from openflowsheet.orchestrator.policies import (
    APPLICATION_POLICIES,
    DEFAULT_POLICY_ID,
    REGISTERED_POLICY_IDS,
    SolvePath,
    resolve_policy,
    route_admits,
    unapplied_on_route,
)
from openflowsheet.orchestrator.policy_validation import is_project_policy_id
from openflowsheet.records.stack import StoreStack
from openflowsheet.studies.surrogate.iterations import StoredManifest
from openflowsheet.studies.surrogate.iterations import predecessors as iteration_predecessors
from openflowsheet.studies.surrogate.plan import PlanRefusedError
from openflowsheet.studies.surrogate.study import prepare
from openflowsheet.verify.kind_tolerance import KIND_TOLERANCE
from openflowsheet.verify.verdict import REGISTERED_POLICY_ID, CheckPolicy

__all__ = [
    "POLICY_UNSUPPORTED_ON_ROUTE",
    "SOLVE_POLICY_NOT_FOUND",
    "SolveAdmission",
    "admit_budgets",
    "admit_experiment",
    "admit_optimize",
    "admit_surrogate_study",
    "stored_surrogate_manifests",
    "surrogate_resolver",
    "v2_compiled_request_refusal",
    "admit_reproduce",
    "admit_solve",
    "policy_id_refusal",
    "resolve_policies",
]

#: R2.3: (policy id, route) pairs a named policy may not run on, each logged with the untyped
#: error that put it here. Empty: no registered pair raised untyped over the corpus (W3a.4).
POLICY_UNSUPPORTED_ON_ROUTE: Final[frozenset[tuple[str, SolvePath]]] = frozenset()
#: ADR 0078 D4.6: `detail.code` of a project policy's id the project has not registered.
SOLVE_POLICY_NOT_FOUND: Final = "solve_policy_not_found"


@dataclass(frozen=True)
class SolveAdmission:
    """What an admitted solve runs: the route, and the policies and budgets in effect."""

    revision_id: str
    route: Route
    #: The id as submitted (`"default"` or a registered id) — `solve-path.json`'s
    #: `policy_requested`; `request_sha256` hashes the request as submitted (R2.3).
    policy_requested: str
    #: The resolved and tightened policy: `RunResult.policy_id`/`policy_sha256` and
    #: `solve-policy.json` carry it.
    policy: SolvePolicy
    check_policy: CheckPolicy
    #: The job's wall-time budget: the request's, else the capability's default, else none.
    wall_time_s: float | None


def _error(code: Any, message: str, **detail: Any) -> ApiError:
    return ApiError(code=code, message=message, retryable=code == "limit_exceeded", detail=detail)


def admit_solve(
    revision_id: str,
    document: Mapping[str, Any] | None,
    body: SolveBody,
    *,
    budgets: Budgets,
    limits: Limits,
    active_jobs: int,
    surrogates: SurrogateResolver | None = None,
    records: StoreStack | None = None,
    warm_source_found: bool = False,
    project_policies: Mapping[str, SolvePolicy],
) -> SolveAdmission | ApiError:
    """§5.3's semantic admission of `body` for the stored revision `document` (`None` when the
    store has no revision `revision_id`). `limits` are the caller's capability's; `active_jobs`
    counts the caller's queued and running jobs; `surrogates` resolves the project's
    SurrogateManifests for the binder (M04 spec §8.2, `surrogate_resolver`);
    `warm_source_found` says whether `body.warm_start.job_id` names a `solve` job of the project
    that holds a solution state (the store's `solution_of_job`); `project_policies` are the
    project's registered solve policies by id (ADR 0078 D4.6, `solve_policy_registry.load`);
    `records` is the project's record stack, read by steps 2 and 3 for a v2 revision on the
    compiled route (`validation.v2_admission`, R-1084)."""
    # 1. The revision exists.
    if document is None:
        return _error("not_found", f"no revision {revision_id!r}", revision_id=revision_id)

    # 2. It is ready for simulation.
    report = validate(document, "simulation", surrogates=surrogates, records=records)
    if report.status != "READY_FOR_SIMULATION":
        return _error(
            "revision_not_ready",
            f"revision {revision_id!r} validates {report.status}, not READY_FOR_SIMULATION",
            report=report.as_document(),
        )

    # 3. A route exists (R2.6; `v2_compiled`, LINE07-SL-18-R ruling 1).
    route = select_solve_route(document, surrogates=surrogates, records=records)
    if not isinstance(route, Route):
        return _error(
            "revision_unsupported",
            f"no solve route binds revision {revision_id!r}",
            unbound=route.reason,
            hint=route.hint,
        )

    # 3a. The request names nothing the v2-compiled route does not build.
    if route.solve_path == "v2_compiled":
        refused = v2_compiled_request_refusal(body)
        if refused is not None:
            return refused

    # 4–6. The policies the solve runs under.
    resolved = resolve_policies(route, body, project_policies)
    if isinstance(resolved, ApiError):
        return resolved
    policy, check_policy = resolved

    # 6a. A declared start's source and units (ADR 0070).
    if body.warm_start is not None:
        refused = admit_warm_start(document, body.warm_start, warm_source_found)
        if refused is not None:
            return refused

    # 7–8. The wall time and the caller's active jobs are within the capability's limits.
    wall_time_s = admit_budgets(budgets, limits, active_jobs)
    if isinstance(wall_time_s, ApiError):
        return wall_time_s

    return SolveAdmission(
        revision_id=revision_id,
        route=route,
        policy_requested=body.policy_id,
        policy=policy,
        check_policy=check_policy,
        wall_time_s=wall_time_s,
    )


#: Step 3a's members, in the order they are judged, with their pointers (SL-18-R §8.3).
_V2_COMPILED_UNBUILT: Final = (
    ("warm_start", "/body/warm_start"),
    ("check_tolerances", "/body/check_tolerances"),
    ("max_property_calls", "/body/max_property_calls"),
)


def v2_compiled_request_refusal(body: SolveBody) -> ApiError | None:
    """Step 3a (LINE07-SL-18-R §8.3, §5.4 G-2): the first member of `body` the v2-compiled
    route does not apply, refused `unsupported`, `construct_unavailable(<member>:v2_compiled,
    unassigned)` at its pointer, or `None`. The route applies no start source, its checks read
    `KIND_TOLERANCE` and it meters no property calls; no work order builds these yet, so the
    foundation is `unassigned` (DECISION F8-SL18e-1). Shared by admission and the job runner's
    `resolve` stage."""
    declared = {
        "warm_start": body.warm_start is not None,
        "check_tolerances": bool(body.check_tolerances),
        "max_property_calls": body.max_property_calls is not None,
    }
    for member, pointer in _V2_COMPILED_UNBUILT:
        if declared[member]:
            construct = f"{member}:v2_compiled"
            return _error(
                "unsupported",
                f"construct_unavailable({construct}, unassigned)",
                pointer=pointer,
                construct=construct,
                foundation="unassigned",
            )
    return None


def admit_warm_start(
    document: Mapping[str, Any], declaration: WarmStartDeclaration, source_found: bool
) -> ApiError | None:
    """Step 6a (ADR 0070 D1; X02 design note §5.1 A1, A2): `None` when the declared start is
    admissible, else the first refusal. A1: `job_id` names a `solve` job of this project holding
    a `solution_state` artifact (`source_found`, any certificate status). A2: each `coupling` key
    is an instance id of the revision; whether that instance is an external unit of the bound
    route is the run's compatibility check, recorded, not refused."""
    if declaration.job_id is not None and not source_found:
        return _error(
            "invalid_request",
            f"warm_start_source_missing({declaration.job_id})",
            pointer="/body/warm_start/job_id",
        )
    if declaration.coupling is not None:
        instances = {
            str(item.get("id"))
            for item in document.get("instances") or ()
            if isinstance(item, Mapping)
        }
        for key in declaration.coupling:
            if key not in instances:
                return _error(
                    "invalid_request",
                    f"warm_start_unit_unknown({key})",
                    pointer=f"/body/warm_start/coupling/{key}",
                )
    return None


def policy_id_refusal(
    policy_id: str, project_policies: Mapping[str, SolvePolicy]
) -> ApiError | None:
    """§5.3 step 4's judgment of a requested id, or `None` when it names a policy: `"default"`,
    an offered id, or a project policy's id (ADR 0078 D4.1) registered in `project_policies`.
    A policy the registry registers but the contract does not offer is `unsupported` (V17 spec
    F3; `v17-c1` B3: "no registered solve policy" was false for it); an unregistered project
    policy's id is `not_found` with `detail.code = solve_policy_not_found`; any other id stays
    `not_found`. Shared with `get_solve_policy`, which refuses as admission does."""
    if policy_id == DEFAULT_POLICY_ID or policy_id in APPLICATION_POLICIES:
        return None
    if is_project_policy_id(policy_id):
        if policy_id in project_policies:
            return None
        return ApiError(
            code="not_found",
            message=f"{SOLVE_POLICY_NOT_FOUND}: no solve policy {policy_id!r} is registered in "
            "this project",
            retryable=False,
            detail={"code": SOLVE_POLICY_NOT_FOUND, "policy_id": policy_id},
        )
    if policy_id in REGISTERED_POLICY_IDS:
        return _error(
            "unsupported",
            f"solve policy {policy_id!r} is registered but not offered in v0.1",
            policy_id=policy_id,
            offered=sorted(APPLICATION_POLICIES),
        )
    return _error(
        "not_found",
        f"no registered solve policy {policy_id!r}",
        policy_id=policy_id,
        registered=sorted(APPLICATION_POLICIES),
    )


def resolve_policies(
    route: Route, body: SolveBody, project_policies: Mapping[str, SolvePolicy]
) -> tuple[SolvePolicy, CheckPolicy] | ApiError:
    """§5.3 steps 4–6 on an admitted route: the effective solve policy and check policy of `body`,
    or the first refusal. Pure, and shared by admission and the job runner, which re-resolves a
    job's request at its `resolve` stage (§6.4) rather than trusting a stored copy, each with the
    project's registered policies (ADR 0078 D4.6)."""
    # 4. The policy is `"default"`, offered or the project's, and not refused on this route.
    refused = policy_id_refusal(body.policy_id, project_policies)
    if refused is not None:
        return refused
    if is_project_policy_id(body.policy_id):
        policy = project_policies[body.policy_id]
    else:
        resolved = resolve_policy(body.policy_id, route.solve_path)
        assert resolved is not None
        policy = resolved
    if not route_admits(policy, route.solve_path, unsupported=POLICY_UNSUPPORTED_ON_ROUTE):
        unapplied = unapplied_on_route(policy, route.solve_path)
        return _error(
            "unsupported",
            f"policy_unsupported_on_route({policy.policy_id},{route.solve_path})",
            policy_id=policy.policy_id,
            solve_path=route.solve_path,
            **({"members": list(unapplied)} if unapplied else {}),
        )

    # 5. Check tolerances only tighten (I3).
    for kind, value in sorted(body.check_tolerances.items()):
        if kind not in KIND_TOLERANCE:
            return _error(
                "invalid_request",
                f"check_tolerances names no registered quantity kind {kind!r}",
                pointer=f"/body/check_tolerances/{kind}",
                registered=sorted(KIND_TOLERANCE),
            )
        if not value <= KIND_TOLERANCE[kind]:
            return _error(
                "verification_weakening_refused",
                f"verification_weakening_refused({kind})",
                kind=kind,
                registered=KIND_TOLERANCE[kind],
                requested=value,
            )
    check_policy = CheckPolicy(
        policy_id=REGISTERED_POLICY_ID,
        tolerances={**KIND_TOLERANCE, **body.check_tolerances},
    )

    # 6. The property-call budget only tightens the policy's.
    if body.max_property_calls is not None:
        if body.max_property_calls > policy.max_property_calls:
            return _error(
                "budget_exceeds_ceiling",
                "budget_exceeds_ceiling(max_property_calls)",
                budget="max_property_calls",
                requested=body.max_property_calls,
                ceiling=policy.max_property_calls,
            )
        policy = replace(policy, max_property_calls=body.max_property_calls)

    return policy, check_policy


def admit_budgets(budgets: Budgets, limits: Limits, active_jobs: int) -> float | None | ApiError:
    """§5.3 steps 7–8, which bound any job, not only a solve: the job's wall-time budget (the
    request's, else the capability's default, else the ceiling, else none; §8.3), or the first
    refusal. Only the request's value is checked against the ceiling: the default and the ceiling
    are within it by the `Limits` invariant (ruling round 5b, S5)."""
    # 7. The wall time is within the capability's ceiling.
    wall_time_s = budgets.wall_time_s
    if (
        wall_time_s is not None
        and limits.max_wall_time_s is not None
        and wall_time_s > limits.max_wall_time_s
    ):
        return _error(
            "budget_exceeds_ceiling",
            "budget_exceeds_ceiling(wall_time_s)",
            budget="wall_time_s",
            requested=wall_time_s,
            ceiling=limits.max_wall_time_s,
        )
    if wall_time_s is None:
        wall_time_s = limits.default_wall_time_s
    if wall_time_s is None:
        wall_time_s = limits.max_wall_time_s

    # 8. The caller's active jobs are below the limit.
    refused = active_jobs_refusal(limits, active_jobs)
    if refused is not None:
        return refused
    return wall_time_s


def active_jobs_refusal(limits: Limits, active_jobs: int) -> ApiError | None:
    """§5.3 step 8: `limit_exceeded(max_active_jobs)` when the caller's `active_jobs` are not
    below the capability's limit. Admission checks it early; the store checks it again inside
    the accepting transaction, where the count cannot change (T07 review S4)."""
    if limits.max_active_jobs is not None and active_jobs >= limits.max_active_jobs:
        return _error(
            "limit_exceeded",
            "limit_exceeded(max_active_jobs)",
            limit="max_active_jobs",
            active_jobs=active_jobs,
            max_active_jobs=limits.max_active_jobs,
        )
    return None


def admit_reproduce(
    bundle_kind: str | None,
    body: ReproduceBody,
    *,
    budgets: Budgets,
    limits: Limits,
    active_jobs: int,
) -> float | None | ApiError:
    """§5.3's admission of a `reproduce`: the bundle artifact exists (`bundle_kind` is its
    registered kind, `None` when there is no such artifact) and is a `replay_bundle`, then steps
    7–8. The job's wall-time budget, or the first refusal."""
    if bundle_kind is None:
        return _error(
            "not_found",
            f"no artifact {body.bundle_artifact_id!r}",
            artifact_id=body.bundle_artifact_id,
        )
    if bundle_kind != "replay_bundle":
        return _error(
            "invalid_request",
            f"artifact {body.bundle_artifact_id!r} is a {bundle_kind}, not a replay_bundle",
            pointer="/body/bundle_artifact_id",
            kind=bundle_kind,
        )
    return admit_budgets(budgets, limits, active_jobs)


def admit_experiment(
    body: ExperimentBody,
    *,
    budgets: Budgets,
    limits: Limits,
    active_jobs: int,
) -> tuple[variants.Variant, float | None] | ApiError:
    """§3.5's admission of an `experiment`: the variant, then the inlet's components, then steps
    7–8. The resolved variant and the job's wall-time budget, or the first refusal."""
    model = body.model
    variant = variants.resolve(model.id, model.version, model.artifact_ref)
    if variant is None:
        return _error(
            "invalid_request",
            f"model {model.id!r} @ {model.version!r} with artifact_ref {model.artifact_ref!r} is "
            "not a registered variant at that SHA-256",
            pointer="/body/model/artifact_ref",
        )
    if body.inlet.components != C1_COMPONENTS:
        return _error(
            "invalid_request",
            f"the variant's components are {list(C1_COMPONENTS)}, in that order",
            pointer="/body/inlet/components",
        )
    if len(body.inlet.n) != len(body.inlet.components):
        return _error(
            "invalid_request",
            "n has one flow per component",
            pointer="/body/inlet/n",
        )
    wall_time_s = admit_budgets(budgets, limits, active_jobs)
    if isinstance(wall_time_s, ApiError):
        return wall_time_s
    return variant, wall_time_s


def stored_surrogate_manifests(store: ProjectStore, root: Path) -> list[StoredManifest]:
    """Every SurrogateManifest artifact of the project whose file is intact (its bytes hash to
    the row's SHA-256), with that SHA-256 — what an iteration's admission judges (spec §18
    A1.2). A file that no longer matches its row is not that manifest and is not read."""
    found = []
    for row in store.artifacts_of_kind("surrogate_manifest"):
        path = root / row.relpath
        if path.is_file() and file_sha256(path) == row.sha256:
            found.append(StoredManifest(row.sha256, json.loads(path.read_bytes())))
    return found


def surrogate_resolver(store: ProjectStore, root: Path) -> SurrogateResolver:
    """The binder's SurrogateManifest resolver over the project's artifact store (M04 spec §8.2;
    ADR 0037 D2; R-237's injection): the intact `surrogate_manifest` artifact whose SHA-256 is
    asked for, else `None`. The store is read only when a revision binds a surrogate."""

    def resolve(sha256: str) -> Mapping[str, Any] | None:
        for stored in stored_surrogate_manifests(store, root):
            if stored.sha256 == sha256:
                return stored.document
        return None

    return resolve


def admit_surrogate_study(
    body: SurrogateStudyBody,
    *,
    budgets: Budgets,
    limits: Limits,
    active_jobs: int,
    manifests: Callable[[], Sequence[StoredManifest]] = list,
) -> float | None | ApiError:
    """M04 spec §10.3's admission of a `surrogate_study`: the parent is a registered variant, the
    plan is registered for it and every request lies in the box, the hard domain and the data
    domain (spec §5.1, M04.A03); an `it<i>`, i ≥ 2, only when the earlier iterations' manifests
    permit it (`manifests`, read only then; spec §18 A1.2, `iteration_not_permitted`); then steps
    7–8. The job's wall-time budget, or the first refusal, with the guard's code in
    `detail.reason`. The budget of cold experiments is judged by the study against the cache."""
    parent = body.parent
    variant = variants.resolve(parent.model_id, parent.variant_id, parent.variant_sha256)
    if variant is None:
        return _error(
            "invalid_request",
            f"model {parent.model_id!r} @ {parent.variant_id!r} with SHA-256 "
            f"{parent.variant_sha256!r} is not a registered variant at that SHA-256",
            pointer="/body/parent/variant_sha256",
        )
    try:
        plan = prepare(variant, body.plan_id)
        if plan.iteration > 1:
            iteration_predecessors(variant, body.plan_id, manifests())
    except PlanRefusedError as refused:
        return _error(
            "invalid_request",
            str(refused),
            pointer="/body/plan_id",
            reason=refused.code,
        )
    return admit_budgets(budgets, limits, active_jobs)


def admit_optimize(
    body: OptimizeBody,
    *,
    budgets: Budgets,
    limits: Limits,
    active_jobs: int,
    solver_probe: Callable[[], Any] | None = None,
) -> float | None | ApiError:
    """OPT design §4.10's admission of an `optimize`: the audited solver probe (`solver_probe`,
    default `studies.nlp.closure.audited_solver`, which imports neither Pyomo nor cyipopt), then
    steps 7–8. Nothing else is judged here: a request the job cannot run ends `completed` with
    an `UNSUPPORTED` report. The job's wall-time budget, or the first refusal."""
    del body  # judged in the job (§4.10)
    if solver_probe is None:
        from openflowsheet.studies.nlp.closure import audited_solver  # noqa: PLC0415

        solver_probe = audited_solver
    if not solver_probe().available:
        return ApiError(
            code="unsupported",
            message="nlp_solver_unavailable",
            retryable=False,
            detail={"code": "nlp_solver_unavailable", "pointer": "/operation"},
        )
    return admit_budgets(budgets, limits, active_jobs)
