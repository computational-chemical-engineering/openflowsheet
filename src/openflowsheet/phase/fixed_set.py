"""Equilibrium at a fixed phase set (ADR 0064 D1; LINE07-slice D-S3), C = 1.

**π = 1** is `material.point_eval.one_phase_temperature` (`material/point_solve.py`, the one π = 1
solver, D-S3), seeded and bracketed exactly as a declared-phase state point is, so a discovered
one-phase point and a declared one are the same floats. Its derivatives are the same function's
(`one_phase_sensitivities`).

**π = 2 = C + 1, C = 1** (D1's reduction): T = T_σ(P) (the method's `Tsat`), both phases evaluated
at (T_σ, P), inside the legacy guard's band, and the lever rule in the spec's quantity:
with F_p = Ḣ or Ṡ of the whole amount n at phase p (on the convention) and the spec's target t,
β = (t − F_L)/(F_V − F_L) (β is the first-listed phase's fraction; any order gives the same
system), n_V = β n, n_L = n − n_V. TP at π = 2 is undetermined (both T and P are fixed by
saturation, the split by nothing) and is refused.

**Derivatives** (IFT on the converged system T − T_σ(P) = 0, Σ_p F_p(T, P, n_p) − t = 0,
Σ_p n_p − n = 0). With τ' = dT_σ/dP, D = F_V − F_L and a = t − F_L, all at the whole amount:
dT/dn_c = dT/d(spec value) = +0.0 exactly, dT/dP = τ'; dβ = (da − β dD)/D with
dF_p/dP = F_p,T τ' + F_p,P, dF_p/dn_c = F_p,n_c, da/d(value) = ∂t/∂(value); dn_V = β dn + n dβ,
dn_L = dn − dn_V.

**PBETA, C = 1** (F6GAP rulings §2.1, §2.2; ADR 0064 Amendment 9): the same reduction with the
lever β given, so π = 2 at every β ∈ [0, 1], edges included: T = T_σ(P), n_V = β n,
n_L = n − n_V, by family (VAPOR, LIQUID), not by list position. Rows, each one rounding or none:
dT/dn_c = dT/dβ = +0.0, dT/dP = τ'; dn_V/dn_c = β, dn_V/dβ = n, dn_V/dP = +0.0;
dn_L/dn_c = 1.0 − β, dn_L/dβ = 0.0 − n, dn_L/dP = +0.0. Residual 0.0, no iteration.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.phase_id import PhaseSet
from openflowsheet.material.point_eval import (
    Partials,
    evaluate_state,
    extensive,
    one_phase_sensitivities,
    one_phase_temperature,
    spec_target,
)
from openflowsheet.material.point_solve import PointSolveError
from openflowsheet.phase.types import FlashError, Spec, spec_form

if TYPE_CHECKING:
    from openflowsheet.material.point_eval import EvaluatingMethod

__all__ = ["FixedSetSolution", "LeverRule", "lever_rule", "solve_fixed_set"]


@dataclass(frozen=True, slots=True)
class FixedSetSolution:
    """T and each active phase's total amount (signature order), their rows over the inputs
    (amounts, then the spec values in spec order), the spec row's residual and the π = 1 solve's
    iterations."""

    temperature: float
    amounts: tuple[float, ...]
    temperature_row: tuple[float, ...]
    amount_rows: tuple[tuple[float, ...], ...]
    residual: float
    iterations: int


def _sum(values: tuple[float, ...]) -> float:
    total = 0.0
    for value in values:
        total += value
    return total


@dataclass(frozen=True, slots=True)
class LeverRule:
    """The C = 1 lever rule at saturation (module docstring): T_σ(P) and dT_σ/dP, each active
    phase's `extensive` (F_p and its partials) at the whole amount, F_1 − F_2, β and the two
    amounts (β n, n − β n)."""

    temperature: float
    slope: float
    partials: tuple[Partials, ...]
    spread: float
    beta: float
    amounts: tuple[float, float]


def _saturation(
    method: EvaluatingMethod,
    family: str,
    n: tuple[float, ...],
    pressure: float,
    context: EvaluationContext,
) -> tuple[float, float]:
    """T_σ(P) and dT_σ/dP: the method's `Tsat` read at the family `family`, the amounts n and the
    low end of its T box. Raises `FlashError` with the method's refusal verbatim."""
    saturation = evaluate_state(
        method, family, n, method.describe().domain["T"][0], pressure, ("Tsat",), context
    )
    if isinstance(saturation, str):
        raise FlashError(saturation)
    return float(saturation.values["Tsat"]), float(saturation.derivatives["Tsat"]["P"])


def lever_rule(
    method: EvaluatingMethod,
    active: PhaseSet,
    n: tuple[float, ...],
    name: str,
    target: float,
    pressure: float,
    context: EvaluationContext,
) -> LeverRule:
    """The lever rule of the two phases `active` at (n, P) and the spec target `target` of the
    quantity `name`, as the fixed-set solve and `phase.flash.discover` both compute it. Raises
    `FlashError`."""
    total = _sum(n)
    temperature, slope = _saturation(method, active[0].family, n, pressure, context)
    partials = []
    for phase in active:
        found = evaluate_state(method, phase.family, n, temperature, pressure, (name,), context)
        if isinstance(found, str):
            raise FlashError(f"{phase.render()} at saturation: {found}")
        partials.append(extensive(method, name, found, n))
    (f_1, _, _, _), (f_2, _, _, _) = partials
    spread = f_1 - f_2
    beta = (target - f_2) / spread
    first = beta * total
    return LeverRule(temperature, slope, tuple(partials), spread, beta, (first, total - first))


def solve_fixed_set(
    method: EvaluatingMethod,
    active: PhaseSet,
    inputs: tuple[float, ...],
    spec: Spec,
    masses: tuple[float, ...],
    context: EvaluationContext,
) -> FixedSetSolution:
    """The equilibrium at `active` (one or two phases, C = 1). Raises `FlashError`."""
    form = spec_form(spec)
    if form is None:
        raise FlashError(f"no spec form for {spec}")
    count = len(masses)
    n = inputs[:count]
    values = dict(zip((name for name, _ in spec), inputs[count:], strict=True))
    kinds = dict(spec)
    pressure = values["P"]
    total = _sum(n)
    mass = 0.0
    for amount, molar_mass in zip(n, masses, strict=True):
        mass += molar_mass * amount
    if form == "PBETA":
        return _beta_split(method, active, n, spec, values, context)
    amount_row = tuple(1.0 for _ in n) + (0.0, 0.0)
    if len(active) == 1:
        family = active[0].family
        if form == "TP":
            temperature, iterations, residual = values["T"], 0, 0.0
        else:
            name = "h" if form == "PH" else "s"
            target, _ = spec_target(kinds[name], values[name], n, masses, mass)
            try:
                solved = one_phase_temperature(method, family, n, name, target, pressure, context)
            except PointSolveError as error:
                raise FlashError(str(error)) from error
            temperature, iterations = solved.temperature, solved.iterations
            residual = solved.sample.residual
        items = ("h", "s") if form == "PS" else ("h",)
        found = evaluate_state(method, family, n, temperature, pressure, items, context)
        if isinstance(found, str):
            raise FlashError(found)
        d_n, d_value, d_p = one_phase_sensitivities(form, method, found, n, values, kinds, masses)
        row = list(d_n)
        for quantity, _ in spec:
            row.append(d_p if quantity == "P" else d_value)
        return FixedSetSolution(
            temperature, (total,), tuple(row), (amount_row,), residual, iterations
        )
    if len(active) != 2:
        raise FlashError(f"{len(active)} phases at C = 1")
    if form == "TP":
        raise FlashError("tp_two_phase_undetermined: at C = 1 T and P fix no split")
    name = "h" if form == "PH" else "s"
    target, target_n = spec_target(kinds[name], values[name], n, masses, mass)
    kind = kinds[name]
    d_target = mass if kind.startswith("specific") else total if kind.startswith("molar") else 1.0
    lever = lever_rule(method, active, n, name, target, pressure, context)
    temperature, slope, spread, beta = lever.temperature, lever.slope, lever.spread, lever.beta
    amounts = lever.amounts
    (_, t_1, p_1, n_1), (_, t_2, p_2, n_2) = lever.partials
    # the residual at the answer: the spec row over the phases at their amounts
    support = [c for c in range(count) if n[c]]
    achieved = 0.0
    for phase, amount in zip(active, amounts, strict=True):
        own = tuple(amount if c in support else 0.0 for c in range(count))
        found = evaluate_state(method, phase.family, own, temperature, pressure, (name,), context)
        if isinstance(found, str):
            raise FlashError(f"{phase.render()} at saturation: {found}")
        achieved += extensive(method, name, found, own)[0]
    # IFT rows, in input order: the amounts, then the spec values in spec order
    dp_1, dp_2 = t_1 * slope + p_1, t_2 * slope + p_2
    first_row: list[float] = []
    for c in range(count):
        d_a = target_n[c] - n_2[c]
        d_spread = n_1[c] - n_2[c]
        first_row.append(beta + total * (d_a - beta * d_spread) / spread)
    temperature_row = [0.0 for _ in n]
    for quantity, _ in spec:
        if quantity == "P":
            first_row.append(total * (-dp_2 - beta * (dp_1 - dp_2)) / spread)
            temperature_row.append(slope)
        else:
            first_row.append(total * d_target / spread)
            temperature_row.append(0.0)
    second_row = tuple(a - b for a, b in zip(amount_row, first_row, strict=True))
    return FixedSetSolution(
        temperature,
        amounts,
        tuple(temperature_row),
        (tuple(first_row), second_row),
        achieved - target,
        0,
    )


def _beta_split(
    method: EvaluatingMethod,
    active: PhaseSet,
    n: tuple[float, ...],
    spec: Spec,
    values: dict[str, float],
    context: EvaluationContext,
) -> FixedSetSolution:
    """The PBETA reduction at C = 1 (module docstring): the saturated pair at T_σ(P) with the
    given β. Raises `FlashError`."""
    if len(active) != 2 or {phase.family for phase in active} != {"VAPOR", "LIQUID"}:
        raise FlashError(f"beta/P at C = 1 is the saturated pair, not {active}")
    total = _sum(n)
    beta, pressure = values["beta"] + 0.0, values["P"]  # −0.0 is the +0.0 edge (§2.3)
    temperature, slope = _saturation(method, active[0].family, n, pressure, context)
    vapour = beta * total
    temperature_row = [0.0 for _ in n]
    vapour_row = [beta for _ in n]
    liquid_row = [1.0 - beta for _ in n]
    for quantity, _ in spec:
        temperature_row.append(slope if quantity == "P" else 0.0)
        vapour_row.append(0.0 if quantity == "P" else total)
        liquid_row.append(0.0 if quantity == "P" else 0.0 - total)
    by_family = {
        "VAPOR": (vapour, tuple(vapour_row)),
        "LIQUID": (total - vapour, tuple(liquid_row)),
    }
    amounts, rows = zip(*(by_family[phase.family] for phase in active), strict=True)
    return FixedSetSolution(temperature, amounts, tuple(temperature_row), rows, 0.0, 0)
