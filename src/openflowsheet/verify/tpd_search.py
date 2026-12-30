"""The verifier's tangent-plane search on a claimed state (ADR 0081 D4.1, D6's scan; VS1).

An independent implementation: it imports nothing of `openflowsheet.phase` (pinned by
`tests/f5/test_vs1_tpd_search.py`, E-VS1-9.4). It applies ADR 0064 Amendment 5's rules (64-l
items 1, 2 and 4; 64-m; 64-n's `tm_min`) in its own code, on a **superset of the solver's jobs
with no skip rule** (64-l item 3 is not applied; DECISION LINE07-STAB1-skip), on a fresh
phase-model face (`methods.phase_model`).

**Plane.** d_i = ln x_i + ln φ_i(x) of the reference phase (the first active phase whose support
holds the point's) on its claimed root, over its support (x_i > 0). Q5.R1's

    tm*(W) = 1 + Σ_i W_i (ln W_i + ln φ_i(W) − d_i − 1)

over the support with W_i > 0 (a zero W_i contributes its limit 0).

**Jobs**, in this order (ties by it), each on every candidate fluid model (FLUID of a `single`
method; the unconfined fluid models of a `split` one): for each active phase j in signature order,
base b = x_j: `as_is[<label>]` (W = b), `wilson_vapour[<label>]` (b·K), `wilson_liquid[<label>]`
(b/K); then the `bases` a caller adds (the audit's z, D6) the same way; then `near_pure[<c>]` per
support component (others 1e-10); then `pure_phase[<c>]`, the scalar test (one evaluation at the
unit vector of c, tm* = ln φ_c − d_c), for each fluid model whose declared support meets the
point's in c alone (DECISION VS1-WO1-3; every one-component confined model, F5 review M-2) and for
each pure solid `SOLID(<c>[,<form>])` with c in the support (the solver's final test runs it, ADR
0081 D7; STAB1 review should-fix 1); then
`ideal_vapour` (W = exp(d) on the support) on a `single` model whose face has R ≥ 2 roots and no
composition-free K. Every job but `ideal_vapour` takes
ln φ on the least-Gibbs present root at every evaluation (the envelope); `ideal_vapour` runs on
the largest present root. K is ADR 0064 D2's: `saturation_pressures(T)/P`, else composition-free
φ^L/φ^V, else Wilson's from `critical_constants`, else the Wilson jobs are skipped and recorded.
Jobs merge (run once, reported under each id) only when identical in model, root policy and start
W bitwise. On a face whose class declares `batch_exact = True` (a call at N points is N one-point
calls bitwise) the jobs advance together, one face call per round of a model (`_ends`, this
module's own driver; `docs/design/D08-scale.md` §5.2 item 8); else each runs to its end in turn.
The results, the evaluation counts and the caps are the same.

**Minimiser** (ADR 0064 D2's, in Michelsen's α = 2√W): `SUBSTITUTIONS` successive substitutions
ln W ← d − ln φ(W), then Newton on √W ⊙ G, G = ln W + ln φ(W) − d, Hessian
I + √(W_i W_j) ∂ln φ_i/∂W_j + diag(G)/2 shifted to positive definite where it is not, a halving
line search on tm* (accepted outright once max|∇| < 1e-6), until max|∇| ≤ 1e-12, at most
`NEWTON_STEPS` steps and at most `EVALUATIONS` face evaluations per job, a line-search point
counting (D4.1's evaluation budget; DECISION VS1-WO1-1). The terminal point is the last point
evaluated.

**End classes** (64-l, the first that applies): `refused` (an iterate had no present root, no
terminal point), `nonfinite`, `trivial` (normalised W within τ_comp of an active phase of the same
model and, under FLUID, |Δ ln v| ≤ τ_comp, on the reporting root), `superseded` (`ideal_vapour`
converged where its held root is not the least-Gibbs), `stationary`, `capped`. The **reporting
root** of a point is its least-Gibbs present root from the same face evaluation. **Retention:**
every evaluation is scored on its reporting root and retained when non-trivial there with
tm* < −τ_tm; a job's witness is its terminal point if retained, else its least retained point
(ties by evaluation order); the search's witness is the least over the jobs (ties by job order).

**Result** (D4.1), the first that applies: `fail` iff a witness is retained, value its score;
`unsupported` `near_critical` / `near_spinodal` when every answered job but `ideal_vapour` ended
`trivial` and λ_min of B = I + √(x_i x_j) ∂ln φ_i/∂n_j at the reference is below τ_spin (|c3| below
τ_crit names `near_critical`; ADR 0064 D7, Q5.R4); `unsupported` `tpd_unconverged(<job>)` iff a job
ended `capped` or `nonfinite`; `unsupported` `tpd_unanswered(<model>)` iff a candidate model has no
answered job; else `pass`, value the least tm* over the `stationary` ends (`None` without one).

**The scan** (D6, `audit.scan`): at a binary support, tm(w) = Σ_i w_i (ln w_i + ln φ_i(w) − d_i)
at the 961 compositions u = ln(w_1/w_2) ∈ {m/2 : 41 ≤ |m| ≤ 320} ∪ {k/10 : |k| ≤ 200} on every
candidate model, on the least-Gibbs present root at w; fail iff a grid point has tm < −τ_tm.

**`confined_exclusive`** (ADR 0064 D6; `verify.confined_exclusive`): for a component k the face
declares, `near_pure[<k>]` is not run on an unconfined model; no evaluation there led by k is
retained, a converged non-trivial end led by k has the class `excluded` (kept in `ends`, no
minimum), and a grid point led by k is counted in `ScanResult.excluded` alone. Without a
declaration nothing changes.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Generator, Mapping, Sequence
from dataclasses import dataclass, replace
from functools import partial
from operator import itemgetter
from typing import Final, NamedTuple

import numpy as np
from numpy.typing import NDArray

from openflowsheet.methods.phase_model import PhaseModelEvaluator, PhaseModelValues
from openflowsheet.verify.confined_exclusive import barred, confined, omitted

__all__ = [
    "EVALUATIONS",
    "NEWTON_STEPS",
    "SUBSTITUTIONS",
    "TAU_TM",
    "ClaimedPhase",
    "JobEnd",
    "ScanResult",
    "SearchResult",
    "WitnessRecord",
    "scan",
    "scan_grid",
    "search_jobs",
    "tpd_search",
]

type Array = NDArray[np.float64]
#: One job: it yields the W it wants evaluated and receives the face's one-point answer there.
type _Steps = Generator[Array, PhaseModelValues, tuple[JobEnd, WitnessRecord | None]]
#: A job: its phase model and what starts it.
type _Start = tuple[str, Callable[[], _Steps]]
#: A job of `search_jobs`: its id, phase model, root policy and start W.
type _Planned = tuple[str, str, str, Array]

#: Q5.R3's τ_tm: a retained point scores below −τ_tm.
TAU_TM: Final = 1e-8
#: Q5.R3's τ_comp, in composition and, under FLUID, in ln v.
TAU_COMP: Final = 1e-6
#: D2: the minimisation's tolerance on max|∇_α tm*|.
TAU_GRADIENT: Final = 1e-12
#: Q5.R2: a near-pure start's other components.
NEAR_PURE_OTHERS: Final = 1e-10
#: The substitution stage (ADR 0064 D2's five, within D4.1's at most 30; DECISION VS1-WO1-1).
SUBSTITUTIONS: Final = 5
#: D4.1: at most 30 Newton steps and at most 60 face evaluations per job.
NEWTON_STEPS: Final = 30
EVALUATIONS: Final = 60
#: Q5.R4: λ_min below τ_spin with every job trivial is `unsupported`; |c3| < τ_crit names it.
TAU_SPIN: Final = 1e-4
TAU_CRIT: Final = 1e-2
IDEAL_VAPOUR: Final = "ideal_vapour"
#: D2's record of skipped Wilson jobs (the solver's text, restated).
WILSON_SKIPPED: Final = "wilson generators skipped: no K source"
_WILSON: Final = 5.373
FLUID: Final = "FLUID"


@dataclass(frozen=True, slots=True)
class ClaimedPhase:
    """An active phase of the claim: its label, phase model, root on the face and composition
    (amounts in the face's component order, any scale)."""

    label: str
    model: str
    root: int
    x: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class JobEnd:
    """One job's terminal data (64-l): W (unnormalised, the face's order), tm* and the reporting
    root there, convergence, the class, the face evaluations it made and, for a trivial end, the
    active phase it reached."""

    job: str
    model: str
    w: tuple[float, ...]
    tm: float
    root: int
    converged: bool
    gradient: float
    evaluations: int
    end: str
    reached: int | None = None


@dataclass(frozen=True, slots=True)
class WitnessRecord:
    """64-l's witness record: the job, the evaluation index (0: the start), W, its reporting
    root, its score (tm* there) and whether W is the job's terminal point."""

    job: str
    model: str
    evaluation: int
    w: tuple[float, ...]
    root: int
    tm: float
    terminal: bool


@dataclass(frozen=True, slots=True)
class SearchResult:
    """The search on one claim: the row's result, reason and value; the witness; per job (in job
    order) its id, end and witness record; the records; the merges and the face evaluations."""

    result: str
    reason: str
    value: float | None
    witness: WitnessRecord | None
    ends: tuple[JobEnd, ...]
    witnesses: tuple[WitnessRecord | None, ...]
    records: tuple[str, ...]
    merged: int
    evaluations: int

    @property
    def jobs(self) -> tuple[str, ...]:
        return tuple(end.job for end in self.ends)


@dataclass(frozen=True, slots=True)
class _Point:
    """One model at one W from one face evaluation: ln φ and ∂ln φ/∂n on the root the job runs
    on, the reporting root's ln φ, root index and ln v, and the face's root count."""

    ln_phi: Array
    d_ln_phi: Array
    report_ln_phi: Array
    report_root: int
    report_ln_v: float
    run_root: int
    roots: int


class _RefusedError(Exception):
    """An iterate at which the model has no present root (Q5.R5)."""

    def __init__(self, w: Array) -> None:
        super().__init__("no present root at a trial iterate")
        self.w = w


def _least_gibbs(values: PhaseModelValues, n: Array) -> int:
    """The least Σ n_i ln φ_i over the present roots (n_i > 0 only)."""
    ln_phi = values.ln_phi.value[:, 0, :]
    weights = np.where(n > 0.0, n, 0.0)
    gibbs = np.where(values.present[:, 0], np.nansum(ln_phi * weights, axis=1), np.inf)
    return int(np.argmin(gibbs))


def _ln_v(values: PhaseModelValues, root: int) -> float:
    with np.errstate(divide="ignore", invalid="ignore"):
        return float(np.log(values.v.value[root, 0]))


def _evaluate(
    face: PhaseModelEvaluator, model: str, t: float, p: float, n: Array
) -> PhaseModelValues:
    return face.evaluate(model, np.array([t]), np.array([p]), np.asarray(n, dtype=float)[None])


def _tm(w: Array, ln_phi: Array, d: Array, on: NDArray[np.bool_]) -> float:
    """Q5.R1's tm* over the support, a zero W_i contributing its limit 0."""
    total = 1.0
    for i in np.flatnonzero(on):
        if w[i] > 0.0:
            total += float(w[i] * (math.log(w[i]) + ln_phi[i] - d[i] - 1.0))
        elif not w[i] == 0.0:
            return math.nan
    return total


def scan_grid() -> Array:
    """D6's 961 logit points u in ascending order."""
    coarse = [m / 2.0 for m in range(-320, -40)]
    fine = [k / 10.0 for k in range(-200, 201)]
    return np.array([*coarse, *fine, *(-u for u in reversed(coarse))])


@dataclass(frozen=True, slots=True)
class ScanResult:
    """D6's scan: the result (`fail`, `pass` or `not_applicable`), the least grid tm, its u and
    model, and per model (least tm, its u, the grid witnesses, the unanswered grid points);
    `excluded` the answered grid points ADR 0064 D6 bars as witnesses (out of the other counts)."""

    result: str
    value: float | None
    u: float | None
    model: str | None
    by_model: Mapping[str, tuple[float | None, float | None, int, int]]
    excluded: int = 0


class _Plane(NamedTuple):
    """The reference's plane: its normalised composition x, d over its support, the support and
    its face evaluation."""

    x: Array
    d: Array
    on: NDArray[np.bool_]
    values: PhaseModelValues


def _plane(face: PhaseModelEvaluator, t: float, p: float, reference: ClaimedPhase) -> _Plane:
    x = np.asarray(reference.x, dtype=float)
    x = x / x.sum()
    on = x > 0.0
    values = _evaluate(face, reference.model, t, p, x)
    ln_phi = values.ln_phi.value[reference.root, 0]
    d = np.where(on, np.log(np.where(on, x, 1.0)) + ln_phi, 0.0)
    return _Plane(x, d, on, values)


def _candidates(face: PhaseModelEvaluator) -> tuple[str, ...]:
    """The candidate fluid models: FLUID of a `single` face, else the unconfined fluid models."""
    if face.fluid_model == "single":
        return (FLUID,)
    return tuple(m for m in face.phase_models if "(" not in m and not m.startswith("SOLID"))


def _solid(face: PhaseModelEvaluator, model: str, on: NDArray[np.bool_]) -> int | None:
    """The support component of a pure solid `SOLID(<c>[,<form>])` (its scalar test, as in
    the solver's final test, ADR 0064 D2), else `None` (not a solid, or c outside the support)."""
    if not (model.startswith("SOLID(") and model.endswith(")")):
        return None
    component = model[len("SOLID(") : -1].partition(",")[0]
    if component not in face.components:
        return None
    k = face.components.index(component)
    return k if bool(on[k]) else None


def _narrow(face: PhaseModelEvaluator, model: str, on: NDArray[np.bool_]) -> int | None:
    """The one component in which `model`'s declared proper support (Q4.R8, the face's
    `supports`) meets the point's, else `None` (DECISION VS1-WO1-3: such a model takes the
    scalar test, as in the solver, F5-WO2b design note 5.3)."""
    declared = getattr(face, "supports", None)
    support = None if declared is None else declared.get(model)
    if support is None or set(face.components) <= set(support):
        return None
    met = [i for i, c in enumerate(face.components) if on[i] and c in support]
    return met[0] if len(met) == 1 else None


def scan(
    face: PhaseModelEvaluator,
    temperature: float,
    pressure: float,
    reference: ClaimedPhase,
    models: Sequence[str] | None = None,
) -> ScanResult:
    """D6's scan against `reference`'s plane on `models` (default: every candidate fluid
    model; module docstring)."""
    models = _candidates(face) if models is None else tuple(models)
    _, d, on, _ = _plane(face, temperature, pressure, reference)
    support = np.flatnonzero(on)
    if support.size != 2:
        return ScanResult("not_applicable", None, None, None, {})
    u = scan_grid()
    points = u.size
    n = np.zeros((points, on.size))
    n[:, support[0]] = 1.0 / (1.0 + np.exp(-u))
    n[:, support[1]] = 1.0 / (1.0 + np.exp(u))
    t, p = np.full(points, temperature), np.full(points, pressure)
    by_model: dict[str, tuple[float | None, float | None, int, int]] = {}
    lowest: list[tuple[float, float, str]] = []
    excluded = 0
    for model in models:
        ln_phi, answered = _on_least_roots(face.evaluate(model, t, p, n), n)
        out = answered & barred(face, model, n)
        excluded += int(np.count_nonzero(out))
        tms = [
            (_grid_tm(n[k], ln_phi[k], d, support), float(u[k]))
            for k in np.flatnonzero(answered & ~out)
        ]
        witnesses = sum(tm < -TAU_TM for tm, _ in tms)
        unanswered = int(points - np.count_nonzero(answered))
        if tms:
            least, at_u = min(tms, key=itemgetter(0))  # the first least in the grid's order
            by_model[model] = (least, at_u, witnesses, unanswered)
            lowest.append((least, at_u, model))
        else:
            by_model[model] = (None, None, witnesses, unanswered)
    result = "fail" if any(v[2] for v in by_model.values()) else "pass"
    if not lowest:
        return ScanResult(result, None, None, None, by_model, excluded)
    return ScanResult(result, *min(lowest, key=itemgetter(0)), by_model, excluded)


def _on_least_roots(values: PhaseModelValues, n: Array) -> tuple[Array, NDArray[np.bool_]]:
    """At each grid point of `n` (N, C): ln φ on its least-Gibbs present root, and whether it has
    a present root."""
    ln_phi = values.ln_phi.value  # (R, N, C)
    gibbs = np.where(values.present, np.nansum(ln_phi * n[None], axis=2), np.inf)
    root, points = np.argmin(gibbs, axis=0), np.arange(len(n))
    return ln_phi[root, points], values.present[root, points]


def _grid_tm(w: Array, ln_phi: Array, d: Array, support: NDArray[np.intp]) -> float:
    """D6's tm(w) at one grid point (module docstring)."""
    return float(sum(w[i] * (math.log(w[i]) + ln_phi[i] - d[i]) for i in support))


def _k_values(
    face: PhaseModelEvaluator, t: float, p: float, x: Array, on: NDArray[np.bool_]
) -> tuple[Array | None, int]:
    """ADR 0064 D2's K sources in order, or `None` (the Wilson jobs skipped), and the face
    evaluations it made."""
    psat = getattr(face, "saturation_pressures", None)
    if psat is not None:
        return np.asarray(psat(t), dtype=float) / p, 0
    models = face.phase_models
    if getattr(face, "composition_free_k", False) and {"VAPOR", "LIQUID"} <= set(models):
        z = np.where(on, x, 0.0)
        liquid = _evaluate(face, "LIQUID", t, p, z)
        vapour = _evaluate(face, "VAPOR", t, p, z)
        return np.exp(
            liquid.ln_phi.value[_least_gibbs(liquid, z), 0]
            - vapour.ln_phi.value[_least_gibbs(vapour, z), 0]
        ), 2
    critical = getattr(face, "critical_constants", None)
    if critical is not None:
        tc, pc, omega = (np.asarray(part, dtype=float) for part in critical)
        return (pc / p) * np.exp(_WILSON * (1.0 + omega) * (1.0 - tc / t)), 0
    return None, 0


def search_jobs(
    face: PhaseModelEvaluator,
    temperature: float,
    pressure: float,
    phases: Sequence[ClaimedPhase],
    reference: int,
    *,
    bases: Sequence[tuple[str, tuple[float, ...]]] = (),
) -> tuple[list[tuple[str, str, str, Array]], tuple[str, ...]]:
    """D4.1's jobs (module docstring) as (id, model, root policy, start W) in job order, and the
    records (the Wilson jobs' skip)."""
    plane = _plane(face, temperature, pressure, phases[reference])
    k, _ = _k_values(face, temperature, pressure, plane.x, plane.on)
    return _jobs(face, phases, bases, plane, k)


def _jobs(
    face: PhaseModelEvaluator,
    phases: Sequence[ClaimedPhase],
    bases: Sequence[tuple[str, tuple[float, ...]]],
    plane: _Plane,
    k: Array | None,
) -> tuple[list[_Planned], tuple[str, ...]]:
    """`search_jobs` with the plane and the K values (`None`: no Wilson jobs) already read."""
    on = plane.on
    narrow = {m: _narrow(face, m, on) for m in _candidates(face)}
    models = [m for m, only in narrow.items() if only is None]
    claimed = [(phase.label, phase.x) for phase in phases]
    starts = [*_base_starts([*claimed, *bases], on, k), *_near_pure_starts(face, on)]
    near_pure = {f"near_pure[{c}]": c for c in face.components}
    jobs = [
        (name, model, "envelope", start)
        for name, start in starts
        for model in models
        if not omitted(face, model, near_pure.get(name))
    ]
    jobs += _pure_jobs(face, narrow, on)
    if (
        face.fluid_model == "single"
        and not getattr(face, "composition_free_k", False)
        and int(plane.values.present.shape[0]) >= 2
    ):
        start = np.where(on, np.exp(np.where(on, plane.d, 0.0)), 0.0)
        jobs += [(IDEAL_VAPOUR, model, "held", start) for model in models]
    return jobs, (() if k is not None else (WILSON_SKIPPED,))


def _base_starts(
    bases: Sequence[tuple[str, tuple[float, ...]]], on: NDArray[np.bool_], k: Array | None
) -> list[tuple[str, Array]]:
    """The starts from each base (label, amounts): `as_is` and, with a K source, the two Wilson
    starts."""
    starts: list[tuple[str, Array]] = []
    for name, amounts in bases:
        b = np.asarray(amounts, dtype=float)
        # a claimed amount below zero (the `amounts` row fails it) starts the job at 0.0
        b = np.where(on, np.maximum(b / b.sum(), 0.0), 0.0)
        starts.append((f"as_is[{name}]", b))
        if k is not None:
            starts.append((f"wilson_vapour[{name}]", np.where(on, b * k, 0.0)))
            starts.append((f"wilson_liquid[{name}]", np.where(on, b / k, 0.0)))
    return starts


def _near_pure_starts(face: PhaseModelEvaluator, on: NDArray[np.bool_]) -> list[tuple[str, Array]]:
    """`near_pure[<c>]` per support component, the others at 1e-10."""
    starts: list[tuple[str, Array]] = []
    for i, component in enumerate(face.components):
        if on[i]:
            start = np.where(on, NEAR_PURE_OTHERS, 0.0)
            start[i] = 1.0
            starts.append((f"near_pure[{component}]", start))
    return starts


def _pure_jobs(
    face: PhaseModelEvaluator, narrow: Mapping[str, int | None], on: NDArray[np.bool_]
) -> list[_Planned]:
    """The scalar tests `pure_phase[<c>]`: the `narrow` fluid models, every other fluid model
    confined to one component (ADR 0064 D2), then the pure solids."""
    solids = {m: _solid(face, m, on) for m in face.phase_models}
    others = [(m, i) for m, i in confined(face) if on[i] and m not in narrow]
    scalar = [*narrow.items(), *others, *solids.items()]
    units = np.eye(on.size)
    return [
        (f"pure_phase[{face.components[i]}]", model, "pure", units[i])
        for model, i in scalar
        if i is not None
    ]


@dataclass(frozen=True, slots=True)
class _Claim:
    """The tested claim, which every job and the judgment read: the face, (T, P), the reference
    phase with its plane, and each active phase as (model, x normalised, ln v) for triviality."""

    face: PhaseModelEvaluator
    temperature: float
    pressure: float
    reference: ClaimedPhase
    plane: _Plane
    active: Sequence[tuple[str, Array, float]]


def tpd_search(
    face: PhaseModelEvaluator,
    temperature: float,
    pressure: float,
    phases: Sequence[ClaimedPhase],
    reference: int,
    *,
    bases: Sequence[tuple[str, tuple[float, ...]]] = (),
    drop: Sequence[str] = (),
    limits: Mapping[str, tuple[int, int, int]] | None = None,
) -> SearchResult:
    """D4.1's search on the claim `phases` (signature order) against the plane of
    `phases[reference]` (module docstring). Test seams: `bases` adds bases after the phases'
    (the audit's z); `drop` removes the jobs whose id is listed (E-VS1-6.1, 6.5); `limits` sets a
    job's (substitutions, Newton steps, evaluations) by id (E-VS1-6.6, 6.8)."""
    ref = phases[reference]
    plane = _plane(face, temperature, pressure, ref)
    active: list[tuple[str, Array, float]] = []
    for phase in phases:
        xp = np.asarray(phase.x, dtype=float)
        at = (
            plane.values
            if phase is ref
            else _evaluate(face, phase.model, temperature, pressure, xp / xp.sum())
        )
        active.append((phase.model, xp / xp.sum(), _ln_v(at, phase.root)))
    k, evaluations = _k_values(face, temperature, pressure, plane.x, plane.on)
    jobs, records = _jobs(face, phases, bases, plane, k)
    jobs = [job for job in jobs if job[0] not in drop]
    evaluations += len(phases)
    claim = _Claim(face, temperature, pressure, ref, plane, active)
    distinct = _distinct(claim, jobs, limits or {})
    found = dict(
        zip(distinct, _ends(face, temperature, pressure, list(distinct.values())), strict=True)
    )
    evaluations += sum(end.evaluations for end, _ in found.values())
    ends: list[JobEnd] = []
    witnesses: list[WitnessRecord | None] = []
    for job in jobs:  # a merged job reports under its own id
        end, record = found[_same_job(job)]
        ends.append(replace(end, job=job[0]))
        witnesses.append(None if record is None else replace(record, job=job[0]))
    # job order; the first least wins
    witness = min((r for r in witnesses if r is not None), key=lambda r: r.tm, default=None)
    result, reason, value, judged = _judge(claim, ends, witness)
    return SearchResult(result, reason, value, witness, tuple(ends), tuple(witnesses), records,
                        len(jobs) - len(distinct), evaluations + judged)  # fmt: skip


def _distinct(
    claim: _Claim, jobs: Sequence[_Planned], limits: Mapping[str, tuple[int, int, int]]
) -> dict[tuple[str, str, bytes], _Start]:
    """The jobs to run, by what they run (`_same_job`): the first in job order of those that are
    the same, with its own (substitutions, Newton steps, evaluations)."""
    distinct: dict[tuple[str, str, bytes], _Start] = {}
    for job in jobs:
        key = _same_job(job)
        if key in distinct:
            continue
        name, model, policy, _ = job
        steps = (SUBSTITUTIONS, NEWTON_STEPS, EVALUATIONS) if policy != "pure" else (0, 0, 1)
        distinct[key] = (model, partial(_job, claim, job, limits.get(name, steps)))
    return distinct


def _same_job(job: _Planned) -> tuple[str, str, bytes]:
    """What two jobs that merge share: the model, the root policy and the start's bits."""
    _, model, policy, start = job
    return model, policy, start.tobytes()


def _ends(
    face: PhaseModelEvaluator, t: float, p: float, jobs: Sequence[_Start]
) -> list[tuple[JobEnd, WitnessRecord | None]]:
    """Every job to its end: together where the face declares `batch_exact`, else in turn (module
    docstring). An exception met together is met again in turn, so the first in job order is
    raised."""
    if getattr(type(face), "batch_exact", False) is True:
        try:
            return _together(face, t, p, jobs)
        except Exception:  # noqa: BLE001 - raised below, in turn
            pass
    return [end for job in jobs for end in _together(face, t, p, [job])]


def _together(
    face: PhaseModelEvaluator, t: float, p: float, jobs: Sequence[_Start]
) -> list[tuple[JobEnd, WitnessRecord | None]]:
    """The jobs round by round, one face call per round and model."""
    steps = [start() for _, start in jobs]
    ends: dict[int, tuple[JobEnd, WitnessRecord | None]] = {}
    pending = {job: next(asked) for job, asked in enumerate(steps)}
    while pending:
        model = jobs[min(pending)][0]
        asking = [job for job in pending if jobs[job][0] == model]
        amounts = np.stack([pending[job] for job in asking])
        values = face.evaluate(model, np.full(len(asking), t), np.full(len(asking), p), amounts)
        for at, job in enumerate(asking):
            try:
                pending[job] = steps[job].send(values if len(asking) == 1 else values.point(at))
            except StopIteration as end:
                ends[job] = end.value
                del pending[job]
    return [ends[job] for job in range(len(jobs))]


def _job(claim: _Claim, job: _Planned, steps: tuple[int, int, int]) -> _Steps:
    """One job as a generator over the face's answers at the W it yields: its terminal data and
    its witness record (module docstring)."""
    return _JobRun(claim, job).run(*steps)


class _JobRun:
    """One run of one job on the claim: the evaluations it has made, the last with its W, and
    its least retained point so far. The claim's face is read for ADR 0064 D6's declaration
    only."""

    def __init__(self, claim: _Claim, job: _Planned) -> None:
        self.claim = claim
        self.name, self.model, self.policy, self.start = job
        self.evaluations = 0
        self.last: list[tuple[Array, _Point]] = []
        self.best: WitnessRecord | None = None

    def run(self, substitutions: int, newton: int, cap: int) -> _Steps:
        """The minimisation from the start, ended by the evaluation cap `cap` on its last point."""
        plane = self.claim.plane
        search = _minimise(plane.d, plane.on, self.start, substitutions, newton)
        try:
            n = next(search)
            while self.evaluations < cap:
                values = yield n
                n = search.send(self._answered(n, values))
        except StopIteration:
            pass
        except _RefusedError as refused:
            end = JobEnd(self.name, self.model, tuple(float(v) for v in refused.w), math.inf, 0,
                         False, math.inf, self.evaluations, "refused")  # fmt: skip
            return end, self.best
        return self._ended(*self.last[-1])

    def _answered(self, n: Array, values: PhaseModelValues) -> _Point:
        """The face's answer at `n` as the job's point: counted, kept as its last, and retained
        when it scores below its least retained point. Raises `_RefusedError`."""
        index = self.evaluations
        self.evaluations += 1
        present = values.present[:, 0]
        if not bool(present.any()):
            raise _RefusedError(np.array(n, dtype=float))
        report = _least_gibbs(values, n)
        run = int(np.flatnonzero(present)[-1]) if self.policy == "held" else report
        point = _Point(
            values.ln_phi.value[run, 0].copy(),
            values.ln_phi.d_n[run, 0].copy(),
            values.ln_phi.value[report, 0].copy(),
            report,
            _ln_v(values, report),
            run,
            int(present.shape[0]),
        )
        w = np.array(n, dtype=float)
        self.last = [(w, point)]
        tm = self._score(w, point)
        if tm is not None and (self.best is None or tm < self.best.tm):
            self.best = WitnessRecord(self.name, self.model, index, tuple(float(v) for v in w),
                                      report, tm, False)  # fmt: skip
        return point

    def _score(self, w: Array, point: _Point) -> float | None:
        """tm* at W on its reporting root where W is retained there, else `None`."""
        if not bool(np.isfinite(w / w.sum()).all()):
            return None
        if self._reached(w, point) is not None or barred(self.claim.face, self.model, w)[0]:
            return None  # trivial, or ADR 0064 D6
        tm = _tm(w, point.report_ln_phi, self.claim.plane.d, self.claim.plane.on)
        return tm if math.isfinite(tm) and tm < -TAU_TM else None

    def _reached(self, w: Array, point: _Point) -> int | None:
        """Q5.R3: the first active phase of the job's model within τ_comp of W (and, under FLUID,
        in ln v). The scalar test (`pure`) has no triviality, as in the solver: its tm* at an
        active phase is that phase's ln f against the plane's."""
        if self.policy == "pure":
            return None
        single = self.claim.face.fluid_model == "single"
        composition = w / w.sum()
        for index, (active_model, x, active_ln_v) in enumerate(self.claim.active):
            if active_model != self.model or float(np.max(np.abs(composition - x))) > TAU_COMP:
                continue
            if single and abs(point.report_ln_v - active_ln_v) > TAU_COMP:
                continue
            return index
        return None

    def _ended(self, w: Array, point: _Point) -> tuple[JobEnd, WitnessRecord | None]:
        """The terminal data at the last point, and the witness: that point if retained, else the
        least retained one."""
        _, d, on, _ = self.claim.plane
        if self.policy == "pure":  # the scalar test: one composition, exhaustive by construction
            gradient = 0.0
        else:
            idx = np.flatnonzero(on)
            with np.errstate(divide="ignore", invalid="ignore"):
                gradient = float(
                    np.max(np.abs(np.sqrt(w[idx]) * (np.log(w[idx]) + point.ln_phi[idx] - d[idx])))
                )
        reached = self._reached(w, point)
        tm = _tm(w, point.report_ln_phi, d, on)
        cls = self._class(w, point, (tm, gradient), reached is not None)
        end = JobEnd(self.name, self.model, tuple(float(v) for v in w), tm, point.report_root,
                     gradient <= TAU_GRADIENT, gradient, self.evaluations, cls,
                     reached)  # fmt: skip
        terminal = self._score(w, point)
        if terminal is None:
            return end, self.best
        return end, WitnessRecord(self.name, self.model, self.evaluations - 1, end.w,
                                  point.report_root, terminal, True)  # fmt: skip

    def _class(self, w: Array, point: _Point, scores: tuple[float, float], trivial: bool) -> str:
        """The class of the terminal point W with (tm*, gradient) `scores` (module docstring);
        a converged non-trivial end ADR 0064 D6 bars as a witness is `excluded`."""
        if not (all(map(math.isfinite, scores)) and bool(np.isfinite(w / w.sum()).all())):
            return "nonfinite"
        if trivial:
            return "trivial"
        if scores[1] > TAU_GRADIENT:
            return "capped"
        if barred(self.claim.face, self.model, w)[0]:
            return "excluded"
        return "superseded" if point.run_root != point.report_root else "stationary"


def _minimise(
    d: Array,
    on: NDArray[np.bool_],
    start: Array,
    substitutions: int,
    newton: int,
) -> Generator[Array, _Point]:
    """The minimisation (module docstring): it yields each W it wants evaluated and receives the
    point there (the terminal point is the last one evaluated)."""
    w = start.copy()
    point = yield w
    for _ in range(substitutions):
        w = np.where(on, np.exp(np.where(on, d - point.ln_phi, 0.0)), 0.0)
        point = yield w
    idx = np.flatnonzero(on)
    for _ in range(newton):
        wo = w[idx]
        g = np.log(wo) + point.ln_phi[idx] - d[idx]
        root_w = np.sqrt(wo)
        grad = root_w * g
        gradient = float(np.max(np.abs(grad)))
        if not gradient > TAU_GRADIENT:  # converged, or not finite (the caller classifies it)
            return
        hess = (
            np.eye(idx.size)
            + np.outer(root_w, root_w) * point.d_ln_phi[np.ix_(idx, idx)]
            + np.diag(g / 2.0)
        )
        hess = np.asarray((hess + hess.T) / 2.0, dtype=np.float64)
        lowest = float(np.linalg.eigvalsh(hess)[0])
        if lowest <= 1e-10:
            hess = hess + (1e-3 - lowest) * np.eye(idx.size)
        delta = np.linalg.solve(hess, -grad)
        alpha = 2.0 * root_w
        current = _tm(w, point.ln_phi, d, on)
        scale = 1.0
        for _ in range(30):
            trial = w.copy()
            trial[idx] = np.maximum((alpha + scale * delta) ** 2 / 4.0, 1e-300)
            trial_point = yield trial
            if gradient < 1e-6 or _tm(trial, trial_point.ln_phi, d, on) <= current:
                break
            scale /= 2.0
        w, point = trial, trial_point


def _judge(
    claim: _Claim, ends: Sequence[JobEnd], witness: WitnessRecord | None
) -> tuple[str, str, float | None, int]:
    """D4.1's result, reason and value, the first that applies (module docstring), and the face
    evaluations made for it."""
    if witness is not None:
        reason = (
            f"witness {witness.job} on {witness.model} (tm* = {witness.tm!r} "
            f"< -{TAU_TM!r}, evaluation {witness.evaluation})"
        )
        return "fail", reason, witness.tm, 0
    evaluations = 0
    answered = [e for e in ends if e.job != IDEAL_VAPOUR and e.end not in ("refused", "excluded")]
    if answered and all(e.end == "trivial" for e in answered):
        lam, c3 = _stability_matrix(claim)
        evaluations = 2
        if lam < TAU_SPIN:
            word = "near_critical" if abs(c3) < TAU_CRIT else "near_spinodal"
            return "unsupported", f"{word} (lambda_min {lam!r}, c3 {c3!r})", None, evaluations
    unfinished = _unfinished(ends)
    if unfinished is not None:
        return "unsupported", unfinished, None, evaluations
    stationary = [e.tm for e in ends if e.end == "stationary"]
    return "pass", "", min(stationary, default=None), evaluations


def _stability_matrix(claim: _Claim) -> tuple[float, float]:
    """Q5.R4's λ_min of B at the reference (n = x, Σ n = 1) and c3, the second derivative in s
    of Σ_i Δn_i ln f_i(x + sΔn) along Δn = √x ⊙ u (u the unit eigenvector of λ_min), by a
    central difference of the analytic first derivative (step 1e-4 min √x_i)."""
    x, _, on, values = claim.plane
    ref = claim.reference
    idx = np.flatnonzero(on)
    root_x = np.sqrt(x[idx])
    jac = values.ln_phi.d_n[ref.root, 0][np.ix_(idx, idx)]
    b = np.eye(idx.size) + np.outer(root_x, root_x) * jac
    eigenvalues, vectors = np.linalg.eigh((b + b.T) / 2.0)
    u = vectors[:, 0] if vectors[0, 0] >= 0.0 else -vectors[:, 0]
    dn = np.zeros_like(x)
    dn[idx] = root_x * u
    step = 1e-4 * float(np.min(root_x))

    def slope(s: float) -> float:
        n = x + s * dn
        at = _evaluate(claim.face, ref.model, claim.temperature, claim.pressure, n)
        nn = n[idx]
        ln_f = (
            np.diag(1.0 / nn) - 1.0 / float(n.sum()) + at.ln_phi.d_n[ref.root, 0][np.ix_(idx, idx)]
        )
        return float(dn[idx] @ ln_f @ dn[idx])

    return float(eigenvalues[0]), (slope(step) - slope(-step)) / (2.0 * step)


def _unfinished(ends: Sequence[JobEnd]) -> str | None:
    """The reason of an incomplete search: `tpd_unconverged` for the first job that ended `capped`
    or `nonfinite`, else `tpd_unanswered` for the first model with no answered job, else `None`."""
    for end in ends:
        if end.end in ("capped", "nonfinite"):
            return (
                f"tpd_unconverged({end.job}): {end.model} {end.end}, gradient "
                f"{end.gradient!r} after {end.evaluations} evaluations"
            )
    for model in dict.fromkeys(e.model for e in ends):
        if all(e.end == "refused" for e in ends if e.model == model):
            return f"tpd_unanswered({model})"
    return None
