"""The prototype and the falsifier of X13-rulings 16: does V7 refuse the outlet of a reactor that
ignites on the grid and not in fact, if the finest march is made once more, from its first element
that jumps, in steps so short that none jumps?

`Resolved.divided` is that march. A step jumps where the parabola through its three stages misses
the state at its beginning by more than `SMOOTH` of the change in the step, for any reaction. What
it is compared with does not come from it: `follow` integrates dxi/dz = V r with SciPy's LSODA, and
`logistic` is the closed form of an isothermal autocatalytic reaction. Only the rates are shared.

`python -m benchmarks.x13.resolved_march [part ...]` writes `resolved_march.json`; about 75 minutes
on one core. `--check` compares the derived numbers of `claims` with the file, in 16 s."""

from __future__ import annotations

import importlib
import itertools
import json
import math
import sys
import time
from collections.abc import Callable, Iterable, Iterator
from dataclasses import replace
from functools import partial
from pathlib import Path
from typing import Any, Final

import numpy as np

from benchmarks.x13 import two_outlets as scan
from openflowsheet.verify import plug_flow_check as v7
from openflowsheet.verify.plug_flow_check import MarchError

NODES, MATRIX = v7._collocation()
#: The parabola through the three stages, at the beginning of the element.
AT_BEGINNING: Final = np.linalg.inv(np.vander(NODES, increasing=True))[0]
SMOOTH: Final = 0.01
#: A smaller change, in parts of the largest feed, does not show its shape: where Newton stops.
FLOOR: Final = v7._STEP / SMOOTH
#: The shortest element that a revision can have on the finest grid: 4 times 256 elements.
SHORTEST: Final = 1.0 / 1024.0


class UndecidedError(Exception):
    """The reactor ignites, or would, within `SHORTEST` of its outlet."""


def misfit(y: Any, before: Any, floor: float) -> float:
    """|P(0) - x| over the change in the element, the largest over the reactions that change."""
    x = y[:, :-1]
    change = np.abs(x - before).max(axis=0)
    seen = change > floor
    return float((np.abs(AT_BEGINNING @ x - before)[seen] / change[seen]).max(initial=0.0))


class Resolved(v7._March):
    """The check's march, with the two that the ruling adds: `finest` finds the first element that
    jumps, `divided` goes on from there."""

    def finest(self, grid: int) -> tuple[Any, int | None, float]:
        """The outlet of the march with `grid` elements, its first element that jumps, and the
        largest misfit of the others before it."""
        one, state, first, most = self.one, self.beginning(), None, 0.0
        for e in range(grid):
            y = self.element(state, (e + NODES) / grid, one.volume / grid)
            fit = misfit(y, state[:-1], FLOOR * self.scale)
            if first is None and fit > SMOOTH:
                first, self.start = e, state
            most = max(most, fit) if first is None else most
            state = y[-1]
        return state[:-1], first, most

    def beginning(self) -> Any:
        one = self.one
        t = self.inlet() if one.temperature is None else one.temperature
        return np.array([0.0] * len(one.rates) + [t])

    def divided(self, state: Any, first: int, grid: int) -> Any:
        """The outlet, from the beginning `state` of the element `first` of `grid`, in steps of at
        most 1/grid. A step that jumps is made again, shorter; but the last one, of length
        `SHORTEST`, is made once."""
        z, longest, end = first / grid, 1.0 / grid, 1.0 - SHORTEST
        h = before = longest
        self.path, self.tried = [(z, state)], 0
        while z < end:
            reaches = z + h >= end - 1e-12
            h = end - z if reaches else h
            y, fit = self._step(state, z, h)
            self.tried += 1
            change = max(0.1, 0.8 * math.sqrt(SMOOTH / max(fit, 1e-12)))
            if fit > SMOOTH:
                h *= min(change, 0.5)
                if h < 2.0**-100:
                    raise MarchError("no step is short enough")
                continue
            z, state = end if reaches else z + h, y[-1]
            self.path.append((z, state))
            # Towards an ignition the steps shrink, each as the one before.
            shrinks, before = min(1.0, h / before), h
            h = min(longest, h * min(change, 4.0) * shrinks)
        y, fit = self._step(state, z, 1.0 - z)
        if fit > SMOOTH:
            raise UndecidedError
        self.path.append((1.0, y[-1]))
        return y[-1, :-1]

    def _step(self, state: Any, z: float, h: float) -> tuple[Any, float]:
        try:
            y = self._newton(np.tile(state, (3, 1)), state[:-1], z + NODES * h, self.one.volume * h)
        except MarchError:
            return None, math.inf
        return y, misfit(y, state[:-1], FLOOR * self.scale)


def resolved(given: tuple[Any, ...], elements: int) -> dict[str, Any]:
    """The march of the rule for a revision with `elements`, from the inlet: up to the first element
    that jumps its steps are those of the finest grid."""
    one, method, records = given
    march, began = Resolved(one, method, records, "FLUID", "x"), time.process_time()
    try:
        outlet = [float(x) for x in march.divided(march.beginning(), 0, 4 * elements)]
    except UndecidedError:
        outlet = None
    return {
        "outlet": outlet,
        "tried": march.tried,
        "seconds": round(time.process_time() - began, 2),
        "half_at": _half(march.path),
    }


def _half(path: Any) -> float | None:
    """Where the extent of the first reaction passes 0.5: the ignition, to a step's length."""
    return next((z for z, state in path if state[0] >= 0.5), None)


def follow(given: tuple[Any, ...]) -> dict[str, Any]:
    """The reactor itself, by LSODA: where the first extent passes 0.5, or else the outlet."""
    solve_ivp = importlib.import_module("scipy.integrate").solve_ivp
    one, method, records = given
    march, at = v7._March(one, method, records, "FLUID", "x"), [one.guess]
    if one.temperature is None:
        at = [march.inlet()]

    def slope(z: float, xi: Any) -> Any:
        if one.temperature is None:
            aim = one.enthalpy + z * one.duty
            for _ in range(30):
                h, up = (march.stage(np.array([*xi, t]))[1] for t in (at[0], at[0] + 1e-3))
                move = (aim - h) * 1e-3 / (up - h)
                at[0] += move
                if abs(move) < 1e-7:
                    break
        return one.volume * march.stage(np.array([*xi, at[0]]))[0]

    def half(_: float, xi: Any) -> float:
        return float(xi[0]) - 0.5

    half.terminal = True  # type: ignore[attr-defined]
    start = np.zeros(len(one.rates))
    found = solve_ivp(slope, (0.0, 2.0), start, "LSODA", events=half, rtol=1e-9, atol=1e-13,
                      t_eval=[1.0])  # fmt: skip
    ignites = float(found.t_events[0][0]) if found.t_events[0].size else None
    reached = np.asarray(found.y)
    outlet = [float(x) for x in reached[:, 0]] if reached.size else None
    return {"half_at": ignites, "outlet": outlet}


def verdict(truth: dict[str, Any], found: dict[str, Any]) -> str:
    """What the march of the rule says against the reactor itself."""
    if found["outlet"] is None:
        return "undecided"
    ignites, hot = truth["half_at"], found["outlet"][0] >= 0.5
    if hot != (ignites is not None and ignites <= 1.0):
        return "WRONG"
    return "ignited" if hot else "not ignited"


# -- the claims that need no reactor -----------------------------------------------------------


def claims() -> dict[str, Any]:
    """Claim 1: the least misfit of the seven patterns of hot and cold stages. Claim 2: of all steps
    of du/dt = (1 + u/p)^p that do not jump, the largest shift of the time by the step's length."""
    hot = list(itertools.product((0, 1), repeat=3))[1:]
    patterns = [float(abs(AT_BEGINNING @ np.array(s))) for s in hot]
    shifts = {}
    for p in (1.0, 1.5, 2.0, 3.0, 5.0, 20.0, math.inf):
        kept = [(w, *_model(p, w)) for w in np.linspace(0.01, 12.0, 2400)]
        smooth = [(w, shift) for w, fit, shift in kept if fit <= SMOOTH]
        assert max(w for w, _ in smooth) < 0.8, "a long step that does not jump"
        shifts[str(p)] = float(f"{max(abs(s) for _, s in smooth):.3g}")
    return {
        "least_misfit_of_a_jump": round(min(patterns), 6),
        "largest_shift": shifts,
        "margin": round(SHORTEST / max(shifts.values()), 1),
    }


def _model(p: float, w: float) -> tuple[float, float]:
    """The misfit of a step w of the model rate and its shift, or no solution."""
    with np.errstate(all="ignore"):
        rate = np.exp if p == math.inf else lambda u: (1 + u / p) ** p
        slope = np.exp if p == math.inf else lambda u: (1 + u / p) ** (p - 1)
        u: Any = np.zeros(3)
        for _ in range(50):
            off = u - w * MATRIX @ rate(u)
            if not np.isfinite(off).all():
                return math.inf, math.nan
            move = np.linalg.solve(np.eye(3) - w * MATRIX * slope(u)[None, :], -off)
            u = u + move
            if np.abs(move).max() < 1e-13:
                break
        else:
            return math.inf, math.nan
        end = u[2]
        if end <= 0.0:
            return math.inf, math.nan
        if p == math.inf:
            passed = -math.expm1(-end)
        elif p == 1.0:
            passed = math.log1p(end)
        else:
            passed = p / (p - 1) * (1 - (1 + end / p) ** (1 - p))
        return abs(AT_BEGINNING @ u) / np.abs(u).max(), passed / w - 1.0


# -- the cases ---------------------------------------------------------------------------------

type Case = tuple[dict[str, Any], tuple[Any, ...]]


def registered() -> Iterator[Case]:
    """Every wrong outlet of `two_outlets.json`; none of these reactors ignites."""
    table = json.loads(Path(scan.__file__).with_suffix(".json").read_text("utf-8"))
    for name in ("spec_3.3", "ruling_13"):
        for row in table[name]["rows"]:
            law = [(scan.SHIFT, scan.ORDERS, row["k_ref"], 1e3 * row["E_a_kJ_mol"])]
            keys = {k: row[k] for k in ("E_a_kJ_mol", "part", "elements")}
            yield {"of": name, **keys}, scan.reactor(law, scan.FEED)
    for name, (nu, orders, second, _, feed) in scan.TWO.items():
        for row in table["two_reactions"][name]["rows"]:
            laws = [
                (scan.SHIFT, scan.ORDERS, row["k_ref"], 1e3 * row["E_a_kJ_mol"]),
                (nu, orders, row["k_ref_2"], second),
            ]
            keys = {k: row[k] for k in ("E_a_kJ_mol", "k_ref_2", "elements")}
            yield {"of": name, **keys}, scan.reactor(laws, feed)


#: k at 500 K of the shift at 300 kJ/mol that puts its ignition at the outlet, by `scan.ignition`.
IGNITES: Final = {"consecutive": 0.140676 / 0.999, "parallel": 0.13455895753 / 0.999}


def second_reaction(name: str, ks: Iterable[float]) -> Iterator[Case]:
    """The shift at 300 kJ/mol with a second reaction, on both sides of the ignition."""
    nu, orders, second, _, feed = scan.TWO[name]
    for part, k_2 in itertools.product((0.9, 0.995, 0.99997, 1.00003, 1.005, 1.1), ks):
        laws = [(scan.SHIFT, scan.ORDERS, part * IGNITES[name], 300e3), (nu, orders, k_2, second)]
        yield {"part": part, "k_ref_2": k_2}, scan.reactor(laws, feed)


def cooled() -> Iterator[Case]:
    """The smallest case with a duty of -300 W, on both sides of its ignition."""
    nu, orders, second, _, feed = scan.TWO["consecutive"]
    for k in (0.13, 0.155, 0.16, 0.168, 0.18):
        laws = [(scan.SHIFT, scan.ORDERS, k, 300e3), (nu, orders, 3e-8, second)]
        one, *rest = scan.reactor(laws, feed)
        yield {"duty_W": -300.0, "k_ref": k}, (replace(one, duty=-300.0), *rest)


SEEDS: Final = tuple(itertools.product((1e-4, 1e-7, 1e-10), (8.0, 12.0, 16.0, 20.0, 24.0)))


def autocatalytic(e_a: float) -> Iterator[Case]:
    """One reaction, first order in its product H2 too, fed with a trace of it, adiabatic. The
    trace grows as exp(growth z) while it is small."""
    orders = {"CO": 1.0, "H2O": 1.0, "H2": 1.0}
    for seed, growth in SEEDS[1:4] + SEEDS[6:9] + SEEDS[11:14]:
        law = [(scan.SHIFT, orders, growth * 64.0 / 3.0, e_a)]
        feed = {**scan.FEED, "H2": seed}
        yield {"E_a_kJ_mol": e_a / 1e3, "H2": seed, "growth": growth}, scan.reactor(law, feed)


def isothermal() -> Iterator[Case]:
    """The same at 500 K, irreversible and of order 0 in H2O: the closed form is `logistic`."""
    for seed, growth in SEEDS:
        law = [(scan.SHIFT, {"CO": 1.0, "H2": 1.0}, 16.0 * growth / (1.0 + seed), 0.0)]
        one, *rest = scan.reactor(law, {**scan.FEED, "H2": seed})
        rates = tuple(replace(r, reversible=False) for r in one.rates)
        yield {"H2": seed, "growth": growth}, (replace(one, temperature=500.0, rates=rates), *rest)


def logistic(keys: dict[str, Any]) -> dict[str, Any]:
    """(s + xi)/(1 - xi) = s exp(growth z), of the ideal gas with four moles."""
    s, growth = keys["H2"], keys["growth"]
    n = (4.0 + s) ** 2 / 16.0  # the total amount holds the trace too
    ratio = s * math.exp(growth / n)
    return {
        "half_at": n * math.log((0.5 + s) / 0.5 / s) / growth,
        "outlet": [(ratio - s) / (1.0 + ratio)],
    }


# -- the whole rule ------------------------------------------------------------------------------


def rule(given: tuple[Any, ...], elements: int) -> dict[str, Any]:
    """V7 as it is on the check's own march with N elements, and what the rule adds."""
    began = time.process_time()
    one, method, records = given
    own, twice = v7.outlets(one, method, records, "FLUID", "x", (elements, 2 * elements))
    lost = time.process_time()
    march = Resolved(one, method, records, "FLUID", "x")
    fourth, first, most = march.finest(4 * elements)
    ended = time.process_time()
    passed, ratio, order = scan.verdict(given, elements, (own, twice, fourth))
    found = {
        "elements": elements,
        "outlet": [float(x) for x in own],
        "V7_now": [passed, float(f"{ratio:.4g}"), float(f"{order:.4f}")],
        "first_jump": first,
        "largest_misfit_before": float(f"{most:.3g}"),
        "seconds_now": round(ended - lost + (lost - began) * 2 / 3, 2),
        "after": passed,
    }
    if first is None:
        return found
    try:
        again = march.divided(march.start, first, 4 * elements)
        limit = 1e-6 * float(np.abs(again).max())
        over = 4.0 / 3.0 * float(np.abs(own - again).max()) / limit
        found |= {"resolved": [float(x) for x in again], "over_limit": float(f"{over:.4g}")}
        found["after"] = passed and over <= 1.0
    except UndecidedError:
        found |= {"resolved": None, "after": False}
    return found | {"seconds_added": round(time.process_time() - ended, 2), "steps": march.tried}


def ends() -> Iterator[tuple[dict[str, Any], tuple[Any, ...], int]]:
    """The smallest case, the four wrong ends of X13-WO13 (three of kind HHH, one CHH), and one
    reaction whose false ignition lies in the first of four elements."""
    nu, orders, second, _, feed = scan.TWO["consecutive"]
    for k_2, n in ((3e-8, 1), (1e-7, 1), (1e-7, 2), (1e-7, 4), (1e-6, 4)):
        laws = [(scan.SHIFT, scan.ORDERS, 0.140676, 300e3), (nu, orders, k_2, second)]
        yield {"k_ref_2": k_2}, scan.reactor(laws, feed), n
    for keys, given in autocatalytic(300e3):
        if keys["H2"] == 1e-10 and keys["growth"] == 16.0:
            yield keys, given, 1


def controls() -> Iterator[tuple[dict[str, Any], tuple[Any, ...], int]]:
    """PF1 to PF7 and the served example (X13-spec 6.4), of which PF5 and PF7 must fail."""

    def plug(law: Any, feed: Any, t: float, p: float, v: float, **given: Any) -> tuple[Any, ...]:
        nu, orders = given.get("nu", scan.SHIFT), given.get("orders", scan.ORDERS)
        amounts = dict(zip(scan.FEED, feed, strict=True))
        one, method, records = scan.reactor([(nu, orders, law[0], law[1])], amounts,
                                            ideal=given.get("ideal", False))  # fmt: skip
        rate = replace(one.rates[0], t_ref=law[2], reversible=given.get("reversible", True),
                       driving=given.get("driving", "fugacity"))  # fmt: skip
        held = t if given.get("isothermal") else None
        one = replace(one, volume=v, pressure=p, temperature=held, guess=t, rates=(rate,))
        flow = v7._March(one, method, records, "FLUID", "x")._fluid(t, np.array(feed))
        return replace(one, enthalpy=flow.enthalpy_flow), method, records

    pf1 = plug((2.0, 80e3, 700.0), (1.0, 1.0, 0.0, 0.0), 700.0, 2e5, 1.5, isothermal=True,
               orders={"CO": 1.0}, reversible=False, driving="partial_pressure")  # fmt: skip
    pf2 = plug((10.0, 60e3, 700.0), (1.0, 3.0, 0.0, 0.0), 600.0, 1e5, 1.0)
    half = {c: 1.5 * nu for c, nu in scan.SHIFT.items()}
    for n in (1, 2, 4, 8, 16):
        yield {"case": "PF1"}, pf1, n
    for n in (2, 4, 8, 16):
        yield {"case": "PF2"}, pf2, n
    yield {"case": "PF3"}, (replace(pf2[0], volume=5.0), *pf2[1:]), 40
    yield {"case": "PF4"}, plug((8.0, 0.0, 700.0), (1.0, 1.0, 0.5, 0.0), 700.0, 1e5, 1.0, nu=half,
                                orders={"CO": 1.5, "H2O": 1.5}, isothermal=True), 8  # fmt: skip
    feed = (1.0, 3.0, 0.0, 0.0)
    yield {"case": "PF5"}, plug((0.13375, 300e3, 500.0), feed, 500.0, 1e5, 1.0, ideal=True), 4
    yield {"case": "PF6"}, plug((4.0, 120e3, 640.0), feed, 540.0, 1e5, 20.0), 8
    nu, orders, second, _, fed = scan.TWO["consecutive"]
    for k_2 in (3e-8, 1e-2):
        laws = [(scan.SHIFT, scan.ORDERS, 1.3 * IGNITES["consecutive"], 300e3)]
        laws.append((nu, orders, k_2, second))
        yield {"case": "two, ignited", "k_ref_2": k_2}, scan.reactor(laws, fed), 8
    small = tuple(1e-3 * n for n in feed)
    yield {"case": "PF7"}, plug((0.13543, 300e3, 500.0), small, 500.0, 1e5, 1e-3), 4


SCANS: Final[dict[str, Callable[[], Iterator[Case]]]] = {
    "consecutive": lambda: second_reaction("consecutive", (3e-8, 1e-6, 1e-4, 1e-2, 1.0)),
    "parallel": lambda: second_reaction("parallel", (1e-6, 1e-3, 1e-2)),
    "cooled": cooled,
    "isothermal": isothermal,
    "autocatalytic_150": lambda: autocatalytic(150e3),
    "autocatalytic_300": lambda: autocatalytic(300e3),
}


def scanned(name: str) -> list[dict[str, Any]]:
    rows = []
    for keys, given in SCANS[name]():
        truth = logistic(keys) if name == "isothermal" else follow(given)
        for n in (1, 2, 4, 8):
            found = resolved(given, n)
            said = verdict(truth, found)
            row = keys | {"elements": n, "says": said, "reactor": truth, "march": found}
            if said == "not ignited":
                off = np.abs(np.array(found["outlet"]) - truth["outlet"]).max()
                row["off"] = float(f"{off:.3g}")
            rows.append(row)
    return rows


def of_the_register() -> list[dict[str, Any]]:
    """One reaction against the quadrature of 1/r that `two_outlets` has, two against `follow`. At
    120 kJ/mol an ignition is mild: the reactor itself then has any extent up to 0.9."""
    paths: dict[Any, Callable[[float], float]] = {}
    truths: dict[Any, dict[str, Any]] = {}
    rows = []
    for keys, given in registered():
        rates, found = given[0].rates, resolved(given, keys["elements"])
        row = keys | {"says": "undecided", "march": found}
        if len(rates) == 2:
            laws = tuple((r.k_ref, r.e_a) for r in rates)
            truth = truths[laws] = truths.get(laws) or follow(given)
            row |= {"says": verdict(truth, found), "reactor": truth}
        else:
            e_a, k_ref = rates[0].e_a, rates[0].k_ref
            if e_a not in paths:
                paths[e_a] = scan.path([(scan.SHIFT, scan.ORDERS, 1.0, e_a)], scan.FEED)
            row["reactor"] = true = round(paths[e_a](k_ref), 6)
            if found["outlet"] is not None:
                row["off"] = float(f"{abs(found['outlet'][0] - true):.3g}")
                row["says"] = "WRONG" if row["off"] > scan.WRONG / 5 else "right"
        rows.append(row)
    return rows


PARTS: Final[dict[str, Callable[[], Any]]] = {
    "claims": claims,
    "ends": lambda: [keys | rule(given, n) for keys, given, n in ends()],
    "controls": lambda: [keys | rule(given, n) for keys, given, n in controls()],
    "registered": of_the_register,
    **{name: partial(scanned, name) for name in SCANS},
}


def main() -> None:
    out = Path(__file__).with_suffix(".json")
    found = json.loads(out.read_text("utf-8")) if out.exists() else {}
    if sys.argv[1:] == ["--check"]:
        if found["claims"] != claims():
            raise SystemExit("resolved_march: the claims differ from resolved_march.json")
        return
    for name in sys.argv[1:] or PARTS:
        found[name] = PARTS[name]()
        if isinstance(found[name], list) and "says" in found[name][0]:
            said = [row["says"] for row in found[name]]
            print(name, {s: said.count(s) for s in sorted(set(said))}, flush=True)
    ordered = {name: found[name] for name in PARTS if name in found}
    out.write_text(scan._text(ordered) + "\n", "utf-8")


if __name__ == "__main__":
    main()
