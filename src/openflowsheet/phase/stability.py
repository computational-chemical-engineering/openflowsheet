"""Stability at C = 1: the scalar test, claim `exact` (ADR 0064 D2; LINE07-slice D-S3).

With one component every phase has x = 1, so ln f_p = ln φ_p + ln P and the tangent-plane
distance of a trial phase against the reference phase at the same (T, P) is the scalar
tm* = ln φ_trial − ln φ_ref. There is no trial composition to search, so the test is exact: a
candidate the method answers at (T, P) with tm* < −τ_tm is a witness (the verifier's rule, ADR 0064
Amendment 6 decision 3; F6-SAT ruling 1, item 3). The reference is the first active phase in
signature order; `active_tm_max` = max |tm*| of the other active phases taken as trials is O-2's
quantity (≤ 1e-10 at a converged equilibrium, E-F5-9). A candidate the method refuses at (T, P)
(outside the legacy guard's band a metastable phase is `phase_not_stable`) is the method's
admissibility decision (Q5.R5): it is recorded as unanswered and is not a witness.

**C > 1** (F5-W1; ADR 0064 D2, D7; Q5.R1–R4): `tangent_plane` runs a registered trial set
(`phase/trials.py`: the built-in `F5-trials-v2`, or `F5-trials-v1` where the face's
`stability_trial_set` or the `trial_set` seam selects it) on the phase-model face against the
first active phase, and
the scalar test tm_S = ln φ_k^S − d_k for each pure-solid candidate `SOLID(<k>)` and, with its
own chemical potential on its least-Gibbs root, for each one-component confined fluid candidate
`<FAMILY>(<k>)` (Q4.R8; trial `pure_phase`, F5-W2a5). The answer is a
`TangentPlaneReport`: `fail` with the lowest-tm* witness below −τ_tm (ties by generator order);
`unsupported` (`near_critical` / `near_spinodal`) when every trial is trivial and λ_min of
Michelsen's stability matrix is below τ_spin; `pass` otherwise, claim `exact` when every tested
model is exhaustive by construction (a pure solid, a method declaring composition-free K, or
one component, whose roots the face enumerates; a one-component confined fluid), else `local`
with `LOCAL_LIMITATION`. A `fail` whose witness's slot, staged and solved at (T, P), is dropped by
τ_β while every other slot survives lies below D1's amount resolution: the flash converts it with
`within_tau_beta` to a `pass` with reason `within_tau_beta`, claim `local`, no witness and the
witness's tm* kept in `tm_min` (LINE07-X08 round 3, ruling 2).

**`F5-trials-v2`'s claim** (Amendment 5, 64-m; STAB1 §7), in order: `fail` if a job retained a
witness (or a scalar test is one), whatever the other jobs' classes; `unsupported`
(`near_critical` / `near_spinodal`) by the rule above read on the v1 jobs only; `unsupported`
(`trial_search_incomplete`, claim `inconclusive`) if a job ended `capped` or `nonfinite`, the
first named in the record `trial_search_incomplete(<point>, <model>: <trial>, <gradient>)`;
`unsupported` (`trial_search_refused`, claim `inconclusive`) if a fluid candidate model has
every job `refused`, the first named in `trial_search_refused(<point>, <model>)` (a scalar test
is its model's one job, refused where the model has no root on the pure component); else `pass` as
above. `inconclusive` is never a pass: the flash closes on its set as for `near_critical`, and the
verifier's row is `unsupported`. 64-n: `minima` (hence D5's tracked W and ι) are the `stationary`
ends only, and `tm_min` is the least of their tm*, the witness's score and the scalar tests. The
one-component path (`enumerate_roots`) and `F5-trials-v1` keep the rules above unchanged.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Final

import numpy as np
from numpy.typing import NDArray

from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.phase_id import PhaseId, PhaseSet
from openflowsheet.material.point_eval import evaluate_state
from openflowsheet.phase import exclusion
from openflowsheet.phase.trials import (
    IDEAL_VAPOUR,
    NEWTON_STEPS,
    SS_STEPS,
    TAU_COMP,
    TAU_TM,
    TRIAL_SET_ID,
    TRIAL_SET_V2,
    TRIAL_SETS,
    UNANSWERED,
    RetainedPoint,
    TrialOutcome,
    TrialUnansweredError,
    enumerate_roots,
    evaluate_point,
    run_trial_set,
    unscreened,
)
from openflowsheet.phase.types import CLAIM_EXACT, FlashError, StabilityReport

if TYPE_CHECKING:
    from openflowsheet.material.point_eval import EvaluatingMethod
    from openflowsheet.methods.phase_model import PhaseModelEvaluator

__all__ = [
    "CLAIM_INCONCLUSIVE",
    "CLAIM_LOCAL",
    "LOCAL_LIMITATION",
    "NEAR_BAND",
    "TAU_CRIT",
    "TAU_SPIN",
    "TAU_TM",
    "TRIAL_SET_SCALAR",
    "ActivePhase",
    "ReferencePlane",
    "TangentPlaneReport",
    "Witness",
    "pure_component",
    "reference_plane",
    "scalar_component",
    "stability",
    "stability_matrix",
    "tangent_plane",
    "within_tau_beta",
]

#: The trial set of the one-component test (not a registered `stability_trial_set`).
TRIAL_SET_SCALAR: Final = "scalar-c1"


def stability(
    method: EvaluatingMethod,
    n: tuple[float, ...],
    temperature: float,
    pressure: float,
    active: PhaseSet,
    candidates: PhaseSet,
    context: EvaluationContext,
) -> StabilityReport:
    """The scalar test of `candidates` against `active` at (T, P). Raises `FlashError` when the
    method refuses an active phase there."""
    (component,) = [c for c, amount in zip(method.describe().components, n, strict=True) if amount]
    item = f"lnphi_{component}"
    if item not in method.describe().properties:
        raise FlashError(f"stability: {item} is not offered by the method")

    def ln_phi(phase: PhaseId) -> float | str:
        found = evaluate_state(method, phase.family, n, temperature, pressure, (item,), context)
        return found if isinstance(found, str) else float(found.values[item])

    def answered(phase: PhaseId) -> float:
        value = ln_phi(phase)
        if isinstance(value, str):
            raise FlashError(f"stability: {phase.render()} refused: {value}")
        return value

    reference = answered(active[0])
    active_tm = 0.0
    for phase in active[1:]:
        active_tm = max(active_tm, abs(answered(phase) - reference))
    inactive = [phase for phase in candidates if phase not in active]
    least, unanswered = _least_inactive(ln_phi, inactive, reference)
    # `verify.phase_report.REASONS`' words (F5 slice review F-5): the witness is in `witness`
    if least is None:
        tm_min, witness, near, reason = None, None, False, "no_inactive_candidate_answered"
    else:
        tm_min, phase = least
        witness = phase if tm_min < -TAU_TM else None
        near = abs(tm_min) <= TAU_TM
        reason = "stable" if witness is None else "witness"
    return StabilityReport(
        tm_min, witness, active_tm, TRIAL_SET_SCALAR, CLAIM_EXACT, near, reason, unanswered
    )


def _least_inactive(
    ln_phi: Callable[[PhaseId], float | str], inactive: Iterable[PhaseId], reference: float
) -> tuple[tuple[float, PhaseId] | None, tuple[tuple[PhaseId, str], ...]]:
    """The least tm* over the `inactive` candidates with its phase (the first least; `None` when
    none answers), and the unanswered ones with their refusals (module docstring)."""
    least: tuple[float, PhaseId] | None = None
    unanswered: list[tuple[PhaseId, str]] = []
    for phase in inactive:
        value = ln_phi(phase)
        if isinstance(value, str):
            unanswered.append((phase, value))
            continue
        tm = value - reference
        if least is None or tm < least[0]:
            least = tm, phase
    return least, tuple(unanswered)


# -- C > 1: the tangent-plane test on the phase-model face (F5-W1) ----------------------------

type Array = NDArray[np.float64]

#: Q5.R4: the claim of a test that is not exhaustive by construction, and its limitation text.
CLAIM_LOCAL: Final = "local"
LOCAL_LIMITATION: Final = "local search; global stability not established"
#: 64-m: the claim of an `unsupported` test whose search is incomplete or refused (never a pass).
CLAIM_INCONCLUSIVE: Final = "inconclusive"
#: Q5.R3: the near-threshold band of |tm*_min| (ADR 0007 D2.4). tm_min's decision is its sign
#: (threshold 0, τ_tm its tolerance), so the flag is `|tm_min| <= NEAR_BAND[1]` and the band
#: contains 0 (rulings §4); the lower edge is kept for the readers that bound a band test away
#: from it.
NEAR_BAND: Final = (1e-9, 1e-7)
#: Q5.R4: λ_min below τ_spin with every trial trivial is `unsupported`; |c3| < τ_crit names it
#: `near_critical`, else `near_spinodal`.
TAU_SPIN: Final = 1e-4
TAU_CRIT: Final = 1e-2


@dataclass(frozen=True, slots=True)
class ActivePhase:
    """An active phase of the tested state: its phase model, composition (amounts, any scale)
    and, for a FLUID model, its root index (`None`: the minimum-Gibbs root at x)."""

    model: str
    x: tuple[float, ...]
    root: int | None = None


@dataclass(frozen=True, slots=True)
class Witness:
    """D7's witness {W, tm, trial}, with the phase model and root W was evaluated on (its
    reporting root), and 64-l's evaluation index within its job and whether W is the job's
    terminal point (a scalar test's witness: 0, terminal)."""

    w: tuple[float, ...]
    tm: float
    trial: str
    model: str
    root: int
    evaluation: int = 0
    terminal: bool = True


@dataclass(frozen=True, slots=True)
class TangentPlaneReport:
    """D7's `phase_stability` at C > 1 (Q5.R4, R6), with the trial records.

    `tm_min` is the least tm* over the non-trivial outcomes and the scalar tests (`None` when
    there are none); `solids` holds the scalar tests (model, tm), pure solids and one-component
    confined fluids alike, tm +inf for an unanswered one, which `trials` then lists last
    (`refused`). `minima` are the distinct non-trivial outcomes (one per model, composition within
    τ_comp and, under FLUID, ln v within τ_comp; the first by generator order), and `iota` their
    least tm* (Q5.R8's FLUID ι at an opening; `None` without one).
    `lambda_min` and `c3` describe the reference phase (c3 only when the `unsupported` rule was
    evaluated). `records` carries the trial set's records (`WILSON_SKIPPED`). Under
    `F5-trials-v2` (64-n) `minima` and `tm_min` read the `stationary` ends only (module
    docstring); `retained` is each trial's witness record (`None` without one), aligned with
    `trials`."""

    result: str
    claim_level: str | None
    witness: Witness | None
    trial_set: str
    reason: str
    near_threshold: bool
    tm_min: float | None
    limitation: str | None
    trials: tuple[TrialOutcome, ...]
    solids: tuple[tuple[str, float], ...]
    minima: tuple[TrialOutcome, ...]
    iota: float | None
    lambda_min: float
    c3: float | None
    records: tuple[str, ...]
    retained: tuple[RetainedPoint | None, ...] = ()


def _ln_f_jacobian(point_d: Array, n: Array, on: NDArray[np.bool_]) -> Array:
    """∂ln f_i/∂n_j = δ_ij/n_i − 1/n_tot + ∂ln φ_i/∂n_j over the components `on`."""
    idx = np.flatnonzero(on)
    jac: Array = np.diag(1.0 / n[idx]) - 1.0 / n.sum() + point_d[np.ix_(idx, idx)]
    return jac


def stability_matrix(
    evaluator: PhaseModelEvaluator,
    model: str,
    temperature: float,
    pressure: float,
    z: Array,
    root: int | None,
) -> tuple[float, Array, float]:
    """Q5.R4's λ_min of B_ij = δ_ij + √(z_i z_j) ∂ln φ_i/∂n_j at n = z (n_tot = 1, components
    with z_i > 0), its unit eigenvector u (sign: first entry ≥ 0) and the cubic form
    c3 = d²/ds² Σ_i Δn_i ln f_i(z + sΔn) at s = 0, Δn_i = √z_i u_i, by a central difference of
    the analytic first derivative Δnᵀ (∂ln f/∂n) Δn (step 1e-4 min √z_i)."""
    z = np.asarray(z, dtype=float) / float(np.sum(z))
    on = z > 0.0
    idx = np.flatnonzero(on)
    point = evaluate_point(evaluator, model, temperature, pressure, z, root)
    root_z = np.sqrt(z[idx])
    b = np.eye(idx.size) + np.outer(root_z, root_z) * point.d_ln_phi[np.ix_(idx, idx)]
    try:
        eigenvalues, vectors = np.linalg.eigh((b + b.T) / 2.0)
    except np.linalg.LinAlgError as error:
        raise unscreened(model, temperature, pressure, error) from error
    u = vectors[:, 0]
    if u[0] < 0.0:
        u = -u
    dn = np.zeros_like(z)
    dn[idx] = root_z * u
    step = 1e-4 * float(np.min(root_z))

    def slope(s: float) -> float:
        n = z + s * dn
        at = evaluate_point(evaluator, model, temperature, pressure, n, point.root)
        return float(dn[idx] @ _ln_f_jacobian(at.d_ln_phi, n, on) @ dn[idx])

    c3 = (slope(step) - slope(-step)) / (2.0 * step)
    return float(eigenvalues[0]), u, c3


def _solid_component(model: str) -> str | None:
    if model.startswith("SOLID(") and model.endswith(")"):
        return model[len("SOLID(") : -1].partition(",")[0]
    return None


def pure_component(model: str) -> str | None:
    """The component of a scalar-tested model: a pure solid `SOLID(<k>[,<form>])` or a
    one-component confined fluid `<FAMILY>(<k>)` (Q4.R8); `None` for a model the trials take."""
    solid = _solid_component(model)
    if solid is not None:
        return solid
    family, paren, rest = model.partition("(")
    if paren and family in ("VAPOR", "LIQUID", "FLUID") and rest.endswith(")"):
        qualifier = rest[:-1]
        if not qualifier.startswith("model="):
            return qualifier
    return None


@dataclass(frozen=True, slots=True)
class ReferencePlane:
    """The tangent plane of a tested state (`active`, the first the reference): the reference
    composition z (normalised), its support, d_i = ln z_i + ln φ_i(z) (0 off the support), the
    reference's root, and each active phase as (model, x normalised, ln v) for triviality."""

    z: Array
    on: NDArray[np.bool_]
    d: Array
    root: int
    phases: tuple[tuple[str, Array, float], ...]


def scalar_component(
    evaluator: PhaseModelEvaluator, model: str, on: NDArray[np.bool_]
) -> str | None:
    """The component of a model the scalar test takes at a point with support `on`: a named
    one (`pure_component`), or the one component k in which a fluid model's declared proper
    support (`supports`, Q4.R8) meets the point's (F5-WO2b design note 5.3: exactly as a
    qualified `<FAMILY>(<k>)`); `None` for a model the trials take."""
    named = pure_component(model)
    if named is not None:
        return named
    declared = getattr(evaluator, "supports", None)
    support = None if declared is None else declared.get(model)
    if support is None or set(evaluator.components) <= set(support):
        return None
    met = [c for c, held in zip(evaluator.components, on, strict=True) if held and c in support]
    return met[0] if len(met) == 1 else None


def reference_plane(
    evaluator: PhaseModelEvaluator,
    temperature: float,
    pressure: float,
    active: Sequence[ActivePhase],
) -> ReferencePlane:
    """`tangent_plane`'s reference at (T, P), shared with D5's tracked indicators."""
    reference = active[0]
    z = np.asarray(reference.x, dtype=float)
    z = z / z.sum()
    on = z > 0.0
    ref_point = evaluate_point(evaluator, reference.model, temperature, pressure, z, reference.root)
    with np.errstate(divide="ignore"):
        d = np.where(on, np.log(np.where(on, z, 1.0)) + ref_point.ln_phi, 0.0)
    phases: list[tuple[str, Array, float]] = []
    for phase in active:
        x = np.asarray(phase.x, dtype=float)
        x = x / x.sum()
        at = evaluate_point(evaluator, phase.model, temperature, pressure, x, phase.root)
        phases.append((phase.model, x, at.ln_v))
    return ReferencePlane(z, on, d, ref_point.root, tuple(phases))


def tangent_plane(
    evaluator: PhaseModelEvaluator,
    temperature: float,
    pressure: float,
    active: Sequence[ActivePhase],
    models: Sequence[str],
    *,
    root_rule: bool = True,
    starts: Sequence[tuple[str, Array]] | None = None,
    reverse_trials: bool = False,
    trial_set: str | None = None,
    skip: bool = True,
    retain: bool = True,
    ideal_steps: tuple[int, int] = (SS_STEPS, NEWTON_STEPS),
) -> TangentPlaneReport:
    """Q5's test of the state (`active`, the first the reference) against the phase models
    `models` of its candidates (fluid models take the trial set; `SOLID(<k>)` the scalar test).
    `root_rule`, `starts` and `reverse_trials` are `run_trial_set`'s test seams (Q5.A10 (a),
    Q5.A6, Q4.A1); `trial_set` selects the set (default: the face's `stability_trial_set`, else
    the built-in), and `skip`, `retain` and `ideal_steps` are v2's seams (E-F5-12's setup)."""
    selected = trial_set or str(getattr(evaluator, "stability_trial_set", TRIAL_SET_ID))
    if selected not in TRIAL_SETS:
        raise FlashError(f"stability: trial set {selected!r} is not registered")
    plane = reference_plane(evaluator, temperature, pressure, active)
    z, d, phases = plane.z, plane.d, list(plane.phases)
    one_component = int(np.count_nonzero(plane.on)) == 1
    scalar = _scalar_models(evaluator, models, plane.on, one_component)
    fluid = [m for m in models if m not in scalar]
    enumerated = one_component and starts is None
    if enumerated:
        outcomes = enumerate_roots(
            evaluator, temperature, pressure, z, d, fluid, phases, root_rule=root_rule
        )
        records: list[str] = []
        retained: tuple[RetainedPoint | None, ...] = tuple(None for _ in outcomes)
    else:
        run = run_trial_set(
            evaluator, temperature, pressure, z, d, fluid, phases, trial_set=selected,
            root_rule=root_rule, starts=starts, reverse=reverse_trials, skip=skip,
            retain=retain, ideal_steps=ideal_steps,
        )  # fmt: skip
        outcomes, records, retained = list(run.outcomes), list(run.records), run.witnesses
    solids, scalars, refused = _scalar_tests(
        evaluator, temperature, pressure, plane, [(m, scalar[m]) for m in models if m in scalar]
    )
    outcomes.extend(refused)
    retained = (*retained, *(None for _ in refused))
    records.extend(
        f"{UNANSWERED}({o.model}, {o.trial}, {temperature!r}, {pressure!r})" for o in refused
    )
    lam, _, c3 = stability_matrix(evaluator, active[0].model, temperature, pressure, z, plane.root)
    exhaustive = enumerated or not fluid or bool(getattr(evaluator, "composition_free_k", False))
    admitted, retained = _admitted(evaluator, outcomes, retained)
    tested = _Tested(admitted, retained, scalars, lam, c3)
    if selected == TRIAL_SET_V2 and not enumerated:
        found = _claim_v2(evaluator, temperature, pressure, tested)
    else:
        found = _claim_v1(evaluator, tested)
    witness, tm_min, minima, (result, claim, reason, cubic), extra = found
    claim, limitation = _pass_claim(evaluator, result, claim, exhaustive)
    near = tm_min is not None and abs(tm_min) <= NEAR_BAND[1]
    if starts is not None:
        reported = "test-double"
    else:
        reported = TRIAL_SET_SCALAR if one_component else selected
    return TangentPlaneReport(
        result=result,
        claim_level=claim,
        witness=witness,
        trial_set=reported,
        reason=reason,
        near_threshold=near,
        tm_min=tm_min,
        limitation=limitation,
        trials=tuple(outcomes),
        solids=tuple(solids),
        minima=tuple(minima),
        iota=min((m.tm for m in minima), default=None),
        lambda_min=lam,
        c3=cubic,
        records=(*records, *extra),
        retained=tuple(retained),
    )


def _scalar_models(
    evaluator: PhaseModelEvaluator,
    models: Sequence[str],
    on: NDArray[np.bool_],
    one_component: bool,
) -> dict[str, str]:
    """The models of `models` that take the scalar test at a point with support `on`, each with its
    component. At a one-component point every model takes `enumerate_roots`' scalar outcomes
    already; the narrow-support rule (`scalar_component`) applies at several components only, so a
    model confined only by an adsorbed phase's sorbent keeps today's path (DECISION
    F5-WO2b-2-4)."""
    components = {
        m: pure_component(m) if one_component else scalar_component(evaluator, m, on)
        for m in models
    }
    return {m: component for m, component in components.items() if component is not None}


def _scalar_tests(
    evaluator: PhaseModelEvaluator,
    temperature: float,
    pressure: float,
    plane: ReferencePlane,
    models: Sequence[tuple[str, str]],
) -> tuple[list[tuple[str, float]], list[tuple[float, Witness]], list[TrialOutcome]]:
    """The scalar test of each (model, component k) of `models` with k in the support: (model,
    tm*) for the report, the answered tests as witness candidates, and the unanswered ones. A
    model with no present root on pure k (a liquid above k's saturation) answers no tm*: it is a
    `refused` job (64-m), tm* +inf as an unanswered trial's, never a candidate."""
    solids: list[tuple[str, float]] = []
    scalars: list[tuple[float, Witness]] = []
    refused: list[TrialOutcome] = []
    for model, component in models:
        k = evaluator.components.index(component)
        if not plane.on[k]:
            continue
        pure = np.zeros_like(plane.z)
        pure[k] = 1.0
        unit = tuple(float(v) for v in pure)
        # a pure solid, or a one-component confined fluid on its least-Gibbs root (Q4.R8)
        solid = _solid_component(model) is not None
        trial = "pure_solid" if solid else "pure_phase"
        try:
            at = evaluate_point(evaluator, model, temperature, pressure, pure, answered=True)
        except TrialUnansweredError:
            solids.append((model, math.inf))
            refused.append(
                TrialOutcome(
                    trial=trial, model=model, w=unit, tm=math.inf, root=0, ln_v=math.nan,
                    converged=False, iterations=0, gradient=math.inf, reached=None, end="refused",
                )
            )  # fmt: skip
            continue
        tm = float(at.ln_phi[k] - plane.d[k])
        solids.append((model, tm))
        scalars.append((tm, Witness(unit, tm, trial, model, 0 if solid else at.root)))
    return solids, scalars, refused


@dataclass(frozen=True, slots=True)
class _Tested:
    """What a trial set's claim is read from: the outcomes and retained points that may decide
    (`_admitted`), the answered scalar tests as (tm*, witness), and the reference's λ_min and
    c3."""

    outcomes: Sequence[TrialOutcome]
    retained: Sequence[RetainedPoint | None]
    scalars: Sequence[tuple[float, Witness]]
    lam: float
    c3: float


type _Claim = tuple[
    Witness | None,
    float | None,
    list[TrialOutcome],
    tuple[str, str | None, str, float | None],
    tuple[str, ...],
]


def _admitted(
    evaluator: PhaseModelEvaluator,
    outcomes: Sequence[TrialOutcome],
    retained: Sequence[RetainedPoint | None],
) -> tuple[list[TrialOutcome], tuple[RetainedPoint | None, ...]]:
    """D6: the outcomes and retained witnesses that may decide the test. Without a
    `confined_exclusive` declaration, all of them; with one, a non-trivial end or a retained
    point of an unconfined model whose largest mole fraction is a declared component is no
    witness, no minimum and no score (`phase.exclusion.excluded`), and `trials` keeps it."""
    if not exclusion.declared(evaluator).any():
        return list(outcomes), tuple(retained)
    kept = [
        o
        for o in outcomes
        if o.reached is not None or not exclusion.excluded(evaluator, o.model, o.w)
    ]
    held = tuple(
        None if r is None or exclusion.excluded(evaluator, r.model, r.w) else r for r in retained
    )
    return kept, held


def _pass_claim(
    evaluator: PhaseModelEvaluator, result: str, claim: str | None, exhaustive: bool
) -> tuple[str | None, str | None]:
    """A pass's claim and limitation (Q5.R4): `exact` when exhaustive, else `local` with
    `LOCAL_LIMITATION`; under D6's declaration at most `local`, with `confined_exclusion(<k>)`
    after the local limitation (DECISION F5-W5-2). Any other result keeps its claim."""
    if result != "pass":
        return claim, None
    excluded = exclusion.limitation(evaluator)
    if excluded is None:
        return (CLAIM_EXACT, None) if exhaustive else (CLAIM_LOCAL, LOCAL_LIMITATION)
    return CLAIM_LOCAL, excluded if exhaustive else f"{LOCAL_LIMITATION}; {excluded}"


def _distinct(evaluator: PhaseModelEvaluator, ends: Sequence[TrialOutcome]) -> list[TrialOutcome]:
    """The distinct outcomes of `ends` (one per model, composition within τ_comp and, under
    FLUID, ln v within τ_comp; the first by generator order)."""
    minima: list[TrialOutcome] = []
    for outcome in ends:
        if not any(
            m.model == outcome.model
            and float(np.max(np.abs(m.composition - outcome.composition))) <= TAU_COMP
            and (evaluator.fluid_model != "single" or abs(m.ln_v - outcome.ln_v) <= TAU_COMP)
            for m in minima
        ):
            minima.append(outcome)
    return minima


def _near(lam: float, c3: float) -> tuple[str, str | None, str, float | None]:
    """Q5.R4's `unsupported` (claim and limitation filled by the caller)."""
    return "unsupported", None, "near_critical" if abs(c3) < TAU_CRIT else "near_spinodal", c3


def _least_witness(candidates: Sequence[tuple[float, Witness]]) -> Witness | None:
    """The witness: of the candidates below −τ_tm the least, the first of equals in their order
    (generator or job order, then the scalar tests)."""
    witness = None
    for tm, item in candidates:
        if tm < -TAU_TM and (witness is None or tm < witness.tm):
            witness = item
    return witness


def _claim_v1(evaluator: PhaseModelEvaluator, tested: _Tested) -> _Claim:
    """`F5-trials-v1`'s witness, tm_min, minima and (result, claim, reason, c3) (module
    docstring, "C > 1"): unchanged from F5-W1."""
    # an unanswered trial (tm = +inf, `trials.UNANSWERED`) is no witness and no minimum
    answered = [o for o in tested.outcomes if o.tm != math.inf]
    found = [o for o in answered if o.reached is None]
    candidates: list[tuple[float, Witness]] = [
        (o.tm, Witness(o.w, o.tm, o.trial, o.model, o.root, o.evaluation)) for o in found
    ]
    candidates.extend(tested.scalars)
    tm_min = min((tm for tm, _ in candidates), default=None)
    witness = _least_witness(candidates)
    minima = _distinct(evaluator, found)
    if witness is not None:
        decided: tuple[str, str | None, str, float | None] = ("fail", None, "witness", None)
    elif answered and not found and tested.lam < TAU_SPIN:
        decided = _near(tested.lam, tested.c3)
    else:
        decided = ("pass", None, "stable", None)
    return witness, tm_min, minima, decided, ()


def _claim_v2(
    evaluator: PhaseModelEvaluator, temperature: float, pressure: float, tested: _Tested
) -> _Claim:
    """`F5-trials-v2`'s witness, tm_min, minima and (result, claim, reason, c3) with the
    claim's record (module docstring, 64-m and 64-n)."""
    outcomes = tested.outcomes
    candidates: list[tuple[float, Witness]] = [
        (r.tm, Witness(r.w, r.tm, r.trial, r.model, r.root, r.evaluation, r.terminal))
        for r in tested.retained
        if r is not None
    ]
    candidates.extend(tested.scalars)
    witness = _least_witness(candidates)
    stationary = [o for o in outcomes if o.end == "stationary"]
    scores = [o.tm for o in stationary] + [tm for tm, _ in tested.scalars]
    if witness is not None:
        scores.append(witness.tm)
    tm_min = min(scores, default=None)
    minima = _distinct(evaluator, stationary)
    v1_answered = [o for o in outcomes if o.trial != IDEAL_VAPOUR and o.end != "refused"]
    unfinished = _unfinished(outcomes, f"({temperature!r}, {pressure!r})")
    extra: tuple[str, ...] = ()
    if witness is not None:
        decided: tuple[str, str | None, str, float | None] = ("fail", None, "witness", None)
    elif v1_answered and all(o.end == "trivial" for o in v1_answered) and tested.lam < TAU_SPIN:
        decided = _near(tested.lam, tested.c3)
    elif unfinished is not None:
        reason, record = unfinished
        decided = ("unsupported", CLAIM_INCONCLUSIVE, reason, None)
        extra = (record,)
    else:
        decided = ("pass", None, "stable", None)
    return witness, tm_min, minima, decided, extra


def _unfinished(outcomes: Sequence[TrialOutcome], point: str) -> tuple[str, str] | None:
    """64-m's reason and record of a search that cannot pass at `point`: `trial_search_incomplete`
    for the first job that ended `capped` or `nonfinite`, else `trial_search_refused` for the
    first model with every job `refused`; `None` for a finished search."""
    for o in outcomes:
        if o.end in ("capped", "nonfinite"):
            reason = "trial_search_incomplete"
            return reason, f"{reason}({point}, {o.model}: {o.trial}, {o.gradient!r})"
    for model in dict.fromkeys(o.model for o in outcomes):
        if all(o.end == "refused" for o in outcomes if o.model == model):
            return "trial_search_refused", f"trial_search_refused({point}, {model})"
    return None


def within_tau_beta(report: TangentPlaneReport) -> TangentPlaneReport:
    """A `fail` whose witness lies below τ_β (D1; LINE07-X08 round 3, ruling 2) as the `pass` it
    closes on: reason `within_tau_beta`, claim `local`, no witness; every other field as tested,
    `tm_min` (the witness's tm*) included."""
    return replace(
        report,
        result="pass",
        reason="within_tau_beta",
        witness=None,
        claim_level=CLAIM_LOCAL,
        limitation=LOCAL_LIMITATION,
    )
