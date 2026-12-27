"""X13 section 7.1: the shipped `cubic.pr-v1` against the X13 reference model at EQ3 and EQ4.

Not a source of expectations: `x13_reference.py` imports nothing of `openflowsheet`. This script
shows that (1) the method's h, v and ln phi with ADR 0063 D4's shifts equal the reference's, (2)
with s0 in the records its (H - T S)/RT equals sum n mu/RT, so it carries a Gibbs reactor, and (3)
records without s0, as every shipped one, are refused. Prints one line; exit 1 on a miss.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from x13_kernel import DATA, FL, P0, RECORDS, Face, R

from openflowsheet.methods.convention import ConventionRefusedError, check_reaction, shifts
from openflowsheet.methods.cubic_pr import CubicAnchors, CubicParameters, CubicPR


def record(c, entropy=True):
    s = {"value": RECORDS[c]["s"]} if entropy else None
    entry = {"phase": "ig", "h": {"value": RECORDS[c]["h"]}, "s": s}
    return {"id": c, "anchor_phase": "ig", "formation": [entry]}


def refused(c):
    try:
        check_reaction({c: record(c, entropy=False)}, {c: -1.0}, "g")
    except ConventionRefusedError as error:
        return error.coded.code == "component_not_reaction_consistent"
    return False


def main():
    cases = json.loads(Path(__file__).with_name("x13_reference.json").read_text())["equilibrium"]
    worst = {"h": 0.0, "v": 0.0, "lnphi": 0.0, "g": 0.0}
    for case in (cases["EQ3"], cases["EQ4"]):
        sp, t, p = case["species"], case["T"], case["P"]
        n = [float(x) for x in case["n"]]
        tc, pc, w, mass = (tuple(DATA[c][i] for c in sp) for i in (2, 3, 4, 1))
        cp = tuple(tuple(RECORDS[c]["b"]) for c in sp)
        kij = tuple((0.0,) * len(sp) for _ in sp)
        parameters = CubicParameters(tuple(sp), tc, pc, w, mass, cp, kij)
        found = CubicPR(parameters).evaluate("FLUID", np.array([t]), np.array([p]), np.array([n]))
        shift = shifts(CubicAnchors(parameters), "ELEMENTAL-ref-v1", [(c, record(c)) for c in sp])
        root = int(np.nanargmin(np.abs(found.v.value[:, 0] - float(case["v_m3_per_mol"]))))
        total = sum(n)
        h = total * found.h.value[root, 0] + sum(
            a * shift.enthalpy[c] for a, c in zip(n, sp, strict=True)
        )
        s = total * found.s.value[root, 0] + sum(
            a * shift.entropy[c] for a, c in zip(n, sp, strict=True)
        )
        face = Face(sp, False, FL)
        ln_phi = found.ln_phi.value[root, 0]
        mu = [
            g + math.log(a / total) + f + math.log(p / P0)
            for g, a, f in zip(face.g0(t), n, ln_phi, strict=True)
        ]
        g = sum(a * m for a, m in zip(n, mu, strict=True))
        reference = face.phase(t, p, n)[0]
        misses = {
            "h": h / float(case["enthalpy_flow_W"]) - 1,
            "v": found.v.value[root, 0] / float(case["v_m3_per_mol"]) - 1,
            "lnphi": max(abs(a - b) for a, b in zip(ln_phi, reference, strict=True)),
            "g": ((h - t * s) / (R * t) - g) / g,
        }
        worst = {key: max(worst[key], abs(float(misses[key]))) for key in worst}
    ok = max(worst.values()) < 1e-13 and all(refused(c) for c in DATA)
    print(f"x13_crosscheck: {'OK' if ok else 'MISS'}", {k: f"{v:.1e}" for k, v in worst.items()})
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
