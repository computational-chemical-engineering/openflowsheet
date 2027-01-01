"""X28F-BOUND Revision 2, claim 3: a trace held at 0 in a loop, without and with `last.py`.

    PYTHONPATH=src:.:scripts python docs/design/prototypes/x28f/last_cases.py
    ... last_cases.py <x27 prototypes directory> [seeds.json]

A flow f = g(T) = exp(-k0 exp(0.02 T)) is made while T goes from 0 to `rise`, and a loop lets the
part p out. `loop`: f is made in the loop, m = (1-p) m + g. `before`: f is made before the loop,
m = f + (1-p) m. `fed`: as `before`, with a feed of 1e-3 mol/s, so m itself is not held. 3000 random
draws each: how many solves end with an m that is off by more than 3.1e-8 mol/s. With a directory:
X27's steep cases, the 400 random steps and the 400 rough starts under the rule; with a file as
well, the seeds of the rough starts that do not converge are written there.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from functools import partial
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "check"), *sys.argv[1:2]]

import hold_step as small  # noqa: E402
from last import SEEN, full_last  # noqa: E402

RULES = ("off", "held", "all", "after")


def tolerance(name: str) -> float:
    return 1e-6 if name in ("x0", "T") else 3.1e-8


def solve(kind, tol, p, k0, rise, which, tau=tolerance):
    """The end, the accepted alphas and the true m."""

    def g(t):
        return np.exp(-k0 * np.exp(0.02 * t))

    def dg(t):
        return -g(t) * k0 * 0.02 * np.exp(0.02 * t)

    fed = 1e-3 if kind == "fed" else 0.0
    start = (g(0) + fed) / p
    if kind == "loop":
        made = small.problem(
            lambda x: (x[0] - rise, x[1] - x[2] - g(x[0]), x[2] - (1 - p) * x[1]),
            lambda x: [[1, 0, 0], [-dg(x[0]), 1, -1], [0, p - 1, 1.0]],
            3, {1: 0.0, 2: 0.0}, tol,
        )  # fmt: skip
        x0, at = (0.0, start, (1 - p) * start), 1
    else:
        made = small.problem(
            lambda x: (x[0] - rise, x[1] - g(x[0]), x[2] - x[1] - fed - (1 - p) * x[2]),
            lambda x: [[1, 0, 0], [-dg(x[0]), 1, 0], [0, -1, p]],
            3, {1: 0.0, 2: 0.0}, tol,
        )  # fmt: skip
        x0, at = (0.0, g(0), start), 2
    found, alphas = small.solve(made, x0, partial(full_last, tau, which))
    return found, alphas, found.x[at], (g(rise) + fed) / p


def sweep(kind):
    for which in RULES:
        rng, ended, wrong = np.random.default_rng(11), Counter(), Counter()
        again, worst = 0, 0.0
        for _ in range(3000):
            tol = float(rng.choice([1e-9, 4e-7]))
            p, k0 = float(10 ** rng.uniform(-4, -0.3)), float(rng.uniform(1, 25))
            found, _, m, true = solve(kind, tol, p, k0, float(rng.uniform(-40, 60)), which)
            ended[found.outcome] += 1
            again += SEEN["again"]
            if found.converged and abs(m - true) > 3.1e-8:
                zero = "f held at 0" if found.x[1] == 0.0 else "no flow at 0"
                wrong[zero] += 1
                worst = max(worst, abs(m - true)) if zero == "f held at 0" else worst
        print(f"{kind} [{which}]: {dict(ended)}, one more step in {again}; m off: {dict(wrong)}, "
              f"the worst with f at 0 {worst:.2g} mol/s")  # fmt: skip


def traces():
    for tol, p, k0, rise in ((1e-9, 1e-3, 15.0, 16.4), (4e-7, 1e-2, 9.0, 24.8)):
        for which in RULES:
            found, alphas, m, true = solve("loop", tol, p, k0, rise, which)
            end = f"{found.outcome} {alphas} m {m:.17g}, true {true:.17g}"
            print(f"purge {p}, tol {tol:g} [{which}]: {end}")
    for kind in ("loop", "before", "fed"):
        sweep(kind)


def steps(steep, which):
    def heated(k0, rise):
        with full_last(tolerance, which):
            return steep.fix2.heated(k0, rise)

    print(f"[{which}] steep", "; ".join(f"({a},{b:+d}) {heated(a, b)}" for a, b in steep.STEEP))
    rng, ended, asked, again, off = np.random.default_rng(7), Counter(), 0, 0, 0.0
    for _ in range(400):
        ended[heated(float(rng.uniform(1, 25)), float(rng.uniform(-40, 60))).split()[0]] += 1
        asked, again = asked + SEEN["asked"], again + SEEN["again"]
        off = max(off, abs(steep.END["x"][1] + steep.END["x"][2] - 1))
    print(f"[{which}] 400 random steps {dict(ended)}, judged {asked}, one more step in {again}, "
          f"balance off {off:.2e}")  # fmt: skip


def rough(steep, target):
    ended, today, new, failed = Counter(), 0, [], {}
    for seed in range(400):
        _, problem, z = steep.case(seed)
        found, _, _ = steep.fix1.from_state(problem, z)
        today += found.converged
        if not found.converged:
            with full_last(tolerance, "after"):
                found, _, _ = steep.fix1.from_state(problem, z)
            if found.converged:
                new.append(seed)
            else:
                failed[seed] = found.outcome
        ended[found.outcome] += 1
    print(f"400 rough starts: today {today}, with the rule {dict(ended)}, new {new}")
    if target:
        made = {"new": new, "failed": {str(k): v for k, v in failed.items()}}
        Path(target).write_text(json.dumps(made, indent=0) + "\n")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        traces()
    else:
        import steep as harness

        for word in ("off", "all", "after"):
            steps(harness, word)
        rough(harness, sys.argv[2] if len(sys.argv) > 2 else None)
