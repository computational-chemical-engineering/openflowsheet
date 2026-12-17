# ruff: noqa: E501, E731, B905  (RR1b proof tool, not product code)
"""RR1b: write `tests/f5/data/rr1b_f5_reached_operands.json` from `record_b.py` pickles:
`fast`: a fixed sample of the pre-rule π ≤ S calls (every 10th distinct (2, 2) operand in
first-call order, and every distinct (1, 2) one) with their pre-rule β (the rule must leave them
bitwise); `reached`: every distinct operand the rule's runs reach that no pre-rule run reached,
from each backend, with the backend named (KKT only: self-generated β is no reference).
    python reached_b.py <py-before.pkl> <native-before.pkl> <py-after.pkl> <native-after.pkl>
"""

import json
import pickle
import sys

py_b, nat_b, py_a, nat_a = (pickle.load(open(p, "rb")) for p in sys.argv[1:5])
key = lambda c: c["ln_phi"].tobytes() + c["z"].tobytes()
hexes = (
    lambda a: [float(v).hex() for v in a.ravel()]
    if a.ndim == 1
    else [[float(v).hex() for v in row] for row in a]
)
seen = {key(c) for d in (py_b, nat_b) for c in d["calls"]}
distinct = {}
for c in py_b["calls"]:
    if c["passes"] < 500:
        distinct.setdefault(key(c), c)
wide = [c for c in distinct.values() if c["ln_phi"].shape == (2, 2)]
fast = wide[::10] + [c for c in distinct.values() if c["ln_phi"].shape == (1, 2)]
reached, keys = [], set()
for backend, d in (("python", py_a), ("native", nat_a)):
    for c in d["calls"]:
        if key(c) not in seen and key(c) not in keys:
            keys.add(key(c))
            reached.append({"backend": backend, "ln_phi": hexes(c["ln_phi"]), "z": hexes(c["z"])})
out = {
    "source": "F5 cold (benchmarks/x08/changeset.json, default policy): before at wp/RR 139960ba (Python) and pilot/K1P 8d15e63c (OFS_KERNEL=native); after at the RR1b rule (Python, and K1P with the rule's multiphase.py, native); scripts/rr1/record_b.py, reached_b.py",
    "fast": [
        {"ln_phi": hexes(c["ln_phi"]), "z": hexes(c["z"]), "beta": hexes(c["beta"])} for c in fast
    ],
    "reached": reached,
}
with open("tests/f5/data/rr1b_f5_reached_operands.json", "w") as f:
    json.dump(out, f, indent=1)
shapes = {}
for r in reached:
    s = (len(r["ln_phi"]), r["backend"])
    shapes[s] = shapes.get(s, 0) + 1
print(f"SUMMARY rr1b-reached fast={len(fast)} reached={len(reached)} by (pi, backend) {shapes}")
