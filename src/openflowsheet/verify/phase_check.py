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
  no search ran or it ended at no non-trivial stationary point.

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
from openflowsheet.methods.phase_model import LIQUID_LIKE_ABOVE, held_root
from openflowsheet.thermo import PropertyRequest
from openflowsheet.verify import CheckResult, dormant, evaluated, unsupported
from openflowsheet.verify.kind_tolerance import KIND_TOLERANCE
from openflowsheet.verify.phase_report import PointPhaseReport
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


def _family(label: str, candidates: Sequence[str]) -> str | None:
    """The family of a first, unqualified slot that is one of `candidates`, else `None`."""
    return label if label in candidates else None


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
        return tuple(
            unsupported(id=f"{prefix}.{check}", category=CATEGORY, subject=name, reason=reason)
            for check in _rows(point)
        )
    (component,) = support
    lnphi = f"lnphi_{component}"
    results: list[CheckResult] = []

    # signature
    agrees = entry.point_id == name and entry.labels == labels and len(set(labels)) == len(labels)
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

    def answer(family: str, items: tuple[str, ...]) -> dict[str, float] | str:
        result = method.evaluate_phase(
            PropertyRequest(
                EvaluationState(point.n, point.temperature, point.pressure),  # type: ignore[arg-type]
                family,  # type: ignore[arg-type]
                items,
                (),
            ),
            context,
        )
        if result.status != "ok":
            return result.message or str(result.status)
        return {item: float(result.values[item]) for item in items}

    def candidates_answered() -> Iterator[tuple[str, dict[str, float] | str]]:
        for family in candidates:
            if family not in labels:
                yield family, answer(family, (lnphi,))

    ask: Callable[[str, tuple[str, ...]], dict[str, float] | str] = answer
    trials: Callable[[], Iterable[tuple[str, dict[str, float] | str]]] = candidates_answered
    if single:
        ask, trials = _roots(face, point, component, labels, lnphi)
    elif face is not None:
        ask, trials = _models(face, point, components, component, labels, lnphi)
    items = (lnphi,) if point.spec is None or point.spec[0] == "beta" else (lnphi, point.spec[0])
    active: dict[str, dict[str, float]] = {}
    for label in labels:
        found = ask(label, items)
        if isinstance(found, str):
            reason = f"phase_check: {label} refused at (T, P): {found}"
            results += [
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
                    unsupported(
                        id=f"{prefix}.stability", category=CATEGORY, subject=name, reason=reason
                    )
                )
            return (*results, *_edge_rows(point, prefix, reason))
        active[label] = found
    reference = active[labels[0]][lnphi]

    # equilibrium
    if len(labels) == 2:
        results.append(
            evaluated(
                id=f"{prefix}.equilibrium",
                category=CATEGORY,
                subject=name,
                value=active[labels[1]][lnphi] - reference,
                tolerance=TAU_LNF,
            )
        )
    else:
        results.append(
            dormant(id=f"{prefix}.equilibrium", category=CATEGORY, subject=name, reason="ONE_PHASE")
        )
    # spec
    if point.spec is None:
        results.append(
            dormant(id=f"{prefix}.spec", category=CATEGORY, subject=name, reason="TP_POINT")
        )
    elif point.spec[0] == "beta":
        counted = _counted_one(face, point, families, candidates, single)
        results.append(_beta_spec(prefix, point, counted))
    elif point.spec_tolerance is None:
        results.append(
            unsupported(
                id=f"{prefix}.spec",
                category=CATEGORY,
                subject=name,
                reason="phase_check: no spec tolerance given",
            )
        )
    else:
        item, target = point.spec
        shifts = description.shifts if item == "h" else description.entropy_shifts
        achieved = 0.0
        for label, amount in point.phases:
            achieved += amount * active[label][item]
        for c, amount in zip(components, point.n, strict=True):
            achieved += amount * shifts.get(c, 0.0)
        results.append(
            evaluated(
                id=f"{prefix}.spec",
                category=CATEGORY,
                subject=name,
                value=target - achieved,
                tolerance=point.spec_tolerance,
            )
        )
    # stability
    stability = _band(_near(entry, _stability(prefix, name, entry, reference, trials, lnphi)))
    results.append(stability)
    return (*results, *_saturation_one(face, single, point, component, stability))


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


def _character(values: Any, root: int) -> str:
    """A root's closure character from the face's Π (`methods.phase_model`, Q5.A10)."""
    return "liquid_like" if float(values.character[root, 0]) > LIQUID_LIKE_ABOVE else "vapour_like"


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


def _counted_many(
    active: Sequence[tuple[Any, int]],
    families: Sequence[str | None],
    candidates: Sequence[str],
    single: bool,
) -> list[bool] | None:
    """Which active phases β counts: on a `single` face (`active`: each slot's answers and root)
    the `vapour_like` slots, on a face with a VAPOR model its phases; `None` where the face
    names no β phase (a `split` method without VAPOR: its points are refused at registration)."""
    if single:
        return [_character(values, root) == "vapour_like" for values, root in active]
    return [family == "VAPOR" for family in families] if "VAPOR" in candidates else None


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


def _attaining(found: SearchResult | None) -> tuple[str, tuple[float, ...], int, float] | None:
    """The trial attaining a search's value: its witness, else its stationary end of least tm*
    (model, W in the face's order, root, tm*); `None` without either."""
    if found is None:
        return None
    if found.witness is not None:
        witness = found.witness
        return witness.model, witness.w, witness.root, witness.tm
    for end in found.ends:
        if end.end == "stationary" and end.tm == found.value:
            return end.model, end.w, end.root, end.tm
    return None


def _slot_family(label: str, candidates: Sequence[str]) -> str | None:
    """The family of an unconfined fluid slot (`<family>`, `<family>.<k>`) of a `split`
    method whose family is one of `candidates`, else `None` (a confined, solid or adsorbed
    slot, whose C > 1 check is not built)."""
    head, _, ordinal = label.partition(".")
    if "(" in label or head not in candidates:
        return None
    return head if not ordinal or ordinal.isdigit() else None


def _many(
    method: ComposedProvider | NativeProvider,
    point: PhasePoint,
    entry: PointPhaseReport,
    description: Any,
    prefix: str,
) -> tuple[CheckResult, ...]:
    """The six checks at C > 1 on the method's face, each active phase at its own composition
    (module docstring)."""
    name = point.point_id
    components = method.describe().components
    candidates = tuple(model.phase for model in description.phase_models)
    labels = tuple(label for label, _ in point.phases)
    single = description.fluid_model == "single"
    # a native face, else a delegating composed method's (design note F5-WO2b 5.5)
    face = getattr(method, "face", None) or delegated_face(method)
    count = sum(1 for amount in point.n if amount)

    def refused(why: str) -> tuple[CheckResult, ...]:
        reason = f"phase_check: C = {count}, {description.fluid_model}, labels {labels}: {why}"
        return tuple(
            unsupported(id=f"{prefix}.{check}", category=CATEGORY, subject=name, reason=reason)
            for check in _rows(point)
        )

    found = [_fluid(label) if single else _slot_family(label, candidates) for label in labels]
    if None in found:
        return refused("a slot other than an unconfined fluid is not checked at C > 1")
    families = cast("list[str]", found)  # no None past the refusal above
    if face is None:
        return refused("the method has no phase-model face")
    if len(point.compositions) != len(labels) or any(
        len(x) != len(components) for x in point.compositions
    ):
        return refused("the state gives no per-phase compositions")
    if single and len(point.roots) != len(labels):
        return refused("the state gives no roots")
    if sorted(face.components) != sorted(components):
        return refused(f"the face's components {face.components} are not the method's")
    order = [components.index(c) for c in face.components]
    roots = point.roots if single else (0,) * len(labels)
    # Q4.R8: each active phase's support, the method's component indices its model holds (a face
    # without declared supports holds every component in every model)
    supports = getattr(face, "supports", {})
    holds = [
        frozenset(components.index(c) for c in supports.get(family, face.components))
        for family in families
    ]
    results: list[CheckResult] = []

    # each active phase on its root at its composition (the face's component order); a root
    # absent leaves equilibrium, spec and stability unsupported (below)
    active: list[tuple[Any, int]] = []
    absent: str | None = None
    for label, family, root, x in zip(labels, families, roots, point.compositions, strict=True):
        values = face.evaluate(
            family,
            np.array([point.temperature]),
            np.array([point.pressure]),
            np.array([[x[j] for j in order]], dtype=float),
        )
        read = held_root(values, root)  # the held root on its density branch (rulings §12)
        if read is None:
            absent = (
                f"phase_check: {label} refused at (T, P): root_absent: no root {root} at "
                f"T={point.temperature!r}, P={point.pressure!r}"
            )
            break
        active.append((values, read))

    # signature: the labels, then D4.2's canonical rules (ADR 0081)
    agrees = entry.point_id == name and entry.labels == labels and len(set(labels)) == len(labels)
    cause = _not_canonical(point, families, active if absent is None else None, single)
    reason = "" if agrees else f"report {entry.labels} against the state's {labels}"
    if agrees and cause is not None:
        reason = f"claim_not_canonical({cause})"
    results.append(
        CheckResult(
            id=f"{prefix}.signature",
            category=CATEGORY,
            subject=name,
            result="pass" if agrees and cause is None else "fail",
            reason=reason,
        )
    )
    # amounts and balance: per component over the phases, and each phase's total against its
    # component amounts; amounts also every |n_p,i| outside p's support (Q4.R8: structurally
    # zero there), the worst of both, tolerance exactly 0.0
    outside = [
        abs(x[i])
        for x, support in zip(point.compositions, holds, strict=True)
        for i in range(len(components))
        if i not in support
    ]
    results.append(
        evaluated(
            id=f"{prefix}.amounts",
            category=CATEGORY,
            subject=name,
            value=max([min(0.0, *(a for x in point.compositions for a in x)), *outside], key=abs),
            tolerance=0.0,
        )
    )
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
    results.append(
        evaluated(
            id=f"{prefix}.balance",
            category=CATEGORY,
            subject=name,
            value=max(errors, key=abs),
            tolerance=KIND_TOLERANCE["molar_flow"],
        )
    )

    if absent is not None:
        results += [
            unsupported(id=f"{prefix}.{check}", category=CATEGORY, subject=name, reason=absent)
            for check in ("equilibrium", "spec", "stability")
        ]
        return (*results, *_edge_rows(point, prefix, absent))

    # equilibrium: ln x_i + ln φ_i of every phase holding i against the first phase holding it,
    # i within each phase's support only; a component of p's support present in the point
    # (z_i > 0) with n_p,i exactly 0.0 has ln f_p,i = −inf: the row fails, value inf
    if len(labels) >= 2:
        first: dict[int, float] = {}
        worst = 0.0
        for (values, root), x, total, support in zip(
            active, point.compositions, totals, holds, strict=True
        ):
            for k, i in enumerate(order):
                if i not in support:
                    continue
                if x[i] == 0.0 and point.n[i] > 0.0:
                    worst = math.inf
                    continue
                if x[i] <= 0.0:
                    continue
                ln_f = math.log(x[i] / total) + float(values.ln_phi.value[root, 0, k])
                if i not in first:
                    first[i] = ln_f
                elif abs(ln_f - first[i]) > abs(worst):
                    worst = ln_f - first[i]
        results.append(
            evaluated(
                id=f"{prefix}.equilibrium",
                category=CATEGORY,
                subject=name,
                value=worst,
                tolerance=TAU_LNF,
            )
        )
    else:
        results.append(
            dormant(id=f"{prefix}.equilibrium", category=CATEGORY, subject=name, reason="ONE_PHASE")
        )
    # spec: as at C = 1, each phase's molar value at its own composition
    if point.spec is None:
        results.append(
            dormant(id=f"{prefix}.spec", category=CATEGORY, subject=name, reason="TP_POINT")
        )
    elif point.spec[0] == "beta":
        counted = _counted_many(active, families, candidates, single)
        results.append(_beta_spec(prefix, point, counted))
    elif point.spec_tolerance is None:
        results.append(
            unsupported(
                id=f"{prefix}.spec",
                category=CATEGORY,
                subject=name,
                reason="phase_check: no spec tolerance given",
            )
        )
    else:
        item, target = point.spec
        shifts = description.shifts if item == "h" else description.entropy_shifts
        achieved = 0.0
        for (values, root), total in zip(active, totals, strict=True):
            achieved += total * float(getattr(values, item).value[root, 0])
        for c, amount in zip(components, point.n, strict=True):
            achieved += amount * shifts.get(c, 0.0)
        results.append(
            evaluated(
                id=f"{prefix}.spec",
                category=CATEGORY,
                subject=name,
                value=target - achieved,
                tolerance=point.spec_tolerance,
            )
        )
    # stability: each active phase a trial on its own model over its support (its composition
    # outside it 0.0), on the root index its held root reads (W3 rulings §16.4), the reference
    # the first active phase whose support holds the point's, moved first (none: unsupported)
    phases = [
        (label, family, read, tuple((x[j] if j in support else 0.0) / total for j in order))
        for label, family, (_, read), x, total, support in zip(
            labels, families, active, point.compositions, totals, holds, strict=True
        )
    ]
    present = {i for i, amount in enumerate(point.n) if amount}
    reference = next((j for j, support in enumerate(holds) if present <= support), None)
    if reference is None:
        reason = f"phase_check: no active phase's support holds the point's (labels {labels})"
        results.append(
            unsupported(id=f"{prefix}.stability", category=CATEGORY, subject=name, reason=reason)
        )
        return (*results, *_edge_rows(point, prefix, reason))
    claimed = [ClaimedPhase(label, family, root, x) for label, family, root, x in phases]
    phases.insert(0, phases.pop(reference))
    trials = list(_closed_forms(face, point, phases))
    stability, search = _stability_many(
        prefix, name, entry, face, point, phases, trials, order, single, (claimed, reference)
    )
    results.append(_near(entry, stability))
    return (*results, *_saturation_many(face, single, point, stability, search))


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
    xs = []
    for x in point.compositions:
        total = sum(x)
        xs.append([a / total if total else math.nan for a in x])
    for b in range(len(families)):
        for a in range(b):
            if families[a] != families[b]:
                continue
            if max(abs(u - v) for u, v in zip(xs[a], xs[b], strict=True)) > TAU_COMP:
                continue
            if single and active is not None:
                ln_v = [
                    math.log(float(values.v.value[root, 0])) for values, root in active[a : b + 1]
                ]
                if abs(ln_v[-1] - ln_v[0]) > TAU_COMP:
                    continue
            elif single and point.roots[a] != point.roots[b]:
                continue
            return "duplicate"
    total = math.fsum(point.n)
    if any(amount < TAU_BETA * total for _, amount in point.phases):
        return "below_tau_beta"
    count = sum(1 for amount in point.n if amount > 0.0)
    if len(point.phases) > (count if point.spec is None else count + 1):
        return "slot_limit"
    return None


def _closed_forms(
    face: Any,
    point: PhasePoint,
    phases: list[tuple[str, str, int, tuple[float, ...]]],
) -> Iterator[tuple[str, tuple[float, ...]]]:
    """At a method declaring composition-free K (Q5.R4's `exact` at C > 1), each inactive
    model's one stationary point W_i = exp(d_i − ln φ_i^trial), d_i = ln x_i + ln φ_i(x) of the
    first active phase (its tm* is 1 − Σ W_i), in the face's component order; else nothing."""
    if not getattr(face, "composition_free_k", False):
        return
    _, family, root, x = phases[0]
    held = {model for _, model, _, _ in phases}
    t, p = np.array([point.temperature]), np.array([point.pressure])
    reference = face.evaluate(family, t, p, np.array([x])).ln_phi.value[root, 0]
    for model in face.phase_models:
        if model in held:
            continue
        ln_phi = face.evaluate(model, t, p, np.array([x])).ln_phi.value[0, 0]
        yield (
            model,
            tuple(
                math.exp(math.log(x[k]) + float(reference[k]) - float(ln_phi[k]))
                if x[k] > 0.0
                else 0.0
                for k in range(len(x))
            ),
        )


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


def _stability_many(
    prefix: str,
    name: str,
    entry: PointPhaseReport,
    face: Any,
    point: PhasePoint,
    phases: list[tuple[str, str, int, tuple[float, ...]]],
    trials: list[tuple[str, tuple[float, ...]]],
    order: list[int],
    single: bool,
    claim: tuple[list[ClaimedPhase], int],
) -> tuple[CheckResult, SearchResult | None]:
    """The entry's stability claim at C > 1 judged at its claim level (module docstring):
    a witness rechecked (Q5.A3); a pass by D4.1's search (`verify.tpd_search`) on the claim
    (`claim`: its phases in signature order and the reference's index); an `exact` pass also by
    `trials`, the closed forms. With the row, the search it ran (`None`: none ran)."""
    claimed = entry.phase_stability
    identifier = f"{prefix}.stability"

    def fail(reason: str, value: float | None = None) -> CheckResult:
        return CheckResult(
            id=identifier,
            category=CATEGORY,
            subject=name,
            result="fail",
            value=value,
            reason=reason,
        )

    if claimed.result == "unsupported":
        row = unsupported(id=identifier, category=CATEGORY, subject=name, reason=claimed.reason)
        return row, None
    _, family, root, x = phases[0]
    reference = (family, x, root)
    if claimed.witness is not None:
        witness = claimed.witness
        head = witness.trial.partition(".")[0]
        model = FLUID if single else head
        if model not in face.phase_models or "(" in witness.trial:
            return fail(f"witness trial {witness.trial!r} is not a fluid model of the face"), None
        w = tuple(witness.W[j] for j in order)
        check = recheck_witness(
            face, point.temperature, point.pressure, reference, (w, model, None), witness.tm
        )
        if math.isnan(check.tm):
            # an absent root (the face's fields NaN) is unanswered, not a witness (Q5.R5); the
            # stated witness still fails the row
            return fail(f"witness {witness.trial} unanswered: no root at (T, P) (Q5.R5)"), None
        verdict = "reproduced" if check.passed else "not reproduced"
        reason = (
            f"witness {witness.trial} {verdict} (Q5.A3): tm* = {check.tm!r} against the "
            f"claimed {witness.tm!r}"
        )
        return fail(reason, check.tm), None
    level = claimed.claim_level
    exact = level == CLAIM_EXACT and bool(getattr(face, "composition_free_k", False))
    if level != CLAIM_LOCAL and not exact:
        reason = (
            f"claim {level!r} at C > 1; {CLAIM_EXACT!r} needs composition-free K (Q5.R4), "
            f"else {CLAIM_LOCAL!r}"
        )
        return fail(reason), None
    found = tpd_search(face, point.temperature, point.pressure, *claim)
    judged = _searched(identifier, name, found)
    if judged is not None and judged.result == "fail" and claimed.reason == WITHIN_TAU_BETA:
        # VS1-WO1-Q1 (STAB1 review): the solver staged this set's witness and τ_β dropped its
        # slot; a retained witness here refutes nothing the claim states (never a pass)
        row = unsupported(id=identifier, category=CATEGORY, subject=name, reason=WITHIN_TAU_BETA)
        return row, found
    if judged is not None:
        return judged, found
    tm_min = found.value
    for model, w in trials if exact else ():
        tm = recheck_witness(
            face, point.temperature, point.pressure, reference, (w, model, None), 0.0
        ).tm
        if math.isnan(tm):
            # no root of the trial's model at (T, P): unanswered, not a witness (Q5.R5)
            continue
        if tm < -TAU_TM:
            return fail(f"witness {model} (tm* = {tm!r} < -{TAU_TM!r})"), found
        if tm_min is None or tm < tm_min:
            tm_min = tm
    row = CheckResult(
        id=identifier,
        category=CATEGORY,
        subject=name,
        result="pass",
        value=tm_min,
        reason="stable" if exact else LOCAL_LIMITATION,
    )
    return row, found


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

    def at(root: int, items: tuple[str, ...]) -> dict[str, float]:
        return {
            item: float(values.ln_phi.value[root, 0, k])
            if item == lnphi
            else float(getattr(values, item).value[root, 0])
            for item in items
        }

    # the active slots' held roots, each read on its density branch (rulings §12)
    read = [held_root(values, r) for r in point.roots]

    def answer(label: str, items: tuple[str, ...]) -> dict[str, float] | str:
        index = labels.index(label)
        root, at_root = point.roots[index], read[index]
        if at_root is None:
            return f"root_absent: no root {root} at T={point.temperature!r}, P={point.pressure!r}"
        return at(at_root, items)

    def trials() -> Iterator[tuple[str, dict[str, float] | str]]:
        active = {r for r in read if r is not None}
        held = [math.log(float(values.v.value[r, 0])) for r in sorted(active)]
        for root, here in enumerate(present):
            if not here or root in active:
                continue
            ln_v = math.log(float(values.v.value[root, 0]))
            if any(abs(ln_v - other) <= TAU_SAME_ROOT for other in held):
                continue  # an active slot's root (the solver's same-root rule)
            yield f"root[{root}]", at(root, (lnphi,))

    return answer, trials


def _models(
    face: Any,
    point: PhasePoint,
    components: Sequence[str],
    component: str,
    labels: tuple[str, ...],
    lnphi: str,
) -> tuple[
    Callable[[str, tuple[str, ...]], dict[str, float] | str],
    Callable[[], Iterator[tuple[str, dict[str, float] | str]]],
]:
    """A `split` method's answers at (T, P) on its face at a one-component support (ruling 9):
    each phase model evaluated once at the point's amounts (the face's component order, an absent
    component +0.0) on its one root; an active label by its model, every other model of the face
    an inactive candidate. A model the face does not hold, or without its root, is refused."""
    held = sorted(face.components) == sorted(components)
    # the point's amounts in the face's order; an absent component's −0.0 normalised to +0.0
    amounts = [point.n[components.index(c)] for c in face.components] if held else []
    n = np.array([[a if a != 0.0 else 0.0 for a in amounts]], dtype=float)
    k = face.components.index(component) if held else -1
    found: dict[str, Any] = {}

    def answer(label: str, items: tuple[str, ...]) -> dict[str, float] | str:
        if not held or label not in face.phase_models:
            return f"model_absent: {label} on the face's {face.phase_models}, {face.components}"
        if label not in found:
            found[label] = face.evaluate(
                label, np.array([point.temperature]), np.array([point.pressure]), n
            )
        values = found[label]
        if not bool(values.present[0, 0]):
            return f"root_absent: no root 0 at T={point.temperature!r}, P={point.pressure!r}"
        return {
            item: float(values.ln_phi.value[0, 0, k])
            if item == lnphi
            else float(getattr(values, item).value[0, 0])
            for item in items
        }

    def trials() -> Iterator[tuple[str, dict[str, float] | str]]:
        for model in face.phase_models:
            if model not in labels:
                yield model, answer(model, (lnphi,))

    return answer, trials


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
    components = method.describe().components
    candidates = tuple(model.phase for model in description.phase_models)
    labels = tuple(label for label, _ in point.phases)
    single = description.fluid_model == "single"
    face = getattr(method, "face", None) or delegated_face(method)
    found = [_fluid(label) if single else _slot_family(label, candidates) for label in labels]
    if None in found:
        return "a slot other than an unconfined fluid is not checked at C > 1"
    families = cast("list[str]", found)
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
    supports = getattr(face, "supports", {})
    holds = [
        frozenset(components.index(c) for c in supports.get(family, face.components))
        for family in families
    ]
    claimed: list[ClaimedPhase] = []
    for label, family, root, x, support in zip(
        labels, families, roots, point.compositions, holds, strict=True
    ):
        total = 0.0
        for amount in x:
            total += amount
        w = tuple((x[j] if j in support else 0.0) / total for j in order)
        read = _read_index(face, family, point, w, root, single)
        if isinstance(read, str):
            return read
        claimed.append(ClaimedPhase(label, family, read, w))
    present = {i for i, amount in enumerate(point.n) if amount}
    reference = next((j for j, support in enumerate(holds) if present <= support), None)
    if reference is None:
        return f"no active phase's support holds the point's (labels {labels})"
    return face, claimed, reference, order


def _read_index(
    face: Any, family: str, point: PhasePoint, w: tuple[float, ...], root: int, single: bool
) -> int | str:
    """The root index a `single` slot's held `root` reads at (T, P, w) on its density branch (W3
    rulings §12 rule 2, §16.4), else the `root_absent` refusal; a `split` family's `root` as is."""
    if not single:
        return root
    t, p = np.array([point.temperature]), np.array([point.pressure])
    read = held_root(face.evaluate(family, t, p, np.array([w])), root)
    if read is None:
        return f"root_absent: no root {root} at T={point.temperature!r}, P={point.pressure!r}"
    return read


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
