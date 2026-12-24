"""X13: the registered cases added after the second derivation check (X13-spec.md section 6.5), and
the ignition control of section 3.3. `x13_reference.py` calls `build(lib)`, where `lib` carries its
`claim`, `s`, `kkt` and `floor`, and writes the result as `phase_changes`, `joint` and `ignition`."""

from __future__ import annotations

import math

import mpmath as mp
import x13_kernel as k
from x13_kernel import FL, MP, Balance, Face, equilibrium, reference, tm_min, total

AMW = ("N2", "H2", "NH3", "H2O")
ISO = ("IsoA", "IsoB")
SEVEN = ("CO", "CH4", "Ar", "H2", "CO2", "H2O", "NH3")
KIJ = {("NH3", "H2O"): -0.25, ("H2O", "NH3"): -0.25}

#: id: species, feed mol/s, T K, P Pa, k_ij, phases, why
CASES = {
    "VL4": (AMW, [1.0, 3.0, 0.0, 2.6], 334.0, 21e5, None, 1, "a second slot opens and must leave"),
    "TP3": (
        SEVEN,
        [0.01, 0.04, 0.34, 0.001, 0.06, 0.08, 0.47],
        272.0,
        96e5,
        None,
        3,
        "two slots are stationary and have a witness: three phases",
    ),
    "IS1": (
        ISO,
        [1.0, 0.0],
        350.0,
        6.3e5,
        None,
        1,
        "E = 1 with two local minima of one phase: the witness replaces the slot",
    ),
    "OM1": (AMW, [1.0, 3.0, 0.0, 3.3], 311.0, 244e5, KIJ, None, "a substitution step below 1"),
}


def fixed(lib):
    """The (T, P) cases at 50 digits: conditions, stability, and the algorithm in binary64."""
    out = {}
    for name, (species, feed, t, p, kij, phases, why) in CASES.items():
        f, g, t_, p_ = Face(species, kij=kij), Face(species, False, FL, kij), mp.mpf(t), mp.mpf(p)
        low = equilibrium(g, feed, t, p)
        eq = reference(f, feed, t_, p_, start=low.ln)
        count = phases or len(low.phases)
        lib.claim(f"{name}: {count} phase(s)", len(eq.phases) == count, str(low.phases))
        lib.kkt(f, eq, feed, t_, p_, ("min",) * count)
        mus = [ph.mu for ph in eq.state.phases]
        gap = max(abs(a - b) for q in mus for a, b in zip(q, mus[0], strict=True))
        lib.claim(f"{name}: equal fugacities at 1e-38", gap < mp.mpf(10) ** -38)
        tms = [tm_min(g, [float(x) for x in q], t, p) for q in eq.phases]
        least = min((b[0] for b in tms if b), default=0.0)
        lib.claim(f"{name}: no witness from any slot", least > -1e-9, str(least))
        want = total(eq)
        err = max(abs(mp.mpf(a) / b - 1) for a, b in zip(total(low), want, strict=True) if b)
        lib.claim(f"{name}: binary64 within 1e-10 relative", err < 1e-10, str(err))
        steps = [e for e in low.log if not e[0].startswith(("slot", "stage"))]
        lib.claim(f"{name}: at most 60 steps", len(steps) <= 60, str(len(steps)))
        lib.measured[name] = {"worst": float(err), "steps": len(steps), "log": low.counts}
        if kij is None:
            lib.floor(name, species, feed, t, p, False, want, limit=60)
        out[name] = {
            "why": why,
            "species": list(species),
            "feed": feed,
            "T": t,
            "P": p,
            "face": "cubic.pr-v1 (k_ij = 0)" if kij is None else "cubic.pr-v1, k(NH3, H2O) = -0.25",
            "phases": [[lib.s(x) for x in q] for q in eq.phases],
            "n": [lib.s(x) for x in want],
            "G_over_RT": lib.s(eq.state.G),
        }
        if name == "VL4":
            lib.claim("VL4: a slot is removed on the way", low.counts.get("slot removed", 0) > 0)
            lib.claim("VL4: tm* of its witness is below 1e-3", 0 < tms[0][0] < 1e-3, str(tms[0][0]))
            out[name]["least_tm"] = lib.s(tms[0][0], 6)
        if name == "OM1":
            cut = [e[4] for e in low.log if e[0] == "substitution" and 0 < e[4] < 1]
            lib.claim("OM1: at least one substitution step is halved", len(cut) > 0, str(low.log))
            out[name]["omega"] = [float(x) for x in cut]
        if name == "TP3":
            opened = low.counts.get("slot opened", 0)
            lib.claim("TP3: a slot is opened twice", opened >= 2, str(low.counts))
        if name == "IS1":
            other = [[mp.log(mp.mpf(x)) for x in ("0.112", "0.888")]]
            bad = reference(f, feed, t_, p_, start=other)
            lib.kkt(f, bad, feed, t_, p_)
            w = tm_min(g, [float(x) for x in bad.phases[0]], t, p)
            lib.claim(
                "IS1: the other branch is stationary, has a witness and a larger G",
                w[0] < -1e-3 and bad.state.G > eq.state.G + mp.mpf("1e-3"),
                str(w),
            )
            out[name]["other_minimum"] = {
                "n": [lib.s(x) for x in bad.phases[0]],
                "G_over_RT": lib.s(bad.state.G),
                "tm": lib.s(w[0], 6),
            }
    return out


def solve_joint(f, feed, h, p, start):
    """The (h, P) state at 50 digits, from the binary64 answer (T, phases) of `at_enthalpy`."""
    bal, (t, phases) = Balance(f, feed), start
    slots = [
        ([mp.log(mp.mpf(q[i])) for i in bal.act], "high" if j == 0 else "low")
        for j, q in enumerate(phases)
    ]
    got = k.joint(f, bal, mp.mpf(t), p, h, slots, mp.mpf(t) - 1, mp.mpf(t) + 1)
    return (*got, bal)


def specified(lib):
    """The (h, P) cases: the jump with a reaction, and a pure fluid with a trace of an inert."""
    out, p = {}, 1e6
    # HJ2: the isomer pair, where the two one-phase states have one G
    f, g, feed, p2 = Face(ISO), Face(ISO, False, FL), [1.0, 0.0], 6.3e5

    def ends(t):
        """The one-phase reaction equilibria on both sides at T (liquid-like, vapour-like)."""
        got = []
        for x in ("0.80", "0.89"):
            st = [[mp.log(1 - mp.mpf(x)), mp.log(mp.mpf(x))]]
            got.append(reference(f, feed, t, mp.mpf(p2), start=st).state)
        return got

    def gap(t):
        a, b = ends(t)
        return a.G - b.G

    ts = mp.findroot(gap, (mp.mpf(350), mp.mpf(352)), tol=mp.mpf(10) ** -80, verify=False)
    low, high = ends(ts)
    lib.claim("HJ2: the two one-phase states have one G within 1e-38", abs(gap(ts)) < 1e-38)
    hl, hg = (k.flow_enthalpy(f, z, ts, mp.mpf(p2)) for z in (low, high))
    spec = float(hl + mp.mpf("0.4") * (hg - hl))
    beta = (MP.num(spec) - hl) / (hg - hl)
    row = check(lib, "HJ2", f, g, feed, p2, spec, (250.0, 351.0, 600.0, 950.0))
    t, z, bal = row.pop("state")
    lib.claim("HJ2: T is the T of equal G", abs(t - ts) < 1e-35, str(t - ts))
    lib.claim("HJ2: the lever rule is exact where E = 1", abs(z.phases[0].tot - beta) < 1e-35)
    slope = k.tangent(f, bal, z, t, mp.mpf(p2))([mp.mpf(0)] * 2, mp.mpf(0), mp.mpf(1))[1]
    d = mp.mpf(10) ** -10
    near = []
    for v in (d, -d):
        slots = [(ph.ln, ph.root) for ph in z.phases]
        near.append(k.joint(f, bal, t, p2 * (1 + v), MP.num(spec), slots, t - 1, t + 1)[0])
    slip = (near[0] - near[1]) / (2 * d * p2)
    lib.claim("HJ2: (2.4) equals the shift of T within 1e-15", abs(slope / slip - 1) < 1e-15)
    row["dT_dP_K_per_Pa"] = lib.s(slope, 20)
    row["why"] = "pi = E + 1 with a reaction: two compositions, one G"
    out["HJ2"] = row
    # HJ3, HJ4: ammonia with a trace of argon, vapour amount near 0.25
    for name, trace in (("HJ3", 1e-12), ("HJ4", 1e-6)):
        f, g, feed = Face(("NH3", "Ar")), Face(("NH3", "Ar"), False, FL), [1.0, trace]
        spec = -61986.10673129994
        row = check(lib, name, f, g, feed, p, spec, (250.0, 600.0, 950.0))
        t, z, _ = row.pop("state")
        x, y = (ph.n[1] / ph.tot for ph in reversed(z.phases))
        lib.claim(f"{name}: argon is 39.9 times richer in the vapour", abs(y / x - 119.8) < 1)
        lever = float(z.phases[1].tot * MP.num(trace) / z.phases[1].n[1])
        row["lever_rule_error_of_the_liquid_trace"] = lib.s(lever, 6)
        row["why"] = f"pure ammonia in its jump with argon {trace:g}: H_eq is continuous and steep"
        out[name] = row
    return out


def check(lib, name, f, g, feed, p, spec, begin):
    """Binary64 from every start against the 50-digit state, and the state's conditions."""
    first = k.at_enthalpy(g, feed, spec, p, begin[0])
    t, z, bal = solve_joint(f, feed, MP.num(spec), mp.mpf(p), first[:2])
    mu = [ph.mu for ph in z.phases]
    lam = [mu[0][e] for e in bal.piv]
    flat = [sum(r[i] * v for r, v in zip(bal.rows, lam, strict=True)) for i in range(len(mu[0]))]
    worst = max(abs(a - b) for q in mu for a, b in zip(q, flat, strict=True))
    lib.claim(f"{name}: mu-bar = B' lambda in both slots at 1e-36", worst < mp.mpf(10) ** -36)
    h = sum(f.enthalpy(t, mp.mpf(p), ph.full, ph.root) for ph in z.phases)
    lib.claim(f"{name}: energy closes at 1e-30 W", abs(h - MP.num(spec)) < 1e-30)
    for r, b in zip(bal.rows, bal.rhs, strict=True):
        have = sum(a * sum(ph.n[i] for ph in z.phases) for i, a in enumerate(r))
        lib.claim(f"{name}: a balance row closes at 1e-38 relative", abs(have / b - 1) < 1e-38)
    err, dt, evals = 0, 0, []
    for start in begin:
        got = k.at_enthalpy(g, feed, spec, p, start)
        lib.claim(f"{name}, start {start} K: two slots from the (h, P) system", len(got[1]) == 2)
        dt = max(dt, abs(got[0] - t))
        evals.append(got[2])
        for q, ph in zip(got[1], z.phases, strict=True):
            err = max(err, *(abs(a / b - 1) for a, b in zip(q, ph.full, strict=True)))
    lib.claim(f"{name}: T within 2e-9 K, amounts within 1e-8", dt < 2e-9 and err < 1e-8, str(err))
    lib.measured[name] = {"T": float(dt), "amounts": float(err), "evaluations": evals}
    return {
        "species": list(f.species),
        "feed": feed,
        "P": p,
        "enthalpy_flow_W": spec,
        "T": lib.s(t),
        "vapour_like": [lib.s(x) for x in z.phases[0].full],
        "liquid_like": [lib.s(x) for x in z.phases[1].full],
        "state": (t, z, bal),
    }


# -- the three-grid check on an ignition just beyond the outlet (section 3.3) ------------------------

WGS = ("CO", "H2O", "CO2", "H2")
NU = (-1, -1, 1, 1)
FEED, T_IN, T_REF = (1.0, 3.0, 0.0, 0.0), 500.0, 500.0
FRACTIONS = (0.95, 0.96, 0.97, 0.98, 0.985, 0.99, 0.993, 0.996, 0.998, 0.999, 0.9995)
ORDER_FLOOR = 1e-11  # below this difference of two grids, relative, no order is formed


def verdict(xs):
    """Section 4 V7 on the outlet extents of the grids N, 2N, 4N: (passes, eps, raw order)."""
    a, b, c = xs
    eps, d1, d2 = 4 / 3 * abs(a - c), abs(a - b), abs(b - c)
    order = None if d2 <= ORDER_FLOOR * abs(c) else math.log2(d1 / d2) if d1 else -math.inf
    return eps <= 1e-6 * abs(c) and (order is None or order >= 1), eps, order


class Shift:
    """The reversible shift (3.1), adiabatic ideal gas at 1 bar from 500 K, V = 1 m3, binary64."""

    def __init__(self, ea, nodes=4000):
        self.f, self.ea = Face(WGS, True, FL), ea
        self.h = self.f.enthalpy(T_IN, 1e5, list(FEED))
        lo, hi = 0.0, 1 - 1e-9
        for _ in range(80):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if self.unit(mid) > 0 else (lo, mid)
        self.end = lo
        # V k as a function of the extent: int dx / unit(x), Gauss-Legendre 3 on a graded mesh
        g, w = math.sqrt(0.6), (5 / 9, 8 / 9, 5 / 9)
        self.x, self.v = [0.0], [0.0]
        for i in range(nodes):
            a, b = (self.end * (1 - (1 - j / nodes) ** 2) for j in (i, i + 1))
            if b >= self.end * (1 - 1e-6):
                break
            pts = [(a + b) / 2 + (b - a) / 2 * z for z in (-g, 0, g)]
            self.x.append(b)
            self.v.append(
                self.v[-1]
                + (b - a) / 2 * sum(c / self.unit(z) for c, z in zip(w, pts, strict=True))
            )
        self.ignition = next(v for x, v in zip(self.x, self.v, strict=True) if x > 0.999 * self.end)

    def unit(self, x):
        """The rate at extent x for k(T_ref) = 1 mol/(m3 s)."""
        n = [a + v * x for a, v in zip(FEED, NU, strict=True)]
        t = self.f.solve_t(1e5, n, self.h, T_IN + 250 * x)
        ln_k = -sum(v * g for v, g in zip(NU, self.f.g0(t), strict=True))
        y = [a / 4 for a in n]
        rate = y[0] * y[1] - y[2] * y[3] * math.exp(-ln_k)
        return math.exp(-self.ea / k.R * (1 / t - 1 / T_REF)) * rate

    def exact(self, kv):
        """The extent at the outlet by the quadrature, refined by Newton from the mesh."""
        i = next(j for j, v in enumerate(self.v) if v > kv)
        x = self.x[i - 1]
        a, g, w = x, math.sqrt(0.6), (5 / 9, 8 / 9, 5 / 9)
        for _ in range(50):
            pts = [(a + x) / 2 + (x - a) / 2 * z for z in (-g, 0, g)]
            have = self.v[i - 1] + (x - a) / 2 * sum(
                c / self.unit(z) for c, z in zip(w, pts, strict=True)
            )
            dx = (kv - have) * self.unit(x)
            x += dx
            if abs(dx) < 1e-14:
                break
        return x

    def march(self, kv, elements, a):
        """The least solution of each element (Newton from five starts); None when one has none."""
        x, h = 0.0, kv / elements
        for _ in range(elements):
            found = []
            for u in (
                [x] * 3,
                [x, x, self.end],
                [x, self.end, self.end],
                [x, self.end / 2, self.end],
                [self.end] * 3,
            ):
                got = self.element(x, h, list(u), a)
                if got:
                    found.append(got)
            if not found:
                return None
            x = min(found, key=lambda u: u[2])[2]
        return x

    def element(self, x, h, u, a):
        for _ in range(300):
            if not all(-0.02 < z < 0.999 for z in u):
                return None
            r = [self.unit(z) for z in u]
            dr = [(self.unit(z + 1e-7) - self.unit(z - 1e-7)) / 2e-7 for z in u]
            res = [u[i] - x - h * sum(a[i][j] * r[j] for j in range(3)) for i in range(3)]
            m = [[(i == j) - h * a[i][j] * dr[j] for j in range(3)] for i in range(3)]
            try:
                du = k.linsolve(m, res, FL)
            except ZeroDivisionError:
                return None
            w = min(1.0, 0.1 / max(max(abs(d) for d in du), 1e-300))
            u = [z - w * d for z, d in zip(u, du, strict=True)]
            if max(abs(d) for d in du) < 1e-13:
                return u if min(u) > -1e-12 else None
        return None


def ignition(lib, a):
    """An ignition just beyond the outlet: all three grids ignite in their last element."""
    a = [[float(x) for x in r] for r in a]
    count, silent, left, worst = 0, 0, [], 0.0
    for ea in (1.2e5, 2.5e5, 3e5):
        m = Shift(ea)
        for elements in (1, 2, 4, 8):
            for q in FRACTIONS:
                xs = [m.march(q * m.ignition, elements * j, a) for j in (1, 2, 4)]
                if None in xs:
                    continue
                count += 1
                err = abs(xs[0] - m.exact(q * m.ignition))
                passes, eps, order = verdict(xs)
                if eps <= 1e-6 * abs(xs[2]) and err > 1e-6:
                    silent += 1
                    worst = max(worst, err)
                    if passes:
                        left.append((ea, elements, q, eps, err, order))
    lib.measured["ignition_beyond_the_outlet"] = {
        "cases": count,
        "pass_on_eps_alone_with_error_above_1e-6": silent,
        "their_largest_error": worst,
        "pass_the_registered_check": left,
    }
    lib.claim("PF5 scan: eps alone passes at least 10 false outlets", silent >= 10, str(silent))
    lib.claim("PF5 scan: the check with the raw order passes none", not left, str(left))
    m, kv = Shift(3e5), 0.13375
    xs = [m.march(kv, n, a) for n in (4, 8, 16)]
    exact, fine = m.exact(kv), m.march(kv, 400, a)
    passes, eps, order = verdict(xs)
    lib.claim("PF5: eps alone passes", eps < 1e-7, str(eps))
    lib.claim("PF5: the raw order is below -0.9 and the check fails", order < -0.9 and not passes)
    lib.claim("PF5: quadrature and 400 elements agree within 1e-6", abs(exact - fine) < 1e-6)
    lib.claim("PF5: the error is above 0.79", abs(xs[0] - exact) > 0.79)
    return {
        "why": "eps passes a wrong outlet: every grid ignites in its last element",
        "feed": list(FEED),
        "T_in": T_IN,
        "P": 1e5,
        "face": "ideal",
        "law": [kv, 3e5, T_REF],
        "V_m3": 1.0,
        "extent_exact": f"{exact:.7f}",
        "extent_discrete": {str(n): f"{x:.9f}" for n, x in zip((4, 8, 16), xs, strict=True)},
        "estimate_three_grids": f"{eps:.2e}",
        "raw_order": f"{order:.3f}",
        "check": "fails on the raw order",
    }
