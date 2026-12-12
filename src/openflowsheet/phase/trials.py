"""The registered trial set `F5-trials-v1` (ADR 0064 D2; Q5.R1–R3): generators, local minimisation.

Everything here works on the phase-model face (`methods.phase_model`, DECISION F4-WO5-1).

**tm*** (Q5.R1): `tm*(W) = 1 + Σ_i W_i (ln W_i + ln φ_i(W) − d_i − 1)`, d_i = ln x_i + ln φ_i(x) of
the reference phase, over the components with x_i > 0 only (the others stay zero). W is the
unnormalised trial amount; ln φ is degree 0 in it.

**Generators**, in order (ties by this order): `wilson_vapour` (W = zK), `wilson_liquid` (W = z/K),
`near_pure[<component>]` for each z_i > 0 (that component 1, the others 1e-10). Each runs on every
fluid phase model the test names (VAPOR and LIQUID of a `split` method, FLUID of a `single` one):
more starts never lose a witness (DECISION F5-W1-3). K: a method declaring Psat
(`saturation_pressures(T)`) uses K = Psat/P; one declaring composition-free K
(`composition_free_k`) with both VAPOR and LIQUID models uses K = φ^L/φ^V from the face; else the
records' T_c, P_c, ω (`critical_constants`) give Wilson's K = (P_c/P) exp(5.373(1 + ω)(1 − T_c/T));
with none of these the two Wilson generators are skipped and recorded (`WILSON_SKIPPED`).

**Minimisation** in Michelsen's α = 2√W: up to `SS_STEPS` successive substitutions
ln W ← d − ln φ(W), then Newton on ∇_α tm* = √W ⊙ G, G = ln W + ln φ(W) − d, with the exact Hessian
H = I + √(W_i W_j) ∂ln φ_i/∂W_j + diag(G)/2 (shifted to positive definite where it is not), a
backtracking step on tm*, until max|∇_α tm*| ≤ 1e-12 or `NEWTON_STEPS`. Under FLUID, ln φ(W) is
taken on the minimum-Gibbs root at W (the least Σ W_i ln φ_i over the present roots; Q5.R3).

**One component** (Q5.R4: "a one-component point whose method declares its phase roots
enumerable"; the face gives every real root, DECISION F5-W1-4): `enumerate_roots` takes W = x on
each present root of each model, tm* = ln φ_k(root) − d_k, with no search; trial id `root[<r>]`.

**Unanswered trials** (F5-WO2b design note 5.3; ADR 0064 D3, Q5.R5). A model with no present
root at a trial iterate (a delegating method refusing the composition) ends that trial
unanswered: tm = +inf, not converged, recorded `trial_unanswered(<model>, <trial>, <T>, <P>)`,
and excluded from witnesses and minima (`stability.tangent_plane`). The method's refusal is its
admissibility decision, never a witness.

**Triviality** (Q5.R3): an outcome is trivial when its normalised composition is within
τ_comp = 1e-6 (max norm) of an active phase of the same phase model and, under FLUID, its root's
|Δ ln v| ≤ τ_comp; it records which active phase it reached.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Final

import numpy as np
from numpy.typing import NDArray

from openflowsheet.methods.phase_model import PhaseModelEvaluator, held_root

__all__ = [
    "DESCRIPTOR_PAYLOAD",
    "GENERATORS",
    "NEAR_PURE_OTHERS",
    "TAU_COMP",
    "TAU_GRADIENT",
    "TRIAL_SET_ID",
    "TRIAL_SET_TITLE",
    "UNANSWERED",
    "WILSON_SKIPPED",
    "ModelPoint",
    "TrialOutcome",
    "TrialUnansweredError",
    "enumerate_roots",
    "evaluate_point",
    "k_values",
    "run_trials",
    "tm_star",
]

type Array = NDArray[np.float64]

TRIAL_SET_ID: Final = "F5-trials-v1"
TRIAL_SET_TITLE: Final = (
    "Stability trial set F5-trials-v1 (Wilson vapour, Wilson liquid, near-pure)"
)
GENERATORS: Final = ("wilson_vapour", "wilson_liquid", "near_pure")
#: Q5.R2: a near-pure trial's other components.
NEAR_PURE_OTHERS: Final = 1e-10
#: D2: the minimisation's tolerance on max|∇_α tm*|.
TAU_GRADIENT: Final = 1e-12
#: Q4.R5 / Q5.R3: τ_comp in composition (and, under FLUID, in ln v).
TAU_COMP: Final = 1e-6
SS_STEPS: Final = 5
NEWTON_STEPS: Final = 60
#: D2's record of skipped Wilson generators (plain text: ADR 0064 catalogues no code for it,
#: DECISION F5-W1-9).
WILSON_SKIPPED: Final = "wilson generators skipped: no K source"
#: The record of a trial a model does not answer (module docstring, "Unanswered trials").
UNANSWERED: Final = "trial_unanswered"
#: Wilson's constant.
_WILSON: Final = 5.373

#: The built-in descriptor's payload (`scripts/registry_builtin.py` reads it; ADR 0064 D2).
DESCRIPTOR_PAYLOAD: Final[dict[str, Any]] = {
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


@dataclass(frozen=True, slots=True)
class ModelPoint:
    """One phase model at one composition: ln φ (C,), ∂ln φ_i/∂n_j (C, C) at the given amounts,
    the root taken and its ln v (NaN for a model without a molar volume)."""

    ln_phi: Array
    d_ln_phi: Array
    root: int
    ln_v: float


@dataclass(frozen=True, slots=True)
class TrialOutcome:
    """One generator on one phase model, minimised."""

    trial: str
    model: str
    #: The unnormalised trial amounts at the end (zero where x_ref is zero).
    w: tuple[float, ...]
    tm: float
    root: int
    ln_v: float
    converged: bool
    iterations: int
    gradient: float
    #: The index of the active phase it reached (Q5.R3), or `None` when non-trivial.
    reached: int | None

    @property
    def composition(self) -> Array:
        w = np.array(self.w)
        out: Array = w / w.sum()
        return out


class TrialUnansweredError(Exception):
    """A trial iterate at which the model has no present root (module docstring)."""

    def __init__(self, model: str, w: Array) -> None:
        super().__init__(f"{model} has no present root at a trial iterate")
        self.model = model
        self.w = w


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
    ln_phi = values.ln_phi.value[:, 0, :]
    present = values.present[:, 0]
    # a given root is read on its density branch (rulings §12); `ModelPoint.root` stays the held one
    read = None if root is None else held_root(values, root)
    if answered and not bool(present.any() if root is None else read is not None):
        raise TrialUnansweredError(model, np.asarray(n, dtype=float))
    if root is None:
        weights = np.where(np.asarray(n) > 0.0, np.asarray(n), 0.0)
        gibbs = np.where(present, np.nansum(ln_phi * weights, axis=1), np.inf)
        root = read = int(np.argmin(gibbs))
    elif read is None:
        read = root
    with np.errstate(divide="ignore", invalid="ignore"):
        ln_v = float(np.log(values.v.value[read, 0]))
    return ModelPoint(ln_phi[read].copy(), values.ln_phi.d_n[read, 0].copy(), root, ln_v)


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
    critical = getattr(evaluator, "critical_constants", None)
    if critical is not None:
        tc, pc, omega = (np.asarray(part, dtype=float) for part in critical)
        return (pc / pressure) * np.exp(_WILSON * (1.0 + omega) * (1.0 - tc / temperature)), (
            "wilson"
        )
    return None, WILSON_SKIPPED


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


def _minimise(
    evaluator: PhaseModelEvaluator,
    model: str,
    temperature: float,
    pressure: float,
    d: Array,
    on: NDArray[np.bool_],
    start: Array,
    successive: int = SS_STEPS,
) -> tuple[Array, ModelPoint, bool, int, float]:
    """The minimisation (module docstring) from `start`: `successive` substitutions, then Newton;
    returns W, the model at W, convergence, the Newton steps and max|∇_α tm*|. D5's continuation
    of a tracked W (`phase.indicators`) is the Newton stage alone (`successive=0`). An iterate
    the model does not answer raises `TrialUnansweredError`."""
    w = start.copy()
    point = evaluate_point(evaluator, model, temperature, pressure, w, answered=True)
    for _ in range(successive):
        w = np.where(on, np.exp(np.where(on, d - point.ln_phi, 0.0)), 0.0)
        point = evaluate_point(evaluator, model, temperature, pressure, w, answered=True)
    idx = np.flatnonzero(on)
    gradient = np.inf
    for step in range(1, NEWTON_STEPS + 1):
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
        lowest = float(np.linalg.eigvalsh(hess)[0])
        if lowest <= 1e-10:
            hess = hess + (1e-3 - lowest) * np.eye(idx.size)
        delta = np.linalg.solve(hess, -grad)
        alpha = 2.0 * root_w
        current = tm_star(w, point.ln_phi, d, on)
        scale = 1.0
        for _ in range(30):
            trial_w = w.copy()
            trial_w[idx] = np.maximum((alpha + scale * delta) ** 2 / 4.0, 1e-300)
            trial_point = evaluate_point(
                evaluator, model, temperature, pressure, trial_w, answered=True
            )
            if gradient < 1e-6 or tm_star(trial_w, trial_point.ln_phi, d, on) <= current:
                break
            scale /= 2.0
        w, point = trial_w, trial_point
    wo = w[idx]
    gradient = float(np.max(np.abs(np.sqrt(wo) * (np.log(wo) + point.ln_phi[idx] - d[idx]))))
    return w, point, gradient <= TAU_GRADIENT, NEWTON_STEPS, gradient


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
    """Every generator of `F5-trials-v1` on every model in `models` (generator-major), against
    the reference composition `reference` with its d; `active` lists (model, x, ln v) of the
    active phases (the reference first). `root_rule=False` is the composition-only triviality
    rule (Q5.A10 (a)'s mutation control; the root rule applies to a `single` method's FLUID
    only). `starts` replaces the generators (a test double, or
    another registered set). `reverse` evaluates the job list (start-major, then model) last
    job first (Q4.A1's seam, ruling R1); the outcomes come back in job-list order either way.
    Returns the outcomes and the records (`WILSON_SKIPPED`, then `trial_unanswered` in job-list
    order)."""
    z = np.asarray(reference, dtype=float)
    on = z > 0.0
    records: list[str] = []
    if starts is None:
        k, source = k_values(evaluator, temperature, pressure, np.where(on, z, 0.0))
        if k is None:
            records.append(source)
        starts = _starts(evaluator.components, z / z.sum(), on, k)
    root_rule = root_rule and evaluator.fluid_model == "single"
    jobs = [(name, start, model) for name, start in starts for model in models]
    outcomes: list[TrialOutcome | None] = [None] * len(jobs)
    unanswered: dict[int, str] = {}
    for job in reversed(range(len(jobs))) if reverse else range(len(jobs)):
        name, start, model = jobs[job]
        try:
            w, point, converged, iterations, gradient = _minimise(
                evaluator, model, temperature, pressure, d, on, np.asarray(start, dtype=float)
            )
        except TrialUnansweredError as refused:
            unanswered[job] = f"{UNANSWERED}({model}, {name}, {temperature!r}, {pressure!r})"
            outcomes[job] = TrialOutcome(
                trial=name, model=model, w=tuple(float(v) for v in refused.w), tm=math.inf,
                root=0, ln_v=math.nan, converged=False, iterations=0, gradient=math.inf,
                reached=None,
            )  # fmt: skip
            continue
        composition = w / w.sum()
        reached = None
        for index, (active_model, x, ln_v) in enumerate(active):
            if active_model != model:
                continue
            if float(np.max(np.abs(composition - x))) > TAU_COMP:
                continue
            if root_rule and abs(point.ln_v - ln_v) > TAU_COMP:
                continue
            reached = index
            break
        outcomes[job] = TrialOutcome(
            trial=name,
            model=model,
            w=tuple(float(v) for v in w),
            tm=tm_star(w, point.ln_phi, d, on),
            root=point.root,
            ln_v=point.ln_v,
            converged=converged,
            iterations=iterations,
            gradient=gradient,
            reached=reached,
        )
    records.extend(unanswered[job] for job in sorted(unanswered))
    return [o for o in outcomes if o is not None], records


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
                )
            )
    return outcomes
