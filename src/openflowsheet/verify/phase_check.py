"""The verifier's phase check (ADR 0064 D7; LINE07-slice D-S6 (5), SL-14): C = 1, and C > 1.

An independent implementation: it imports nothing of `openflowsheet.phase` (nor
`material.point_eval`, the solver's evaluation path; `tests/f5/test_phase_check_c1.py` pins it).
It asks a **fresh composition** of the method (the caller's, D-S6 (1)) for each phase at the
point's (T, P) through `evaluate_phase` and re-judges the point and its `phase_report` entry:

Its checks, each with id `phase_admissibility.<point>.<name>`, in this order:

- `signature`: the entry's labels are the point's active phases, in order, each a candidate of
  the method;
- `amounts`: every active phase's amount ≥ 0 (value: the most negative, 0.0 when none);
- `balance`: Σ_p n_p − n within the verifier's flow tolerance (`KIND_TOLERANCE["molar_flow"]`);
- `equilibrium`: at π = 2, ln f_V − ln f_L within 1e-10 (O-2; at C = 1, x = 1 and
  ln f_p = ln φ_p + ln P); at π = 1 not applicable;
- `spec`: at a PH or PS point, the spec flow minus Σ_p n_p x_p(T, P) on the method's convention
  (Ḣ or Ṡ plus Σ_c n_c Δ_c), within the caller's tolerance; at a TP point not applicable; at a
  βP point (spec `("beta", β*)`, W3 rulings §17.7) β* n − Σ_counted n_p, n the point's amounts
  summed from +0.0 in component order, counted the phases of model VAPOR on a face with a VAPOR
  model, or on a `single` face the slots whose character at the fresh evaluation (Π on the held
  root, `LIQUID_LIKE_ABOVE`) is `vapour_like`, within the caller's tolerance (the certificate's
  `KIND_TOLERANCE["molar_flow"]`); a face naming no β phase is `unsupported`;
- `stability`: the claim is `exact` (the scalar test, ADR 0064 D2), tm* = ln φ_trial − ln φ_ref
  of every inactive candidate the method answers at (T, P) is ≥ −τ_tm (Q5.R3's witness rule, W3
  rulings §19), and the entry's result agrees; a pass with a negative value is flagged
  `near_threshold` (§19.3);
- `saturation`, at a βP point with β* ∈ {0, 1} only (W3 rulings §17.7, finding S1-F1): tm* ≤
  `TAU_TM` and the trial attaining it of the incipient's character (`vapour_like` at 0,
  `liquid_like` at 1), so that with `stability` |tm*| ≤ τ_tm fixes T at saturation. At C = 1
  tm* = ln φ(other root) − ln φ(claimed root) at (T, P), the other root the face's largest
  (β* = 0) or smallest (β* = 1) present root other than the claimed (none: `fail`); at C > 1 the
  value of the `stability` row's own search (`SearchResult.value`; no second search), its
  stationary end (or witness) evaluated at its W on its root. `unsupported` when `stability` is
  (same reason), on a `split` face (its edges are refused at the opening, §17.4 item 2), or when
  no search ran or it ended at no non-trivial stationary point. On the **saturated-β route**
  (F6GAP rulings §2.4: a faceless method of one component answering `Tsat`) the claim at an edge
  holds the bulk alone; the `signature` row reads the entry's saturated pair as the claim's
  label with the incipient family re-created (VAPOR at β* = 0, LIQUID at 1), `equilibrium` has
  one phase, the `spec` row counts the VAPOR family, and `saturation` is two-sided: |tm*| ≤ τ_tm,
  tm* = ln φ_incipient − ln φ_bulk through `evaluate_phase` at the claim's (T, P) and the
  point's amounts, failed when the incipient is refused or is the claimed bulk.

The spec row is what fixes the lever rule at π = 2: with T = Tsat(P), ln f, the balance and the
amounts' signs are all unchanged by moving amount from one phase to the other, so a shifted β is
caught by `spec` alone. Its tolerance is the caller's (SL-17 states the run's); this module holds
no default. A candidate the method refuses at (T, P) is the method's admissibility decision
(Q5.R5), not a witness, as in the solver. By the same reading, an **active** phase the method
refuses by its phase rule (`phase_not_stable`: a VAPOR below saturation outside the legacy band)
is that decision against the point's own set, so `stability` fails (F5 slice review F-6), and
`equilibrium` and `spec`, which need that phase's answer, are `unsupported`; any other refusal of
an active phase leaves all three `unsupported`.

**A `single` method** (F5-W2c, DECISION F5-W2c-1): its one family is `FLUID`, its slots `FLUID`,
`FLUID.2` (π = 2: two roots), and a label does not name a root. The state gives each active
slot's held root (`PhasePoint.roots`, the held root, read on its branch by `held_root`); the
verifier evaluates the method's face (`face.evaluate`, the `methods.phase_model` protocol
`verify/tangent_plane.py` reads) once at (T, P) and takes every active slot on its root (absent:
refused, the three rows `unsupported`).
`equilibrium` at π = 2 is ln φ of the second slot's root minus the first's; `stability` runs the
same test over the **other present roots**, each a candidate `root[<k>]`, except a root within
`TAU_SAME_ROOT` in ln v of an active slot's (the solver's same-root rule). A `single` method
without a face, or a state without its roots, is `unsupported`. The `split` path is unchanged.

**The support** (LINE07-X08 ruling 9; ADR 0064 D7, text 64-a): the components with n_i ≠ 0.0,
a −0.0 absent as a +0.0 (D7's dormancy test, no threshold). The check dispatches by the method,
not by the support's size: at a support of more than one component it is judged on the method's
face (below; a faceless method is `unsupported`); at a one-component support the reduced test is
the scalar test above, its answers on the face where the method has one (a `single` method's
roots; a `split` method's models, each evaluated once at the point's amounts, every model of the
face that no active label names an inactive candidate), else through `evaluate_phase`. An absent
component enters no trial phase and no logarithm: `equilibrium` takes ln x_i only where x_i > 0,
a closed-form trial holds 0.0 of it, and `recheck_witness` skips it.

**C > 1** (more than one component in the point's support): the method's face (a native
method's `face`, else a delegating composed method's `methods.delegated_face`, design note
F5-WO2b 5.5) is read through `methods.phase_model` only, each active phase evaluated at its own
composition (`PhasePoint.compositions`, its component amounts) on its root (a `split` family's
one root, a `single` slot's held root). Each phase model holds the components of its support
(Q4.R8: the face's `supports`, model -> components; a face without them, every component). The
rows:

- `amounts` over every n_p,i, and every |n_p,i| outside p's support (structurally 0.0 there),
  tolerance exactly 0.0; `balance` the worst of Σ_p n_p,i − n_i per component and of each
  phase's total minus Σ_i n_p,i;
- `equilibrium` at π ≥ 2: ln x_i + ln φ_i of each phase holding i against the first phase
  holding it, i within each phase's support only, the worst within 1e-10; a component of p's
  support with z_i > 0 and n_p,i = 0.0 fails the row (value inf);
- `spec`: Σ_p n_p h_p(x_p) (or s) plus Σ_c n_c Δ_c, as at C = 1;
- `stability` at the claim's level, against the reference: the first active phase whose support
  holds the point's (none: `unsupported`): a stated witness is re-evaluated with the fresh face
  (`verify.tangent_plane.recheck_witness`, Q5.A3) and fails the row, reproduced or not (the
  reason says which; an absent root is unanswered, Q5.R5); a `local` pass runs no search of its
  own: every active phase's composition over its support is a trial on its own model against the
  reference on the minimum-Gibbs root (Q5.R3; a held metastable root shows; a trial without a
  root, tm* NaN on the face's absent fields, is unanswered, not a witness),
  a witness iff tm* < −τ_tm, and the row passes with the limitation "local search; global
  stability not established"; `exact` is accepted only where the face declares composition-free
  K (Q5.R4), judged also by each inactive model's closed-form stationary point. A search witness
  against a `stable` claim with reason `within_tau_beta` (the solver staged that witness and τ_β
  dropped its slot) is `unsupported(within_tau_beta)`, never a pass (VS1-WO1-Q1, STAB1 review).

At either C, an evaluated `stability` row carries the entry's `phase_stability.near_threshold`
(ADR 0007 D2.4), so the certificate lists it under `limitations` (W3-R1-5b); the entry names the
claimed tm_min and τ_tm (W3 rulings §14.3, W3-R1-5c).

A point without compositions, a method with neither face, a `single` state without roots, or a slot
other than an unconfined fluid (confined, pure solid, adsorbed) at C > 1 has its six checks
`unsupported`, the reason naming which (and `saturation` at a β edge, with the `stability` row's).

**The audit** (ADR 0081 D6, `audit_checks`; with `certify(..., audit=True)` only): on the same
claim, `audit.stability.<point>` (C > 1) runs D4.1's search with the base z = n/Σn added after the
phase bases, judged as the `stability` row's search; `audit.scan.<point>` (a binary support) runs
D6's 961-point scan against the reference's plane, independent of the claimed compositions and of
every start generator.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Final, cast

import numpy as np

from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.state import EvaluationState
from openflowsheet.methods.delegated_face import delegated_face
from openflowsheet.methods.phase_model import held_root
from openflowsheet.thermo import PropertyRequest
from openflowsheet.verify import CheckResult, dormant, evaluated, unsupported
from openflowsheet.verify.kind_tolerance import KIND_TOLERANCE
from openflowsheet.verify.phase_check_reads import (
    _active_reads,
    _attaining,
    _character,
    _closed_forms,
    _counted_many,
    _family,
    _models,
    _normalised,
    _read_index,
    _slot_family,
    _worst,
)
from openflowsheet.verify.phase_report import PointPhaseReport, StabilityWitness
from openflowsheet.verify.tangent_plane import recheck_witness
from openflowsheet.verify.tpd_search import ClaimedPhase, SearchResult, scan, tpd_search

if TYPE_CHECKING:
    from openflowsheet.methods.compose import ComposedProvider
    from openflowsheet.methods.native import NativeProvider

__all__ = [
    "CLAIM_EXACT",
    "CLAIM_LOCAL",
    "FLUID",
    "LOCAL_LIMITATION",
    "TAU_LNF",
    "TAU_SAME_ROOT",
    "TAU_TM",
    "PhasePoint",
    "audit_checks",
    "phase_check",
]

#: O-2's target for |ln f_V − ln f_L| at a converged π = 2 point (D-S6 (5)).
TAU_LNF: Final = 1e-10
#: The claim of the one-component test.
CLAIM_EXACT: Final = "exact"
#: The solver's `stable` reason for a set whose witness's slot τ_β dropped (`phase_report.REASONS`).
WITHIN_TAU_BETA: Final = "within_tau_beta"
#: A claim of a local search (Q5.R4; the solver's `CLAIM_LOCAL`, restated) and its limitation.
CLAIM_LOCAL: Final = "local"
LOCAL_LIMITATION: Final = "local search; global stability not established"
#: Q5.R3's τ_tm: a trial is a witness iff its tm* is below −τ_tm.
TAU_TM: Final = 1e-8
CATEGORY: Final = "phase_admissibility"
#: The refusal of the methods' phase rule (`thermo/iapws95.py`, `thermo/coolprop_heos.py`): the
#: method does not answer the requested phase at (T, P), its admissibility decision (Q5.R5).
PHASE_RULE_REFUSAL: Final = "phase_not_stable"
#: The family of a `single` method's fluid model (`phase/labels.py`): one chain, slots `FLUID`,
#: `FLUID.2`, ...
FLUID: Final = "FLUID"
#: D4.2 (ADR 0081): two slots of one model within τ_comp (the solver's `TAU_COMP`, restated) in
#: composition (and ln v under FLUID) are one; a slot below τ_β Σ n (ADR 0064 D1's
#: removal rule, the solver's `TAU_BETA`, restated) is not a slot.
TAU_COMP: Final = 1e-6
TAU_BETA: Final = 1e-12
#: "The same root" in ln v (the solver's `TAU_COMP`, restated): a present root within it of an
#: active slot's root is that slot, not an inactive candidate.
TAU_SAME_ROOT: Final = 1e-6


@dataclass(frozen=True, slots=True)
class PhasePoint:
    """A converged state point as the run's state gives it.

    `n` is the point's component amounts (the method's component order, mol/s); `phases` the
    active phases' renderings and amounts (mol/s) in signature order; `spec` the point's second
    spec as `("h", Ḣ)` in W or `("s", Ṡ)` in W/K on the method's convention, `("beta", β)` at a
    βP point (its tolerance in mol/s), `None` for TP, with `spec_tolerance` in the same unit."""

    point_id: str
    n: tuple[float, ...]
    temperature: float
    pressure: float
    phases: tuple[tuple[str, float], ...]
    spec: tuple[str, float] | None = None
    spec_tolerance: float | None = None
    #: A `single` method's active slots' roots on the method's face, in signature order (the
    #: state's root identity); empty for a `split` method, whose family is its phase.
    roots: tuple[int, ...] = ()
    #: Each active phase's component amounts (mol/s, the method's component order), in
    #: signature order; needed at C > 1, unused at C = 1.
    compositions: tuple[tuple[float, ...], ...] = ()


def _fluid(label: str) -> str | None:
    """`FLUID` for an unconfined slot of a `single` method's chain (`FLUID`, `FLUID.<k>`)."""
    head, _, ordinal = label.partition(".")
    return FLUID if head == FLUID and (not ordinal or ordinal.isdigit()) else None


def phase_check(
    method: ComposedProvider | NativeProvider,
    point: PhasePoint,
    entry: PointPhaseReport,
    context: EvaluationContext,
) -> tuple[CheckResult, ...]:
    """D-S6 (5) on one point: the six checks of the module's table, in that order, and
    `saturation` at a β edge (W3 rulings §17.7)."""
    name = point.point_id
    prefix = f"{CATEGORY}.{name}"
    components = method.describe().components
    description = method.describe_method()
    candidates = tuple(model.phase for model in description.phase_models)
    support = [c for c, amount in zip(components, point.n, strict=True) if amount]
    labels = tuple(label for label, _ in point.phases)
    single = description.fluid_model == "single"
    # dispatch by the method (ruling 9): support > 1 goes to `_many`, which refuses a faceless
    # method; at a one-component support the reduced test is the scalar test, on the face where
    # the method has one, else on the frozen protocol
    face = getattr(method, "face", None)
    if len(support) > 1:
        return _many(method, point, entry, description, prefix)
    if single:
        families = [_fluid(label) for label in labels]
        rooted = face is not None and len(point.roots) == len(labels)
    else:
        families = [_family(label, candidates) for label in labels]
        rooted = True
    if len(support) != 1 or None in families or not rooted:
        reason = f"phase_check: C = {len(support)}, {description.fluid_model}, labels {labels}"
        return _refused(prefix, point, reason)
    (component,) = support
    lnphi = f"lnphi_{component}"
    pair = _saturated_pair(method, face, components)
    one = _One(
        prefix, point, description, components, candidates, labels, families, single, face, pair
    )
    results = _one_rows(one, entry)
    ask, trials = _askers(one, method, context, component, lnphi)
    items = (lnphi,) if point.spec is None or point.spec[0] == "beta" else (lnphi, point.spec[0])
    active = _ask_active(ask, labels, items)
    if isinstance(active, tuple):
        return (*results, *_one_refused(one, *active))
    reference = active[labels[0]][lnphi]
    results.append(_one_equality_row(one, active, lnphi, reference))
    results.append(_one_spec_row(one, active))
    # stability
    stability = _band(_near(entry, _stability(prefix, name, entry, reference, trials, lnphi)))
    results.append(stability)
    if pair and _edge(point):
        return (*results, _saturation_pair(one, ask, lnphi, reference, stability))
    return (*results, *_saturation_one(face, single, point, component, stability))


def _saturated_pair(method: Any, face: Any, components: tuple[str, ...]) -> bool:
    """The saturated-β route (F6GAP rulings §2.1, restated here: the verifier imports nothing
    of `openflowsheet.phase`): a method without a face (not a `NativeProvider`) that lists one
    component and answers `Tsat`; its βP point is the saturated pair at every β."""
    return face is None and len(components) == 1 and "Tsat" in method.describe().properties


@dataclass(frozen=True, slots=True)
class _One:
    """A point at a one-component support being checked (`phase_check`): its rows' prefix, the
    point, the method's description, components and phase models, the point's labels and their
    families, whether the method is `single`, and its face (`None` without one)."""

    prefix: str
    point: PhasePoint
    description: Any
    components: tuple[str, ...]
    candidates: tuple[str, ...]
    labels: tuple[str, ...]
    families: list[str | None]
    single: bool
    face: Any
    #: The method is on the saturated-β route (`_saturated_pair`, F6GAP rulings §2.4).
    pair: bool = False


@dataclass(frozen=True, slots=True)
class _MethodReads:
    """A faceless method's answers at (T, P) through its frozen protocol (`_askers`): an active
    label's family, and every other phase model of the method as an inactive candidate."""

    method: ComposedProvider | NativeProvider
    context: EvaluationContext
    one: _One
    lnphi: str

    def answer(self, family: str, items: tuple[str, ...]) -> dict[str, float] | str:
        point = self.one.point
        result = self.method.evaluate_phase(
            PropertyRequest(
                EvaluationState(point.n, point.temperature, point.pressure),  # type: ignore[arg-type]
                family,  # type: ignore[arg-type]
                items,
                (),
            ),
            self.context,
        )
        if result.status != "ok":
            return result.message or str(result.status)
        return {item: float(result.values[item]) for item in items}

    def trials(self) -> Iterator[tuple[str, dict[str, float] | str]]:
        for family in self.one.candidates:
            if family not in self.one.labels:
                yield family, self.answer(family, (self.lnphi,))


def _askers(
    one: _One,
    method: ComposedProvider | NativeProvider,
    context: EvaluationContext,
    component: str,
    lnphi: str,
) -> tuple[
    Callable[[str, tuple[str, ...]], dict[str, float] | str],
    Callable[[], Iterable[tuple[str, dict[str, float] | str]]],
]:
    """The point's answers at (T, P): an active label's, and the inactive candidates' with
    each its answer or the method's refusal; on a `single` method's face by root (`_roots`), on
    another face by model (`_models`), else through the method's protocol (`_MethodReads`)."""
    if one.single:
        return _roots(one.face, one.point, component, one.labels, lnphi)
    if one.face is not None:
        return _models(one.face, one.point, one.components, component, one.labels, lnphi)
    reads = _MethodReads(method, context, one, lnphi)
    return reads.answer, reads.trials


def _ask_active(
    ask: Callable[[str, tuple[str, ...]], dict[str, float] | str],
    labels: tuple[str, ...],
    items: tuple[str, ...],
) -> dict[str, dict[str, float]] | tuple[str, str]:
    """Each active label's answers (`items`), else the first label refused and its refusal."""
    active: dict[str, dict[str, float]] = {}
    for label in labels:
        found = ask(label, items)
        if isinstance(found, str):
            return label, found
        active[label] = found
    return active


def _one_rows(one: _One, entry: PointPhaseReport) -> list[CheckResult]:
    """The `signature`, `amounts` and `balance` rows at C = 1."""
    prefix, point, labels = one.prefix, one.point, one.labels
    name = point.point_id
    results: list[CheckResult] = []

    # signature
    expected = _recreated(one, entry.labels) or labels
    agrees = entry.point_id == name and entry.labels == expected and len(set(labels)) == len(labels)
    results.append(
        CheckResult(
            id=f"{prefix}.signature",
            category=CATEGORY,
            subject=name,
            result="pass" if agrees else "fail",
            reason="" if agrees else f"report {entry.labels} against the state's {labels}",
        )
    )
    # amounts and balance
    amounts = [amount for _, amount in point.phases]
    results.append(
        evaluated(
            id=f"{prefix}.amounts",
            category=CATEGORY,
            subject=name,
            value=min(0.0, *amounts),
            tolerance=0.0,
        )
    )
    total = 0.0
    for amount in point.n:
        total += amount
    split = 0.0
    for amount in amounts:
        split += amount
    results.append(
        evaluated(
            id=f"{prefix}.balance",
            category=CATEGORY,
            subject=name,
            value=split - total,
            tolerance=KIND_TOLERANCE["molar_flow"],
        )
    )
    return results


def _incipient(point: PhasePoint) -> str:
    """The family a βP edge's empty slot holds on the saturated-β route: VAPOR at β* = 0,
    LIQUID at β* = 1 (F6GAP rulings §2.1)."""
    return "VAPOR" if point.spec == ("beta", 0.0) else "LIQUID"


def _recreated(one: _One, reported: tuple[str, ...]) -> tuple[str, ...] | None:
    """At a βP edge on the saturated-β route the claim holds the bulk alone and the point's
    signature is the saturated pair (F6GAP rulings §2.1, §2.4 item 1): the claim's label and
    the incipient family re-created, in the `reported` order where it holds exactly those two
    distinct families, else the claim's label then the incipient (the row then fails). `None`
    elsewhere."""
    if not (one.pair and _edge(one.point) and len(one.labels) == 1):
        return None
    pair = (*one.labels, _incipient(one.point))
    if pair[0] != pair[1] and len(reported) == 2 and set(reported) == set(pair):
        return reported
    return pair


def _one_refused(one: _One, label: str, found: str) -> tuple[CheckResult, ...]:
    """The rows after `balance` where the active `label` is refused at (T, P) (`found`): its
    `stability` fails where the refusal is the method's phase rule, else is unsupported."""
    prefix, point = one.prefix, one.point
    name = point.point_id
    reason = f"phase_check: {label} refused at (T, P): {found}"
    results = [
        unsupported(id=f"{prefix}.{check}", category=CATEGORY, subject=name, reason=reason)
        for check in ("equilibrium", "spec")
    ]
    if found.startswith(PHASE_RULE_REFUSAL):
        results.append(
            CheckResult(
                id=f"{prefix}.stability",
                category=CATEGORY,
                subject=name,
                result="fail",
                reason=f"active {label} is not admissible at (T, P): {found}",
            )
        )
    else:
        results.append(
            unsupported(id=f"{prefix}.stability", category=CATEGORY, subject=name, reason=reason)
        )
    return (*results, *_edge_rows(point, prefix, reason))


def _one_equality_row(
    one: _One, active: dict[str, dict[str, float]], lnphi: str, reference: float
) -> CheckResult:
    """The `equilibrium` row at C = 1: ln φ of the second phase against the first's
    (`reference`); dormant at one phase."""
    prefix, name, labels = one.prefix, one.point.point_id, one.labels
    if len(labels) == 2:
        return evaluated(
            id=f"{prefix}.equilibrium",
            category=CATEGORY,
            subject=name,
            value=active[labels[1]][lnphi] - reference,
            tolerance=TAU_LNF,
        )
    return dormant(id=f"{prefix}.equilibrium", category=CATEGORY, subject=name, reason="ONE_PHASE")


def _one_spec_row(one: _One, active: dict[str, dict[str, float]]) -> CheckResult:
    """The `spec` row at C = 1: β at a βP point (`_beta_spec`), else the target against the
    phases' molar values and the method's shifts."""
    prefix, point = one.prefix, one.point
    name = point.point_id
    if point.spec is None:
        return dormant(id=f"{prefix}.spec", category=CATEGORY, subject=name, reason="TP_POINT")
    if point.spec[0] == "beta":
        counted = _counted_one(one.face, point, one.families, one.candidates, one.single)
        return _beta_spec(prefix, point, counted)
    if point.spec_tolerance is None:
        return unsupported(
            id=f"{prefix}.spec",
            category=CATEGORY,
            subject=name,
            reason="phase_check: no spec tolerance given",
        )
    item, target = point.spec
    description = one.description
    shifts = description.shifts if item == "h" else description.entropy_shifts
    achieved = 0.0
    for label, amount in point.phases:
        achieved += amount * active[label][item]
    for c, amount in zip(one.components, point.n, strict=True):
        achieved += amount * shifts.get(c, 0.0)
    return evaluated(
        id=f"{prefix}.spec",
        category=CATEGORY,
        subject=name,
        value=target - achieved,
        tolerance=point.spec_tolerance,
    )


CHECKS: Final = ("signature", "amounts", "balance", "equilibrium", "spec", "stability")


# -- W3 rulings §17.7: the β rows (finding S1-F1) ----------------------------------------------

#: A `split` face's β edge is refused at the opening (W3 rulings §17.4 item 2); not judged here.
_SPLIT_EDGE: Final = (
    "phase_check: saturation on a split face is not built (state_point:PBETA:split_edge)"
)


def _edge(point: PhasePoint) -> bool:
    """A βP point at β* ∈ {0, 1}, whose `saturation` row applies (W3 rulings §17.7)."""
    return point.spec is not None and point.spec[0] == "beta" and point.spec[1] in (0.0, 1.0)


def _rows(point: PhasePoint) -> tuple[str, ...]:
    """The point's row names: `CHECKS`, and `saturation` at a β edge."""
    return (*CHECKS, "saturation") if _edge(point) else CHECKS


def _edge_rows(point: PhasePoint, prefix: str, reason: str) -> tuple[CheckResult, ...]:
    """A β edge's `saturation` row where its point was refused before `stability` was judged
    (`unsupported`, the refusal's reason); nothing at any other point."""
    if not _edge(point):
        return ()
    name = point.point_id
    return (unsupported(id=f"{prefix}.saturation", category=CATEGORY, subject=name, reason=reason),)


def _fluid_values(face: Any, point: PhasePoint) -> Any:
    """A `single` face's FLUID answers at the point's (T, P) and amounts (C = 1: x_p is z)."""
    return face.evaluate(
        FLUID,
        np.array([point.temperature]),
        np.array([point.pressure]),
        np.array([point.n], dtype=float),
    )


def _counted_one(
    face: Any,
    point: PhasePoint,
    families: Sequence[str | None],
    candidates: Sequence[str],
    single: bool,
) -> list[bool] | None:
    """Which active phases β counts at C = 1: on a `single` face the slots whose held root is
    `vapour_like`, else the phases of model VAPOR (`_counted_many`)."""
    if not single:
        return _counted_many([], families, candidates, single)
    fluid = _fluid_values(face, point)
    reads = [held_root(fluid, root) for root in point.roots]
    return [read is not None and _character(fluid, read) == "vapour_like" for read in reads]


def _beta_spec(prefix: str, point: PhasePoint, counted: Sequence[bool] | None) -> CheckResult:
    """The spec row at a βP point: β* n − Σ_counted n_p (mol/s), n summed from +0.0 in
    component order, the counted amounts from +0.0 in signature order."""
    identifier, name = f"{prefix}.spec", point.point_id
    if counted is None:
        reason = "phase_check: no phase of the method names beta (no VAPOR model, not single)"
        return unsupported(id=identifier, category=CATEGORY, subject=name, reason=reason)
    if point.spec is None or point.spec_tolerance is None:
        reason = "phase_check: no spec tolerance given"
        return unsupported(id=identifier, category=CATEGORY, subject=name, reason=reason)
    total = 0.0
    for amount in point.n:
        total += amount
    vapour = 0.0
    for (_, amount), here in zip(point.phases, counted, strict=True):
        if here:
            vapour += amount
    return evaluated(
        id=identifier,
        category=CATEGORY,
        subject=name,
        value=point.spec[1] * total - vapour,
        tolerance=point.spec_tolerance,
    )


def _saturated(identifier: str, point: PhasePoint, tm: float, found: str) -> CheckResult:
    """The saturation row's judgement: tm* ≤ τ_tm and the trial's character `found` the
    incipient's (`vapour_like` at β* = 0, `liquid_like` at 1)."""
    incipient = "vapour_like" if point.spec == ("beta", 0.0) else "liquid_like"
    passed = tm <= TAU_TM and found == incipient
    return CheckResult(
        id=identifier,
        category=CATEGORY,
        subject=point.point_id,
        result="pass" if passed else "fail",
        value=tm,
        tolerance=TAU_TM,
        reason=f"tm* = {tm!r} (tau_tm {TAU_TM!r}); trial {found}, incipient {incipient}",
    )


def _saturation_pair(
    one: _One,
    ask: Callable[[str, tuple[str, ...]], dict[str, float] | str],
    lnphi: str,
    reference: float,
    stability: CheckResult,
) -> CheckResult:
    """C = 1 on the saturated-β route at a β edge (F6GAP rulings §2.4 item 3): tm* = ln φ of
    the incipient family (VAPOR at β* = 0, LIQUID at 1) minus the bulk's (`reference`) at the
    claim's (T, P) and the point's amounts, two-sided: |tm*| ≤ τ_tm, and the incipient
    family's character its own (VAPOR `vapour_like`, LIQUID `liquid_like`)."""
    point = one.point
    name = point.point_id
    identifier = f"{CATEGORY}.{name}.saturation"
    if stability.result == "unsupported":
        return unsupported(id=identifier, category=CATEGORY, subject=name, reason=stability.reason)
    other = _incipient(point)
    found = ask(other, (lnphi,))
    if isinstance(found, str) or one.labels == (other,):
        # the incipient refused at (T, P), or claimed as the bulk (its character is the bulk's)
        why = found if isinstance(found, str) else "claimed as the bulk"
        reason = f"phase_check: saturation: {other} at (T, P): {why}"
        return CheckResult(
            id=identifier, category=CATEGORY, subject=name, result="fail", reason=reason
        )
    tm = found[lnphi] - reference
    passed = abs(tm) <= TAU_TM
    return CheckResult(
        id=identifier,
        category=CATEGORY,
        subject=name,
        result="pass" if passed else "fail",
        value=tm,
        tolerance=TAU_TM,
        reason=f"|tm*| = |{tm!r}| (tau_tm {TAU_TM!r}, two-sided); incipient {other}",
    )


def _unjudged(stability: CheckResult, single: bool) -> str | None:
    """Why a β edge's `saturation` row is `unsupported` before it is judged, else `None`."""
    if stability.result == "unsupported":
        return stability.reason
    return None if single else _SPLIT_EDGE


def _saturation_one(
    face: Any,
    single: bool,
    point: PhasePoint,
    component: str,
    stability: CheckResult,
) -> tuple[CheckResult, ...]:
    """C = 1: D2's scalar test against the `single` face's other root at a β edge (module
    docstring); nothing at any other point."""
    if not _edge(point):
        return ()
    name = point.point_id
    identifier = f"{CATEGORY}.{name}.saturation"
    reason = _unjudged(stability, single)
    if reason is not None:
        return (unsupported(id=identifier, category=CATEGORY, subject=name, reason=reason),)
    fluid = _fluid_values(face, point)
    claimed = held_root(fluid, point.roots[0])
    others = [r for r, here in enumerate(fluid.present[:, 0]) if bool(here) and r != claimed]
    if claimed is None or not others:
        reason = f"no root other than the claimed at T={point.temperature!r}, P={point.pressure!r}"
        return (
            CheckResult(
                id=identifier, category=CATEGORY, subject=name, result="fail", reason=reason
            ),
        )
    other = max(others) if point.spec == ("beta", 0.0) else min(others)
    lnphi = fluid.ln_phi.value[:, 0, face.components.index(component)]
    tm = float(lnphi[other]) - float(lnphi[claimed])
    return (_saturated(identifier, point, tm, _character(fluid, other)),)


def _saturation_many(
    face: Any,
    single: bool,
    point: PhasePoint,
    stability: CheckResult,
    found: SearchResult | None,
) -> tuple[CheckResult, ...]:
    """C > 1 on a `single` face: the `stability` row's search's value and the trial attaining
    it, its stationary end (or its witness) evaluated at its W on its root, at a β edge (module
    docstring); nothing at any other point."""
    if not _edge(point):
        return ()
    name = point.point_id
    identifier = f"{CATEGORY}.{name}.saturation"
    reason = _unjudged(stability, single)
    if reason is None and found is None:
        reason = "phase_check: saturation: no search ran (a stated witness or a refused level)"
    end = _attaining(found)
    if reason is None and end is None:
        reason = "phase_check: saturation: the search ended at no non-trivial stationary point"
    if reason is not None or end is None:
        return (unsupported(id=identifier, category=CATEGORY, subject=name, reason=str(reason)),)
    model, w, root, tm = end
    values = face.evaluate(
        model,
        np.array([point.temperature]),
        np.array([point.pressure]),
        np.array([w], dtype=float),
    )
    return (_saturated(identifier, point, tm, _character(values, root)),)


@dataclass(frozen=True, slots=True)
class _Frame:
    """A C > 1 point's slots on the method's face (`_framed`), as `_many` checks them and
    `_claimed` hands them to D4.1's search: each slot's family, the face's order of the method's
    components, each slot's root and support (the method's component indices its model holds)."""

    description: Any
    components: tuple[str, ...]
    candidates: tuple[str, ...]
    labels: tuple[str, ...]
    single: bool
    face: Any
    families: list[str]
    order: list[int]
    roots: tuple[int, ...]
    holds: list[frozenset[int]]


def _framed(
    method: ComposedProvider | NativeProvider,
    description: Any,
    point: PhasePoint,
    labels: tuple[str, ...],
) -> _Frame | str:
    """The point's slots on the method's face at C > 1, else why they are not checked."""
    components = method.describe().components
    candidates = tuple(model.phase for model in description.phase_models)
    single = description.fluid_model == "single"
    # a native face, else a delegating composed method's (design note F5-WO2b 5.5)
    face = getattr(method, "face", None) or delegated_face(method)
    found = [_fluid(label) if single else _slot_family(label, candidates) for label in labels]
    if None in found:
        return "a slot other than an unconfined fluid is not checked at C > 1"
    families = cast("list[str]", found)  # no None past the refusal above
    if face is None:
        return "the method has no phase-model face"
    if len(point.compositions) != len(labels) or any(
        len(x) != len(components) for x in point.compositions
    ):
        return "the state gives no per-phase compositions"
    if single and len(point.roots) != len(labels):
        return "the state gives no roots"
    if sorted(face.components) != sorted(components):
        return f"the face's components {face.components} are not the method's"
    order = [components.index(c) for c in face.components]
    roots = point.roots if single else (0,) * len(labels)
    # Q4.R8: each active phase's support, the method's component indices its model holds (a face
    # without declared supports holds every component in every model)
    supports = getattr(face, "supports", {})
    holds = [
        frozenset(components.index(c) for c in supports.get(family, face.components))
        for family in families
    ]
    return _Frame(
        description, components, candidates, labels, single, face, families, order, roots, holds
    )


def _refused(prefix: str, point: PhasePoint, reason: str) -> tuple[CheckResult, ...]:
    """Every row of the point (`_rows`) `unsupported` for one reason."""
    name = point.point_id
    return tuple(
        unsupported(id=f"{prefix}.{check}", category=CATEGORY, subject=name, reason=reason)
        for check in _rows(point)
    )


def _many(
    method: ComposedProvider | NativeProvider,
    point: PhasePoint,
    entry: PointPhaseReport,
    description: Any,
    prefix: str,
) -> tuple[CheckResult, ...]:
    """The six checks at C > 1 on the method's face, each active phase at its own composition
    (module docstring)."""
    labels = tuple(label for label, _ in point.phases)
    frame = _framed(method, description, point, labels)
    if isinstance(frame, str):
        count = sum(1 for amount in point.n if amount)
        reason = f"phase_check: C = {count}, {description.fluid_model}, labels {labels}: {frame}"
        return _refused(prefix, point, reason)
    active, absent = _active_reads(frame, point)
    results = _report_rows(prefix, entry, point, frame, active if absent is None else None)
    balance, totals = _balance_row(point, prefix)
    results.append(balance)
    if absent is not None:
        results += [
            unsupported(
                id=f"{prefix}.{check}", category=CATEGORY, subject=point.point_id, reason=absent
            )
            for check in ("equilibrium", "spec", "stability")
        ]
        return (*results, *_edge_rows(point, prefix, absent))
    results.append(_equality_row(prefix, point, frame, active, totals))
    results.append(_many_spec_row(prefix, point, frame, active, totals))
    return (*results, *_many_stability(prefix, entry, point, frame, active, totals))


def _report_rows(
    prefix: str,
    entry: PointPhaseReport,
    point: PhasePoint,
    frame: _Frame,
    active: Sequence[tuple[Any, int]] | None,
) -> list[CheckResult]:
    """The `signature` and `amounts` rows at C > 1 (`active`: the phases' answers, `None` where
    a root is absent)."""
    name, labels = point.point_id, frame.labels
    # signature: the labels, then D4.2's canonical rules (ADR 0081)
    agrees = entry.point_id == name and entry.labels == labels and len(set(labels)) == len(labels)
    cause = _not_canonical(point, frame.families, active, frame.single)
    reason = "" if agrees else f"report {entry.labels} against the state's {labels}"
    if agrees and cause is not None:
        reason = f"claim_not_canonical({cause})"
    signature = CheckResult(
        id=f"{prefix}.signature",
        category=CATEGORY,
        subject=name,
        result="pass" if agrees and cause is None else "fail",
        reason=reason,
    )
    # amounts and balance: per component over the phases, and each phase's total against its
    # component amounts; amounts also every |n_p,i| outside p's support (Q4.R8: structurally
    # zero there), the worst of both, tolerance exactly 0.0
    outside = [
        abs(x[i])
        for x, support in zip(point.compositions, frame.holds, strict=True)
        for i in range(len(frame.components))
        if i not in support
    ]
    amounts = evaluated(
        id=f"{prefix}.amounts",
        category=CATEGORY,
        subject=name,
        value=max([min(0.0, *(a for x in point.compositions for a in x)), *outside], key=abs),
        tolerance=0.0,
    )
    return [signature, amounts]


def _balance_row(point: PhasePoint, prefix: str) -> tuple[CheckResult, list[float]]:
    """The `balance` row at C > 1 and each phase's total (summed from +0.0 in component order)."""
    totals: list[float] = []
    for x in point.compositions:
        total = 0.0
        for amount in x:
            total += amount
        totals.append(total)
    errors: list[float] = []
    for i, amount in enumerate(point.n):
        held = 0.0
        for x in point.compositions:
            held += x[i]
        errors.append(held - amount)
    errors += [total - amount for total, (_, amount) in zip(totals, point.phases, strict=True)]
    row = evaluated(
        id=f"{prefix}.balance",
        category=CATEGORY,
        subject=point.point_id,
        value=max(errors, key=abs),
        tolerance=KIND_TOLERANCE["molar_flow"],
    )
    return row, totals


def _equality_row(
    prefix: str,
    point: PhasePoint,
    frame: _Frame,
    active: Sequence[tuple[Any, int]],
    totals: Sequence[float],
) -> CheckResult:
    """The `equilibrium` row at C > 1 (`_worst`); dormant at one phase."""
    name = point.point_id
    if len(frame.labels) >= 2:
        return evaluated(
            id=f"{prefix}.equilibrium",
            category=CATEGORY,
            subject=name,
            value=_worst(point, frame, active, totals),
            tolerance=TAU_LNF,
        )
    return dormant(id=f"{prefix}.equilibrium", category=CATEGORY, subject=name, reason="ONE_PHASE")


def _many_spec_row(
    prefix: str,
    point: PhasePoint,
    frame: _Frame,
    active: Sequence[tuple[Any, int]],
    totals: Sequence[float],
) -> CheckResult:
    """The `spec` row at C > 1: as at C = 1, each phase's molar value at its own composition."""
    name = point.point_id
    if point.spec is None:
        return dormant(id=f"{prefix}.spec", category=CATEGORY, subject=name, reason="TP_POINT")
    if point.spec[0] == "beta":
        counted = _counted_many(active, frame.families, frame.candidates, frame.single)
        return _beta_spec(prefix, point, counted)
    if point.spec_tolerance is None:
        return unsupported(
            id=f"{prefix}.spec",
            category=CATEGORY,
            subject=name,
            reason="phase_check: no spec tolerance given",
        )
    item, target = point.spec
    description = frame.description
    shifts = description.shifts if item == "h" else description.entropy_shifts
    achieved = 0.0
    for (values, root), total in zip(active, totals, strict=True):
        achieved += total * float(getattr(values, item).value[root, 0])
    for c, amount in zip(frame.components, point.n, strict=True):
        achieved += amount * shifts.get(c, 0.0)
    return evaluated(
        id=f"{prefix}.spec",
        category=CATEGORY,
        subject=name,
        value=target - achieved,
        tolerance=point.spec_tolerance,
    )


def _many_stability(
    prefix: str,
    entry: PointPhaseReport,
    point: PhasePoint,
    frame: _Frame,
    active: Sequence[tuple[Any, int]],
    totals: Sequence[float],
) -> tuple[CheckResult, ...]:
    """The `stability` row at C > 1 and, at a β edge, `saturation`: each active phase a trial
    on its own model over its support (its composition outside it 0.0), on the root index its
    held root reads (W3 rulings §16.4), the reference the first active phase whose support holds
    the point's, moved first (none: unsupported)."""
    phases = [
        (label, family, read, tuple((x[j] if j in support else 0.0) / total for j in frame.order))
        for label, family, (_, read), x, total, support in zip(
            frame.labels,
            frame.families,
            active,
            point.compositions,
            totals,
            frame.holds,
            strict=True,
        )
    ]
    present = {i for i, amount in enumerate(point.n) if amount}
    reference = next((j for j, support in enumerate(frame.holds) if present <= support), None)
    if reference is None:
        reason = f"phase_check: no active phase's support holds the point's (labels {frame.labels})"
        row = unsupported(
            id=f"{prefix}.stability", category=CATEGORY, subject=point.point_id, reason=reason
        )
        return (row, *_edge_rows(point, prefix, reason))
    claimed = [ClaimedPhase(label, family, root, x) for label, family, root, x in phases]
    phases.insert(0, phases.pop(reference))
    trials = list(_closed_forms(frame.face, point, phases))
    stability, search = _stability_many(
        prefix, entry, point, frame, phases, trials, (claimed, reference)
    )
    return (
        _near(entry, stability),
        *_saturation_many(frame.face, frame.single, point, stability, search),
    )


def _not_canonical(
    point: PhasePoint,
    families: Sequence[str],
    active: Sequence[tuple[Any, int]] | None,
    single: bool,
) -> str | None:
    """ADR 0081 D4.2's first cause, in order: `duplicate` (two slots of one model within
    `TAU_COMP` in composition and, under FLUID, in ln v on their roots; without the faces'
    answers, on the same root), `below_tau_beta` (a slot with amount < τ_β Σ n), `slot_limit`
    (more than C slots at TP, C + 1 otherwise; C the components with z_i > 0); else `None`."""
    if _duplicate(point, families, active, single):
        return "duplicate"
    total = math.fsum(point.n)
    if any(amount < TAU_BETA * total for _, amount in point.phases):
        return "below_tau_beta"
    count = sum(1 for amount in point.n if amount > 0.0)
    if len(point.phases) > (count if point.spec is None else count + 1):
        return "slot_limit"
    return None


def _duplicate(
    point: PhasePoint,
    families: Sequence[str],
    active: Sequence[tuple[Any, int]] | None,
    single: bool,
) -> bool:
    """D4.2's `duplicate`: two slots of one model within `TAU_COMP` in composition (each
    normalised by its `sum`; NaN at a zero total) that `_distinct` does not keep apart."""
    xs = _normalised(point.compositions)
    for b in range(len(families)):
        for a in range(b):
            if families[a] != families[b]:
                continue
            if max(abs(u - v) for u, v in zip(xs[a], xs[b], strict=True)) > TAU_COMP:
                continue
            if _distinct(point, active, single, a, b):
                continue
            return True
    return False


def _distinct(
    point: PhasePoint,
    active: Sequence[tuple[Any, int]] | None,
    single: bool,
    a: int,
    b: int,
) -> bool:
    """Whether slots `a` < `b` of one model within `TAU_COMP` in composition stay two: under
    FLUID their ln v on their roots differ by more than `TAU_COMP` (without the faces' answers,
    their roots differ); never under a `split` method."""
    if single and active is not None:
        ln_v = [math.log(float(values.v.value[root, 0])) for values, root in active[a : b + 1]]
        return abs(ln_v[-1] - ln_v[0]) > TAU_COMP
    return single and point.roots[a] != point.roots[b]


def _near(entry: PointPhaseReport, check: CheckResult) -> CheckResult:
    """The entry's `phase_stability.near_threshold` on its evaluated stability row (ADR 0007
    D2.4; rulings W3 §4): the claim's tm_min is the quantity near its threshold, which a `local`
    pass does not search for itself (its trials are the active phases, tm* ~ 0 by construction).
    A flag only: the row's result, value and tolerance are the verifier's own; the limitation
    entry names the claimed tm_min and τ_tm (`margin`; W3 rulings §14.3, W3-R1-5c)."""
    if check.scope != "evaluated" or not entry.phase_stability.near_threshold:
        return check
    tm_min = entry.phase_stability.tm_min
    if tm_min is None:
        raise ValueError(f"{check.id}: a near_threshold claim without a tm_min")
    return replace(check, near_threshold=True, margin=(tm_min, TAU_TM))


def _band(check: CheckResult) -> CheckResult:
    """W3 rulings §19.3 (F1-b), at C = 1: an evaluated `stability` pass whose own value is < 0.0
    and which the claim did not flag carries `near_threshold`, `margin` (value, τ_tm), so the band
    Q5.R3's witness rule admits is never silent."""
    value = check.value
    if check.scope != "evaluated" or check.result != "pass" or check.near_threshold:
        return check
    if value is None or value >= 0.0:
        return check
    return replace(check, near_threshold=True, margin=(value, TAU_TM))


@dataclass(frozen=True, slots=True)
class _Judging:
    """A C > 1 `stability` row being judged (`_stability_many`): its id, the point, the claim's
    frame on the face and the reference phase (model, W, root) whose plane the trials test."""

    identifier: str
    point: PhasePoint
    frame: _Frame
    reference: tuple[str, tuple[float, ...], int]

    def fail(self, reason: str, value: float | None = None) -> CheckResult:
        return CheckResult(
            id=self.identifier,
            category=CATEGORY,
            subject=self.point.point_id,
            result="fail",
            value=value,
            reason=reason,
        )


def _stability_many(
    prefix: str,
    entry: PointPhaseReport,
    point: PhasePoint,
    frame: _Frame,
    phases: list[tuple[str, str, int, tuple[float, ...]]],
    trials: list[tuple[str, tuple[float, ...]]],
    claim: tuple[list[ClaimedPhase], int],
) -> tuple[CheckResult, SearchResult | None]:
    """The entry's stability claim at C > 1 judged at its claim level (module docstring):
    a witness rechecked (Q5.A3); a pass by D4.1's search (`verify.tpd_search`) on the claim
    (`claim`: its phases in signature order and the reference's index); an `exact` pass also by
    `trials`, the closed forms. With the row, the search it ran (`None`: none ran)."""
    claimed = entry.phase_stability
    identifier, name = f"{prefix}.stability", point.point_id
    if claimed.result == "unsupported":
        row = unsupported(id=identifier, category=CATEGORY, subject=name, reason=claimed.reason)
        return row, None
    _, family, root, x = phases[0]
    judging = _Judging(identifier, point, frame, (family, x, root))
    if claimed.witness is not None:
        return _stated_witness(judging, claimed.witness), None
    level = claimed.claim_level
    exact = level == CLAIM_EXACT and bool(getattr(frame.face, "composition_free_k", False))
    if level != CLAIM_LOCAL and not exact:
        reason = (
            f"claim {level!r} at C > 1; {CLAIM_EXACT!r} needs composition-free K (Q5.R4), "
            f"else {CLAIM_LOCAL!r}"
        )
        return judging.fail(reason), None
    found = tpd_search(frame.face, point.temperature, point.pressure, *claim)
    judged = _searched(identifier, name, found)
    if judged is not None and judged.result == "fail" and claimed.reason == WITHIN_TAU_BETA:
        # VS1-WO1-Q1 (STAB1 review): the solver staged this set's witness and τ_β dropped its
        # slot; a retained witness here refutes nothing the claim states (never a pass)
        row = unsupported(id=identifier, category=CATEGORY, subject=name, reason=WITHIN_TAU_BETA)
        return row, found
    if judged is not None:
        return judged, found
    return _closed_pass(judging, trials if exact else (), found.value, exact), found


def _stated_witness(judging: _Judging, witness: StabilityWitness) -> CheckResult:
    """A stated witness rechecked on the face (Q5.A3): the row fails, reproduced or not."""
    face, point = judging.frame.face, judging.point
    head = witness.trial.partition(".")[0]
    model = FLUID if judging.frame.single else head
    if model not in face.phase_models or "(" in witness.trial:
        return judging.fail(f"witness trial {witness.trial!r} is not a fluid model of the face")
    w = tuple(witness.W[j] for j in judging.frame.order)
    check = recheck_witness(
        face, point.temperature, point.pressure, judging.reference, (w, model, None), witness.tm
    )
    if math.isnan(check.tm):
        # an absent root (the face's fields NaN) is unanswered, not a witness (Q5.R5); the
        # stated witness still fails the row
        return judging.fail(f"witness {witness.trial} unanswered: no root at (T, P) (Q5.R5)")
    verdict = "reproduced" if check.passed else "not reproduced"
    reason = (
        f"witness {witness.trial} {verdict} (Q5.A3): tm* = {check.tm!r} against the "
        f"claimed {witness.tm!r}"
    )
    return judging.fail(reason, check.tm)


def _closed_pass(
    judging: _Judging,
    trials: Iterable[tuple[str, tuple[float, ...]]],
    tm_min: float | None,
    exact: bool,
) -> CheckResult:
    """A pass of D4.1's search (value `tm_min`) checked against the closed-form `trials` of an
    `exact` claim: a trial below −τ_tm fails the row; else the pass, its value the least tm*."""
    face, point = judging.frame.face, judging.point
    for model, w in trials:
        tm = recheck_witness(
            face, point.temperature, point.pressure, judging.reference, (w, model, None), 0.0
        ).tm
        if math.isnan(tm):
            # no root of the trial's model at (T, P): unanswered, not a witness (Q5.R5)
            continue
        if tm < -TAU_TM:
            return judging.fail(f"witness {model} (tm* = {tm!r} < -{TAU_TM!r})")
        if tm_min is None or tm < tm_min:
            tm_min = tm
    return CheckResult(
        id=judging.identifier,
        category=CATEGORY,
        subject=point.point_id,
        result="pass",
        value=tm_min,
        reason="stable" if exact else LOCAL_LIMITATION,
    )


def _searched(identifier: str, name: str, found: SearchResult) -> CheckResult | None:
    """D4.1's judgement of the search `found` as the row `identifier`: `fail` on a retained
    witness (the witness record in the reason), `unsupported` on any other result than `pass`,
    else `None` (the caller's pass)."""
    witness_found = found.witness
    if witness_found is not None:
        reason = (
            f"witness {witness_found.job} on {witness_found.model} (tm* = "
            f"{witness_found.tm!r} < -{TAU_TM!r}): evaluation {witness_found.evaluation}, "
            f"W {witness_found.w!r}, root {witness_found.root}, terminal "
            f"{str(witness_found.terminal).lower()}"
        )
        return CheckResult(
            id=identifier,
            category=CATEGORY,
            subject=name,
            result="fail",
            value=witness_found.tm,
            reason=reason,
        )
    if found.result != "pass":
        return unsupported(id=identifier, category=CATEGORY, subject=name, reason=found.reason)
    return None


def _roots(
    face: Any,
    point: PhasePoint,
    component: str,
    labels: tuple[str, ...],
    lnphi: str,
) -> tuple[
    Callable[[str, tuple[str, ...]], dict[str, float] | str],
    Callable[[], Iterator[tuple[str, dict[str, float] | str]]],
]:
    """A `single` method's answers at (T, P) from one call of its face: the active slot of a
    label on the state's root, and every other present root as an inactive candidate."""
    values = face.evaluate(
        FLUID,
        np.array([point.temperature]),
        np.array([point.pressure]),
        np.array([point.n], dtype=float),
    )
    k = face.components.index(component)
    present = [bool(flag) for flag in values.present[:, 0]]
    # the active slots' held roots, each read on its density branch (rulings §12)
    read = [held_root(values, r) for r in point.roots]
    reads = _RootReads(values, point, labels, lnphi, k, present, read)
    return reads.answer, reads.trials


@dataclass(frozen=True, slots=True)
class _RootReads:
    """A `single` face's answers at (T, P) (`_roots`): its FLUID evaluation, the point, its
    labels, the item `lnphi` of component index `k`, which roots are present and each active
    slot's held root read on its density branch (`None`: absent)."""

    values: Any
    point: PhasePoint
    labels: tuple[str, ...]
    lnphi: str
    k: int
    present: list[bool]
    read: list[int | None]

    def at(self, root: int, items: tuple[str, ...]) -> dict[str, float]:
        values = self.values
        return {
            item: float(values.ln_phi.value[root, 0, self.k])
            if item == self.lnphi
            else float(getattr(values, item).value[root, 0])
            for item in items
        }

    def answer(self, label: str, items: tuple[str, ...]) -> dict[str, float] | str:
        point = self.point
        index = self.labels.index(label)
        root, at_root = point.roots[index], self.read[index]
        if at_root is None:
            return f"root_absent: no root {root} at T={point.temperature!r}, P={point.pressure!r}"
        return self.at(at_root, items)

    def trials(self) -> Iterator[tuple[str, dict[str, float] | str]]:
        values = self.values
        active = {r for r in self.read if r is not None}
        held = [math.log(float(values.v.value[r, 0])) for r in sorted(active)]
        for root, here in enumerate(self.present):
            if not here or root in active:
                continue
            ln_v = math.log(float(values.v.value[root, 0]))
            if any(abs(ln_v - other) <= TAU_SAME_ROOT for other in held):
                continue  # an active slot's root (the solver's same-root rule)
            yield f"root[{root}]", self.at(root, (self.lnphi,))


def _stability(
    prefix: str,
    name: str,
    entry: PointPhaseReport,
    reference: float,
    trials: Callable[[], Iterable[tuple[str, dict[str, float] | str]]],
    lnphi: str,
) -> CheckResult:
    """The scalar test re-run over the inactive candidates (`trials`: each with its answer at
    (T, P) or the method's refusal), and the entry's claim judged by it. A witness iff the least
    tm* is < −τ_tm (Q5.R3's rule at every C = 1 point; W3 rulings §19.2, F1-a)."""
    claimed = entry.phase_stability
    identifier = f"{prefix}.stability"
    if claimed.result == "unsupported":
        return unsupported(id=identifier, category=CATEGORY, subject=name, reason=claimed.reason)
    if claimed.claim_level != CLAIM_EXACT:
        return CheckResult(
            id=identifier,
            category=CATEGORY,
            subject=name,
            result="fail",
            reason=f"claim {claimed.claim_level!r} at C = 1; the scalar test is {CLAIM_EXACT!r}",
        )
    tm_min: float | None = None
    trial: str | None = None
    for family, found in trials():
        if isinstance(found, str):
            continue  # the method's admissibility decision (Q5.R5), not a witness
        tm = found[lnphi] - reference
        if tm_min is None or tm < tm_min:
            tm_min, trial = tm, family
    witness = trial if tm_min is not None and tm_min < -TAU_TM else None
    reported = claimed.witness.trial if claimed.witness is not None else None
    if witness is not None or reported is not None:
        reason = f"witness {witness} (tm* = {tm_min!r}); reported {reported}"
        return CheckResult(
            id=identifier, category=CATEGORY, subject=name, result="fail", reason=reason
        )
    return CheckResult(
        id=identifier,
        category=CATEGORY,
        subject=name,
        result="pass",
        value=tm_min,
        reason="no inactive candidate answered" if tm_min is None else "stable",
    )


# -- ADR 0081 D6: the audit's two point rows ---------------------------------------------------


def _claimed(
    method: ComposedProvider | NativeProvider, point: PhasePoint
) -> tuple[Any, list[ClaimedPhase], int, list[int]] | str:
    """The claim at C > 1 as `_many` hands it to D4.1's search: the face, the claimed phases
    in signature order (each over its support, normalised, the face's component order), the
    reference's index and the face's order of the method's components; else why not."""
    description = method.describe_method()
    labels = tuple(label for label, _ in point.phases)
    frame = _framed(method, description, point, labels)
    if isinstance(frame, str):
        return frame
    claimed: list[ClaimedPhase] = []
    for label, family, root, x, support in zip(
        labels, frame.families, frame.roots, point.compositions, frame.holds, strict=True
    ):
        total = 0.0
        for amount in x:
            total += amount
        w = tuple((x[j] if j in support else 0.0) / total for j in frame.order)
        read = _read_index(frame.face, family, point, w, root, frame.single)
        if isinstance(read, str):
            return read
        claimed.append(ClaimedPhase(label, family, read, w))
    present = {i for i, amount in enumerate(point.n) if amount}
    reference = next((j for j, support in enumerate(frame.holds) if present <= support), None)
    if reference is None:
        return f"no active phase's support holds the point's (labels {labels})"
    return frame.face, claimed, reference, frame.order


def audit_checks(
    method: ComposedProvider | NativeProvider, point: PhasePoint
) -> tuple[CheckResult, CheckResult]:
    """ADR 0081 D6's `audit.stability.<point>` and `audit.scan.<point>` on the claim `point`
    (category `phase_admissibility`). At C > 1, D4.1's search with the base z = n/Σn after the
    phase bases (`as_is[z]`, `wilson_vapour[z]`, `wilson_liquid[z]`), judged as D4.1; a pass is
    `local`. At a binary support, D6's scan (`verify.tpd_search.scan`) against the reference's
    plane on every candidate model: fail iff a grid point has tm < −τ_tm, value the least grid
    tm. At C = 1 the stability row is `not_applicable`; at any support but a binary one the scan
    is `not_applicable(scan_support_not_binary)`."""
    name = point.point_id
    stability_id, scan_id = f"audit.stability.{name}", f"audit.scan.{name}"
    count = sum(1 for amount in point.n if amount)
    binary = dormant(id=scan_id, category=CATEGORY, subject=name, reason="scan_support_not_binary")
    if count <= 1:
        return dormant(id=stability_id, category=CATEGORY, subject=name, reason="C = 1"), binary
    claim = _claimed(method, point)
    if isinstance(claim, str):
        reason = f"phase_check: audit at C = {count}: {claim}"
        refused = unsupported(id=stability_id, category=CATEGORY, subject=name, reason=reason)
        if count != 2:
            return refused, binary
        return refused, unsupported(id=scan_id, category=CATEGORY, subject=name, reason=reason)
    face, claimed, reference, order = claim
    z = tuple(point.n[j] for j in order)
    t, p = point.temperature, point.pressure
    found = tpd_search(face, t, p, claimed, reference, bases=(("z", z),))
    stability = _searched(stability_id, name, found) or CheckResult(
        id=stability_id,
        category=CATEGORY,
        subject=name,
        result="pass",
        value=found.value,
        reason=LOCAL_LIMITATION,
    )
    if count != 2:
        return stability, binary
    grid = scan(face, t, p, claimed[reference])
    if grid.result == "not_applicable":
        return stability, binary
    if grid.value is None:
        reason = "scan: no grid point answered on any candidate model"
        return stability, unsupported(id=scan_id, category=CATEGORY, subject=name, reason=reason)
    witnesses = sum(entry[2] for entry in grid.by_model.values())
    unanswered = sum(entry[3] for entry in grid.by_model.values())
    reason = (
        f"scan: least grid tm {grid.value!r} at u {grid.u!r} on {grid.model}; "
        f"{witnesses} grid witnesses, {unanswered} unanswered grid points"
    )
    return stability, CheckResult(
        id=scan_id,
        category=CATEGORY,
        subject=name,
        result="fail" if grid.result == "fail" else "pass",
        value=grid.value,
        tolerance=TAU_TM,
        reason=reason,
    )
