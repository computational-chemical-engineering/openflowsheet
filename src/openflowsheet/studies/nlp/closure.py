"""The study-level optimization closure: readiness, the report, and `optimize()`'s unsupported path.

M03 spec §8.6, §8.7; ADR 0032 D5, D6 (D16's M03 half). `optimization_readiness` returns
`READY_FOR_OPTIMIZATION` only when the formulation closes **and** an audited NLP solver is
importable; otherwise `unsupported` with every failing reason, in the specification's order:

| Reason | Condition that failed |
| --- | --- |
| `UNKNOWN_DECISION` | every decision id is a pinned input |
| `BOUNDS_UNDECLARED` | every decision has a finite box with lower < upper |
| `START_OUTSIDE_BOUNDS` | every start inside the box |
| `DECISION_INCONSISTENT_WITH_ELIMINATED_ROWS` | the decisions pass Q3 at every start |
| `UNKNOWN_VARIABLE` | every variable the objective and constraints name exists |
| `ASSESSMENT_OUTPUT_UNKNOWN` | every `assessment:<id>` named is bound (E01 §4.10.2) |
| `ASSESSMENT_OUTPUT_UNAVAILABLE` | no `assessment:<id>` named is `null` in the program (E01 §4.9) |
| `ASSESSMENT_PARAMETER_STRUCTURAL` | no decision is a structural θ of the program |
| `ASSESSMENT_PARAMETER_DECISION` | no decision is a θ of the program (unsupported on day one) |
| `HESSIAN_UNAVAILABLE` | the Hessian policy is the limited-memory approximation |
| `SIMULATION_NOT_READY` | every start solves and certifies `VERIFIED` |
| `ASSESSMENT_REGIME_INADMISSIBLE` | the held regime's rows are ≥ −τ_feas at every start |
| `ASSESSMENT_OBJECTIVE_UNSCALED` | an objective on outputs has 1e-3 ≤ abs(f) ≤ 1e3 at every start |
| `NLP_SOLVER_UNAVAILABLE` | the `nlp` extra, in an environment made from the packaged locks |

`optimize()` calls it first and returns an `OptimizationReport` with status `UNSUPPORTED` and those
reasons — never an `ImportError`, never a partial success. When it is ready, every other status
comes from `classify_starts` (spec §8.5, Amendment 1): each start classified from Ipopt's return
status and the V1-V5 outcomes on the re-solved simulation, the report taking the highest
classification under `KKT_POINT_VERIFIED` > `NOT_VERIFIED` > `INFEASIBLE_REPORTED` >
`SOLVER_FAILED`. Whether a solver is available is decided without importing one
(`importlib.util.find_spec`), so the default install never loads cyipopt (gate G6).

OPT (ADR 0071 D8, design §4.11) lifts R-129: `Application.validate(…, task="optimization")`
takes an optimization request (`studies/nlp/request.py`) and runs its static readiness. The
reason table gains OPT's codes in design §4.5's places; M03's keep their relative order. The
solver is available only on a platform the [A10] `PASS` covers (`AUDITED_PLATFORMS`). This
closure is study-level; it is what an optimizer sits behind.
"""

from __future__ import annotations

import importlib
import importlib.metadata
import importlib.util
import platform
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final, Literal

import numpy as np

from openflowsheet import _platform
from openflowsheet.assessment.quantities import ASSESSMENT_PREFIX
from openflowsheet.compile.casadi_backend import TwinEvaluationError
from openflowsheet.compile.reference import state_vector
from openflowsheet.environments import read_record, record_problems
from openflowsheet.models import SpecificationError
from openflowsheet.models.syn001.flowsheet import Syn001Flowsheet
from openflowsheet.studies.nlp.formulation import (
    FORMULATION_KIND,
    HESSIAN_APPROXIMATION,
    HESSIAN_POLICY,
    IPOPT_OPTIONS,
    AssessmentClosure,
    AssessmentOutputUnknownError,
    NlpFormulation,
    assessment_closure,
    assessment_twin,
    is_assessment_name,
)
from openflowsheet.studies.nlp.host import CertifiedPoint, DecisionRefusedError, NlpHost, as_host
from openflowsheet.studies.nlp.tolerances import TAU_FEAS
from openflowsheet.studies.nlp.verification import CHECKS, CandidateVerification, CheckOutcome
from openflowsheet.studies.sensitivity import TAU_ALIAS, OutputFunctional, StudyParameter

if TYPE_CHECKING:
    from openflowsheet.compile.spec import ProblemSpec

SCHEMA_VERSION: Final = "optimization-report-v1"
#: The [A10] audit of the optional NLP path (spec §9): the document, its gate and its verdict.
AUDIT_DOCUMENT: Final = "docs/m03-ipopt-audit.md"
AUDIT_GATE: Final = "G-A10"
AUDIT_VERDICT: Final = "PASS"
#: N1, Frank's answer on the licences of the `nlp` extra's stack (audit §7; ADR 0032 D5): accepted
#: on 2026-10-16 (R-450). The capability needs both this acceptance and the extra
#: (`pyproject.toml`): withdrawing it reverts the commit that sets this to True and the one that
#: declares the extra, and re-takes the inventory (`scripts/m03_ipopt_inventory.py --env <env>`).
#: Without the acceptance,
#: `audited_solver()` is unavailable, so `optimize()` reports `UNSUPPORTED(NLP_SOLVER_UNAVAILABLE)`
#: and solves nothing, even in the audited environment (M03 review F4).
NLP_LICENCES_ACCEPTED: Final = True
#: The one module allowed to import cyipopt (WO-8), and the library it needs.
ADAPTER_MODULE: Final = "openflowsheet.studies.nlp.greybox"
NLP_LIBRARIES: Final = ("cyipopt",)
#: The admitted platforms, as `running_platform()` spells them: the [A10] `PASS` inventory's
#: (audit §1: linux x86-64; OPT design §2.7), and each with a committed `benchmarks/x07b/` record
#: and a green leg of the CI job `environments` (X07b design §3). Everywhere else the solver is
#: unavailable, naming the platform.
AUDITED_PLATFORMS: Final = ("linux-x86_64", "linux-aarch64", "macos-arm64", "windows-x86_64")
#: What makes the audited environment, from the locks in the package.
BUILD_COMMAND: Final = "python -m openflowsheet.environments build nlp --prefix <directory>"

ReadinessCode = Literal[
    "REVISION_MISMATCH",
    "REVISION_UNBOUND",
    "OPTIMIZATION_ROUTE_UNAVAILABLE",
    "UNKNOWN_DECISION",
    "DECISION_UNIT_NOT_INTERNAL",
    "DECISION_NOT_CONTINUOUS",
    "BOUNDS_UNDECLARED",
    "START_OUTSIDE_BOUNDS",
    "TOO_MANY_STARTS",
    "DECISION_INCONSISTENT_WITH_ELIMINATED_ROWS",
    "UNKNOWN_VARIABLE",
    "ASSESSMENT_OUTPUT_UNKNOWN",
    "ASSESSMENT_OUTPUT_UNAVAILABLE",
    "ASSESSMENT_PARAMETER_STRUCTURAL",
    "ASSESSMENT_PARAMETER_DECISION",
    "HESSIAN_UNAVAILABLE",
    "SIMULATION_NOT_READY",
    "ASSESSMENT_REGIME_INADMISSIBLE",
    "ASSESSMENT_OBJECTIVE_UNSCALED",
    "REGIME_MARGIN_UNDEFINED",
    "NLP_SOLVER_UNAVAILABLE",
]
#: Spec §8.7's order, which is the order reasons are listed in, with OPT's codes (design §4.5,
#: ADR 0071) where its table puts them; M03's codes keep their relative order, so a SYN-001
#: report lists its reasons as before.
READINESS_ORDER: Final[tuple[ReadinessCode, ...]] = (
    "REVISION_MISMATCH",
    "REVISION_UNBOUND",
    "OPTIMIZATION_ROUTE_UNAVAILABLE",
    "UNKNOWN_DECISION",
    "DECISION_UNIT_NOT_INTERNAL",
    "DECISION_NOT_CONTINUOUS",
    "BOUNDS_UNDECLARED",
    "START_OUTSIDE_BOUNDS",
    "TOO_MANY_STARTS",
    "DECISION_INCONSISTENT_WITH_ELIMINATED_ROWS",
    "UNKNOWN_VARIABLE",
    "ASSESSMENT_OUTPUT_UNKNOWN",
    "ASSESSMENT_OUTPUT_UNAVAILABLE",
    "ASSESSMENT_PARAMETER_STRUCTURAL",
    "ASSESSMENT_PARAMETER_DECISION",
    "HESSIAN_UNAVAILABLE",
    "SIMULATION_NOT_READY",
    "ASSESSMENT_REGIME_INADMISSIBLE",
    "ASSESSMENT_OBJECTIVE_UNSCALED",
    "REGIME_MARGIN_UNDEFINED",
    "NLP_SOLVER_UNAVAILABLE",
)
#: E01 review S1: the range of `|f(x₀)|` an objective naming an assessment output must lie in.
#: V5 scores stationarity in the objective's declared units (TAU_KKT absolute), so an unscaled
#: SI output (an impact rate of 1e-5 kg/s) would pass V5 everywhere.
OBJECTIVE_SCALE_RANGE: Final = (1.0e-3, 1.0e3)
ReadinessStatus = Literal["READY_FOR_OPTIMIZATION", "unsupported"]
ReportStatus = Literal[
    "KKT_POINT_VERIFIED", "NOT_VERIFIED", "INFEASIBLE_REPORTED", "SOLVER_FAILED", "UNSUPPORTED"
]
StartClassification = Literal[
    "KKT_POINT_VERIFIED", "NOT_VERIFIED", "INFEASIBLE_REPORTED", "SOLVER_FAILED"
]
#: Spec §8.5 (Amendment 1): the report's status is its starts' highest classification, in this
#: order. A refuted claim of success outranks Ipopt's local, heuristic infeasibility verdict.
STATUS_PRECEDENCE: Final[tuple[StartClassification, ...]] = (
    "KKT_POINT_VERIFIED",
    "NOT_VERIFIED",
    "INFEASIBLE_REPORTED",
    "SOLVER_FAILED",
)
#: Ipopt's `ApplicationReturnStatus` (`IpReturnCodes_inc.h`), the integer cyipopt reports as
#: `info["status"]`. Only rules 2 and 3 of spec §8.5 read a value; the names are for the detail.
IPOPT_STATUS_NAMES: Final[Mapping[int, str]] = {
    0: "Solve_Succeeded",
    1: "Solved_To_Acceptable_Level",
    2: "Infeasible_Problem_Detected",
    3: "Search_Direction_Becomes_Too_Small",
    4: "Diverging_Iterates",
    5: "User_Requested_Stop",
    6: "Feasible_Point_Found",
    -1: "Maximum_Iterations_Exceeded",
    -2: "Restoration_Failed",
    -3: "Error_In_Step_Computation",
    -4: "Maximum_CpuTime_Exceeded",
    -5: "Maximum_WallTime_Exceeded",
    -10: "Not_Enough_Degrees_Of_Freedom",
    -11: "Invalid_Problem_Definition",
    -12: "Invalid_Option",
    -13: "Invalid_Number_Detected",
    -100: "Unrecoverable_Exception",
    -101: "NonIpopt_Exception_Thrown",
    -102: "Insufficient_Memory",
    -199: "Internal_Error",
}
#: Spec §8.5 rule 2: the statuses with which Ipopt claims a solution.
IPOPT_CLAIMS_SOLUTION: Final = frozenset({0, 1})
#: Spec §8.5 rule 3: `Infeasible_Problem_Detected`.
IPOPT_INFEASIBLE: Final = 2


# -- the solver --------------------------------------------------------------------------------


@dataclass(frozen=True)
class SolverAvailability:
    """Whether an audited NLP solver can be used, and why not."""

    available: bool
    detail: str
    versions: Mapping[str, str | None] = field(default_factory=dict)
    audit_document: str = AUDIT_DOCUMENT
    audit_gate: str = AUDIT_GATE
    audit_verdict: str = AUDIT_VERDICT

    def as_document(self) -> dict[str, Any]:
        return {
            "available": self.available,
            "detail": self.detail,
            "versions": dict(self.versions),
            "audit": {
                "document": self.audit_document,
                "gate": self.audit_gate,
                "verdict": self.audit_verdict,
            },
        }


def running_platform() -> str:
    """The running platform as `AUDITED_PLATFORMS` names it: its id (`_platform.platform_id`), or
    `<sys.platform>-<machine>` where it has none."""
    return _platform.platform_id() or f"{sys.platform}-{platform.machine()}"


def audited_solver(platform_id: str | None = None) -> SolverAvailability:
    """The `nlp` extra's state, found without importing it (G6), N1's licence acceptance,
    whether the running platform is admitted (`AUDITED_PLATFORMS`), and
    last whether the running environment is one made from the packaged locks (`_record_problem`).

    `platform_id` defaults to `running_platform()`; a test names another to take the
    platform-not-audited path on an audited machine. On an audited platform, and wherever the
    extra is absent, the detail does not name the platform (OPT review M6: M03's report pins it on
    every platform); where the extra is present on an unaudited platform, the platform's problem
    is appended, naming it."""
    versions = {name: _version(name) for name in ("ipopt", "cyipopt", "pyomo")}
    running = running_platform() if platform_id is None else platform_id
    missing = [name for name in NLP_LIBRARIES if importlib.util.find_spec(name) is None]
    problems = []
    if missing:
        problems.append(f"the optional `nlp` extra is not installed ({', '.join(missing)} absent)")
    if importlib.util.find_spec(ADAPTER_MODULE) is None:
        problems.append(f"the gray-box adapter {ADAPTER_MODULE} (WO-8) is not present")
    if AUDIT_VERDICT != "PASS":
        problems.append(f"the [A10] verdict is {AUDIT_VERDICT}")
    if not NLP_LICENCES_ACCEPTED:
        problems.append("the licences of the `nlp` extra's stack are not accepted (N1)")
    if running not in AUDITED_PLATFORMS and not missing:
        problems.append(
            f"the platform {running} is not audited (the [A10] PASS covers "
            f"{', '.join(AUDITED_PLATFORMS)})"
        )
    problems += _record_problem()
    if problems:
        return SolverAvailability(
            False,
            "; ".join(problems) + f" — see {AUDIT_DOCUMENT} ({AUDIT_GATE}: {AUDIT_VERDICT})",
            versions,
        )
    return SolverAvailability(True, f"audited by {AUDIT_DOCUMENT} ({AUDIT_GATE})", versions)


def _record_problem() -> list[str]:
    """Why the running environment (`sys.prefix`) is not the `nlp` one the packaged locks make here,
    as one problem with the command that makes it; empty when it is (X07b design §4.4)."""
    found = record_problems(read_record(Path(sys.prefix)), _platform.platform_id(), "nlp")
    return [f"{'; '.join(found)}: build the environment with `{BUILD_COMMAND}`"] if found else []


def _version(distribution: str) -> str | None:
    try:
        return importlib.metadata.version(distribution)
    except importlib.metadata.PackageNotFoundError:
        return None


SolverProbe = Callable[[], SolverAvailability]


# -- readiness ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class ReadinessReason:
    code: ReadinessCode
    detail: str
    subject: str | None = None

    def as_document(self) -> dict[str, Any]:
        return {"code": self.code, "detail": self.detail, "subject": self.subject}


@dataclass(frozen=True)
class StartReadiness:
    """What readiness found at one start: the certified solve, its regimes, Q3's residuals."""

    start: tuple[float, ...]
    outcome: str
    message: str
    certificate_status: str | None
    regimes: Mapping[str, str] | None
    alias_residuals: Mapping[str, float | None] | None
    state: Mapping[str, float] | None = None
    #: The host's certified point (OPT §4.1); in memory only, never compared or serialised.
    point: CertifiedPoint | None = field(default=None, compare=False, repr=False)

    def as_document(self) -> dict[str, Any]:
        return {
            "start": list(self.start),
            "outcome": self.outcome,
            "message": self.message,
            "certificate_status": self.certificate_status,
            "regimes": dict(self.regimes) if self.regimes is not None else None,
            "alias_residuals": (
                dict(self.alias_residuals) if self.alias_residuals is not None else None
            ),
        }


@dataclass(frozen=True)
class Readiness:
    status: ReadinessStatus
    reasons: tuple[ReadinessReason, ...]
    solver: SolverAvailability
    starts: tuple[StartReadiness, ...]

    @property
    def codes(self) -> tuple[ReadinessCode, ...]:
        return tuple(dict.fromkeys(reason.code for reason in self.reasons))

    @property
    def declared_regimes(self) -> Mapping[str, str] | None:
        """The formulation's regimes: the first verified start's."""
        return next((start.regimes for start in self.starts if start.regimes is not None), None)

    def as_document(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "reasons": [reason.as_document() for reason in self.reasons],
            "solver": self.solver.as_document(),
            "starts": [start.as_document() for start in self.starts],
        }


def optimization_readiness(
    formulation: NlpFormulation,
    flowsheet: NlpHost | Syn001Flowsheet,
    *,
    solver_probe: SolverProbe = audited_solver,
) -> Readiness:
    """Spec §8.7: every failing reason, or `READY_FOR_OPTIMIZATION`.

    `flowsheet` is an NLP host or a SYN-001 flowsheet (`as_host`). `solver_probe` decides
    `NLP_SOLVER_UNAVAILABLE`; it is replaceable so that a test can check each other reason alone,
    and READY, without the audited environment. The rules before the starts are
    `_check_decisions`, `_check_bounds`, `_check_start_bounds`, `_check_variables`,
    `_assessment_outputs` and `_check_hessian`, in that order."""
    host = as_host(flowsheet)
    reasons: list[ReadinessReason] = []
    try:
        spec = host.base_spec()
    except SpecificationError as error:
        spec = None
        reasons.append(ReadinessReason("SIMULATION_NOT_READY", f"the flowsheet: {error}"))

    known_decisions = True
    if spec is not None:
        undecidable = _check_decisions(formulation, spec)
        known_decisions = not undecidable
        reasons.extend(undecidable)
    unbounded = _check_bounds(formulation)
    bounded = not unbounded
    reasons.extend(unbounded)
    reasons.extend(_check_start_bounds(formulation))
    if spec is not None:
        reasons.extend(_check_variables(formulation, spec))
    reasons.extend(_assessment_outputs(formulation))
    reasons.extend(_check_hessian(formulation))

    starts: list[StartReadiness] = []
    if spec is not None and known_decisions:
        for index, start in enumerate(formulation.starts):
            record, found = _start(formulation, host, index, start, bounded, spec)
            starts.append(record)
            reasons.extend(found)
            reasons.extend(_assessment_regime(formulation, index, record))
            reasons.extend(_assessment_objective_scale(formulation, index, record))

    solver = solver_probe()
    if not solver.available:
        reasons.append(ReadinessReason("NLP_SOLVER_UNAVAILABLE", solver.detail, AUDIT_DOCUMENT))

    order = {code: index for index, code in enumerate(READINESS_ORDER)}
    ordered = tuple(sorted(reasons, key=lambda reason: order[reason.code]))
    return Readiness(
        status="unsupported" if ordered else "READY_FOR_OPTIMIZATION",
        reasons=ordered,
        solver=solver,
        starts=tuple(starts),
    )


def _check_decisions(formulation: NlpFormulation, spec: ProblemSpec) -> list[ReadinessReason]:
    """§8.7's decision rule, per decision in order: an assessment θ (`_assessment_theta`), else
    `UNKNOWN_DECISION` when it is not a pinned input of `spec`. Empty when every decision is
    known."""
    found: list[ReadinessReason] = []
    for decision_id in formulation.decision_ids:
        theta = _assessment_theta(formulation, decision_id)
        if theta is not None:
            found.append(theta)
        elif decision_id not in spec.parameter_ids:
            found.append(
                ReadinessReason(
                    "UNKNOWN_DECISION",
                    f"{decision_id!r} is not a pinned input of {spec.label!r}",
                    decision_id,
                )
            )
    return found


def _check_bounds(formulation: NlpFormulation) -> list[ReadinessReason]:
    """§8.7's `BOUNDS_UNDECLARED`, per decision whose box is not finite with lower < upper, in
    order. Empty when every decision is bounded."""
    found: list[ReadinessReason] = []
    for decision in formulation.decisions:
        if not decision.bounded:
            found.append(
                ReadinessReason(
                    "BOUNDS_UNDECLARED",
                    f"{decision.parameter_id}: the box [{decision.lower}, {decision.upper}] is "
                    "not finite with lower < upper",
                    decision.parameter_id,
                )
            )
    return found


def _check_start_bounds(formulation: NlpFormulation) -> list[ReadinessReason]:
    """§8.7's `START_OUTSIDE_BOUNDS`, per start and, within it, per bounded decision whose start
    value is outside its box, in order."""
    found: list[ReadinessReason] = []
    for index, start in enumerate(formulation.starts):
        for decision, value in zip(formulation.decisions, start, strict=True):
            if decision.bounded and not decision.lower <= value <= decision.upper:  # type: ignore[operator]
                found.append(
                    ReadinessReason(
                        "START_OUTSIDE_BOUNDS",
                        f"start {index}: {decision.parameter_id} = {value!r} is outside "
                        f"[{decision.lower!r}, {decision.upper!r}]",
                        decision.parameter_id,
                    )
                )
    return found


def _check_variables(formulation: NlpFormulation, spec: ProblemSpec) -> list[ReadinessReason]:
    """§8.7's `UNKNOWN_VARIABLE`, per formulation variable that is not a variable of `spec`, in
    order."""
    found: list[ReadinessReason] = []
    for name in formulation.variables:
        if name not in spec.variable_ids:
            found.append(
                ReadinessReason(
                    "UNKNOWN_VARIABLE", f"{name!r} is not a variable of {spec.label!r}", name
                )
            )
    return found


def _check_hessian(formulation: NlpFormulation) -> list[ReadinessReason]:
    """§8.7's `HESSIAN_UNAVAILABLE` when the formulation asks for a Hessian other than Ipopt's
    approximation (the only policy); empty otherwise."""
    found: list[ReadinessReason] = []
    if formulation.hessian != HESSIAN_APPROXIMATION:
        found.append(
            ReadinessReason(
                "HESSIAN_UNAVAILABLE",
                f"Hessian {formulation.hessian!r} requested; Capabilities.hessian is absent and "
                f"the only policy is Ipopt's {HESSIAN_APPROXIMATION} approximation",
            )
        )
    return found


def _assessment_theta(formulation: NlpFormulation, decision_id: str) -> ReadinessReason | None:
    """E01 §4.10.2: a decision that is a θ of the bound program. Assessment parameters are never
    decisions on day one; a structural one is named as such."""
    binding = formulation.assessment
    if binding is None or decision_id not in binding.program.theta:
        return None
    if binding.program.theta[decision_id].structural:
        return ReadinessReason(
            "ASSESSMENT_PARAMETER_STRUCTURAL",
            f"{decision_id!r} is a structural assessment parameter; it is never continuous",
            decision_id,
        )
    return ReadinessReason(
        "ASSESSMENT_PARAMETER_DECISION",
        f"{decision_id!r} is an assessment parameter; assessment parameters are not decisions "
        "(unsupported)",
        decision_id,
    )


def _assessment_outputs(formulation: NlpFormulation) -> list[ReadinessReason]:
    """E01 §4.10.2: every `assessment:<id>` named is a bound, published, non-null output."""
    binding = formulation.assessment
    unavailable = {} if binding is None else dict(binding.program.unavailable)
    unknown = set(formulation.unknown_assessment_outputs())
    reasons: list[ReadinessReason] = []
    for name in formulation.assessment_outputs:
        if name in unavailable:
            reasons.append(
                ReadinessReason(
                    "ASSESSMENT_OUTPUT_UNAVAILABLE",
                    f"assessment:{name} is null: {unavailable[name]}",
                    name,
                )
            )
        elif name in unknown:
            reasons.append(
                ReadinessReason(
                    "ASSESSMENT_OUTPUT_UNKNOWN",
                    f"assessment:{name} is not "
                    + ("bound" if binding is None else "a bound output of the program"),
                    name,
                )
            )
    return reasons


def _assessment_regime(
    formulation: NlpFormulation, index: int, start: StartReadiness
) -> list[ReadinessReason]:
    """E01 §4.10.2: the held regime is admissible at a verified start — every admissibility row
    `≥ −τ_feas` at its state and decisions — else `ASSESSMENT_REGIME_INADMISSIBLE`."""
    binding = formulation.assessment
    if binding is None or start.state is None:
        return []
    program = binding.program
    try:
        values = program.evaluate(start.state, formulation.decision_values(start.start))
    except TwinEvaluationError as error:
        return [
            ReadinessReason(
                "ASSESSMENT_REGIME_INADMISSIBLE", f"start {index}: not evaluable: {error}"
            )
        ]
    if not isinstance(values, Mapping):
        return [ReadinessReason("ASSESSMENT_REGIME_INADMISSIBLE", f"start {index}: {values}")]
    violated = [name for name in program.admissibility_ids if values[name] < -TAU_FEAS]
    if not violated:
        return []
    return [
        ReadinessReason(
            "ASSESSMENT_REGIME_INADMISSIBLE",
            f"start {index}: rows below -tau_feas={TAU_FEAS}: {','.join(violated)}",
            ",".join(violated),
        )
    ]


def _assessment_objective_scale(
    formulation: NlpFormulation, index: int, start: StartReadiness
) -> list[ReadinessReason]:
    """E01 review S1: an objective naming an assessment output has `|f| ∈ OBJECTIVE_SCALE_RANGE`
    at a verified start, `f = 0` included in the refusal, else `ASSESSMENT_OBJECTIVE_UNSCALED`.
    It is never normalised silently: that would change the declared problem. A start where the
    program cannot be evaluated is `_assessment_regime`'s to report."""
    binding = formulation.assessment
    objective = formulation.objective
    named = [name for name in objective.variables if is_assessment_name(name)]
    if binding is None or start.state is None or not named:
        return []
    try:
        values = binding.program.evaluate(start.state, formulation.decision_values(start.start))
    except TwinEvaluationError:
        return []
    if not isinstance(values, Mapping) or any(
        name.removeprefix(ASSESSMENT_PREFIX) not in values for name in named
    ):
        return []  # unknown or null outputs are `_assessment_outputs`'s to report
    point = {**start.state, **{f"{ASSESSMENT_PREFIX}{k}": float(v) for k, v in values.items()}}
    f = objective.value(point)
    low, high = OBJECTIVE_SCALE_RANGE
    if low <= abs(f) <= high:
        return []
    scales = {
        name: binding.output_scales.get(name.removeprefix(ASSESSMENT_PREFIX)) for name in named
    }
    return [
        ReadinessReason(
            "ASSESSMENT_OBJECTIVE_UNSCALED",
            f"start {index}: |f| = {abs(f)!r} is outside [{low!r}, {high!r}]; divide the "
            f"objective's assessment terms by the binding's recorded scale {scales}",
            ",".join(named),
        )
    ]


def _start(
    formulation: NlpFormulation,
    host: NlpHost,
    index: int,
    start: Sequence[float],
    bounded: bool,
    spec: Any,
) -> tuple[StartReadiness, list[ReadinessReason]]:
    """One start: it must solve and certify; then Q3 for every decision at its state."""
    values = formulation.decision_values(start)
    try:
        point = host.certify(values)
    except DecisionRefusedError as error:
        reason = ReadinessReason("SIMULATION_NOT_READY", f"start {index}: {error}")
        return StartReadiness(
            tuple(start), "SPECIFICATION_REFUSED", str(error), None, None, None
        ), [reason]
    certificate = point.certificate
    status = certificate.verification_status if certificate else None
    state = point.state
    if not point.verified or state is None:
        reason = ReadinessReason(
            "SIMULATION_NOT_READY", f"start {index}: {point.outcome}: {point.message}"
        )
        return StartReadiness(
            tuple(start), point.outcome, point.message, status, None, None, point=point
        ), [reason]
    regimes = host.regimes(point).declared()
    if not bounded:
        # Q3 needs `StudyParameter`s, which need a finite box; BOUNDS_UNDECLARED is already listed.
        return (
            StartReadiness(
                tuple(start), point.outcome, point.message, status, regimes, None, state, point
            ),
            [],
        )
    parameters = tuple(
        StudyParameter(decision.parameter_id, decision.scale, decision.lower, decision.upper)  # type: ignore[arg-type]
        for decision in formulation.decisions
    )
    # Q3 is a property of each column and does not depend on the outputs requested.
    probe = OutputFunctional.of_variable(spec.variable_ids[0], 1.0)
    sensitivity = host.sensitivity(point, parameters, (probe,), mode="forward")
    residuals = {column.parameter_id: column.alias_residual for column in sensitivity.parameters}
    found = []
    for name, residual in residuals.items():
        if residual is None:
            found.append(
                ReadinessReason(
                    "SIMULATION_NOT_READY",
                    f"start {index}: Q3 could not be evaluated for {name} "
                    f"(sensitivity {sensitivity.status}: {list(sensitivity.refusal_codes)})",
                    name,
                )
            )
        elif residual > TAU_ALIAS:
            found.append(
                ReadinessReason(
                    "DECISION_INCONSISTENT_WITH_ELIMINATED_ROWS",
                    f"start {index}: {name}'s alias residual {residual:.3e} > tau_alias "
                    f"{TAU_ALIAS:g}",
                    name,
                )
            )
    return (
        StartReadiness(
            tuple(start), point.outcome, point.message, status, regimes, residuals, state, point
        ),
        found,
    )


# -- the status rule ---------------------------------------------------------------------------


@dataclass(frozen=True)
class StartEvidence:
    """What spec §8.5's status rule reads of one start: Ipopt's return status, `None` when the run
    ended without one (an evaluation error that ended it, an exception in the adapter); and the
    outcomes of the V checks on the re-solved simulation at the decisions the start returned,
    empty when it returned none. `detail` says why a start has neither."""

    ipopt_status: int | None
    checks: Mapping[str, CheckOutcome]
    detail: str | None = None

    def __post_init__(self) -> None:
        unknown = sorted(set(self.checks) - set(CHECKS))
        if unknown:
            raise ValueError(f"{unknown} are not V checks ({', '.join(CHECKS)})")
        outcomes = set(self.checks.values()) - {"pass", "fail", "not_evaluated"}
        if outcomes:
            raise ValueError(f"{sorted(outcomes)} are not check outcomes")

    @property
    def verified(self) -> bool:
        """V1-V5 all `pass` (V6 records values and decides nothing), and V7 where recorded (E01
        §4.10.3: a changed assessment regime leaves the start unverified, as V2 does)."""
        return all(self.checks.get(check) == "pass" for check in CHECKS[:5]) and (
            self.checks.get("V7", "pass") == "pass"
        )


@dataclass(frozen=True)
class StartReason:
    """A report reason for one start not classified `KKT_POINT_VERIFIED` (spec §8.5): its
    classification as the code, Ipopt's status name and the failing V checks as the detail, and
    `start <i>` as the subject. The same document shape as a `ReadinessReason`."""

    code: StartClassification
    detail: str
    subject: str

    def as_document(self) -> dict[str, Any]:
        return {"code": self.code, "detail": self.detail, "subject": self.subject}


@dataclass(frozen=True)
class StatusVerdict:
    """Each start's classification, the report's status and its reasons (spec §8.5)."""

    classifications: tuple[StartClassification, ...]
    status: StartClassification
    reasons: tuple[StartReason, ...]

    @property
    def local_stationarity(self) -> bool:
        """`claims.local_stationarity`: true exactly when the status is `KKT_POINT_VERIFIED`."""
        return self.status == "KKT_POINT_VERIFIED"

    @property
    def verified_starts(self) -> tuple[int, ...]:
        """The starts a candidate may come from — empty unless the status is
        `KKT_POINT_VERIFIED`, so the candidate is `null` for every other status."""
        return tuple(
            index
            for index, classification in enumerate(self.classifications)
            if classification == "KKT_POINT_VERIFIED"
        )

    def start_records(self, records: Sequence[Mapping[str, Any]]) -> tuple[dict[str, Any], ...]:
        """The report's `starts`: each start's record with its `classification` (spec §8.6)."""
        if len(records) != len(self.classifications):
            raise ValueError(
                f"{len(records)} start records for {len(self.classifications)} classified starts"
            )
        annotated = []
        for record, classification in zip(records, self.classifications, strict=True):
            if record.get("classification", classification) != classification:
                raise ValueError(
                    f"a start record says {record['classification']}, the rule {classification}"
                )
            annotated.append({**record, "classification": classification})
        return tuple(annotated)


def classify_starts(starts: Sequence[StartEvidence]) -> StatusVerdict:
    """Spec §8.5 (Amendment 1), as one pure function of `(Ipopt status, V1-V5)` per start.

    Each start is classified by the first rule that applies: (1) V1-V5 all `pass` →
    `KKT_POINT_VERIFIED`, whatever Ipopt returned; (2) Ipopt status 0 or 1 → `NOT_VERIFIED`, a
    claimed solution the re-solved simulation refuted; (3) status 2 → `INFEASIBLE_REPORTED`;
    (4) anything else, no status included → `SOLVER_FAILED`. The status is the highest
    classification under `STATUS_PRECEDENCE`; `reasons` lists, in start order, every start not
    classified `KKT_POINT_VERIFIED`, so a refuted claim stays visible beside a verified candidate.
    The adapter (WO-8) computes no status of its own."""
    if not starts:
        raise ValueError("a report with no start is refused before any solve (UNSUPPORTED)")
    classifications = tuple(_classification(start) for start in starts)
    status = min(classifications, key=STATUS_PRECEDENCE.index)
    reasons = tuple(
        StartReason(classification, _start_detail(start), f"start {index}")
        for index, (start, classification) in enumerate(zip(starts, classifications, strict=True))
        if classification != "KKT_POINT_VERIFIED"
    )
    return StatusVerdict(classifications, status, reasons)


def _classification(start: StartEvidence) -> StartClassification:
    if start.verified:
        return "KKT_POINT_VERIFIED"
    if start.ipopt_status in IPOPT_CLAIMS_SOLUTION:
        return "NOT_VERIFIED"
    if start.ipopt_status == IPOPT_INFEASIBLE:
        return "INFEASIBLE_REPORTED"
    return "SOLVER_FAILED"


def _start_detail(start: StartEvidence) -> str:
    """Ipopt's status name and the failing V checks (spec §8.5), and the start's own detail."""
    if start.ipopt_status is None:
        parts = ["no Ipopt status"]
    else:
        name = IPOPT_STATUS_NAMES.get(start.ipopt_status, "unknown status")
        parts = [f"Ipopt {name} ({start.ipopt_status})"]
    failing = [check for check in CHECKS if start.checks.get(check) == "fail"]
    parts.append(f"failing V checks: {', '.join(failing) if failing else 'none'}")
    unevaluated = [check for check in CHECKS[:5] if start.checks.get(check, "") != "pass"]
    unevaluated = [check for check in unevaluated if check not in failing]
    if unevaluated:
        parts.append(f"not evaluated: {', '.join(unevaluated)}")
    if start.detail:
        parts.append(start.detail)
    return "; ".join(parts)


# -- the report --------------------------------------------------------------------------------


@dataclass(frozen=True)
class OptimizationReport:
    """Spec §8.6 (blueprint Appendix A: model/study hash, candidate, feasibility, stationarity
    evidence, truth evaluations, domains, starts, budget and limits)."""

    formulation: Mapping[str, Any]
    model: Mapping[str, Any]
    solver: Mapping[str, Any]
    hessian_policy: Mapping[str, Any]
    starts: tuple[Mapping[str, Any], ...]
    candidate: Mapping[str, Any] | None
    distinct_local_solutions: int
    status: ReportStatus
    #: §8.7's readiness reasons when `UNSUPPORTED`; otherwise one per start not verified (§8.5).
    reasons: tuple[ReadinessReason | StartReason, ...]
    claims: Mapping[str, Any]
    limits: Mapping[str, Any]
    schema_version: str = SCHEMA_VERSION
    #: OPT §4.13: the revision, request and identity of an optimisation of a stored revision;
    #: absent (`None`) on M03's SYN-001 path, whose report is unchanged.
    revision: Mapping[str, Any] | None = None

    @property
    def reason_codes(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(reason.code for reason in self.reasons))

    def as_document(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "formulation": dict(self.formulation),
            "model": dict(self.model),
            "solver": dict(self.solver),
            "hessian_policy": dict(self.hessian_policy),
            "starts": [dict(start) for start in self.starts],
            "candidate": dict(self.candidate) if self.candidate is not None else None,
            "distinct_local_solutions": self.distinct_local_solutions,
            "status": self.status,
            "reasons": [reason.as_document() for reason in self.reasons],
            "claims": dict(self.claims),
            "limits": dict(self.limits),
            **({"revision": dict(self.revision)} if self.revision is not None else {}),
        }


def solver_record(
    solver: SolverAvailability, environment: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    """The report's `solver`: versions, the linear solver, §8.4's options verbatim, the audit, and
    the environment the numbers were produced in (`greybox.solver_environment`; `None` when no
    solve ran).

    M03 review F2: ADR 0007 D6 makes the thread count part of the environment identity, and WO-8
    measured that it moves the result (48 OpenMP threads: NLP-1's r by one ulp, NLP-INF 498
    iterations against 597). It is recorded, not enforced (review ruling Q2)."""
    return {
        "ipopt": solver.versions.get("ipopt"),
        "cyipopt": solver.versions.get("cyipopt"),
        "pyomo": solver.versions.get("pyomo"),
        "linear_solver": IPOPT_OPTIONS["linear_solver"],
        "options": dict(IPOPT_OPTIONS),
        "audit": {
            "document": solver.audit_document,
            "gate": solver.audit_gate,
            "verdict": solver.audit_verdict,
        },
        "available": solver.available,
        "detail": solver.detail,
        "environment": dict(environment) if environment is not None else None,
    }


def report_limits() -> dict[str, Any]:
    return {
        "max_iter": IPOPT_OPTIONS["max_iter"],
        "max_wall_time": IPOPT_OPTIONS["max_wall_time"],
        "regime_restriction": (
            "every lifted TP split keeps the start's regime with margin >= tau_regime"
        ),
        "hessian": "absent (limited-memory approximation only)",
    }


def formulation_record(
    formulation: NlpFormulation,
    regimes: Mapping[str, str] | None,
    assessment: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """The report's `formulation`; `assessment` (E01 §4.11, `assessment_record`) only when the
    formulation has a binding, so an M03 report is unchanged."""
    record = {**formulation.as_document(), "kind": FORMULATION_KIND, "declared_regimes": regimes}
    if assessment is not None:
        record["assessment"] = dict(assessment)
    return record


def start_closure(
    formulation: NlpFormulation, flowsheet: NlpHost | Syn001Flowsheet, readiness: Readiness
) -> AssessmentClosure | None:
    """The binding's gray-box closure (E01 §4.10.2) at the first start readiness certified;
    `None` without a binding, without such a start, or where it cannot be formed there. The
    start's problem is the one its certified point was bound at, so `flowsheet` is not read."""
    binding = formulation.assessment
    if binding is None:
        return None
    for start in readiness.starts:
        if start.state is None or start.point is None or start.point.spec is None:
            continue
        decisions = formulation.decision_values(start.start)
        spec = start.point.spec
        try:
            twin = assessment_twin(binding, spec.variable_ids, formulation.decision_ids)
            x = np.array(state_vector(spec, start.state), dtype=np.float64)
            return assessment_closure(binding, twin, x, decisions)
        except (TwinEvaluationError, AssessmentOutputUnknownError, ValueError):
            return None
    return None


def assessment_record(
    formulation: NlpFormulation,
    closure: AssessmentClosure | None,
    candidate: CandidateVerification | None = None,
) -> dict[str, Any] | None:
    """`formulation.assessment` (E01 §4.11): the assessment's and regime's identity, each bound
    output's scale, each admissibility row of the closure with its nominal, and
    `regime_bounds_active` — the rows with scaled slack ≤ τ_feas at the candidate, each with its
    multiplier from V5's least squares, and then `regime_note` in words (E01 review N5). Without a
    closure (no certified start) the outputs carry the binding's scales and there are no rows;
    without a candidate nothing is active."""
    binding = formulation.assessment
    if binding is None:
        return None
    program = binding.program
    spec = program.context.spec
    if closure is not None:
        outputs = [{"id": name, "scale": closure.scales[name]} for name in closure.outputs]
        admissibility = [
            {"id": name, "nominal": closure.nominals[name]} for name in closure.admissibility
        ]
    else:
        known = [name for name in program.output_ids if name in set(binding.outputs)]
        outputs = [{"id": name, "scale": float(binding.output_scales[name])} for name in known]
        admissibility = []
    active: list[dict[str, Any]] = []
    if candidate is not None and candidate.kkt is not None:
        for name in closure.admissibility if closure is not None else ():
            slack = candidate.slacks.get(name, {}).get("lower")
            multiplier = candidate.kkt.multipliers.get(name)
            if slack is not None and slack <= TAU_FEAS and multiplier is not None:
                active.append({"id": name, "slack": slack, "multiplier": multiplier})
    record = {
        "assessment_id": spec.assessment_id,
        "assessment_sha256": spec.assessment_sha256,
        "regime_sha256": program.regime.sha256,
        "regime_entries": dict(program.regime.entries),
        "outputs": outputs,
        "admissibility": admissibility,
        "regime_bounds_active": active,
    }
    if active:
        record["regime_note"] = REGIME_NOTE
    return record


#: E01 review N5: the words a record with active regime rows carries.
REGIME_NOTE: Final = (
    "KKT_POINT_VERIFIED holds for the held regime: the candidate is a KKT point of the problem "
    "with every regime choice held. The admissibility rows under regime_bounds_active are at "
    "their boundary, where a choice (parallel units, a correlation piece) changes and the cost "
    "may jump; a point beyond it is not covered by the verification."
)


def model_record(flowsheet: NlpHost | Syn001Flowsheet) -> dict[str, Any]:
    """The base problem's identity, or `None` fields where the flowsheet does not compile."""
    return as_host(flowsheet).model_record()


def unsupported_report(
    formulation: NlpFormulation, flowsheet: NlpHost | Syn001Flowsheet, readiness: Readiness
) -> OptimizationReport:
    """`UNSUPPORTED`: refused before any solve, with every reason; no candidate, no claim."""
    host = as_host(flowsheet)
    return OptimizationReport(
        formulation=formulation_record(
            formulation,
            readiness.declared_regimes,
            assessment_record(formulation, start_closure(formulation, host, readiness)),
        ),
        model=host.model_record(),
        solver=solver_record(readiness.solver),
        hessian_policy=dict(HESSIAN_POLICY),
        starts=(),
        candidate=None,
        distinct_local_solutions=0,
        status="UNSUPPORTED",
        reasons=readiness.reasons,
        claims={
            "global_optimality": False,
            "local_stationarity": False,
            "second_order": "not_assessed",
        },
        limits=report_limits(),
    )


def optimize(
    formulation: NlpFormulation,
    flowsheet: Syn001Flowsheet,
    *,
    solver_probe: SolverProbe = audited_solver,
) -> OptimizationReport:
    """Spec §8.7: readiness first; `UNSUPPORTED` with its reasons unless ready.

    When ready, the gray-box adapter (WO-8, `ADAPTER_MODULE`) solves and assembles the report.
    It is imported only here and only then, so the default install never loads it; if it cannot
    be imported after all, the result is still a typed `UNSUPPORTED`, never an `ImportError`. Any
    `Exception` raised while importing it counts (a cyipopt import can fail otherwise
    than with `ImportError`; M03 review F8.1): §8.7's `optimize()` never raises for it.

    The signature is M03's; the SYN-001 NLP host (OPT §4.1) is built here, once, so readiness and
    every start share it (and its twin)."""
    host = as_host(flowsheet)
    readiness = optimization_readiness(formulation, host, solver_probe=solver_probe)
    if readiness.status != "READY_FOR_OPTIMIZATION":
        return unsupported_report(formulation, host, readiness)
    try:
        adapter = importlib.import_module(ADAPTER_MODULE)
    except Exception as error:  # noqa: BLE001 -- §8.7: a typed report, never an exception
        missing = Readiness(
            status="unsupported",
            reasons=(
                ReadinessReason(
                    "NLP_SOLVER_UNAVAILABLE",
                    f"the gray-box adapter could not be imported: {error} — see "
                    f"{AUDIT_DOCUMENT} ({AUDIT_GATE}: {AUDIT_VERDICT})",
                    AUDIT_DOCUMENT,
                ),
            ),
            solver=readiness.solver,
            starts=readiness.starts,
        )
        return unsupported_report(formulation, host, missing)
    report: OptimizationReport = adapter.optimize(formulation, host, readiness)
    return report
