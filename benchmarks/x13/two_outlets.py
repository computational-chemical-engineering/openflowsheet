"""The scan of X13-rulings 13: can V7 (`discretisation.<unit>`) pass the wrong outlet of a plug-flow
reactor whose ignition lies just beyond its outlet?

On each grid the last element of such a reactor can ignite. It then has two solutions: all three
stages hot (H), or stage 1 cold (C). Here every element that ignites is put on C by its Newton
start, on every grid; no equation is changed. `before` counts V7's verdicts on the eight ends that
the check's marches had while rounding chose their solution, `after` those on the two ends that
`_March._all_hot` leaves: the solver's own grid is either, the check's two marches are H.

`python -m benchmarks.x13.two_outlets` writes `two_outlets.json`: one reaction in the 66 marches of
X13-spec 3.3 and in 84 of 260 to 350 kJ/mol, and two reactions in the cases of `TWO`. About an hour
on one core, so it is no generator check; `tests/x13/test_x13_two_outlets.py` repeats a part."""

from __future__ import annotations

import contextlib
import importlib
import itertools
import json
import math
import sys
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any, Final
from unittest import mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests/x13"))

from openflowsheet.verify import plug_flow_check  # noqa: E402
from openflowsheet.verify.plug_flow_check import MarchError, PlugUnit  # noqa: E402
from openflowsheet.verify.rate_check import RateTerms  # noqa: E402

SHIFT: Final = {"CO": -1.0, "H2O": -1.0, "CO2": 1.0, "H2": 1.0}
#: An outlet further than this from the reactor's own, in mol/s of a feed of 4, is wrong.
WRONG: Final = 0.05
#: An element ignites where stages 2 and 3 differ by less than this part of its change.
IGNITED: Final = 0.1
ELEMENTS: Final = (1, 2, 4)
#: The registered species as a method, of the tests.
METHOD: Final[Any] = importlib.import_module("flash_support")

type Laws = Sequence[tuple[Mapping[str, float], Mapping[str, float], float, float]]


def reactor(laws: Laws, feed: Mapping[str, float], *, ideal: bool = True) -> tuple[Any, ...]:
    """An adiabatic reactor of 1 m3 at 500 K and 1 bar, its method and its records. A law is ν, the
    orders, k at 500 K and E_a."""
    species = tuple(feed)
    records = [
        (c, {"formation": [{"phase": "ig", **{q: {"value": _formed(c, q)} for q in ("h", "s")}}]})
        for c in species
    ]
    method = METHOD.provider(species, ideal=ideal)
    rates = tuple(
        RateTerms(f"r{i}", "xi", dict(nu), "fugacity", k, 500.0, e_a, dict(orders), True)
        for i, (nu, orders, k, e_a) in enumerate(laws, 1)
    )
    outlet = (0.0,) * len(rates)
    amounts = tuple(feed.values())
    one = PlugUnit("R", 1, 1.0, rates, amounts, 0.0, 0.0, 1e5, None, 500.0, outlet)
    fluid = plug_flow_check._March(one, method, records, "FLUID", "x")._fluid(
        500.0, np.array(amounts)
    )
    return replace(one, enthalpy=fluid.enthalpy_flow), method, records


def _formed(component: str, quantity: str) -> float:
    return float(METHOD.RECORDS[component][f"formation_ig_{quantity}"])


class Planted(plug_flow_check._March):
    """The check's march. In each element that ignites, of a march with one of `grids` elements,
    Newton's steps from its beginning are replaced by steps from a cold stage 1 and two hot ones."""

    grids: Collection[int] = ()
    repaired = True

    def __init__(self, *given: Any) -> None:
        super().__init__(*given)
        #: (grid, the solution found, the one kept, the one from the far state) where one ignited.
        self.ignited: list[tuple[int, Any, Any, Any]] = []
        #: |ξ_3 - ξ_2| over |ξ_3 - ξ| of each element, the largest entries, with |ξ_3 - ξ|.
        self.gaps: list[tuple[float, float]] = []

    def _newton(self, y: Any, before: Any, z: Any, step: float) -> Any:
        grid = round(1.0 / step)
        if len(y) == 1 or grid not in self.grids or not np.array_equal(y[0, :-1], before):
            return super()._newton(y, before, z, step)
        try:
            found = super()._newton(y, before, z, step)
            if not self._hot(found, before):
                return found
        except MarchError:
            pass
        start = self.far = self._spent(y[0], z, step)
        start = start.copy()
        start[0] = y[0] + 0.1 / np.abs(start[0] - y[0])[:-1].max() * (start[0] - y[0])
        return super()._newton(start, before, z, step)

    @staticmethod
    def _hot(y: Any, before: Any) -> bool:
        return bool(np.abs(y[2] - y[1])[:-1].max() < IGNITED * np.abs(y[2, :-1] - before).max())

    def _all_hot(self, y: Any, before: Any, z: Any, step: float) -> Any:
        moved = float(np.abs(y[2, :-1] - before).max())
        self.gaps.append((float(np.abs(y[2] - y[1])[:-1].max()) / moved, moved))
        kept = super()._all_hot(y, before, z, step) if self.repaired else y
        if self._hot(y, before):
            far = super()._newton(self.far, before, z, step)
            self.ignited.append((round(1.0 / step), y, kept, far))
        return kept


def planted(on: Collection[int], *, repair: bool = True) -> type[Planted]:
    """`Planted` for the grids `on`; without `repair` the march keeps the solution it found."""
    return type("Planted", (Planted,), {"grids": on, "repaired": repair})


def path(laws: Laws, feed: Mapping[str, float]) -> Callable[[float], float]:
    """Of one reaction the volume at which the reactor reaches an extent, by quadrature of 1/r along
    the adiabat, up to 0.9."""
    one, method, records = reactor(laws, feed)
    march = plug_flow_check._March(one, method, records, "FLUID", "x")
    at, weights = np.polynomial.legendre.leggauss(4)
    edges = np.linspace(0.0, 0.9, 121)
    t, total, reached = 500.0, 0.0, [0.0]
    for low, high in itertools.pairwise(edges):
        for x, w in zip(at, weights, strict=True):
            extent = 0.5 * (low + high) + 0.5 * (high - low) * x
            t = _temperature(march, extent, t)
            total += 0.5 * (high - low) * w / march.stage(np.array([extent, t]))[0][0]
        reached.append(total)
    return lambda volume: float(np.interp(volume, reached, edges))


def _temperature(march: Any, extent: float, t: float) -> float:
    for _ in range(20):
        h, up = (march.stage(np.array([extent, v]))[1] for v in (t, t + 1e-3))
        move = (march.one.enthalpy - h) * 1e-3 / (up - h)
        t += move
        if abs(move) < 1e-8:
            return t
    raise SystemExit("two_outlets: no temperature on the adiabat")


def outlets(given: tuple[Any, ...], grid: int, gaps: list[Any]) -> tuple[Any, Any, float]:
    """The outlet of the march with `grid` elements as C, where its last element ignites, and as
    the check now keeps it; and, where these are two solutions, how far the kept one is from that
    reached from the far state."""
    march = planted({grid})(*given, "FLUID", "x")
    kept = march.outlet(grid)
    gaps.extend(march.gaps)
    if not march.ignited:
        return kept, kept, 0.0
    _, found, hot, far = march.ignited[-1]
    apart = 0.0 if hot is found else float(np.abs(far - hot)[:, :-1].max())
    return found[-1, :-1], kept, apart


def verdict(given: tuple[Any, ...], elements: int, end: Sequence[Any]) -> tuple[bool, float, float]:
    """V7's own judgement of the outlets of N, 2N and 4N: passed, ε over its limit, the order."""
    own, twice, fourth = end
    one = replace(given[0], elements=elements, outlet=tuple(map(float, own)))
    with mock.patch.object(plug_flow_check, "outlets", lambda *_: [twice, fourth]):
        row = plug_flow_check.discretisation_check(one, given[1], given[2], "FLUID", "x")
    size = float(np.abs(fourth).max())
    order = plug_flow_check._order(own, twice, fourth, size)
    assert row.value is not None and row.tolerance is not None
    return row.result == "pass", row.value / row.tolerance, math.nan if order is None else order


def judged(laws: Laws, feed: Mapping[str, float], true: Any, gaps: list[Any]) -> list[Any]:
    """For each N the wrong ends that V7 judges, before and after."""
    given = reactor(laws, feed)
    grids = sorted({n * m for n in ELEMENTS for m in (1, 2, 4)})
    found = {}
    for n in grids:
        with contextlib.suppress(MarchError):  # no planted start: neither outlet is known
            found[n] = outlets(given, n, gaps)
    rows = []
    for n in ELEMENTS:
        if not found.keys() >= {n, 2 * n, 4 * n}:
            continue
        cold, hot = ([found[n * m][kind] for m in (1, 2, 4)] for kind in (0, 1))
        both = [
            {name: value for name, value in zip("CH", pair, strict=True)}
            for pair in zip(cold, hot, strict=True)
        ]
        ends = {}
        for kinds in itertools.product("HC", repeat=3):
            end = [grid[kind] for grid, kind in zip(both, kinds, strict=True)]
            ends["".join(kinds)] = verdict(given, n, end)
        rows.append(
            {
                "elements": n,
                "wrong": bool(np.abs(hot[0] - true).max() > WRONG),
                "error": float(np.abs(hot[0] - true).max()),
                "two_outlets": [bool(np.abs(b["C"] - b["H"]).max() > 1e-11) for b in both],
                "from_far": max(found[n * m][2] for m in (1, 2, 4)),
                "ends": ends,
            }
        )
    return rows


FEED: Final = {"CO": 1.0, "H2O": 3.0, "CO2": 0.0, "H2": 0.0}
ORDERS: Final = {"CO": 1.0, "H2O": 1.0}
#: E_a in kJ/mol and k_ref over the one that puts the ignition at the outlet.
SCANS: Final = {
    "spec_3.3": (
        (120, 300),
        (0.95, 0.96, 0.97, 0.98, 0.985, 0.99, 0.993, 0.995, 0.997, 0.999, 0.9995),
    ),
    "ruling_13": ((260, 275, 290, 305, 320, 335, 350), (0.95, 0.99, 0.999, 0.9995)),
}


def ignition(e_a: float, feed: Mapping[str, float]) -> tuple[float, Callable[[float], float]]:
    """The k_ref that puts the extent 0.9 of the shift at the outlet, and `path`'s function."""
    extent_at = path([(SHIFT, ORDERS, 1.0, e_a)], feed)
    low, high = 1e-6, 1e6
    while high / low > 1.0 + 1e-12:
        middle = math.sqrt(low * high)
        low, high = (middle, high) if extent_at(middle) < 0.9 else (low, middle)
    return high, extent_at


def scan(energies: Sequence[int], parts: Sequence[float]) -> dict[str, Any]:
    rows: list[Any] = []
    gaps: list[Any] = []
    for e_a in energies:
        ignites, extent_at = ignition(1e3 * e_a, FEED)
        for part in parts:
            k = part * ignites
            law = [(SHIFT, ORDERS, k, 1e3 * e_a)]
            for row in judged(law, FEED, np.array([extent_at(k)]), gaps):
                rows.append({"E_a_kJ_mol": e_a, "part": part, "k_ref": k, **row})
                print(e_a, part, row["elements"], row["wrong"], flush=True)
    return summary(rows, gaps)


METHANATION: Final = {"CO": -1.0, "H2": -3.0, "CH4": 1.0, "H2O": 1.0}
#: A second reaction beside the shift: its ν and orders, E_a in J/mol, k at 500 K and the feed.
TWO: Final = {
    "parallel": (SHIFT, ORDERS, 6e4, (1e-4, 1e-3, 1e-2), FEED),
    "consecutive": (
        METHANATION,
        {"CO": 1.0, "H2": 3.0},
        1.2e5,
        (1e-7, 1e-6, 1e-4, 1e-2, 1.0),
        {**FEED, "H2": 0.05, "CH4": 0.01},
    ),
}


def scan_two(energies: Sequence[int] = (260, 300), part: float = 0.999) -> dict[str, Any]:
    """The shift at `part` of the k_ref at which it ignites alone, with a second reaction. The
    extents of a reactor that has not ignited are the shift's own, to well within `WRONG`."""
    found = {}
    for name, (nu, orders, second, ks, feed) in TWO.items():
        rows: list[Any] = []
        gaps: list[Any] = []
        for e_a in energies:
            ignites, extent_at = ignition(1e3 * e_a, feed)
            k, true = part * ignites, np.array([extent_at(part * ignites), 0.0])
            for k_2 in ks:
                laws = [(SHIFT, ORDERS, k, 1e3 * e_a), (nu, orders, k_2, second)]
                given = {"E_a_kJ_mol": e_a, "k_ref": k, "k_ref_2": k_2}
                for row in judged(laws, feed, true, gaps):
                    rows.append({**given, **row})
                    print(name, e_a, k_2, row["elements"], row["wrong"], flush=True)
        found[name] = summary(rows, gaps)
    return found


def summary(rows: list[Any], gaps: list[Any]) -> dict[str, Any]:
    """The verdicts on the wrong outlets. The order decides only where ε is below its limit, so the
    largest order is taken there; `least_epsilon_at_order_1` is over the limit, of the others."""
    wrong = [r for r in rows if r["wrong"]]
    after = {kind: [r["ends"][kind] for r in wrong] for kind in ("HHH", "CHH")}
    before = [end for r in wrong for end in r["ends"].values()]
    both = [end for ends in after.values() for end in ends]
    moved = [gap for gap, change in gaps if change > 1e-6]
    hot = plug_flow_check._HOT
    return {
        "marches": len(rows),
        "wrong_outlets": len(wrong),
        "least_error_of_a_wrong_outlet": min((r["error"] for r in wrong), default=None),
        "wrong_with_epsilon_below_its_limit": sum(r["ends"]["HHH"][1] <= 1.0 for r in wrong),
        "before": {
            "marches_with_a_wrong_end_that_passes": sum(
                any(passed for passed, _, _ in r["ends"].values()) for r in wrong
            ),
            "largest_order": _largest(before),
        },
        "after": {
            "wrong_ends_that_pass": sum(passed for passed, _, _ in both),
            "largest_order": {kind: _largest(ends) for kind, ends in after.items()},
            "least_epsilon_at_order_1": min((e[1] for e in both if e[2] >= 1.0), default=None),
        },
        "gap_of_stages_2_and_3": {
            "largest_where_stage_3_is_hot": max((g for g in moved if g < hot), default=None),
            "least_of_the_others": min(g for g in moved if g >= hot),
        },
        "from_the_far_state": max(r["from_far"] for r in rows),
        "rows": [
            {k: v for k, v in r.items() if k != "ends"}
            | {
                "ends": {
                    kind: [passed, float(f"{ratio:.4g}"), float(f"{order:.4f}")]
                    for kind, (passed, ratio, order) in r["ends"].items()
                }
            }
            for r in wrong
        ],
    }


def _largest(ends: Sequence[Any]) -> float | None:
    return max((order for _, ratio, order in ends if ratio <= 1.0), default=None)


def main() -> None:
    """Writes the scans named on the command line, or all, and leaves the others as they are."""
    out = Path(__file__).with_suffix(".json")
    found = json.loads(out.read_text("utf-8")) if out.exists() else {}
    for name in sys.argv[1:] or (*SCANS, "two_reactions"):
        found[name] = scan(*SCANS[name]) if name in SCANS else scan_two()
    out.write_text(_text(found) + "\n", "utf-8")


def _text(found: Any) -> str:
    """JSON with one line for each entry that holds no summary of its own."""
    if not isinstance(found, dict) or not any(isinstance(v, dict | list) for v in found.values()):
        if isinstance(found, list):
            return "[\n" + ",\n".join(json.dumps(row) for row in found) + "\n]"
        return json.dumps(found)
    lines = (f"{json.dumps(k)}: {_text(v)}" for k, v in found.items())
    return "{\n" + ",\n".join(lines) + "\n}"


if __name__ == "__main__":
    main()
