"""The general NLP adapter: `CompiledProblem`'s parametric twin handed to the audited cyipopt
directly (M03 spec §8; ADR 0032 D1-D5 and Amendment 2; X07b design §4.4).

This is the one `openflowsheet` module that imports cyipopt. It exists only with the optional `nlp`
extra in the audited environment of `docs/m03-ipopt-audit.md` (built by
`python -m openflowsheet.environments build nlp`); `closure.optimize` imports it only after
`optimization_readiness` returned `READY_FOR_OPTIMIZATION`, and the default gate never imports it
(gate G6).

**The model** (D1, spec §8.2). Ipopt's variables are the primal `z = (x, d)` of `FullSpaceNlp` —
every state variable, then the decisions — and, with an assessment or held phase rows, their
outputs `y`. The equality constraints are the kept rows `F_K(x; d)`, evaluated by the parametric
twin with the decisions symbolic, with the twin's exact Jacobian `[F_x,K  F_p,K]`. The declared
objective and inequality constraints (linear or quadratic in named variables, never a penalty term)
are evaluated by `QuadraticExpression`. The initial point is the verified simulation state at the
start. `IpoptProblem` holds the layout.

**The Hessian** (D2, spec §8.3) is absent: the problem object has no Hessian method, Ipopt is
configured with `hessian_approximation = limited-memory` (history 6) explicitly, and an exact
Hessian request never reaches this module (`optimization_readiness` refuses it
`HESSIAN_UNAVAILABLE`; `optimize` here refuses it again before any solver call).

**Evaluation errors** (spec §8.2, §14 Q-F4). A property block's domain or block error inside the
twin (`TwinEvaluationError`) is raised as `cyipopt.CyIpoptEvaluationError`, which cyipopt reports to
Ipopt as a failed evaluation: at a trial point Ipopt rejects it and cuts the step. Never a NaN,
never a clipped value. Each start records how many evaluations failed.

**The verdict** (D3, spec §8.5 Amendment 1). Ipopt's integer `ApplicationReturnStatus` is read
from `info["status"]`. V1-V6 run on the decisions every start returns, whatever Ipopt's status;
`closure.classify_starts` classifies each start and gives the report's status. This module computes
no status of its own.

**The environment** ([A10], audit §9). Before any solve, `loaded_stack.environment_problems` must
find nothing: no Ipopt, MUMPS or METIS of the CasADi wheel, no HSL, no MKL, and no part of the stack
from outside the environment. Otherwise the report is `UNSUPPORTED(NLP_SOLVER_UNAVAILABLE)` and
nothing is solved. After the solves, the report's `solver.environment` records the thread
variables, each loaded OpenMP runtime's effective `omp_get_max_threads()` (M03 review F2) and the
environment's own record. Nothing here sets the thread count: single-threading is
recorded, not enforced (review ruling Q2).
"""

from __future__ import annotations

import dataclasses
import math
import os
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

import cyipopt
import numpy as np
import numpy.typing as npt
import scipy.sparse as sp

from openflowsheet.assessment.quantities import ASSESSMENT_PREFIX
from openflowsheet.compile.casadi_backend import TwinEvaluationError
from openflowsheet.environments import read_record
from openflowsheet.models.syn001.flowsheet import Syn001Flowsheet
from openflowsheet.studies.nlp.closure import (
    AUDIT_DOCUMENT,
    AUDIT_GATE,
    AUDIT_VERDICT,
    OptimizationReport,
    Readiness,
    ReadinessReason,
    StartEvidence,
    StartReadiness,
    assessment_record,
    classify_starts,
    formulation_record,
    report_limits,
    solver_record,
    start_closure,
    unsupported_report,
)
from openflowsheet.studies.nlp.formulation import (
    HESSIAN_APPROXIMATION,
    HESSIAN_POLICY,
    IPOPT_OPTIONS,
    FullSpaceNlp,
    NlpFormulation,
    QuadraticExpression,
)
from openflowsheet.studies.nlp.host import NlpHost, as_host
from openflowsheet.studies.nlp.loaded_stack import environment_problems, openmp_runtimes
from openflowsheet.studies.nlp.verification import CandidateVerification, verify_candidate

#: Ipopt's integer-valued options among spec §8.4's; every other numeric option is a Number.
#: cyipopt picks Ipopt's option type from the Python type, so the recorded values (verbatim, spec
#: §8.4) are passed with their Ipopt type: `bound_relax_factor = 0` is the Number 0.0.
IPOPT_INTEGER_OPTIONS: Final = frozenset(
    {"limited_memory_max_history", "acceptable_iter", "max_iter", "print_level"}
)
#: Spec §8.5: verified decisions more than this apart (scaled, ∞-norm) are distinct solutions.
TAU_DISTINCT: Final = 1e-6


# -- the problem ----------------------------------------------------------------------------------


def _same_pattern(
    held: tuple[npt.NDArray[np.int64], npt.NDArray[np.int64]] | None,
    jacobian: sp.coo_matrix,
    what: str,
) -> tuple[npt.NDArray[np.int64], npt.NDArray[np.int64]]:
    """Ipopt is handed a Jacobian's structure once; every later one must fill exactly that
    pattern. The twin's CSC is structural and canonical (`_csc_from_triplets`), so this holds by
    construction, and a violation is a bug, not an evaluation error."""
    pattern = (jacobian.row.astype(np.int64), jacobian.col.astype(np.int64))
    if held is None:
        return pattern
    if not (np.array_equal(pattern[0], held[0]) and np.array_equal(pattern[1], held[1])):
        raise RuntimeError(f"{what} changed its sparsity pattern")
    return held


#: What Ipopt takes for an infinite bound: beyond its `nlp_{lower,upper}_bound_inf` of -/+1e19.
INFINITE_BOUND: Final = 2.0e19


class _Functional:
    """A declared expression over Ipopt's vector `(z, y)`: `columns` are its variables' places."""

    def __init__(self, expression: QuadraticExpression, columns: Mapping[str, int]) -> None:
        self._expression = expression
        self._columns = {name: columns[name] for name in expression.variables}
        self.columns = np.array(list(self._columns.values()), dtype=np.int64)

    def _state(self, vector: npt.NDArray[np.float64]) -> dict[str, float]:
        return {name: float(vector[column]) for name, column in self._columns.items()}

    def value(self, vector: npt.NDArray[np.float64]) -> float:
        return self._expression.value(self._state(vector))

    def gradient(self, vector: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
        """The entries at `columns`, in that order."""
        entries = self._expression.gradient(self._state(vector))
        return np.array([entries[name] for name in self._columns], dtype=np.float64)


class IpoptProblem:
    """`FullSpaceNlp` as the problem object `cyipopt.Problem` calls (X07b design §4.4).

    Variables: `nlp.primal_ids` (z), then `nlp.output_ids` (y, empty without an output block).
    Rows, in this order:

    - `equality_residual(z) = 0`, in `equality_ids` order;
    - `output_values(z) - y = 0`, in `output_ids` order;
    - the declared inequalities, in the formulation's order, with their bounds;
    - each output block's admissibility rows `y_j >= 0`, in block order.

    There is no Hessian method. A twin evaluation error is counted and re-raised as
    `cyipopt.CyIpoptEvaluationError`, which Ipopt sees as a failed evaluation; any other exception
    propagates. The Jacobian's coordinate structure is taken once, here, at the initial point."""

    def __init__(self, nlp: FullSpaceNlp) -> None:
        self.nlp = nlp
        self.evaluation_errors: list[str] = []
        self._n = len(nlp.primal_ids)
        z = nlp.initial_point()
        outputs = nlp.output_values(z) if nlp.output_ids else np.zeros(0)
        self.start = np.concatenate([z, outputs])

        columns = {name: index for index, name in enumerate(nlp.primal_ids)}
        output_column = {name: self._n + index for index, name in enumerate(nlp.output_ids)}
        columns |= {f"{ASSESSMENT_PREFIX}{name}": at for name, at in output_column.items()}
        formulation = nlp.formulation
        self._objective = _Functional(formulation.objective, columns)
        self._inequalities = [
            _Functional(item.expression, columns) for item in formulation.constraints
        ]
        self._admissible = np.array(
            [output_column[name] for block in nlp.output_blocks for name in block.admissibility],
            dtype=np.int64,
        )

        self._equality = _same_pattern(None, nlp.equality_jacobian(z).tocoo(), "")
        self._output = (
            _same_pattern(None, nlp.output_jacobian(z).tocoo(), "") if nlp.output_ids else None
        )
        self._structure = self._coordinates()
        self._problem: Any = None
        self._iterations: _Iterations | None = None

    # -- the layout --------------------------------------------------------------------------------

    def _coordinates(self) -> tuple[npt.NDArray[np.int64], npt.NDArray[np.int64]]:
        """The Jacobian's `(rows, columns)`, in the order `jacobian` fills them."""
        row, m = len(self.nlp.equality_ids), len(self.nlp.output_ids)
        rows, columns = [self._equality[0]], [self._equality[1]]
        if self._output is not None:
            rows.extend([row + self._output[0], row + np.arange(m)])
            columns.extend([self._output[1], self._n + np.arange(m)])
        row += m
        for functional in self._inequalities:
            rows.append(np.full(functional.columns.size, row))
            columns.append(functional.columns)
            row += 1
        rows.append(row + np.arange(self._admissible.size))
        columns.append(self._admissible)
        return np.concatenate(rows).astype(np.int64), np.concatenate(columns).astype(np.int64)

    def variable_bounds(self) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]]:
        lower, upper = self.nlp.bound_arrays()
        free = np.full(len(self.nlp.output_ids), math.inf)
        return _ipopt_bounds(np.concatenate([lower, -free]), np.concatenate([upper, free]))

    def row_bounds(self) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]]:
        zeros = np.zeros(len(self.nlp.equality_ids) + len(self.nlp.output_ids))
        declared = self.nlp.formulation.constraints
        lower = [-math.inf if item.lower is None else item.lower for item in declared]
        upper = [math.inf if item.upper is None else item.upper for item in declared]
        admissible = self._admissible.size
        return _ipopt_bounds(
            np.concatenate([zeros, lower, np.zeros(admissible)]),
            np.concatenate([zeros, upper, np.full(admissible, math.inf)]),
        )

    def scaling(self) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]]:
        """The user scaling of the variables and of the rows; the objective's is 1, as is every
        declared inequality's and admissibility row's."""
        outputs = self.nlp.output_scaling()
        ones = np.ones(len(self._inequalities) + self._admissible.size)
        return (
            np.concatenate([self.nlp.primal_scaling(), outputs]),
            np.concatenate([self.nlp.equality_scaling(), outputs, ones]),
        )

    # -- the callbacks -----------------------------------------------------------------------------

    def objective(self, vector: npt.NDArray[np.float64]) -> float:
        return self._objective.value(vector)

    def gradient(self, vector: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
        dense = np.zeros(self.start.size)
        dense[self._objective.columns] = self._objective.gradient(vector)
        return dense

    def constraints(self, vector: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
        z = np.array(vector[: self._n], dtype=np.float64)
        parts = [self._twin("residual", self.nlp.equality_residual, z)]
        if self.nlp.output_ids:
            outputs = self._twin("assessment output", self.nlp.output_values, z)
            parts.append(outputs - vector[self._n :])
        parts.append(np.array([item.value(vector) for item in self._inequalities]))
        parts.append(vector[self._admissible])
        return np.concatenate(parts)

    def jacobianstructure(self) -> tuple[npt.NDArray[np.int64], npt.NDArray[np.int64]]:
        return self._structure

    def jacobian(self, vector: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
        z = np.array(vector[: self._n], dtype=np.float64)
        equality = self._twin("jacobian", self.nlp.equality_jacobian, z).tocoo()
        _same_pattern(self._equality, equality, "the twin's Jacobian")
        parts = [equality.data]
        if self._output is not None:
            output = self._twin("assessment jacobian", self.nlp.output_jacobian, z).tocoo()
            _same_pattern(self._output, output, "the assessment twin's Jacobian")
            parts.extend([output.data, np.full(len(self.nlp.output_ids), -1.0)])
        parts.extend(item.gradient(vector) for item in self._inequalities)
        parts.append(np.ones(self._admissible.size))
        return np.concatenate(parts)

    def _twin(
        self,
        what: str,
        evaluate: Callable[[npt.NDArray[np.float64]], Any],
        z: npt.NDArray[np.float64],
    ) -> Any:
        try:
            return evaluate(z)
        except TwinEvaluationError as error:
            self.evaluation_errors.append(f"{what}: {error}")
            raise cyipopt.CyIpoptEvaluationError(
                f"twin {what} evaluation failed: {error}"
            ) from error

    def intermediate(self, *state: Any) -> bool:
        assert self._iterations is not None
        return self._iterations(self._problem, *state)

    # -- the solve ---------------------------------------------------------------------------------

    def solve(
        self, options: Mapping[str, int | float | str], iterations: _Iterations
    ) -> tuple[npt.NDArray[np.float64], dict[str, Any]]:
        """Ipopt from the initial point: the final primal in `nlp.primal_ids` order and
        cyipopt's `info`."""
        lower, upper = self.variable_bounds()
        row_lower, row_upper = self.row_bounds()
        problem = cyipopt.Problem(
            n=self.start.size,
            m=row_lower.size,
            problem_obj=self,
            lb=lower,
            ub=upper,
            cl=row_lower,
            cu=row_upper,
        )
        try:
            problem.set_problem_scaling(1.0, *self.scaling())
            # Or Ipopt reads `ipopt.opt` in the working directory, whose lines win over these. Not
            # among `IPOPT_OPTIONS`: the recorded options are the problem's, and stay.
            problem.add_option("option_file_name", "")
            for name, value in options.items():
                problem.add_option(name, value)
            self._problem, self._iterations = problem, iterations
            vector, info = problem.solve(self.start)
        finally:
            self._problem = self._iterations = None  # no reference cycle outlives the solve
            problem.close()  # Ipopt's data and its log file, now rather than at collection
        return np.array(vector[: self._n], dtype=np.float64), info


def _ipopt_bounds(
    lower: npt.NDArray[np.float64], upper: npt.NDArray[np.float64]
) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]]:
    return np.maximum(lower, -INFINITE_BOUND), np.minimum(upper, INFINITE_BOUND)


# -- one start ------------------------------------------------------------------------------------


@dataclass
class _Iterations:
    """Ipopt's intermediate callback: the last iteration's count and unscaled violations."""

    count: int | None = None
    final: dict[str, float] | None = None

    #: OPT §4.8 `optimizer.json`: one row per iteration (iter, obj, inf_pr, inf_du, mu,
    #: alpha_pr); bounded by `max_iter` + 1.
    rows: list[tuple[int, float, float, float, float, float]] = field(default_factory=list)
    #: OPT §4.10: a job's interruption check, called once per iteration. An exception of one of
    #: the caller's `interruptions` types (the job's `JobInterrupted`) is kept here and Ipopt told
    #: to stop (`False`, `User_Requested_Stop`); `solve_start` raises it once Ipopt has returned
    #: (an exception raised through Ipopt's C callback would not reach the job).
    interrupt: Callable[[], None] | None = None
    interruptions: tuple[type[BaseException], ...] = ()
    stopped: BaseException | None = None

    def __call__(
        self,
        problem: Any,
        alg_mod: int,
        iter_count: int,
        obj_value: float,
        inf_pr: float,
        inf_du: float,
        mu: float,
        d_norm: float,
        regularization_size: float,
        alpha_du: float,
        alpha_pr: float,
        ls_trials: int,
    ) -> bool:
        if self.interrupt is not None:
            try:
                self.interrupt()
            except self.interruptions as stop:
                self.stopped = stop
                return False
        self.count = int(iter_count)
        self.rows.append(
            (
                int(iter_count),
                float(obj_value),
                float(inf_pr),
                float(inf_du),
                float(mu),
                float(alpha_pr),
            )
        )
        violations = problem.get_current_violations(scaled=False)
        if violations is not None:
            self.final = {
                "primal_infeasibility": max(
                    _norm(violations[key])
                    for key in ("g_violation", "x_L_violation", "x_U_violation")
                ),
                "dual_infeasibility": _norm(violations["grad_lag_x"]),
                "complementarity": max(
                    _norm(violations[key]) for key in ("compl_x_L", "compl_x_U", "compl_g")
                ),
            }
        return True


def _norm(values: Any) -> float:
    array = np.asarray(values, dtype=np.float64)
    return float(np.max(np.abs(array))) if array.size else 0.0


@dataclass
class StartRun:
    """One start: what Ipopt returned and what the re-solved simulation says about it."""

    index: int
    start: tuple[float, ...]
    ipopt_status: int | None = None
    ipopt_message: str | None = None
    iterations: int | None = None
    evaluations: dict[str, int] = field(
        default_factory=lambda: {
            "residual_calls": 0,
            "jacobian_calls": 0,
            "property_calls": 0,
            "evaluation_errors": 0,
        }
    )
    wall_time_s: float | None = None
    final_primal: npt.NDArray[np.float64] | None = None
    final_decisions: tuple[float, ...] | None = None
    ipopt_final: dict[str, float] | None = None
    verification: CandidateVerification | None = None
    detail: str | None = None
    #: OPT §4.8: the per-iteration rows and the options Ipopt ran with (in memory; the report
    #: does not carry them, the optimisation record's `optimizer.json` does).
    iteration_rows: list[tuple[int, float, float, float, float, float]] = field(
        default_factory=list
    )
    options: dict[str, int | float | str] = field(default_factory=dict)
    primal_ids: tuple[str, ...] = ()

    def note(self, text: str) -> None:
        """Add to `detail`, which the start's report reason carries (spec §8.5)."""
        self.detail = f"{self.detail}; {text}" if self.detail else text

    def evidence(self) -> StartEvidence:
        checks = (
            {item.check: item.outcome for item in self.verification.checks}
            if self.verification is not None
            else {}
        )
        return StartEvidence(self.ipopt_status, checks, self.detail)

    def record(self, formulation: NlpFormulation) -> dict[str, Any]:
        """Spec §8.6's start record (`optimization-report#/$defs/start`, without its
        classification, which `StatusVerdict.start_records` adds)."""
        return {
            "start": formulation.decision_values(self.start),
            "ipopt_status": self.ipopt_status,
            "ipopt_message": self.ipopt_message,
            "iterations": self.iterations,
            "evaluations": dict(self.evaluations),
            "wall_time_s": self.wall_time_s,
            "final_decisions": (
                formulation.decision_values(self.final_decisions)
                if self.final_decisions is not None
                else None
            ),
            "ipopt_final": dict(self.ipopt_final) if self.ipopt_final is not None else None,
            "checks": (
                [item.as_document() for item in self.verification.checks]
                if self.verification is not None
                else []
            ),
        }


def _typed_options(
    overrides: Mapping[str, Any] | None = None,
) -> dict[str, int | float | str]:
    typed: dict[str, int | float | str] = {}
    for name, value in {**IPOPT_OPTIONS, **(overrides or {})}.items():
        if isinstance(value, str):
            typed[name] = value
        elif name in IPOPT_INTEGER_OPTIONS:
            typed[name] = int(value)
        else:
            typed[name] = float(value)
    return typed


def solve_start(
    flowsheet: NlpHost | Syn001Flowsheet,
    formulation: NlpFormulation,
    readiness: StartReadiness,
    index: int,
    *,
    options: Mapping[str, Any] | None = None,
    before_verification: Callable[[], None] | None = None,
    interrupt: Callable[[], None] | None = None,
    interruptions: tuple[type[BaseException], ...] = (),
) -> StartRun:
    """Ipopt from one verified start, then V1-V6 on the decisions it returned (spec §8.5).
    `flowsheet` is the NLP host whose readiness certified the start, or a SYN-001 flowsheet.

    OPT §4.3/§4.6: `options` override `IPOPT_OPTIONS` (a request's `max_iter`,
    `max_wall_time`); `before_verification` is called just before V1's re-solve (the record
    writer places that bundle). On a revision host (a point with an attempt signature) V2 and
    V4 are judged against the start's held system. `interrupt` (OPT §4.10, a job's check) runs
    in Ipopt's intermediate callback; an exception of one of the `interruptions` types it raised
    (a job's `JobInterrupted`) is re-raised after Ipopt stops, so an interrupted start has no
    outcome."""
    host = as_host(flowsheet)
    run = StartRun(index, tuple(readiness.start))
    if readiness.state is None or readiness.regimes is None or readiness.point is None:
        raise ValueError(f"start {index} is not a verified start; readiness should have refused")
    nlp: FullSpaceNlp | None = None
    problem: IpoptProblem | None = None
    try:
        nlp = FullSpaceNlp(host, formulation, readiness.point, readiness.start)
        problem = IpoptProblem(nlp)
        iterations = _Iterations(interrupt=interrupt, interruptions=interruptions)
        run.options = _typed_options(options)
        began = time.perf_counter()
        try:
            primal, info = problem.solve(run.options, iterations)
        finally:
            run.wall_time_s = time.perf_counter() - began
        if iterations.stopped is not None:
            raise iterations.stopped
        run.ipopt_status = int(info["status"])
        message = info["status_msg"]
        run.ipopt_message = message.decode() if isinstance(message, bytes) else str(message)
        run.iterations = iterations.count if iterations.count is not None else 0
        run.ipopt_final = iterations.final
        run.iteration_rows = iterations.rows
        run.final_primal = primal
        run.primal_ids = nlp.primal_ids
    except Exception as error:  # noqa: BLE001 - spec §8.5 rule 4: an adapter exception is a result
        run.note(f"adapter exception {type(error).__name__}: {_first_line(error)}")
    finally:
        if nlp is not None and problem is not None:
            run.evaluations = _evaluations(nlp, problem.evaluation_errors)
    if problem is not None and problem.evaluation_errors:
        run.note(
            f"{len(problem.evaluation_errors)} twin evaluation error(s) reported to Ipopt; first: "
            f"{problem.evaluation_errors[0][:300]}"
        )
    if nlp is None or run.final_primal is None:
        return run
    return _verified(run, nlp, host, formulation, readiness, before_verification)


def resumed_start(
    flowsheet: NlpHost | Syn001Flowsheet,
    formulation: NlpFormulation,
    readiness: StartReadiness,
    index: int,
    stored: Mapping[str, Any],
    before_verification: Callable[[], None] | None = None,
) -> StartRun:
    """`solve_start` without Ipopt: what it gave is `stored`, the record's `optimizer.json` of this
    start with its `wall_time_s`; then V1-V6 on it."""
    run = StartRun(index, tuple(readiness.start))
    run.options, run.ipopt_status = dict(stored["options"]), stored["ipopt_status"]
    run.ipopt_message, run.iterations = stored["ipopt_message"], stored["iterations"]
    final = stored["ipopt_final"]
    run.ipopt_final = None if final is None else {name: float(v) for name, v in final.items()}
    run.detail = stored["detail"]
    run.evaluations = dict(stored["evaluations"])
    run.wall_time_s = stored["wall_time_s"]
    names = ("obj", "inf_pr", "inf_du", "mu", "alpha_pr")
    run.iteration_rows = [
        (row["iter"], *(float(row[name]) for name in names)) for row in stored["iteration_rows"]
    ]
    if stored["final_primal"] is None:
        return run
    if readiness.point is None:
        raise ValueError(f"start {index} is not a verified start; readiness should have refused")
    host = as_host(flowsheet)
    nlp = FullSpaceNlp(host, formulation, readiness.point, readiness.start)
    run.primal_ids = nlp.primal_ids
    run.final_primal = np.array([float(stored["final_primal"][name]) for name in run.primal_ids])
    run.detail = None
    found = _verified(run, nlp, host, formulation, readiness, before_verification)
    # the stored detail has the first verification's notes already
    again, found.detail = found.detail, stored["detail"]
    if again is not None and again not in (found.detail or ""):
        found.note(again)
    return found


def _verified(
    run: StartRun,
    nlp: FullSpaceNlp,
    host: NlpHost,
    formulation: NlpFormulation,
    readiness: StartReadiness,
    before_verification: Callable[[], None] | None,
) -> StartRun:
    """`run` with its final decisions and V1-V6 on them."""
    assert run.final_primal is not None
    assert readiness.point is not None and readiness.regimes is not None
    if not np.all(np.isfinite(run.final_primal)):
        run.note("Ipopt returned a non-finite primal; no decisions to verify")
        return run
    x, decisions = nlp.split(run.final_primal)
    run.final_decisions = tuple(decisions[name] for name in formulation.decision_ids)
    optimizer_state = dict(zip(nlp.spec.variable_ids, (float(value) for value in x), strict=True))
    held = nlp.system if readiness.point.signature is not None else None
    try:
        if before_verification is not None:
            before_verification()
        run.verification = verify_candidate(
            host,
            formulation,
            run.final_decisions,
            regimes=readiness.regimes,
            optimizer_state=optimizer_state,
            closure=nlp.closure,
            held=held,
            phase=nlp.phase,
        )
    except Exception as error:  # noqa: BLE001 - recorded; the start then has no V outcomes
        run.note(f"verification raised {type(error).__name__}: {_first_line(error)}")
    return run


def _first_line(error: BaseException) -> str:
    return (str(error).splitlines() or [""])[0][:300]


def _evaluations(nlp: FullSpaceNlp, errors: Sequence[str]) -> dict[str, int]:
    """Spec §8.6's counters since the start's twin was built: full-space residuals and
    Jacobians, property-block callbacks (value and Jacobian), and failed evaluations."""
    property_calls = nlp.property_calls() + nlp.assessment_property_calls()
    return {
        "residual_calls": nlp.counters["residual_calls"],
        "jacobian_calls": nlp.counters["jacobian_calls"],
        "property_calls": property_calls,
        "evaluation_errors": len(errors),
    }


# -- the environment ------------------------------------------------------------------------------


#: M03 review F2: the thread variables a BLAS or OpenMP runtime of the NLP stack reads.
THREAD_VARIABLES: Final = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")


def solver_environment() -> dict[str, Any]:
    """The report's `solver.environment` (M03 review F2; ADR 0007 D6): the thread variables as set
    (`None` where unset), each loaded OpenMP runtime's effective thread count and the record of the
    environment (absent only where a caller's own solver probe let one without a record pass). The
    schema requires `pynumero_asl`; the adapter loads no such library, so its members are `None`."""
    environment: dict[str, Any] = {
        "thread_variables": {name: os.environ.get(name) for name in THREAD_VARIABLES},
        "openmp": openmp_runtimes(),
        "pynumero_asl": {"path": None, "sha256": None},
    }
    record = read_record(Path(sys.prefix))
    if record is not None:
        environment["environment_record"] = record
    return environment


def ipopt_version() -> str:
    return ".".join(str(part) for part in cyipopt.IPOPT_VERSION)


# -- the report -----------------------------------------------------------------------------------


def optimize(
    formulation: NlpFormulation, flowsheet: NlpHost | Syn001Flowsheet, readiness: Readiness
) -> OptimizationReport:
    """Multistart Ipopt over the full-space problem and the report (spec §8.5-§8.6).

    Called by `closure.optimize` only with a `READY_FOR_OPTIMIZATION` readiness. Each registered
    start is solved, its returned decisions verified (V1-V6) whatever Ipopt's status, and
    `classify_starts` gives each start's classification and the report's status."""
    if readiness.status != "READY_FOR_OPTIMIZATION":
        raise ValueError(f"the adapter needs a ready formulation, not {readiness.status!r}")
    host = as_host(flowsheet)
    if formulation.hessian != HESSIAN_APPROXIMATION:
        raise ValueError(f"Hessian {formulation.hessian!r}: refused before any solver call")
    solver = dataclasses.replace(
        readiness.solver, versions={**readiness.solver.versions, "ipopt": ipopt_version()}
    )
    problems = environment_problems()
    if problems:
        refused = Readiness(
            status="unsupported",
            reasons=(
                ReadinessReason(
                    "NLP_SOLVER_UNAVAILABLE",
                    "; ".join(problems)
                    + f" — see {AUDIT_DOCUMENT} ({AUDIT_GATE}: {AUDIT_VERDICT})",
                    AUDIT_DOCUMENT,
                ),
            ),
            solver=solver,
            starts=readiness.starts,
        )
        return unsupported_report(formulation, host, refused)

    runs = [
        solve_start(host, formulation, start, index) for index, start in enumerate(readiness.starts)
    ]
    verdict = classify_starts([run.evidence() for run in runs])
    records = verdict.start_records([run.record(formulation) for run in runs])
    verified = [runs[index] for index in verdict.verified_starts]
    candidate = _candidate(verified)
    return OptimizationReport(
        formulation=formulation_record(
            formulation,
            readiness.declared_regimes,
            assessment_record(formulation, start_closure(formulation, host, readiness), candidate),
        ),
        model=host.model_record(),
        solver=solver_record(solver, solver_environment()),
        hessian_policy=dict(HESSIAN_POLICY),
        starts=records,
        candidate=candidate.as_document() if candidate is not None else None,
        distinct_local_solutions=_distinct(formulation, verified),
        status=verdict.status,
        reasons=verdict.reasons,
        claims={
            "global_optimality": False,
            "local_stationarity": verdict.local_stationarity,
            "second_order": (
                candidate.kkt.second_order
                if candidate is not None and candidate.kkt is not None
                else "not_assessed"
            ),
        },
        limits=report_limits(),
    )


def _candidate(verified: Sequence[StartRun]) -> CandidateVerification | None:
    """The verified start with the lowest objective on the re-solved simulation, the first in
    start order on a tie (spec §8.5)."""
    best: CandidateVerification | None = None
    for run in verified:
        assert run.verification is not None and run.verification.objective is not None
        if best is None or run.verification.objective < best.objective:  # type: ignore[operator]
            best = run.verification
    return best


def _distinct(formulation: NlpFormulation, verified: Sequence[StartRun]) -> int:
    """Verified decisions more than `TAU_DISTINCT` apart, scaled, greedy in start order."""
    scales = np.array([decision.scale for decision in formulation.decisions])
    representatives: list[npt.NDArray[np.float64]] = []
    for run in verified:
        assert run.final_decisions is not None
        point = np.array(run.final_decisions) / scales
        if all(np.max(np.abs(point - other)) > TAU_DISTINCT for other in representatives):
            representatives.append(point)
    return len(representatives)
