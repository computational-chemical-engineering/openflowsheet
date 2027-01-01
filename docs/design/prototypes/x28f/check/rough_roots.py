"""X28F-DC, claim 6: every steady state of the 400 rough starts, without an inner iteration.

    python docs/design/prototypes/x28f/check/rough_roots.py <x27 prototypes directory> <json out>

At a steady state the CO row gives the conversion as a function of the CO inlet s alone,
x = 1 - (s - 1)/(b0 s), and each other inlet follows in closed form, so what is left is one explicit
function h(s) = x(s) - x_model(s). Its roots are the steady states. For each start: where the solve
with the hold rule ends; the CO inlet of the start against the roots; whether |h| rises on the way
from the start to the nearest root; and where the same solve ends with no lower bounds at all.
"""

import json
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), sys.argv[1]]
TABLE = Path(sys.argv[2])
sys.argv = sys.argv[:2]

import steep  # noqa: E402

from openflowsheet.numerics.newton import Evaluation  # noqa: E402

dc1, fix1 = steep.dc1, steep.fix1


def h_of(strong, purge, rate=3.0):
    b = (1 - purge) * np.array([1, 0.5, 0.1, 1, 1, 1.0]) * (1 - dc1.CUT)

    def h(s):
        s = np.asarray(s, float)
        x = 1 - (s - 1.0) / (b[0] * s)
        n = [s] + [(dc1.FEED[k] + b[k] * dc1.NU[k] * s * x) / (1 - b[k]) for k in range(1, 6)]
        return x - (1 - np.exp(-rate * np.exp(-strong * (s - 1.0)) * 4.12 / sum(n)))

    return h, 1.0 / (1 - b[0])


def roots(h, top):
    """Sign changes of h on a fine grid, each bisected; a near-touching extremum is reported."""
    grid = np.unique(np.r_[np.linspace(1.0, min(top, 4.0), 40001), np.geomspace(1.0, top, 40001)])
    value = h(grid)
    found = []
    for i in np.flatnonzero(np.sign(value[1:]) != np.sign(value[:-1])):
        a, c = grid[i], grid[i + 1]
        for _ in range(80):
            m = 0.5 * (a + c)
            a, c = (m, c) if np.sign(h(m)) == np.sign(h(a)) else (a, m)
        found.append(0.5 * (a + c))
    return np.array(found), grid, value


def barrier(h, grid, value, start, root):
    """max |h| between `start` and `root` over |h| at `start`: above 1, a way downhill is closed."""
    low, high = sorted((start, root))
    inside = np.abs(value[(grid > low) & (grid < high)])
    return float(max(inside.max(initial=0.0) / abs(float(h(start))), 1.0))


def guarded(residual):
    """A state outside the model's domain is an invalid trial, not an exception."""

    def asked(z):
        try:
            with np.errstate(all="ignore"):
                got = residual(z)
        except np.linalg.LinAlgError:
            return Evaluation("out_of_domain", message="no projection")
        if got.values is not None and not np.all(np.isfinite(got.values)):
            return Evaluation("out_of_domain", message="not finite")
        return got

    return asked


def main():
    table, rows = Counter(), []
    for seed in range(400):
        o, problem, z = steep.case(seed)
        h, top = h_of(**o)
        at, grid, value = roots(h, top)
        found, x = steep.solved(problem, z, "hold")
        free = replace(problem, lower_bounds={}, residual=guarded(problem.residual))
        loose, _, y = fix1.from_state(free, z)
        near = at[np.argmin(np.abs(np.log(at / z[0])))]
        rows.append(
            {
                "seed": seed,
                **o,
                "end": found.outcome,
                "start": float(z[0]),
                "roots": [float(r) for r in at],
                "ratio": float(max(near / z[0], z[0] / near)),
                "barrier": barrier(h, grid, value, float(z[0]), float(near)),
                "end_s": float(x[0]),
                "merit": float(found.merit),
                "free": loose.outcome,
                "free_s": float(y[0]),
                "free_low": float(np.min(y)),
            }
        )
        good = "converged" if found.converged else "failed"
        table[f"{good}, {len(at)} steady state(s)"] += 1
    TABLE.write_text(json.dumps(rows))
    print(dict(table))
    bad = [r for r in rows if r["end"] != "CONVERGED"]
    print("failed:", len(bad), Counter(r["end"] for r in bad))
    low = [min(r["roots"]) for r in bad]
    print("failed: least root, min and max", min(low), max(low))
    ratio = np.array([r["ratio"] for r in bad])
    print("failed: root over start, quantiles", np.quantile(ratio, [0, 0.1, 0.25, 0.5, 0.75, 1]))
    for limit in (1.1, 1.25, 1.5, 2.0):
        print(
            f"failed with a root within a factor {limit} of the start:", int((ratio < limit).sum())
        )
    print(
        "failed, no rise of |h| from the start to the root:", sum(r["barrier"] <= 1.0 for r in bad)
    )
    print("failed, without bounds:", Counter(r["free"] for r in bad))
    cured = [r for r in bad if r["free"] == "CONVERGED"]
    print("  of these at a state with no negative flow:", sum(r["free_low"] > -1e-9 for r in cured))
    print("  seeds", [r["seed"] for r in cured][:40])
    good = [r for r in rows if r["end"] == "CONVERGED"]
    print(
        "converged: least root below 1.5", sum(min(r["roots"]) < 1.5 for r in good), "of", len(good)
    )
    print("all with least root below 1.5:", sum(min(r["roots"]) < 1.5 for r in rows))
    ratio = np.array([r["ratio"] for r in good])
    print("converged: root over start, quantiles", np.quantile(ratio, [0, 0.1, 0.25, 0.5, 0.75, 1]))


main()
