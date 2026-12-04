"""The verifier's phase check at C = 1 (ADR 0064 D7; LINE07-slice D-S6 (5), SL-14).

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
  (Ḣ or Ṡ plus Σ_c n_c Δ_c), within the caller's tolerance; at a TP point not applicable;
- `stability`: the claim is `exact` (the scalar test, ADR 0064 D2), tm* = ln φ_trial − ln φ_ref
  of every inactive candidate the method answers at (T, P) is ≥ 0, and the entry's result agrees.

The spec row is what fixes the lever rule at π = 2: with T = Tsat(P), ln f, the balance and the
amounts' signs are all unchanged by moving amount from one phase to the other, so a shifted β is
caught by `spec` alone. Its tolerance is the caller's (SL-17 states the run's); this module holds
no default. A candidate the method refuses at (T, P) is the method's admissibility decision
(Q5.R5), not a witness, as in the solver. By the same reading, an **active** phase the method
refuses by its phase rule (`phase_not_stable`: a VAPOR below saturation outside the legacy band)
is that decision against the point's own set, so `stability` fails (F5 slice review F-6), and
`equilibrium` and `spec`, which need that phase's answer, are `unsupported`; any other refusal of
an active phase leaves all three `unsupported`. Labels other than a first, unqualified slot (C > 1,
FLUID) are F5-WO4's W4 part: such a point's checks are `unsupported`.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.state import EvaluationState
from openflowsheet.thermo import PropertyRequest
from openflowsheet.verify import CheckResult, dormant, evaluated, unsupported
from openflowsheet.verify.kind_tolerance import KIND_TOLERANCE
from openflowsheet.verify.phase_report import PointPhaseReport

if TYPE_CHECKING:
    from openflowsheet.methods.compose import ComposedProvider
    from openflowsheet.methods.native import NativeProvider

__all__ = ["CLAIM_EXACT", "TAU_LNF", "PhasePoint", "phase_check"]

#: O-2's target for |ln f_V − ln f_L| at a converged π = 2 point (D-S6 (5)).
TAU_LNF: Final = 1e-10
#: The claim of the one-component test.
CLAIM_EXACT: Final = "exact"
CATEGORY: Final = "phase_admissibility"
#: The refusal of the methods' phase rule (`thermo/iapws95.py`, `thermo/coolprop_heos.py`): the
#: method does not answer the requested phase at (T, P), its admissibility decision (Q5.R5).
PHASE_RULE_REFUSAL: Final = "phase_not_stable"


@dataclass(frozen=True, slots=True)
class PhasePoint:
    """A converged state point as the run's state gives it.

    `n` is the point's component amounts (the method's component order, mol/s); `phases` the
    active phases' renderings and amounts (mol/s) in signature order; `spec` the point's second
    spec as `("h", Ḣ)` in W or `("s", Ṡ)` in W/K on the method's convention, `None` for TP, with
    `spec_tolerance` in the same unit."""

    point_id: str
    n: tuple[float, ...]
    temperature: float
    pressure: float
    phases: tuple[tuple[str, float], ...]
    spec: tuple[str, float] | None = None
    spec_tolerance: float | None = None


def _family(label: str, candidates: Sequence[str]) -> str | None:
    """The family of a first, unqualified slot that is one of `candidates`, else `None`."""
    return label if label in candidates else None


def phase_check(
    method: ComposedProvider | NativeProvider,
    point: PhasePoint,
    entry: PointPhaseReport,
    context: EvaluationContext,
) -> tuple[CheckResult, ...]:
    """D-S6 (5) on one point: the six checks of the module's table, in that order."""
    name = point.point_id
    prefix = f"{CATEGORY}.{name}"
    components = method.describe().components
    description = method.describe_method()
    candidates = tuple(model.phase for model in description.phase_models)
    support = [c for c, amount in zip(components, point.n, strict=True) if amount]
    labels = tuple(label for label, _ in point.phases)
    families = [_family(label, candidates) for label in labels]
    if len(support) != 1 or description.fluid_model != "split" or None in families:
        reason = f"phase_check: C = {len(support)}, {description.fluid_model}, labels {labels}"
        return tuple(
            unsupported(id=f"{prefix}.{check}", category=CATEGORY, subject=name, reason=reason)
            for check in ("signature", "amounts", "balance", "equilibrium", "spec", "stability")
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

    items = (lnphi,) if point.spec is None else (lnphi, point.spec[0])
    active: dict[str, dict[str, float]] = {}
    for label in labels:
        found = answer(label, items)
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
            return tuple(results)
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
    results.append(_stability(prefix, name, entry, candidates, labels, reference, answer, lnphi))
    return tuple(results)


def _stability(
    prefix: str,
    name: str,
    entry: PointPhaseReport,
    candidates: Sequence[str],
    labels: tuple[str, ...],
    reference: float,
    answer: Callable[[str, tuple[str, ...]], dict[str, float] | str],
    lnphi: str,
) -> CheckResult:
    """The scalar test re-run over the inactive candidates, and the entry's claim judged by it."""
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
    for family in candidates:
        if family in labels:
            continue
        found = answer(family, (lnphi,))
        if isinstance(found, str):
            continue  # the method's admissibility decision (Q5.R5), not a witness
        tm = found[lnphi] - reference
        if tm_min is None or tm < tm_min:
            tm_min, trial = tm, family
    witness = trial if tm_min is not None and tm_min < 0.0 else None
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
