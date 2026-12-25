"""V6 (X13-spec section 4): the extents of a unit with reaction rates, judged by the verifier's own
rate law and equilibrium constants. It reads the revision (ν, orders, constants), the records, the
fresh method and the bound claim of the unit's point `rx`; it imports no solver code.

- `rate.<unit>.<r>`: |ξ_r - V r_r| within the flow tolerance.
- `rate_direction.<unit>.<r>`, for a reversible reaction: ξ_r and ln(K/Q) do not have opposite
  signs. An extent within the flow tolerance has no sign, nor an |ln(K/Q)| within V2's tolerance.
- `rate_at_rest.<unit>.<r>`, where the run or the verifier finds both terms of a reversible rate
  exactly 0: they agree, so that the notice `reaction_at_rest` is present exactly then.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Final

import numpy as np

from openflowsheet.verify import CheckResult, evaluated, unsupported
from openflowsheet.verify.reaction_check import (
    AFFINITY_TOLERANCE,
    GAS_CONSTANT,
    P_STANDARD,
    ClaimedPhase,
    Mixture,
    standard_gibbs,
)

__all__ = [
    "KineticUnit",
    "RateTerms",
    "activities_of",
    "rate_at",
    "rate_checks",
    "rest_checks",
]

_CATEGORY: Final = "residual"


@dataclass(frozen=True)
class RateTerms:
    """One reaction as the revision states it, in SI: ν and the orders by component."""

    reaction: str
    extent: str
    nu: Mapping[str, float]
    driving: str
    k_ref: float
    t_ref: float
    e_a: float
    orders: Mapping[str, float]
    reversible: bool

    def exponents(self, *, reverse: bool) -> dict[str, float]:
        """α_c, or α_c + ν_c, of the components where it is not zero."""
        found = dict(self.orders)
        for c, nu in self.nu.items() if reverse else ():
            found[c] = found.get(c, 0.0) + nu
        return {c: order for c, order in found.items() if order != 0.0}


@dataclass(frozen=True)
class KineticUnit:
    """A unit's rates with its volume, its extents at x, the flow tolerance and the reactions the
    run says are at rest."""

    unit: str
    volume: float
    rates: tuple[RateTerms, ...]
    extents: Mapping[str, float]
    tolerance: float
    resting: frozenset[str] = frozenset()


def _molar_volume(mixture: Mixture, phase: ClaimedPhase) -> float:
    at = np.array([mixture.temperature]), np.array([mixture.pressure])
    values = mixture.face.evaluate("FLUID", *at, np.array([phase.amounts]))
    return float(np.asarray(values.v.value)[phase.root, 0])


def _ln_phi(mixture: Mixture, phase: ClaimedPhase) -> list[float]:
    at = np.array([mixture.temperature]), np.array([mixture.pressure])
    values = mixture.face.evaluate("FLUID", *at, np.array([phase.amounts]))
    return [float(f) for f in np.asarray(values.ln_phi.value)[phase.root, 0]]


def _activities(mixture: Mixture, phase: ClaimedPhase, driving: str) -> dict[str, float]:
    """a_c of every component of `phase` for the driving force `driving`."""
    names = [c for c, _ in mixture.records]
    total = math.fsum(phase.amounts)
    fractions = {c: n / total for c, n in zip(names, phase.amounts, strict=True)}
    ln_phi: Mapping[str, float] = {}
    if driving == "fugacity":
        ln_phi = dict(zip(names, _ln_phi(mixture, phase), strict=True))
    volume = _molar_volume(mixture, phase) if driving == "concentration" else None
    return activities_of(driving, fractions, mixture.pressure, ln_phi, volume)


def activities_of(
    driving: str,
    fractions: Mapping[str, float],
    pressure: float,
    ln_phi: Mapping[str, float],
    volume: float | None,
) -> dict[str, float]:
    """a_c for the driving force `driving`, which reads ln φ_c or the molar volume, or neither."""
    if driving == "concentration":
        if volume is None:
            raise ValueError("a concentration needs the molar volume")
        return {c: x / volume for c, x in fractions.items()}
    ratio = pressure / P_STANDARD
    if driving == "partial_pressure":
        return {c: x * ratio for c, x in fractions.items()}
    return {c: x * math.exp(ln_phi[c]) * ratio for c, x in fractions.items()}


def rate_at(
    rate: RateTerms,
    temperature: float,
    activity: Mapping[str, float],
    standard: Mapping[str, float | None],
) -> float:
    """r, mol/(m³ s), at the activities and at g°_c/(RT) `standard`."""
    driving = _product(activity, rate.exponents(reverse=False))
    if rate.reversible:
        ln_inverse = math.fsum(nu * (standard[c] or 0.0) for c, nu in rate.nu.items())
        driving -= math.exp(ln_inverse) * _product(activity, rate.exponents(reverse=True))
    slope = -(rate.e_a / GAS_CONSTANT) * (1.0 / temperature - 1.0 / rate.t_ref)
    return rate.k_ref * math.exp(slope) * driving


def rest_checks(
    one: KineticUnit, fractions: Mapping[str, float], pressure: float
) -> list[CheckResult]:
    """`rate_at_rest` of each reversible reaction at the outlet of a unit that V7 judges."""
    activity = activities_of("partial_pressure", fractions, pressure, {}, None)
    found = []
    for rate in one.rates:
        orders = (rate.exponents(reverse=way) for way in (False, True))
        rests = rate.reversible and all(_product(activity, o) == 0.0 for o in orders)
        told = rate.reaction in one.resting
        if rests or told:
            found.append(_row("rate_at_rest", one, rate, float(rests != told), 0.0))
    return found


def _product(activity: Mapping[str, float], orders: Mapping[str, float]) -> float:
    found = 1.0
    for c, order in orders.items():
        found *= math.pow(activity[c], order)
    return found


def _constant(rate: RateTerms, mixture: Mixture) -> float:
    """ln K of the reaction from the records' formation data; NaN without them."""
    names = [c for c, _ in mixture.records]
    standard = dict(zip(names, standard_gibbs(mixture), strict=True))
    held = [(nu, standard[c]) for c, nu in rate.nu.items()]
    return -math.fsum(nu * (math.nan if g is None else g) for nu, g in held)


def _log(value: float) -> float:
    return math.log(value) if value > 0.0 else -math.inf


def _reversible_rows(
    one: KineticUnit, rate: RateTerms, ln_k: float, forward: float, backward: float
) -> list[CheckResult]:
    """`rate_direction` and `rate_at_rest` of a reversible reaction with the products `forward`,
    Π a^α, and `backward`, Π a^(α+ν): Q = backward/forward."""
    extent, told = one.extents[rate.extent], rate.reaction in one.resting
    rests = forward == 0.0 and backward == 0.0
    drive = 0.0 if rests else ln_k + _log(forward) - _log(backward)
    signed = abs(extent) > one.tolerance
    against = max(0.0, -math.copysign(1.0, extent) * drive) if signed else 0.0
    found = [_row("rate_direction", one, rate, against, AFFINITY_TOLERANCE)]
    if rests or told:
        found.append(_row("rate_at_rest", one, rate, float(rests != told), 0.0))
    return found


def _judged(
    one: KineticUnit, rate: RateTerms, mixture: Mixture, phase: ClaimedPhase
) -> list[CheckResult]:
    activity = _activities(mixture, phase, rate.driving)
    driving, found = _product(activity, rate.exponents(reverse=False)), []
    if rate.reversible:
        backward, ln_k = _product(activity, rate.exponents(reverse=True)), _constant(rate, mixture)
        found = _reversible_rows(one, rate, ln_k, driving, backward)
        driving -= math.exp(-ln_k) * backward
    slope = -(rate.e_a / GAS_CONSTANT) * (1.0 / mixture.temperature - 1.0 / rate.t_ref)
    off = one.extents[rate.extent] - one.volume * rate.k_ref * math.exp(slope) * driving
    return [_row("rate", one, rate, off, one.tolerance), *found]


def _row(
    name: str, one: KineticUnit, rate: RateTerms, value: float, tolerance: float
) -> CheckResult:
    return evaluated(
        id=f"{name}.{one.unit}.{rate.reaction}",
        category=_CATEGORY,
        subject=one.unit,
        value=abs(value),
        tolerance=tolerance,
    )


def rate_checks(one: KineticUnit, mixture: Mixture) -> list[CheckResult]:
    """V6 of each of `one`'s reactions at the claimed `mixture` (module docstring)."""
    if len(mixture.phases) != 1:
        reason = "a rate is defined in one phase"
    elif mixture.face is None and any(r.driving != "partial_pressure" for r in one.rates):
        reason = "the method serves no fugacity or volume to the check"
    else:
        (phase,) = mixture.phases
        return [row for rate in one.rates for row in _judged(one, rate, mixture, phase)]
    return [unsupported(id=f"rate.{one.unit}", category=_CATEGORY, subject=one.unit, reason=reason)]
