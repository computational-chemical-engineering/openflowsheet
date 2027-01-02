"""X28F-DC2, point 1: can (g) refuse a right state for ever, by rounding in a large loop?

    PYTHONPATH=src:.:scripts python docs/design/prototypes/x28f/check/last_round.py

T, a trace f = g(T) and its loop flow m (purge p), and beside them the main component of the same
loop: N = F + R, R = (1 - p) N. The rows of N close to rounding only, eps N, which (1 - p) makes
eps N / p of a step. 200 draws per cell of the feed F and p; the trace's answer is exact in all.
"""

import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

import hold_step as small  # noqa: E402
import last  # noqa: E402
import last_loops as loops  # noqa: E402

loops.TEMPERATURES.update({"x0"})
for feed in (1.0, 100.0, 1000.0):
    for p in (1e-2, 1e-3, 1e-4):
        told = []
        for which in ("off", "all"):
            rng, ended, asked, again = np.random.default_rng(3), Counter(), 0, 0
            for _ in range(200):
                k, rise, main = (
                    rng.uniform(5, 20),
                    rng.uniform(10, 60),
                    feed * rng.uniform(0.9, 1.1),
                )

                def rows(x, k=k, rise=rise, main=main, p=p):
                    return (
                        x[0] - rise,
                        x[1] - loops.made(k, x[0]) - (1 - p) * x[1],
                        x[2] - main - x[3],
                        x[3] - (1 - p) * x[2],
                    )

                def jac(x, k=k, p=p):
                    return [
                        [1, 0, 0, 0],
                        [-loops.slope(k, x[0]), p, 0, 0],
                        [0, 0, 1, -1],
                        [0, 0, p - 1, 1.0],
                    ]

                made = small.problem(rows, jac, 4, dict.fromkeys((1, 2, 3), 0.0), 1e-9)
                x0 = (0.0, loops.made(k, 0.0) / p, main, 0.0)
                found, _ = small.solve(made, x0, lambda w=which: last.full_last(loops.tolerance, w))
                ended[found.outcome] += 1
                asked, again = asked + last.SEEN["asked"], again + last.SEEN["again"]
            told.append(f"[{which}] {dict(ended)}, judged {asked}, refused {again}")
        print(f"feed {feed:g}, purge {p:g}, loop {feed / p:g} mol/s: {'; '.join(told)}", flush=True)
