# ruff: noqa: E402  (probe script: imports follow its sys.path set-up)
import json
import sys

sys.path[:0] = ["tests/w3"]
import numpy as np
from test_w3_records import SUBSTREAM, _lock_of_the_file

from openflowsheet.material.phase_id import PhaseId
from openflowsheet.methods.native import compose_method
from openflowsheet.phase.multiphase import Slot, solve_set

d, lock = _lock_of_the_file()
prov = compose_method(d, lock, SUBSTREAM, convention="ELEMENTAL-ref-v1")
face = prov.face
r = json.load(open("benchmarks/w3/reference.json"))
s = {x["stream"]: x for x in r["streams"]}
order = prov.describe().components
ref = {12: 366.72242697504479, 7: 428.83926215174357}
for k, beta, P, bulk_root, inc_root, T0 in (
    (12, 0.0, 1215900.0, 0, 2, 360.0),
    (7, 1.0, 2634450.0, 2, 0, 428.0),
):
    z = np.array([float(s[k]["n_mol_s"][c]) for c in order])
    w = z / z.sum() if beta == 0.0 else np.array([0.0, 0.0, 0.8, 0.15, 0.05])
    bulk = Slot(PhaseId("FLUID", None, 1), "FLUID", bulk_root, tuple(z))
    seed = Slot(PhaseId("FLUID", None, 2), "FLUID", inc_root, tuple(w))
    try:
        solved, t, res, it, _ = solve_set(face, [bulk], z, P, T0, "PBETA", beta, incipient=seed)
        print(
            k,
            repr(t),
            "rel",
            abs(t - ref[k]) / ref[k],
            "it",
            it,
            "W",
            [round(x, 6) for x in solved[-1].n],
        )
    except Exception as e:
        print(k, type(e).__name__, e)
