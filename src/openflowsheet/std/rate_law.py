"""The rate of a bound reaction as a row reads it (X13-spec 3.1; the kinetics kind `power_law`).

With a_c = x_c P/P°, x_c φ_c P/P° or (x_c/v)/(1 mol/m³), and k = k_ref exp(-(E_a/R)(1/T - 1/T_ref)):

    r = k Π a_c^α_c                                    irreversible
    r = k (Π a_c^α_c - K⁻¹ Π a_c^(α_c + ν_c))          reversible, ln K = -Σ ν_c g°_c/(RT)

A `RateState` holds T, P and x and the point's mean of each phase output, Σ_p n_p o_p / Σ_p n_p:
the one phase's value, and defined at any opening, so that no row reads a raw phase output (ADR
0065 D6). Every order is 0 or at least 1, so the rate has a derivative at an absent component.

At a dormant point the rate is undefined and its row swapped, but the backend evaluates every row
and refuses a NaN. So each quotient is `quotient`, which is 0 at a denominator 0.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

from openflowsheet.units_v2.types import BoundRate, BoundReaction

__all__ = [
    "RateState",
    "at_rest",
    "bound",
    "mean_output",
    "quotient",
    "rate_of",
    "rate_outputs",
]

R: Final = 8.31446261815324
P_STANDARD: Final = 1e5
#: Below the last digit of the square of any total amount, volume or temperature.
_TINY: Final = 1e-300


@dataclass(frozen=True)
class RateState:
    """Where a rate is evaluated. `mean` gives the point's mean of the named phase output."""

    temperature: Any
    pressure: Any
    fractions: Mapping[str, Any]
    mean: Callable[[str], Any]


def quotient(numerator: Any, denominator: Any) -> Any:
    """numerator/denominator, to rounding; 0 where the denominator is 0."""
    return numerator * denominator / (denominator * denominator + _TINY)


def bound(reaction: BoundReaction) -> BoundRate:
    """The reaction's rate; a unit that requires kinetics is never bound without one."""
    if reaction.kinetics is None:
        raise ValueError(f"reaction {reaction.id!r} has no rate")
    return reaction.kinetics


def _used(reaction: BoundReaction) -> list[str]:
    """The components in a product of the rate with a non-zero exponent."""
    rate = bound(reaction)
    reverse = _reverse(reaction) if rate.reversible else ()
    return list(dict.fromkeys(c for c, order in (*rate.orders, *reverse) if order))


def _reverse(reaction: BoundReaction) -> tuple[tuple[str, float], ...]:
    """The reverse orders α_c + ν_c."""
    orders = dict(bound(reaction).orders)
    nu = {c: p / q for c, p, q in reaction.stoichiometry}
    return tuple((c, orders.get(c, 0.0) + nu.get(c, 0.0)) for c in dict.fromkeys((*orders, *nu)))


def rate_outputs(reactions: Sequence[BoundReaction]) -> tuple[str, ...]:
    """The outputs a point needs for the rates of `reactions`: T, `v` for concentrations,
    `lnphi_<c>` for fugacities and `g_ig_<c>`, g°_c/(RT), for an equilibrium constant."""
    found = ["T"]
    for reaction in reactions:
        rate = bound(reaction)
        if rate.driving == "concentration":
            found.append("v")
        elif rate.driving == "fugacity":
            found.extend(f"lnphi_{c}" for c in _used(reaction))
        if rate.reversible:
            found.extend(f"g_ig_{c}" for c, _, _ in reaction.stoichiometry)
    return tuple(dict.fromkeys(found))


def mean_output(point: Any, output: str) -> Any:
    """Σ_p n_p o_p / Σ_p n_p over the candidate slots of the handle `point`."""
    total: Any = 0.0
    amount: Any = 0.0
    for slot in point.slots:
        total = total + point.amount_weighted(output, slot)
        amount = amount + point.amount(slot)
    return quotient(total, amount)


def _product(activity: Mapping[str, Any], orders: Sequence[tuple[str, float]]) -> Any:
    found: Any = 1.0
    for c, order in orders:
        if order:
            found = found * (activity[c] if order == 1.0 else activity[c] ** order)
    return found


def at_rest(reaction: BoundReaction, partial: Mapping[str, float]) -> bool:
    """Whether both terms of a reversible rate are exactly 0 at the partial pressures x_c P/P°
    (`reaction_at_rest`; a fugacity coefficient is never 0)."""
    if not bound(reaction).reversible:
        return False
    products = (
        _product(partial, orders) for orders in (bound(reaction).orders, _reverse(reaction))
    )
    return all(product == 0.0 for product in products)


def _activities(reaction: BoundReaction, state: RateState, a: Any) -> dict[str, Any]:
    driving = bound(reaction).driving
    if driving == "concentration":
        volume = state.mean("v")
        return {c: quotient(state.fractions[c], volume) for c in _used(reaction)}
    partial = state.pressure / P_STANDARD
    found = {c: state.fractions[c] * partial for c in _used(reaction)}
    if driving == "fugacity":
        found = {c: x * a.exp(state.mean(f"lnphi_{c}")) for c, x in found.items()}
    return found


def rate_of(reaction: BoundReaction, state: RateState, a: Any) -> Any:
    """r, mol/(m³ s), at `state` with the row algebra `a`."""
    rate = bound(reaction)
    activity = _activities(reaction, state, a)
    driving = _product(activity, rate.orders)
    if rate.reversible:
        ln_inverse: Any = 0.0
        for c, p, q in reaction.stoichiometry:
            ln_inverse = ln_inverse + p / q * state.mean(f"g_ig_{c}")
        driving = driving - a.exp(ln_inverse) * _product(activity, _reverse(reaction))
    k = rate.k_ref * a.exp(-(rate.e_a / R) * (quotient(1.0, state.temperature) - 1.0 / rate.t_ref))
    return k * driving
