"""The general NLP gray-box adapter: `CompiledProblem`'s parametric twin as a PyNumero
`ExternalGreyBoxModel`, solved by the audited cyipopt (M03 spec §8; ADR 0032 D1-D5; WO-8).

This is the one `openflowsheet` module that imports Pyomo and cyipopt. It exists only with the
optional `nlp` extra in the audited environment of `docs/m03-ipopt-audit.md` (built by
`scripts/build-m03-ipopt-env.sh`); `closure.optimize` imports it only after
`optimization_readiness` returned `READY_FOR_OPTIMIZATION`, and the default gate never imports it
(gate G6).

**The model** (D1, spec §8.2). The gray box's inputs are the primal `z = (x, d)` of
`FullSpaceNlp` — every state variable, then the decisions — and its equality constraints are the
kept rows `F_K(x; d)`, evaluated by the parametric twin with the decisions symbolic; its Jacobian is
the twin's exact `[F_x,K  F_p,K]`. Pyomo holds only the declared objective and inequality
constraints (linear or quadratic in named variables, never a penalty term), the bounds and the user
scaling. The initial point is the verified simulation state at the start.

**The Hessian** (D2, spec §8.3) is absent: the gray box implements no Hessian method, Ipopt is
configured with `hessian_approximation = limited-memory` (history 6) explicitly, and an exact
Hessian request never reaches this module (`optimization_readiness` refuses it
`HESSIAN_UNAVAILABLE`; `optimize` here refuses it again before any solver call).

**Evaluation errors** (spec §8.2, §14 Q-F4). A property block's domain or block error inside the
twin (`TwinEvaluationError`) is raised as PyNumero's `PyNumeroEvaluationError`, which
`CyIpoptNLP` (Pyomo 6.10.1, cyipopt 1.7.0) turns into `cyipopt.CyIpoptEvaluationError`, which
cyipopt reports to Ipopt as a failed evaluation: at a trial point Ipopt rejects it and cuts the
step. Never a NaN, never a clipped value. Each start records how many evaluations failed.

**The verdict** (D3, spec §8.5 Amendment 1). Ipopt's integer `ApplicationReturnStatus` is read
from `info["status"]`. V1-V6 run on the decisions every start returns, whatever Ipopt's status;
`closure.classify_starts` classifies each start and gives the report's status. This module computes
no status of its own.

**The environment** ([A10], audit §9). Before any solve, `PyNumero`'s ASL library must be the
audited build (its SHA-256 equals `closure.AUDITED_PYNUMERO_ASL_SHA256`; Pyomo otherwise finds an
unaudited `~/.pyomo/lib` build unless `PYOMO_CONFIG_DIR` points at the environment), and no object
of the CasADi wheel's METIS closure and no HSL object may be mapped. Otherwise the report is
`UNSUPPORTED(NLP_SOLVER_UNAVAILABLE)` and nothing is solved. After the solves, the report's
`solver.environment` records the thread variables, each mapped OpenMP runtime's effective
`omp_get_max_threads()` and the ASL library actually loaded (M03 review F2). Nothing here sets the
thread count: single-threading is recorded, not enforced (review ruling Q2).
"""

from __future__ import annotations

import contextlib
import ctypes
import dataclasses
import hashlib
import importlib.util
import logging
import math
import os
import re
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

import cyipopt
import numpy as np
import numpy.typing as npt
import pyomo.environ as pyo
import scipy.sparse as sp
from pyomo.contrib.pynumero.asl import AmplInterface
from pyomo.contrib.pynumero.exceptions import PyNumeroEvaluationError
from pyomo.contrib.pynumero.interfaces.cyipopt_interface import CyIpoptNLP
from pyomo.contrib.pynumero.interfaces.external_grey_box import (
    ExternalGreyBoxBlock,
    ExternalGreyBoxModel,
)
from pyomo.contrib.pynumero.interfaces.pyomo_grey_box_nlp import PyomoNLPWithGreyBoxBlocks

from openflowsheet._platform import LOADED_LIBRARY_MODE
from openflowsheet.assessment.quantities import ASSESSMENT_PREFIX
from openflowsheet.compile.casadi_backend import TwinEvaluationError
from openflowsheet.models.syn001.flowsheet import Syn001Flowsheet
from openflowsheet.studies.nlp.closure import (
    AUDIT_DOCUMENT,
    AUDIT_GATE,
    AUDIT_VERDICT,
    AUDITED_PYNUMERO_ASL_SHA256,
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
    assessment_names,
    is_assessment_name,
)
from openflowsheet.studies.nlp.host import NlpHost, as_host
from openflowsheet.studies.nlp.verification import CandidateVerification, verify_candidate

#: Ipopt's integer-valued options among spec §8.4's; every other numeric option is a Number.
#: cyipopt picks Ipopt's option type from the Python type, so the recorded values (verbatim, spec
#: §8.4) are passed with their Ipopt type: `bound_relax_factor = 0` is the Number 0.0.
IPOPT_INTEGER_OPTIONS: Final = frozenset(
    {"limited_memory_max_history", "acceptable_iter", "max_iter", "print_level"}
)
#: Spec §8.5: verified decisions more than this apart (scaled, ∞-norm) are distinct solutions.
TAU_DISTINCT: Final = 1e-6
#: Spec §9 G2: what a mapped object under the CasADi package directory may not name.
CASADI_METIS_CLOSURE: Final = re.compile(r"ipopt|mumps|metis|coinmumps|coinmetis", re.IGNORECASE)
#: Spec §9 G4: no HSL object.
HSL_OBJECT: Final = re.compile(r"hsl", re.IGNORECASE)


# -- the gray box ---------------------------------------------------------------------------------


class FullSpaceGreyBox(ExternalGreyBoxModel):  # type: ignore[misc]
    """`FullSpaceNlp`'s equality rows and their exact Jacobian as PyNumero's gray box.

    Inputs `primal_ids` (the state, then the decisions); equality constraints `equality_ids`;
    outputs `nlp.output_ids` — none without an assessment, else the bound assessment outputs and
    their admissibility rows (E01 §4.10.2); no objective, no Hessian. A twin evaluation error is
    re-raised as `PyNumeroEvaluationError` and counted; any other exception propagates."""

    def __init__(self, nlp: FullSpaceNlp) -> None:
        self.nlp = nlp
        self._z = nlp.initial_point()
        self._pattern: tuple[npt.NDArray[np.int64], npt.NDArray[np.int64]] | None = None
        self._output_pattern: tuple[npt.NDArray[np.int64], npt.NDArray[np.int64]] | None = None
        self.evaluation_errors: list[str] = []

    def input_names(self) -> list[str]:
        return list(self.nlp.primal_ids)

    def equality_constraint_names(self) -> list[str]:
        return list(self.nlp.equality_ids)

    def output_names(self) -> list[str]:
        return list(self.nlp.output_ids)

    def set_input_values(self, input_values: npt.NDArray[np.float64]) -> None:
        self._z = np.array(input_values, dtype=np.float64)

    def get_equality_constraint_scaling_factors(self) -> npt.NDArray[np.float64]:
        return self.nlp.equality_scaling()

    def evaluate_equality_constraints(self) -> npt.NDArray[np.float64]:
        try:
            return self.nlp.equality_residual(self._z)
        except TwinEvaluationError as error:
            raise self._failed("residual", error) from error

    def evaluate_jacobian_equality_constraints(self) -> sp.coo_matrix:
        try:
            jacobian = self.nlp.equality_jacobian(self._z).tocoo()
        except TwinEvaluationError as error:
            raise self._failed("jacobian", error) from error
        # Ipopt is handed the structure once; every later Jacobian must fill exactly that pattern.
        # The twin's CSC is structural and canonical (`_csc_from_triplets`), so this holds by
        # construction, and a violation is a bug, not an evaluation error.
        self._pattern = _same_pattern(self._pattern, jacobian, "the twin's Jacobian")
        return jacobian

    def get_output_constraint_scaling_factors(self) -> npt.NDArray[np.float64]:
        return self.nlp.output_scaling()

    def evaluate_outputs(self) -> npt.NDArray[np.float64]:
        try:
            return self.nlp.output_values(self._z)
        except TwinEvaluationError as error:
            raise self._failed("assessment output", error) from error

    def evaluate_jacobian_outputs(self) -> sp.coo_matrix:
        try:
            jacobian = self.nlp.output_jacobian(self._z).tocoo()
        except TwinEvaluationError as error:
            raise self._failed("assessment jacobian", error) from error
        # The same guard as the equality Jacobian's (E01 §4.10.2, A34).
        self._output_pattern = _same_pattern(
            self._output_pattern, jacobian, "the assessment twin's Jacobian"
        )
        return jacobian

    def _failed(self, what: str, error: TwinEvaluationError) -> PyNumeroEvaluationError:
        self.evaluation_errors.append(f"{what}: {error}")
        return PyNumeroEvaluationError(f"twin {what} evaluation failed: {error}")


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


class _Names:
    """What a declared expression's names stand for in Pyomo: a state variable or decision is
    the gray box's input, `assessment:<id>` its output `<id>` (E01 §4.10.2)."""

    def __init__(self, inputs: Any, outputs: Any) -> None:
        self._inputs, self._outputs = inputs, outputs

    def __getitem__(self, name: str) -> Any:
        if is_assessment_name(name):
            return self._outputs[assessment_names((name,))[0]]
        return self._inputs[name]


def _expression(expression: QuadraticExpression, variables: Any) -> Any:
    """A declared linear or quadratic expression over the gray box's input variables (and,
    with an assessment, its outputs)."""
    terms: list[Any] = [expression.constant]
    terms.extend(coefficient * variables[name] for name, coefficient in expression.linear.items())
    terms.extend(
        coefficient * variables[first] * variables[second]
        for (first, second), coefficient in expression.quadratic.items()
    )
    return sum(terms[1:], terms[0])


def build_model(nlp: FullSpaceNlp, box: FullSpaceGreyBox) -> Any:
    """The Pyomo model of spec §8.2: the gray box, its bounds and initial point, the declared
    objective and inequality constraints, and the user scaling."""
    formulation = nlp.formulation
    model = pyo.ConcreteModel(name=formulation.problem_id)
    model.greybox = ExternalGreyBoxBlock()
    model.greybox.set_external_model(box)
    inputs = model.greybox.inputs
    lower, upper = nlp.bound_arrays()
    for name, value, low, high in zip(
        nlp.primal_ids, nlp.initial_point(), lower, upper, strict=True
    ):
        inputs[name].value = float(value)
        inputs[name].setlb(None if math.isinf(low) else float(low))
        inputs[name].setub(None if math.isinf(high) else float(high))
    names = _Names(inputs, model.greybox.outputs) if nlp.output_ids else inputs
    model.objective = pyo.Objective(
        expr=_expression(formulation.objective, names), sense=pyo.minimize
    )
    ids = [constraint.constraint_id for constraint in formulation.constraints]
    by_id = {constraint.constraint_id: constraint for constraint in formulation.constraints}
    model.inequalities = pyo.Constraint(
        ids,
        rule=lambda _, name: (
            by_id[name].lower,
            _expression(by_id[name].expression, names),
            by_id[name].upper,
        ),
    )
    # OPT §4.4: each output block's admissibility rows are `row ≥ 0`, scaling 1, in a component
    # of the block's own (E01 §4.10.2's `assessment_admissibility`; WO-5's phase rows).
    for block in nlp.output_blocks:
        model.add_component(
            block.constraint,
            pyo.Constraint(
                list(block.admissibility),
                rule=lambda _, name: model.greybox.outputs[name] >= 0.0,
            ),
        )
    model.scaling_factor = pyo.Suffix(direction=pyo.Suffix.EXPORT)
    for name, factor in zip(nlp.primal_ids, nlp.primal_scaling(), strict=True):
        model.scaling_factor[inputs[name]] = float(factor)
    model.scaling_factor[model.objective] = 1.0
    for name in ids:
        model.scaling_factor[model.inequalities[name]] = 1.0
    if nlp.output_ids:
        outputs = model.greybox.outputs
        for name, value, factor in zip(
            nlp.output_ids,
            nlp.output_values(nlp.initial_point()),
            nlp.output_scaling(),
            strict=True,
        ):
            outputs[name].value = float(value)  # G(x₀)
            model.scaling_factor[outputs[name]] = float(factor)
        for block in nlp.output_blocks:
            component = model.component(block.constraint)
            for name in block.admissibility:
                model.scaling_factor[component[name]] = 1.0
    return model


# -- the direct problem ---------------------------------------------------------------------------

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
        return self._iterations(self.nlp, self._problem, *state)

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


# -- the PyNumero problem -------------------------------------------------------------------------


class PyNumeroProblem:
    """The same problem through Pyomo's PyNumero, with `IpoptProblem`'s interface."""

    def __init__(self, nlp: FullSpaceNlp) -> None:
        self.nlp = nlp
        self.box = FullSpaceGreyBox(nlp)
        self.evaluation_errors = self.box.evaluation_errors
        self.model = build_model(nlp, self.box)
        with _quiet_unexported_scaling():
            self.pynumero = PyomoNLPWithGreyBoxBlocks(self.model)

    def solve(
        self, options: Mapping[str, int | float | str], iterations: _Iterations
    ) -> tuple[npt.NDArray[np.float64], dict[str, Any]]:
        pynumero = self.pynumero
        # Explicit, not Pyomo's version-dependent default: an evaluation error is reported to
        # Ipopt (which rejects a trial point), never re-raised to end the run (spec §14 Q-F4).
        problem = CyIpoptNLP(
            pynumero, intermediate_callback=iterations, halt_on_evaluation_error=False
        )
        objective_scaling, primal_scaling, constraint_scaling = problem.scaling_factors()
        problem.set_problem_scaling(
            1.0 if objective_scaling is None else objective_scaling,
            np.ones(pynumero.n_primals()) if primal_scaling is None else primal_scaling,
            np.ones(pynumero.n_constraints()) if constraint_scaling is None else constraint_scaling,
        )
        for name, value in options.items():
            problem.add_option(name, value)
        primal, info = problem.solve(problem.x_init())
        return _by_primal_id(self.model, pynumero, self.nlp, np.asarray(primal)), info


#: The problem class `solve_start` solves with. `scripts/x07b_g1_compare.py` runs both.
PROBLEM: type[PyNumeroProblem] | type[IpoptProblem] = PyNumeroProblem


class _UnexportedScaling(logging.Filter):
    """Drops the NL writer's note that the gray box's input scaling is not in the NL file: the
    NL file carries only the Pyomo part, and `PyomoNLPWithGreyBoxBlocks` reads the inputs' scaling
    from the same suffix itself."""

    def filter(self, record: logging.LogRecord) -> bool:
        return "not exported as part of the NL file" not in record.getMessage()


@contextlib.contextmanager
def _quiet_unexported_scaling() -> Iterator[None]:
    logger = logging.getLogger("pyomo.repn.plugins.nl_writer")
    note = _UnexportedScaling()
    logger.addFilter(note)
    try:
        yield
    finally:
        logger.removeFilter(note)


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
        nlp: Any,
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
    problem: PyNumeroProblem | IpoptProblem | None = None
    try:
        nlp = FullSpaceNlp(host, formulation, readiness.point, readiness.start)
        problem = PROBLEM(nlp)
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


def _by_primal_id(
    model: Any, pynumero: Any, nlp: FullSpaceNlp, primal: npt.NDArray[np.float64]
) -> npt.NDArray[np.float64]:
    """Ipopt's primal, which PyNumero orders its own way, in `nlp.primal_ids` order."""
    position = {name: index for index, name in enumerate(pynumero.primals_names())}
    inputs = model.greybox.inputs
    return np.array(
        [primal[position[inputs[name].getname(fully_qualified=True)]] for name in nlp.primal_ids],
        dtype=np.float64,
    )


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


def pynumero_asl() -> tuple[str | None, str | None]:
    """The ASL library PyNumero will load, and its SHA-256 (`None` when it finds none)."""
    if not AmplInterface.available():
        return None, None
    path = Path(AmplInterface.libname)
    return str(path), hashlib.sha256(path.read_bytes()).hexdigest()


def forbidden_mapped_objects() -> list[str]:
    """Mapped objects the [A10] audit forbids: any from the CasADi wheel's METIS closure (G2) and
    any HSL object (G4). Read from `/proc/self/maps` (the audited platform is linux x86-64)."""
    # Located, not imported: only the compile backend imports CasADi (ADR 0003 D5.7).
    package = importlib.util.find_spec("casadi")
    if package is None or not package.submodule_search_locations:
        return []
    casadi_directory = Path(package.submodule_search_locations[0]).resolve()
    found = set()
    for line in Path("/proc/self/maps").read_text(encoding="utf-8").splitlines():
        parts = line.split(maxsplit=5)
        if len(parts) < 6 or not parts[5].startswith("/"):
            continue
        path = Path(parts[5].removesuffix(" (deleted)"))
        under_casadi = casadi_directory in path.parents
        if (under_casadi and CASADI_METIS_CLOSURE.search(path.name)) or HSL_OBJECT.search(
            path.name
        ):
            found.add(str(path))
    return sorted(found)


def environment_problems() -> list[str]:
    """Why the loaded NLP stack is not the audited one, or `[]` (audit §9 items 1, 2 and 4)."""
    problems = []
    library, digest = pynumero_asl()
    if library is None:
        problems.append("PyNumero finds no libpynumero_ASL")
    elif digest != AUDITED_PYNUMERO_ASL_SHA256:
        problems.append(
            f"PyNumero loads {library} (sha256 {digest}), not the audited build "
            f"{AUDITED_PYNUMERO_ASL_SHA256}; set PYOMO_CONFIG_DIR=<env>/share/pyomo"
        )
    forbidden = forbidden_mapped_objects()
    if forbidden:
        problems.append(f"objects the audit forbids are mapped: {forbidden}")
    return problems


#: M03 review F2: the thread variables a BLAS or OpenMP runtime of the NLP stack reads.
THREAD_VARIABLES: Final = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")
#: An OpenMP runtime's file name: LLVM's `libomp`, GNU's `libgomp`, Intel's `libiomp5`.
OPENMP_RUNTIME: Final = re.compile(r"\Alib(?:omp|gomp|iomp5)(?:[.-]|\Z)")


def openmp_runtimes() -> list[dict[str, Any]]:
    """Each mapped OpenMP runtime, by file name, with its effective `omp_get_max_threads()`.

    Read through `ctypes` from the object already mapped (`RTLD_NOLOAD`: nothing new is loaded),
    on the calling thread, after the solves: the value the runtime's thread pool was sized by."""
    paths = set()
    for line in Path("/proc/self/maps").read_text(encoding="utf-8").splitlines():
        parts = line.split(maxsplit=5)
        if len(parts) == 6 and parts[5].startswith("/"):
            path = Path(parts[5].removesuffix(" (deleted)"))
            if OPENMP_RUNTIME.match(path.name):
                paths.add(path)
    runtimes = []
    for path in sorted(paths):
        try:
            library = ctypes.CDLL(str(path), mode=LOADED_LIBRARY_MODE)
            get_max_threads = library.omp_get_max_threads
        except (OSError, AttributeError):
            threads = None
        else:
            get_max_threads.restype = ctypes.c_int
            get_max_threads.argtypes = []
            threads = int(get_max_threads())
        runtimes.append({"library": path.name, "max_threads": threads})
    return runtimes


def solver_environment() -> dict[str, Any]:
    """The report's `solver.environment` (M03 review F2; ADR 0007 D6): the thread variables as set
    (`None` where unset), each mapped OpenMP runtime's effective thread count, and the path and
    SHA-256 of the `libpynumero_ASL` PyNumero loads."""
    library, digest = pynumero_asl()
    return {
        "thread_variables": {name: os.environ.get(name) for name in THREAD_VARIABLES},
        "openmp": openmp_runtimes(),
        "pynumero_asl": {"path": library, "sha256": digest},
    }


def ipopt_version() -> str:
    return ".".join(str(part) for part in cyipopt.IPOPT_VERSION)


# -- the report -----------------------------------------------------------------------------------


def optimize(
    formulation: NlpFormulation, flowsheet: NlpHost | Syn001Flowsheet, readiness: Readiness
) -> OptimizationReport:
    """Multistart Ipopt over the full-space gray box and the report (spec §8.5-§8.6).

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
