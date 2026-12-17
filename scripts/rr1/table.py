# ruff: noqa: B007, E501  (RR1 diagnosis tool, run once; not product code)
import collections
import json
import pickle
import sys

import numpy as np

sys.path.insert(0, sys.argv[0].rsplit("/", 1)[0])
from analyse import kkt40, kkt_float, replica

import openflowsheet.phase.multiphase as mp

d = pickle.load(open(sys.argv[1], "rb"))
calls = d["calls"]
groups = collections.OrderedDict()
for i, c in enumerate(calls):
    if c["passes"] >= 500:
        groups.setdefault(c["ln_phi"].tobytes() + c["z"].tobytes(), []).append(i)
rows, fixture = [], []
for key, idx in groups.items():
    c = calls[idx[0]]
    _, lg = replica(c["ln_phi"], c["z"])
    u64 = kkt_float(c["ln_phi"], c["z"], c["beta"])[0]
    u40, g40 = kkt40(c["ln_phi"], c["z"], c["beta"])
    best = None
    for drop in range(3):
        keep = [p for p in range(3) if p != drop]
        b = np.zeros(3)
        b[keep] = mp._rachford_rice(c["ln_phi"][keep], c["z"])
        w = kkt40(c["ln_phi"], c["z"], b)[0]
        if best is None or w < best[0]:
            best = (w, drop, b)
    gmax = max(abs(x) for x in g40) * 5 * float(np.finfo(float).eps)
    rows.append(
        (
            idx[0],
            len(idx),
            c["z"],
            c["beta"],
            dict(lg["kinds"]),
            lg["holds"],
            dict(lg["ranks"]),
            lg["first_repeat"],
            u64,
            u40,
            gmax,
            best[1],
            best[0],
        )
    )
    fixture.append(
        {
            "first_call": idx[0],
            "calls": len(idx),
            "ln_phi": [[float(v).hex() for v in row] for row in c["ln_phi"]],
            "z": [float(v).hex() for v in c["z"]],
            "beta_capped": [float(v).hex() for v in c["beta"]],
            "beta_minimiser": [float(v).hex() for v in best[2]],
            "zero_slot_at_minimiser": best[1],
        }
    )
json.dump(
    {
        "source": "F5 cold (benchmarks/x08/changeset.json, default policy), wp/PERF 65c67bcd, Python path",
        "operands": fixture,
    },
    open(sys.argv[2], "w"),
    indent=1,
)
print(
    "| call | repeats | z | β at the cap | passes N/Fl/C | holds | (\\|F\\|, rank) | repeated β | v64 units | KKT40 units | max\\|g\\|/r | min: β_p = 0 | min KKT40 |"
)
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for r in rows[:26]:
    k = r[4]
    print(
        f"| {r[0]} | {r[1]} | ({r[2][0]:.6g}, {r[2][1]:.6g}) | ({r[3][0]:.6g}, {r[3][1]:.6g}, {r[3][2]:.6g}) | "
        f"{k.get('N', 0)}/{k.get('Fl', 0)}/{k.get('C', 0)} | {r[5]} | {', '.join(f'({a},{b}):{n}' for (a, b), n in r[6].items())} | "
        f"{'none' if r[7] is None else r[7]} | {r[8]:.3g} | {r[9]:.3g} | {r[10]:.3g} | {r[11]} | {r[12]:.3g} |"
    )
u40 = [r[9] for r in rows]
gm = [r[10] for r in rows]
mk = [r[12] for r in rows]
print(
    f"ALL {len(rows)} distinct: KKT40 min {min(u40):.3g} max {max(u40):.3g}; max|g| min {min(gm):.3g} max {max(gm):.3g}; minimiser KKT40 max {max(mk):.3g}"
)
