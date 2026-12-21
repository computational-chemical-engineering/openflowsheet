"""PrISMa 0.7 reference values (docs/derivations/PrISMa-registration.md, sections 3 to 6).

    python docs/derivations/scripts/prisma_reference.py           # write benchmarks/prisma/reference.json
    python docs/derivations/scripts/prisma_reference.py --check   # regenerate in memory, compare bytes

Needs mpmath 1.3.0 (references at 50 digits) and scipy 1.15.3 (only the binary64 replica that
measures the floors). Nothing here imports openflowsheet: the expectations are independent of the
implementation they judge.

Independence. The phase model the implementation writes goes from amounts to fugacities (the
inverse IAST direction, registration 2.2). The references are built the other way where possible:
a binary state's loadings come from the forward IAST (fugacities -> loadings) at 50 digits, its
expected ln f at the rounded binary64 state from the inverse at 50 digits, and the two must agree
(claim C2). Derivatives and partial molar enthalpies come from mpmath numerical differentiation of
the 50-digit model, never from the analytic formulas of registration 2.4, which the binary64 replica
uses and which are thereby checked (claim C7). Flash references solve the forward isotherm plus
the balances at 50 digits. Every claim is asserted; the script refuses to write when one fails.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import mpmath as mp
from scipy.optimize import fsolve

mp.mp.dps = 50
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "benchmarks" / "prisma" / "reference.json"

R = mp.mpf("8.31446261815324")
T0 = mp.mpf("298.15")
P0 = mp.mpf(100000)
P_FEED = mp.mpf(101325)
T_LOW = mp.mpf("310.15")
T_HIGH = mp.mpf("393.15")

# Parameter sets (registration 3.1): per adsorbate (q_sat mol/kg, b_ref 1/Pa, Q J/mol); T_ref K.
SETS = {
    "A8": {"T_ref": "298.15", "ads": {"CO2": ("5", "1e-5", "0")}},
    "EQ": {"T_ref": "298.15", "ads": {"CO2": ("5", "1e-5", "30000"), "N2": ("5", "2e-7", "15000")}},
    "NE": {"T_ref": "298.15", "ads": {"CO2": ("4", "2e-5", "35000"), "N2": ("6", "3e-7", "16000")}},
}
# Sorbent S1 (registration 3.2): formula-unit molar mass, per-kg heat capacity, crystal density.
SORB = {"M": "0.125", "cp_mass": "900", "rho": "1500", "h_T0": "0", "s_T0": "0"}
# Synthetic ideal gas (registration 3.3): constant c_p, h = s = 0 at T0; molar masses.
GAS = {"CO2": {"cp": "37.1", "M": "0.0440095"}, "N2": {"cp": "29.1", "M": "0.0280134"}}

TOL = {
    "ln_f_abs": 1e-11,
    "deriv_row_rel": 1e-9,
    "h_rel": 1e-11,
    "flash_amount_rel": 1e-9,
    "flash_T_abs": 1e-6,
    "flash_duty_rel": 1e-9,
    "invariance_rel": 1e-9,
    "q8a7_rel": 1e-12,
}


def P(s, sorb=None):
    """Parameters of set s as mpf, with the sorbent (default S1)."""
    sb = SORB if sorb is None else sorb
    ads = {k: tuple(mp.mpf(x) for x in v) for k, v in SETS[s]["ads"].items()}
    return {
        "T_ref": mp.mpf(SETS[s]["T_ref"]),
        "ads": ads,
        "M": mp.mpf(sb["M"]),
        "cp": mp.mpf(sb["cp_mass"]),
        "vhat": mp.mpf(sb["M"]) / mp.mpf(sb["rho"]),
    }


def b_of(par, i, T):
    qs, b, Q = par["ads"][i]
    return b * mp.exp(Q / R * (1 / T - 1 / par["T_ref"]))


def bisect(F, lo, hi):
    """Root of a decreasing F on (lo, hi] at the working precision (F(lo+) > 0, F(hi) <= 0)."""
    for _ in range(4000):
        mid = (lo + hi) / 2
        if hi - lo <= 4 * mp.eps * max(1, abs(mid)):
            break
        if F(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def psi_inverse(par, q):
    """IAST reduced spreading pressure from loadings (Sum q_i/q_i^0(psi) = 1); None outside."""
    if sum(q[i] / par["ads"][i][0] for i in q) >= 1:
        return None
    F = lambda x: sum(q[i] / (par["ads"][i][0] * -mp.expm1(-x / par["ads"][i][0])) for i in q) - 1
    hi = mp.mpf(1)
    while F(hi) > 0:
        hi *= 2
    return bisect(F, mp.mpf(0), hi)


def lnf_model(par, T, Pr, n):
    """The inverse model (registration 2.2): ln f per adsorbate and for the sorbent 'S'."""
    m = n["S"] * par["M"]
    q = {i: n[i] / m for i in par["ads"] if n.get(i, 0) > 0}
    psi = psi_inverse(par, q)
    if psi is None:
        return None
    Na = sum(n[i] for i in q)
    out = {
        i: mp.log(n[i] / Na) + mp.log(mp.expm1(psi / par["ads"][i][0])) - mp.log(b_of(par, i, T))
        for i in q
    }
    out["S"] = par["vhat"] * (Pr - P0) / (R * T) - par["M"] * psi
    out["psi"] = psi
    return out


def forward(par, T, f):
    """Forward IAST: loadings (mol/kg) from fugacities (Pa)."""
    F = lambda x: sum(f[i] * b_of(par, i, T) / mp.expm1(x / par["ads"][i][0]) for i in f) - 1
    hi = mp.mpf(1)
    while F(hi) > 0:
        hi *= 2
    psi = bisect(F, mp.mpf(0), hi)
    x = {i: f[i] * b_of(par, i, T) / mp.expm1(psi / par["ads"][i][0]) for i in f}
    q0 = {i: -par["ads"][i][0] * mp.expm1(-psi / par["ads"][i][0]) for i in f}
    qt = 1 / sum(x[i] / q0[i] for i in f)
    return {i: x[i] * qt for i in f}, psi


def ext_langmuir(par, T, f):
    den = 1 + sum(b_of(par, i, T) * f[i] for i in f)
    return {i: par["ads"][i][0] * b_of(par, i, T) * f[i] / den for i in f}


def h0(par, k, T, Pr):
    """Reference-state partial molar enthalpy before the ln f term (registration 2.4)."""
    if k == "S":
        return par["M"] * par["cp"] * (T - T0) + mp.mpf(SORB["h_T0"])
    return mp.mpf(GAS[k]["cp"]) * (T - T0)


def s0(par, k, T):
    if k == "S":
        return par["M"] * par["cp"] * mp.log(T / T0) + mp.mpf(SORB["s_T0"])
    return mp.mpf(GAS[k]["cp"]) * mp.log(T / T0)


def mp_props(par, T, Pr, n):
    """ln f, its derivatives (mp.diff), partial molar h and s from the Gibbs-Helmholtz relation."""
    keys = [k for k in n]
    base = lnf_model(par, T, Pr, n)
    comps = [k for k in keys if k in base]
    d_n = {}
    for j in comps:

        def g(x, j=j):
            nn = dict(n)
            nn[j] = x
            return lnf_model(par, T, Pr, nn)

        d_n[j] = {k: mp.diff(lambda x, k=k: g(x)[k], n[j]) for k in comps}
    d_t = {k: mp.diff(lambda x, k=k: lnf_model(par, x, Pr, n)[k], T) for k in comps}
    d_p = {k: mp.diff(lambda x, k=k: lnf_model(par, T, x, n)[k], Pr) for k in comps}
    hbar = {k: h0(par, k, T, Pr) - R * T**2 * d_t[k] for k in comps}
    sbar = {
        k: s0(par, k, T) - R * (base[k] - (mp.log(P0) if k != "S" else 0)) - R * T * d_t[k]
        for k in comps
    }
    return base, comps, d_n, d_t, d_p, hbar, sbar


def H_only(par, T, Pr, n, comps):
    """H of the slot from the Gibbs-Helmholtz relation (mp.diff of ln f in T only)."""
    return sum(
        n[k]
        * (h0(par, k, T, Pr) - R * T**2 * mp.diff(lambda x, k=k: lnf_model(par, x, Pr, n)[k], T))
        for k in comps
    )


# ---------------------------------------------------------------- binary64 replica (floors only)
def f64_model(par, T, Pr, n):
    """Analytic formulas of registration 2.2 and 2.4 in binary64."""
    T, Pr = float(T), float(Pr)
    M, vh = float(par["M"]), float(par["vhat"])
    ads = [i for i in par["ads"] if float(n.get(i, 0)) > 0]
    qs = {i: float(par["ads"][i][0]) for i in ads}
    bT = {
        i: float(par["ads"][i][1])
        * math.exp(float(par["ads"][i][2]) / float(R) * (1 / T - 1 / float(par["T_ref"])))
        for i in ads
    }
    nn = {k: float(v) for k, v in n.items()}
    m = nn["S"] * M
    q = {i: nn[i] / m for i in ads}
    Fn = lambda x: sum(q[i] / (-qs[i] * math.expm1(-x / qs[i])) for i in ads) - 1
    lo, hi = 0.0, 1.0
    while Fn(hi) > 0:
        hi *= 2
    for _ in range(2000):
        mid = 0.5 * (lo + hi)
        if mid in (lo, hi):
            break
        lo, hi = (mid, hi) if Fn(mid) > 0 else (lo, mid)
    psi = 0.5 * (lo + hi)
    q0 = {i: -qs[i] * math.expm1(-psi / qs[i]) for i in ads}
    Na = sum(nn[i] for i in ads)
    D = sum(q[i] * math.exp(-psi / qs[i]) / q0[i] ** 2 for i in ads)
    lnf = {
        i: math.log(nn[i] / Na) + math.log(math.expm1(psi / qs[i])) - math.log(bT[i]) for i in ads
    }
    lnf["S"] = vh * (Pr - float(P0)) / (float(R) * T) - M * psi
    comps = ads + ["S"]
    dpsi = {j: 1 / (q0[j] * m * D) for j in ads}
    dpsi["S"] = -1 / (nn["S"] * D)
    dn = {j: {} for j in comps}
    for j in comps:
        for i in ads:
            dn[j][i] = (
                (1 / nn[i] if i == j else 0.0) - (1 / Na if j != "S" else 0.0) + dpsi[j] / q0[i]
            )
        dn[j]["S"] = -M * dpsi[j]
    rt2 = float(R) * T * T
    dt = {i: float(par["ads"][i][2]) / rt2 for i in ads}
    dt["S"] = -vh * (Pr - float(P0)) / rt2
    dp = {i: 0.0 for i in ads}
    dp["S"] = vh / (float(R) * T)
    hb = {i: float(GAS[i]["cp"]) * (T - float(T0)) - float(par["ads"][i][2]) for i in ads}
    hb["S"] = M * float(par["cp"]) * (T - float(T0)) + vh * (Pr - float(P0))
    return lnf, dn, dt, dp, hb, psi


# ---------------------------------------------------------------- phase-model states
def zf(x):
    return float(x)


def rel(a, b):
    return abs(a - b) / abs(b) if b != 0 else abs(a)


CLAIMS: dict[str, str] = {}


def claim(cid, ok, measured):
    if not ok:
        raise SystemExit(f"claim {cid} fails: {measured}")
    CLAIMS[cid] = measured


def state_from_fugacities(s, T, f, ns=16):
    par = P(s)
    q, _ = forward(par, T, {k: mp.mpf(v) for k, v in f.items()})
    m = ns * par["M"]
    return {k: float(q[k] * m) for k in q} | {"S": float(ns)}


STATES = [
    # id, set, T, P, n (mol; S = sorbent formula units), why
    (
        "M1",
        "A8",
        "298.15",
        100000,
        {"CO2": 5.0, "S": 16.0},
        "Q8.A7 face, theta = 1/2: f = 1e5 Pa exactly",
    ),
    ("M2", "A8", "298.15", 100000, {"CO2": 1e-5, "S": 16.0}, "Henry regime, theta = 1e-6"),
    ("M3", "A8", "298.15", 100000, {"CO2": 9.99, "S": 16.0}, "near saturation, theta = 0.999"),
    (
        "M4",
        "EQ",
        "310.15",
        101325,
        {"CO2": 2.0, "N2": 0.5, "S": 16.0},
        "equal q_sat: IAST = extended Langmuir",
    ),
    ("M5", "EQ", "393.15", 101325, {"CO2": 0.2, "N2": 0.05, "S": 16.0}, "equal q_sat at T_HIGH"),
    ("M6", "NE", "310.15", 101325, None, "unequal q_sat, cement dry feed fugacities at T_LOW"),
    ("M7", "NE", "393.15", 101325, None, "unequal q_sat at T_HIGH, CO2-rich"),
    ("M8", "NE", "298.15", 101325, None, "unequal q_sat near saturation (Sum theta = 0.98)"),
]
FUG = {
    "M6": {"CO2": "20042.085", "N2": "81282.915"},
    "M7": {"CO2": "100000", "N2": "1000"},
    "M8": {"CO2": "3e6", "N2": "3e6"},
}
DOMAIN = [
    ("X1", "NE", {"CO2": 4.0, "N2": 6.0, "S": 16.0}, "Sum q/q_sat = 1 exactly: no root"),
    ("X2", "NE", {"CO2": 4.8, "N2": 7.2, "S": 16.0}, "Sum q/q_sat = 1.2: no root"),
]


def build_states():
    out, floors = [], {"ln_f": 0.0, "deriv": 0.0, "h": 0.0}
    for sid, s, Ts, Pr, n, why in STATES:
        T, Pm = mp.mpf(Ts), mp.mpf(Pr)
        if n is None:
            n = state_from_fugacities(s, T, FUG[sid])
        par = P(s)
        nmp = {k: mp.mpf(v) for k, v in n.items()}
        base, comps, d_n, d_t, d_p, hbar, sbar = mp_props(par, T, Pm, nmp)
        if sid in FUG:  # C2: forward and inverse agree at the rounded state
            fwd = {k: mp.log(mp.mpf(v)) for k, v in FUG[sid].items()}
            worst = max(abs(base[k] - fwd[k]) for k in fwd)
            claim(
                f"C2.{sid}",
                worst < 1e-11,
                f"max |ln f(inverse at rounded state) - ln f(chosen)| = {mp.nstr(worst, 3)}",
            )
        if s == "EQ":  # C1: IAST equals extended Langmuir at equal q_sat
            f = {k: mp.exp(base[k]) for k in comps if k != "S"}
            el = ext_langmuir(par, T, f)
            worst = max(abs(el[k] * 16 * par["M"] / nmp[k] - 1) for k in el)
            claim(f"C1.{sid}", worst < mp.mpf("1e-35"), f"max rel |q_EL - q| = {mp.nstr(worst, 3)}")
        # C3: isosteric heat equals Q_i at every loading (SSL with constant q_sat)
        for i in comps:
            if i != "S":
                qst = R * T**2 * d_t[i]
                claim(
                    f"C3.{sid}.{i}",
                    abs(qst - par["ads"][i][2]) < mp.mpf("1e-20"),
                    f"|R T^2 dlnf/dT - Q| = {mp.nstr(abs(qst - par['ads'][i][2]), 3)}",
                )
        # C4: Gibbs-Duhem per column and symmetry
        gd = max(abs(sum(nmp[k] * d_n[j][k] for k in comps)) for j in comps)
        sym = max(abs(d_n[j][k] - d_n[k][j]) for j in comps for k in comps)
        claim(
            f"C4.{sid}",
            gd < mp.mpf("1e-18") and sym < mp.mpf("1e-18"),
            f"Gibbs-Duhem {mp.nstr(gd, 3)}, symmetry {mp.nstr(sym, 3)}",
        )
        # N2 (negative control): a sorbent ln f without psi breaks Gibbs-Duhem visibly
        gd_bad = max(abs(sum(nmp[k] * d_n[j][k] for k in comps if k != "S")) for j in comps)
        claim(
            f"N2.{sid}",
            gd_bad > mp.mpf("1e-7") * max(1, max(abs(v) for v in d_n[comps[0]].values())),
            f"Gibbs-Duhem without the sorbent column {mp.nstr(gd_bad, 3)}",
        )
        # C7: binary64 replica of the analytic formulas against the mp references (the floor)
        lnf64, dn64, dt64, dp64, hb64, _ = f64_model(par, T, Pm, n)
        e_lnf = max(abs(lnf64[k] - zf(base[k])) for k in comps)
        e_d = 0.0
        for j in comps:
            row = max(abs(zf(d_n[j][k])) for k in comps)
            e_d = max(e_d, max(abs(dn64[j][k] - zf(d_n[j][k])) for k in comps) / row)
        e_d = max(e_d, max(abs(dt64[k] - zf(d_t[k])) * zf(T) for k in comps))
        e_h = max(abs(hb64[k] - zf(hbar[k])) / (abs(zf(hbar[k])) + zf(R * T)) for k in comps)
        floors["ln_f"] = max(floors["ln_f"], e_lnf)
        floors["deriv"] = max(floors["deriv"], e_d)
        floors["h"] = max(floors["h"], e_h)
        Hs = sum(nmp[k] * hbar[k] for k in comps)
        Ss = sum(nmp[k] * sbar[k] for k in comps)
        # C11: the slot's heat capacity at fixed n has no adsorption term (Q_i constant)
        cp_closed = nmp["S"] * par["M"] * par["cp"] + sum(
            nmp[k] * mp.mpf(GAS[k]["cp"]) for k in comps if k != "S"
        )
        dl = mp.mpf("1e-12")
        cp_fd = (H_only(par, T + dl, Pm, nmp, comps) - H_only(par, T - dl, Pm, nmp, comps)) / (
            2 * dl
        )
        claim(
            f"C11.{sid}",
            abs(cp_fd / cp_closed - 1) < mp.mpf("1e-18"),
            f"dH/dT|n vs closed form {mp.nstr(abs(cp_fd / cp_closed - 1), 3)}",
        )
        out.append(
            {
                "id": sid,
                "set": s,
                "T": zf(T),
                "P": zf(Pm),
                "n": n,
                "why": why,
                "ln_f": {k: zf(base[k]) for k in comps},
                "psi": zf(base["psi"]),
                "d_ln_f_d_n": {j: {k: zf(d_n[j][k]) for k in comps} for j in comps},
                "d_ln_f_d_T": {k: zf(d_t[k]) for k in comps},
                "d_ln_f_d_P": {k: zf(d_p[k]) for k in comps},
                "h_bar": {k: zf(hbar[k]) for k in comps},
                "s_bar": {k: zf(sbar[k]) for k in comps},
                "H": zf(Hs),
                "S": zf(Ss),
                "Cp": zf(cp_closed),
                "V": zf(nmp["S"] * par["vhat"]),
                "loading": {k: zf(nmp[k] / (nmp["S"] * par["M"])) for k in comps if k != "S"},
            }
        )
    for sid, s, n, why in DOMAIN:
        par = P(s)
        none = lnf_model(par, mp.mpf("298.15"), P0, {k: mp.mpf(v) for k, v in n.items()}) is None
        claim(f"C8.{sid}", none, "no spreading-pressure root")
        out.append(
            {"id": sid, "set": s, "T": 298.15, "P": 100000.0, "n": n, "why": why, "present": False}
        )
    return out, floors


# ---------------------------------------------------------------- flash cases
FEED = {"CO2": mp.mpf("1.978"), "N2": mp.mpf("8.022")}
NS = mp.mpf(16)


def flash_tp(par, T, Pr, z, ns, rule="iast"):
    m = ns * par["M"]

    def res(gc, gn):
        G = gc + gn
        f = {"CO2": gc / G * Pr, "N2": gn / G * Pr}
        q = forward(par, T, f)[0] if rule == "iast" else ext_langmuir(par, T, f)
        return [z["CO2"] - gc - m * q["CO2"], z["N2"] - gn - m * q["N2"]]

    g = mp.findroot(lambda a, b: res(a, b), (z["CO2"] / 2, z["N2"] * 0.99), solver="mdnewton")
    gc, gn = g[0], g[1]
    return {"gas": {"CO2": gc, "N2": gn}, "ads": {"CO2": z["CO2"] - gc, "N2": z["N2"] - gn}}


def H_total(par, T, Pr, gas, ads, ns):
    n = {"CO2": ads["CO2"], "N2": ads["N2"], "S": ns}
    _, comps, _, _, _, hbar, _ = mp_props(par, T, Pr, n)
    Hads = sum(n[k] * hbar[k] for k in comps)
    return Hads + sum(gas[k] * h0(par, k, T, Pr) for k in gas)


def build_flash():
    out, floors = [], {"amount": 0.0, "T": 0.0}
    for cid, s, T in (("F1", "EQ", T_LOW), ("F2", "NE", T_LOW)):
        par = P(s)
        r = flash_tp(par, T, P_FEED, FEED, NS)
        if s == "EQ":
            r2 = flash_tp(par, T, P_FEED, FEED, NS, rule="el")
            claim(
                "C1.F1",
                max(abs(r2["ads"][k] / r["ads"][k] - 1) for k in FEED) < mp.mpf("1e-35"),
                "IAST = EL",
            )
        else:
            r2 = flash_tp(par, T, P_FEED, FEED, NS, rule="el")
            d = max(abs(r2["ads"][k] / r["ads"][k] - 1) for k in FEED)
            claim(
                "N1.F2",
                d > mp.mpf("1e-3"),
                f"EL with unequal q_sat moves an adsorbed amount by {mp.nstr(d, 3)} rel",
            )
        par_bad = P(s)
        par_bad["ads"] = {k: (v[0], v[1], -v[2]) for k, v in par["ads"].items()}
        rb = flash_tp(par_bad, T, P_FEED, FEED, NS)
        d = abs(rb["ads"]["CO2"] / r["ads"]["CO2"] - 1)
        claim(
            f"N4.{cid}",
            d > mp.mpf("0.1"),
            f"van 't Hoff sign flipped moves CO2 adsorbed by {mp.nstr(d, 3)} rel",
        )
        # binary64 replica floor
        m = float(NS * par["M"])
        par64 = {i: tuple(float(x) for x in par["ads"][i]) for i in par["ads"]}

        def q64(T_, f):
            bT = {
                i: par64[i][1] * math.exp(par64[i][2] / float(R) * (1 / T_ - 1 / 298.15)) for i in f
            }
            Fn = lambda x: sum(f[i] * bT[i] / math.expm1(x / par64[i][0]) for i in f) - 1
            lo, hi = 0.0, 1.0
            while Fn(hi) > 0:
                hi *= 2
            for _ in range(2000):
                mid = 0.5 * (lo + hi)
                if mid in (lo, hi):
                    break
                lo, hi = (mid, hi) if Fn(mid) > 0 else (lo, mid)
            x = {i: f[i] * bT[i] / math.expm1(lo / par64[i][0]) for i in f}
            q0 = {i: -par64[i][0] * math.expm1(-lo / par64[i][0]) for i in f}
            qt = 1 / sum(x[i] / q0[i] for i in f)
            return {i: x[i] * qt for i in f}

        def r64(g):
            G = g[0] + g[1]
            q = q64(float(T), {"CO2": g[0] / G * 101325.0, "N2": g[1] / G * 101325.0})
            return [(1.978 - g[0] - m * q["CO2"]) / 1.978, (8.022 - g[1] - m * q["N2"]) / 8.022]

        g64 = fsolve(r64, [float(r["gas"]["CO2"]) * 1.01, float(r["gas"]["N2"])], xtol=1e-13)
        floors["amount"] = max(
            floors["amount"],
            rel(float(g64[0]), zf(r["gas"]["CO2"])),
            rel(1.978 - float(g64[0]), zf(r["ads"]["CO2"])),
        )
        H = H_total(par, T, P_FEED, r["gas"], r["ads"], NS)
        out.append(
            {
                "id": cid,
                "spec": "TP",
                "set": s,
                "T": zf(T),
                "P": zf(P_FEED),
                "feed": {"CO2": 1.978, "N2": 8.022, "S": 16.0},
                "gas": {k: zf(v) for k, v in r["gas"].items()},
                "adsorbed": {k: zf(v) for k, v in r["ads"].items()},
                "y_CO2": zf(r["gas"]["CO2"] / (r["gas"]["CO2"] + r["gas"]["N2"])),
                "loading": {k: zf(v / (NS * par["M"])) for k, v in r["ads"].items()},
                "H": zf(H),
            }
        )
        if cid == "F2":
            F2, parNE = r, par
    # F3: the same 2 kg as 1.6 mol of a 1.25 kg/mol formula unit (c_p per kg unchanged)
    sorb10 = dict(SORB, M="1.25")
    par10 = P("NE", sorb10)
    r10 = flash_tp(par10, T_LOW, P_FEED, FEED, mp.mpf("1.6"))
    d = max(abs(r10["ads"][k] / F2["ads"][k] - 1) for k in FEED)
    claim("C6.F3", d < mp.mpf("1e-30"), f"M_s invariance {mp.nstr(d, 3)}")
    H10 = H_total(par10, T_LOW, P_FEED, r10["gas"], r10["ads"], mp.mpf("1.6"))
    H2 = H_total(parNE, T_LOW, P_FEED, F2["gas"], F2["ads"], NS)
    claim("C6.F3.H", abs(H10 / H2 - 1) < mp.mpf("1e-30"), "enthalpy invariant under M_s")
    rbad = flash_tp(P("NE", dict(SORB, M="1")), T_LOW, P_FEED, FEED, mp.mpf("1.6"))
    d = abs(rbad["ads"]["CO2"] / F2["ads"]["CO2"] - 1)
    claim(
        "N5.F3",
        d > mp.mpf("0.1"),
        f"loading per formula unit instead of per kg moves CO2 adsorbed by {mp.nstr(d, 3)}",
    )
    out.append(
        {
            "id": "F3",
            "spec": "TP",
            "set": "NE",
            "sorbent_M": 1.25,
            "T": zf(T_LOW),
            "P": zf(P_FEED),
            "feed": {"CO2": 1.978, "N2": 8.022, "S": 1.6},
            "equals": "F2",
            "gas": {k: zf(v) for k, v in r10["gas"].items()},
            "adsorbed": {k: zf(v) for k, v in r10["ads"].items()},
            "H": zf(H10),
        }
    )
    # F4: PH, adiabatic adsorption of the unmixed feed at T_LOW
    Hspec = sum(FEED[k] * h0(parNE, k, T_LOW, P_FEED) for k in FEED) + NS * (
        parNE["M"] * parNE["cp"] * (T_LOW - T0) + parNE["vhat"] * (P_FEED - P0)
    )

    def ph(T):
        r = flash_tp(parNE, T, P_FEED, FEED, NS)
        return H_total(parNE, T, P_FEED, r["gas"], r["ads"], NS) - Hspec

    T4 = mp.findroot(ph, (T_LOW + 5, T_LOW + 15), solver="secant", tol=mp.mpf("1e-40"))
    r4 = flash_tp(parNE, T4, P_FEED, FEED, NS)
    claim(
        "C10.F4",
        T4 > T_LOW,
        f"adiabatic adsorption heats: T_out - T_feed = {mp.nstr(T4 - T_LOW, 8)} K",
    )
    out.append(
        {
            "id": "F4",
            "spec": "PH",
            "set": "NE",
            "P": zf(P_FEED),
            "H_spec": zf(Hspec),
            "feed": {"CO2": 1.978, "N2": 8.022, "S": 16.0},
            "feed_note": "unmixed gas and clean sorbent at 310.15 K",
            "T": zf(T4),
            "gas": {k: zf(v) for k, v in r4["gas"].items()},
            "adsorbed": {k: zf(v) for k, v in r4["ads"].items()},
        }
    )
    # F5: heating duty of the F2 inventory from T_LOW to T_HIGH (closed, everything leaves together)
    r5 = flash_tp(parNE, T_HIGH, P_FEED, FEED, NS)
    H5 = H_total(parNE, T_HIGH, P_FEED, r5["gas"], r5["ads"], NS)
    duty = H5 - H2
    sens = sum(
        FEED[k] * (h0(parNE, k, T_HIGH, P_FEED) - h0(parNE, k, T_LOW, P_FEED)) for k in FEED
    ) + NS * parNE["M"] * parNE["cp"] * (T_HIGH - T_LOW)
    desorb = sum(parNE["ads"][k][2] * (F2["ads"][k] - r5["ads"][k]) for k in FEED)
    claim(
        "C5.F5",
        abs((duty - sens - desorb) / duty) < mp.mpf("1e-25"),
        "duty = sensible + Sum Q_i (desorbed)",
    )
    claim(
        "N3.F5",
        desorb / duty > mp.mpf("0.1"),
        f"the isosteric term is {mp.nstr(desorb / duty, 4)} of the duty",
    )
    claim("C10.F5", r5["ads"]["CO2"] < F2["ads"]["CO2"], "heating desorbs CO2")
    out.append(
        {
            "id": "F5",
            "spec": "TP pair (heater)",
            "set": "NE",
            "P": zf(P_FEED),
            "T_in": zf(T_LOW),
            "T_out": zf(T_HIGH),
            "feed": {"CO2": 1.978, "N2": 8.022, "S": 16.0},
            "duty": zf(duty),
            "sensible": zf(sens),
            "desorption": zf(desorb),
            "gas_out": {k: zf(v) for k, v in r5["gas"].items()},
            "adsorbed_out": {k: zf(v) for k, v in r5["ads"].items()},
        }
    )
    # F6: Q8.A7 with the production model (set A8, pure CO2, 10 mol, 2 kg)
    par = P("A8")
    for Pr, qref in ((mp.mpf(100000), mp.mpf("2.5")), (mp.mpf(10000), mp.mpf(5) / 11)):
        q = forward(par, T0, {"CO2": Pr})[0]["CO2"]
        claim(f"C9.{int(Pr)}", abs(q / qref - 1) < mp.mpf("1e-40"), f"Q8.A7 q = {mp.nstr(q, 20)}")
        out.append(
            {
                "id": f"F6.{int(Pr)}",
                "spec": "TP",
                "set": "A8",
                "T": 298.15,
                "P": zf(Pr),
                "feed": {"CO2": 10.0, "S": 16.0},
                "loading": {"CO2": zf(q)},
                "adsorbed": {"CO2": zf(2 * q)},
                "gas": {"CO2": zf(10 - 2 * q)},
            }
        )
    return out, floors


# ---------------------------------------------------------------- PrISMa (reported, 0.8)
PRISMA = {
    "status": "reported, not gated in 0.7; the extract is not committed (download refused in the specifier "
    "session); work order WO4 commits it with the archives' SHA-256",
    "source": {
        "doi": "10.5281/zenodo.11244258",
        "concept_doi": "10.5281/zenodo.8042598",
        "licence": "CC-BY-4.0",
        "published": "2024-05-22",
        "title": "A Holistic Platform for Accelerating Sorbent-Based Carbon Capture",
        "md5_from_zenodo_metadata": {
            "KPIs_Simulated.zip": "d0c80bbc828ad1064e895f008f8704fa",
            "Material_Properties.zip": "2fe178fd3c1a0d3bdb921d2f247dfb4a",
        },
        "attribution": "Charalambous et al., Nature 632 (2024) 89-94, doi:10.1038/s41586-024-07683-8; "
        "data doi:10.5281/zenodo.11244258 (CC-BY-4.0)",
    },
    "cement_uk_tsa_dry_digest": {
        "units_inferred": "purity, recovery %; working_capacity mol/kg; spec_heat_tot GJ/t CO2",
        "Zeolite_13X": {
            "purity": 98.05,
            "recovery": 99.93,
            "working_capacity": 1.87,
            "spec_heat_tot": 1.63,
        },
        "MgMOF74": {
            "purity": 96.92,
            "recovery": 99.92,
            "working_capacity": 3.02,
            "spec_heat_tot": 1.31,
        },
        "provenance": "docs/briefs/PrISMa-scoping.md section 5 (inspected 2026-10-27, no file hash recorded)",
    },
    "conditions": {
        "T_LOW_K": 310.15,
        "T_HIGH_K": 393.15,
        "P_Pa": 101325.0,
        "y_dry": {"CO2": 0.1978, "N2": 0.8022},
    },
}


def pow10_ceiling(x):
    return 0.0 if x == 0 else 10.0 ** math.ceil(math.log10(x))


def build():
    CLAIMS.clear()
    states, f1 = build_states()
    flash, f2 = build_flash()
    floors = {
        "ln_f_abs": pow10_ceiling(f1["ln_f"]),
        "deriv_row_rel": pow10_ceiling(f1["deriv"]),
        "h_rel": pow10_ceiling(f1["h"]),
        "flash_amount_rel": pow10_ceiling(f2["amount"]),
    }
    for k, v in floors.items():
        claim(f"C7.{k}", v <= TOL[k] / 10, f"binary64 replica floor <= {v:g}, tolerance {TOL[k]:g}")
    return {
        "generator": "docs/derivations/scripts/prisma_reference.py",
        "registration": "docs/derivations/PrISMa-registration.md",
        "precision": "mpmath 1.3.0, 50 digits; floats are the binary64 rounding of the 50-digit values",
        "constants": {"R": 8.31446261815324, "T0": 298.15, "P0": 100000.0},
        "parameter_sets": SETS,
        "sorbent": SORB,
        "gas": GAS,
        "tolerances": TOL,
        "floors_bound": floors,
        "phase_model_states": states,
        "flash_cases": flash,
        "claims": dict(sorted(CLAIMS.items())),
        "prisma_0_8": PRISMA,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    text = json.dumps(build(), indent=1, sort_keys=True) + "\n"
    if a.check:
        if not OUT.exists() or OUT.read_text() != text:
            print("FAIL: benchmarks/prisma/reference.json differs from the generator")
            return 1
        print(f"PASS: reference.json reproduced; {len(CLAIMS)} claims hold")
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text)
    print(f"wrote {OUT.relative_to(ROOT)}; {len(CLAIMS)} claims hold")
    return 0


if __name__ == "__main__":
    sys.exit(main())
