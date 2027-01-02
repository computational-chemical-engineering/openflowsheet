"""Recycles around the block of an external unit, solved by the package's own Newton (X27-WO3; gate
G19 of `docs/design/X27-external-models.md`, and DC1's and DC2's cases). Seeds and settings are
those of `dust`, `traces` and `fix1.cases` in `docs/design/prototypes/x27/`. What is expected is
the outcome, an exact 0 where the model's answer is 0, and the balance that the inlets give."""

from __future__ import annotations

from collections import Counter
from typing import Any

import numpy as np
import pytest
from external_sheets import CUT, FEED, C, balance, heated, reactor, sheet

CLOSED = 1e-13  # mol/s: `measured.txt` has at most 5.3e-14


def tally(seeds: int = 40, base: Any = FEED, **options: Any) -> tuple[Counter[str], float, int]:
    """Starts between 0 and 50 % above `base`: outcomes, the largest balance, and in how many CO is
    above 0 in the first outlet."""
    ended: Counter[str] = Counter()
    left, rest = 0.0, 0
    for seed in range(seeds):
        start = base * (1 + np.random.default_rng(seed).uniform(0, 0.5, C))
        found, x = sheet(start=start, **options).solve()
        ended[found.outcome] += 1
        left, rest = max(left, balance(x)), rest + int(x[C] > 0)
    return ended, left, rest


def inert(amount: float) -> Any:
    feed = FEED.copy()
    feed[4] = amount
    return feed


@pytest.mark.parametrize("eps", [0.0, 1e-6])
@pytest.mark.parametrize("rate", [30.0, 48.0, 100.0, 600.0, 1e5])
def test_a_fully_converted_reactant(rate: float, eps: float) -> None:
    """DC2's 3b: CO slips of exp(-30) to exp(-1e5)."""
    ended, left, rest = tally(rate=rate, eps=eps)
    assert ended == {"CONVERGED": 40}
    assert left < CLOSED
    assert rest == (39 if rate == 30.0 else 0)  # exactly 0 below the roundoff


@pytest.mark.parametrize(("share", "start"), [(0.02, 1.0), (1e-5, 1.0), (1e-5, 1e2), (1e-5, 1e9)])
@pytest.mark.parametrize("trace", [1e-8, 1e-10, 1e-12, 1e-14, 1e-16, 0.0])
def test_a_trace_of_an_inert(trace: float, share: float, start: float) -> None:
    """G19: 24 settings of an inert whose permeate is dust, 960 solves."""
    cut, base = np.where(np.arange(C) == 4, share, CUT), inert(max(trace, 1e-18) * start)
    ended, left, _ = tally(feed=inert(trace), base=base, cut=cut)
    assert ended == {"CONVERGED": 40}
    assert left < CLOSED


@pytest.mark.parametrize("share", [0.5, 1.0, 0.0])
def test_equal_and_empty_outlets(share: float) -> None:
    """An inert of 1e-15 mol/s passes to the outlet with the largest flow, the first on a tie."""
    ended, left, _ = tally(feed=inert(1e-15), base=inert(1e-15), cut=np.full(C, share))
    assert ended == {"CONVERGED": 40}
    assert left < CLOSED


@pytest.mark.parametrize(("k0", "rise"), [(31, 1), (100, 1), (100, -10), (600, 10)])
def test_a_slip_below_the_roundoff_that_moves_with_temperature(k0: float, rise: float) -> None:
    """DC2's 3c."""
    assert heated(k0, rise) == ("CONVERGED", [1.0])


def test_random_recycles_with_traces() -> None:
    """G19: 600 recycles, CO2, H2, N2 and H2S from 1e-18 to 0.1 mol/s or absent. None is blocked by
    a flow of which the model's answer is 0; at most 2 are blocked in all (F9)."""
    ended: Counter[str] = Counter()
    left = 0.0
    for seed in range(600):
        r = np.random.default_rng(seed)
        feed, cut = FEED.copy(), 10.0 ** r.uniform(-12, 0, C)
        feed[2:] = 10.0 ** r.uniform(-18, -1, 4) * (r.random(4) > 0.2)
        start = feed * np.r_[1 + r.uniform(0, 0.5, 2), 10.0 ** r.uniform(-3, 3, 4)]
        start[2:] = np.minimum(start[2:], 0.2)
        rate = float(10 ** r.uniform(-1, 0.5) if seed % 2 else 10 ** r.uniform(1.5, 3))
        purge, eps = float(10 ** r.uniform(-2, 0)), float(r.choice([0, 1e-6]))
        case = sheet(purge=purge, eps=eps, feed=feed, start=start, rate=rate, cut=cut)
        found, x = case.solve()
        ended[found.outcome] += 1
        if found.converged:
            left = max(left, balance(x))
            continue
        answer = reactor(x[:C], rate, cut)
        answer[answer <= 1e-13 * answer.sum()] = 0.0
        flows = dict(zip(case.problem.variable_ids[C:], answer.ravel(), strict=True))
        assert all(flows[name] > 0 for name in found.blocked_by)
    assert ended["CONVERGED"] >= 598
    assert ended["CONVERGED"] + ended["BOUND_BLOCKED"] == 600
    assert left < CLOSED


CASES: dict[str, dict[str, Any]] = {
    "the retentate first": {},
    "the permeate first": {"first": 1},
    "the permeate first, eps 0": {"first": 1, "eps": 0.0},
    "no permeate": {"first": 1, "cut": 0 * CUT},
    "CO fully converted": {"rate": 1e5},
    "no CO in the feed": {"feed": FEED * (np.arange(C) != 0)},
    "no N2 in the feed": {"feed": FEED * (np.arange(C) != 4)},
    "CO converted to about the roundoff": {"rate": 48.0},
    "df wrong by 1e-3, CO fully converted": {"rate": 1e5, "jerr": 1e-3},
    "df wrong by 1e-3, no CO in the feed": {"feed": FEED * (np.arange(C) != 0), "jerr": 1e-3},
}


@pytest.mark.parametrize("name", CASES)
def test_dc1_cases(name: str) -> None:
    """DC1's ten: 40 feeds each, every flow that the model gives as 0 exactly 0 at the end."""
    options = {"eps": 1e-6, "feed": FEED, "rate": 3.0, "cut": CUT, "first": 0} | CASES[name]
    for seed in range(40):
        feed = options["feed"] * (1 + 0.3 * np.random.default_rng(seed).uniform(-1, 1, C))
        found, x = sheet(seed=seed, **options | {"feed": feed}).solve()
        assert found.outcome == "CONVERGED"
        assert found.iterations <= 3
        answer = reactor(x[:C], options["rate"], options["cut"])[:: 1 - 2 * options["first"]]
        assert not x[C:][answer.ravel() <= 1e-13 * answer.sum()].any()
        assert balance(x) < CLOSED


TRACES = {
    "at the feed": [(1e-17, 0.05, 1e-6, False)],
    "at its steady flow": [(t, p, 1e-6, True) for t in (1e-17, 1e-16) for p in (0.05, 1e-3)],
}


@pytest.mark.parametrize("start", TRACES)
def test_a_trace_that_alone_can_close_the_rows(start: str) -> None:
    """H2O and CO2 with a trace of H2, no reaction. C, H and O fix all three flows, so H2 takes
    the roundoff of the balances, which can be more than its flow (X27-DC3, parts 1 and 2)."""
    ended: Counter[str] = Counter()
    for trace, purge, eps, steady in TRACES[start]:
        for seed in range(40):
            feed = np.array([0, 3.0, 1.0, trace, 0.02 * (purge if steady else 1), 0])
            begin = feed.copy()
            if steady:
                feed[1:3] *= 1 + 0.3 * np.random.default_rng(seed).uniform(-1, 1, 2)
                begin = feed * np.array([1, 1.3, 1, 1 / purge, 1 / purge, 1])
            case = sheet(feed=feed, start=begin, rate=0.0, eps=eps, seed=seed, purge=purge)
            ended[case.solve()[0].outcome] += 1
    assert ended == {"CONVERGED": 40 * len(TRACES[start])}
