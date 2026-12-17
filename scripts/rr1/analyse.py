# ruff: noqa: B007, B023, E501  (RR1 diagnosis tool, run once; not product code)
"""RR1 diagnosis step 2: replay the recorded `_rachford_rice` calls through an instrumented copy of
the algorithm (bit-checked against the recorded result), and per capped call report the scaled
projected KKT residual, rank, pass kinds, holds, repeated β; 40-digit KKT on a sample.

    python analyse.py <calls.pkl> [sample=40]
"""

from __future__ import annotations

import collections
import math
import pickle
import sys

import mpmath
import numpy as np

EPS = float(np.finfo(float).eps)


def replica(ln_phi, z):
    pi, components = ln_phi.shape
    tau = 2.0 * (pi + components) * EPS
    a = np.exp(-ln_phi - np.max(-ln_phi, axis=0))

    def objective(beta):
        return float(beta.sum() - z @ np.log(beta @ a))

    log = {
        "kinds": collections.Counter(),
        "holds": 0,
        "ranks": collections.Counter(),
        "exit": "cap",
        "seen": {},
        "first_repeat": None,
        "cycle": None,
        "ls_exhausted": 0,
        "halvings": collections.Counter(),
        "lam0": collections.Counter(),
    }
    beta = np.full(pi, float(z.sum()) / pi)
    value = objective(beta)
    for it in range(500):
        key = beta.tobytes()
        if key in log["seen"] and log["first_repeat"] is None:
            log["first_repeat"] = it
            log["cycle"] = it - log["seen"][key]
        log["seen"].setdefault(key, it)
        e = beta @ a
        r = a @ (z / e)
        g = 1.0 - r
        free = np.flatnonzero((beta > 0.0) | (g < 0.0))
        if free.size == 0 or float(np.max(np.abs(g[free]))) <= 1e-15:
            log["exit"] = "grad"
            break
        h = (a * (z / e**2)) @ a.T
        # _rr_direction, instrumented
        diagonal = np.diag(h)
        d = np.where(diagonal > 0.0, diagonal, 1.0)
        on = free

        def newton(on):
            step = np.zeros(pi)
            rank = 0
            if on.size:
                scale = 1.0 / np.sqrt(d[on])
                scaled = h[np.ix_(on, on)] * np.outer(scale, scale)
                sol, _, rank, _ = np.linalg.lstsq(scaled, -g[on] * scale, rcond=1e-14)
                step[on] = scale * sol
            return step, rank

        step, rank = newton(on)
        out = (beta[on] == 0.0) & (step[on] < 0.0)
        while out.any():
            log["holds"] += 1
            on = on[~out]
            step, rank = newton(on)
            out = (beta[on] == 0.0) & (step[on] < 0.0)
        log["ranks"][(int(on.size), int(rank))] += 1
        q = h[np.ix_(on, on)] @ step[on]
        rho = g[on] + q
        bound = tau * r[on]
        flat = False
        kind = None
        if np.any(np.abs(q) > bound):
            kind = "N"
            if float(g @ step) >= 0.0:
                kind = "N-grad"
                step = np.zeros(pi)
                step[free] = -g[free]
        else:
            step = np.zeros(pi)
            if np.any(np.abs(rho) > bound):
                step[on] = -rho / d[on]
                step[(beta == 0.0) & (step < 0.0)] = 0.0
                flat = bool(np.any(step != 0.0))
                if flat:
                    kind = "Fl"
            if not flat:
                held = np.setdiff1d(free, on)
                held = held[(beta[held] == 0.0) & (g[held] < -tau * r[held])]
                if held.size == 0:
                    log["exit"] = "none"
                    break
                k = int(held[np.argmin(g[held] / r[held])])
                step[k] = -g[k] / h[k, k]
                kind = "C"
        log["kinds"][kind] += 1
        if flat:
            limit, blocking = math.inf, -1
            for k in np.flatnonzero(step < 0.0):
                if -beta[k] / step[k] < limit:
                    limit, blocking = -beta[k] / step[k], int(k)
            if limit == math.inf:
                limit = 1.0
        else:
            limit, blocking = 1.0, -1
            for k in free:
                if step[k] < 0.0 and beta[k] + step[k] <= 0.0:
                    if -beta[k] / step[k] < limit:
                        limit, blocking = -beta[k] / step[k], int(k)
        lam = limit
        for n_half in range(60):
            trial = np.maximum(beta + lam * step, 0.0)
            if lam == limit and blocking >= 0:
                trial[blocking] = 0.0
            e_trial = trial @ a
            if np.all(e_trial > 0.0) and (
                objective(trial) <= value or float((1.0 - a @ (z / e_trial)) @ step) <= 0.0
            ):
                break
            lam *= 0.5
        else:
            log["exit"] = "ls"
            log["ls_exhausted"] += 1
            break
        log["halvings"][n_half] += 1
        log["last_kind"] = kind
        beta, value = trial, objective(trial)
    log["passes"] = sum(log["kinds"].values()) + (1 if log["exit"] in ("none",) else 0)
    log["distinct"] = len(log["seen"])
    del log["seen"]
    return beta, log


def kkt_float(ln_phi, z, beta):
    """The binary64 scaled projected KKT: max_p v_p / ((π+S) ε r_p) (v as RR-1 Q1)."""
    pi, components = ln_phi.shape
    a = np.exp(-ln_phi - np.max(-ln_phi, axis=0))
    e = beta @ a
    if not np.all(e > 0.0):
        return math.inf, None, None
    r = a @ (z / e)
    g = 1.0 - r
    v = np.where(beta > 0.0, np.abs(g), np.maximum(0.0, -g))
    return float(np.max(v / ((pi + components) * EPS * r))), g, r


def kkt40(ln_phi, z, beta):
    pi, components = ln_phi.shape
    unit = (pi + components) * EPS
    worst = 0.0
    gs = []
    with mpmath.workdps(40):
        a = [
            [mpmath.exp(-mpmath.mpf(float(v))) if math.isfinite(v) else mpmath.mpf(0) for v in row]
            for row in ln_phi
        ]
        e = [
            sum(mpmath.mpf(float(beta[q])) * a[q][i] for q in range(pi)) for i in range(components)
        ]
        for p in range(pi):
            r = sum(mpmath.mpf(float(z[i])) * a[p][i] / e[i] for i in range(components) if z[i])
            units = float((1 - r) / (unit * r))
            gs.append(units)
            worst = max(worst, abs(units) if beta[p] > 0.0 else max(-units, 0.0))
    return worst, gs


def main():
    data = pickle.load(open(sys.argv[1], "rb"))
    sample = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    calls = data["calls"]
    shapes = collections.Counter()
    capped = []
    mismatch = 0
    for index, c in enumerate(calls):
        beta, log = replica(c["ln_phi"], c["z"])
        if beta.tobytes() != c["beta"].tobytes():
            mismatch += 1
        c["log"] = log
        c["index"] = index
        shapes[(c["ln_phi"].shape, c["passes"] >= 500)] += 1
        if c["passes"] >= 500:
            capped.append(c)
    print(f"replica mismatches: {mismatch} of {len(calls)}")
    print("shape,capped -> count:", dict(shapes))
    exits = collections.Counter(c["log"]["exit"] for c in calls)
    print("exits (all):", dict(exits))
    agg = collections.Counter()
    ranks = collections.Counter()
    holds = 0
    repeats = 0
    cycles = collections.Counter()
    distinct = []
    units = []
    zero_slots = collections.Counter()
    lastkinds = collections.Counter()
    halvings = collections.Counter()
    for c in capped:
        lg = c["log"]
        agg.update(lg["kinds"])
        ranks.update(lg["ranks"])
        halvings.update(lg["halvings"])
        holds += lg["holds"]
        if lg["first_repeat"] is not None:
            repeats += 1
            cycles[lg["cycle"]] += 1
        distinct.append(lg["distinct"])
        u = kkt_float(c["ln_phi"], c["z"], c["beta"])
        units.append(u[0])
        zero_slots[int(np.sum(c["beta"] == 0.0))] += 1
        lastkinds[lg.get("last_kind")] += 1
    print(
        f"capped: {len(capped)}; pass kinds {dict(agg)}; (|on|, rank) {dict(ranks)}; holds {holds}"
    )
    print(
        f"capped with a repeated beta: {repeats}; cycle lengths {dict(sorted(cycles.items())[:10])}"
    )
    print(
        f"distinct iterates: min {min(distinct)} median {int(np.median(distinct))} max {max(distinct)}"
    )
    print(
        f"last kind {dict(lastkinds)}; zero slots at end {dict(zero_slots)}; halvings {dict(sorted(halvings.items()))}"
    )
    units = np.array(units)
    print(
        f"binary64 v/((pi+S) eps r) at the capped end: min {units.min():.3g} median {np.median(units):.3g} "
        f"max {units.max():.3g}; <=2: {(units <= 2).sum()}, <=3: {(units <= 3).sum()}"
    )
    fast = [c for c in calls if c["passes"] < 500]
    fu = np.array([kkt_float(c["ln_phi"], c["z"], c["beta"])[0] for c in fast])
    print(f"fast calls ({len(fast)}): binary64 units max {fu.max():.3g}, <=2: {(fu <= 2).sum()}")
    # 40-digit on a spread sample of capped calls
    picks = [capped[int(k)] for k in np.linspace(0, len(capped) - 1, min(sample, len(capped)))]
    w40 = []
    for c in picks:
        worst, gs = kkt40(c["ln_phi"], c["z"], c["beta"])
        w40.append(worst)
    w40 = np.array(w40)
    print(
        f"40-digit KKT on {len(picks)} capped calls (units (pi+S) eps r): min {w40.min():.3g} "
        f"median {np.median(w40):.3g} max {w40.max():.3g}; <=3: {(w40 <= 3).sum()}"
    )
    # table rows
    print("ROWS index shape beta passes kinds holds ranks repeat units64 units40")
    for c, w in zip(picks[:24], w40[:24], strict=False):
        lg = c["log"]
        print(
            f"ROW {c['index']} {c['ln_phi'].shape} {np.array2string(c['beta'], precision=6)} "
            f"{dict(lg['kinds'])} h={lg['holds']} {dict(lg['ranks'])} rep={lg['first_repeat']}/{lg['cycle']} "
            f"u64={kkt_float(c['ln_phi'], c['z'], c['beta'])[0]:.3g} u40={w:.3g}"
        )
    pickle.dump({"capped_idx": [c["index"] for c in capped]}, open(sys.argv[1] + ".capped", "wb"))


if __name__ == "__main__":
    main()
