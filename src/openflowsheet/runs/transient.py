"""The route `dae-bdf` 1.0.0 of the run kind `transient` (ADR 0066 D10 to D13; ADR 0083 D7;
TX-design section 7).

`route(host)` binds the documents `revision` and `dynamic_scenario`, opens the run at t0, steps it
with `bdf.variable` under the policy `TX-dynamic-v1` and the request's options, and gives the job
its trajectory in chunks as it goes, then its result document. A typed end of the run is a
completed job with its result: the trajectory up to it holds. What keeps a run from starting is a
typed refusal, at the member of the request that it is about.

An interrupted job keeps the rows it has, with a manifest that says it is not complete. A start from
a checkpoint is refused `checkpoint_unsupported`: no checkpoint is written yet.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import TYPE_CHECKING, Any, Final

from openflowsheet.application.errors import ApiErrorCode, ApplicationError, api_error
from openflowsheet.application.jobs.interrupt import JobInterrupted
from openflowsheet.application.v2_dynamic import DynamicBinding, bind_dynamic
from openflowsheet.application.v2_dynamic_run import LedgerRefusedError, run_problem
from openflowsheet.application.v2_scenario import DynamicRefusedError
from openflowsheet.application.v2_time_run import TimedRun, prepared
from openflowsheet.application.v2_time_start import StartRefusedError
from openflowsheet.canonical import canonical_json, document_sha256
from openflowsheet.dynamic.checkpoint import Envelope
from openflowsheet.dynamic.options import (
    OptionsRefusedError,
    TransientOptions,
    flowsheet_norm,
    options_of,
)
from openflowsheet.dynamic.record import SLOPED
from openflowsheet.orchestrator.dynamic_policy import TX_DYNAMIC_V1
from openflowsheet.runs.route import RunAnswer, RunHost
from openflowsheet.runs.time_files import TimeFiles
from openflowsheet.runs.transient_result import Jumps, notices_of, result_document
from openflowsheet.schema_check import validate_document
from openflowsheet.verify.trajectory import StoredRun, TrajectoryCertificate, certify_trajectory

if TYPE_CHECKING:
    from openflowsheet.dynamic.run_state import RunState
    from openflowsheet.dynamic.stepper import RunResult
    from openflowsheet.registry.tokens import Coded

__all__ = ["RESULT", "ROUTES", "route"]

REVISION: Final = "revision"
SCENARIO: Final = "dynamic_scenario"
RESULT: Final = "result.json"
RESULT_SCHEMA: Final = "transient-result.schema.json"
BODY_SCHEMA: Final = "transient-checkpoint.schema.json"
_KIND: Final = ("transient", "1.0.0")
_ROUTE: Final = ("dae-bdf", "1.0.0")
#: A progress event is given when this part of the horizon has passed since the last one.
_PROGRESS: Final = 0.01


def route(host: RunHost) -> RunAnswer:
    options = _options(host.request)
    documents = {role: _document(host, role) for role in (REVISION, SCENARIO)}

    def bound() -> DynamicBinding:
        revision, scenario = documents[REVISION], documents[SCENARIO]
        return bind_dynamic(revision, scenario, host.records, policy=TX_DYNAMIC_V1)

    try:
        made = prepared(bound(), options, TX_DYNAMIC_V1)
    except DynamicRefusedError as error:
        found = [
            (refusal.coded, f"/documents/{_ROLES[refusal.document]}", refusal.pointer)
            for refusal in error.refusals
        ]
        raise _refused(found, str(error)) from error
    except OptionsRefusedError as error:
        raise _option_refused(error) from error
    except LedgerRefusedError as error:
        raise _refused([(error.coded, f"/documents/{REVISION}", "")], str(error)) from error
    except StartRefusedError as error:
        pointer = "/initial_condition"
        found = [(error.coded, f"/documents/{SCENARIO}", pointer)]
        raise _refused(found, str(error)) from error
    envelope = _envelope(host, made)
    every = options.checkpoint_every
    ids = made.given.problem.variable_ids
    files = TimeFiles(host, envelope, ids, TX_DYNAMIC_V1, every, SLOPED)
    try:
        return _run(host, made, options, files, bound)
    except JobInterrupted:
        files.interrupted()
        raise


ROUTES: Final[Mapping[str, Callable[[RunHost], RunAnswer]]] = {"dae-bdf": route}

#: The request's role of each document that a `Refusal` names.
_ROLES: Final[Mapping[str, str]] = {"revision": REVISION, "scenario": SCENARIO}


# -- the run ---------------------------------------------------------------------------------------


def _run(
    host: RunHost,
    made: TimedRun,
    options: TransientOptions,
    files: TimeFiles,
    bound: Callable[[], DynamicBinding],
) -> RunAnswer:
    jumps, follow = Jumps(), _Follow(host, made, files, options.checkpoint_every)

    def on_row(state: RunState) -> None:
        files.recorder(state)
        jumps(state)
        follow(state)

    before = made.binding.problem.jacobians
    result = made.run(on_row)
    count = made.binding.problem.jacobians - before
    files.finish()
    notices = notices_of(made, result, jumps)

    def rebound() -> Any:
        return run_problem(bound())

    facts = [(t, coded) for t, coded in notices if coded.code in _FACTS]
    certificate = _certificate(made, options, result, files, facts, rebound)
    document = result_document(made, result, notices, certificate, files.described(), count)
    validate_document(RESULT_SCHEMA, document)
    answer = host.output("run_result", RESULT, canonical_json(document))
    return RunAnswer(answer, certificate.status)


#: The notices that the certificate repeats.
_FACTS: Final = frozenset({"state_jump", "event_in_band", "dae_index_near_singular"})


def _certificate(
    made: TimedRun,
    options: TransientOptions,
    result: RunResult,
    files: TimeFiles,
    facts: Sequence[tuple[float, Coded]],
    rebound: Callable[[], Any],
) -> TrajectoryCertificate:
    """Of the stored rows, as a reader has them, and of the problem bound anew."""
    stored = StoredRun(
        bind=rebound,
        norm=flowsheet_norm(options, made.binding.problem, made.binding.revision.document),
        rows=files.rows(),
        signature=made.opening.record.signature,
        groups=result.groups,
        ledger=result.ledger_document(),
        facts=facts,
        end=result.end,
    )
    return certify_trajectory(stored)


class _Follow:
    """The job's side of each accepted row: the interruption check, the progress in time and, at
    the cadence of the checkpoints, a chunk of the trajectory."""

    def __init__(self, host: RunHost, made: TimedRun, files: TimeFiles, every: int) -> None:
        self._host, self._files, self._every = host, files, every
        self._horizon = made.binding.spec.horizon
        self._told = -1.0
        self._segment, self._steps = -1, 0

    def __call__(self, state: RunState) -> None:
        opened = state.history[0].order == 0
        if opened:
            self._segment += 1
        else:
            self._steps += 1
            if self._steps % self._every == 0:
                self._files.close_chunk()
        t0, t_end = self._horizon.t0, self._horizon.t_end
        part = (state.t - t0) / (t_end - t0)
        if opened or part >= self._told + _PROGRESS or state.t >= t_end:
            self._told = part
            self._host.progress(time_s=state.t, time_end_s=t_end, segment=self._segment)
        else:
            self._host.check()


# -- the request -----------------------------------------------------------------------------------


def _options(request: Mapping[str, Any]) -> TransientOptions:
    """The request's options with their defaults, its policy and its start judged first."""
    policy = request.get("policy_id")
    if policy not in (None, TX_DYNAMIC_V1.policy_id):
        message = f"a run of kind transient has the policy {TX_DYNAMIC_V1.policy_id}"
        raise api_error("not_found", message, pointer="/policy_id")
    if request.get("resume_from") is not None:
        code, kind = "checkpoint_unsupported", _KIND[0]
        message = f"{code}({kind})"
        raise api_error("unsupported", message, code=code, kind=kind, pointer="/resume_from")
    try:
        return options_of(request.get("options", {}))
    except OptionsRefusedError as error:
        raise _option_refused(error) from error


def _option_refused(error: OptionsRefusedError) -> ApplicationError:
    return _refused([(c, "/options", pointer) for c, pointer in error.refusals], str(error))


def _document(host: RunHost, role: str) -> dict[str, Any]:
    found = host.document(role)
    assert found is not None  # admission's: the kind needs it
    return found


def _refused(refusals: Sequence[tuple[Coded, str, str]], message: str) -> ApplicationError:
    """One error for `refusals`, each (what, the member of the request, the pointer in it). The
    detail is the first's, `refusals` has all."""
    listed = [
        {**coded.as_document(), "pointer": f"{member}{'' if at == '/' else at}"}
        for coded, member, at in refusals
    ]
    first = refusals[0][0]
    schema = first.code == "schema_invalid"
    code: ApiErrorCode = "invalid_request" if schema else "unsupported"
    detail = {**first.params, "code": first.code, "pointer": listed[0]["pointer"]}
    return api_error(code, message, **detail, refusals=listed)


def _envelope(host: RunHost, made: TimedRun) -> Envelope:
    """What this run and its checkpoints have in common."""
    request = host.request
    inputs = {role: document_sha256(_document(host, role)) for role in (REVISION, SCENARIO)}
    inputs["options"] = document_sha256(dict(request.get("options", {})))
    inputs["policy"] = document_sha256(TX_DYNAMIC_V1.as_document())
    inputs["data_lock"] = made.binding.data_lock_sha256
    rows = [("run_kind", *_KIND), ("solver_route", *_ROUTE)]
    version = made.binding.problem.backend.metadata.model_version
    return Envelope(_KIND, _ROUTE, inputs, version, rows, BODY_SCHEMA)
