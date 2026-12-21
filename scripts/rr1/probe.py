# ruff: noqa: E501, F841, N802  (RR1 diagnosis tool, run once; not product code)
"""Probe (not product code): on the recorded capped calls, (1) the distinct operands, (2) the
exact minimiser's active set (pairs solved in binary64 by the product RR itself on 2 slots, KKT of
the third checked at 40 digits), (3) a variant that tries (Fl) before (N) when lstsq truncates."""

import collections
import pickle
import sys

import numpy as np

sys.path.insert(0, sys.argv[0].rsplit("/", 1)[0])
from analyse import kkt40

import openflowsheet.phase.multiphase as mp
from openflowsheet.phase import rachford_rice

d = pickle.load(open(sys.argv[1], "rb"))
capped = [c for c in d["calls"] if c["passes"] >= 500]
keys = collections.Counter(c["ln_phi"].tobytes() + c["z"].tobytes() for c in capped)
print(f"capped {len(capped)}, distinct operands {len(keys)}, max repeats {max(keys.values())}")
uniq = {}
for c in capped:
    uniq.setdefault(c["ln_phi"].tobytes() + c["z"].tobytes(), c)
uniq = list(uniq.values())
eps = float(np.finfo(float).eps)


def F(ln_phi, z, beta):
    a = np.exp(-ln_phi - np.max(-ln_phi, axis=0))
    return float(beta.sum() - z @ np.log(beta @ a))


zero_at_min = collections.Counter()
gap = []
k40 = []
for c in uniq:
    best = None
    for drop in range(3):
        keep = [p for p in range(3) if p != drop]
        b2 = mp._rachford_rice(c["ln_phi"][keep], c["z"])
        beta = np.zeros(3)
        beta[keep] = b2
        w, gs = kkt40(c["ln_phi"], c["z"], beta)
        if best is None or w < best[0]:
            best = (w, drop, beta)
    zero_at_min[best[1]] += 1
    k40.append(best[0])
    gap.append(F(c["ln_phi"], c["z"], c["beta"]) - F(c["ln_phi"], c["z"], best[2]))
print(
    f"minimiser: zero slot {dict(zero_at_min)}; its 40-digit KKT units max {max(k40):.3g}; "
    f"F(capped) - F(min): min {min(gap):.3g} median {np.median(gap):.3g} max {max(gap):.3g}"
)


# (3) variant V2: (Fl) before (N) whenever |ρ| > τ r on F (probe only)
def direction_v1(beta, g, r, h, free, tau):
    pi = beta.size
    diagonal = np.diag(h)
    dd = np.where(diagonal > 0.0, diagonal, 1.0)
    on = free
    step = rachford_rice._rr_newton(h, dd, g, on)
    out = (beta[on] == 0.0) & (step[on] < 0.0)
    while out.any():
        on = on[~out]
        step = rachford_rice._rr_newton(h, dd, g, on)
        out = (beta[on] == 0.0) & (step[on] < 0.0)
    q = h[np.ix_(on, on)] @ step[on]
    rho = g[on] + q
    bound = tau * r[on]
    sc = 1.0 / np.sqrt(dd[on])
    rank = np.linalg.matrix_rank(h[np.ix_(on, on)] * np.outer(sc, sc), tol=None) if on.size else 0
    sv = (
        np.linalg.svd(h[np.ix_(on, on)] * np.outer(sc, sc), compute_uv=False)
        if on.size
        else np.zeros(0)
    )
    truncated = on.size and bool(np.sum(sv > 1e-14 * sv[0]) < on.size)
    if truncated and np.any(np.abs(rho) > bound):
        flat_step = np.zeros(pi)
        flat_step[on] = -rho / dd[on]
        flat_step[(beta == 0.0) & (flat_step < 0.0)] = 0.0
        if np.any(flat_step != 0.0):
            return flat_step, True
    return original_direction(beta, g, r, h, free, tau)


original_direction = rachford_rice._rr_direction
calls = {"n": 0}


def counting(*a, **k):
    calls["n"] += 1
    return direction_v1(*a, **k)


rachford_rice._rr_direction = counting
passes, k40v, gapv = [], [], []
for c in uniq:
    calls["n"] = 0
    beta = mp._rachford_rice(c["ln_phi"], c["z"])
    passes.append(calls["n"])
    k40v.append(kkt40(c["ln_phi"], c["z"], beta)[0])
print(
    f"V2 on the 52 capped operands: passes max {max(passes)} median {np.median(passes)}; 40-digit KKT max {max(k40v):.3g}"
)
fast = [c for c in d["calls"] if c["passes"] < 500]
fp, fk, same = [], [], 0
for c in fast:
    calls["n"] = 0
    beta = mp._rachford_rice(c["ln_phi"], c["z"])
    fp.append(calls["n"])
    fk.append(kkt40(c["ln_phi"], c["z"], beta)[0])
    same += beta.tobytes() == c["beta"].tobytes()
print(
    f"V2 on {len(fp)} fast calls: passes max {max(fp)}; KKT max {max(fk):.3g}; bitwise same {same}"
)
