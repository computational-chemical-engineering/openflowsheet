"""Claims of X13-spec section 2.4 about the share test (rule X13-WO2-SHRINK).

`--check` recomputes every number the text quotes and fails when one stops being true; it imports
nothing of `openflowsheet`. `--scan SEED BOUNDARIES [critical]` is the falsifier on the built kernel
(`openflowsheet.reaction`, `tests/x13`): states at 1e-10 to 3e-4 relative in P on both
sides of phase boundaries, every use of the test logged. The seed and the count fix its output."""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

from mpmath import mp

mp.dps = 50
SHARE = 0.9
ROOT = Path(__file__).resolve().parents[3]


def accepted(last: float) -> float:
    """The largest M that passes after a step of size `last` in (0.5, 1)."""
    return max(last / 2.0, 1.0 - SHARE * (1.0 - last) * math.exp(last))


def root(f: Any, low: float, high: float) -> float:
    for _ in range(200):
        mid = (low + high) / 2.0
        low, high = (low, mid) if f(mid) > 0.0 else (mid, high)
    return (low + high) / 2.0


def affinity(z: list[Any], k: list[Any], beta: Any) -> Any:
    """s(beta) = dG/d(beta) of two ideal phases at fixed K, the split of size beta equilibrated:
    the root of sum_i z_i d_i/(1 + beta d_i), d_i = K_i e^s - 1, by Newton at 50 digits."""
    s = mp.mpf(0)
    for _ in range(8):
        d = [a * mp.exp(s) - 1 for a in k]
        value = mp.fsum(a * b / (1 + beta * b) for a, b in zip(z, d, strict=True))
        slope = mp.fsum(a * (b + 1) / (1 + beta * b) ** 2 for a, b in zip(z, d, strict=True))
        s -= value / slope
    return s


def lemma() -> None:
    exact = root(lambda m: 1.0 - (1.0 - m) * math.exp(m) - m / 2.0, 0.5, 0.8)
    assert abs(exact - 0.6437977582) < 1e-9
    for i in range(1, 500):  # strictly smaller, and the share 1 - M grows by 1.483 or more
        last = 0.5 + i / 1000.0
        assert accepted(last) < last
        assert SHARE * math.exp(last) > 1.483
    for gap, most in ((1e-2, 5), (1e-4, 11), (1e-8, 21), (1e-16, 42)):
        m, count = 1.0 - gap, 0
        while m > 0.5:
            m, count = accepted(m), count + 1
        assert count == most


def curvature() -> None:
    """At fixed K: s'(0) = A and s''(0)/s'(0) = kappa = 3A - 2B/A <= 3A + 2, against differences
    of step h = 1e-10/max(K) at 50 digits (their error is of order h max(K))."""
    draw = random.Random(3)
    for _ in range(300):
        n = draw.choice([2, 3, 5])
        z = [mp.mpf(draw.gammavariate(0.5, 1.0) + 1e-9) for _ in range(n)]
        z = [a / mp.fsum(z) for a in z]
        k = [mp.mpf(10) ** draw.uniform(-3.0, 3.0) for _ in range(n)]
        k = [a / mp.fsum(b * c for b, c in zip(z, k, strict=True)) for a in k]
        a = mp.fsum(b * (c - 1) ** 2 for b, c in zip(z, k, strict=True))
        kappa = 3 * a - 2 * mp.fsum(b * (c - 1) ** 3 for b, c in zip(z, k, strict=True)) / a
        assert kappa <= 3 * a + 2
        h = mp.mpf("1e-10") / max(k)
        one, two = affinity(z, k, h), affinity(z, k, 2 * h)
        assert abs((4 * one - two) / (2 * h) - a) < 1e-8 * a
        assert abs((two - 2 * one) / h**2 / a - kappa) < 1e-6 * (3 * a + 2)


def share_found() -> None:
    """A light gas over an involatile solvent: the share found against the bound, and failures."""
    failed = 0
    for x in (1e-5, 1e-3):
        for size in (0.6, 0.9, 0.99, 0.999):
            for beta in (1e-9, 1e-8, 1e-7, 3e-7):

                def step(star: float, at: float, x: float = x) -> float:
                    left = x + star - at
                    return left / at * math.log(x / left)

                if step(0.0, beta) < size:
                    continue
                star = root(lambda s, b=beta, m=size: m - step(s, b), 0.0, beta)
                found = 1.0 - step(star, beta * math.exp(-size))
                ratio = found / ((1.0 - size) * math.exp(size))
                assert ratio >= 1.0 - 0.5 * beta / x * size**2 / (1.0 - size) - 1e-6
                failed += ratio < SHARE
                if (size * beta) ** 2 / x < 3e-13:  # below eps_G at |mu| of 30 per mole
                    assert ratio >= SHARE
    assert failed == 4


def scan(seed: int, boundaries: int, critical: bool) -> None:
    sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests/x13")]
    from x13_support import face, gibbs_system, standard

    from openflowsheet.reaction import (
        ReactionEquilibriumNotConvergedError,
        descent,
        equilibrium,
    )

    draw, uses = random.Random(seed), []
    before: dict[str, Any] = {}
    plain = descent.Descent._unresolved

    def logged(self: Any, state: Any, trial: Any, step: Any) -> Any:
        # after a miss the slot was not moved by e^-M0, so r says nothing there: a repeat
        fresh = self._misses == before.get("misses", 0) or self is not before.get("of")
        if self._last is not None and 0.5 < self._last < 1.0:
            uses.append((self._last, step.largest, fresh, float(step.own.min()), count["at"]))
        before.update(of=self, misses=self._misses)
        return plain(self, state, trial, step)

    descent.Descent._unresolved = logged  # type: ignore[method-assign]
    count: dict[str, Any] = {"solves": 0, "failures": 0, "marked": 0, "boundaries": 0}
    if critical:
        families = [("CO2", "H2", "CH4", "NH3", "N2", "H2O"), ("CO2", "CH4", "CO", "H2", "H2O"),
                    ("N2", "H2", "NH3", "Ar")]  # fmt: skip
    else:
        families = [("N2", "H2", "NH3", "H2O"), ("CO", "H2O", "CO2", "H2"),
                    ("N2", "H2", "NH3", "Ar"),
                    ("CH4", "H2O", "CO", "CO2", "H2"),
                    ("Ar", "NH3", "H2O", "CO2", "CH4", "CO", "H2", "N2")]  # fmt: skip

    def phases(names: Any, feed: list[float], t: float, p: float) -> int | None:
        count["solves"] += 1
        count["at"] = (names, feed, t, p)
        try:
            state = equilibrium(gibbs_system(names), [feed], t, p, standard(names, t), face(names))
        except ReactionEquilibriumNotConvergedError as error:
            count["failures"] += 1
            print("FAILURE", error, names, feed, t, p)
            return None
        count["marked"] += state.near_threshold
        return len(state.phases)

    while count["boundaries"] < boundaries:
        names = draw.choice(families)
        if critical:
            feed = [round(10.0 ** draw.uniform(-3.0, -1.0), 4) for _ in names]
            carbon = names[0] == "CO2"
            feed[0 if carbon else 2] = 1.0
            t = round(draw.uniform(285.0, 306.0) if carbon else draw.uniform(380.0, 408.0), 1)
            low, high = (5e6, 1.1e7) if carbon else (8e6, 1.6e7)
        else:
            feed = [
                round(draw.choice([0, 1, 1]) * 10.0 ** draw.uniform(-3.0, 0.7), 4) for _ in names
            ]
            t, low, high = round(draw.uniform(220.0, 480.0), 1), 1e5, 3e7
        if sum(a > 0 for a in feed) < 2:
            continue
        at = sorted([low, high, *(low * (high / low) ** draw.random() for _ in range(8))])
        seen = [phases(names, feed, t, p) for p in at]
        for i in range(len(at) - 1):
            p, q, x, y = at[i], at[i + 1], seen[i], seen[i + 1]
            if x is None or y is None or x == y:
                continue
            while q / p - 1.0 > 1e-11:
                mid = math.sqrt(p * q)
                if (z := phases(names, feed, t, mid)) is None:
                    break
                p, q = (mid, q) if z == x else (p, mid)
            count["boundaries"] += 1
            for d in range(4, 11):
                for part in (-1.0, 1.0, -3.0, 3.0):
                    phases(names, feed, t, p * (1.0 + part * 10.0**-d))
    count.pop("at")
    first = [(last, m, own, at) for last, m, fresh, own, at in uses if fresh and m > last / 2.0]
    found = [((1.0 - m) / ((1.0 - last) * math.exp(last)), 1.0 - last, own, at)
             for last, m, own, at in first]  # fmt: skip
    passed = sorted(row[0] for row in found if row[0] >= SHARE)
    refused = sorted((gap, round(r, 4), own, at) for r, gap, own, at in found if r < SHARE)
    print(f"seed {seed}{' critical' if critical else ''}: {count}")
    print(f"tests with the last M in (0.5, 1): {len(uses)}; first tests not halved: {len(found)}")
    print(f"passed {len(passed)}, least r {passed[0]:.6f}, median {passed[len(passed) // 2]:.6f}")
    print(f"refused {len(refused)}; largest 1 - M0, r, least s_p, state:")
    for row in refused[-3:]:
        print("  ", row)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--scan"]:
        scan(int(sys.argv[2]), int(sys.argv[3]), "critical" in sys.argv[4:])
    elif sys.argv[1:] == ["--check"]:
        lemma()
        curvature()
        share_found()
        print("x13_shrink: OK")
    else:
        raise SystemExit("usage: x13_shrink.py --check | --scan SEED BOUNDARIES [critical]")
