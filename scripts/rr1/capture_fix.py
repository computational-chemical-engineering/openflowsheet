# ruff: noqa: E501, E731  (RR-fix proof tool, not product code)
"""RR-fix: write `tests/f5/data/rr_fix_near_duplicate_operands.json`: near-duplicate π > S operands
(the reviewer's recipe, `docs/reviews/RR-review.md` finding 1: ln φ ~ normal(0, 5), row 1 = row 0 +
δ normal(0, 1), z ~ dirichlet(1)) that the rule at 52422b51 refuses, the first `take` per (shape, δ)
in draw order, plus the reviewer's hex trace. Run with 52422b51's `src` first on PYTHONPATH.
    python capture_fix.py <out.json>
"""

import json
import sys

import numpy as np

from openflowsheet.phase import multiphase as mp

hexes = (
    lambda a: [[float(v).hex() for v in row] for row in a]
    if a.ndim == 2
    else [float(v).hex() for v in a]
)
TRACE = {
    "source": "RR review finding 1 trace (500 passes, residual 0.33331692 at 52422b51)",
    "ln_phi": [
        ["0x1.5410db050ff6dp+3", "-0x1.09685544f25abp+4"],
        ["0x1.5410db048e38cp+3", "-0x1.09685544cdd61p+4"],
        ["0x1.3f46b619e7811p+4", "0x1.656d48dc4a798p+4"],
    ],
    "z": ["0x1.1af742161cc95p-1", "0x1.ca117bd3c66d5p-2"],
}
operands = []
for shape, delta, seed, take in [
    ((3, 2), 1e-3, 7, 3),
    ((3, 2), 1e-7, 7, 3),
    ((3, 2), 1e-13, 7, 3),
    ((4, 2), 1e-7, 13, 1),
]:
    rng = np.random.default_rng(seed)
    got = draw = 0
    while got < take and draw < 400:
        ln_phi = rng.normal(0, 5, shape)
        ln_phi[1] = ln_phi[0] + delta * rng.normal(0, 1, shape[1])
        z = rng.dirichlet(np.ones(shape[1]))
        draw += 1
        try:
            mp._rachford_rice(ln_phi, z)
        except mp._RRNotConvergedError as refused:
            source = f"shape {shape} delta {delta:g} seed {seed} draw {draw}; 52422b51: {refused}"
            operands.append({"source": source, "ln_phi": hexes(ln_phi), "z": hexes(z)})
            got += 1
operands.append(TRACE)
with open(sys.argv[1], "w") as f:
    json.dump({"operands": operands}, f, indent=1)
    f.write("\n")
print(f"SUMMARY rr-fix capture: {len(operands)} operands")
