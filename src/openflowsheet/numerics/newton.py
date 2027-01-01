"""Damped Newton with a bound-aware line search. K03 specification §5.

Written for a generic square problem `F(x) = 0` so that it can be exercised on problems with no
thermodynamics in them at all — `NUM-02`'s affine recycle, a bound that blocks, an evaluator with
a domain, a residual with no root. The SYN-001 tear is one instance of it and arrives later; a
solver first tested on the problem it was written for has been tested against itself.

Four things here are not the textbook and each is a rule from the blueprint or the specification:

- **Convergence is tested on the *unscaled* residual, row by row, against the registered
  tolerance, and before any Jacobian is evaluated.** Blueprint §7.3: "an already valid root need
  not take a small additional step to qualify", and verification tolerances stay independent of
  numerical scaling. A root passed in converges at iteration 0 with no factorization.
- **A small step is never evidence of convergence** (§5.7). Stagnation is a ratio of merits over
  a window, which separates the two cases blueprint §7.3 names: a small step with a small
  residual has already converged above; a small step with a large residual has `q ≈ 1`.
- **A trial that cannot be evaluated is shortened, not clipped and not retried** (§5.5). A typed
  non-`ok` status is a *result* — it is recorded with its unit and message and the step halves,
  which is blueprint §7.7's authorized action for an invalid trial.
- **A component that reaches its bound lands on it exactly** (§5.3), at `+0.0` rather than at
  `-4e-16`. ADR 0001 D3.1 makes exact zero the difference between a dormant stream and a flowing
  one, so a bound landing that misses by an ulp changes what the state *means*.
- **Structural zeros are released before `BOUND_BLOCKED` is declared** (§5.3 as amended, R-064):
  where the exact Newton step on a set of components sitting on their bounds is provably zero,
  the factorization's roundoff there is discarded rather than read as an outward direction —
  and, since R-782, at every step where it is nonzero, so that roundoff pointing inward cannot
  lift the set off its bound either (S10-C absent-component note §4.1).
- **A component whose exact Newton target is its zero bound lands there** (§5.3 (c), R-1085):
  at a full step that crosses no bound, a decreasing amount fixed at `+0.0` by one row alone
  (a `±1` entry, every other column of the row on `+0.0` and not moving, and `F_r = J_rk x_k`
  bitwise) takes the step `-x_k`, so the factorization's rounding cannot leave it a residue the
  convergence test accepts as a flowing stream. Steps that cross a bound or reach it exactly are
  untouched by (c). At a shortened step (`0 < α_max < 1`) on which only such components cross,
  every such component lands at `α_max`, crossing or not (§5.3 (d), R-1086): the exact step is
  the full one, and the split between landed members and residues is the factorization's
  rounding.
- **A component pinned by a closed singleton row does not move** (§5.3 (e), W3 rulings §22): where
  a row has one nonzero Jacobian entry `J_rk` and `F_r == 0.0` bitwise, the exact step on `k` is
  zero, so its factorization rounding is discarded before `α_max` is computed; an evaluator that
  accepts only the pinned value (the βP edge) is never asked for another. Restricted to the
  problem's `exact_columns` (S4-a′, §22.5): the generic rule moved pinned trajectories.

A rule that is off unless the problem gives `hold_blocked` (§5.3 (f) and (g), X28F): where the step
is blocked, its blockers are held at their bound and the other components take their Newton step,
judged by the same line search; a state that passes the rows after such a step closes the attempt
only when the next Newton step is small, since a loop can multiply what a held row leaves open.

One more is optional and off unless the caller supplies it (ADR 0018, `eo_core =
"newton_refined"`): a `CONVERGED` exit at `k ≥ 1` whose chord correction — one back-solve against
the attempt's last factorization — exceeds the kind tolerance on some column takes **one** more
iteration, kept only if it achieved the tolerance. It never changes the attempt's outcome (D4). Its
calls are metered like any iteration's, so under a property budget the solve can end
`BUDGET_EXHAUSTED(property_calls)` where `newton` would converge (ADR 0018 D4′, T06 A96).
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal, NamedTuple, Protocol

import numpy as np
import numpy.typing as npt
import scipy.sparse as sp
from scipy.sparse.csgraph import maximum_bipartite_matching

from openflowsheet.canonical import normalize_zero, state_sha256
from openflowsheet.numerics.linear import (
    KeptFactorization,
    LinearSolveFailedError,
    LinearSolveRecord,
    solve_linear,
    solve_linear_kept,
)
from openflowsheet.numerics.scaling import Scaling
from openflowsheet.numerics.solve_record import (
    AttemptSignature,
    Counters,
    LinearRecord,
    RejectionReason,
    SolveOutcome,
    SolvePolicy,
    Trace,
)

EvaluationStatus = Literal[
    "ok", "invalid_trial_state", "out_of_domain", "unsupported", "not_converged", "error"
]


@dataclass(frozen=True)
class Evaluation:
    """What a residual evaluator returns: an answer, or a typed reason there is none.

    `signature` lets the caller detect blueprint [A01]'s phase-update condition without the core
    knowing anything about phases: the core compares it with the attempt's and rejects a trial
    that differs, which is §5.4(ii).
    """

    status: EvaluationStatus
    values: tuple[float, ...] | None = None
    signature: AttemptSignature | None = None
    message: str = ""

    def __post_init__(self) -> None:
        if self.status == "ok" and self.values is None:
            raise ValueError("an ok evaluation must carry values")
        if self.status != "ok" and self.values is not None:
            raise ValueError(f"a {self.status!r} evaluation must not carry values")


def another_signature(
    frozen: AttemptSignature,
    reported: AttemptSignature | None,
    *,
    compare_empty: bool = False,
) -> bool:
    """§5.4(ii): a trial whose evaluation reports a signature other than the attempt's frozen one
    is phase-rejected; an evaluation that reports none (`None`) never is.

    An empty frozen signature is compared only when the caller says so (`compare_empty`): T05b
    spec §7.8 (iii), ruled 2026-09-25 (Q-S4 (6)) — every trial of a v2 attempt in a region with a
    dormancy-form outlet is screened, and such an attempt opens with `()` when no item is active,
    so a trial that makes a trigger exactly dormant reports the item. Elsewhere `()` is what a
    caller that freezes no signature passes (K03's tear problem, driven directly, reports the
    flash's), and it is not compared, as before."""
    if not frozen and not compare_empty:
        return False
    return reported is not None and reported != frozen


class JacobianUnavailableError(RuntimeError):
    """The derivative could not be evaluated at an iterate whose residual was (T04 review M1).

    A failed Jacobian is not a zero matrix: factoring one turned an evaluation defect into a
    globalization failure, a false `CONVERGED` at a PTC polish, or a SuperLU crash. A problem's
    `jacobian` raises this instead, and a core ends the attempt `EVALUATION_ERROR` (K03 §5.5) —
    never a rejection, never a step. `status` is the evaluator's own."""

    def __init__(self, status: str, message: str = "") -> None:
        super().__init__(f"{status}: {message}" if message else status)
        self.status = status


class IterationObserver(Protocol):
    """What the core tells a controller about rejected trials, and what it asks back.

    The core stays generic: it knows a trial was rejected and for which registered reason, and
    it asks after each iteration whether to close. *Which* rejections matter, and what to do
    about them, is the controller's policy — §9's, not §5's. Without this the controller would
    have to infer iteration numbers and step lengths from outside, which is guessing.
    """

    def rejected(
        self,
        iteration: int,
        alpha: float,
        x: npt.NDArray[np.float64],
        reason: RejectionReason,
        signature: AttemptSignature | None,
    ) -> None: ...

    def should_close(self, iteration: int) -> SolveOutcome | None: ...


def _notify_landing(
    observer: IterationObserver | None,
    iteration: int,
    landing: tuple[int, ...],
    x: npt.NDArray[np.float64],
) -> None:
    """T02 §6.3.3's hook: after a full step lands components exactly on their bounds, say which.

    Optional and additive. An observer that defines `landed(iteration, indices, x)` hears about
    it; K03's phase-wall observer does not define it and nothing changes for the tear path. The
    EO region needs it because on the lifted form a phase *leaves* when its total lands on zero,
    and that is a fact about the accepted iterate that no rejection ever reports.
    """
    hook = getattr(observer, "landed", None)
    if hook is not None and landing:
        hook(iteration, landing, x)


ResidualEvaluator = Callable[[npt.NDArray[np.float64]], Evaluation]
#: Returns the unscaled Jacobian of `F` at `x`, in any form `scipy.sparse` accepts.
JacobianEvaluator = Callable[[npt.NDArray[np.float64]], sp.spmatrix | npt.NDArray[np.float64]]
#: A problem's trial map (W3 rulings §15.4): `(x, d, α, trial, landed)` -> the trial point that
#: is evaluated, where `trial` is `_trial_point`'s `x + α d` (landed) and `landed` the indices it
#: put on their bounds (empty after a halving). It returns a new array and leaves `landed` alone.
TrialMap = Callable[
    [
        npt.NDArray[np.float64],
        npt.NDArray[np.float64],
        float,
        npt.NDArray[np.float64],
        tuple[int, ...],
    ],
    npt.NDArray[np.float64],
]


@dataclass(frozen=True)
class NewtonResult:
    """Where the attempt got to, and why it stopped."""

    outcome: SolveOutcome
    x: npt.NDArray[np.float64]
    residual: tuple[float, ...]
    residual_inf: float
    merit: float
    iterations: int
    counters: Counters
    converged: bool = False
    budget: str | None = None
    linear_reason: str | None = None
    message: str = ""
    accepted_any: bool = False
    #: T02 §4.4: the accepted iterate of least scaled residual norm, where a core tracks one
    #: (the Anderson recycle does; K03's Newton does not, and leaves it `None`).
    best_x: npt.NDArray[np.float64] | None = None
    #: On `BOUND_BLOCKED`: the variables on their bound that the direction points out of.
    blocked_by: tuple[str, ...] = ()
    #: On `BOUND_BLOCKED` (W3 rulings §8, R1-4): the blocked Newton direction, unscaled, as the
    #: bound-aware step returned it; `None` on every other outcome. Out of every render, hash
    #: and serialization.
    blocked_direction: npt.NDArray[np.float64] | None = field(
        default=None, repr=False, compare=False
    )


@dataclass(frozen=True)
class _Converged:
    """ADR 0018 D2: the row-converged iterate `x_k` a terminal refinement starts from, and what
    the attempt returns if the refinement is reverted or abandoned (D4)."""

    x: npt.NDArray[np.float64]
    values: tuple[float, ...]
    iteration: int
    accepted_any: bool
    #: The chord's `max_j ρ_j` at `x_k` and the column it was reached on.
    ratio: float
    column: str

    def message(self, result: str) -> str:
        """D5's closing message: `terminal_refinement(<result>): chord <ρ_max!r> at <column>`."""
        return f"terminal_refinement({result}): chord {self.ratio!r} at {self.column}"


@dataclass(frozen=True)
class Problem:
    """A square residual problem with bounds, ids and a tolerance per row."""

    variable_ids: tuple[str, ...]
    row_ids: tuple[str, ...]
    residual: ResidualEvaluator
    jacobian: JacobianEvaluator
    scaling: Scaling
    #: Absolute acceptance tolerance per row id, the `a_i + r_i s_i` of blueprint §8.1 already
    #: summed: the rule is registered per quantity kind and the sum is what a row is judged by.
    row_tolerance: Mapping[str, float]
    lower_bounds: Mapping[str, float] = field(default_factory=dict)
    #: What the derivative evaluation measured about itself, recorded on the `jacobian` event.
    #: The SYN-001 tear computes the inner-consistency residual eta on every Jacobian (§3.4)
    #: and used to discard it, which left `SolveEvent.inner_consistency` a field with no writer
    #: and assertion A24's trace clause unverifiable from a trace.
    jacobian_diagnostics: Callable[[], Mapping[str, Any] | None] | None = None
    #: Linear solves performed *inside* `jacobian`, returned so the core can record them.
    #: A reduced problem assembles its derivative with a solve of its own -- the SYN-001 tear's
    #: Schur complement is one 44 x 44 factorization per Jacobian -- and ADR 0004 D2/D3 require
    #: every solve on a K03 path to carry its record onto a `SolveEvent`. Without this hook the
    #: only recorded solve is the 3 x 3 reduced system, and the trace understates both the
    #: factorization count and the evidence by the larger of the two.
    jacobian_evidence: Callable[[], Sequence[LinearSolveRecord]] | None = None
    #: The trial point's map (W3 rulings §15.4, K03 §5.4 as amended): when set, every line-search
    #: trial is `trial_map`'s image of §5.3's landed `x + α d` -- same direction, `α_max`, landing,
    #: merit and Armijo test. A v2 compiled problem with a cycle supplies the enthalpy-flow path;
    #: `None` (every other problem) is K03 §5.4's trial unchanged. PTC and Anderson never read it.
    trial_map: TrialMap | None = None
    #: The columns K03 §5.3 (e) may pin (W3 rulings §22.5, S4-a′): only a component listed here
    #: has its step on a closed singleton row discarded. Empty (every problem but a v2 compiled
    #: one with a derived `vapor_fraction` specification) is the core without (e), bit for bit.
    exact_columns: frozenset[str] = frozenset()
    #: K03 §5.3 (f) and (g) (X28F): a blocked step goes on with its blockers held at their bound,
    #: and the state after it closes only where the next Newton step is within these tolerances, by
    #: variable id (a variable without one is not judged). `None` is the core without them, bit for
    #: bit; a v2 compiled problem gives it in its last start only.
    hold_blocked: Mapping[str, float] | None = None

    def tolerance_vector(self) -> npt.NDArray[np.float64]:
        return np.array([self.row_tolerance[name] for name in self.row_ids], dtype=np.float64)

    def lower_bound_vector(self) -> npt.NDArray[np.float64]:
        return np.array(
            [self.lower_bounds.get(name, -np.inf) for name in self.variable_ids],
            dtype=np.float64,
        )


def _opened(
    x: npt.NDArray[np.float64], opening: Sequence[float] | npt.NDArray[np.float64] | None
) -> npt.NDArray[np.float64]:
    """The opening state, normalised; the start's copy when there is no opening. Raises
    `ValueError` when `opening`'s shape differs from `x`'s."""
    if opening is None:
        return x.copy()
    opened = np.array([normalize_zero(float(value)) for value in opening], dtype=np.float64)
    if opened.shape != x.shape:
        raise ValueError(f"opening has {opened.size} components, the start {x.size}")
    return opened


def solve_newton(
    problem: Problem,
    x0: Sequence[float] | npt.NDArray[np.float64],
    policy: SolvePolicy,
    *,
    trace: Trace,
    signature: AttemptSignature = (),
    attempt: int = 0,
    counters: Counters | None = None,
    observer: IterationObserver | None = None,
    compare_empty: bool = False,
    opening: Sequence[float] | npt.NDArray[np.float64] | None = None,
    refinement: Mapping[str, float] | None = None,
) -> NewtonResult:
    """Run the damped Newton of §5 and record every decision on `trace`.

    `compare_empty` screens trials against an empty frozen `signature` too (`another_signature`;
    T05b spec §7.8 (iii)); only the region sets it, for a v2 attempt with a dormancy-form outlet.

    `opening` is the attempt's opening state, where a released component must already sit on its
    bound (§5.3 as amended; note of 2026-09-25, T05b Q-S13). A caller that runs one attempt
    through several calls — T04's homotopy corrector — passes the attempt's `x⁰`; by default the
    call's start is the opening.

    `refinement` enables ADR 0018's terminal refinement (D2–D4): the kind tolerance `τ_kind` of
    each free column that has one, by column id; a column it omits is never judged. `None` — every
    caller but an EO region under `eo_core = "newton_refined"` — is K03 §5's core unchanged."""
    x = np.array([normalize_zero(float(value)) for value in x0], dtype=np.float64)
    opened = _opened(x, opening)
    run = _NewtonRun(
        problem=problem,
        policy=policy,
        trace=trace,
        signature=signature,
        attempt=attempt,
        observer=observer,
        compare_empty=compare_empty,
        opened=opened,
        tolerance=problem.tolerance_vector(),
        lower=problem.lower_bound_vector(),
        x=x,
        running=counters or Counters(),
        merits=[],
        column_tolerance=(
            None
            if refinement is None
            else np.array([refinement.get(name, np.inf) for name in problem.variable_ids])
        ),
        hold_tolerance=(
            None
            if problem.hold_blocked is None
            else np.array([problem.hold_blocked.get(name, np.inf) for name in problem.variable_ids])
        ),
    )

    evaluation, run.running = run.evaluate(run.x)
    if evaluation.status != "ok" or evaluation.values is None:
        outcome: SolveOutcome = (
            "EVALUATION_ERROR" if evaluation.status == "error" else "LINE_SEARCH_FAILED"
        )
        return run.finish(
            outcome,
            tuple(np.full(len(problem.row_ids), np.nan)),
            message=f"the initial point could not be evaluated: {evaluation.status}: "
            f"{evaluation.message}",
            iterations=0,
            accepted_any=False,
        )
    run.values = evaluation.values
    run.accepted_any = False

    for iteration in range(policy.max_iterations_per_attempt + 1):
        array = np.asarray(run.values, dtype=np.float64)
        infinity = float(np.max(np.abs(array))) if array.size else 0.0
        merit = problem.scaling.merit(run.values, problem.row_ids)

        # §5.3 (g): the step from a state that passes §5.2 after a held step is formed first.
        bounded = run._judged_step(iteration, array, infinity, merit)
        if isinstance(bounded, NewtonResult):
            return bounded

        # §5.2: the convergence test, on the unscaled residual, before any Jacobian.
        if bounded is None or run._within_hold_tolerance(bounded):
            closed = run._closing_at_convergence(iteration, array)
            if closed is not None:
                return closed

        if iteration == policy.max_iterations_per_attempt:
            return run.finish(
                "BUDGET_EXHAUSTED",
                run.values,
                budget="newton_iterations",
                message=f"{iteration} accepted iterations without convergence",
                iterations=iteration,
                accepted_any=run.accepted_any,
            )

        # §5.7: stagnation, on accepted steps only, before spending another factorization.
        closed = run._stagnation(iteration)
        if closed is not None:
            return closed

        if bounded is None:
            bounded = run._bounded_step(iteration, infinity, merit)
            if isinstance(bounded, NewtonResult):
                return bounded
        if bounded.step.alpha_max == 0.0:
            return run._blocked(
                iteration,
                bounded,
                "a component sits on its lower bound and the Newton direction points out of "
                "the feasible set; no trial can be taken along it",
            )

        accepted = run._line_search(iteration, merit, bounded)
        if isinstance(accepted, NewtonResult):
            return accepted
        closed = run._closed_by_observer(iteration, accepted)
        if closed is not None:
            return closed

        if not accepted and bounded.held:
            return run._blocked(
                iteration,
                bounded,
                "a component sits on its lower bound and the Newton direction points out of the "
                "feasible set; no trial was accepted with it held there",
            )
        if not accepted:
            return run.finish(
                "LINE_SEARCH_FAILED",
                run.values,
                message=(
                    f"no trial accepted in {policy.step_halvings_max + 1} steps from "
                    f"alpha = {bounded.step.alpha_max}"
                ),
                iterations=iteration,
                accepted_any=run.accepted_any,
            )

    raise AssertionError("unreachable: the iteration budget is checked inside the loop")


@dataclass
class _NewtonRun:
    """One call of `solve_newton`: its fixed frame and the state carried between iterations.

    The state: the iterate `x`, its residual `values`, whether a step was accepted, the counters,
    and the merit ratios of the accepted steps (§5.7). ADR 0018: the column tolerances, the
    attempt's last factorization (`kept`), the iterate a refinement started from (`refining`), and
    the last chord solve's record (`chord_linear`; D5: it goes on the closing event). §5.3 (g): the
    hold tolerances by column (`None`: §5.3 (f) and (g) are off), whether a held step reached `x`
    (`after_held`), and whether (g) refused a state of this attempt (`refused`).
    """

    problem: Problem
    policy: SolvePolicy
    trace: Trace
    signature: AttemptSignature
    attempt: int
    observer: IterationObserver | None
    compare_empty: bool
    opened: npt.NDArray[np.float64]
    tolerance: npt.NDArray[np.float64]
    lower: npt.NDArray[np.float64]
    column_tolerance: npt.NDArray[np.float64] | None
    hold_tolerance: npt.NDArray[np.float64] | None
    x: npt.NDArray[np.float64]
    running: Counters
    merits: list[float]
    kept: KeptFactorization | None = None
    refining: _Converged | None = None
    chord_linear: LinearRecord | None = None
    after_held: bool = False
    refused: bool = False
    values: tuple[float, ...] = field(init=False)
    accepted_any: bool = field(init=False)

    def evaluate(self, vector: npt.NDArray[np.float64]) -> tuple[Evaluation, Counters]:
        """Count one residual call on `running`, then evaluate `vector`; returns both.

        The count comes first, so it stands when `problem.residual` raises.
        """
        self.running = self.running.plus(residual_calls=1)
        return self.problem.residual(vector), self.running

    def finish(
        self,
        outcome: SolveOutcome,
        values: tuple[float, ...],
        *,
        message: str = "",
        budget: str | None = None,
        linear_reason: str | None = None,
        iterations: int,
        accepted_any: bool,
        blocked_by: tuple[str, ...] = (),
        blocked_direction: npt.NDArray[np.float64] | None = None,
        linear: LinearRecord | None = None,
    ) -> NewtonResult:
        """Write `attempt_closed` on `trace` and return the attempt's result at `x`.

        Inside a refinement (ADR 0018 D4) it first restores `x` to the iterate the refinement
        started from and clears `refining`, and closes `CONVERGED` there instead.
        """
        if self.refining is not None:
            # ADR 0018 D4: whatever would have ended the attempt inside its refinement abandons
            # the refinement; the attempt returns `x_k`, `CONVERGED`, with its counters as spent.
            start, self.refining = self.refining, None
            self.x = start.x
            ended = f"{outcome}({budget})" if budget else outcome
            return self.finish(
                "CONVERGED",
                start.values,
                message=start.message(f"abandoned: {ended}"),
                iterations=start.iteration,
                accepted_any=start.accepted_any,
                linear=self.chord_linear,
            )
        array = np.asarray(values, dtype=np.float64)
        infinity = float(np.max(np.abs(array))) if array.size else 0.0
        merit = self.problem.scaling.merit(values, self.problem.row_ids)
        self.trace.record(
            kind="attempt_closed",
            attempt=self.attempt,
            iteration=iterations,
            signature=self.signature,
            state_sha256=self.digest(self.x),
            residual_inf_unscaled=infinity,
            merit=merit,
            counters=self.running,
            outcome=outcome,
            message=message,
            linear=linear,
        )
        return NewtonResult(
            outcome=outcome,
            x=self.x,
            residual=values,
            residual_inf=infinity,
            merit=merit,
            iterations=iterations,
            counters=self.running,
            converged=outcome == "CONVERGED",
            budget=budget,
            linear_reason=linear_reason,
            message=message,
            accepted_any=accepted_any,
            blocked_by=blocked_by,
            blocked_direction=blocked_direction,
        )

    def digest(self, vector: npt.NDArray[np.float64]) -> str:
        return state_sha256(vector, self.problem.variable_ids)

    def _judged_step(
        self, iteration: int, array: npt.NDArray[np.float64], infinity: float, merit: float
    ) -> _Bounded | NewtonResult | None:
        """§5.3 (g): `_bounded_step` at `x` when its residual `array` passes §5.2 and a held step
        reached it or an earlier state of the attempt was refused; else None, nothing computed."""
        if not (self.after_held or self.refused) or not np.all(np.abs(array) <= self.tolerance):
            return None
        return self._bounded_step(iteration, infinity, merit)

    def _within_hold_tolerance(self, bounded: _Bounded) -> bool:
        """§5.3 (g)'s verdict on the state `bounded` was formed at: whether its step, the blockers'
        entries 0, is within the hold tolerance of every variable. Sets `refused` when it is not."""
        assert self.hold_tolerance is not None
        within = bool(np.all(np.abs(bounded.step.direction) <= self.hold_tolerance))
        self.refused = self.refused or not within
        return within

    def _bounded_step(
        self, iteration: int, infinity: float, merit: float
    ) -> _Bounded | NewtonResult:
        """§5.3's step at `x`: the Jacobian, the factorization, (e), then `_bound_aware_step`, and
        where that is blocked and the problem has `hold_blocked`, the held step of (f). Its
        `alpha_max` is 0.0 where no trial can be taken. A Jacobian or a linear solve that fails
        closes the attempt."""
        matrices = self._jacobian(iteration, infinity, merit)
        if isinstance(matrices, NewtonResult):
            return matrices
        unscaled, scaled = matrices
        solved = self._linear_step(iteration, scaled, infinity, merit)
        if isinstance(solved, NewtonResult):
            return solved

        # §5.3 (e): a closed singleton row fixes its component's exact step at zero.
        newton_direction, step_scaled = _pinned_step(self.problem, solved, self.values, unscaled)
        direction, alpha_max, landing, released = self._bound_aware(newton_direction, unscaled)
        blocking, blockers = direction, landing
        held: tuple[int, ...] = ()
        if alpha_max == 0.0 and self.hold_tolerance is not None:
            held = _held(self.x, direction, self.lower)
        if held:
            direction = direction.copy()
            direction[list(held)] = 0.0
            direction, alpha_max, landing, released = self._bound_aware(direction, unscaled)
            if not np.any(direction):
                alpha_max = 0.0  # nothing moves with the blockers held: the attempt is blocked
        # §5.3 (c): a landing whose direction entry changed is an exact-target landing (a crossing
        # landing keeps its entry, and a released entry is not a landing).
        targeted = [index for index in landing if direction[index] != newton_direction[index]]
        if released or targeted or held:
            # The step taken is the exact Newton step on the released set and on the targeted
            # components, and zero on the held ones; so is its record.
            step_scaled = step_scaled.copy()
            step_scaled[[*released, *held]] = 0.0
            step_scaled[targeted] = self.problem.scaling.scale_state(
                direction[targeted], [self.problem.variable_ids[index] for index in targeted]
            )
        step = _Step(direction, step_scaled, alpha_max, landing)
        return _Bounded(step, held, blocking, blockers, unscaled)

    def _bound_aware(
        self, direction: npt.NDArray[np.float64], unscaled: sp.csc_matrix
    ) -> tuple[npt.NDArray[np.float64], float, tuple[int, ...], tuple[int, ...]]:
        """`_bound_aware_step` along `direction` from `x`, where the Jacobian is `unscaled`."""
        return _bound_aware_step(
            self.x,
            direction,
            self.lower,
            opening=self.opened,
            residual=self.values,
            jacobian=unscaled,
        )

    def _blocked(self, iteration: int, bounded: _Bounded, message: str) -> NewtonResult:
        """Closes `BOUND_BLOCKED` at `x`, where `bounded` was formed, with the blockers and the
        direction it had before any hold."""
        return self.finish(
            "BOUND_BLOCKED",
            self.values,
            blocked_by=tuple(self.problem.variable_ids[index] for index in bounded.blockers),
            blocked_direction=_blocked_direction(
                self.x, bounded.blocking, self.lower, self.opened, self.values, bounded.jacobian
            ),
            message=message,
            iterations=iteration,
            accepted_any=self.accepted_any,
        )

    def _closing_at_convergence(
        self, iteration: int, array: npt.NDArray[np.float64]
    ) -> NewtonResult | None:
        """§5.2's convergence test on the unscaled residual `array` of `values`; ADR 0018's exits.

        Returns the closing result, or None when the loop goes on: rows unconverged outside a
        refinement, or D3's one more iteration from `_refinement`. Converged at iteration 0, or
        without column tolerances or a kept factorization, it closes `CONVERGED`; converged
        otherwise, it returns `_refinement`'s answer. Unconverged inside a refinement (D4), it
        restores `x` to `x_k`, clears `refining` and closes `CONVERGED` there. Every close writes
        `attempt_closed` through `finish`.
        """
        if bool(np.all(np.abs(array) <= self.tolerance)):
            if self.column_tolerance is None or self.kept is None or iteration == 0:
                return self.finish(
                    "CONVERGED", self.values, iterations=iteration, accepted_any=self.accepted_any
                )
            return self._refinement(iteration, self.kept, self.column_tolerance)
        if self.refining is not None:
            # D4: the refined iterate does not pass every row; the attempt returns `x_k`.
            start, self.refining = self.refining, None
            self.x = start.x
            return self.finish(
                "CONVERGED",
                start.values,
                message=start.message("reverted: rows unconverged"),
                iterations=start.iteration,
                accepted_any=start.accepted_any,
                linear=self.chord_linear,
            )
        return None

    def _refinement(
        self, iteration: int, kept: KeptFactorization, column_tolerance: npt.NDArray[np.float64]
    ) -> NewtonResult | None:
        """ADR 0018 D2 to D4 at a converged iterate `x`, with the fields `kept` and
        `column_tolerance` (the caller has checked both are set).

        The chord correction with the last factorization (D2) sets `chord_linear` when the
        back-solve succeeds. Inside a refinement it judges the refined iterate (D4): it keeps it
        or restores `x` to `x_k`, clears `refining`, and closes `CONVERGED`. Outside one a failed
        back-solve closes `CONVERGED` ("abandoned: chord"); else it closes `CONVERGED` when the
        chord is within the kind tolerance or at the iteration budget, and otherwise opens the
        refinement (D3: sets `refining`) and returns None for one more iteration. Every close
        writes `attempt_closed` through `finish`.
        """
        # ADR 0018 D2: the chord correction at this iterate with the last factorization.
        try:
            ratio, column, self.chord_linear = _chord(
                self.problem, kept, self.values, column_tolerance
            )
        except LinearSolveFailedError as failure:
            # ADR 0004 D3's test failed on the back-solve: there is no estimate. Before a
            # refinement the iterate is returned as `newton` returns it, and after one the
            # attempt returns `x_k` (D4); either way the closing message says so.
            if self.refining is None:
                return self.finish(
                    "CONVERGED",
                    self.values,
                    message=f"terminal_refinement(abandoned: chord {failure.reason})",
                    iterations=iteration,
                    accepted_any=self.accepted_any,
                )
            start, self.refining = self.refining, None
            self.x = start.x
            return self.finish(
                "CONVERGED",
                start.values,
                message=start.message(f"reverted: chord {failure.reason}"),
                iterations=start.iteration,
                accepted_any=start.accepted_any,
                linear=self.chord_linear,
            )
        if self.refining is not None:
            # D4: the refined iterate is kept iff its own chord, with `x_k`'s factorization,
            # is within the kind tolerance on every column.
            start, self.refining = self.refining, None
            if ratio <= 1.0:
                return self.finish(
                    "CONVERGED",
                    self.values,
                    message=start.message(f"accepted: chord {ratio!r} at {column}"),
                    iterations=iteration,
                    accepted_any=self.accepted_any,
                    linear=self.chord_linear,
                )
            self.x = start.x
            return self.finish(
                "CONVERGED",
                start.values,
                message=start.message(f"reverted: chord {ratio!r} at {column}"),
                iterations=start.iteration,
                accepted_any=start.accepted_any,
                linear=self.chord_linear,
            )
        if not ratio > 1.0:
            return self.finish(
                "CONVERGED",
                self.values,
                iterations=iteration,
                accepted_any=self.accepted_any,
                linear=self.chord_linear,
            )
        converged = _Converged(
            self.x.copy(), self.values, iteration, self.accepted_any, ratio, column
        )
        if iteration == self.policy.max_iterations_per_attempt:
            # D2: never at the iteration budget; the estimate is disclosed all the same.
            return self.finish(
                "CONVERGED",
                self.values,
                message=converged.message("abandoned: BUDGET_EXHAUSTED(newton_iterations)"),
                iterations=iteration,
                accepted_any=self.accepted_any,
                linear=self.chord_linear,
            )
        # D3: one more iteration of this loop from `x_k`, unchanged.
        self.refining = converged
        return None

    def _stagnation(self, iteration: int) -> NewtonResult | None:
        """§5.7's stagnation test over `merits`, the merit ratios of the accepted steps: closes
        `STAGNATION` through `finish` (writing `attempt_closed`) when the last
        `stagnation_window` ratios all exceed `stagnation_ratio`. None when fewer ratios exist
        than the window, or when one of them does not exceed the ratio."""
        if len(self.merits) < self.policy.stagnation_window:
            return None
        window = self.merits[-self.policy.stagnation_window :]
        if all(ratio > self.policy.stagnation_ratio for ratio in window):
            return self.finish(
                "STAGNATION",
                self.values,
                message=(
                    f"{self.policy.stagnation_window} consecutive merit ratios above "
                    f"{self.policy.stagnation_ratio} with the residual unconverged; a small step "
                    "with a large residual is stagnation, not convergence"
                ),
                iterations=iteration,
                accepted_any=self.accepted_any,
            )
        return None

    def _jacobian(
        self, iteration: int, infinity: float, merit: float
    ) -> tuple[sp.csc_matrix, sp.csc_matrix] | NewtonResult:
        """The Jacobian at `x`, unscaled and scaled, with its evidence: counts the call in
        `running` before the evaluation, closes `EVALUATION_ERROR` through `finish` when the
        Jacobian is unavailable, and writes the `jacobian` event (with the inner consistency
        diagnostics when the problem has them) and one `linear_solve` event per inner
        factorization of `jacobian_evidence`, each counted in `running` before its record."""
        self.running = self.running.plus(jacobian_calls=1)
        try:
            unscaled = sp.csc_matrix(self.problem.jacobian(self.x))
        except JacobianUnavailableError as unavailable:
            return self.finish(
                "EVALUATION_ERROR",
                self.values,
                message=f"the Jacobian could not be evaluated: {unavailable}",
                iterations=iteration,
                accepted_any=self.accepted_any,
            )
        scaled = _scale_matrix(unscaled, self.problem)
        self.trace.record(
            kind="jacobian",
            attempt=self.attempt,
            iteration=iteration,
            signature=self.signature,
            state_sha256=self.digest(self.x),
            residual_inf_unscaled=infinity,
            merit=merit,
            counters=self.running,
            inner_consistency=(
                self.problem.jacobian_diagnostics() if self.problem.jacobian_diagnostics else None
            ),
        )
        for inner in self.problem.jacobian_evidence() if self.problem.jacobian_evidence else ():
            self.running = self.running.plus(factorizations=1)
            self.trace.record(
                kind="linear_solve",
                attempt=self.attempt,
                iteration=iteration,
                signature=self.signature,
                state_sha256=self.digest(self.x),
                residual_inf_unscaled=infinity,
                merit=merit,
                counters=self.running,
                linear=LinearRecord(
                    residual_normalized=inner.residual_normalized,
                    u_diag_min_abs=inner.min_abs_u_diagonal,
                    u_diag_max_abs=inner.max_abs_u_diagonal,
                    nnz_l=inner.nnz_l,
                    nnz_u=inner.nnz_u,
                ),
                message=f"assembling the derivative: {inner.dimension}x{inner.dimension}",
            )
        return unscaled, scaled

    def _linear_step(
        self, iteration: int, scaled: sp.csc_matrix, infinity: float, merit: float
    ) -> npt.NDArray[np.float64] | NewtonResult:
        """The scaled Newton step: solves `scaled` against the scaled residual of `values`, the
        factorization counted in `running` before the solve, keeping the factorization in `kept`
        when the call has column tolerances (ADR 0018). A failed solve writes its
        `linear_solve` event and closes `LINEAR_SOLVE_FAILED` through `finish`; a solved one
        writes the `linear_solve` event with the solve's record and returns the step."""
        scaled_residual = self.problem.scaling.scale_residual(self.values, self.problem.row_ids)
        self.running = self.running.plus(factorizations=1)
        try:
            if self.column_tolerance is None:
                step_scaled, record = solve_linear(scaled, -scaled_residual)
            else:
                step_scaled, record, self.kept = solve_linear_kept(scaled, -scaled_residual)
        except LinearSolveFailedError as failure:
            self.trace.record(
                kind="linear_solve",
                attempt=self.attempt,
                iteration=iteration,
                signature=self.signature,
                state_sha256=self.digest(self.x),
                residual_inf_unscaled=infinity,
                merit=merit,
                counters=self.running,
                outcome="LINEAR_SOLVE_FAILED",
                message=str(failure),
            )
            return self.finish(
                "LINEAR_SOLVE_FAILED",
                self.values,
                linear_reason=failure.reason,
                message=str(failure),
                iterations=iteration,
                accepted_any=self.accepted_any,
            )
        self.trace.record(
            kind="linear_solve",
            attempt=self.attempt,
            iteration=iteration,
            signature=self.signature,
            state_sha256=self.digest(self.x),
            residual_inf_unscaled=infinity,
            merit=merit,
            counters=self.running,
            linear=LinearRecord(
                residual_normalized=record.residual_normalized,
                u_diag_min_abs=record.min_abs_u_diagonal,
                u_diag_max_abs=record.max_abs_u_diagonal,
                nnz_l=record.nnz_l,
                nnz_u=record.nnz_u,
            ),
        )
        return step_scaled

    def _line_search(self, iteration: int, merit: float, bounded: _Bounded) -> bool | NewtonResult:
        """K03 §5.4's halving search along `bounded.step` from `x`, whose residual has the merit
        `merit`: evaluates each trial (`_trial_point`, landing on the bounds only at the full step,
        then the problem's `trial_map` when it has one, told the landed indices); an `error` trial
        writes its rejected `trial` event and closes as `EVALUATION_ERROR` through `finish`; a
        trial `_rejection` refuses goes to `_reject`; the first other is `_accept`ed, and the
        observer hears of a landing at the full step. True when a trial was accepted, False when
        `step_halvings_max` halvings found none."""
        step = bounded.step
        for halving in range(self.policy.step_halvings_max + 1):
            alpha = step.alpha_max / (2.0**halving)
            landed = step.landing if halving == 0 else ()
            point = _trial_point(self.x, step.direction, alpha, self.lower, landed)
            if self.problem.trial_map is not None:  # W3 rulings §15.4
                point = self.problem.trial_map(self.x, step.direction, alpha, point, landed)
            trial_evaluation, self.running = self.evaluate(point)
            step_inf = float(np.max(np.abs(step.step_scaled))) * alpha
            if trial_evaluation.status == "error":
                self.trace.record(
                    kind="trial",
                    attempt=self.attempt,
                    iteration=iteration,
                    signature=self.signature,
                    state_sha256=self.digest(point),
                    residual_inf_unscaled=float("nan"),
                    merit=float("nan"),
                    counters=self.running,
                    alpha=alpha,
                    step_inf_scaled=step_inf,
                    trial_status="rejected",
                    message=trial_evaluation.message,
                )
                return self.finish(
                    "EVALUATION_ERROR",
                    self.values,
                    message=trial_evaluation.message,
                    iterations=iteration,
                    accepted_any=self.accepted_any,
                )
            trial = _Trial(alpha, point, trial_evaluation, step_inf)
            reason, trial_values = self._rejection(trial_evaluation, alpha, merit)
            if reason is not None:
                self._reject(iteration, trial, reason, trial_values)
                continue
            assert trial_values is not None
            self._accept(iteration, trial, trial_values, merit, bounded.held)
            if halving == 0:
                _notify_landing(self.observer, iteration, step.landing, self.x)
            return True
        return False

    def _rejection(
        self, evaluation: Evaluation, alpha: float, merit: float
    ) -> tuple[RejectionReason | None, tuple[float, ...] | None]:
        """A non-error trial's verdict and its residual values; pure. `invalid_trial` without
        values when the evaluation is not ok or has none; `phase_update_required` without values
        when it reports another signature (`another_signature`, with `compare_empty`); else its
        values, refused as `armijo` when their merit is above `(1 − 2 c α)` times `merit`, and
        accepted (reason None) otherwise."""
        if evaluation.status != "ok" or evaluation.values is None:
            return "invalid_trial", None
        if another_signature(
            self.signature, evaluation.signature, compare_empty=self.compare_empty
        ):
            return "phase_update_required", None
        trial_values = evaluation.values
        trial_merit = self.problem.scaling.merit(trial_values, self.problem.row_ids)
        if trial_merit > (1.0 - 2.0 * self.policy.armijo_c * alpha) * merit:
            return "armijo", trial_values
        return None, trial_values

    def _reject(
        self,
        iteration: int,
        trial: _Trial,
        reason: RejectionReason,
        trial_values: tuple[float, ...] | None,
    ) -> None:
        """Writes the rejected `trial` event (its norm and merit from `trial_values`, nan without
        them) and tells the observer."""
        self.trace.record(
            kind="trial",
            attempt=self.attempt,
            iteration=iteration,
            signature=trial.evaluation.signature or self.signature,
            state_sha256=self.digest(trial.point),
            residual_inf_unscaled=(
                float(np.max(np.abs(trial_values))) if trial_values else float("nan")
            ),
            merit=(
                self.problem.scaling.merit(trial_values, self.problem.row_ids)
                if trial_values
                else float("nan")
            ),
            counters=self.running,
            alpha=trial.alpha,
            step_inf_scaled=trial.step_inf,
            trial_status="rejected",
            rejection_reason=reason,
            message=trial.evaluation.message,
        )
        if self.observer is not None:
            self.observer.rejected(
                iteration, trial.alpha, trial.point, reason, trial.evaluation.signature
            )

    def _accept(
        self,
        iteration: int,
        trial: _Trial,
        trial_values: tuple[float, ...],
        merit: float,
        held: tuple[int, ...],
    ) -> None:
        """Moves `x` and `values` to the accepted trial: appends its merit ratio against `merit`
        (0.0 when `merit` is 0) to `merits`, sets `accepted_any` and `after_held`, and writes the
        `step_accepted` event, which names the components the step `held` (§5.3 (f))."""
        next_merit = self.problem.scaling.merit(trial_values, self.problem.row_ids)
        self.merits.append(next_merit / merit if merit > 0.0 else 0.0)
        self.x = trial.point
        self.values = trial_values
        self.accepted_any = True
        self.after_held = bool(held)
        names = ", ".join(self.problem.variable_ids[index] for index in held)
        self.trace.record(
            kind="step_accepted",
            attempt=self.attempt,
            iteration=iteration,
            signature=self.signature,
            state_sha256=self.digest(self.x),
            residual_inf_unscaled=float(np.max(np.abs(np.asarray(self.values)))),
            merit=next_merit,
            counters=self.running,
            alpha=trial.alpha,
            step_inf_scaled=trial.step_inf,
            trial_status="accepted",
            message=f"held({names})" if held else "",
        )

    def _closed_by_observer(self, iteration: int, accepted: bool) -> NewtonResult | None:
        """The observer's close after the line search at `iteration` (§9.3), through `finish`,
        counting the accepted step when there was one. None without an observer or a request."""
        if self.observer is not None:
            requested = self.observer.should_close(iteration)
            if requested is not None:
                return self.finish(
                    requested,
                    self.values,
                    message=(
                        "the attempt controller closed the attempt: a persistent phase wall, "
                        "not an overshoot (§9.3)"
                    ),
                    iterations=iteration + (1 if accepted else 0),
                    accepted_any=self.accepted_any,
                )
        return None


class _Step(NamedTuple):
    """One iteration's (PTC: one trial's) bound-aware step (K03 §5.3): the unscaled direction,
    the scaled step, the length `alpha_max` (above zero when it is taken) and the indices of the
    bounds it lands on."""

    direction: npt.NDArray[np.float64]
    step_scaled: npt.NDArray[np.float64]
    alpha_max: float
    landing: tuple[int, ...]


class _Bounded(NamedTuple):
    """`_NewtonRun._bounded_step`'s answer: the step, the indices of the blockers it holds at their
    bound (§5.3 (f)), and what a blocked attempt records of the same iterate: the direction before
    any hold, its landing set (the blockers when it is blocked) and the unscaled Jacobian."""

    step: _Step
    held: tuple[int, ...]
    blocking: npt.NDArray[np.float64]
    blockers: tuple[int, ...]
    jacobian: sp.csc_matrix


class _Trial(NamedTuple):
    """One trial of `_NewtonRun._line_search`: its step length, point, evaluation and the
    infinity norm of the scaled step it takes."""

    alpha: float
    point: npt.NDArray[np.float64]
    evaluation: Evaluation
    step_inf: float


def _chord(
    problem: Problem,
    kept: KeptFactorization,
    values: tuple[float, ...],
    column_tolerance: npt.NDArray[np.float64],
) -> tuple[float, str, LinearRecord]:
    """ADR 0018 D2: `c = −S_x Ĵ⁻¹ F̂(x)` with a kept factorization — no Jacobian, no factorization,
    no residual evaluation — and `max_j |c_j| / τ_kind(j)` with the column it is reached on (the
    first such column, in `variable_ids` order). The back-solve carries its ADR 0004 record."""
    scaled_residual = problem.scaling.scale_residual(values, problem.row_ids)
    step_scaled, record = kept.solve(-scaled_residual)
    correction = problem.scaling.unscale_state(step_scaled, problem.variable_ids)
    ratios = np.abs(np.asarray(correction, dtype=np.float64)) / column_tolerance
    linear = LinearRecord(
        residual_normalized=record.residual_normalized,
        u_diag_min_abs=record.min_abs_u_diagonal,
        u_diag_max_abs=record.max_abs_u_diagonal,
        nnz_l=record.nnz_l,
        nnz_u=record.nnz_u,
    )
    if not ratios.size:
        return 0.0, "", linear
    worst = int(np.argmax(ratios))
    return float(ratios[worst]), problem.variable_ids[worst], linear


def _scale_matrix(matrix: sp.csc_matrix, problem: Problem) -> sp.csc_matrix:
    """`Ĵ = S_F⁻¹ J S_x`, by id."""
    rows = problem.scaling.row_vector(problem.row_ids)
    columns = problem.scaling.column_vector(problem.variable_ids)
    coordinate = matrix.tocoo()
    scaled = coordinate.data * columns[coordinate.col] / rows[coordinate.row]
    return sp.csc_matrix(
        sp.coo_matrix((scaled, (coordinate.row, coordinate.col)), shape=matrix.shape)
    )


def _bound_aware_alpha(
    x: npt.NDArray[np.float64],
    direction: npt.NDArray[np.float64],
    lower: npt.NDArray[np.float64],
) -> tuple[float, tuple[int, ...]]:
    """§5.3's `α_max`, and which components land exactly on a bound there — or, when `α_max` is
    zero, which components block: those on their bound with the direction pointing out (T02
    review S6, so that a caller attributes the block instead of guessing)."""
    alpha = 1.0
    crossing = (direction < 0.0) & np.isfinite(lower) & ((x + direction) < lower)
    if np.any(crossing):
        ratios = (lower[crossing] - x[crossing]) / direction[crossing]
        alpha = float(min(1.0, float(np.min(ratios))))
    if alpha <= 0.0:
        return 0.0, tuple(int(index) for index in np.flatnonzero(crossing & (x <= lower)))
    landing = tuple(
        int(index)
        for index in np.flatnonzero(crossing)
        if np.isclose((lower[index] - x[index]) / direction[index], alpha, rtol=0.0, atol=0.0)
        or (lower[index] - x[index]) / direction[index] == alpha
    )
    return alpha, landing


def _pinned_step(
    problem: Problem,
    step_scaled: npt.NDArray[np.float64],
    residual: Sequence[float],
    jacobian: sp.csc_matrix,
) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]]:
    """The Newton direction, unscaled, and the scaled step it is recorded by, with §5.3 (e)
    applied: each component `_pinned_components` names that is in `problem.exact_columns` (S4-a′)
    takes `+0.0` in both (on copies), so the factorization's rounding there is discarded in the
    direction and in its record. Without exact columns the helper is not called."""
    direction = problem.scaling.unscale_state(step_scaled, problem.variable_ids)
    if not problem.exact_columns:
        return direction, step_scaled
    pinned = [
        k
        for k in _pinned_components(direction, residual, jacobian)
        if problem.variable_ids[k] in problem.exact_columns
    ]
    if not pinned:
        return direction, step_scaled
    direction = direction.copy()
    direction[pinned] = 0.0
    step_scaled = step_scaled.copy()
    step_scaled[pinned] = 0.0
    return direction, step_scaled


def _pinned_components(
    direction: npt.NDArray[np.float64],
    residual: Sequence[float],
    jacobian: sp.csc_matrix,
) -> tuple[int, ...]:
    """§5.3 (e) (W3 rulings §22.2): the components whose exact Newton step a closed singleton row
    fixes at zero, ascending.

    A row `r` of the unscaled `J` (duplicate entries summed) with exactly one nonzero entry `J_rk`
    and `F_r(x) == 0.0` reads `J_rk d_k = 0` in `J d = −F`; the factorization just succeeded, so
    `J` is nonsingular and `d_k = 0` exactly, whatever the rest of `J`. A `k` is named only when
    its `d_k != 0.0`: the caller sets it to `+0.0`, discarding the factorization's rounding as
    R-064 does on `Z*`. Every comparison is exact; a stored `0.0` is not an entry."""
    rows = sp.csr_matrix(jacobian, copy=True)
    rows.sum_duplicates()
    nonzero = rows.data != 0.0
    row_of = np.repeat(np.arange(rows.shape[0]), np.diff(rows.indptr))
    count = np.bincount(row_of[nonzero], minlength=rows.shape[0])
    closed = (count == 1) & (np.asarray(residual, dtype=np.float64) == 0.0)
    columns = rows.indices[nonzero & closed[row_of]]
    return tuple(int(k) for k in np.unique(columns[direction[columns] != 0.0]))


def _bound_aware_step(
    x: npt.NDArray[np.float64],
    direction: npt.NDArray[np.float64],
    lower: npt.NDArray[np.float64],
    *,
    opening: npt.NDArray[np.float64],
    residual: Sequence[float],
    jacobian: sp.csc_matrix,
) -> tuple[npt.NDArray[np.float64], float, tuple[int, ...], tuple[int, ...]]:
    """§5.3 as amended (T05b ruling Q-S11 (b), R-064; R-782; X08-CID R2, R-1085): the direction
    taken, `α_max`, the components landing on a bound there (the blockers when `α_max = 0`), and
    the released set.

    `_release_step` gives the step with the release applied. When its `α_max` is exactly 1.0
    (the full step), `_target_landing` is applied to the direction it returns:
    each component it names takes the direction entry `-x_k` and joins the landing set. When
    `0 < α_max < 1` (§5.3 (d), D5 item 1, R-1086), the components `_crossing_tie` names join the
    landing set; the direction and `α_max` are unchanged. Every other step is returned as
    `_release_step` gives it."""
    direction, alpha_max, landing, released = _release_step(
        x, direction, lower, opening=opening, residual=residual, jacobian=jacobian
    )
    if 0.0 < alpha_max < 1.0:
        tied = _crossing_tie(x, direction, lower, residual, jacobian)
        if not tied:
            return direction, alpha_max, landing, released
        return direction, alpha_max, tuple(sorted(set(landing) | set(tied))), released
    if alpha_max != 1.0:
        return direction, alpha_max, landing, released
    targeted = _target_landing(x, direction, lower, residual, jacobian)
    if not targeted:
        return direction, alpha_max, landing, released
    taken = direction.copy()
    taken[list(targeted)] = -x[list(targeted)]
    return taken, alpha_max, tuple(sorted(set(landing) | set(targeted))), released


def _target_landing(
    x: npt.NDArray[np.float64],
    direction: npt.NDArray[np.float64],
    lower: npt.NDArray[np.float64],
    residual: Sequence[float],
    jacobian: sp.csc_matrix,
) -> tuple[int, ...]:
    """§5.3 (c) (X08-CID R2, R-1085): the components whose exact Newton target is `+0.0` and
    which the direction `d` (as taken, after the release) leaves short of it, as indices.

    A candidate `k` has `lower_k == 0.0`, `x_k > 0.0`, `d_k < 0.0` and `x_k + d_k > 0.0`. It is
    named when some row `r` with a nonzero `J_rk` has `J_rk` equal to `+1.0` or `-1.0`, every
    other nonzero `J_rj` at a column with `x_j == 0.0` and `d_j == 0.0`, and `F_r(x) == J_rk x_k`
    bitwise. Row `r` alone then fixes the exact Newton step on `k`, `J_rk d_k = -F_r = -J_rk x_k`,
    at `-x_k`, so only the factorization's rounding separates `d_k` from it. Every comparison is
    exact; there is no tolerance. The rows of `k` are read from the CSC form and each row's
    support from the CSR form, both with duplicate entries summed (the matrix `J` they mean)."""
    candidates = np.flatnonzero(
        (lower == 0.0) & (x > 0.0) & (direction < 0.0) & ((x + direction) > 0.0)
    )
    return _exact_targets(x, direction, lower, residual, jacobian, candidates)


def _crossing_tie(
    x: npt.NDArray[np.float64],
    direction: npt.NDArray[np.float64],
    lower: npt.NDArray[np.float64],
    residual: Sequence[float],
    jacobian: sp.csc_matrix,
) -> tuple[int, ...]:
    """§5.3 (d) (D5 item 1, R-1086), at a step with `0 < α_max < 1`: when every component that
    crosses its bound (`d_i < 0`, `x_i + d_i < lo_i`) is one whose exact Newton target is `+0.0`
    by §5.3 (c)'s row criterion, all such components `T` (`lower_k == 0.0`, `x_k > 0.0`,
    `d_k < 0.0`, either sign of `x_k + d_k`), as indices; otherwise `()`.

    Each member of `T` has the exact bound ratio 1, so a step on which only members of `T` cross
    is, exactly, the full step landing all of them; `α_max < 1` and the split of `T` into the
    members at the minimum ratio and the rest are the factorization's rounding. The crossing
    members are tested first; when one of them is outside `T`, the other candidates are not
    tested. Every comparison is exact; there is no tolerance."""
    crossing = np.flatnonzero((direction < 0.0) & np.isfinite(lower) & ((x + direction) < lower))
    if crossing.size == 0 or not bool(np.all((lower[crossing] == 0.0) & (x[crossing] > 0.0))):
        return ()
    if len(_exact_targets(x, direction, lower, residual, jacobian, crossing)) != crossing.size:
        return ()
    rest = (lower == 0.0) & (x > 0.0) & (direction < 0.0)
    rest[crossing] = False
    tied = _exact_targets(x, direction, lower, residual, jacobian, np.flatnonzero(rest))
    return tuple(sorted({int(index) for index in crossing} | set(tied)))


def _exact_targets(
    x: npt.NDArray[np.float64],
    direction: npt.NDArray[np.float64],
    lower: npt.NDArray[np.float64],
    residual: Sequence[float],
    jacobian: sp.csc_matrix,
    candidates: npt.NDArray[np.intp],
) -> tuple[int, ...]:
    """§5.3 (c)'s row criterion (R-1085) on `candidates`, in their order: those `k` for which some
    row `r` has `J_rk ∈ {+1.0, −1.0}`, every other nonzero `J_rj` at a column with `x_j == 0.0`
    and `d_j == 0.0`, and `F_r(x) == J_rk x_k` bitwise. `lower` is the bound the candidates were
    selected against (`lower_k == 0.0`); the test itself does not read it."""
    if candidates.size == 0:
        return ()
    rows = sp.csr_matrix(jacobian, copy=True)
    rows.sum_duplicates()
    columns = rows.tocsc()
    fixed = (x == 0.0) & (direction == 0.0)
    values = np.asarray(residual, dtype=np.float64)
    targeted: list[int] = []
    for k in candidates:
        for r in columns.indices[columns.indptr[k] : columns.indptr[k + 1]]:
            support = rows.indices[rows.indptr[r] : rows.indptr[r + 1]]
            data = rows.data[rows.indptr[r] : rows.indptr[r + 1]]
            at_k = support == k
            entry = float(data[at_k][0])
            if entry != 1.0 and entry != -1.0:
                continue
            others = support[~at_k & (data != 0.0)]
            if bool(np.all(fixed[others])) and float(values[r]) == entry * float(x[k]):
                targeted.append(int(k))
                break
    return tuple(targeted)


def _release_step(
    x: npt.NDArray[np.float64],
    direction: npt.NDArray[np.float64],
    lower: npt.NDArray[np.float64],
    *,
    opening: npt.NDArray[np.float64],
    residual: Sequence[float],
    jacobian: sp.csc_matrix,
) -> tuple[npt.NDArray[np.float64], float, tuple[int, ...], tuple[int, ...]]:
    """§5.3 as amended (T05b ruling Q-S11 (b), R-064; R-782): the direction taken, `α_max`, the
    components landing on a bound there (the blockers when `α_max = 0`), and the released set.

    When `α_max = 0`, the released set `Z*` (`_released`) has its direction set to zero exactly —
    the factorization's roundoff there is discarded — and `α_max` is recomputed. If a component
    outside `Z*` still blocks, nothing is released and the blockers are the original direction's,
    exactly as before the amendment.

    When `α_max > 0` (R-782, S10-C absent-component note §4.1): if a component on its bound at
    the opening and at `x` has a nonzero direction entry, `Z*` is computed, and if it meets the
    direction's support its entries are set to zero exactly — the exact Newton step there. `α_max`
    and the landing are unchanged by it (no component of `Z*` can be in their minimum without
    making `α_max = 0`; note §4.2) and are recomputed on the direction taken. Otherwise the
    direction is returned as it came, with nothing released; `_released` runs only when the mask
    is non-empty."""
    alpha_max, landing = _bound_aware_alpha(x, direction, lower)
    if alpha_max > 0.0:
        moving = np.isfinite(lower) & (x == lower) & (opening == lower) & (direction != 0.0)
        if not np.any(moving):
            return direction, alpha_max, landing, ()
        released = _released(x, opening, lower, residual, jacobian)
        if not any(direction[index] != 0.0 for index in released):
            return direction, alpha_max, landing, ()
        kept = direction.copy()
        kept[list(released)] = 0.0
        alpha_kept, landing_kept = _bound_aware_alpha(x, kept, lower)
        return kept, alpha_kept, landing_kept, released
    released = _released(x, opening, lower, residual, jacobian)
    if not released:
        return direction, alpha_max, landing, ()
    kept = direction.copy()
    kept[list(released)] = 0.0
    alpha_kept, landing_kept = _bound_aware_alpha(x, kept, lower)
    if alpha_kept == 0.0:
        return direction, alpha_max, landing, ()
    return kept, alpha_kept, landing_kept, released


def _held(
    x: npt.NDArray[np.float64],
    direction: npt.NDArray[np.float64],
    lower: npt.NDArray[np.float64],
) -> tuple[int, ...]:
    """§5.3 (f): the components on their bound whose entry of the blocked `direction` points out of
    it, as indices."""
    return tuple(int(index) for index in np.flatnonzero((x == lower) & (direction < 0.0)))


def _blocked_direction(
    x: npt.NDArray[np.float64],
    direction: npt.NDArray[np.float64],
    lower: npt.NDArray[np.float64],
    opening: npt.NDArray[np.float64],
    residual: Sequence[float],
    jacobian: sp.csc_matrix,
) -> npt.NDArray[np.float64]:
    """`NewtonResult.blocked_direction` (W3 rulings §8, R1-4; DECISION W3-R1-4-2): the blocked
    direction with its entries on the released set `Z*` (`_released`) set to zero exactly, the
    exact Newton step there, as every step taken has them. The blockers stay the direction's as
    `_bound_aware_step` returned it; only this record of the direction drops the roundoff."""
    released = _released(x, opening, lower, residual, jacobian)
    if not released:
        return direction
    exact = direction.copy()
    exact[list(released)] = 0.0
    return exact


def _released(
    x: npt.NDArray[np.float64],
    opening: npt.NDArray[np.float64],
    lower: npt.NDArray[np.float64],
    residual: Sequence[float],
    jacobian: sp.csc_matrix,
) -> tuple[int, ...]:
    """§5.3 as amended (T05b ruling Q-S11 (b), R-064): the largest released set `Z*`, as indices.

    `Z₀` are the components exactly on a finite lower bound at the attempt's `opening` and at `x`.
    A set `Z ⊆ Z₀` is released when the rows closed on it — `F_r(x) == 0.0` exactly and every
    nonzero `J_{r,c}(x)` in a column of `Z` — number exactly `|Z|`; with `J` nonsingular the exact
    step on `Z` is then zero. The union of released sets is released, so `Z*` is unique. Found by
    a maximum matching of the closed rows into `Z₀`: a column is outside `Z*` exactly when an
    unmatched column is reachable from it through its matched row's support (the Dulmage–Mendelsohn
    over-determined part). The count is re-checked on the answer; a set that fails it (a singular
    `J`, which the factorization has just excluded) releases nothing.

    The matching is SciPy's iterative Hopcroft–Karp and the reachable set a worklist (R-786,
    replacing R-064's recursive augmenting search): no recursion at any `|Z₀|`, and the identical
    result, since the reachable set is the columns some maximum matching leaves uncovered
    (Gallai–Edmonds), whichever maximum matching is found."""
    on_bound = np.isfinite(lower) & (x == lower) & (opening == lower)
    if not on_bound.any():
        return ()
    rows = sp.csr_matrix(jacobian)
    m = rows.shape[0]
    kept = rows.data != 0.0
    row_of = np.repeat(np.arange(m), np.diff(rows.indptr))
    n_kept = np.bincount(row_of[kept], minlength=m)
    n_in = np.bincount(row_of[kept & on_bound[rows.indices]], minlength=m)
    closed = (np.asarray(residual, dtype=np.float64) == 0.0) & (n_kept > 0) & (n_in == n_kept)
    if not closed.any():
        return ()
    z0 = np.flatnonzero(on_bound)
    local = np.full(on_bound.shape[0], -1, dtype=np.int64)
    local[z0] = np.arange(z0.size)
    crow = np.full(m, -1, dtype=np.int64)
    closed_rows = np.flatnonzero(closed)
    crow[closed_rows] = np.arange(closed_rows.size)
    entries = kept & closed[row_of]
    incidence = sp.csr_matrix(
        (
            np.ones(int(entries.sum())),
            (crow[row_of[entries]], local[rows.indices[entries]]),
        ),
        shape=(closed_rows.size, z0.size),
    )
    incidence.sum_duplicates()  # data 1.0: duplicates add, never cancel
    match = maximum_bipartite_matching(incidence, perm_type="column")  # row -> column, or -1
    row_of_col = np.full(z0.size, -1, dtype=np.int64)
    row_of_col[match[match >= 0]] = np.flatnonzero(match >= 0)
    outside = row_of_col < 0
    by_column = incidence.tocsc()
    worklist = deque(int(column) for column in np.flatnonzero(outside))
    while worklist:
        column = worklist.popleft()
        for row in by_column.indices[by_column.indptr[column] : by_column.indptr[column + 1]]:
            other = int(match[row])
            if other >= 0 and not outside[other]:
                outside[other] = True
                worklist.append(other)
    released = ~outside
    if not released.any():
        return ()
    entry_rows = np.repeat(np.arange(incidence.shape[0]), np.diff(incidence.indptr))
    touches_outside = np.bincount(
        entry_rows[outside[incidence.indices]], minlength=incidence.shape[0]
    )
    count = int(np.count_nonzero(touches_outside == 0))
    if count != int(released.sum()):
        return ()
    return tuple(int(index) for index in z0[released])


def _trial_point(
    x: npt.NDArray[np.float64],
    direction: npt.NDArray[np.float64],
    alpha: float,
    lower: npt.NDArray[np.float64],
    landing: tuple[int, ...],
) -> npt.NDArray[np.float64]:
    """`x + α d`, with §5.3's exact landing on a bound for the components that reach it."""
    trial = x + alpha * direction
    for index in landing:
        trial[index] = normalize_zero(float(lower[index]))
    return np.array([normalize_zero(float(value)) for value in trial], dtype=np.float64)
