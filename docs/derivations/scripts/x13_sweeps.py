"""X13 acceptance sweeps (docs/derivations/X13-spec.md section 6.6) over `x13_sweeps.json`.

`python x13_sweeps.py --check` solves every state from the default start and exits 0 only if every
set has 0 failures, 0 returned states with a witness, 0 states above the least G/RT on record, and
no solve above 60 steps. `--sets S1,H1` takes a part. `--solver module:function` puts another
implementation under the same judgment (WO2, WO3): the function gets
(species, feed, T, P, None) for a set at (T, P) and (species, feed, None, P, H) for a set at (h, P),
and returns (T, phases, steps), phases a list of amounts over `species` per slot; it raises when it
types a failure. The judgment itself always uses this repository's reference kernel.
`--write` puts the results of the kernel into the file; the states are never redrawn."""

from __future__ import annotations

import importlib
import itertools
import json
import math
import sys
import time
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import x13_kernel as k  # noqa: E402

DATA = Path(__file__).with_suffix(".json")
MOST = 60


def kernel(species, feed, t, p, h):
    """The reference kernel, in the form a solver under test must have."""
    f = k.Face(species, False, k.FL)
    if h is None:
        e = k.equilibrium(f, feed, t, p)
        return t, e.phases, sum(not x[0].startswith(("slot", "stage")) for x in e.log)
    t, phases, evals, _ = k.at_enthalpy(f, feed, h, p, 600.0)
    return t, phases, evals


def branches(f, t, p, q):
    """The enthalpies of a slot on every root whose G/RT per mole is within 1e-9 of the least: on
    the saturation line of a nearly pure fluid rounding cannot tell the two roots apart."""
    out = []
    for root in ("low", "high"):
        phi, dep, _ = f.phase(t, p, q, root)
        out.append((sum(a * b for a, b in zip(q, phi, strict=True)) / sum(q), dep * sum(q)))
    ideal = sum(a * b[0] for a, b in zip(q, f.pure(t), strict=True))
    return [ideal + h for g, h in out if g <= min(out)[0] + 1e-9]


def judge(species, feed, t, p, h, got):
    """(reason or None, G/RT) of a returned state: balances, energy, tangent plane."""
    f = k.Face(species, False, k.FL)
    t, phases, _ = got
    n = [sum(q) for q in zip(*phases, strict=True)]
    for r in k.element_matrix(species)[1]:
        want = float(sum(Fraction(a) * c for a, c in zip(feed, r, strict=True)))
        if abs(sum(a * c for a, c in zip(n, r, strict=True)) - want) > 1e-10 * want:
            return "balance", None
    if h is not None:
        parts = [branches(f, t, p, q) for q in phases]
        if min(abs(sum(c) - h) for c in itertools.product(*parts)) > 1e-3:
            return "energy", None
    g, total = [a + math.log(p / k.P0) for a in f.g0(t)], 0.0
    for q in phases:
        s, phi = sum(q), f.phase(t, p, q)[0]
        total += sum(a * (b + math.log(a / s) + c) for a, b, c in zip(q, g, phi, strict=True) if a)
    tms = [b[0] for b in (k.tm_min(f, q, t, p) for q in phases) if b]
    return ("witness" if min(tms, default=0.0) < k.WITNESS else None), total


def main(argv):
    doc = json.loads(DATA.read_text())
    option = {a: b for a, b in zip(argv, argv[1:], strict=False) if a.startswith("--")}
    solve = kernel
    if "--solver" in option:
        module, name = option["--solver"].split(":")
        solve = getattr(importlib.import_module(module), name)
    good = True
    for label in option.get("--sets", ",".join(doc["sets"])).split(","):
        rows, t0 = doc["sets"][label], time.monotonic()
        count, most, phases = {"failure": 0, "witness": 0, "other": 0, "above": 0}, 0, {}
        for row in rows:
            args = (row["species"], row["feed"], row.get("T"), row["P"], row.get("H"))
            try:
                got = solve(*args)
            except ArithmeticError as e:
                count["failure"] += 1
                print(label, "FAILURE", e, args)
                continue
            why, g = judge(*args, got)
            if why:
                count["witness" if why == "witness" else "other"] += 1
                print(label, why, args)
                continue
            if "--write" in argv:
                row["phases"], row["G_over_RT"] = len(got[1]), float(f"{g:.12g}")
                if row.get("H") is not None:
                    row["T_found"] = float(f"{got[0]:.10g}")
            elif g > row["G_over_RT"] + 1e-9 * abs(g) and row.get("H") is None:
                count["above"] += 1
                print(label, "above the least G on record", g - row["G_over_RT"], args)
            most, phases[len(got[1])] = max(most, got[2]), phases.get(len(got[1]), 0) + 1
        ok = not any(count.values()) and most <= MOST
        good &= ok
        print(
            f"{label}: {len(rows)} states, {count['failure']} failures, {count['witness']} with a "
            f"witness, {count['other']} off balance, {count['above']} above; most steps {most}; "
            f"phases {dict(sorted(phases.items()))}; {time.monotonic() - t0:.0f} s"
        )
    if "--write" in argv:
        DATA.write_text(
            json.dumps(doc, separators=(",", ":")).replace('{"species"', '\n{"species"') + "\n"
        )
    print(f"x13_sweeps: {'OK' if good else 'FAILED'}")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
