"""The route `dae-bdf` 1.0.0 of the run kind `transient` (ADR 0066 D10 to D13; ADR 0083 D7;
TX-design section 7).

`route(host)` binds the documents `revision` and `dynamic_scenario`, opens the run at t0, steps it
with `bdf.variable` under the policy `TX-dynamic-v1` and the request's options, and gives the job
its trajectory in chunks as it goes, then its result document. A typed end of the run is a
completed job with its result: the trajectory up to it holds. What keeps a run from starting is a
typed refusal, at the member of the request that it is about.

An interrupted job keeps the rows it has, with a manifest that says it is not complete, and the
checkpoints it wrote. What the run decides is recorded beside the trajectory
(`dynamic/decisions.py`). A job with `resume_from` goes on from a checkpoint: it opens nothing at
t0, its rows, events and counts are those of the run that was not interrupted, and its result has
the whole trajectory, of which the first chunks are the earlier job's.

A run with a co-simulated unit stores its exchanges beside the trajectory
(`dynamic/exchange_record.py`), and with each checkpoint the state that the unit exported. Of a unit
that exports none there are no checkpoints: the run says so and is not resumed.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import TYPE_CHECKING, Any, Final

from openflowsheet.application.errors import ApiErrorCode, ApplicationError, api_error
from openflowsheet.application.jobs.interrupt import JobInterrupted
from openflowsheet.application.v2_dynamic import DynamicBinding, bind_dynamic
from openflowsheet.application.v2_dynamic_run import LedgerRefusedError, run_problem
from openflowsheet.application.v2_scenario import DynamicRefusedError
from openflowsheet.application.v2_time_result import (
    Jumps,
    notices_of,
    result_document,
    run_notices,
)
from openflowsheet.application.v2_time_run import TimedRun, prepared
from openflowsheet.application.v2_time_start import StartRefusedError
from openflowsheet.canonical import canonical_json, document_sha256
from openflowsheet.dynamic.checkpoint import CheckpointError, Envelope, program_sha256
from openflowsheet.dynamic.exchange import not_exported, stateless
from openflowsheet.dynamic.options import (
    OptionsRefusedError,
    TransientOptions,
    flowsheet_norm,
    options_of,
)
from openflowsheet.dynamic.record import SLOPED
from openflowsheet.dynamic.stepper import Along
from openflowsheet.orchestrator.dynamic_policy import TX_DYNAMIC_V1
from openflowsheet.orchestrator.policies import DEFAULT_POLICY_ID
from openflowsheet.runs.route import RunAnswer, RunHost
from openflowsheet.runs.time_files import TimeFiles
from openflowsheet.schema_check import validate_document
from openflowsheet.verify.trajectory import StoredRun, TrajectoryCertificate, certify_trajectory

if TYPE_CHECKING:
    from openflowsheet.dynamic.run_state import RunState
    from openflowsheet.dynamic.stepper import RunResult
    from openflowsheet.dynamic.weights import WeightedNorm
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
        binding = bound()
        files = _files(host, binding, options)
        made = prepared(binding, options, TX_DYNAMIC_V1, files.body)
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
    try:
        return _run(host, made, options, files, bound)
    except JobInterrupted:
        files.interrupted()
        raise


ROUTES: Final[Mapping[str, Callable[[RunHost], RunAnswer]]] = {"dae-bdf": route}

#: The request's role of each document that a `Refusal` names.
_ROLES: Final[Mapping[str, str]] = {"revision": REVISION, "scenario": SCENARIO}


def _files(host: RunHost, binding: DynamicBinding, options: TransientOptions) -> TimeFiles:
    """Raises `CheckpointError`. A run whose unit exports no state wrote no checkpoint, so the one
    that is given is another run's; the refusal then says why there is none to give."""
    own, exchange = _envelope(host, binding), binding.exchange
    problem, every = binding.problem, options.checkpoint_every
    kinds = {name: problem.topology.kinds[name] for name in problem.variable_ids}
    try:
        files = TimeFiles(host, own, kinds, TX_DYNAMIC_V1, every, SLOPED)
        if exchange is not None:
            files.exchange(exchange)
    except CheckpointError as error:
        if exchange is None or not stateless(exchange.child):
            raise
        coded = not_exported(exchange.instance)
        raise _refused([(coded, "/body/resume_from", "")], str(error)) from error
    return files


# -- the run ---------------------------------------------------------------------------------------


def _run(
    host: RunHost,
    made: TimedRun,
    options: TransientOptions,
    files: TimeFiles,
    bound: Callable[[], DynamicBinding],
) -> RunAnswer:
    jumps, follow = Jumps(), _Follow(host, made)
    files.checkpoints.notices = lambda result: run_notices(made, result, jumps)

    def on_row(state: RunState) -> None:
        files.recorder(state)
        jumps(state)
        follow(state)

    made.control.log = files.log
    # what an event writes for the first time had its value of the start; a checkpoint's come first
    files.log.states = {**made.given.spec.assigned.values, **files.log.states}
    on_exchange = None if files.exchanges is None else files.exchanges.made.append
    along = Along(on_row, files.checkpoints, made.control, on_exchange, files.child_state)
    result = made.along(along)
    files.finish()
    notices = notices_of(made, result, jumps)

    def rebound() -> Any:
        return run_problem(bound())

    facts = [(t, coded) for t, coded in notices if coded.code in _FACTS]
    norm = flowsheet_norm(options, made.binding.problem, made.binding.revision.document)
    certificate = _certificate(norm, result, files, facts, rebound)
    document = result_document(made, result, notices, certificate, files)
    validate_document(RESULT_SCHEMA, document)
    answer = host.output("run_result", RESULT, canonical_json(document))
    return RunAnswer(answer, certificate.status)


#: The notices that the certificate repeats.
_FACTS: Final = frozenset({"state_jump", "event_in_band", "dae_index_near_singular"})


def _certificate(
    norm: WeightedNorm,
    result: RunResult,
    files: TimeFiles,
    facts: Sequence[tuple[float, Coded]],
    rebound: Callable[[], Any],
) -> TrajectoryCertificate:
    """Of the stored rows and the decision record of the whole run, as a reader has them, and of the
    problem bound anew."""
    signature, groups = files.decided()
    stored = StoredRun(
        bind=rebound,
        norm=norm,
        rows=files.rows(),
        signature=signature,
        groups=groups,
        ledger=result.ledger_document(),
        facts=facts,
        end=result.end,
        resumed_at=files.resumed_at,
        exchanges=files.exchanged(),
    )
    return certify_trajectory(stored)


class _Follow:
    """The job's side of each accepted row: the interruption check and the progress in time. The
    segments are counted from the job's own start."""

    def __init__(self, host: RunHost, made: TimedRun) -> None:
        self._host = host
        self._horizon = made.binding.spec.horizon
        self._told = -1.0
        self._segment = 0 if isinstance(made.opening, Mapping) else -1

    def __call__(self, state: RunState) -> None:
        opened = state.history[0].order == 0
        if opened:
            self._segment += 1
        t0, t_end = self._horizon.t0, self._horizon.t_end
        part = (state.t - t0) / (t_end - t0)
        if opened or part >= self._told + _PROGRESS or state.t >= t_end:
            self._told = part
            self._host.progress(time_s=state.t, time_end_s=t_end, segment=self._segment)
        else:
            self._host.check()


# -- the request -----------------------------------------------------------------------------------


def _options(request: Mapping[str, Any]) -> TransientOptions:
    """The request's options with their defaults, its policy judged first. `default` is the kind's
    one policy (ADR 0066 Amendment 3 C-4)."""
    policy = request.get("policy_id")
    if policy not in (None, DEFAULT_POLICY_ID, TX_DYNAMIC_V1.policy_id):
        message = f"a run of kind transient has the policy {TX_DYNAMIC_V1.policy_id}"
        raise api_error("not_found", message, pointer="/policy_id")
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


def _envelope(host: RunHost, binding: DynamicBinding) -> Envelope:
    """What this run and its checkpoints have in common."""
    request = host.request
    inputs = {role: document_sha256(_document(host, role)) for role in (REVISION, SCENARIO)}
    inputs["options"] = document_sha256(dict(request.get("options", {})))
    inputs["policy"] = document_sha256(TX_DYNAMIC_V1.as_document())
    inputs["data_lock"] = binding.data_lock_sha256
    inputs["program"] = program_sha256()
    rows = [("run_kind", *_KIND), ("solver_route", *_ROUTE)]
    version = binding.problem.backend.metadata.model_version
    return Envelope(_KIND, _ROUTE, inputs, version, rows, BODY_SCHEMA)
