"""X28F-DC2, point 3: the flash's answer and the held set's near a liquid-liquid critical point.

    PYTHONPATH=src:.:scripts:tests:tests/f5 \
        python docs/design/prototypes/x28f/check/near_critical.py

The Margules pair of `tests/f5/x08_methods.py` (liquid only), A = 2 + eta. Its binodal is
ln((1 - x) / x) = A (1 - 2 x), solved in 50 digits; the lever rule gives the amount of the second
liquid at z. 10 mol/s, 300 K, 1 bar. For each eta and split: what the flash finds with its tm, and
the amount of the second liquid that the held set's solve (`solve_set`) gives from a start 1 % and
20 % off in the amounts. Counts the states where 4.4's three conditions hold (two held, one found,
-1e-8 <= tm < 0, flagged), and there which answer is nearer to the exact one.
"""

import sys
from collections import Counter

import mpmath as mp
import numpy as np

sys.path[:0] = ["tests", "tests/f5"]
import x08_methods as xm  # noqa: E402

from openflowsheet.phase.multiphase import FlashError, flash_face, solve_set  # noqa: E402

mp.mp.dps = 50
N, T, P = 10.0, 300.0, 1e5


def binodal(a):
    """The x = 1/2 - u < 1/2 of the two equal liquids; the root u = 0 divided out."""
    u = mp.sqrt(3 * (a - 2) / 8)
    half = mp.mpf(1) / 2
    return half - mp.findroot(
        lambda v: mp.log((half + v) / (half - v)) / (2 * v) - a,
        (u / 2, min(u * 2, half * 0.99)),
        solver="anderson",
        tol=1e-60,
    )


def main():
    seen, worst = Counter(), {}
    for eta in (1e-1, 1e-2, 3e-3, 1e-3, 3e-4, 1e-4, 1e-5, 1e-6):
        face = xm.mg(2.0 + eta, ("LIQUID",))
        x = binodal(mp.mpf(2.0 + eta))
        for beta in (1e-9, 1e-8, 1e-7, 1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 0.1, 0.3, 0.5):
            first = float(x + mp.mpf(beta) * (1 - 2 * x)) * N
            z = np.array([first, N - first])
            exact = (mp.mpf(z[0]) / (mp.mpf(z[0]) + mp.mpf(z[1])) - x) / (1 - 2 * x)
            exact = float(exact * (mp.mpf(z[0]) + mp.mpf(z[1])))
            try:
                found = flash_face(face, tuple(z), "TP", P, T, xm.MG_M)
            except FlashError as error:
                seen[f"flash refused: {str(error)[:30]}"] += 1
                continue
            report = found.stability
            tm, near = report.tm_min, report.near_threshold
            if len(found.slots) == 2:
                seen["the flash finds both"] += 1
                continue
            acts = near and tm is not None and tm < 0.0
            seen["one found, rule acts" if acts else "one found, rule does not act"] += 1
            if not acts:
                worst.setdefault("no act", []).append((exact, eta, beta, tm))
                continue
            for off in (0.01, 0.2):
                b = min(beta * (1 + off), 0.9)
                two = flash_face(xm.mg(2.1, ("LIQUID",)), (5.0, 5.0), "TP", P, T, xm.MG_M).slots
                start = [
                    type(two[0])(
                        two[0].phase,
                        two[0].model,
                        two[0].root,
                        (float(x) * N * (1 - b), float(1 - x) * N * (1 - b)),
                    ),
                    type(two[1])(
                        two[1].phase,
                        two[1].model,
                        two[1].root,
                        (float(1 - x) * N * b, float(x) * N * b),
                    ),
                ]
                try:
                    solved, *_, removed = solve_set(face, start, z, P, T, "TP")
                except FlashError as error:
                    seen[f"held refused: {str(error)[:34]}"] += 1
                    continue
                if len(solved) < 2:
                    seen["held: a slot vanished"] += 1
                    continue
                by_x = sorted(solved, key=lambda s: s.n[0] / sum(s.n))
                held = abs(sum(by_x[1].n) - exact)
                better = "held nearer" if held < exact else "FLASH NEARER"
                seen[better] += 1
                if held > 3.1e-8:
                    seen["held off by more than 3.1e-8"] += 1
                worst.setdefault(better, []).append((held, exact, eta, beta, tm))
    print(dict(seen))
    for key, rows in worst.items():
        rows.sort(reverse=True)
        print(key, len(rows), [tuple(f"{v:.2g}" for v in r) for r in rows[:8]])


main()
