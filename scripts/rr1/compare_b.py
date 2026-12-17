# ruff: noqa: E501, E731, B905  (RR1b proof tool, not product code)
"""RR1b: compare two `record_b.py` pickles (before, after): outcome, VERIFIED, state-point phase
sets, the solution state (max relative difference; T08-numerical-policy-v2 D2.1 τ = 1e-9 with the
ADR 0025 D5 kind scales), certificate checks, RR census, and the substitution events (SS removals
by label; the slot sets entering and leaving). Prints one SUMMARY line last.
    python compare_b.py <before.pkl> <after.pkl>
"""

import collections
import pickle
import sys

before, after = (pickle.load(open(p, "rb")) for p in sys.argv[1:3])
SCALE = {"n": 31.0, "P": 1e7, "Q": 1.01e6, "T": 1000.0}


def kind(var: str) -> float:
    field = var.split("~")[-1].split("[")[0]
    return SCALE.get(field, 0.0)


for name, d in (("before", before), ("after", after)):
    calls = d["calls"]
    shapes = collections.Counter(c["ln_phi"].shape for c in calls)
    capped = collections.Counter(c["ln_phi"].shape for c in calls if c["passes"] >= 500)
    refused = sum(1 for c in calls if c["refused"])
    removed = collections.Counter(r.split(":")[0] for s in d["substitutions"] for r in s["records"])
    transitions = collections.Counter(
        (len(s["in"]), len(s["out"]) if s["out"] is not None else None) for s in d["substitutions"]
    )
    print(
        f"{name}: calls {len(calls)} shapes {dict(shapes)} capped {dict(capped)} refused {refused} passes {sum(c['passes'] for c in calls)} wall {d['wall']:.1f}"
    )
    print(f"  SS removals {dict(removed)}; slots in->out {dict(transitions)}")
    print(
        f"  outcome {d['solved']['outcome']} verification {d['solved']['verification_status']} points {d['state']['state_points']}"
    )
cl_b, cl_a = before.get("closures", []), after.get("closures", [])
fl_b, fl_a = before.get("flashes", []), after.get("flashes", [])
conv = lambda cs: collections.Counter(
    None if c["record"] is None else c["record"].split(":")[0] for c in cs
)
print(f"  closures before {len(cl_b)} {dict(conv(cl_b))}; after {len(cl_a)} {dict(conv(cl_a))}")
closure_diff = [
    k
    for k, (x, y) in enumerate(zip(cl_b, cl_a))
    if (x["record"] is None) != (y["record"] is None) or x["slots"] != y["slots"]
]
closures_equal = len(cl_b) == len(cl_a) and not closure_diff
print(
    f"  closures equal {closures_equal}; differing indices (first 10) {closure_diff[:10]} of {len(closure_diff)}"
)
flash_diff = [
    k
    for k, (x, y) in enumerate(zip(fl_b, fl_a))
    if x["out"] != y["out"] or (x["error"] is None) != (y["error"] is None) or x["n"] != y["n"]
]
t_rel = max(
    (abs(x["t"] - y["t"]) / x["t"] for x, y in zip(fl_b, fl_a) if x["t"] and y["t"]), default=0.0
)
flashes_equal = len(fl_b) == len(fl_a) and not flash_diff
print(
    f"  flashes before {len(fl_b)} after {len(fl_a)}; discrete equal {flashes_equal} (first diffs {flash_diff[:5]}); max |dT|/T {t_rel:.3g}"
)
for k in closure_diff[:3]:
    print("   closure", k, cl_b[k], "->", cl_a[k])
sb, sa = before["state"], after["state"]
assert sb["variable_ids"] == sa["variable_ids"]
worst_rel, worst_d21, worst_var = 0.0, 0.0, None
for v in sb["variable_ids"]:
    x, y = float(sb["variables"][v]), float(sa["variables"][v])
    rel = abs(x - y) / max(abs(x), abs(y), 1e-300)
    d21 = abs(x - y) / max(
        abs(x), abs(y), kind(v) / 1e9 * 1e-9 * 1e9
    )  # s_f = τ_kind/1e-9 with τ = 1e-9
    if rel > worst_rel:
        worst_rel, worst_var = rel, v
    worst_d21 = max(worst_d21, d21)
    print(f"  {v}: {x!r} -> {y!r} rel {rel:.3g}")
cb, ca = before["certificate"], after["certificate"]
checks = (
    lambda c: [
        (k.get("check_id") or k.get("id"), k.get("status") or k.get("result"))
        for k in c.get("checks", [])
    ]
    if isinstance(c.get("checks"), list)
    else c.get("checks")
)
same_checks = checks(cb) == checks(ca)
same_points = sb["state_points"] == sa["state_points"]
same_phase = cb.get("phase_report") == ca.get("phase_report")
print(
    f"  certificate checks equal {same_checks}; phase_report equal {same_phase}; state_sha256 {sb['state_sha256'][:12]} -> {sa['state_sha256'][:12]}"
)
print(
    f"SUMMARY rr1b-compare outcome {before['solved']['outcome']}->{after['solved']['outcome']} "
    f"verified {before['solved']['verification_status']}->{after['solved']['verification_status']} "
    f"points_equal={same_points} closures_equal={closures_equal} flashes_equal={flashes_equal} checks_equal={same_checks} max_rel={worst_rel:.3g} ({worst_var}) d21_max={worst_d21:.3g}"
)
