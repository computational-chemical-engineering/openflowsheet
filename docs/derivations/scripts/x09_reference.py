"""X09 reference values: pure-NH3 and ammonia-loop states under Peng-Robinson at 50 digits.

Registration: `docs/derivations/X09-registration.md`. Output: `benchmarks/x09/reference.json`.

    python docs/derivations/scripts/x09_reference.py           # write
    python docs/derivations/scripts/x09_reference.py --check   # regenerate in memory, compare bytes

Independent of OpenFlowsheet: nothing under `src/` is imported. Peng-Robinson is written here from
Peng and Robinson (1976) with the constants the registration fixes (Omega_a = 0.45724, Omega_b =
0.07780 as rounded there; kappa of 1976; k_ij = 0; c_p^ig/R = sum_k b_k (T/1000 K)^k), solved
with mpmath at 50 digits. The records are read from `benchmarks/m01/components.yaml` (data, not
code). CoolProp 8.0.0's HEOS::Ammonia (Gao, Wu, Bell and Lemmon 2020) is the accurate fluid the
(b) comparisons use. Every claim the registration makes about these numbers is asserted below
(`claim`), and the script refuses to emit when one stops holding.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import CoolProp
import mpmath as mp
import yaml
from CoolProp.CoolProp import PropsSI

mp.mp.dps = 50
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "benchmarks" / "x09" / "reference.json"
RECORDS = ROOT / "benchmarks" / "m01" / "components.yaml"

R = mp.mpf("8.31446261815324")
OMEGA_A, OMEGA_B = mp.mpf("0.45724"), mp.mpf("0.07780")
K0, K1, K2 = mp.mpf("0.37464"), mp.mpf("1.54226"), mp.mpf("0.26992")
SQ2 = mp.sqrt(2)
ATM = mp.mpf(101325)
COMPONENTS = ("H2", "N2", "NH3", "Ar", "CH4")
I_NH3 = 2
#: The registered constants of the NH3 record (claim C10: the file still says this).
NH3_RECORD = {
    "critical_temperature": 405.56,
    "critical_pressure": 11363400.0,
    "acentric_factor": 0.256,
    "ideal_gas_cp_b0": 4.30177808,
    "ideal_gas_cp_b1": -4.7712733,
    "ideal_gas_cp_b2": 21.9341619,
    "ideal_gas_cp_b3": -22.9856489,
    "ideal_gas_cp_b4": 8.28992268,
}
FAILED: list[str] = []


def claim(ok: bool, text: str) -> None:
    if not ok:
        FAILED.append(text)


def s50(x) -> str:
    return mp.nstr(mp.mpf(x), 50, min_fixed=-1, max_fixed=-1)


def records() -> dict[str, dict[str, mp.mpf]]:
    data = yaml.safe_load(RECORDS.read_text(encoding="utf-8"))
    out: dict[str, dict[str, mp.mpf]] = {}
    for comp in data["components"]:
        par = comp["parameters"]
        out[comp["id"]] = {k: mp.mpf(repr(float(v["value"]))) for k, v in par.items()}
    claim(tuple(out) == COMPONENTS, f"C10 record order {tuple(out)}")
    for key, value in NH3_RECORD.items():
        claim(float(out["NH3"][key]) == value, f"C10 NH3 record {key} moved")
    return out


REC = records()


class Comp:
    def __init__(self, cid: str) -> None:
        r = REC[cid]
        self.id, self.tc, self.pc, self.w = (
            cid,
            r["critical_temperature"],
            r["critical_pressure"],
            r["acentric_factor"],
        )
        self.kappa = K0 + K1 * self.w - K2 * self.w**2
        self.ac = OMEGA_A * R**2 * self.tc**2 / self.pc
        self.b = OMEGA_B * R * self.tc / self.pc
        self.cp = [r.get(f"ideal_gas_cp_b{k}", mp.mpf(0)) for k in range(5)]

    def a(self, t):
        sa = 1 + self.kappa * (1 - mp.sqrt(t / self.tc))
        return self.ac * sa**2, -self.ac * self.kappa * sa / mp.sqrt(t * self.tc)

    def h_ig(self, t):  # relative to 0 K of the polynomial; only differences are used
        tau = t / 1000
        return 1000 * R * sum(self.cp[k] * tau ** (k + 1) / (k + 1) for k in range(5))

    def s_ig(self, t, p):  # relative; only differences are used
        tau = t / 1000
        return R * (
            self.cp[0] * mp.log(tau) + sum(self.cp[k] * tau**k / k for k in range(1, 5))
        ) - R * mp.log(p / ATM)


CS = [Comp(c) for c in COMPONENTS]
NH3 = CS[I_NH3]


def mix(t, p, x):
    ai = [c.a(t) for c in CS]
    a = sum(x[i] * x[j] * mp.sqrt(ai[i][0] * ai[j][0]) for i in range(5) for j in range(5))
    da = sum(
        x[i]
        * x[j]
        * (ai[i][1] * ai[j][0] + ai[i][0] * ai[j][1])
        / (2 * mp.sqrt(ai[i][0] * ai[j][0]))
        for i in range(5)
        for j in range(5)
    )
    b = sum(x[i] * CS[i].b for i in range(5))
    sa = [sum(x[j] * mp.sqrt(ai[i][0] * ai[j][0]) for j in range(5)) for i in range(5)]
    return a, da, b, sa


def roots(big_a, big_b):
    """Real roots Z > B of the PR cubic, ascending."""
    co = [1, -(1 - big_b), big_a - 3 * big_b**2 - 2 * big_b, -(big_a * big_b - big_b**2 - big_b**3)]
    zs = mp.polyroots(co, maxsteps=200, extraprec=200)
    real = sorted(mp.re(z) for z in zs if abs(mp.im(z)) < mp.mpf(10) ** -35)
    return [z for z in real if z > big_b]


def lnterm(z, big_b):
    return mp.log((z + (1 + SQ2) * big_b) / (z + (1 - SQ2) * big_b))


def phase(t, p, x, which):
    """Properties of composition x on root `which` ('L' smallest, 'V' largest, 'G' least Gibbs)."""
    a, da, b, sa = mix(t, p, x)
    big_a, big_b = a * p / (R * t) ** 2, b * p / (R * t)
    zs = roots(big_a, big_b)

    def g_dep(z):
        return z - 1 - mp.log(z - big_b) - big_a / (2 * SQ2 * big_b) * lnterm(z, big_b)

    z = {"L": zs[0], "V": zs[-1], "G": min(zs, key=g_dep)}[which]
    lt = lnterm(z, big_b)
    lnphi = [
        CS[i].b / b * (z - 1)
        - mp.log(z - big_b)
        - big_a / (2 * SQ2 * big_b) * (2 * sa[i] / a - CS[i].b / b) * lt
        for i in range(5)
    ]
    h_dep = R * t * (z - 1) + (t * da - a) / (2 * SQ2 * b) * lt
    s_dep = R * mp.log(z - big_b) + da / (2 * SQ2 * b) * lt
    xs = [xi for xi in x]
    h = sum(xs[i] * CS[i].h_ig(t) for i in range(5)) + h_dep
    s = (
        sum(xs[i] * CS[i].s_ig(t, p) for i in range(5))
        - R * sum(xi * mp.log(xi) for xi in xs if xi > 0)
        + s_dep
    )
    return {
        "Z": z,
        "nroots": len(zs),
        "lnphi": lnphi,
        "h": h,
        "s": s,
        "v": z * R * t / p,
        "a": a,
        "b": b,
        "g_dep": g_dep(z),
    }


PURE = [mp.mpf(0)] * 5
PURE[I_NH3] = mp.mpf(1)


def pure(t, p, which):
    return phase(t, p, PURE, which)


def f_sat(t, p):
    lq, vp = pure(t, p, "L"), pure(t, p, "V")
    return lq["lnphi"][I_NH3] - vp["lnphi"][I_NH3], lq, vp


def t_sat(p):
    """Newton on ln phi_L - ln phi_V = 0 in T at fixed P; d/dT = (h_V - h_L)/(R T^2)."""
    t = NH3.tc / (1 - mp.log(p / NH3.pc) / (mp.mpf("5.373") * (1 + NH3.w)))
    for _ in range(100):
        f, lq, vp = f_sat(t, p)
        step = f / ((vp["h"] - lq["h"]) / (R * t * t))
        t -= step
        if abs(step) < mp.mpf(10) ** -45 * t:
            break
    f, lq, vp = f_sat(t, p)
    claim(abs(f) < mp.mpf(10) ** -44 and lq["nroots"] == 3, f"C1 T_sat({p}) not converged")
    return t, lq, vp


def p_sat(t):
    """Newton on ln phi_L - ln phi_V = 0 in ln P at fixed T; d/dlnP = Z_L - Z_V."""
    p = NH3.pc * mp.exp(mp.mpf("5.373") * (1 + NH3.w) * (1 - NH3.tc / t))
    for _ in range(100):
        f, lq, vp = f_sat(t, p)
        step = f / (lq["Z"] - vp["Z"])
        p *= mp.exp(-step)
        if abs(step) < mp.mpf(10) ** -45:
            break
    f, lq, vp = f_sat(t, p)
    claim(abs(f) < mp.mpf(10) ** -44, f"C1 P_sat({t}) not converged")
    return p, lq, vp


def maxwell(t, p, lq, vp) -> mp.mpf:
    """Relative defect of the equal-area rule: int_{vL}^{vV} P dv - P (vV - vL), from the
    closed-form integral of PR's P(v) (a formula independent of ln phi's)."""
    a, b = lq["a"], lq["b"]
    vl, vv = lq["v"], vp["v"]

    def prim(v):
        return R * t * mp.log(v - b) - a / (2 * SQ2 * b) * mp.log(
            (v + b - SQ2 * b) / (v + b + SQ2 * b)
        )

    area = prim(vv) - prim(vl)
    return abs(area - p * (vv - vl)) / (p * (vv - vl))


def clapeyron(t) -> mp.mpf:
    """Relative defect of dP_sat/dT = (h_V - h_L) / (T (v_V - v_L)); dP/dT by a central difference
    of step 1e-15 T (truncation ~ 1e-30 relative), h from h_dep (independent of the ln phi rows)."""
    hstep = t * mp.mpf(10) ** -15
    dp = (p_sat(t + hstep)[0] - p_sat(t - hstep)[0]) / (2 * hstep)
    p, lq, vp = p_sat(t)
    rhs = (vp["h"] - lq["h"]) / (t * (vp["v"] - lq["v"]))
    return abs(dp / rhs - 1)


def eos_critical():
    """T_c,EOS = T_c ((1+k)/(r+k))^2 with r = sqrt(a(Tc_EOS)/a_c) solved at the rounded Omegas:
    the pure cubic has a triple root where A = A_c, B = B_c of the exact-Omega PR family."""

    # PR's exact critical constants: the cubic is (Z - Z_c)^3 at A = Omega_a, B = Omega_b, so
    # Z_c = (1 - B)/3, A = 3 Z_c^2 + 3 B^2 + 2 B, and Z_c^3 = A B - B^2 - B^3 fixes B.
    def zc_of(bb):
        return (1 - bb) / 3

    def a_of(bb):
        return 3 * zc_of(bb) ** 2 + 3 * bb**2 + 2 * bb

    omega_b_exact = mp.findroot(
        lambda bb: zc_of(bb) ** 3 - (a_of(bb) * bb - bb**2 - bb**3), mp.mpf("0.0778")
    )
    omega_a_exact = a_of(omega_b_exact)
    eta = (-1 + mp.cbrt(6 * SQ2 + 8) - mp.cbrt(6 * SQ2 - 8)) / 3  # b/v_c, closed form
    claim(
        abs(omega_b_exact - eta / (3 + eta)) < mp.mpf(10) ** -45,
        "C11 Omega_b exact = eta/(3 + eta)",
    )
    # With the rounded Omegas, the EOS critical point is where the reduced cubic is triple:
    # B = Omega_b_exact * P/(R T), A = Omega_a_exact * P/(R T)^2 with a(T) b fixed by the records.
    t = mp.findroot(
        lambda tt: NH3.a(tt)[0] / (R * tt * NH3.b) - omega_a_exact / omega_b_exact, NH3.tc
    )
    p = omega_b_exact * R * t / NH3.b
    return t, p, omega_a_exact, omega_b_exact, zc_of(omega_b_exact)


def tp_state(t, p, x=PURE):
    st = phase(t, p, x, "G")
    return st


def solve_t(target, p, key, lo, hi, which):
    """Single-phase T with pure-NH3 `key` (h or s) = target on root `which`, in [lo, hi]."""
    return mp.findroot(lambda tt: pure(tt, p, which)[key] - target, (lo, hi), solver="anderson")


def pure_spec(target, p, key):
    """The saturation route of registration section 4.2: T_sat(P) first, then the lever rule, or a
    single-phase solve outside the dome. Returns (T, beta, region)."""
    ts, lq, vp = t_sat(p)
    if target < lq[key]:
        t = solve_t(target, p, key, ts - 60, ts - mp.mpf("0.001"), "L")
        return t, mp.mpf(0), "LIQUID", ts
    if target > vp[key]:
        t = solve_t(target, p, key, ts + mp.mpf("0.001"), ts + 250, "V")
        return t, mp.mpf(1), "VAPOR", ts
    return ts, (target - lq[key]) / (vp[key] - lq[key]), "TWO_PHASE", ts


def float_floor_sat(t, p) -> float:
    """Measured evaluation floor: ln phi_L - ln phi_V in binary64 at the 50-digit T_sat, divided by
    its T-derivative and T (relative). Binary64 PR written with math, same closed forms."""
    tc, pc, w = float(NH3.tc), float(NH3.pc), float(NH3.w)
    kap = 0.37464 + 1.54226 * w - 0.26992 * w * w
    ac, b = 0.45724 * 8.31446261815324**2 * tc**2 / pc, 0.07780 * 8.31446261815324 * tc / pc
    tf, pf, r = float(t), float(p), 8.31446261815324
    a = ac * (1 + kap * (1 - math.sqrt(tf / tc))) ** 2
    big_a, big_b = a * pf / (r * tf) ** 2, b * pf / (r * tf)
    zs = [float(z) for z in roots(mp.mpf(big_a), mp.mpf(big_b))]

    def ln_phi(z):
        return (
            z
            - 1
            - math.log(z - big_b)
            - big_a
            / (2 * math.sqrt(2) * big_b)
            * math.log((z + (1 + math.sqrt(2)) * big_b) / (z + (1 - math.sqrt(2)) * big_b))
        )

    f = ln_phi(zs[0]) - ln_phi(zs[-1])
    _, lq, vp = f_sat(t, p)
    df = float((vp["h"] - lq["h"]) / (R * t * t))
    return abs(f / df) / float(t)


def heos(out, a, va, b, vb):
    return mp.mpf(PropsSI(out, a, float(va), b, float(vb), "HEOS::Ammonia"))


def main() -> dict:
    ref: dict = {
        "schema": "x09-reference-v1",
        "generator": "docs/derivations/scripts/x09_reference.py",
        "registration": "docs/derivations/X09-registration.md",
        "dps": 50,
        "oracles": {
            "mpmath": mp.__version__,
            "CoolProp": CoolProp.__version__,
            "CoolProp_backend": "HEOS::Ammonia (Gao-JPCRD-2020)",
        },
        "constants": {
            "R": s50(R),
            "Omega_a": "0.45724",
            "Omega_b": "0.07780",
            "kappa": ["0.37464", "1.54226", "0.26992"],
            "kij": "0",
            "records": "benchmarks/m01/components.yaml",
        },
    }
    tce, pce, oa, ob, zce = eos_critical()
    vce = zce / ob * NH3.b
    ref["eos_critical_NH3"] = {
        "T_K": s50(tce),
        "P_Pa": s50(pce),
        "v_m3_mol": s50(vce),
        "Omega_a_exact": s50(oa),
        "Omega_b_exact": s50(ob),
    }
    claim(
        abs(tce - NH3.tc) < 1 and tce != NH3.tc,
        "C11 T_c,EOS within 1 K of the record and not equal",
    )

    # -- saturation (SAT) -----------------------------------------------------------------------
    sat = {}
    floors = {}
    for key, p in (("SAT-P1", ATM), ("SAT-P2", mp.mpf(10) ** 6), ("SAT-P3", 5 * mp.mpf(10) ** 6)):
        t, lq, vp = t_sat(p)
        sat[key] = {
            "P_Pa": s50(p),
            "T_K": s50(t),
            "dh_vap_J_mol": s50(vp["h"] - lq["h"]),
            "v_L_m3_mol": s50(lq["v"]),
            "v_V_m3_mol": s50(vp["v"]),
            "Z_L": s50(lq["Z"]),
            "Z_V": s50(vp["Z"]),
        }
        claim(maxwell(t, p, lq, vp) < mp.mpf(10) ** -40, f"C2 Maxwell at {key}")
        floors[key] = float_floor_sat(t, p)
    for key, t in (("SAT-T1", mp.mpf("253.15")), ("SAT-T2", mp.mpf(300)), ("SAT-T3", mp.mpf(380))):
        p, lq, vp = p_sat(t)
        sat[key] = {
            "T_K": s50(t),
            "P_Pa": s50(p),
            "dh_vap_J_mol": s50(vp["h"] - lq["h"]),
            "v_L_m3_mol": s50(lq["v"]),
            "v_V_m3_mol": s50(vp["v"]),
        }
        claim(maxwell(t, p, lq, vp) < mp.mpf(10) ** -40, f"C2 Maxwell at {key}")
        claim(clapeyron(t) < mp.mpf(10) ** -25, f"C3 Clapeyron at {key}")
    ref["saturation"] = sat
    ref["floors_rel_T"] = {k: float(f"{v:.3g}") for k, v in floors.items()}
    claim(max(floors.values()) < 1e-12, f"C8 floor {max(floors.values())}")

    # -- TP, pure ------------------------------------------------------------------------------
    t2 = mp.mpf(sat["SAT-P2"]["T_K"])
    delta = mp.mpf("0.05")
    tp_def = {
        "TP1": (mp.mpf("253.15"), 10 ** mp.mpf(7), "LIQUID"),
        "TP2": (mp.mpf(300), 5 * mp.mpf(10) ** 5, "VAPOR"),
        "TP3": (t2 - delta, mp.mpf(10) ** 6, "LIQUID"),
        "TP4": (t2 + delta, mp.mpf(10) ** 6, "VAPOR"),
        "TP5": (mp.mpf(450), 2 * mp.mpf(10) ** 7, "SUPERCRITICAL"),
    }
    tp = {}
    for key, (t, p, label) in tp_def.items():
        st = tp_state(t, p)
        if label == "SUPERCRITICAL":
            claim(st["nroots"] == 1 and t > tce, f"C5 {key} one root above T_c,EOS")
            gap = None
        elif st["nroots"] == 1:
            claim(
                (st["v"] < vce) == (label == "LIQUID"),
                f"C4 {key} single root on the {label} side of v_c,EOS",
            )
            gap = None
        else:
            lq, vp = pure(t, p, "L"), pure(t, p, "V")
            gap = lq["g_dep"] - vp["g_dep"]  # G_L - G_V over RT, pure: = ln phi_L - ln phi_V
            claim(
                (gap < 0) == (label == "LIQUID") and abs(gap) > mp.mpf("1e-4"),
                f"C4 {key} phase margin",
            )
        tp[key] = {
            "T_K": s50(t),
            "P_Pa": s50(p),
            "phase": label,
            "Z": s50(st["Z"]),
            "v_m3_mol": s50(st["v"]),
            "lnphi_NH3": s50(st["lnphi"][I_NH3]),
            "nroots": st["nroots"],
            "dG_LV_over_RT": None if gap is None else s50(gap),
        }
    ref["tp"] = tp

    # -- PH and PS, pure (the saturation route) ------------------------------------------------
    spec = {}
    cases = {
        "PH1": ("h", (mp.mpf("253.15"), 10 ** mp.mpf(7), "L"), ATM, "TWO_PHASE"),
        "PH2": ("h", (mp.mpf("253.15"), 10 ** mp.mpf(7), "L"), mp.mpf(10) ** 6, "LIQUID"),
        "PH3": ("h", (mp.mpf(400), 5 * mp.mpf(10) ** 6, "V"), mp.mpf(10) ** 6, "VAPOR"),
        "PS1": ("s", (mp.mpf("245.15"), ATM, "V"), mp.mpf("1.5e6"), "VAPOR"),
        "PS2": ("s", (mp.mpf(300), 2 * mp.mpf(10) ** 6, "L"), ATM, "TWO_PHASE"),
    }
    for key, (prop, (t1, p1, root), p2, region) in cases.items():
        inlet = pure(t1, p1, root)
        t, beta, got, ts = pure_spec(inlet[prop], p2, prop)
        claim(got == region, f"C6 {key} region {got}")
        claim(
            region != "TWO_PHASE" or mp.mpf("0.01") < beta < mp.mpf("0.99"), f"C6 {key} beta {beta}"
        )
        claim(region == "TWO_PHASE" or abs(t - ts) > mp.mpf("0.5"), f"C6 {key} margin to T_sat")
        spec[key] = {
            "spec": prop.upper(),
            "inlet": {
                "T_K": s50(t1),
                "P_Pa": s50(p1),
                "phase": {"L": "LIQUID", "V": "VAPOR"}[root],
            },
            "P_out_Pa": s50(p2),
            "T_K": s50(t),
            "beta": s50(beta),
            "region": region,
            "T_sat_out_K": s50(ts),
            "dT_K": s50(t - t1),
        }
    claim(
        mp.mpf(spec["PH2"]["dT_K"]) > mp.mpf("0.5"),
        "C12 PH2's liquid let-down heats by more than 0.5 K",
    )
    ref["spec"] = spec

    # sensitivity (smallest error worth catching, measured): omega of NH3 + 1e-4 moves T_sat(1 atm)
    w0 = NH3.w
    NH3.w = w0 + mp.mpf("1e-4")
    NH3.kappa = K0 + K1 * NH3.w - K2 * NH3.w**2
    t_moved = t_sat(ATM)[0]
    NH3.w = w0
    NH3.kappa = K0 + K1 * w0 - K2 * w0**2
    dt_omega = abs(t_moved - mp.mpf(sat["SAT-P1"]["T_K"]))
    ref["sensitivity"] = {"dT_sat_1atm_per_omega_1e-4_K": float(f"{float(dt_omega):.4g}")}
    claim(
        dt_omega > 1000 * mp.mpf("1e-8") * 240,
        "C13 an omega error of 1e-4 is >1000x the T tolerance",
    )

    # -- the loop's separator on cubic.pr-v1 (mixture, dissolved gas) ---------------------------
    z = [mp.mpf(v) for v in ("0.6375", "0.2125", "0.10", "0.02", "0.03")]
    t, p = mp.mpf("253.15"), 10 ** mp.mpf(7)
    k = [
        CS[i].pc / p * mp.exp(mp.mpf("5.373") * (1 + CS[i].w) * (1 - CS[i].tc / t))
        for i in range(5)
    ]

    def rr(kk):
        """Rachford-Rice: bisection between the asymptotes, then Newton (monotone decreasing)."""

        def f(bb):
            return sum(z[i] * (kk[i] - 1) / (1 + bb * (kk[i] - 1)) for i in range(5))

        lo, hi = 1 / (1 - max(kk)), 1 / (1 - min(kk))
        for _ in range(400):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if f(mid) > 0 else (lo, mid)
        bb = (lo + hi) / 2
        for _ in range(4):
            bb += f(bb) / sum(
                z[i] * (kk[i] - 1) ** 2 / (1 + bb * (kk[i] - 1)) ** 2 for i in range(5)
            )
        return bb

    for _ in range(400):
        beta = rr(k)
        x = [z[i] / (1 + beta * (k[i] - 1)) for i in range(5)]
        y = [k[i] * x[i] for i in range(5)]
        sx, sy = sum(x), sum(y)
        x, y = [v / sx for v in x], [v / sy for v in y]
        lq, vp = phase(t, p, x, "G"), phase(t, p, y, "G")
        knew = [mp.exp(lq["lnphi"][i] - vp["lnphi"][i]) for i in range(5)]
        change = max(abs(knew[i] / k[i] - 1) for i in range(5))
        k = knew
        if change < mp.mpf(10) ** -46:
            break
    beta = rr(k)
    x = [z[i] / (1 + beta * (k[i] - 1)) for i in range(5)]
    y = [k[i] * x[i] for i in range(5)]
    lq, vp = phase(t, p, x, "G"), phase(t, p, y, "G")
    res = max(abs(mp.log(x[i]) + lq["lnphi"][i] - mp.log(y[i]) - vp["lnphi"][i]) for i in range(5))
    claim(
        res < mp.mpf(10) ** -40 and abs(sum(x) - 1) < mp.mpf(10) ** -45,
        f"C7 separator residual {res}",
    )
    claim(
        max(abs(x[i] - y[i]) for i in range(5)) > mp.mpf("0.1") and 0 < beta < 1,
        "C7 separator non-trivial",
    )
    claim(all(xi > mp.mpf(10) ** -6 for xi in x), "C7 every component dissolves (x_i > 1e-6)")
    ref["separator"] = {
        "T_K": s50(t),
        "P_Pa": s50(p),
        "z": [s50(v) for v in z],
        "beta_V": s50(beta),
        "x": [s50(v) for v in x],
        "y": [s50(v) for v in y],
        "Z_L": s50(lq["Z"]),
        "Z_V": s50(vp["Z"]),
        "nroots_L": lq["nroots"],
        "nroots_V": vp["nroots"],
    }
    # R-143's split for contrast (pure-NH3 liquid, light gases vapour-only):
    # y_NH3* solves ln y + ln phi_V = ln phi_L(pure)
    lpure = pure(t, p, "L")["lnphi"][I_NH3]
    light = [z[i] for i in range(5) if i != I_NH3]

    def g(yn):
        yy = [
            light[0] * (1 - yn) / sum(light),
            light[1] * (1 - yn) / sum(light),
            yn,
            light[2] * (1 - yn) / sum(light),
            light[3] * (1 - yn) / sum(light),
        ]
        return mp.log(yn) + phase(t, p, yy, "V")["lnphi"][I_NH3] - lpure

    ystar = mp.findroot(g, (mp.mpf("0.001"), mp.mpf("0.2")), solver="anderson")
    ref["separator"]["prc1_y_NH3_star"] = s50(ystar)
    claim(
        abs(ystar - y[I_NH3]) > mp.mpf("1e-4"),
        "C7 cubic.pr-v1's dissolved gas moves y_NH3 off R-143's y*",
    )

    # -- (b): the accurate fluid (CoolProp HEOS) ------------------------------------------------
    b = {}
    for key in ("SAT-P1", "SAT-P2", "SAT-P3"):
        th = heos("T", "P", sat[key]["P_Pa"], "Q", 0)
        b[key] = {"T_HEOS_K": float(th), "dT_PR_minus_HEOS_K": float(mp.mpf(sat[key]["T_K"]) - th)}
    for key in ("SAT-T1", "SAT-T2", "SAT-T3"):
        ph = heos("P", "T", sat[key]["T_K"], "Q", 0)
        hv, hl = (
            heos("Hmolar", "T", sat[key]["T_K"], "Q", 1),
            heos("Hmolar", "T", sat[key]["T_K"], "Q", 0),
        )
        b[key] = {
            "P_HEOS_Pa": float(ph),
            "rel_P_PR_vs_HEOS": float(mp.mpf(sat[key]["P_Pa"]) / ph - 1),
            "rel_dhvap_PR_vs_HEOS": float(mp.mpf(sat[key]["dh_vap_J_mol"]) / (hv - hl) - 1),
        }
    vl = 1 / heos("Dmolar", "T", "253.15", "P", "1e7")
    b["TP1"] = {
        "v_HEOS_m3_mol": float(vl),
        "rel_v_PR_vs_HEOS": float(mp.mpf(tp["TP1"]["v_m3_mol"]) / vl - 1),
    }
    ref["heos_comparison"] = b
    worst_p = max(abs(b[k]["rel_P_PR_vs_HEOS"]) for k in ("SAT-T1", "SAT-T2", "SAT-T3"))
    worst_t = max(abs(b[k]["dT_PR_minus_HEOS_K"]) for k in ("SAT-P1", "SAT-P2", "SAT-P3"))
    claim(
        worst_p + 0.005 <= 0.02, f"C9 PR P_sat within W22's 2 % with 0.5 % margin (worst {worst_p})"
    )
    claim(worst_t + 0.25 <= 1.0, f"C9 PR T_sat within 1 K with 0.25 K margin (worst {worst_t})")

    worst_h = max(abs(b[k]["rel_dhvap_PR_vs_HEOS"]) for k in ("SAT-T1", "SAT-T2", "SAT-T3"))
    claim(worst_h + 0.0125 <= 0.05, f"C9 PR dh_vap within 5 % with 1.25 % margin (worst {worst_h})")
    claim(
        b["TP1"]["rel_v_PR_vs_HEOS"] > 0.05,
        "C15 finding F4's premise: PR's liquid volume at TP1 is > 5 % high",
    )

    # -- the reactor box (section 6): boxes and registered points, no reactor numbers ------------
    hard = {"T": (573.15, 773.15), "P": (5.0e6, 1.5e7), "r": (1.0, 4.0), "i": (0.0, 0.2)}
    v5 = {"T": (653.15, 693.15), "P": (9.0e6, 1.1e7), "r": (2.5, 3.5), "i": (0.035, 0.2)}
    flow = (0.003573480649651052, 0.014293922598604208)
    cands = {"W1": dict(v5, T=(573.15, 773.15)), "W2": dict(v5, T=(643.15, 733.15))}
    boxes = {}
    for name, box in cands.items():
        claim(
            all(hard[k][0] <= box[k][0] < box[k][1] <= hard[k][1] for k in box),
            f"C16 {name} inside the hard domain",
        )
        claim(
            all(box[k][0] <= v5[k][0] and v5[k][1] <= box[k][1] for k in box),
            f"C16 {name} contains V5",
        )
        centre = {k: (box[k][0] + box[k][1]) / 2 for k in box}
        centre["i"] = 0.1
        fmid = (flow[0] + flow[1]) / 2
        pts = []
        for tt in box["T"]:
            for pp in box["P"]:
                for rr_ in box["r"]:
                    for ii in box["i"]:
                        pts.append(
                            {
                                "T_K": tt,
                                "P_Pa": pp,
                                "H2_N2": rr_,
                                "y_inert": ii,
                                "tube_flow_mol_s": fmid,
                                "kind": "corner",
                            }
                        )
        c = {"T_K": centre["T"], "P_Pa": centre["P"], "H2_N2": centre["r"], "y_inert": 0.1}
        pts.append(dict(c, tube_flow_mol_s=fmid, kind="centre"))
        pts += [dict(c, tube_flow_mol_s=f, kind="flow_edge") for f in flow]
        pts += [dict(c, T_K=tt, tube_flow_mol_s=fmid, kind="T_face") for tt in box["T"]]
        keys = {tuple(sorted(q.items())) for q in pts}
        claim(len(keys) == len(pts) == 21, f"C16 {name}: 21 distinct points")
        outside = [
            {"T_K": box["T"][0] - 1.0, "violates": "T_K"},
            {"T_K": box["T"][1] + 1.0, "violates": "T_K"},
        ]
        boxes[name] = {
            "bounds": {k: list(v) for k, v in box.items()},
            "points": pts,
            "outside_T_probes": outside,
        }
    ref["reactor_box"] = {
        "hard_domain": {k: list(v) for k, v in hard.items()},
        "v3_V5": {k: list(v) for k, v in v5.items()},
        "tube_flow_mol_s": list(flow),
        "candidates": boxes,
        "order": ["W1", "W2"],
    }

    # -- distinctness ---------------------------------------------------------------------------
    temps = [mp.mpf(v["T_K"]) for v in sat.values()] + [mp.mpf(v["T_K"]) for v in spec.values()]
    temps = sorted(set(temps))
    gaps = [temps[i + 1] - temps[i] for i in range(len(temps) - 1)]
    claim(
        min(gaps) > mp.mpf("1e-3"),
        f"C14 registered T values distinct by > 1e-3 K (min {min(gaps)})",
    )
    ref["claims"] = "C1-C14 asserted; see the generator"
    return ref


def emit(ref: dict) -> str:
    return json.dumps(ref, indent=1, sort_keys=True, ensure_ascii=True) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    text = emit(main())
    if FAILED:
        print("REFUSED: " + "; ".join(f for f in FAILED if f), file=sys.stderr)
        sys.exit(2)
    if args.check:
        same = OUT.exists() and OUT.read_text(encoding="utf-8") == text
        print(
            "x09_reference --check: "
            + ("PASS" if same else "FAIL (differs from the committed file)")
        )
        sys.exit(0 if same else 1)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
