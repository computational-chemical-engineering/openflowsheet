"""The counterexamples of docs/reviews/LINE08-X13-review2.md, on the check's own march.

The method is a cheap one, an ideal gas with constant heat capacities and the formation data of the
tests' records, so that the march's own code runs about 50 times faster; nothing else is replaced.

`series`: shift and methanation from CO and H2O alone, with a fast first element. Rounding puts the
CH4 of Newton's first move below zero, at every length of the step, and `_March.divided` gives up or
divides by zero. The same with amounts down to -1e-15 of the feed read as zero. That was at
54c7cd6ea; since X13-WO21 the check reads them so itself, and all pass on both lines.
`rounding`: right outlets whose verdict changes when k_ref moves in its last digits.

`python -m benchmarks.x13.jump_rule_review2` prints both; about four minutes on one core."""

from __future__ import annotations

import collections
import math
from dataclasses import replace
from types import SimpleNamespace
from typing import Any, Final
from unittest import mock

import numpy as np

from benchmarks.x13 import two_outlets as scan
from openflowsheet.verify import plug_flow_check as v7
from openflowsheet.verify.rate_check import RateTerms

GAS: Final = 8.31446261815324
CP: Final = {"CO": 30.0, "H2O": 36.0, "CO2": 47.0, "H2": 29.5, "CH4": 50.0}
#: Feed T in K, N, k at 500 K and E_a in J/mol of the shift, and the same of methanation.
SERIES: Final = (
    (620.0854457615327, 4, 2.325605468070257, 284649.1014004945, 87.90443600815145, 137682.01),
    (475.40058697844245, 64, 31.834012266368106, 142978.38050539093, 1.10178, 243238.733),
    (497.29618969452747, 4, 16.859996145714085, 149981.97066379205, 1.29360, 183221.298),
    (682.0283552536434, 8, 46.55562650882352, 271329.3550124823, 142.07884, 164930.264),
    (581.7671848480386, 32, 114.38376721746243, 162781.33367115768, 21.19554, 185873.139),
)
#: N, the shift's k and E_a, methanation's; H2 0.05 and CH4 0.01 mol/s fed at 500 K.
ROUNDING: Final = (
    (32, 0.7070113655150246, 176961.0, 0.0002035958460407169, 38729.0),
    (8, 0.7253782618957739, 128456.0, 0.000984816828036572, 35657.0),
)


class Cheap:
    """An ideal gas of constant heat capacities, with what the march reads of a method."""

    def __init__(self, names: tuple[str, ...]) -> None:
        self.formed = np.array([scan._formed(c, "h") for c in names])
        self.entropy = np.array([scan._formed(c, "s") for c in names])
        self.cp = np.array([CP[c] for c in names])
        self.ln_phi = dict.fromkeys(names, 0.0)
        self.face = None

    def describe(self) -> Any:
        return SimpleNamespace(domain={"T": (200.0, 1500.0)}, data_sha256="cheap")

    def fluid(self, temperature: float, amounts: Any, pressure: float) -> v7._Fluid:
        flow = float(amounts @ (self.formed + self.cp * (temperature - 298.15)))
        return v7._Fluid(flow, self.ln_phi, GAS * temperature / pressure)

    def gibbs(self, temperature: float) -> list[float]:
        h = self.formed + self.cp * (temperature - 298.15)
        s = self.entropy + self.cp * math.log(temperature / 298.15)
        return list(map(float, (h - temperature * s) / (GAS * temperature)))


class March(v7._March):
    """The check's march on `Cheap`; amounts from -`allowed` of the largest feed read as zero."""

    allowed = 0.0

    def _fluid(self, temperature: float, amounts: Any) -> v7._Fluid:
        found: v7._Fluid = self.provider.fluid(temperature, amounts, self.one.pressure)
        return found

    def stage(self, y: Any, raised: float = 0.0) -> Any:
        low = float((np.array(self.one.feed) + self.nu @ y[:-1]).min()) + raised
        if -self.allowed * self.scale <= low < 0.0:
            raised -= low * (1.0 + 1e-9)
        return super().stage(y, raised)


def reactor(laws: scan.Laws, feed: dict[str, float], t: float) -> tuple[Any, ...]:
    """Adiabatic, 1 m3, 1 bar, with the laws of `two_outlets.reactor`."""
    method = Cheap(tuple(feed))
    rates = tuple(
        RateTerms(f"r{i}", "xi", dict(nu), "fugacity", k, 500.0, e_a, dict(orders), True)
        for i, (nu, orders, k, e_a) in enumerate(laws, 1)
    )
    amounts = tuple(feed.values())
    flow = method.fluid(t, np.array(amounts), 1e5).enthalpy_flow
    one = v7.PlugUnit("R", 1, 1.0, rates, amounts, flow, 0.0, 1e5, None, t, (0.0,) * len(rates))
    return one, method, [(c, {}) for c in feed]


def march(given: tuple[Any, ...]) -> March:
    one, method, records = given
    return March(one, method, records, "FLUID", "x")


def two(k: float, e_a: float, k_2: float, e_2: float) -> scan.Laws:
    third = {"CO": 1.0, "H2": 3.0}
    return [(scan.SHIFT, scan.ORDERS, k, e_a), (scan.METHANATION, third, k_2, e_2)]


def judged(given: tuple[Any, ...], elements: int, own: Any) -> str:
    one, method, records = given
    at = replace(one, elements=elements, outlet=tuple(map(float, own)))
    try:
        row = v7.discretisation_check(at, method, records, "FLUID", "x")
    except ZeroDivisionError as error:
        return f"ZeroDivisionError: {error}"
    return f"{row.result} {(row.reason or '').split(': ', 1)[-1]}".strip()


def series_reactor(row: tuple[float, int, float, float, float, float]) -> tuple[Any, ...]:
    t, _, *law = row
    return reactor(two(*law), {**scan.FEED, "CH4": 0.0}, t)


def series() -> None:
    for row in SERIES:
        (t, n, *_), given = row, series_reactor(row)
        own = march(given).outlet(n)
        for allowed in (0.0, 1e-15):
            with mock.patch.object(March, "allowed", allowed):
                print(f"{t:.2f} K, N {n}, allowed {allowed:g}: {judged(given, n, own)}", flush=True)


def rounding() -> None:
    feed = {**scan.FEED, "H2": 0.05, "CH4": 0.01}
    for n, k, *law in ROUNDING:
        given = reactor(two(k, *law), feed, 500.0)
        own, whole = march(given).outlet(n), march(given)
        true = whole.divided(whole.beginning(), 0, 4 * n)
        assert true is not None
        off = 4e6 / 3 * np.abs(own - true).max() / np.abs(true).max()
        told = collections.Counter(
            judged(reactor(two(k * (1 + 2.3e-16 * j), *law), feed, 500.0), n, own)
            for j in range(-12, 13)
        )
        print(f"N {n}, k {k:.4f}: {off:.2g} of the limit off; {dict(told)}", flush=True)


def replaced() -> dict[str, Any]:
    """What of `plug_flow_check` has another value on the cheap method."""
    return {
        "_March": March,
        "Mixture": lambda face, records, t, p, phases: (records, t),
        "standard_gibbs": lambda at: Cheap(tuple(dict(at[0]))).gibbs(at[1]),
    }


def main() -> None:
    with mock.patch.multiple(v7, **replaced()):
        series()
        rounding()


if __name__ == "__main__":
    main()
