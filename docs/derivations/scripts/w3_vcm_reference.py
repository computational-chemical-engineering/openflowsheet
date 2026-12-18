#!/usr/bin/env python3
"""W3 (W3.1a) reference values for the Seider VCM registration (docs/derivations/W3-seider-vcm-registration.md).

Independent of `openflowsheet` (never imported). Two stages:

1. **Data** (needs CoolProp 8.0.0, the repository's pinned dependency): T_c, P_c from each fluid's reference
   Helmholtz EOS, the acentric factor by its definition (omega = -log10(P_sat(0.7 T_c)/P_c) - 1 on that EOS), and
   c_p^ig/R = sum_k b_k (T/1000 K)^k, k = 0..4, by linear least squares on the EOS's own ideal-gas part at
   T = 240, 250, ..., 800 K. The generator refuses to emit unless the derived values round to the registered
   decimals in `REG` (so the registered inputs are reproducible, not hand-copied).
2. **Reference** (mpmath, 50 digits, from the registered decimals only): Peng-Robinson as `cubic.pr-v1` states it
   (Omega_a = 0.45724, Omega_b = 0.07780, kappa of 1976, vdW one-fluid, k_ij = 0), ideal-gas datum h = s = 0 at
   (298.15 K, 1e5 Pa) per component; the 16 streams of Seider et al. (2017) Table 2.7 under the registration's
   unit specifications; and the double-precision floor of each computed temperature.

Usage: w3_vcm_reference.py            write benchmarks/w3/reference.json
       w3_vcm_reference.py --check    recompute and compare byte for byte (exit 1 on any difference)
"""

# ruff: noqa: N802, N803, N806, N814, N818, E501, B023 - physics notation as in the registration; every
# closure over a loop variable is evaluated inside its loop iteration
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

import mpmath as mp

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "benchmarks" / "w3" / "reference.json"
DIGITS = 50
mp.mp.dps = DIGITS


class Claim(Exception):
    pass


def claim(ok: bool, what: str) -> None:
    if not ok:
        raise Claim(what)


# --------------------------------------------------------------------------------------------------------------
# Registered inputs (registration section 3). Component order is Table 2.7's.
COMP = ["C2H4", "Cl2", "EDC", "VC", "HCl"]
COOLPROP = {
    "C2H4": "Ethylene",
    "Cl2": "Chlorine",
    "EDC": "Dichloroethane",
    "VC": "VinylChloride",
    "HCl": "HydrogenChloride",
}
REG: dict[str, dict[str, str]] = {
    # M (kg/mol, S07 records = CoolProp 8.0.0), Tc (K, 0.001), Pc (Pa, 100), omega (4 decimals), b0..b4 (6 decimals)
    "C2H4": {"M": "0.02805376", "Tc": "282.350", "Pc": "5041700", "w": "0.0866"},
    "Cl2": {"M": "0.070906", "Tc": "416.865", "Pc": "7642400", "w": "0.0700"},
    "EDC": {"M": "0.098959", "Tc": "561.580", "Pc": "5226100", "w": "0.2686"},
    "VC": {"M": "0.06249822", "Tc": "425.000", "Pc": "5600300", "w": "0.1601"},
    "HCl": {"M": "0.0364609", "Tc": "324.680", "Pc": "8313500", "w": "0.1293"},
}
REG_CP = {  # c_p^ig/R = sum_k b_k (T/1000 K)^k; max relative fit residual on 240..800 K in brackets
    "C2H4": ["3.781088", "-7.703250", "63.428583", "-85.130455", "37.758185"],  # [4.27e-3]
    "Cl2": ["2.667442", "8.501385", "-16.892690", "16.150081", "-6.003375"],  # [2.64e-4]
    "EDC": ["13.187508", "-42.705040", "151.872170", "-174.407706", "69.608137"],  # [7.05e-4]
    "VC": ["1.463623", "17.875243", "0.894533", "-19.211839", "11.611304"],  # [1.74e-3]
    "HCl": ["3.435371", "0.759163", "-3.022544", "4.827475", "-2.227201"],  # [6.93e-5]
}
R = mp.mpf("8.31446261815324")
OMA, OMB = mp.mpf("0.45724"), mp.mpf("0.07780")
T0, P0 = mp.mpf("298.15"), mp.mpf("100000")
ATM = mp.mpf(101325)
LBMOL_H = mp.mpf("453.59237") / 3600  # mol/s per lbmol/h, exact
LB_H = mp.mpf("0.45359237") / 3600  # kg/s per lb/h, exact
C2K = mp.mpf("273.15")
FIT_T = [240 + 10 * i for i in range(57)]  # 240..800 K

# Unit specifications (registration section 2), book units; converted exactly below.
F_LBMOL = 1600  # each feed, lbmol/h
SPEC = {
    "P1": "1.5",
    "P2": "1.5",
    "P3": "1.5",
    "P5": "26",
    "P10": "12",
    "P13": "4.8",
    "T1": "25",
    "T2": "25",
    "T3": "90",
    "T6": "242",
    "T7": "500",
    "T8": "170",
    "T9": "6",
    "T16": "90",
    "X_R100": "1",
    "X_F100": "0.6",
    "eta_P100": "1",
}

# Table 2.7 (Seider et al. 2017, p. 43), book units, as printed. "-26.4" printed with a typographic minus.
BOOK = {
    "T_C": [25, 25, 90, 90, 91.3, 242, 500, 170, 6, 6.5, -26.4, 94.6, 57.7, 32.2, 145.6, 90],
    "P_atm": [1.5, 1.5, 1.5, 1.5, 26, 26, 26, 26, 26, 12, 12, 12, 4.8, 4.8, 4.8, 4.8],
    "vf": [1.0, 1.0, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0, 0.0, 0.0, 1.0, 0.0, 0.23, 1.0, 0.0, 0.0],
    "mass_lb_h": [
        44900,
        113400,
        158300,
        263800,
        263800,
        263800,
        263800,
        263800,
        263800,
        263800,
        58300,
        205500,
        205500,
        100000,
        105500,
        105500,
    ],
    "molar_lbmol_h": [
        1600,
        1600,
        1600,
        2667,
        2667,
        2667,
        4267,
        4267,
        4267,
        4267,
        1600,
        2667,
        2667,
        1600,
        1067,
        1067,
    ],
    "comp_lbmol_h": {
        "C2H4": [1600, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        "Cl2": [0, 1600, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        "EDC": [0, 0, 1600, 2667, 2667, 2667, 1067, 1067, 1067, 1067, 0, 1067, 1067, 0, 1067, 1067],
        "VC": [0, 0, 0, 0, 0, 0, 1600, 1600, 1600, 1600, 0, 1600, 1600, 1600, 0, 0],
        "HCl": [0, 0, 0, 0, 0, 0, 1600, 1600, 1600, 1600, 1600, 0, 0, 0, 0, 0],
    },
}
# (b) tolerances (registration section 6), book units.
TOL_B = {"T_K": 3.0, "vf_two_phase": 0.05, "molar_lbmol_h": 0.5, "mass_lb_h": 100.0}


def D(s: Any) -> Any:
    return mp.mpf(str(s))


def s(x: Any) -> str:
    return mp.nstr(x, 17, min_fixed=-30, max_fixed=30) if x != 0 else "0"


# --------------------------------------------------------------------------------------------------------------
# Stage 1: data from CoolProp 8.0.0


def derive_data() -> dict[str, Any]:
    import CoolProp
    import CoolProp.CoolProp as CPL

    claim(CoolProp.__version__ == "8.0.0", f"CoolProp 8.0.0 required, found {CoolProp.__version__}")
    out: dict[str, Any] = {}
    with mp.workdps(40):
        for c in COMP:
            n = COOLPROP[c]
            js = json.loads(CPL.get_fluid_param_string(n, "JSON"))
            js = js[0] if isinstance(js, list) else js
            eos = js["EOS"][0]
            Tr = mp.mpf(repr(eos["STATES"]["reducing"]["T"]))
            Tc = CPL.PropsSI("Tcrit", n)
            Pc = CPL.PropsSI("pcrit", n)
            w = -math.log10(CPL.PropsSI("P", "T", 0.7 * Tc, "Q", 0, n) / Pc) - 1.0
            M = CPL.PropsSI("M", n)
            la = [t for t in eos["alpha0"] if t["type"] == "IdealGasHelmholtzLogTau"]
            pe = [t for t in eos["alpha0"] if t["type"] == "IdealGasHelmholtzPlanckEinstein"]
            claim(len(la) == 1 and len(pe) == 1, f"{c}: unexpected alpha0 term set")

            def cp0R(T: Any, la=la, pe=pe, Tr=Tr) -> Any:
                tau = Tr / T
                v = 1 + mp.mpf(repr(la[0]["a"]))
                for nn, tt in zip(pe[0]["n"], pe[0]["t"], strict=False):
                    x = mp.mpf(repr(tt)) * tau
                    v += mp.mpf(repr(nn)) * x**2 * mp.exp(x) / (mp.exp(x) - 1) ** 2
                return v

            th = [mp.mpf(T) / 1000 for T in FIT_T]
            A = mp.matrix([[t**k for k in range(5)] for t in th])
            y = mp.matrix([cp0R(T) for T in FIT_T])
            bfit = mp.lu_solve(A.T * A, A.T * y)
            fitres = max(
                abs(sum(D(REG_CP[c][k]) * t**k for k in range(5)) / cp0R(T) - 1)
                for t, T in zip(th, FIT_T, strict=False)
            )
            claim(
                abs(D(REG[c]["M"]) - D(repr(M))) <= mp.mpf("1e-12"), f"{c}: M {M} != {REG[c]['M']}"
            )
            claim(f"{Tc:.3f}" == REG[c]["Tc"], f"{c}: Tc {Tc:.3f} != {REG[c]['Tc']}")
            claim(f"{round(Pc, -2):.0f}" == REG[c]["Pc"], f"{c}: Pc {Pc:.0f} -> {REG[c]['Pc']}")
            claim(f"{w:.4f}" == REG[c]["w"], f"{c}: omega {w:.6f} != {REG[c]['w']}")
            for k in range(5):
                claim(
                    abs(D(REG_CP[c][k]) - bfit[k]) <= mp.mpf("5.0000001e-7"),
                    f"{c}: b{k} fit {mp.nstr(bfit[k], 12)} does not round to {REG_CP[c][k]}",
                )
            claim(fitres < mp.mpf("0.005"), f"{c}: c_p fit residual {mp.nstr(fitres, 3)} >= 0.5 %")
            out[c] = {
                "coolprop_name": n,
                "Tc_K": repr(Tc),
                "Pc_Pa": repr(Pc),
                "omega_definition": repr(w),
                "omega_coolprop_json": repr(CPL.PropsSI("acentric", n)),
                "M_kg_mol": repr(M),
                "cp_fit_max_rel_residual_240_800K": mp.nstr(fitres, 3),
            }
    # The (b) temperature band's basis (registration section 6): book vs the reference EOS at the pure saturation points
    spread = {}
    for c, P, i in (("HCl", 12, 11), ("VC", 4.8, 14), ("EDC", 4.8, 15)):
        Ts = CPL.PropsSI("T", "P", P * 101325.0, "Q", 0, COOLPROP[c]) - 273.15
        spread[f"T{i}_{c}"] = {
            "coolprop_C": f"{Ts:.4f}",
            "book_minus_coolprop_K": f"{BOOK['T_C'][i - 1] - Ts:.4f}",
        }
    mx = max(abs(float(v["book_minus_coolprop_K"])) for v in spread.values())
    claim(
        mx + 0.5 <= TOL_B["T_K"] and mx > 2.0, f"(b) T band basis: max book-EOS spread {mx:.3f} K"
    )
    out["book_vs_reference_eos"] = spread
    return out


# --------------------------------------------------------------------------------------------------------------
# Stage 2: Peng-Robinson, generic over mpmath (reference) and float (floor)


class PR:
    def __init__(self, lib: str) -> None:
        self.lib = lib
        if lib == "mp":
            self.f, self.log, self.sqrt = mp.mpf, mp.log, mp.sqrt
        else:
            self.f, self.log, self.sqrt = float, math.log, math.sqrt
        f = self.f
        self.R = f(R) if lib == "mp" else float(R)
        self.Tc = {c: f(REG[c]["Tc"]) for c in COMP}
        self.Pc = {c: f(REG[c]["Pc"]) for c in COMP}
        self.w = {c: f(REG[c]["w"]) for c in COMP}
        self.b = {c: [f(x) for x in REG_CP[c]] for c in COMP}
        oma, omb = f("0.45724"), f("0.07780")
        self.ac = {c: oma * self.R**2 * self.Tc[c] ** 2 / self.Pc[c] for c in COMP}
        self.bi = {c: omb * self.R * self.Tc[c] / self.Pc[c] for c in COMP}
        self.k = {
            c: f("0.37464") + f("1.54226") * self.w[c] - f("0.26992") * self.w[c] ** 2 for c in COMP
        }
        self.s2 = self.sqrt(f(2))

    def ai(self, c: str, T: Any) -> tuple[Any, Any]:
        sq = self.sqrt(T / self.Tc[c])
        m = 1 + self.k[c] * (1 - sq)
        return self.ac[c] * m * m, -self.ac[c] * self.k[c] * m / self.sqrt(T * self.Tc[c])

    def mix(self, x: dict[str, Any], T: Any) -> tuple[Any, Any, Any, dict[str, Any]]:
        a_d = {c: self.ai(c, T) for c in x}
        sa = {c: self.sqrt(a_d[c][0]) for c in x}
        a = sum(x[i] * x[j] * sa[i] * sa[j] for i in x for j in x)
        da = sum(
            x[i] * x[j] * sa[i] * sa[j] * (a_d[i][1] / a_d[i][0] + a_d[j][1] / a_d[j][0]) / 2
            for i in x
            for j in x
        )
        b = sum(x[i] * self.bi[i] for i in x)
        sumj = {i: sum(x[j] * sa[i] * sa[j] for j in x) for i in x}
        return a, da, b, sumj

    def roots(self, A: Any, B: Any) -> list[Any]:
        co = [1, -(1 - B), A - 3 * B * B - 2 * B, -(A * B - B * B - B**3)]
        if self.lib == "mp":
            rs = [
                r.real
                for r in mp.polyroots(co, maxsteps=200, extraprec=200)
                if abs(r.imag) < mp.mpf("1e-30")
            ]
        else:
            import numpy as np

            rs = [float(r.real) for r in np.roots([float(v) for v in co]) if abs(r.imag) < 1e-9]
        out = []
        for z in rs:  # two Newton polishes on the cubic
            for _ in range(2):
                p = ((z + co[1]) * z + co[2]) * z + co[3]
                dp = (3 * z + 2 * co[1]) * z + co[2]
                z = z - p / dp
            if z > B:
                out.append(z)
        return sorted(out)

    def phase(self, x: dict[str, Any], T: Any, P: Any, ph: str) -> dict[str, Any]:
        x = {c: v for c, v in x.items() if v != 0}
        a, da, b, sumj = self.mix(x, T)
        RT = self.R * T
        A, B = a * P / RT**2, b * P / RT
        zs = self.roots(A, B)
        Z = zs[0] if ph == "L" else zs[-1]
        L = self.log((Z + (1 + self.s2) * B) / (Z + (1 - self.s2) * B))
        lnphi = {
            i: self.bi[i] / b * (Z - 1)
            - self.log(Z - B)
            - A / (2 * self.s2 * B) * (2 * sumj[i] / a - self.bi[i] / b) * L
            for i in x
        }
        hR = RT * (Z - 1) + (T * da - a) / (2 * self.s2 * b) * L
        sR = self.R * self.log(Z - B) + da / (2 * self.s2 * b) * L
        th, th0 = T / 1000, self.f("0.29815")
        hig = sum(
            x[i]
            * self.R
            * 1000
            * sum(self.b[i][k] * (th ** (k + 1) - th0 ** (k + 1)) / (k + 1) for k in range(5))
            for i in x
        )
        sig = (
            sum(
                x[i]
                * self.R
                * (
                    self.b[i][0] * self.log(th / th0)
                    + sum(self.b[i][k] * (th**k - th0**k) / k for k in range(1, 5))
                )
                for i in x
            )
            - self.R * self.log(P / self.f(100000))
            - self.R * sum(x[i] * self.log(x[i]) for i in x)
        )
        return {
            "Z": Z,
            "nroots": len(zs),
            "lnphi": lnphi,
            "h": hig + hR,
            "s": sig + sR,
            "v": Z * RT / P,
        }


PRM = PR("mp")


def norm(n: dict[str, Any]) -> dict[str, Any]:
    t = sum(n.values())
    return {c: v / t for c, v in n.items() if v != 0}


def ss_incipient(
    z: dict[str, Any], T: Any, P: Any, given: str, guess: dict[str, Any]
) -> tuple[Any, dict[str, Any]]:
    """Incipient phase w at (T, P) of the phase z (given = 'L' bubble or 'V' dew): returns (sum z K or sum z/K, w)."""
    other = "V" if given == "L" else "L"
    pz = PRM.phase(z, T, P, given)
    w = dict(guess)
    for _ in range(400):
        pw = PRM.phase(w, T, P, other)
        if given == "L":
            k = {c: mp.exp(pz["lnphi"][c] - pw["lnphi"][c]) for c in z}
            raw = {c: z[c] * k[c] for c in z}
        else:
            k = {c: mp.exp(pw["lnphi"][c] - pz["lnphi"][c]) for c in z}
            raw = {c: z[c] / k[c] for c in z}
        S = sum(raw.values())
        new = {c: raw[c] / S for c in z}
        if max(abs(new[c] - w[c]) for c in z) < mp.mpf(10) ** (-(DIGITS - 3)):
            return S, new
        w = new
    raise Claim("incipient-phase successive substitution did not converge")


def wilson_seed(z: dict[str, Any], T: Any, P: Any, given: str) -> dict[str, Any]:
    """Incipient-phase seed from Wilson K-values (never w = z: that is the trivial solution)."""
    k = {c: PRM.Pc[c] / P * mp.exp(D("5.373") * (1 + PRM.w[c]) * (1 - PRM.Tc[c] / D(T))) for c in z}
    raw = {c: (z[c] * k[c] if given == "L" else z[c] / k[c]) for c in z}
    S = sum(raw.values())
    return {c: raw[c] / S for c in z}


def sat_T(z: dict[str, Any], P: Any, given: str, Tg: Any) -> tuple[Any, dict[str, Any]]:
    """Bubble (given 'L') or dew (given 'V') temperature of z at P."""
    st = {"w": wilson_seed(z, Tg, P, given)}

    def g(T: Any) -> Any:
        S, w = ss_incipient(z, T, P, given, st["w"])
        st["w"] = w
        return mp.log(S)

    T = mp.findroot(
        g, (D(Tg), D(Tg) + 1), solver="secant", tol=mp.mpf(10) ** (-(2 * DIGITS - 30)), verify=False
    )
    S, w = ss_incipient(z, T, P, given, st["w"])
    claim(abs(mp.log(S)) < mp.mpf("1e-40"), "saturation residual")
    claim(
        len(z) == 1 or max(abs(w[c] - z[c]) for c in z) > mp.mpf("1e-3"),
        "saturation point not trivial",
    )
    return T, w


def sat_P(z: dict[str, Any], T: Any, given: str, Pg: Any) -> Any:
    st = {"w": wilson_seed(z, T, Pg, given)}

    def g(P: Any) -> Any:
        S, w = ss_incipient(z, T, P, given, st["w"])
        st["w"] = w
        return mp.log(S)

    P = mp.findroot(
        g,
        (D(Pg), D(Pg) * D("1.01")),
        solver="secant",
        tol=mp.mpf(10) ** (-(2 * DIGITS - 30)),
        verify=False,
    )
    S, w = ss_incipient(z, T, P, given, st["w"])
    claim(abs(mp.log(S)) < mp.mpf("1e-40"), "saturation-pressure residual")
    claim(
        len(z) == 1 or max(abs(w[c] - z[c]) for c in z) > mp.mpf("1e-3"),
        "saturation pressure not trivial",
    )
    return P


def single_T(z: dict[str, Any], P: Any, ph: str, key: str, target: Any, Tg: Any) -> Any:
    T = mp.findroot(
        lambda T: PRM.phase(z, T, P, ph)[key] - target,
        (D(Tg), D(Tg) + D("0.1")),
        solver="secant",
        tol=mp.mpf(10) ** (-(2 * DIGITS - 30)),
        verify=False,
    )
    claim(
        abs(PRM.phase(z, T, P, ph)[key] - target) < mp.mpf("1e-40") * abs(target),
        f"single-phase {key} residual",
    )
    return T


def tp_flash(
    z: dict[str, Any], T: Any, P: Any, kg: dict[str, Any]
) -> tuple[Any, dict[str, Any], dict[str, Any]]:
    k = dict(kg)
    for _ in range(2000):
        beta = mp.findroot(
            lambda b: sum(z[c] * (k[c] - 1) / (1 + b * (k[c] - 1)) for c in z), mp.mpf("0.3")
        )
        x = {c: z[c] / (1 + beta * (k[c] - 1)) for c in z}
        y = {c: k[c] * x[c] for c in z}
        pl, pv = PRM.phase(x, T, P, "L"), PRM.phase(y, T, P, "V")
        new = {c: mp.exp(pl["lnphi"][c] - pv["lnphi"][c]) for c in z}
        if max(abs(new[c] / k[c] - 1) for c in z) < mp.mpf(10) ** (-(DIGITS - 3)):
            return beta, x, y
        k = new
    raise Claim("tp flash did not converge")


def ph_flash(z: dict[str, Any], P: Any, h: Any, Tg: Any, kg: dict[str, Any]) -> dict[str, Any]:
    st = {"k": dict(kg)}

    def g(T: Any) -> Any:
        beta, x, y = tp_flash(z, T, P, st["k"])
        st["k"] = {c: y[c] / x[c] for c in z}
        return (1 - beta) * PRM.phase(x, T, P, "L")["h"] + beta * PRM.phase(y, T, P, "V")["h"] - h

    T = mp.findroot(
        g,
        (D(Tg), D(Tg) + D("0.1")),
        solver="secant",
        tol=mp.mpf(10) ** (-(2 * DIGITS - 30)),
        verify=False,
    )
    beta, x, y = tp_flash(z, T, P, st["k"])
    hT = (1 - beta) * PRM.phase(x, T, P, "L")["h"] + beta * PRM.phase(y, T, P, "V")["h"]
    claim(abs(hT - h) < mp.mpf("1e-40") * abs(h), "PH flash enthalpy residual")
    return {"T": T, "beta": beta, "x": x, "y": y}


# --------------------------------------------------------------------------------------------------------------


def compute() -> dict[str, Any]:  # noqa: C901 - one linear chain, kept in one place on purpose
    K = lambda c: D(SPEC["T" + c]) + C2K  # noqa: E731
    Pa = lambda v: D(v) * ATM  # noqa: E731
    nF = F_LBMOL * LBMOL_H
    st: dict[int, dict[str, Any]] = {}
    Z5 = {c: mp.mpf(0) for c in COMP}

    def stream(n: dict[str, Any], T: Any, P: Any, beta: Any, h: Any) -> dict[str, Any]:
        return {"n": {c: n.get(c, mp.mpf(0)) for c in COMP}, "T": T, "P": P, "beta": beta, "h": h}

    def hs(n: dict[str, Any], T: Any, P: Any, ph: str) -> Any:
        return PRM.phase(norm(n), T, P, ph)["h"]

    margins: dict[str, Any] = {}
    # Feeds 1, 2 (vapour; the single-phase claim: above T_c (C2H4) / above T_sat (Cl2))
    n1, n2 = dict(Z5, C2H4=nF), dict(Z5, Cl2=nF)
    claim(K("1") > PRM.Tc["C2H4"], "feed 1 above T_c")
    Ts2, _ = sat_T({"Cl2": mp.mpf(1)}, Pa(SPEC["P2"]), "L", 250)
    margins["feed2_superheat_K"] = K("2") - Ts2
    claim(margins["feed2_superheat_K"] > 10, "feed 2 vapour")
    st[1] = stream(n1, K("1"), Pa(SPEC["P1"]), 1, hs(n1, K("1"), Pa(SPEC["P1"]), "V"))
    st[2] = stream(n2, K("2"), Pa(SPEC["P2"]), 1, hs(n2, K("2"), Pa(SPEC["P2"]), "V"))
    # R-100: key C2H4, X = 1; C2H4 + Cl2 -> EDC
    xi1 = D(SPEC["X_R100"]) * nF
    n3 = {"C2H4": nF - xi1, "Cl2": nF - xi1, "EDC": xi1, "VC": mp.mpf(0), "HCl": mp.mpf(0)}
    claim(n3["C2H4"] == 0 and n3["Cl2"] == 0, "R-100 exhausts both reactants")
    P3 = Pa(SPEC["P3"])
    Tb3, _ = sat_T({"EDC": mp.mpf(1)}, P3, "L", 370)
    margins["s3_subcooling_K"] = Tb3 - K("3")
    claim(margins["s3_subcooling_K"] > 1, "stream 3 liquid")
    st[3] = stream(n3, K("3"), P3, 0, hs(n3, K("3"), P3, "L"))
    # Recycle closure: EDC at F-100 inlet = xi1 + r, r = (1 - X)(xi1 + r)
    X2 = D(SPEC["X_F100"])
    n_edc4 = xi1 / X2
    r = n_edc4 - xi1
    claim(abs(r - (1 - X2) * n_edc4) < mp.mpf("1e-45"), "recycle balance")
    P13 = Pa(SPEC["P13"])
    n16 = dict(Z5, EDC=r)
    margins["s16_subcooling_K"] = sat_T({"EDC": mp.mpf(1)}, P13, "L", 416)[0] - K("16")
    claim(margins["s16_subcooling_K"] > 1, "stream 16 liquid")
    st[16] = stream(n16, K("16"), P13, 0, hs(n16, K("16"), P13, "L"))
    # Mixer: 3 first (outlet P = P_3), adiabatic
    n4 = dict(Z5, EDC=n_edc4)
    H4 = st[3]["h"] * xi1 + st[16]["h"] * r
    T4 = single_T({"EDC": mp.mpf(1)}, P3, "L", "h", H4 / n_edc4, K("3"))
    margins["s4_subcooling_K"] = Tb3 - T4
    claim(margins["s4_subcooling_K"] > 1, "stream 4 liquid")
    st[4] = stream(n4, T4, P3, 0, H4 / n_edc4)
    # P-100: isentropic, eta = 1
    P5 = Pa(SPEC["P5"])
    s4 = PRM.phase({"EDC": mp.mpf(1)}, T4, P3, "L")["s"]
    T5 = single_T({"EDC": mp.mpf(1)}, P5, "L", "s", s4, T4 + 1)
    h5 = PRM.phase({"EDC": mp.mpf(1)}, T5, P5, "L")["h"]
    st[5] = stream(n4, T5, P5, 0, h5)
    W_P100 = n_edc4 * (h5 - st[4]["h"]) / D(SPEC["eta_P100"])
    # E-101 to 242 C: vapour iff above the EDC dew point at 26 atm
    Td6, _ = sat_T({"EDC": mp.mpf(1)}, P5, "V", 510)
    margins["s6_superheat_K"] = K("6") - Td6
    claim(margins["s6_superheat_K"] > 1, "stream 6 vapour")
    st[6] = stream(n4, K("6"), P5, 1, hs(n4, K("6"), P5, "V"))
    # F-100: key EDC, X = 0.6; EDC -> VC + HCl; 500 C
    xi2 = X2 * n_edc4
    n7 = dict(Z5, EDC=n_edc4 - xi2, VC=xi2, HCl=xi2)
    claim(n7["EDC"] == r, "pyrolysis outlet EDC equals the recycle")
    z7 = norm(n7)
    Td78, _ = sat_T(z7, P5, "V", 440)
    margins["s7_superheat_K"] = K("7") - Td78
    st[7] = stream(n7, K("7"), P5, 1, hs(n7, K("7"), P5, "V"))
    # V-100 quench to 170 C: vapour iff above the dew point of z7 at 26 atm
    margins["s8_superheat_K"] = K("8") - Td78
    claim(abs(margins["s8_superheat_K"]) > mp.mpf("0.01"), "stream 8 not on its dew point")
    if margins["s8_superheat_K"] > 0:
        st[8] = stream(n7, K("8"), P5, 1, hs(n7, K("8"), P5, "V"))
    else:
        b8, x8, y8 = tp_flash(z7, K("8"), P5, {"EDC": D("0.5"), "VC": D(2), "HCl": D(8)})
        st[8] = stream(
            n7,
            K("8"),
            P5,
            b8,
            (1 - b8) * PRM.phase(x8, K("8"), P5, "L")["h"]
            + b8 * PRM.phase(y8, K("8"), P5, "V")["h"],
        )
    # E-103 to 6 C: liquid iff P above the bubble pressure at 6 C
    Pb9 = sat_P(z7, K("9"), "L", 12 * ATM)
    margins["s9_bubble_P_atm"] = Pb9 / ATM
    claim(P5 > Pb9 * D("1.1"), "stream 9 liquid")
    st[9] = stream(n7, K("9"), P5, 0, hs(n7, K("9"), P5, "L"))
    # Valve to 12 atm, isenthalpic
    P10 = Pa(SPEC["P10"])
    T10L = single_T(z7, P10, "L", "h", st[9]["h"], K("9"))
    Pb10 = sat_P(z7, T10L, "L", P10)
    margins["s10_bubble_P_atm_at_liquid_T"] = Pb10 / ATM
    if P10 > Pb10:
        st[10] = stream(n7, T10L, P10, 0, st[9]["h"])
    else:
        f10 = ph_flash(
            z7, P10, st[9]["h"], T10L, {"EDC": D("0.01"), "VC": D("0.3"), "HCl": D("2.6")}
        )
        st[10] = stream(n7, f10["T"], P10, f10["beta"], st[9]["h"])
    # T-100: HCl overhead (dew point, pure HCl), VC + EDC bottoms (bubble point)
    n11 = dict(Z5, HCl=n7["HCl"])
    n12 = dict(Z5, EDC=n7["EDC"], VC=n7["VC"])
    T11, _ = sat_T({"HCl": mp.mpf(1)}, P10, "V", 247)
    T12, y12 = sat_T(norm(n12), P10, "L", 368)
    st[11] = stream(n11, T11, P10, 1, hs(n11, T11, P10, "V"))
    st[12] = stream(n12, T12, P10, 0, hs(n12, T12, P10, "L"))
    # Valve to 4.8 atm, isenthalpic flash
    f13 = ph_flash(norm(n12), P13, st[12]["h"], 331, {"VC": D(2), "EDC": D("0.3")})
    claim(0 < f13["beta"] < 1, "stream 13 two-phase")
    st[13] = stream(n12, f13["T"], P13, f13["beta"], st[12]["h"])
    # T-101: VC overhead (dew point), EDC bottoms (bubble point)
    n14, n15 = dict(Z5, VC=n7["VC"]), dict(Z5, EDC=n7["EDC"])
    T14, _ = sat_T({"VC": mp.mpf(1)}, P13, "V", 305)
    T15, _ = sat_T({"EDC": mp.mpf(1)}, P13, "L", 416)
    st[14] = stream(n14, T14, P13, 1, hs(n14, T14, P13, "V"))
    st[15] = stream(n15, T15, P13, 0, hs(n15, T15, P13, "L"))
    claim(n15["EDC"] == n16["EDC"], "recycle closes: stream 15 EDC = stream 16 EDC")
    # Duties (W), datum-0 basis is consistent for these (no reaction)
    Hf = lambda i: sum(st[i]["n"].values()) * st[i]["h"]  # noqa: E731
    duties = {
        "E-101": Hf(6) - Hf(5),
        "V-100": Hf(8) - Hf(7),
        "E-103": Hf(9) - Hf(8),
        "T-100": Hf(11) + Hf(12) - Hf(10),
        "T-101": Hf(14) + Hf(15) - Hf(13),
        "E-108": Hf(16) - Hf(15),
        "P-100_work": W_P100,
    }
    # VCM.A14 as amended by W3-S1 (DECISION W3-S1-3): the reactor duties rest on Q2.R4's datum 0 (no formation
    # data in W3.1a); they carry `reaction_heat_datum` and no assertion compares them.
    claim(
        not {"R-100", "F-100"} & set(duties),
        "no reactor duty is a registered expectation (VCM.A14, W3-S1)",
    )
    claim(abs(Hf(4) - Hf(3) - Hf(16)) < mp.mpf("1e-40") * abs(Hf(4)), "mixer energy")
    claim(abs(Hf(10) - Hf(9)) < mp.mpf("1e-40") * abs(Hf(9)), "valve 9-10 energy")
    claim(abs(Hf(13) - Hf(12)) < mp.mpf("1e-40") * abs(Hf(12)), "valve 12-13 energy")
    for c in COMP:  # balances around every unit
        claim(st[4]["n"][c] == st[3]["n"][c] + st[16]["n"][c], f"mixer balance {c}")
        claim(st[10]["n"][c] == st[11]["n"][c] + st[12]["n"][c], f"T-100 balance {c}")
        claim(st[13]["n"][c] == st[14]["n"][c] + st[15]["n"][c], f"T-101 balance {c}")
    return {
        "streams": st,
        "margins": margins,
        "duties": duties,
        "f13": f13,
        "y12": y12,
        "Ts": {"Tb_EDC_1p5atm": Tb3, "Td_EDC_26atm": Td6, "Tdew_z7_26atm": Td78},
    }


def floors(st: dict[int, dict[str, Any]]) -> dict[str, Any]:
    """Double-precision floor of each computed temperature: the defining residual evaluated in floats at the
    50-digit solution rounded to double, mapped to delta T through the residual's 50-digit T-derivative."""
    PF = PR("float")
    out: dict[str, Any] = {}

    def satres(c: str, i: int) -> tuple[float, Any]:
        T, P = st[i]["T"], st[i]["P"]
        rf = (
            PF.phase({c: 1.0}, float(T), float(P), "L")["lnphi"][c]
            - PF.phase({c: 1.0}, float(T), float(P), "V")["lnphi"][c]
        )
        d = mp.diff(
            lambda t: PRM.phase({c: mp.mpf(1)}, t, P, "L")["lnphi"][c]
            - PRM.phase({c: mp.mpf(1)}, t, P, "V")["lnphi"][c],
            T,
        )
        return abs(rf), abs(rf / d) / T

    for c, i in (("HCl", 11), ("VC", 14), ("EDC", 15)):
        out[f"T{i}"] = s(satres(c, i)[1])
    z = norm(st[12]["n"])
    # energy-defined temperatures: |h_float - h_mp| / c_p
    for i in (4, 5):
        T, P = st[i]["T"], st[i]["P"]
        hm = PRM.phase({"EDC": mp.mpf(1)}, T, P, "L")["h"]
        hf = PF.phase({"EDC": 1.0}, float(T), float(P), "L")["h"]
        cp = mp.diff(lambda t: PRM.phase({"EDC": mp.mpf(1)}, t, P, "L")["h"], T)
        out[f"T{i}"] = s(abs(hf - hm) / cp / T)
    z7 = norm(st[10]["n"])
    T, P = st[10]["T"], st[10]["P"]
    hm = PRM.phase(z7, T, P, "L")["h"]
    hf = PF.phase({k: float(v) for k, v in z7.items()}, float(T), float(P), "L")["h"]
    cp = mp.diff(lambda t: PRM.phase(z7, t, P, "L")["h"], T)
    out["T10"] = s(abs(hf - hm) / cp / T)
    T, P, y = st[12]["T"], st[12]["P"], st["y12"]
    zf, yf = {k: float(v) for k, v in z.items()}, {k: float(v) for k, v in y.items()}
    lf, vf = PF.phase(zf, float(T), float(P), "L"), PF.phase(yf, float(T), float(P), "V")
    rf = math.log(sum(zf[c] * math.exp(lf["lnphi"][c] - vf["lnphi"][c]) for c in zf))

    def g(t: Any) -> Any:
        lm, vm = PRM.phase(z, t, P, "L"), PRM.phase(y, t, P, "V")
        return mp.log(sum(z[c] * mp.exp(lm["lnphi"][c] - vm["lnphi"][c]) for c in z))

    out["T12"] = s(abs(rf / mp.diff(g, T)) / T)
    out["T13"] = "not measured (bounded by the T10 and T12 classes; registration section 6)"
    return out


def build() -> dict[str, Any]:
    data = derive_data()
    r = compute()
    st = r["streams"]
    st["y12"] = r["y12"]
    fl = floors(st)
    del st["y12"]
    rows = []
    computed = {4, 5, 10, 11, 12, 13, 14, 15}
    for i in range(1, 17):
        x = st[i]
        ntot = sum(x["n"].values())
        mass = sum(x["n"][c] * D(REG[c]["M"]) for c in COMP)
        Tb = D(BOOK["T_C"][i - 1]) + C2K
        row = {
            "stream": i,
            "T_K": s(x["T"]),
            "T_C": s(x["T"] - C2K),
            "P_Pa": s(x["P"]),
            "beta": s(x["beta"]),
            "T_role": "computed" if i in computed else "specified",
            "n_mol_s": {c: s(x["n"][c]) for c in COMP},
            "n_tot_mol_s": s(ntot),
            "mass_kg_s": s(mass),
            "n_lbmol_h": {c: s(x["n"][c] / LBMOL_H) for c in COMP},
            "n_tot_lbmol_h": s(ntot / LBMOL_H),
            "mass_lb_h": s(mass / LB_H),
            "h_J_mol": s(x["h"]),
            "book_minus_ref": {
                "T_K": s(Tb - x["T"]),
                "P_Pa": s(D(BOOK["P_atm"][i - 1]) * ATM - x["P"]),
                "vf": s(D(BOOK["vf"][i - 1]) - x["beta"]),
                "molar_lbmol_h": s(D(BOOK["molar_lbmol_h"][i - 1]) - ntot / LBMOL_H),
                "mass_lb_h": s(D(BOOK["mass_lb_h"][i - 1]) - mass / LB_H),
            },
        }
        rows.append(row)
    # (b) predictions: which book comparisons pass under the registered method
    pred = []
    for row in rows:
        i = row["stream"]
        d = row["book_minus_ref"]
        bvf = BOOK["vf"][i - 1]
        vf_ok = abs(D(d["vf"])) <= (D(TOL_B["vf_two_phase"]) if 0 < bvf < 1 else mp.mpf("1e-12"))
        pred.append(
            {
                "stream": i,
                "T": abs(D(d["T_K"])) <= TOL_B["T_K"],
                "vf": bool(vf_ok),
                "molar": abs(D(d["molar_lbmol_h"])) <= TOL_B["molar_lbmol_h"],
                "mass": abs(D(d["mass_lb_h"])) <= TOL_B["mass_lb_h"],
                "components": all(
                    abs(D(BOOK["comp_lbmol_h"][c][i - 1]) - D(row["n_lbmol_h"][c]))
                    <= TOL_B["molar_lbmol_h"]
                    for c in COMP
                ),
            }
        )
    # Executable claims the registration makes about its own numbers (section 5, 7)
    Tset = [D(r_["T_K"]) for r_ in rows if r_["T_role"] == "computed"]
    claim(
        all(abs(a - b) > mp.mpf("1e-3") for k, a in enumerate(Tset) for b in Tset[k + 1 :]),
        "computed T pairwise distinct",
    )
    claim(
        all(D(v) < mp.mpf("1e-10") for k, v in fl.items() if k != "T13"),
        "T floors at least 100x below 1e-8",
    )
    claim(
        sum(1 for p in pred if not all(v for k, v in p.items() if k != "stream")) <= 3,
        "at most 3 predicted (b) mismatches",
    )
    nz = [D(rows[i - 1]["n_mol_s"][c]) for i in range(1, 17) for c in COMP]
    claim(
        (sum(1 for v in nz if v == 0), sum(1 for v in nz if v != 0)) == (54, 26),
        "54 zero and 26 non-zero component flows",
    )
    m = r["margins"]
    out = {
        "schema": "w3-vcm-reference-v1",
        "source": {
            "book": "Seider, Lewin, Seader, Widagdo, Gani, Ng, Product and Process Design Principles, 4th ed., Wiley 2017",
            "table": "Table 2.7, p. 43 (stream summary, Figure 2.17)",
            "text": "p. 43: 100 % / 60 % conversion, perfect separations, dew/bubble T",
            "property_method_stated": "none (registration section 4)",
        },
        "generator": "docs/derivations/scripts/w3_vcm_reference.py",
        "digits": DIGITS,
        "inputs": {
            "components": COMP,
            "registered": REG,
            "cp_b0_b4": REG_CP,
            "R": s(R),
            "Omega_a": "0.45724",
            "Omega_b": "0.0778",
            "kij": "0 for every pair",
            "datum": "h = s = 0 for each pure ideal gas at (298.15 K, 1e5 Pa)",
            "spec_book_units": SPEC,
            "feed_lbmol_h": F_LBMOL,
            "atm_Pa": "101325",
            "lbmol_h_to_mol_s": s(LBMOL_H),
            "lb_h_to_kg_s": s(LB_H),
        },
        "data_derivation": data,
        "streams": rows,
        "duties_W": {k: s(v) for k, v in r["duties"].items()},
        "stream13": {"x_VC": s(r["f13"]["x"]["VC"]), "y_VC": s(r["f13"]["y"]["VC"])},
        "stream12_incipient_y_VC": s(r["y12"]["VC"]),
        "saturation_K": {k: s(v) for k, v in r["Ts"].items()},
        "margins": {k: s(v) for k, v in m.items()},
        "floors_rel_T": fl,
        "book": {
            "citation": "Seider et al. 2017, Table 2.7, p. 43",
            "units": "C, atm, lb/hr, lbmol/hr",
            **BOOK,
        },
        "tolerances_b": TOL_B,
        "predicted_b": pred,
    }
    return out


def emit() -> bytes:
    return (json.dumps(build(), indent=1, sort_keys=False) + "\n").encode()


def main(argv: list[str]) -> int:
    try:
        new = emit()
    except Claim as e:
        print(f"REFUSED: {e}")
        return 1
    if "--check" in argv:
        old = OUT.read_bytes() if OUT.exists() else b""
        if old != new:
            print(f"FAIL: {OUT.relative_to(ROOT)} differs from the recomputation")
            return 1
        print(f"PASS: {OUT.relative_to(ROOT)} reproduced byte for byte")
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(new)
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
