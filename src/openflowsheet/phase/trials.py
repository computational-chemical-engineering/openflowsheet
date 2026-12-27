"""The registered trial sets `F5-trials-v2` (built in) and `F5-trials-v1` (ADR 0064 D2,
Amendment 5's 64-l; Q5.R1–R3): generators, local minimisation, end classes, retention.

Everything here works on the phase-model face (`methods.phase_model`, DECISION F4-WO5-1).

**tm*** (Q5.R1): `tm*(W) = 1 + Σ_i W_i (ln W_i + ln φ_i(W) − d_i − 1)`, d_i = ln x_i + ln φ_i(x) of
the reference phase, over the components with x_i > 0 only (the others stay zero). W is the
unnormalised trial amount; ln φ is degree 0 in it.

**Generators** of `F5-trials-v1`, in order (ties by this order): `wilson_vapour` (W = zK),
`wilson_liquid` (W = z/K), `near_pure[<component>]` for each z_i > 0 (that component 1, the
others 1e-10). Each runs on every fluid phase model the test names (VAPOR and LIQUID of a `split`
method, FLUID of a `single` one): more starts never lose a witness (DECISION F5-W1-3). K: a
method declaring Psat (`saturation_pressures(T)`) uses K = Psat/P; one declaring composition-free
K (`composition_free_k`) with both VAPOR and LIQUID models uses K = φ^L/φ^V from the face; else
the records' T_c, P_c, ω (`critical_constants`) give Wilson's K = (P_c/P) exp(5.373(1 + ω)(1 −
T_c/T)); with none of these the two Wilson generators are skipped and recorded (`WILSON_SKIPPED`).

**`F5-trials-v2`** (Amendment 5, 64-l; STAB1 §6) runs v1's jobs unchanged, then job 2
`ideal_vapour` for a `single` model whose face has R ≥ 2 roots (not for a method declaring
composition-free K): W = exp(d) on the support, v1's minimiser with ln φ taken at every evaluation
on the **largest present root**. The skip rule S: job 2 is not run once an earlier job has
retained a witness. Jobs are run once and reported under each id only when identical (the same
model, root policy and bitwise start W). The **reporting root** of a point is its least-Gibbs
present root from the same face evaluation (for an envelope job, the root it ran on); tm* is
reported and triviality tested on it. **Retention**: every evaluation W of every job is scored on
its reporting root and retained when it is non-trivial there and scores below −τ_tm; a job's
witness (`RetainedPoint`) is its terminal point if retained, else its least-scoring retained
point (ties by evaluation order). v1 retains terminal points only.

**End classes** (64-l, the first that applies): `refused` (an iterate had no present root; no
terminal point), `nonfinite` (tm*, gradient or composition not finite), `trivial` (Q5.R3, on the
reporting root, converged or not), `superseded` (job 2: converged, non-trivial, its held root not
least-Gibbs), `stationary` (converged, non-trivial, on its least-Gibbs root), `capped` (not
converged at `NEWTON_STEPS`). Every outcome carries its class under either set; only v2's claim
(`stability.tangent_plane`) reads it.

**Minimisation** in Michelsen's α = 2√W: up to `SS_STEPS` successive substitutions
ln W ← d − ln φ(W), then Newton on ∇_α tm* = √W ⊙ G, G = ln W + ln φ(W) − d, with the exact Hessian
H = I + √(W_i W_j) ∂ln φ_i/∂W_j + diag(G)/2 (shifted to positive definite where it is not), a
backtracking step on tm*, until max|∇_α tm*| ≤ 1e-12 or `NEWTON_STEPS`. Under FLUID, ln φ(W) is
taken on the minimum-Gibbs root at W (the least Σ W_i ln φ_i over the present roots; Q5.R3), or on
the largest present root for job 2.

**Drivers** (`docs/design/D08-scale.md` §5.2; `phase.lockstep`): a job is a generator that yields
the amounts it wants evaluated. On a face that declares `batch_exact`, through an exact store, the
jobs of one test advance together, one batched face call per round, job 2 among them
speculatively: its end is read only where R ≥ 2 and S let it run. On every other face each job
runs to its end in the order above. The results are the same bitwise.

**One component** (Q5.R4: "a one-component point whose method declares its phase roots
enumerable"; the face gives every real root, DECISION F5-W1-4): `enumerate_roots` takes W = x on
each present root of each model, tm* = ln φ_k(root) − d_k, with no search; trial id `root[<r>]`.

**Unanswered trials** (F5-WO2b design note 5.3; ADR 0064 D3, Q5.R5). A model with no present
root at a trial iterate (a delegating method refusing the composition) ends that trial
unanswered: tm = +inf, not converged, class `refused`, recorded
`trial_unanswered(<model>, <trial>, <T>, <P>)`, and excluded from witnesses and minima
(`stability.tangent_plane`). The method's refusal is its admissibility decision, never a witness.

**Triviality** (Q5.R3): an outcome is trivial when its normalised composition is within
τ_comp = 1e-6 (max norm) of an active phase of the same phase model and, under FLUID, its root's
|Δ ln v| ≤ τ_comp; it records which active phase it reached.
"""

from __future__ import annotations

import copy
import math
from collections.abc import Callable, Generator, Mapping, Sequence
from dataclasses import dataclass, replace
from functools import partial
from types import MappingProxyType
from typing import Any, Final

import numpy as np
from numpy.typing import NDArray

from openflowsheet.methods.phase_model import PhaseModelEvaluator, PhaseModelValues, held_root
from openflowsheet.methods.wilson_k import wilson_k
from openflowsheet.phase.exclusion import omits
from openflowsheet.phase.lockstep import Job, Steps, job_results
from openflowsheet.phase.types import FlashError

__all__ = [
    "DESCRIPTOR_PAYLOAD",
    "DESCRIPTOR_PAYLOAD_V1",
    "END_CLASSES",
    "GENERATORS",
    "IDEAL_VAPOUR",
    "NEAR_PURE_OTHERS",
    "TAU_COMP",
    "TAU_GRADIENT",
    "TAU_TM",
    "TRIAL_SETS",
    "TRIAL_SET_ID",
    "TRIAL_SET_TITLE",
    "TRIAL_SET_V1",
    "TRIAL_SET_V1_TITLE",
    "TRIAL_SET_V2",
    "UNANSWERED",
    "WILSON_SKIPPED",
    "ModelPoint",
    "RetainedPoint",
    "TrialOutcome",
    "TrialRun",
    "TrialUnansweredError",
    "unscreened",
    "enumerate_roots",
    "evaluate_point",
    "k_values",
    "run_trial_set",
    "run_trials",
    "tm_star",
]

type Array = NDArray[np.float64]

TRIAL_SET_V1: Final = "F5-trials-v1"
TRIAL_SET_V2: Final = "F5-trials-v2"
#: The built-in trial set (Amendment 5, 64-l); `F5-trials-v1` stays registered and selectable.
TRIAL_SET_ID: Final = TRIAL_SET_V2
TRIAL_SET_V1_TITLE: Final = (
    "Stability trial set F5-trials-v1 (Wilson vapour, Wilson liquid, near-pure)"
)
#: 64-l's title (108 characters) shortened to the descriptor schema's 80 (DECISION STAB1-WO1-1).
TRIAL_SET_TITLE: Final = (
    "Stability trial set F5-trials-v2 (v1's jobs, ideal vapour on the largest root)"
)
GENERATORS: Final = ("wilson_vapour", "wilson_liquid", "near_pure")
#: 64-l's job 2: W = exp(d) held on the largest present root.
IDEAL_VAPOUR: Final = "ideal_vapour"
#: 64-l's end classes, in their priority order.
END_CLASSES: Final = ("refused", "nonfinite", "trivial", "superseded", "stationary", "capped")
#: Q5.R2: a near-pure trial's other components.
NEAR_PURE_OTHERS: Final = 1e-10
#: D2: the minimisation's tolerance on max|∇_α tm*|.
TAU_GRADIENT: Final = 1e-12
#: Q4.R5 / Q5.R3: τ_comp in composition (and, under FLUID, in ln v).
TAU_COMP: Final = 1e-6
#: τ_tm (E-F5-3): a witness scores below −τ_tm; |tm*| at or below it flags `near_threshold`.
TAU_TM: Final = 1e-8
SS_STEPS: Final = 5
NEWTON_STEPS: Final = 60
#: D2's record of skipped Wilson generators (plain text: ADR 0064 catalogues no code for it,
#: DECISION F5-W1-9).
WILSON_SKIPPED: Final = "wilson generators skipped: no K source"
#: The record of a trial a model does not answer (module docstring, "Unanswered trials").
UNANSWERED: Final = "trial_unanswered"

#: `F5-trials-v1`'s descriptor payload (`scripts/registry_builtin.py` reads it; ADR 0064 D2).
DESCRIPTOR_PAYLOAD_V1: Final[dict[str, Any]] = {
    "generators": [
        {"id": "wilson_vapour", "start": "z*K"},
        {"id": "wilson_liquid", "start": "z/K"},
        {"id": "near_pure", "start": "e_i", "per": "component with z_i > 0", "others": "1e-10"},
    ],
    "k_source": ["Psat/P", "composition_free_k", "wilson(T_c, P_c, omega)", "skip"],
    "minimisation": {
        "variables": "michelsen_alpha",
        "stages": ["successive_substitution", "newton"],
        "gradient_tolerance": "1e-12",
    },
    "triviality": {"tau_comp": "1e-6", "fluid_root_rule": "ln_v"},
    "ties": "generator_order",
}
#: The built-in `F5-trials-v2`'s payload: v1's plus job 2, merging and retention (64-l).
DESCRIPTOR_PAYLOAD: Final[dict[str, Any]] = {
    **copy.deepcopy(DESCRIPTOR_PAYLOAD_V1),
    "generators": [
        *copy.deepcopy(DESCRIPTOR_PAYLOAD_V1["generators"]),
        {
            "id": IDEAL_VAPOUR,
            "start": "exp(d)",
            "root": "largest_present",
            "for": "single, R >= 2",
            "skip": "a witness already retained",
        },
    ],
    "merge": "identical model, root policy and start",
    "retention": "least_gibbs_score",
}
#: The registered trial sets: id -> (title, payload).
TRIAL_SETS: Final[Mapping[str, tuple[str, dict[str, Any]]]] = MappingProxyType(
    {
        TRIAL_SET_V1: (TRIAL_SET_V1_TITLE, DESCRIPTOR_PAYLOAD_V1),
        TRIAL_SET_V2: (TRIAL_SET_TITLE, DESCRIPTOR_PAYLOAD),
    }
)


@dataclass(frozen=True, slots=True)
class ModelPoint:
    """One phase model at one composition: ln φ (C,), ∂ln φ_i/∂n_j (C, C) at the given amounts,
    the root taken, its ln v (NaN for a model without a molar volume) and the face's root count
    R (the root axis, present or not)."""

    ln_phi: Array
    d_ln_phi: Array
    root: int
    ln_v: float
    roots: int = 1


@dataclass(frozen=True, slots=True)
class TrialOutcome:
    """One generator on one phase model, minimised: its terminal data (64-l)."""

    trial: str
    model: str
    #: The unnormalised trial amounts at the end (zero where x_ref is zero).
    w: tuple[float, ...]
    #: tm* on the reporting root (the root an envelope job ran on).
    tm: float
    #: The reporting root and its ln v.
    root: int
    ln_v: float
    converged: bool
    iterations: int
    gradient: float
    #: The index of the active phase it reached (Q5.R3), or `None` when non-trivial.
    reached: int | None
    #: The end class (`END_CLASSES`).
    end: str = "stationary"
    #: Job 2's held (largest present) root and tm* on it; `None` for an envelope job.
    held: tuple[int, float] | None = None
    #: The index of the terminal point among the job's face evaluations (0: the start).
    evaluation: int = 0

    @property
    def composition(self) -> Array:
        w = np.array(self.w)
        out: Array = w / w.sum()
        return out


@dataclass(frozen=True, slots=True)
class RetainedPoint:
    """64-l's witness record of one job: the evaluation, its W, its reporting root, its score
    (tm* there) and whether W is the job's terminal point."""

    trial: str
    model: str
    evaluation: int
    w: tuple[float, ...]
    root: int
    tm: float
    terminal: bool


@dataclass(frozen=True, slots=True)
class TrialRun:
    """A trial set's jobs at one test: the outcomes in job-list order (job 2 after the v1 jobs),
    each job's witness record (`None` without one) aligned with them, the records
    (`WILSON_SKIPPED`, then `trial_unanswered` in job-list order) and the models whose job 2 the
    skip rule S dropped."""

    outcomes: tuple[TrialOutcome, ...]
    witnesses: tuple[RetainedPoint | None, ...]
    records: tuple[str, ...]
    skipped: tuple[str, ...]


class TrialUnansweredError(Exception):
    """A trial iterate at which the model has no present root (module docstring)."""

    def __init__(self, model: str, w: Array, roots: int = 1) -> None:
        super().__init__(f"{model} has no present root at a trial iterate")
        self.model = model
        self.w = w
        self.roots = roots


def unscreened(model: str, temperature: float, pressure: float, error: Exception) -> FlashError:
    """The point's refusal where a stability matrix of `model` has no eigenvalues (LAPACK's
    `LinAlgError`: a matrix that is not finite), so that no run ends untyped."""
    return FlashError(
        f"stability: {model} at T {temperature!r} K, P {pressure!r} Pa refused: {error}"
    )


def evaluate_point(
    evaluator: PhaseModelEvaluator,
    model: str,
    temperature: float,
    pressure: float,
    n: Array,
    root: int | None = None,
    *,
    answered: bool = False,
) -> ModelPoint:
    """`model` at amounts `n` (C,): ln φ and its n-derivatives on `root`, or on the minimum-Gibbs
    root at n (the least Σ n_i ln φ_i over the present roots) when `root` is `None`.
    `answered`: a trial iterate, so no present root raises `TrialUnansweredError`."""
    values = evaluator.evaluate(
        model, np.array([temperature]), np.array([pressure]), np.asarray(n, dtype=float)[None]
    )
    present = values.present[:, 0]
    # a given root is read on its density branch (rulings §12); `ModelPoint.root` stays the held one
    read = None if root is None else held_root(values, root)
    if answered and not bool(present.any() if root is None else read is not None):
        raise TrialUnansweredError(model, np.asarray(n, dtype=float), int(present.shape[0]))
    return _model_point(values, n, root)


def _model_point(values: PhaseModelValues, n: Array, root: int | None) -> ModelPoint:
    """`evaluate_point`'s answer from one face evaluation `values` at amounts `n`; a given root
    is read on its density branch (`held_root`, rulings §12), `ModelPoint.root` the held one."""
    ln_phi = values.ln_phi.value[:, 0, :]
    present = values.present[:, 0]
    read = None if root is None else held_root(values, root)
    if root is None:
        weights = np.where(np.asarray(n) > 0.0, np.asarray(n), 0.0)
        gibbs = np.where(present, np.nansum(ln_phi * weights, axis=1), np.inf)
        root = read = int(np.argmin(gibbs))
    elif read is None:
        read = root
    with np.errstate(divide="ignore", invalid="ignore"):
        ln_v = float(np.log(values.v.value[read, 0]))
    return ModelPoint(
        ln_phi[read].copy(), values.ln_phi.d_n[read, 0].copy(), root, ln_v, int(present.shape[0])
    )


def _answer(
    values: PhaseModelValues, model: str, n: Array, held: bool
) -> tuple[ModelPoint, ModelPoint]:
    """A job's iterate from one face evaluation `values` at amounts `n`: `model` on the root the
    job runs on and on its least-Gibbs root (the reporting root). They are one point but for
    `held`, job 2 (64-l), which runs on the largest present root. No present root raises
    `TrialUnansweredError`."""
    present = values.present[:, 0]
    if not bool(present.any()):
        raise TrialUnansweredError(model, np.asarray(n, dtype=float), int(present.shape[0]))
    if held:
        largest = int(np.flatnonzero(present)[-1])
        return _model_point(values, n, largest), _model_point(values, n, None)
    point = _model_point(values, n, None)
    return point, point


def tm_star(w: Array, ln_phi: Array, d: Array, on: NDArray[np.bool_]) -> float:
    """Q5.R1's tm* over the components `on` (x_ref > 0)."""
    wo = w[on]
    return float(1.0 + np.sum(wo * (np.log(wo) + ln_phi[on] - d[on] - 1.0)))


def k_values(
    evaluator: PhaseModelEvaluator, temperature: float, pressure: float, z: Array
) -> tuple[Array | None, str]:
    """The Wilson generators' K and its source (module docstring), or `(None, reason)`."""
    psat = getattr(evaluator, "saturation_pressures", None)
    if psat is not None:
        return np.asarray(psat(temperature), dtype=float) / pressure, "Psat/P"
    models = evaluator.phase_models
    if getattr(evaluator, "composition_free_k", False) and {"VAPOR", "LIQUID"} <= set(models):
        liquid = evaluate_point(evaluator, "LIQUID", temperature, pressure, z)
        vapour = evaluate_point(evaluator, "VAPOR", temperature, pressure, z)
        return np.exp(liquid.ln_phi - vapour.ln_phi), "composition_free_k"
    k = wilson_k(evaluator, temperature, pressure)
    return (None, WILSON_SKIPPED) if k is None else (k, "wilson")


def _starts(
    components: Sequence[str], z: Array, on: NDArray[np.bool_], k: Array | None
) -> list[tuple[str, Array]]:
    starts: list[tuple[str, Array]] = []
    if k is not None:
        starts.append(("wilson_vapour", np.where(on, z * k, 0.0)))
        starts.append(("wilson_liquid", np.where(on, z / k, 0.0)))
    for i, name in enumerate(components):
        if on[i]:
            start = np.where(on, NEAR_PURE_OTHERS, 0.0)
            start[i] = 1.0
            starts.append((f"near_pure[{name}]", start))
    return starts


@dataclass(frozen=True, slots=True)
class _Plane:
    """What the jobs of one test share: (T, P), the reference's d and support, and Q5.R3's active
    phases (model, x, ln v) and root rule."""

    temperature: float
    pressure: float
    d: Array
    on: NDArray[np.bool_]
    active: Sequence[tuple[str, Array, float]] = ()
    root_rule: bool = True

    def tm(self, w: Array, point: ModelPoint) -> float:
        return tm_star(w, point.ln_phi, self.d, self.on)

    def reached(self, model: str, w: Array, point: ModelPoint) -> int | None:
        return _reached(model, w / w.sum(), point.ln_v, self.active, self.root_rule)


type _Minimum = tuple[Array, ModelPoint, bool, int, float]


def _minimise(
    evaluator: PhaseModelEvaluator,
    model: str,
    temperature: float,
    pressure: float,
    d: Array,
    on: NDArray[np.bool_],
    start: Array,
    successive: int = SS_STEPS,
    *,
    newton: int = NEWTON_STEPS,
    at: Callable[[Array], ModelPoint] | None = None,
) -> _Minimum:
    """`_minimisation` driven alone on `at`; `newton` caps the Newton steps. D5's continuation of
    a tracked W (`phase.indicators`) is the Newton stage alone (`successive=0`). `at` evaluates
    the model at an iterate (default: the minimum-Gibbs root, `evaluate_point`); the returned W is
    always the last point it evaluated. An iterate the model does not answer raises
    `TrialUnansweredError`, a Hessian without eigenvalues `FlashError` (`unscreened`)."""
    if at is None:

        def at(n: Array) -> ModelPoint:
            return evaluate_point(evaluator, model, temperature, pressure, n, answered=True)

    plane = _Plane(temperature, pressure, d, on)
    steps = _minimisation(plane, model, start, (successive, newton))
    w = next(steps)
    while True:
        point = at(w)
        try:
            w = steps.send(point)
        except StopIteration as end:
            found: _Minimum = end.value
            return found


def _minimisation(
    plane: _Plane, model: str, start: Array, caps: tuple[int, int]
) -> Generator[Array, ModelPoint, _Minimum]:
    """The minimisation (module docstring) from `start`: `caps` the substitutions and the most
    Newton steps. It yields each iterate and receives the model there; returns W, the
    model at W, convergence, the Newton steps and max|∇_α tm*|. A Hessian without eigenvalues
    raises `FlashError` (`unscreened`; `model`, T and P name it)."""
    d, on = plane.d, plane.on
    successive, newton = caps
    w = start.copy()
    point = yield w
    for _ in range(successive):
        w = np.where(on, np.exp(np.where(on, d - point.ln_phi, 0.0)), 0.0)
        point = yield w
    idx = np.flatnonzero(on)
    gradient = np.inf
    for step in range(1, newton + 1):
        wo = w[idx]
        g_vec = np.log(wo) + point.ln_phi[idx] - d[idx]
        root_w = np.sqrt(wo)
        grad = root_w * g_vec
        gradient = float(np.max(np.abs(grad)))
        if gradient <= TAU_GRADIENT:
            return w, point, True, step - 1, gradient
        hess: Array = (
            np.eye(idx.size)
            + np.outer(root_w, root_w) * point.d_ln_phi[np.ix_(idx, idx)]
            + np.diag(g_vec / 2.0)
        )
        hess = np.asarray((hess + hess.T) / 2.0, dtype=np.float64)
        try:
            lowest = float(np.linalg.eigvalsh(hess)[0])
        except np.linalg.LinAlgError as error:  # a Hessian that is not finite (T = 0, say)
            raise unscreened(model, plane.temperature, plane.pressure, error) from error
        if lowest <= 1e-10:
            hess = hess + (1e-3 - lowest) * np.eye(idx.size)
        delta = np.linalg.solve(hess, -grad)
        alpha = 2.0 * root_w
        current = tm_star(w, point.ln_phi, d, on)
        scale = 1.0
        for _ in range(30):
            trial_w = w.copy()
            trial_w[idx] = np.maximum((alpha + scale * delta) ** 2 / 4.0, 1e-300)
            trial_point = yield trial_w
            if gradient < 1e-6 or tm_star(trial_w, trial_point.ln_phi, d, on) <= current:
                break
            scale /= 2.0
        w, point = trial_w, trial_point
    wo = w[idx]
    gradient = float(np.max(np.abs(np.sqrt(wo) * (np.log(wo) + point.ln_phi[idx] - d[idx]))))
    return w, point, gradient <= TAU_GRADIENT, newton, gradient


def _reached(
    model: str,
    composition: Array,
    ln_v: float,
    active: Sequence[tuple[str, Array, float]],
    root_rule: bool,
) -> int | None:
    """Q5.R3: the first active phase of `model` the composition (normalised) and, under the
    root rule, the root's ln v lie within τ_comp of; `None` when non-trivial."""
    for index, (active_model, x, active_ln_v) in enumerate(active):
        if active_model != model:
            continue
        if float(np.max(np.abs(composition - x))) > TAU_COMP:
            continue
        if root_rule and abs(ln_v - active_ln_v) > TAU_COMP:
            continue
        return index
    return None


def _end(
    tm: float, gradient: float, composition: Array, reached: int | None, converged: bool,
    superseded: bool,
) -> str:  # fmt: skip
    """64-l's end class of an answered job's terminal point (the first that applies)."""
    if not (math.isfinite(tm) and math.isfinite(gradient) and bool(np.isfinite(composition).all())):
        return "nonfinite"
    if reached is not None:
        return "trivial"
    if converged:
        return "superseded" if superseded else "stationary"
    return "capped"


type _Job = tuple[TrialOutcome, RetainedPoint | None, int]


class _Ledger:
    """One job's evaluations: the last one (index, W, reporting point), the least retained point,
    the face's root count R and their number."""

    __slots__ = ("best", "count", "last", "roots", "_held", "_plane", "_retain", "_who")

    def __init__(self, plane: _Plane, name: str, model: str, held: bool, retain: bool) -> None:
        self._plane, self._who, self._held, self._retain = plane, (name, model), held, retain
        self.last: tuple[int, Array, ModelPoint] | None = None
        self.best: RetainedPoint | None = None
        self.roots = self.count = 0

    def score(self, w: Array, report: ModelPoint) -> float | None:
        """W's score on its reporting root when W is retained (64-l), else `None`."""
        if not bool(np.isfinite(w / w.sum()).all()):
            return None
        if self._plane.reached(self._who[1], w, report) is not None:
            return None
        tm = self._plane.tm(w, report)
        return tm if math.isfinite(tm) and tm < -TAU_TM else None

    def retained(self, terminal: bool) -> RetainedPoint | None:
        """The last evaluation's record when it is retained."""
        assert self.last is not None
        index, w, report = self.last
        found = self.score(w, report)
        if found is None:
            return None
        return RetainedPoint(*self._who, index, tuple(float(v) for v in w), report.root, found,
                             terminal)  # fmt: skip

    def at(self, n: Array, values: PhaseModelValues) -> ModelPoint:
        """Enters the face's answer `values` at the iterate `n`; the point the job runs on."""
        point, report = _answer(values, self._who[1], n, self._held)
        self.roots = point.roots
        self.last = (self.count, np.array(n, dtype=float), report)
        self.count += 1
        found = self.retained(False) if self._retain else None
        if found is not None and (self.best is None or found.tm < self.best.tm):
            self.best = found
        return point


def _job_steps(
    plane: _Plane,
    name: str,
    model: str,
    start: Array,
    *,
    held: bool,
    retain: bool,
    steps: tuple[int, int],
) -> Steps[_Job]:
    """One job (module docstring) as a generator over the face's answers at the amounts it yields:
    its outcome, its witness record and the face's root count R. `held`: job 2's root policy;
    `retain`: score every evaluation (else the terminal point only); `steps`: the substitutions
    and the Newton cap."""
    ledger = _Ledger(plane, name, model, held, retain)
    search = _minimisation(plane, model, start, steps)
    try:
        n = next(search)
        while True:
            values = yield n
            n = search.send(ledger.at(n, values))
    except StopIteration as end:
        w, point, converged, iterations, gradient = end.value
    except TrialUnansweredError as refused:
        outcome = TrialOutcome(
            trial=name, model=model, w=tuple(float(v) for v in refused.w), tm=math.inf,
            root=0, ln_v=math.nan, converged=False, iterations=0, gradient=math.inf,
            reached=None, end="refused", evaluation=ledger.count,
        )  # fmt: skip
        return outcome, ledger.best, max(ledger.roots, refused.roots)
    assert ledger.last is not None
    index, _, report = ledger.last
    reached = plane.reached(model, w, report)
    tm = plane.tm(w, report)
    outcome = TrialOutcome(
        trial=name,
        model=model,
        w=tuple(float(v) for v in w),
        tm=tm,
        root=report.root,
        ln_v=report.ln_v,
        converged=converged,
        iterations=iterations,
        gradient=gradient,
        reached=reached,
        end=_end(tm, gradient, w / w.sum(), reached, converged, report.root != point.root),
        held=(point.root, plane.tm(w, point)) if held else None,
        evaluation=index,
    )
    return outcome, ledger.retained(True) or ledger.best, ledger.roots


def _renamed(job: _Job, name: str) -> _Job:
    """A merged job's result under the id `name` (64-l: identical jobs run once)."""
    outcome, witness, roots = job
    return (
        replace(outcome, trial=name),
        (None if witness is None else replace(witness, trial=name)),
        roots,
    )


type _Start = tuple[str, Array, str]


def _jobs(
    evaluator: PhaseModelEvaluator,
    starts: Sequence[tuple[str, Array]],
    models: Sequence[str],
    given: bool,
) -> list[_Start]:
    """The v1 job list, start-major then model; the generators' jobs D6 omits are left out
    (`phase.exclusion.omits`), given starts never."""
    return [
        (name, np.asarray(start, dtype=float), model)
        for name, start in starts
        for model in models
        if given or not omits(evaluator, model, name)
    ]


def _named(job: _Start) -> tuple[str, str, Array]:
    name, start, model = job
    return name, model, start


def _distinct(jobs: Sequence[_Start], reverse: bool, merge: bool) -> tuple[list[int], list[int]]:
    """The jobs that run, in the order they run (`reverse`: the last first), and per job the one
    that answers for it: with `merge` (v2) the first run of its model and start (64-l)."""
    order = range(len(jobs))[:: -1 if reverse else 1]
    first: dict[tuple[str, bytes], int] = {}
    source = {
        job: first.setdefault((jobs[job][2], jobs[job][1].tobytes()), job) if merge else job
        for job in order
    }
    return [job for job in order if source[job] == job], [source[job] for job in range(len(jobs))]


def run_trial_set(
    evaluator: PhaseModelEvaluator,
    temperature: float,
    pressure: float,
    reference: Array,
    d: Array,
    models: Sequence[str],
    active: Sequence[tuple[str, Array, float]],
    *,
    trial_set: str = TRIAL_SET_ID,
    root_rule: bool = True,
    starts: Sequence[tuple[str, Array]] | None = None,
    reverse: bool = False,
    skip: bool = True,
    retain: bool = True,
    ideal_steps: tuple[int, int] = (SS_STEPS, NEWTON_STEPS),
) -> TrialRun:
    """The jobs of `trial_set` on every model in `models` (generator-major, job 2 after them),
    against the reference composition `reference` with its d; `active` lists (model, x, ln v) of
    the active phases (the reference first). `root_rule=False` is the composition-only
    triviality rule (Q5.A10 (a)'s mutation control; the root rule applies to a `single` method's
    FLUID only). `starts` replaces the generators (a test double, or another registered set; no
    job 2). `reverse` evaluates the v1 job list (start-major, then model) last job first
    (Q4.A1's seam, ruling R1); job 2, which the skip rule reads them for, runs after them
    either way, and the outcomes come back in job-list order. v2's seams (E-F5-12's setup):
    `skip=False` turns the skip rule S off, `retain=False` retention, `ideal_steps` job 2's
    (substitutions, Newton cap)."""
    if trial_set not in TRIAL_SETS:
        raise ValueError(f"trial set {trial_set!r} is not registered ({sorted(TRIAL_SETS)})")
    v2 = trial_set == TRIAL_SET_V2
    z = np.asarray(reference, dtype=float)
    on = z > 0.0
    records: list[str] = []
    given = starts is not None
    if starts is None:
        k, origin = k_values(evaluator, temperature, pressure, np.where(on, z, 0.0))
        if k is None:
            records.append(origin)
        starts = _starts(evaluator.components, z / z.sum(), on, k)
    single = evaluator.fluid_model == "single"
    plane = _Plane(temperature, pressure, d, on, active, root_rule and single)
    jobs = _jobs(evaluator, starts, models, given)
    run, source = _distinct(jobs, reverse, merge=v2)
    envelope = partial(
        _job_steps, plane, held=False, retain=v2 and retain, steps=(SS_STEPS, NEWTON_STEPS)
    )
    todo: list[Job[_Job]] = [(jobs[job][2], partial(envelope, *_named(jobs[job]))) for job in run]
    ideal = v2 and not given and single and not getattr(evaluator, "composition_free_k", False)
    if ideal:  # job 2: its result is asked for below only where it runs
        start = np.where(on, np.exp(np.where(on, d, 0.0)), 0.0)
        todo += [
            (model, partial(_job_steps, plane, IDEAL_VAPOUR, model, start,
                            held=True, retain=retain, steps=ideal_steps))
            for model in models
        ]  # fmt: skip
    result = job_results(evaluator, temperature, pressure, todo)
    ends = {job: result(position) for position, job in enumerate(run)}
    done = [_renamed(ends[source[job]], name) for job, (name, _, _) in enumerate(jobs)]
    skipped: list[str] = []
    for position, model in enumerate(models if ideal else (), start=len(run)):
        if max((r[2] for r in done if r[0].model == model), default=0) < 2:
            continue
        if skip and any(r[1] is not None for r in done):
            skipped.append(model)
            continue
        done.append(result(position))
    outcomes = tuple(r[0] for r in done)
    records.extend(
        f"{UNANSWERED}({o.model}, {o.trial}, {temperature!r}, {pressure!r})"
        for o in outcomes
        if o.end == "refused"
    )
    return TrialRun(outcomes, tuple(r[1] for r in done), tuple(records), tuple(skipped))


def run_trials(
    evaluator: PhaseModelEvaluator,
    temperature: float,
    pressure: float,
    reference: Array,
    d: Array,
    models: Sequence[str],
    active: Sequence[tuple[str, Array, float]],
    *,
    root_rule: bool = True,
    starts: Sequence[tuple[str, Array]] | None = None,
    reverse: bool = False,
) -> tuple[list[TrialOutcome], list[str]]:
    """Every generator of `F5-trials-v1` on every model in `models` (`run_trial_set` with that
    set): the outcomes and the records."""
    found = run_trial_set(
        evaluator, temperature, pressure, reference, d, models, active,
        trial_set=TRIAL_SET_V1, root_rule=root_rule, starts=starts, reverse=reverse,
    )  # fmt: skip
    return list(found.outcomes), list(found.records)


def enumerate_roots(
    evaluator: PhaseModelEvaluator,
    temperature: float,
    pressure: float,
    reference: Array,
    d: Array,
    models: Sequence[str],
    active: Sequence[tuple[str, Array, float]],
    *,
    root_rule: bool = True,
) -> list[TrialOutcome]:
    """The one-component test (module docstring): W = x on every present root of every model,
    triviality as `run_trials`'."""
    z = np.asarray(reference, dtype=float)
    z = z / z.sum()
    on = z > 0.0
    root_rule = root_rule and evaluator.fluid_model == "single"
    outcomes: list[TrialOutcome] = []
    for model in models:
        values = evaluator.evaluate(
            model, np.array([temperature]), np.array([pressure]), z[None, :]
        )
        for root in range(values.present.shape[0]):
            if not values.present[root, 0]:
                continue
            point = evaluate_point(evaluator, model, temperature, pressure, z, root)
            reached = None
            for index, (active_model, _x, ln_v) in enumerate(active):
                if active_model == model and not (root_rule and abs(point.ln_v - ln_v) > TAU_COMP):
                    reached = index
                    break
            outcomes.append(
                TrialOutcome(
                    trial=f"root[{root}]",
                    model=model,
                    w=tuple(float(v) for v in z),
                    tm=tm_star(z, point.ln_phi, d, on),
                    root=root,
                    ln_v=point.ln_v,
                    converged=True,
                    iterations=0,
                    gradient=0.0,
                    reached=reached,
                    end="stationary" if reached is None else "trivial",
                )
            )
    return outcomes
