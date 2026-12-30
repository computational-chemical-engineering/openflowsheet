"""The gas of F7's group tank computed outside the library: nothing here comes from `openflowsheet`,
and the extent and the temperature are found by bisection. Not collected.

True species MEA (A), CO2 (B), H2O (W) and MEACOOH (D), an ideal gas at P° = 1 bar datum, with
A + B = D at equilibrium. The amounts given are those of the groups, `n` = (CO2, H2O, MEA): at the
extent xi the species are A = n_MEA - xi, B = n_CO2 - xi, W = n_H2O, D = xi. The constants are
synthetic. The numbers are `float` or `mpmath.mpf`, as given."""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Final

import mpmath
from scipy.integrate import solve_ivp


@dataclass(frozen=True)
class Gas:
    R: float = 8.31446261815324
    P0: float = 1e5
    T0: float = 298.15
    #: J/(mol K), of CO2, H2O, MEA.
    cp: tuple[float, float, float] = (40.0, 34.0, 90.0)
    #: The reaction A + B = D: J/mol and J/(mol K) at T0, and the change of c_p.
    dh: float = -5.0e4
    ds: float = -120.0
    dcp: float = 5.0


GAS: Final = Gas()


def _log(x: Any) -> Any:
    return mpmath.log(x) if isinstance(x, mpmath.mpf) else math.log(x)


def _root(rising: Callable[[Any], Any], low: Any, high: Any) -> Any:
    """The zero of the increasing function `rising` between `low` and `high`, to the last digit."""
    while True:
        middle = (low + high) / 2
        if not low < middle < high:
            return middle
        if rising(middle) < 0:
            low = middle
        else:
            high = middle


def heat(t: Any) -> Any:
    """The enthalpy of the reaction, J/mol."""
    return GAS.dh + GAS.dcp * (t - GAS.T0)


def ln_k(t: Any) -> Any:
    entropy = GAS.ds + GAS.dcp * _log(t / GAS.T0)
    return (entropy - heat(t) / t) / GAS.R


def species(n: Sequence[Any], xi: Any) -> tuple[Any, Any, Any, Any]:
    """A, B, W, D."""
    carbon, water, amine = n
    return amine - xi, carbon - xi, water, xi


def extent(n: Sequence[Any], t: Any, *, p: Any = None, v: Any = None) -> Any:
    """xi at (T, P) or at (T, V): the product of y_i P/P° to the powers of the reaction is K."""

    def excess(xi: Any) -> Any:
        a, b, w, d = species(n, xi)
        total = a + b + w + d
        pressure = total * GAS.R * t / v if p is None else p
        return _log(d) - _log(a) - _log(b) + _log(total * GAS.P0 / pressure) - ln_k(t)

    limit = min(n[0], n[2])
    return _root(excess, 0 * limit, limit) if limit > 0 else 0 * limit


def enthalpy(n: Sequence[Any], xi: Any, t: Any) -> Any:
    """J, of the whole mixture."""
    sensible = sum(k * c for k, c in zip(n, GAS.cp, strict=True)) * (t - GAS.T0)
    return sensible + xi * heat(t)


def gibbs(n: Sequence[Any], t: Any, p: Any, xi: Any = None) -> Any:
    """J, of the whole mixture, at equilibrium unless `xi` is given."""
    xi = extent(n, t, p=p) if xi is None else xi
    amounts = species(n, xi)
    total = sum(amounts)
    warm = [c * (t - GAS.T0) - t * c * _log(t / GAS.T0) for c in GAS.cp]
    carbon, water, amine = warm
    pure = (amine, carbon, water, amine + carbon - GAS.R * t * ln_k(t))
    return sum(
        k * (g + GAS.R * t * _log(k / total * p / GAS.P0))
        for k, g in zip(amounts, pure, strict=True)
        if k > 0
    )


@dataclass(frozen=True)
class State:
    t: Any
    p: Any
    xi: Any


def contents(n: Sequence[Any], u: Any, v: Any, *, reacts: bool = True) -> State:
    """T, P and the extent of the groups `n` with the internal energy `u` in the volume `v`."""

    def at(t: Any) -> Any:
        return extent(n, t, v=v) if reacts else 0 * t

    def missing(t: Any) -> Any:
        xi = at(t)
        return enthalpy(n, xi, t) - (sum(n) - xi) * GAS.R * t - u

    one = u / u
    t = _root(missing, 200 * one, 1000 * one)
    xi = at(t)
    return State(t, (sum(n) - xi) * GAS.R * t / v, xi)


@dataclass(frozen=True)
class Tank:
    """The vessel of `v` m3 with the constant feed `feed`, mol/s, of `h` J/s, the duty
    `duty` + `ramp` t, W, and the constant outlet flow `out`, mol/s of groups. An outlet that is not
    closed takes as much as the feed brings, so that the amount held is constant."""

    v: float
    feed: tuple[float, ...]
    h: float
    duty: float
    ramp: float
    out: float
    held: tuple[float, ...]
    energy: float
    reacts: bool = True

    def __post_init__(self) -> None:
        assert self.out in (0.0, sum(self.feed))

    def amounts(self, t: float) -> tuple[float, ...]:
        """Closed form."""
        if self.out == 0.0:
            return tuple(n + f * t for n, f in zip(self.held, self.feed, strict=True))
        total = sum(self.held)
        left = math.exp(-self.out * t / total)
        last = [total * f / self.out for f in self.feed]
        return tuple(e + (n - e) * left for n, e in zip(self.held, last, strict=True))

    def energies(self, times: Sequence[float]) -> list[float]:
        """Closed form with the outlet closed; else its balance integrated by DOP853."""

        def closed(t: float) -> float:
            return self.energy + (self.h + self.duty) * t + self.ramp * t**2 / 2

        if self.out == 0.0:
            return [closed(t) for t in times]

        def rate(t: float, u: Any) -> list[float]:
            n = self.amounts(t)
            state = contents(n, float(u[0]), self.v, reacts=self.reacts)
            carried = (float(u[0]) + state.p * self.v) * self.out / sum(n)
            return [self.h + self.duty + self.ramp * t - carried]

        span, start = (0.0, max(times)), [self.energy]
        found = solve_ivp(rate, span, start, "DOP853", list(times), rtol=1e-12, atol=1e-8)
        assert found.success
        return [float(u) for u in found.y[0]]

    def states(self, times: Sequence[float], energies: Sequence[float]) -> list[State]:
        """T, P and the extent at `times`, where the energy held is `energies`."""
        return [
            contents(self.amounts(t), u, self.v, reacts=self.reacts)
            for t, u in zip(times, energies, strict=True)
        ]
