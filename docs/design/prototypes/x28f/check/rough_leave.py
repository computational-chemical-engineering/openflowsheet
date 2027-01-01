"""X28F-DC, claim 6: can a method that only lowers the merit leave the 125 failed ends?

    python docs/design/prototypes/x28f/check/rough_leave.py <x27 prototypes directory> <json in>

After `rough_roots.py` (reads the table it wrote). From the end of each failed solve with the hold
rule: the least-squares step inside the bounds (scipy `lsq_linear` on the scaled Newton system), the
same Armijo test, no crossing of a bound, at most 200 steps: a method that only lowers the merit and
keeps every bound. Reports how many of the 125 it brings to the steady state, and for the rest
whether its own end is a least point of the merit inside the bounds (slope against merit).
"""

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.optimize import lsq_linear

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), sys.argv[1]]
TABLE = Path(sys.argv[2])
sys.argv = sys.argv[:2]

import steep  # noqa: E402

QUANTILES = [0, 0.1, 0.25, 0.5, 0.75, 0.9, 1]


def system(problem, z):
    f = np.array(problem.residual(z).values)
    row = problem.scaling.row_vector(problem.row_ids)
    col = problem.scaling.column_vector(problem.variable_ids)
    return f, f / row, problem.jacobian(z).toarray() * col / row[:, None], col


def bounded(problem, z, most=200, width=None):
    """Least-squares steps inside the bounds; `width`: largest scaled step (None: no limit)."""
    tol = problem.tolerance_vector()
    for k in range(most + 1):
        f, r, j, col = system(problem, z)
        if np.all(np.abs(f) <= tol):
            return "CONVERGED", k, z
        low = -z / col
        high = np.full(z.size, np.inf)
        if width is not None:
            low, high = np.maximum(low, -width), np.full(z.size, width)
        low = np.minimum(low, -1e-300)
        d = lsq_linear(j, -r, (low, high), method="bvls", tol=1e-14).x
        phi, slope = 0.5 * r @ r, r @ (j @ d)
        a = 1.0
        for _ in range(30):
            trial = np.maximum(z + a * d * col, 0.0)
            got = problem.residual(trial)
            if got.values is not None:
                s = np.array(got.values) / problem.scaling.row_vector(problem.row_ids)
                if 0.5 * s @ s <= phi + 1e-4 * a * slope:
                    break
            a *= 0.5
        else:
            return "NO_STEP", k, z
        z = trial
    return "BUDGET", most, z


def main():
    rows = json.loads(TABLE.read_text())
    bad = [r for r in rows if r["end"] != "CONVERGED"]
    tally, left, by, both, flat, lower = Counter(), [], Counter(), Counter(), [], []
    for r in bad:
        _, problem, z = steep.case(r["seed"])
        found, x = steep.solved(problem, z, "hold")
        end, _, y = bounded(problem, x)
        tally[end] += 1
        merit = [0.5 * np.sum(system(problem, v)[1] ** 2) for v in (x, y)]
        lower.append(merit[1] / merit[0])
        if end != "CONVERGED":
            _, s, j, col = system(problem, y)
            low = np.minimum(-y / col, -1e-300)
            d = lsq_linear(j, -s, (low, np.full(y.size, np.inf)), method="bvls", tol=1e-14).x
            flat.append(float(-(s @ (j @ d)) / (s @ s)))
        by.update([(r["end"], r["free"])])
        good = end == "CONVERGED" and abs(y[0] / r["roots"][0] - 1) < 1e-3
        left += [r["seed"]] if good else []
        again = bounded(problem, z)[0]
        both[(end, again)] += 1
    print("end of the hold solve, end without bounds:", dict(by))
    print("merit after it over merit at the hold solve's end:", np.quantile(lower, QUANTILES))
    print(
        "not converged: at a least point of the merit (slope below 1e-3):",
        sum(s < 1e-3 for s in flat),
    )
    print(
        "not converged: slope against merit, quantiles (1: a Newton step)",
        np.quantile(flat, QUANTILES),
    )
    print(
        "bounded least squares from the end state:", dict(tally), "at the steady state:", len(left)
    )
    print("the same (from the end state, from the start):", dict(both))
    free = {r["seed"] for r in bad if r["free"] == "CONVERGED"}
    print("ends of those it brings home:", Counter(r["end"] for r in bad if r["seed"] in left))
    print("left by it or converged without bounds:", len(free | set(left)), "of", len(bad))
    conv = [r for r in rows if r["end"] == "CONVERGED"]
    off = max(min(abs(r["end_s"] / q - 1) for q in r["roots"]) for r in conv)
    print("check of h: converged solves against its roots, largest relative gap", off)
    ok = [r for r in bad if r["free"] == "CONVERGED"]
    print(
        "the same for the",
        len(ok),
        "without bounds",
        max(abs(r["free_s"] / r["roots"][0] - 1) for r in ok),
    )
    print("without bounds, all 400:", Counter(r["free"] for r in rows))


main()
