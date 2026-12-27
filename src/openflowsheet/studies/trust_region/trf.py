"""The TRF runner and its subproblem solver (M05 design note §6.7; ADR 0038 D1, D4, D8; R-260,
R-263).

**The subproblem solver** is `openflowsheet_trsp_ipopt`, registered here at import: Pyomo's `IPOPT`
shell plugin with the executable pinned to the audited `<sys.prefix>/bin/ipopt` (validated, so it
works with no `ipopt` on `PATH`; probe P10) and the options `M05-trsp-ipopt-v1`. TRF needs the ASL
executable: it passes `keepfiles` and `tee` to its subproblem solver, which PyNumero's cyipopt
refuses (probe P8).

**A run** (`run_trf`) checks the pin first — any mismatch raises `TrustRegionUnsupportedError` and
nothing runs — then the basis (R-277, design note §6.6): every `ExternalFunction` of the projection
needs an `EFBasis`, or TRF would silently use its default b ≡ 0, under which a PMP can be infeasible
at iteration 0 (probe P14 a). A missing or incomplete basis, a basis for an unknown EF, or a zero
basis on any projection but TR-E1's exempt oracle raises `TrfConfigurationRefusedError`
(`TRF_CONFIGURATION_REFUSED(<reason>)`) and nothing runs; TR-E1 is given the explicit, test-only
`zero_basis`, which the run records as `basis: zero`. Then it gives every holder of the projection
the run's `RunState` and budgets, and **pre-flights** the start (R-276, design note §4 P13, §16.3):
every holder is asked for its values at x₀ — the request TRF's `EFReplacement.exitNode` makes first,
inside a bare `except:` that swallows a refusal and sets the holder variable to 0. A refusal there
is `TRF_TRUTH_REFUSED(start:<status>:<reason>)` and TRF is never invoked; otherwise TRF's own start
evaluation is a memo hit, and the ledger's `trf_start_value` request is the pre-flight's, so §8.3's
request identity is unchanged. Then it puts a `TrfLogHandler` on `pyomo.contrib.trustregion` at INFO
with propagation off, captures `stdout` (TRF's `EXIT:` prints and its `model.display()`), and calls
`SolverFactory("trustregion").solve(model, decisions, rule, **config)`, with `rule` the basis as
TRF's `ext_fcn_surrogate_map_rule` — the configuration goes to `solve()`, never to the constructor
(probe P8). The outcome is design note §6.7's:

- `TRF_TRUTH_REFUSED(<status>:<reason>)` whenever a holder refused during the run, whatever TRF
  returned or printed (R-276's backstop): a swallowed refusal can be followed by a run that ends
  "optimal", so TRF's own account cannot be trusted after one;
- `TRF_SUBPROBLEM_FAILED` for TRF's `ArithmeticError("EXIT: Model solve failed …")`;
- `TRF_ERROR(<exception class>)` for anything else raised, including the `ValueError` of TRF's DOF
  check, and `TRF_ERROR(exit_mismatch | log | theta_recheck | trf_map)` when what TRF returned does
  not read back;
- otherwise `trf_state.classify_exit`, from the `EXIT:` lines, the log and **θ re-checked from
  the returned model** (R-279): `TRF_CONVERGED` (≥ 1 accepted TRSP step, the final one neither
  rejected nor radius-limited), `TRF_EXIT_UNVERIFIED(<reason>)` (R-401: an "Optimal" exit whose
  final step was rejected or radius-limited), `TRF_EXIT_WITHOUT_STEP`, `TRF_FEASIBLE_STALLED`,
  `TRF_STALLED_INCONSISTENT` or `TRF_MAX_ITERATIONS`. All but `TRF_STALLED_INCONSISTENT` keep
  TRF's clone.

The precedence (R-299, design note §17.4): `TRF_TRUTH_REFUSED` (the backstop); then θ_recheck
above the feasibility termination is `TRF_STALLED_INCONSISTENT` whatever the `EXIT:` line claims
(an "Optimal" line whose own logged θ and step agree with it included); then
`TRF_EXIT_WITHOUT_STEP`; then `TRF_EXIT_UNVERIFIED`; then `TRF_CONVERGED` or
`TRF_FEASIBLE_STALLED`. `TRF_ERROR(exit_mismatch)`
stays a line that disagrees with TRF's own log — a defect, never retried. Every run TRF returned
from records `exit_claim` (`optimal`, `feasible` or `None`), `theta_logged` (the last logged
iteration's θ, which TRF's termination read) beside `theta_recheck`, and
`final_state_is_last_truth_point`: whether, for every holder, the inputs the returned model holds
are, bitwise (zeros normalized, as the memo keys them), those of the holder's last request before
the re-check — `False` points at a TRF that terminated on a state other than the one it returned.
Every run with a logged TRSP records R-401's `final_step_ratio` s_K/Δ_K and
`final_step_at_box_bound` (a bounded decision of the returned model within 1e-6 scaled of its box
bound; `None` when TRF returned no model).

The re-check is `TRF.py`'s own feasibility measure, Σᵢ |yᵢ − dᵢ(w)| over its holder variables,
evaluated on the returned clone while the holders still serve the run: every truth value it needs
is one TRF requested at that state, so it is all memo hits, recorded in the ledger. It is
`TrfRun.theta_recheck` for every run TRF returned from. TRF itself is not patched (the pin, R-260):
only its labelling is guarded.

For the outcomes that keep the clone, the projection's omitted rows are evaluated at the returned
state and recorded as `TrfRun.omitted_rows_final` (R-274's fact 4), and so are the pins of its
eliminated zero flows, `TrfRun.zero_pins_final` (R-296); the returned state is mapped back to
every spec variable, with +0.0 for each eliminated flow, as `TrfRun.final_state`. Those are the
hooks P2 reads: P2 (stage B's parent checks, design note §7.4) is not built yet, and a failed
check there is `PROJECTION_DISAGREES`; the run's own outcome does not change.

`stdout` capture is process-global, so there is **one TRF run per process**: a second concurrent
call raises rather than interleaving.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import logging
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final, NamedTuple

import pyomo.environ as pyo
from pyomo.opt import SolverFactory
from pyomo.solvers.plugins.solvers.IPOPT import IPOPT

from openflowsheet.canonical import document_sha256, encode_doubles
from openflowsheet.studies.trust_region.checks import AT_BOUND_SCALED
from openflowsheet.studies.trust_region.holders import ColdBudget, RunState, TruthRefused
from openflowsheet.studies.trust_region.projection import OmittedRowsCheck, Projection
from openflowsheet.studies.trust_region.trf_state import (
    RETURNS_MODEL,
    TRF_PACKAGE,
    TRF_SUBPROBLEM_FAILED,
    TRSP_OPTIONS,
    TRSP_SOLVER_ALIAS,
    EFBasis,
    IterationRecord,
    ReadinessReason,
    TrfConfigurationRefusedError,
    TrfLogError,
    TrfLogHandler,
    basis_refusals,
    classify_exit,
    exit_claim,
    final_step_ratio,
    framework_readiness,
    last_accepted,
    reconstruct_filter,
    trf_error,
    trsp_executable,
    truth_refused,
)

#: TRF's message when a subproblem does not terminate optimally (`interface.solveModel`).
_SUBPROBLEM_FAILED_PREFIX: Final = "EXIT: Model solve failed"
_RUN_LOCK = threading.Lock()

#: A basis built on the projection inside the run, before TRF starts (S33, `run_trf`).
BasisFor = Callable[[Projection], Mapping[str, EFBasis]]


@SolverFactory.register(TRSP_SOLVER_ALIAS, doc="M05-trsp-ipopt-v1: the audited Ipopt executable")
class TrspIpopt(IPOPT):  # type: ignore[misc]
    """The `ipopt` shell plugin, pinned to the audited executable with `M05-trsp-ipopt-v1`."""

    def __init__(self, **kwds: Any) -> None:
        super().__init__(**kwds)
        self.set_executable(str(trsp_executable()), validate=True)
        self.options.update(TRSP_OPTIONS)
        # Or the executable reads `ipopt.opt` in the working directory, whose lines win over these.
        # Not among the registered `TRSP_OPTIONS`, which stay as they are.
        self.options["option_file_name"] = ""


class TrustRegionUnsupportedError(RuntimeError):
    """The framework is not the pinned one (`UNSUPPORTED(<codes>)`); nothing was run."""

    def __init__(self, reasons: Sequence[ReadinessReason]) -> None:
        codes = ", ".join(dict.fromkeys(reason.code for reason in reasons))
        super().__init__(f"UNSUPPORTED({codes}): " + "; ".join(r.detail for r in reasons))
        self.reasons = tuple(reasons)


@dataclass(frozen=True)
class TrfFinal:
    """The iterate TRF returned: decisions as parameter values, and the logged objective (in
    the problem's own sense) and θ of the last accepted iteration."""

    decisions: Mapping[str, float]
    objective: float
    theta: float

    def as_document(self) -> dict[str, Any]:
        return {"decisions": dict(self.decisions), "objective": self.objective, "theta": self.theta}


@dataclass(frozen=True)
class TrfRun:
    run_id: str
    outcome: str
    iterations: tuple[IterationRecord, ...]
    filter: tuple[tuple[float, float], ...]
    exit_lines: tuple[str, ...]
    warnings: tuple[str, ...]
    log: tuple[str, ...]
    config: Mapping[str, Any]
    final: TrfFinal | None
    #: TRF's returned clone, for the outcomes in `RETURNS_MODEL` only.
    model: Any
    #: §6.2's `trf` part: `trf_data.ef_outputs[i]` → the `ExternalFunction` it replaced.
    trf_map: tuple[Mapping[str, str], ...]
    refusal: TruthRefused | None
    error: str | None
    wall_s: float
    #: Each EF's basis kind (`EFBasis.kind`), by EF name: `zero` flags TR-E1's native b ≡ 0.
    basis: Mapping[str, str]
    #: R-279: TRF's θ recomputed from the model it returned; `None` when it returned none.
    theta_recheck: float | None
    #: R-274's fact 4 at the returned state, for the outcomes in `RETURNS_MODEL` only.
    omitted_rows_final: OmittedRowsCheck | None = None
    #: R-296: the zero-flow pins at the returned state, for the outcomes in `RETURNS_MODEL` only.
    zero_pins_final: OmittedRowsCheck | None = None
    #: R-327: the `feasibility_termination` TRF ran with (its effective configuration), against
    #: which P2 judges θ_recheck.
    feasibility_termination: float | None = None
    #: The returned state through the projection's inverse map (`Projection.state_of`: +0.0 for
    #: every eliminated zero flow, R-296), for the outcomes in `RETURNS_MODEL` only.
    final_state: Mapping[str, float] | None = None
    #: R-299, for every run TRF returned from: the `EXIT:` line's claim (`optimal`, `feasible`,
    #: or `None` for none or several), the last logged iteration's θ, and whether the returned
    #: state is, for every holder, the point of its last request before the re-check.
    exit_claim: str | None = None
    theta_logged: float | None = None
    final_state_is_last_truth_point: bool | None = None
    #: R-401, for every run with a logged TRSP: s_K/Δ_K of the final logged iteration K, and
    #: whether a bounded decision of the returned model is within 1e-6 (scaled) of its box bound
    #: (`None` when TRF returned no model).
    final_step_ratio: float | None = None
    final_step_at_box_bound: bool | None = None
    #: R-400: the run's `basis` block when its basis carries one (`M05-basis-v2`), and the
    #: candidate limitations the basis adds (`basis_without_curvature`).
    basis_record: Mapping[str, Any] | None = None
    basis_limitations: tuple[str, ...] = ()

    def source_map(self, projection: Projection) -> dict[str, Any]:
        """The projection's source map with this run's `trf` part filled."""
        return {**projection.source_map, "trf": [dict(entry) for entry in self.trf_map]}

    def source_map_sha256(self, projection: Projection) -> str:
        return document_sha256(self.source_map(projection))


def run_trf(
    projection: Projection,
    config: Mapping[str, Any],
    *,
    basis: Mapping[str, EFBasis] | BasisFor | None = None,
    budgets: Mapping[str, Sequence[ColdBudget]] | None = None,
    run_id: str = "trf-1",
    gradient_check: Callable[[Projection], Any] | None = None,
    check_budgets: Mapping[str, Sequence[ColdBudget]] | None = None,
) -> TrfRun:
    """Run TRF once on `projection` with `config` (passed to `solve()`) and `basis` (one
    `EFBasis` per `ExternalFunction`, by EF name), and read back its state.

    `basis` may instead be a builder, called on `projection` once the holders serve the run and
    before TRF starts (S33): its requests are the run's (§8.3's `basis_fd_point`) and are admitted
    against the run's budgets, but carry no call-order purpose (`RunState.forming_basis`).
    `budgets` maps a holder's name to the caps its cold value requests are admitted against.
    `gradient_check`, when given, is called on `projection` inside the run before the basis
    (R-406: the study's gradient-quality check belongs to the run whose w₀ it is at): its requests
    carry the run id and stage `fdcheck`, and are admitted against `check_budgets` (the study's
    cap, never the run's) instead of `budgets`.
    Raises `TrustRegionUnsupportedError` before any run if the pin does not hold, and
    `TrfConfigurationRefusedError` if the basis is missing, incomplete or a zero basis off TR-E1
    (a built basis is judged when built, before TRF starts)."""
    readiness = framework_readiness()
    if readiness.status != "READY":
        raise TrustRegionUnsupportedError(readiness.reasons)
    if not callable(basis):
        _refuse_basis(projection, basis)
        assert basis is not None  # _refuse_basis refuses None
    if not _RUN_LOCK.acquire(blocking=False):
        raise RuntimeError("one TRF run per process: stdout capture is process-global (§6.7)")
    try:
        return _run(
            projection, config, basis, budgets or {}, run_id, gradient_check, check_budgets or {}
        )
    finally:
        _RUN_LOCK.release()


def _refuse_basis(projection: Projection, basis: Mapping[str, EFBasis] | None) -> None:
    """Raise `TrfConfigurationRefusedError` if `basis` may not be used on `projection` (R-277)."""
    refused = basis_refusals(
        projection.ef_names.values(), basis, projection.source_map["shape_check"]["status"]
    )
    if refused:
        raise TrfConfigurationRefusedError(refused)


def _run(
    projection: Projection,
    config: Mapping[str, Any],
    basis: Mapping[str, EFBasis] | BasisFor,
    budgets: Mapping[str, Sequence[ColdBudget]],
    run_id: str,
    gradient_check: Callable[[Projection], Any] | None = None,
    check_budgets: Mapping[str, Sequence[ColdBudget]] | None = None,
) -> TrfRun:
    """One TRF run on `projection`, inside its holders' run: `_preflight_phase` (the gradient
    check, the basis, `_preflight`), whose refusal is the run's outcome
    `TRF_TRUTH_REFUSED(<code>)` without a solve; else Pyomo's TRF solve with its log and stdout
    captured and the θ recheck (`_solve_phase`), its log read back with the holder refusals
    (`_run_log`), R-401's final step (`_final_step`), the outcome classified (`_classify_run`),
    and the records at the model it returns (`_final_records`), into the returned `TrfRun`."""
    solver = SolverFactory("trustregion")
    effective = solver.config(dict(config))
    run = RunState(run_id)
    handler = TrfLogHandler(run)
    checked = check_budgets or {}
    for holder in projection.holders:
        holder.begin_run(run, budgets.get(holder.name, ()), checked.get(holder.name, ()))
    preflight_start = time.perf_counter()
    refused, refused_phase, built = _preflight_phase(projection, basis, gradient_check, run)
    # The backstop (R-276) counts the refusals from here on: one the basis handled itself (R-400
    # step 9: the curvature's fallback) is recorded in its basis block, not the run's outcome.
    refused_before = {holder.name: len(holder.refusals) for holder in projection.holders}
    basis_record = getattr(built, "record", None)
    basis_limitations = tuple(getattr(built, "limitations", ()))
    kinds = {} if built is None else {name: built[name].kind for name in sorted(built)}
    if refused is not None:
        return TrfRun(
            feasibility_termination=float(effective.feasibility_termination),
            run_id=run_id,
            outcome=truth_refused(f"{refused_phase}{refused.code}"),
            iterations=(),
            filter=(),
            exit_lines=(),
            warnings=(),
            log=(),
            config=dict(config),
            final=None,
            model=None,
            trf_map=(),
            refusal=refused,
            error=None,
            wall_s=time.perf_counter() - preflight_start,
            basis=kinds,
            basis_record=basis_record,
            basis_limitations=basis_limitations,
            theta_recheck=None,
        )
    assert built is not None  # no refusal: the basis was built
    solved = _solve_phase(projection, solver, config, built, handler)
    log = _run_log(solved.captured, projection, refused_before, handler)
    final_step = _final_step(projection, effective, log.iterations, solved.returned)
    outcome, refusal, error_text = _classify_run(log, solved, handler, effective, final_step)

    model = solved.returned if outcome in RETURNS_MODEL else None
    claim = theta_logged = same_point = None
    if solved.returned is not None:
        claim = exit_claim(log.exit_lines)
        theta_logged = log.iterations[-1].theta if log.iterations else None
        same_point = _returned_at_last_points(projection, solved.returned, solved.last_points)
    trf_map: tuple[Mapping[str, str], ...] = ()
    if model is not None:
        try:
            trf_map = _trf_map(projection, model)
        except ValueError as error:
            outcome, model, error_text = trf_error("trf_map"), None, str(error)
    at_model = _final_records(projection, model, log.iterations)
    return TrfRun(
        feasibility_termination=float(effective.feasibility_termination),
        run_id=run_id,
        outcome=outcome,
        iterations=log.iterations,
        filter=reconstruct_filter(
            log.iterations,
            float(effective.param_filter_gamma_f),
            float(effective.param_filter_gamma_theta),
        ),
        exit_lines=log.exit_lines,
        warnings=tuple(handler.warnings),
        log=tuple(handler.messages),
        config=dict(config),
        final=at_model.final,
        model=model,
        trf_map=trf_map,
        refusal=refusal,
        error=error_text,
        wall_s=solved.wall,
        basis=kinds,
        basis_record=basis_record,
        basis_limitations=basis_limitations,
        theta_recheck=solved.theta_recheck,
        omitted_rows_final=at_model.omitted_rows,
        zero_pins_final=at_model.zero_pins,
        final_state=at_model.state,
        exit_claim=claim,
        theta_logged=theta_logged,
        final_state_is_last_truth_point=same_point,
        final_step_ratio=final_step.step_ratio,
        final_step_at_box_bound=final_step.at_box_bound,
    )


class _Preflown(NamedTuple):
    """`_preflight_phase`'s result: the refusal that ends the run before TRF starts (`None`: TRF
    runs), the prefix of its outcome code (`""` for a refusal the gradient check or the basis
    raised, `start:` for `_preflight`'s), and the basis (`None` only when the check or the basis
    refused before it was formed)."""

    refused: TruthRefused | None
    refused_phase: str
    built: Mapping[str, EFBasis] | None


def _preflight_phase(
    projection: Projection,
    basis: Mapping[str, EFBasis] | BasisFor,
    gradient_check: Callable[[Projection], Any] | None,
    run: RunState,
) -> _Preflown:
    """Everything before TRF's solve, inside the holders' run: `gradient_check` (with
    `run.checking_gradient` set), then the basis when `basis` is a `BasisFor` (with
    `run.forming_basis` set); a `TruthRefused` from either is the run's refusal (R-400 step 9).
    Otherwise `_refuse_basis` (it raises `TrfConfigurationRefusedError`) and `_preflight` (R-276).
    The holders' runs are ended here when the phase refuses or raises; otherwise they stay open
    for the solve. The check and the basis are `_check_gradient_and_form_basis`'s."""
    refused: TruthRefused | None = None
    refused_phase = "start:"
    built: Mapping[str, EFBasis] | None = None if callable(basis) else basis
    preflown = False
    try:
        try:
            built = _check_gradient_and_form_basis(projection, basis, gradient_check, run)
        except TruthRefused as unhandled:
            # R-400 step 9: a refusal the check or the basis did not handle (a budget refusal)
            # is the run's outcome, `TRF_TRUTH_REFUSED(<code>)`; nothing more is asked.
            refused, refused_phase = unhandled, ""
        else:
            assert built is not None
            _refuse_basis(projection, built)
            refused = _preflight(projection)
        preflown = True
    finally:
        if not preflown or refused is not None:
            for holder in projection.holders:
                holder.end_run()
    return _Preflown(refused, refused_phase, built)


def _check_gradient_and_form_basis(
    projection: Projection,
    basis: Mapping[str, EFBasis] | BasisFor,
    gradient_check: Callable[[Projection], Any] | None,
    run: RunState,
) -> Mapping[str, EFBasis]:
    """`gradient_check` on `projection` when given, with `run.checking_gradient` set for its
    duration, then the basis: `basis(projection)` with `run.forming_basis` set for its duration
    when `basis` is a `BasisFor`, else `basis` itself. Each flag is reset however the call
    ends; an exception from either call (a `TruthRefused` among them) propagates, so the basis is
    not formed after a check that raised."""
    if gradient_check is not None:
        run.checking_gradient = True
        try:
            gradient_check(projection)
        finally:
            run.checking_gradient = False
    if callable(basis):
        run.forming_basis = True
        try:
            return basis(projection)
        finally:
            run.forming_basis = False
    return basis


class _Solved(NamedTuple):
    """`_solve_phase`'s result: TRF's captured stdout, the model `solve` returned (`None` when it
    raised) or the exception it raised (`None` when it returned), the θ recheck of the returned
    model (`None` when the solve raised or the recheck raised; `recheck_error` holds the text of a
    recheck exception that is not a `TruthRefused`), each holder's last point when the solve
    returned (empty otherwise), and the solve's wall time."""

    captured: io.StringIO
    returned: Any
    raised: BaseException | None
    theta_recheck: float | None
    recheck_error: str | None
    last_points: dict[str, str | None]
    wall: float


def _solve_phase(
    projection: Projection,
    solver: Any,
    config: Mapping[str, Any],
    built: Mapping[str, EFBasis],
    handler: TrfLogHandler,
) -> _Solved:
    """Pyomo's TRF solve of `projection` with `config` and the surrogate rule over `built`, inside
    the holders' run: TRF's log goes to `handler` alone and its stdout is captured. When the solve
    returns, each holder's last point and the θ recheck (`recheck_theta`) are read while the
    holders still serve the run. Every exception of the solve is returned in `raised`, never
    raised; a `TruthRefused` from the recheck stays on its holder (the caller's outcome is that
    refusal). Whatever happened, the logger is restored and the holders' runs are ended here."""
    logger = logging.getLogger(TRF_PACKAGE)
    saved = (logger.level, logger.propagate)
    captured = io.StringIO()
    logger.setLevel(logging.INFO)
    logger.propagate = False
    logger.addHandler(handler)
    start = time.perf_counter()
    returned: Any = None
    raised: BaseException | None = None
    theta_recheck: float | None = None
    recheck_error: str | None = None
    last_points: dict[str, str | None] = {}
    try:
        with contextlib.redirect_stdout(captured):
            returned = solver.solve(
                projection.model,
                projection.decision_variables,
                _surrogate_map_rule(projection, built),
                **dict(config),
            )
    except Exception as error:  # noqa: BLE001 - every exception is mapped to a typed outcome
        raised = error
    else:
        last_points = {holder.name: _last_point(holder) for holder in projection.holders}
        try:
            theta_recheck = recheck_theta(returned)
        except TruthRefused:
            pass  # kept on its holder: the caller's outcome is that refusal
        except Exception as error:  # noqa: BLE001 - mapped to TRF_ERROR(theta_recheck)
            recheck_error = f"{type(error).__name__}: {error}"
    finally:
        wall = time.perf_counter() - start
        logger.removeHandler(handler)
        logger.setLevel(saved[0])
        logger.propagate = saved[1]
        for holder in projection.holders:
            holder.end_run()
    return _Solved(captured, returned, raised, theta_recheck, recheck_error, last_points, wall)


class _RunLog(NamedTuple):
    """`_run_log`'s result: the `EXIT:` lines of TRF's stdout, the truth refusals raised during
    the solve in their order, and the parsed iteration log (empty, with the log's error text in
    `log_error`, when the log is not TRF 6.10.1's; `log_error` is `None` otherwise)."""

    exit_lines: tuple[str, ...]
    refusals: list[TruthRefused]
    iterations: tuple[IterationRecord, ...]
    log_error: str | None


def _run_log(
    captured: io.StringIO,
    projection: Projection,
    refused_before: Mapping[str, int],
    handler: TrfLogHandler,
) -> _RunLog:
    """What the solve left behind, read after the holders' run ended: the `EXIT:` lines of the
    `captured` stdout, each holder's refusals past its count in `refused_before` (the backstop,
    R-276) sorted by `order`, and `handler`'s iteration records; a `TrfLogError` from them is
    returned as its text in `log_error`, not raised."""
    exit_lines = tuple(
        line for line in captured.getvalue().splitlines() if line.startswith("EXIT:")
    )
    refusals = sorted(
        (
            refusal
            for holder in projection.holders
            for refusal in holder.refusals[refused_before[holder.name] :]
        ),
        key=lambda refusal: refusal.order,
    )
    try:
        iterations = handler.iterations()
        log_error = None
    except TrfLogError as error:
        iterations = ()
        log_error = str(error)
    return _RunLog(exit_lines, refusals, iterations, log_error)


class _FinalStep(NamedTuple):
    """`_final_step`'s result (R-401): the radius rule the run was solved with (TRF's
    `trust_radius`, `minimum_radius` and `gamma_c`), the final step's ratio to its radius (`None`
    with no logged TRSP), whether the returned decision is at a box bound (`None` when TRF raised
    or the ratio is `None`), and whether that exempts the run (a single decision at its bound)."""

    radius_rule: dict[str, float]
    step_ratio: float | None
    at_box_bound: bool | None
    box_bound_exempt: bool


def _final_step(
    projection: Projection, effective: Any, iterations: Sequence[IterationRecord], returned: Any
) -> _FinalStep:
    """R-401: the final step of `iterations` against the radius it was solved with, read from TRF's
    `effective` config, and the decision `returned` (`None` when TRF raised) against its box."""
    radius_rule = {
        "trust_radius": float(effective.trust_radius),
        "minimum_radius": float(effective.minimum_radius),
        "gamma_c": float(effective.radius_update_param_gamma_c),
    }
    step_ratio = final_step_ratio(iterations, **radius_rule)
    at_box_bound = None
    if returned is not None and step_ratio is not None:
        at_box_bound = _at_box_bound(projection, returned)
    box_bound_exempt = len(projection.decisions) == 1 and bool(at_box_bound)
    return _FinalStep(radius_rule, step_ratio, at_box_bound, box_bound_exempt)


def _at_box_bound(projection: Projection, model: Any) -> bool:
    """R-401's exception: a bounded decision of `model` within 1e-6 (scaled) of a box bound, the
    poll's at-bound rule (§7.4, `checks.AT_BOUND_SCALED`; R-404)."""
    for j, decision in enumerate(projection.decisions):
        if not decision.bounded:
            continue
        scaled = float(pyo.value(model.d[j]))
        if min(abs(scaled + 1.0), abs(scaled - 1.0)) <= AT_BOUND_SCALED:
            return True
    return False


class _RunOutcome(NamedTuple):
    """`_classify_run`'s result: the run's outcome code, the first truth refusal of the solve
    (`None` without one), and the run's error text (`None` without one)."""

    outcome: str
    refusal: TruthRefused | None
    error_text: str | None


def _classify_run(
    log: _RunLog,
    solved: _Solved,
    handler: TrfLogHandler,
    effective: Any,
    final_step: _FinalStep,
) -> _RunOutcome:
    """The run's outcome, by the first rung that holds: the solve's first truth refusal in `log`
    (`TRF_TRUTH_REFUSED(<code>)`); an exception of the solve (`TRF_SUBPROBLEM_FAILED` for TRF's
    subproblem failure, else `TRF_ERROR(<type>)`, with the exception's text); a log that is not TRF
    6.10.1's (`TRF_ERROR(log)`, with its error text); no θ recheck (`TRF_ERROR(theta_recheck)`,
    with the recheck's error text); else `classify_exit` on the log, `handler`'s warnings, the θ
    recheck, TRF's `effective` terminations and `final_step`'s radius rule and exemption."""
    outcome: str
    refusal = log.refusals[0] if log.refusals else None
    error_text = (
        None if solved.raised is None else f"{type(solved.raised).__name__}: {solved.raised}"
    )
    if refusal is not None:
        outcome = truth_refused(refusal.code)
    elif solved.raised is not None:
        if type(solved.raised) is ArithmeticError and str(solved.raised).startswith(
            _SUBPROBLEM_FAILED_PREFIX
        ):
            outcome = TRF_SUBPROBLEM_FAILED
        else:
            outcome = trf_error(type(solved.raised).__name__)
    elif log.log_error is not None:
        outcome = trf_error("log")
        error_text = log.log_error
    elif solved.theta_recheck is None:
        outcome = trf_error("theta_recheck")
        error_text = solved.recheck_error
    else:
        outcome = classify_exit(
            exit_lines=log.exit_lines,
            warnings=handler.warnings,
            iterations=log.iterations,
            theta_recheck=solved.theta_recheck,
            feasibility_termination=float(effective.feasibility_termination),
            step_size_termination=float(effective.step_size_termination),
            maximum_iterations=int(effective.maximum_iterations),
            **final_step.radius_rule,
            box_bound_exempt=final_step.box_bound_exempt,
        )
    return _RunOutcome(outcome, refusal, error_text)


class _FinalRecords(NamedTuple):
    """`_final_records`'s result: the run's `TrfFinal`, R-274's fact 4 on the omitted rows,
    R-296's zero-flow pins and the state mapped back to every spec variable, each at the model
    the run returns."""

    final: TrfFinal | None
    omitted_rows: OmittedRowsCheck | None
    zero_pins: OmittedRowsCheck | None
    state: Mapping[str, float] | None


def _final_records(
    projection: Projection, model: Any, iterations: Sequence[IterationRecord]
) -> _FinalRecords:
    """The records at the `model` the run returns, in this order: the `TrfFinal` (the decisions
    at `model`, the last accepted iterate's objective in the objective's sense, and its θ), then
    `projection`'s omitted-row check, zero-pin check and final state at `model`. All None when
    `model` is None (the outcome returns no model, or `_trf_map` failed)."""
    if model is None:
        return _FinalRecords(None, None, None, None)
    accepted = last_accepted(iterations)
    assert accepted is not None  # classify_exit refused an empty log
    sign = -1.0 if projection.source_map["objective"]["sense"] == "maximize" else 1.0
    final = TrfFinal(
        decisions=projection.decision_parameters(model),
        objective=sign * accepted.objective,
        theta=accepted.theta,
    )
    return _FinalRecords(
        final,
        projection.omitted_rows_at(model),
        projection.zero_pins_at(model),
        projection.state_of(model),
    )


def _preflight(projection: Projection) -> TruthRefused | None:
    """R-276: every holder's values at the start, in the projection's holder order, from the
    model's `x` exactly as TRF's `EFReplacement` reads them; the first refusal, or `None`.

    Stops at the first refusal: the run is refused whatever the other holders would answer, and a
    truth's evaluation is the expensive request the budgets exist for."""
    state = list(projection.state_of().values())
    for holder, inputs in zip(projection.holders, projection.holder_inputs, strict=True):
        try:
            holder.request_values([state[i] for i in inputs])
        except TruthRefused as refusal:
            return refusal
    return None


def _last_point(holder: Any) -> str | None:
    """The `inputs_sha256` of the holder's last ledger entry (its last request), or `None`."""
    ledger = holder.ledger
    return ledger[-1].inputs_sha256 if ledger else None


def _returned_at_last_points(
    projection: Projection, model: Any, last_points: Mapping[str, str | None]
) -> bool:
    """R-299's `final_state_is_last_truth_point`: every holder's inputs at the returned state
    (through the inverse map) hash as its last request before the re-check did."""
    state = list(projection.state_of(model).values())
    for holder, inputs in zip(projection.holders, projection.holder_inputs, strict=True):
        point = encode_doubles([state[i] for i in inputs])
        if hashlib.sha256(point).hexdigest() != last_points[holder.name]:
            return False
    return True


def _surrogate_map_rule(projection: Projection, basis: Mapping[str, EFBasis]) -> Any:
    """TRF's `ext_fcn_surrogate_map_rule(component, ef_expr)`: the `EFBasis` of the EF that
    `ef_expr` calls, built on its inputs — the first of `ef_expr.args`, the clone's variables; a
    Python-callback `ExternalFunction` appends its function id after them (as the holder reads
    only its first `n_in` arguments). The EF is found by its value callback, which the clone
    shares with the original (as `_trf_map` finds it)."""
    source = projection.source_map
    inputs = {
        entry["ef"]: len(entry["input_variable_ids"])
        for entry in (*source["block_outputs"], *source["external_links"])
    }

    def rule(component: Any, ef_expr: Any) -> Any:
        name = projection.ef_names[ef_expr._fcn._fcn]
        return basis[name].build(list(ef_expr.args[: inputs[name]]))

    return rule


def recheck_theta(model: Any) -> float:
    """R-279: TRF's feasibility measure θ = Σᵢ |yᵢ − dᵢ(w)| recomputed on the model TRF returned —
    `TRFInterface.calculateFeasibility`'s expression, in its order, over `trf_data.ef_outputs` —
    with every dᵢ evaluated through its holder at the state the model holds."""
    data = model.trf_data
    return float(
        sum(
            abs(pyo.value(output) - pyo.value(data.truth_models[output]))
            for _, output in data.ef_outputs.items()
        )
    )


def _trf_map(projection: Projection, model: Any) -> tuple[Mapping[str, str], ...]:
    """§6.2's `trf` part, checked: every `trf_data.ef_outputs[i]` replaced exactly one of the
    projection's `ExternalFunction`s, and every one of them was replaced exactly once.

    The EF is found by its value callback, which TRF's clone shares with the original (the
    closures are atomic under `deepcopy`); TRF deletes the `ExternalFunction` components from its
    clone, so their names are not read from it."""
    data = model.trf_data
    entries = []
    for index in data.ef_outputs:
        truth = data.truth_models[data.ef_outputs[index]]
        callback: Any = getattr(truth._fcn, "_fcn", None)
        if callback not in projection.ef_names:
            raise ValueError(f"trf_data.ef_outputs[{index}] replaced an unknown function")
        entries.append(
            {"holder": f"trf_data.ef_outputs[{index}]", "ef": projection.ef_names[callback]}
        )
    replaced = [entry["ef"] for entry in entries]
    if sorted(replaced) != sorted(projection.ef_names.values()):
        raise ValueError(
            f"TRF replaced {sorted(replaced)}; the projection has "
            f"{sorted(projection.ef_names.values())}"
        )
    return tuple(entries)


def objective_value(model: Any) -> float:
    """The value of a model's active objective (TRF's clone minimizes −J for a maximization)."""
    (objective,) = list(model.component_data_objects(pyo.Objective, active=True))
    return float(pyo.value(objective))
