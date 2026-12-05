"""Reference values for `docs/derivations/X08-decanter-registration.md` (X08, LINE07 W2.1).

An independent 50-digit (mpmath) implementation of the registration's two systems; it imports
nothing of OpenFlowsheet. Every input is the double nearest the decimal the registration shows, and
every value is evaluated at that double.

- System MG (E-F5-4 (i), `split`): SYN-001's potential form with two synthetic components MA, MB,
  ideal gas, liquid with symmetric Margules g^E/RT = A x_A x_B (A = 2.4), Clausius-Clapeyron
  ("Antoine with C = 0") vapour pressures and a Poynting factor on P_r.
- System PR (E-F5-4 (ii), `single`): Peng-Robinson (Omega_a = 0.45724, Omega_b = 0.07780, kappa of
  1976, van der Waals one-fluid mixing with a_ij = (1 - k_ij) sqrt(a_i a_j)) on synthetic records
  W (water-like), H (n-hexane-like) and HO (a heavy-oil pseudo-component), k_ij synthetic.

The registration's claims about its own numbers are asserted here; the script refuses to emit when
one fails (rule 4). It also recomputes the whole chain at 60 digits and requires agreement to 1e-40.

    PATH=<main>/.venv/bin:$PATH python docs/derivations/scripts/x08_reference.py          # write
    PATH=<main>/.venv/bin:$PATH python docs/derivations/scripts/x08_reference.py --check  # compare
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from mpmath import exp, findroot, log, mp, mpf, polyroots, sqrt

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "benchmarks" / "x08" / "reference.json"
DIGITS = 50


def D(s: str) -> Any:
    """The double nearest the decimal s, as an exact mpf."""
    return mpf(float(s))


class Claim(Exception):
    pass


def claim(ok: bool, what: str) -> None:
    if not ok:
        raise Claim(what)


# ------------------------------------------------------------------------------------------------
# Inputs (decimal strings; the registration's section 2 tables)
# ------------------------------------------------------------------------------------------------
INPUTS: dict[str, Any] = {
    "R": "8.31446261815324",
    "T_ref": "298.15",
    "P_ref": "100000",
    "MG": {
        "components": ["MA", "MB"],
        "A_margules": "2.4",
        "P_r": "100000",
        "M": {"MA": "0.08", "MB": "0.12"},
        "cp": {"MA": "100", "MB": "140"},
        "L": {"MA": "28000", "MB": "32000"},
        "T_b": {"MA": "340", "MB": "360"},
        "v_L": {"MA": "1.2e-4", "MB": "1.0e-4"},
    },
    "SL": {
        "components": ["SW", "S"],
        "dh_fus": "20000",
        "T_m": "350",
        "T": "300",
        "P": "100000",
        "n_S": "1",
        "n_SW_from": "1.5",
        "n_SW_to": "3.0",
    },
    "PR": {
        "components": ["W", "H", "HO"],
        "Omega_a": "0.45724",
        "Omega_b": "0.07780",
        "kappa": ["0.37464", "1.54226", "0.26992"],
        "T_c": {"W": "647.096", "H": "507.6", "HO": "800"},
        "P_c": {"W": "22064000", "H": "3025000", "HO": "1500000"},
        "omega": {"W": "0.3443", "H": "0.3013", "HO": "0.45"},
        "M": {"W": "0.018015268", "H": "0.08617536", "HO": "0.312"},
        "cp_ig_b0": {"W": "4.0", "H": "17.0", "HO": "80.0"},
        "k_ij": {"W|H": "0.5", "W|HO": "0.5", "H|HO": "0"},
    },
}


def setup() -> dict[str, Any]:
    c: dict[str, Any] = {"R": D(INPUTS["R"]), "T0": D(INPUTS["T_ref"]), "P0": D(INPUTS["P_ref"])}
    mg = INPUTS["MG"]
    c["MG"] = {k: {n: D(v) for n, v in mg[k].items()} for k in ("M", "cp", "L", "T_b", "v_L")}
    c["MG"]["A"] = D(mg["A_margules"])
    c["MG"]["P_r"] = D(mg["P_r"])
    pr = INPUTS["PR"]
    c["PR"] = {
        k: {n: D(v) for n, v in pr[k].items()} for k in ("T_c", "P_c", "omega", "M", "cp_ig_b0")
    }
    c["PR"]["OA"] = D(pr["Omega_a"])
    c["PR"]["OB"] = D(pr["Omega_b"])
    c["PR"]["kap"] = [D(s) for s in pr["kappa"]]
    c["PR"]["kij"] = {k: D(v) for k, v in pr["k_ij"].items()}
    return c


# ------------------------------------------------------------------------------------------------
# System MG
# ------------------------------------------------------------------------------------------------
class MG:
    comps = ("MA", "MB")

    def __init__(self, c: dict[str, Any]):
        self.R, self.T0 = c["R"], c["T0"]
        p = c["MG"]
        self.A, self.Pr = p["A"], p["P_r"]
        self.M = [p["M"][n] for n in self.comps]
        self.cp = [p["cp"][n] for n in self.comps]
        self.L = [p["L"][n] for n in self.comps]
        self.Tb = [p["T_b"][n] for n in self.comps]
        self.v = [p["v_L"][n] for n in self.comps]

    def lnpsat(self, i: int, T: Any) -> Any:
        return log(self.Pr) + self.L[i] / self.R * (1 / self.Tb[i] - 1 / T)

    def lngam(self, x: list) -> list:
        return [self.A * x[1] ** 2, self.A * x[0] ** 2]

    def lnfL(self, T: Any, P: Any, x: list) -> list:
        g = self.lngam(x)
        return [
            log(x[i]) + g[i] + self.lnpsat(i, T) + self.v[i] * (P - self.Pr) / (self.R * T)
            for i in range(2)
        ]

    def lnfV(self, T: Any, P: Any, y: list) -> list:
        return [log(y[i]) + log(P) for i in range(2)]

    def hV(self, T: Any, y: list) -> Any:  # J/mol, ELEMENTAL-ref-v1, anchor ig datum 0
        return sum(y[i] * self.cp[i] * (T - self.T0) for i in range(2))

    def hL(self, T: Any, P: Any, x: list) -> Any:
        return sum(
            x[i] * (self.cp[i] * (T - self.T0) - self.L[i] + self.v[i] * (P - self.Pr))
            for i in range(2)
        )

    def Mmix(self, x: list) -> Any:
        return sum(x[i] * self.M[i] for i in range(2))

    def rhoL(self, x: list) -> Any:
        return self.Mmix(x) / sum(x[i] * self.v[i] for i in range(2))

    def x_lle(self) -> Any:
        # symmetric Margules: ln(x/(1-x)) = A(2x - 1), the A-poor root
        return findroot(lambda x: log(x / (1 - x)) - self.A * (2 * x - 1), mpf("0.17"))

    def tm_vapour(self, T: Any, P: Any, lnf_ref: list) -> Any:
        # ideal-gas trial: unique stationary point W_i = f_i/P, tm* = 1 - sum W
        return 1 - sum(exp(lf) / P for lf in lnf_ref)

    def tm_liquid_min(self, T: Any, P: Any, lnf_ref: list, z: list) -> tuple[Any, Any]:
        """Non-trivial minimum of Michelsen's tm* over liquid trials (binary, by scan + Newton)."""
        d = [lf - log(P) for lf in lnf_ref]

        def lnphi(w: Any) -> list:
            x = [w, 1 - w]
            return [lf - log(xi) - log(P) for lf, xi in zip(self.lnfL(T, P, x), x, strict=False)]

        def g(w: Any) -> Any:
            lp = lnphi(w)
            return (d[0] - lp[0]) - (d[1] - lp[1]) - log(w / (1 - w))

        return _binary_tm_min(g, lambda w: sum(exp(d[i] - lnphi(w)[i]) for i in range(2)), z[0])


def bracket_root(g: Callable, a: Any, b: Any) -> Any:
    """Bisection inside [a, b] (g changes sign) to the working precision; real by construction."""
    ga = g(a)
    for _ in range(mp.prec + 8):
        m = (a + b) / 2
        if m == a or m == b:
            break
        gm = g(m)
        if gm == 0:
            return m
        if (gm < 0) == (ga < 0):
            a, ga = m, gm
        else:
            b = m
    return (a + b) / 2


def _binary_tm_min(g: Callable, sumW: Callable, z0: Any, n: int = 400) -> tuple[Any, Any]:
    ws = [mpf(k) / n for k in range(1, n)]
    ws = (
        [mpf("1e-12"), mpf("1e-8"), mpf("1e-5")]
        + ws
        + [1 - mpf("1e-5"), 1 - mpf("1e-8"), 1 - mpf("1e-12")]
    )
    roots = []
    gv = [g(w) for w in ws]
    for k in range(len(ws) - 1):
        if gv[k] == 0 or gv[k] * gv[k + 1] < 0:
            roots.append(bracket_root(g, ws[k], ws[k + 1]))
    best = None
    for r in roots:
        if abs(r - z0) <= mpf("1e-6"):
            continue  # trivial
        tm = 1 - sumW(r)
        if best is None or tm < best[0]:
            best = (tm, r)
    return best if best is not None else (None, None)  # every liquid stationary point is trivial


# ------------------------------------------------------------------------------------------------
# System PR
# ------------------------------------------------------------------------------------------------
class PR:
    def __init__(self, c: dict[str, Any], comps: tuple[str, ...]):
        self.R, self.T0 = c["R"], c["T0"]
        p = c["PR"]
        self.comps = comps
        self.Tc = [p["T_c"][n] for n in comps]
        self.Pc = [p["P_c"][n] for n in comps]
        self.w = [p["omega"][n] for n in comps]
        self.M = [p["M"][n] for n in comps]
        self.cp = [p["cp_ig_b0"][n] * self.R for n in comps]
        k0, k1, k2 = p["kap"]
        self.m = [k0 + k1 * w - k2 * w**2 for w in self.w]
        self.ac = [
            p["OA"] * self.R**2 * Tc**2 / Pc for Tc, Pc in zip(self.Tc, self.Pc, strict=False)
        ]
        self.b = [p["OB"] * self.R * Tc / Pc for Tc, Pc in zip(self.Tc, self.Pc, strict=False)]
        nc = len(comps)
        self.k = [[mpf(0)] * nc for _ in range(nc)]
        for key, val in p["kij"].items():
            a, b = key.split("|")
            if a in comps and b in comps:
                i, j = comps.index(a), comps.index(b)
                self.k[i][j] = self.k[j][i] = val
        self.n = nc

    def a_i(self, T: Any) -> tuple[list, list]:
        a, da = [], []
        for i in range(self.n):
            s = 1 + self.m[i] * (1 - sqrt(T / self.Tc[i]))
            a.append(self.ac[i] * s**2)
            da.append(-self.ac[i] * s * self.m[i] / sqrt(T * self.Tc[i]))
        return a, da

    def mix(self, T: Any, x: list) -> tuple:
        a, da = self.a_i(T)
        n = self.n
        aij = [[(1 - self.k[i][j]) * sqrt(a[i] * a[j]) for j in range(n)] for i in range(n)]
        daij = [
            [
                (1 - self.k[i][j]) * (da[i] * a[j] + a[i] * da[j]) / (2 * sqrt(a[i] * a[j]))
                for j in range(n)
            ]
            for i in range(n)
        ]
        am = sum(x[i] * x[j] * aij[i][j] for i in range(n) for j in range(n))
        dam = sum(x[i] * x[j] * daij[i][j] for i in range(n) for j in range(n))
        bm = sum(x[i] * self.b[i] for i in range(n))
        return aij, am, dam, bm

    def Zroots(self, T: Any, P: Any, x: list) -> tuple[list, tuple]:
        aij, am, dam, bm = self.mix(T, x)
        A, B = am * P / (self.R * T) ** 2, bm * P / (self.R * T)
        rr = polyroots(
            [1, -(1 - B), A - 3 * B**2 - 2 * B, -(A * B - B**2 - B**3)],
            maxsteps=400,
            extraprec=2 * mp.dps,
        )
        Z = sorted(
            mp.re(r) for r in rr if abs(mp.im(r)) < mpf(10) ** (-mp.dps // 3) and mp.re(r) > B
        )
        return Z, (aij, am, dam, bm, A, B)

    def gres(self, Z: Any, A: Any, B: Any) -> Any:
        s2 = sqrt(2)
        return Z - 1 - log(Z - B) - A / (2 * s2 * B) * log((Z + (1 + s2) * B) / (Z + (1 - s2) * B))

    def root(self, T: Any, P: Any, x: list, which: str) -> tuple:
        Z, aux = self.Zroots(T, P, x)
        claim(len(Z) >= 1, "no admissible PR root")
        if which == "liquid":
            z = Z[0]
        elif which == "vapour":
            z = Z[-1]
        else:  # minimum Gibbs
            z = min(Z, key=lambda q: self.gres(q, aux[4], aux[5]))
        return z, aux, len(Z)

    def lnphi(self, T: Any, P: Any, x: list, which: str) -> list:
        Z, (aij, am, dam, bm, A, B), _ = self.root(T, P, x, which)
        s2 = sqrt(2)
        out = []
        for i in range(self.n):
            sa = sum(x[j] * aij[i][j] for j in range(self.n))
            out.append(
                self.b[i] / bm * (Z - 1)
                - log(Z - B)
                - A
                / (2 * s2 * B)
                * (2 * sa / am - self.b[i] / bm)
                * log((Z + (1 + s2) * B) / (Z + (1 - s2) * B))
            )
        return out

    def lnf(self, T: Any, P: Any, x: list, which: str) -> list:
        return [log(x[i]) + lp + log(P) for i, lp in enumerate(self.lnphi(T, P, x, which))]

    def h(self, T: Any, P: Any, x: list, which: str) -> Any:
        Z, (aij, am, dam, bm, A, B), _ = self.root(T, P, x, which)
        s2 = sqrt(2)
        hres = self.R * T * (Z - 1) + (T * dam - am) / (2 * s2 * bm) * log(
            (Z + (1 + s2) * B) / (Z + (1 - s2) * B)
        )
        return sum(x[i] * self.cp[i] * (T - self.T0) for i in range(self.n)) + hres

    def vol(self, T: Any, P: Any, x: list, which: str) -> Any:
        Z = self.root(T, P, x, which)[0]
        return Z * self.R * T / P

    def rho(self, T: Any, P: Any, x: list, which: str) -> Any:
        return sum(x[i] * self.M[i] for i in range(self.n)) / self.vol(T, P, x, which)

    def pip(self, T: Any, P: Any, x: list, which: str) -> Any:
        """Venkatarathnam-Oellrich phase identification parameter (q* = 1; > 1 liquid-like)."""
        aij, am, dam, bm = self.mix(T, x)
        v = self.vol(T, P, x, which)
        R, b = self.R, bm
        Dn = v**2 + 2 * b * v - b**2
        Pv = -R * T / (v - b) ** 2 + am * (2 * v + 2 * b) / Dn**2
        Pvv = 2 * R * T / (v - b) ** 3 + am * (2 / Dn**2 - 2 * (2 * v + 2 * b) ** 2 / Dn**3)
        PT = R / (v - b) - dam / Dn
        PTv = -R / (v - b) ** 2 + dam * (2 * v + 2 * b) / Dn**2
        return v * (PTv / PT - Pvv / Pv)

    def vapour_trial(self, T: Any, P: Any, x_ref: list) -> Any:
        """Michelsen's vapour-like stationary point by successive substitution on the vapour root.

        Returns tm* = 1 - sum W (> 0: no vapour-like witness)."""
        d = [log(x_ref[i]) + lp for i, lp in enumerate(self.lnphi(T, P, x_ref, "liquid"))]
        W = [exp(d[i]) for i in range(self.n)]
        for _ in range(400):
            s = sum(W)
            lp = self.lnphi(T, P, [wi / s for wi in W], "vapour")
            Wn = [exp(d[i] - lp[i]) for i in range(self.n)]
            if max(abs(Wn[i] - W[i]) for i in range(self.n)) < mpf(10) ** (-mp.dps + 8):
                W = Wn
                break
            W = Wn
        return 1 - sum(W)


def lle_pr(pr: PR, T: Any, P: Any, g1: Any, g2: Any) -> tuple[Any, Any]:
    """Binary LLE on PR: returns (x_0 in phase 1, x_1 in phase 2), phase 1 poor in comp 0.

    Variables: u = ln x_0^(1), v = ln x_1^(2) (both traces)."""

    def F(u: Any, v: Any) -> tuple:
        x1 = [exp(u), 1 - exp(u)]
        x2 = [1 - exp(v), exp(v)]
        f1, f2 = pr.lnf(T, P, x1, "liquid"), pr.lnf(T, P, x2, "liquid")
        return (f1[0] - f2[0], f1[1] - f2[1])

    u, v = findroot(F, (log(g1), log(g2)))
    return exp(u), exp(v)


def vlle_pr(pr: PR, P: Any, guess: tuple) -> dict[str, Any]:
    """Binary three-phase point at fixed P: (T, x_W^L1, x_H^L2, y_W)."""

    def F(T: Any, u: Any, v: Any, y: Any) -> tuple:
        x1, x2, yy = [exp(u), 1 - exp(u)], [1 - exp(v), exp(v)], [y, 1 - y]
        f1, f2, fv = (
            pr.lnf(T, P, x1, "liquid"),
            pr.lnf(T, P, x2, "liquid"),
            pr.lnf(T, P, yy, "vapour"),
        )
        return (f1[0] - f2[0], f1[1] - f2[1], f1[0] - fv[0], f1[1] - fv[1])

    T, u, v, y = findroot(F, (guess[0], log(guess[1]), log(guess[2]), guess[3]))
    return {"T": T, "xW_L1": exp(u), "xH_L2": exp(v), "yW": y}


def s(x: Any) -> str:
    return mp.nstr(x, DIGITS, strip_zeros=False, min_fixed=-5, max_fixed=8)


# ------------------------------------------------------------------------------------------------
# The chain
# ------------------------------------------------------------------------------------------------
def compute() -> dict[str, Any]:  # noqa: C901 - one linear chain, kept in one place on purpose
    c = setup()
    R = c["R"]
    mg = MG(c)
    out: dict[str, Any] = {}
    claims: list[str] = []

    def ok(cond: bool, text: str) -> None:
        claim(cond, text)
        claims.append(text)

    # ---------------- MG: LLE (T- and P-independent) ----------------
    xI = mg.x_lle()
    xII = 1 - xI
    ok(abs(xI - mpf("0.170715")) < mpf("1e-6"), "MG LLE root agrees with Q5.A6's binodal 0.170715")
    xa, xb = [xI, 1 - xI], [xII, 1 - xII]
    actA = exp(mg.lnfL(mpf(300), mg.Pr, xa)[0] - mg.lnpsat(0, mpf(300)))
    actB = exp(mg.lnfL(mpf(300), mg.Pr, xa)[1] - mg.lnpsat(1, mpf(300)))
    ok(abs(actA - actB) < mpf(10) ** (-40), "MG: a_A = a_B on the binodal (symmetric Margules)")
    out["MG_LLE"] = {
        "xA_I": s(xI),
        "xA_II": s(xII),
        "activity": s(actA),
        "rho_I": s(mg.rhoL(xa)),
        "rho_II": s(mg.rhoL(xb)),
    }
    ok(mg.rhoL(xa) > mg.rhoL(xb) * (1 + mpf("1e-2")), "MG: the A-poor liquid is denser by > 1 %")

    def mg_state(T: Any, P: Any, z: list) -> dict[str, Any]:
        lf = mg.lnfL(T, P, z)
        tmv = mg.tm_vapour(T, P, lf)
        tml, wl = mg.tm_liquid_min(T, P, lf, z)
        return {"tmV": tmv, "tmL": tml, "wL": wl}

    # MG-LL: TP 300 K, 1e5 Pa, z_A = 0.4 (two liquids)
    T, P, z = D("300"), D("100000"), [D("0.4"), 1 - D("0.4")]
    bII = (z[0] - xI) / (xII - xI)
    st = mg_state(T, P, xa)
    ok(st["tmV"] > mpf("1e-3"), "MG-LL: vapour stationary point tm* > 1e-3 (no vapour)")
    feed = mg_state(T, P, z)
    ok(feed["tmL"] < mpf("-1e-6"), "MG-LL feed z_A = 0.4 fails as one liquid with |tm*| >= 1e-6")
    hLL = (1 - bII) * mg.hL(T, P, xa) + bII * mg.hL(T, P, xb)
    out["MG_LL"] = {
        "T": s(T),
        "P": s(P),
        "zA": s(z[0]),
        "beta_I": s(1 - bII),
        "beta_II": s(bII),
        "tmV_at_LL": s(st["tmV"]),
        "tm_min_feed_as_liquid": s(feed["tmL"]),
        "tm_min_feed_W_A": s(feed["wL"]),
        "h_molar": s(hLL),
    }

    # MG-L1: stable liquid, TP 300 K, 1e5 Pa, z_A = 0.1
    z1 = [D("0.1"), 1 - D("0.1")]
    st1 = mg_state(T, P, z1)
    ok(
        st1["tmL"] is None and st1["tmV"] > mpf("1e-3"),
        "MG-L1 z_A = 0.1: every liquid trial trivial, vapour tm* > 1e-3",
    )
    out["MG_L1"] = {
        "T": s(T),
        "P": s(P),
        "zA": s(z1[0]),
        "liquid_trials": "all trivial",
        "tmV": s(st1["tmV"]),
    }

    # ---------------- MG: E-F5-10 bubble (PBETA), dew (TBETA), TV ----------------
    zv = [D("0.1"), 1 - D("0.1")]
    Pb = D("150000")
    Tbub = findroot(lambda T: sum(exp(lf) for lf in mg.lnfL(T, Pb, zv)) - Pb, mpf(350))
    ybub = [exp(lf) / Pb for lf in mg.lnfL(Tbub, Pb, zv)]
    stb = mg_state(Tbub, Pb, zv)
    ok(stb["tmL"] is None or stb["tmL"] > mpf("1e-6"), "MG bubble liquid is LL-stable")
    noPoy = findroot(
        lambda T: sum(
            exp(lf - mg.v[i] * (Pb - mg.Pr) / (R * T)) for i, lf in enumerate(mg.lnfL(T, Pb, zv))
        )
        - Pb,
        mpf(350),
    )
    ok(
        abs(noPoy / Tbub - 1) > mpf("1e-5"),
        "PBETA mutation: dropping the Poynting term moves T by > 1e-5 relative",
    )
    out["MG_PBETA"] = {
        "P": s(Pb),
        "zA": s(zv[0]),
        "T": s(Tbub),
        "yA": s(ybub[0]),
        "mutation_T_without_poynting": s(noPoy),
        "h_molar_liquid": s(mg.hL(Tbub, Pb, zv)),
    }

    Td = D("370")

    def dewF(P: Any, xA: Any) -> tuple:
        x = [xA, 1 - xA]
        lf = mg.lnfL(Td, P, x)
        return (lf[0] - log(zv[0] * P), lf[1] - log(zv[1] * P))

    Pdew, xdew = findroot(dewF, (mpf(90000), mpf("0.02")))
    ok(xdew < xI - mpf("1e-2"), "MG dew liquid lies outside the binodal")
    out["MG_TBETA"] = {
        "T": s(Td),
        "zA": s(zv[0]),
        "P": s(Pdew),
        "xA": s(xdew),
        "h_molar_vapour": s(mg.hV(Td, zv)),
    }

    # TV: T = 365 K, z_A = 0.1, n = 1 mol, V the double nearest the beta_V = 0.4 design value
    Tv, n = D("365"), mpf(1)

    def vlP(P: Any, T: Any, z: list) -> tuple:
        def F(xA: Any, yA: Any, bv: Any) -> tuple:
            x, y = [xA, 1 - xA], [yA, 1 - yA]
            lf = mg.lnfL(T, P, x)
            return (lf[0] - log(y[0] * P), lf[1] - log(y[1] * P), bv * yA + (1 - bv) * xA - z[0])

        return findroot(F, (mpf("0.05"), mpf("0.3"), mpf("0.4")))

    def tv_design(P: Any) -> Any:
        return vlP(P, Tv, zv)[2] - mpf("0.4")

    Pdes = findroot(tv_design, mpf(130000))
    xA_, yA_, bv_ = vlP(Pdes, Tv, zv)
    Vdes = n * (bv_ * R * Tv / Pdes + (1 - bv_) * (xA_ * mg.v[0] + (1 - xA_) * mg.v[1]))
    V = mpf(float(Vdes))

    def tvF(P: Any) -> Any:
        xA, yA, bv = vlP(P, Tv, zv)
        return n * (bv * R * Tv / P + (1 - bv) * (xA * mg.v[0] + (1 - xA) * mg.v[1])) - V

    Ptv = findroot(tvF, Pdes)
    xA_, yA_, bv_ = vlP(Ptv, Tv, zv)
    ok(
        Tbub < Tv < Td + 20 and xA_ < xI - mpf("1e-2"),
        "TV state: VL with its liquid outside the binodal",
    )
    out["MG_TV"] = {
        "T": s(Tv),
        "zA": s(zv[0]),
        "n": "1",
        "V": repr(float(V)),
        "P": s(Ptv),
        "xA": s(xA_),
        "yA": s(yA_),
        "beta_V": s(bv_),
    }

    # ---------------- MG: VLLE at fixed P (pi = C + 1), PH points, sweep ----------------
    P3 = D("120000")
    T3 = findroot(lambda T: sum(exp(lf) for lf in mg.lnfL(T, P3, xa)) - P3, mpf(330))
    y3 = [exp(lf) / P3 for lf in mg.lnfL(T3, P3, xa)]
    f2 = mg.lnfL(T3, P3, xb)
    ok(
        max(abs(f2[i] - mg.lnfL(T3, P3, xa)[i]) for i in range(2)) < mpf(10) ** (-40),
        "MG VLLE: equal fugacities",
    )
    ok(
        xI + mpf("0.05") < y3[0] < xII - mpf("0.05"),
        "MG VLLE: heteroazeotrope, y_A strictly between the liquids",
    )
    z3 = [D("0.5"), 1 - D("0.5")]
    # lower end: LL lever, beta_V = 0
    bII3 = (z3[0] - xI) / (xII - xI)
    h_lo = (1 - bII3) * mg.hL(T3, P3, xa) + bII3 * mg.hL(T3, P3, xb)
    # upper end: the liquid on the far side of y from z vanishes
    if y3[0] > z3[0]:
        bv_hi = (z3[0] - xI) / (y3[0] - xI)
        h_hi = bv_hi * mg.hV(T3, y3) + (1 - bv_hi) * mg.hL(T3, P3, xa)
        vanish = "II"
    else:
        bv_hi = (xII - z3[0]) / (xII - y3[0])
        h_hi = bv_hi * mg.hV(T3, y3) + (1 - bv_hi) * mg.hL(T3, P3, xb)
        vanish = "I"
    Mz = mg.Mmix(z3)
    pts = {}
    for tag, f in (("third", mpf(1) / 3), ("two_thirds", mpf(2) / 3)):
        hm = h_lo + f * (h_hi - h_lo)
        hmass = mpf(float(hm / Mz))  # the double the test feeds as h_mass
        hmol = hmass * Mz
        # solve the 3-phase amounts at T3: z = bv y + bI xI + bII xII, h = bv hV + bI hI + bII hII
        hV, hI, hII = mg.hV(T3, y3), mg.hL(T3, P3, xa), mg.hL(T3, P3, xb)
        M = mp.matrix([[y3[0], xI, xII], [1, 1, 1], [hV, hI, hII]])
        sol = mp.lu_solve(M, mp.matrix([z3[0], 1, hmol]))
        ok(all(sol[k] > mpf("1e-2") for k in range(3)), f"MG VLLE {tag}: three amounts > 1e-2")
        pts[tag] = {
            "h_mass": repr(float(hmass)),
            "T": s(T3),
            "beta_V": s(sol[0]),
            "beta_LI": s(sol[1]),
            "beta_LII": s(sol[2]),
        }
    ok(
        abs(mp.mpf(pts["third"]["beta_V"]) - mp.mpf(pts["two_thirds"]["beta_V"])) > mpf("1e-3"),
        "Q1.A3: vapour amounts at 1/3 and 2/3 differ by > 1e-3 n",
    )
    # sweep (Q1.A4): from LL at 300 K to vapour 20 K above the dew point of z3
    h_start = mg.hL(D("300"), P3, xa) * (1 - bII3) + mg.hL(D("300"), P3, xb) * bII3

    def dew3(T: Any, xA: Any) -> tuple:
        x = [xA, 1 - xA]
        lf = mg.lnfL(T, P3, x)
        return (lf[0] - log(z3[0] * P3), lf[1] - log(z3[1] * P3))

    gx = mpf("0.9") if vanish == "I" else mpf("0.05")
    Tdew3, xdew3 = findroot(dew3, (T3 + 5, gx))
    ok(
        Tdew3 > T3 + 1 and (xdew3 > xII or xdew3 < xI),
        "MG z=0.5 dew liquid outside the binodal, above T3",
    )
    h_end = mg.hV(Tdew3 + 20, z3)
    step = (h_end - h_start) / 199
    ok((h_hi - h_lo) / step >= 3, "Q1.A4: the plateau holds at least 3 sweep points")
    ok(
        step / sum(z3[i] * mg.cp[i] for i in range(2)) > 1,
        "Q1.A4: a sweep step in the vapour exceeds 1 K",
    )
    out["MG_VLLE"] = {
        "P": s(P3),
        "T3": s(T3),
        "yA": s(y3[0]),
        "zA": s(z3[0]),
        "h_lo_molar": s(h_lo),
        "h_hi_molar": s(h_hi),
        "liquid_vanishing_at_h_hi": vanish,
        "beta_V_at_h_hi": s(bv_hi),
        "M_feed": s(Mz),
        "points": pts,
        "sweep": {
            "h_mass_start": s(h_start / Mz),
            "h_mass_end": s(h_end / Mz),
            "T_dew": s(Tdew3),
            "xA_dew": s(xdew3),
            "plateau_points": s((h_hi - h_lo) / step),
        },
    }

    # ---------------- MG: Q1.A7 near-pure PH point ----------------
    zn = [D("1e-7"), 1 - D("1e-7")]
    Pn = D("100000")
    Tbn = findroot(lambda T: sum(exp(lf) for lf in mg.lnfL(T, Pn, zn)) - Pn, mpf(360))

    def dewn(T: Any, xA: Any) -> tuple:
        lf = mg.lnfL(T, Pn, [xA, 1 - xA])
        return (lf[0] - log(zn[0] * Pn), lf[1] - log(zn[1] * Pn))

    Tdn, xdn = findroot(dewn, (Tbn, mpf("1e-9")))
    # mid-point in h between the saturated liquid and the saturated vapour
    hmid = (mg.hL(Tbn, Pn, zn) + mg.hV(Tdn, zn)) / 2
    Mn = mg.Mmix(zn)
    hmass_n = mpf(float(hmid / Mn))
    hm = hmass_n * Mn

    def phn(T: Any, xA: Any, yA: Any, bv: Any) -> tuple:
        x, y = [xA, 1 - xA], [yA, 1 - yA]
        lf = mg.lnfL(T, Pn, x)
        return (
            lf[0] - log(yA * Pn),
            lf[1] - log((1 - yA) * Pn),
            bv * yA + (1 - bv) * xA - zn[0],
            bv * mg.hV(T, y) + (1 - bv) * mg.hL(T, Pn, x) - hm,
        )

    Tn, xn, yn, bvn = findroot(phn, ((Tbn + Tdn) / 2, mpf("1e-8"), mpf("1e-6"), mpf("0.5")))
    ok(
        mpf("0.1") < bvn < mpf("0.9") and Tdn - Tbn > 0,
        "Q1.A7 near-pure point is two-phase, interior",
    )
    out["MG_NEARPURE"] = {
        "P": s(Pn),
        "zA": s(zn[0]),
        "h_mass": repr(float(hmass_n)),
        "T": s(Tn),
        "xA": s(xn),
        "yA": s(yn),
        "beta_V": s(bvn),
        "T_bubble": s(Tbn),
        "T_dew": s(Tdn),
    }

    # ---------------- MG: Q4.A3 relabel path (300 K, 1e5 Pa) ----------------
    out["MG_RELABEL_PATH"] = {
        "T": s(T),
        "P": s(P),
        "zA": ["0.5", "0.9", "0.5"],
        "expected": [
            "{LIQUID: xA_I, LIQUID.2: xA_II}",
            "{LIQUID: zA}",
            "{LIQUID: xA_I, LIQUID.2: xA_II}",
        ],
    }
    st9 = mg_state(T, P, [D("0.9"), 1 - D("0.9")])
    ok(
        (st9["tmL"] is None or st9["tmL"] > mpf("1e-6")) and st9["tmV"] > mpf("1e-3"),
        "relabel path: z_A = 0.9 is one stable liquid",
    )

    # ---------------- MG: Q5.A9 (c) VLE boundary path ----------------
    out["MG_VLE_BOUNDARY_PATH"] = {
        "P": s(Pb),
        "zA": s(zv[0]),
        "T_from": s(Tbub - 1),
        "T_to": s(Tbub + 1),
        "T_boundary": s(Tbub),
    }

    # ---------------- MG: registered feeds (Q5.A7) ----------------
    feeds = []
    for tag, (Tf, Pf, zA) in {
        "F1_liquid_stable": ("300", "100000", "0.1"),
        "F2_liquid_splits": ("300", "100000", "0.4"),
        "F3_liquid_splits_near_binodal": ("300", "100000", "0.2"),
        "F4_liquid_boils": ("380", "100000", "0.1"),
        "F5_liquid_stable_far_side": ("300", "100000", "0.9"),
    }.items():
        Tf_, Pf_, zz = D(Tf), D(Pf), [D(zA), 1 - D(zA)]
        sf = mg_state(Tf_, Pf_, zz)
        tmin = sf["tmV"] if sf["tmL"] is None else min(sf["tmV"], sf["tmL"])
        ok(
            not (mpf("1e-9") <= abs(tmin) <= mpf("1e-7")),
            f"Q5.A7: {tag} |tm*_min| outside [1e-9, 1e-7]",
        )
        feeds.append(
            {
                "id": tag,
                "T": Tf,
                "P": Pf,
                "zA": zA,
                "reference_phase": "LIQUID",
                "tmV": s(sf["tmV"]),
                "tmL_min": "all trivial" if sf["tmL"] is None else s(sf["tmL"]),
                "W_A_liquid": "none" if sf["wL"] is None else s(sf["wL"]),
                "tm_min": s(tmin),
                "result": "fail" if tmin < -mpf("1e-8") else "pass",
            }
        )
    ok(
        [f["result"] for f in feeds] == ["pass", "fail", "fail", "fail", "pass"],
        "Q5.A7 classification as designed",
    )
    out["MG_FEEDS"] = feeds

    # ---------------- PR: water / n-hexane ----------------
    pr = PR(c, ("W", "H"))
    T, P = D("300"), D("500000")
    xW1, xH2 = lle_pr(pr, T, P, mpf("4e-4"), mpf("1e-21"))
    L1, L2 = [xW1, 1 - xW1], [1 - xH2, xH2]
    tmv = min(pr.vapour_trial(T, P, L1), pr.vapour_trial(T, P, L2))
    ok(tmv > mpf("1e-2"), "PR-LL300: no vapour-like witness (tm* > 1e-2)")
    ok(
        xH2 > mpf("1e-300") and xH2 < mpf("1e-15"),
        "PR-LL300: aqueous hexane is a trace far below 1e-8",
    )
    pip1, pip2 = pr.pip(T, P, L1, "liquid"), pr.pip(T, P, L2, "liquid")
    ok(pip1 > mpf("1.1") and pip2 > mpf("1.1"), "PR-LL300: both phases liquid-like by Pi > 1.1")
    r1, r2 = pr.rho(T, P, L1, "liquid"), pr.rho(T, P, L2, "liquid")
    ok(r2 > r1 * mpf("1.1"), "PR-LL300: aqueous phase denser by > 10 %")
    zf = [D("0.5"), 1 - D("0.5")]
    b2 = (zf[0] - xW1) / ((1 - xH2) - xW1)
    out["PR_LL300"] = {
        "T": s(T),
        "P": s(P),
        "zW": s(zf[0]),
        "xW_L1": s(xW1),
        "xH_L2": s(xH2),
        "ln_xH_L2": s(log(xH2)),
        "beta_L1": s(1 - b2),
        "beta_L2": s(b2),
        "rho_L1": s(r1),
        "rho_L2": s(r2),
        "Pi_L1": s(pip1),
        "Pi_L2": s(pip2),
        "tmV": s(tmv),
        "h_molar_L1": s(pr.h(T, P, L1, "liquid")),
        "h_molar_L2": s(pr.h(T, P, L2, "liquid")),
    }

    # PR: VLLE at 101325 Pa and the decanter case
    Pd = D("101325")
    v3 = vlle_pr(pr, Pd, (mpf(335), mpf("1e-3"), mpf("1e-20"), mpf("0.2")))
    T3, xW1, xH2, yW = v3["T"], v3["xW_L1"], v3["xH_L2"], v3["yW"]
    L1, L2, Vy = [xW1, 1 - xW1], [1 - xH2, xH2], [yW, 1 - yW]
    for nm, x, wh in (("L1", L1, "liquid"), ("L2", L2, "liquid"), ("V", Vy, "vapour")):
        nroots = pr.root(T3, Pd, x, wh)[2]
        ok(
            pr.root(T3, Pd, x, "gibbs")[0] == pr.root(T3, Pd, x, wh)[0],
            f"PR VLLE: {nm} sits on its min-Gibbs root",
        )
        del nroots
    pV, pL1, pL2 = (
        pr.pip(T3, Pd, Vy, "vapour"),
        pr.pip(T3, Pd, L1, "liquid"),
        pr.pip(T3, Pd, L2, "liquid"),
    )
    ok(
        pV < mpf("0.99") and pL1 > mpf("1.1") and pL2 > mpf("1.1"),
        "PR VLLE: characters V, L, L with |Pi - 1| >= 1e-2 (1e3 x the 10 tau_char band)",
    )
    rV, rL1, rL2 = (
        pr.rho(T3, Pd, Vy, "vapour"),
        pr.rho(T3, Pd, L1, "liquid"),
        pr.rho(T3, Pd, L2, "liquid"),
    )
    ok(rV < rL1 / 10 and rL2 > rL1 * mpf("1.1"), "PR VLLE: densities V << L1 < L2")
    ok(xW1 < yW < 1 - xH2, "PR VLLE: heteroazeotrope")
    hV3, hL13, hL23 = (
        pr.h(T3, Pd, Vy, "vapour"),
        pr.h(T3, Pd, L1, "liquid"),
        pr.h(T3, Pd, L2, "liquid"),
    )
    out["PR_VLLE"] = {
        "P": s(Pd),
        "T3": s(T3),
        "xW_L1": s(xW1),
        "xH_L2": s(xH2),
        "ln_xH_L2": s(log(xH2)),
        "yW": s(yW),
        "rho_V": s(rV),
        "rho_L1": s(rL1),
        "rho_L2": s(rL2),
        "Pi_V": s(pV),
        "Pi_L1": s(pL1),
        "Pi_L2": s(pL2),
        "h_molar_V": s(hV3),
        "h_molar_L1": s(hL13),
        "h_molar_L2": s(hL23),
    }

    # decanter: feed 40 mol/s W + 60 mol/s H at 300 K, 101325 Pa; duty for beta_V = 0.2 (design)
    nW, nH = D("40"), D("60")
    ntot = nW + nH
    zd = [nW / ntot, nH / ntot]
    Tf = D("300")
    a1, a2 = lle_pr(pr, Tf, Pd, mpf("4e-4"), mpf("1e-21"))
    F1, F2 = [a1, 1 - a1], [1 - a2, a2]
    ok(
        min(pr.vapour_trial(Tf, Pd, F1), pr.vapour_trial(Tf, Pd, F2)) > mpf("1e-2"),
        "decanter feed: LL, no vapour",
    )
    bF2 = (zd[0] - a1) / ((1 - a2) - a1)
    Hfeed = ntot * ((1 - bF2) * pr.h(Tf, Pd, F1, "liquid") + bF2 * pr.h(Tf, Pd, F2, "liquid"))
    Mw = [pr.M[0], pr.M[1]]
    mdot = nW * Mw[0] + nH * Mw[1]
    Mt = mp.matrix([[yW, xW1, 1 - xH2], [1, 1, 1], [hV3, hL13, hL23]])

    def drum(H: Any) -> Any:
        return mp.lu_solve(Mt, mp.matrix([nW, ntot, H]))

    # design: n_V = 0.2 n
    nV = mpf("0.2") * ntot
    nL2 = (nW - nV * yW - (ntot - nV) * xW1) / ((1 - xH2) - xW1)
    Hdes = nV * hV3 + (ntot - nV - nL2) * hL13 + nL2 * hL23
    Q = mpf(float(Hdes - Hfeed))
    amts = drum(Hfeed + Q)
    ok(all(amts[k] > mpf(1) for k in range(3)), "decanter: three outlets each > 1 mol/s")
    out_ports = {}
    for port, k, x, hh in (("vapor", 0, Vy, hV3), ("light", 1, L1, hL13), ("heavy", 2, L2, hL23)):
        mport = amts[k] * (x[0] * Mw[0] + x[1] * Mw[1])
        out_ports[port] = {
            "n_W": s(amts[k] * x[0]),
            "n_H": s(amts[k] * x[1]),
            "n_total": s(amts[k]),
            "m_dot": s(mport),
            "h_mass": s(amts[k] * hh / mport),
            "T": s(T3),
            "P": s(Pd),
        }
    hs = [mpf(out_ports[p]["h_mass"]) for p in ("vapor", "light", "heavy")]
    ns = [amts[k] for k in range(3)]
    ok(
        min(abs(hs[i] - hs[j]) for i in range(3) for j in range(i)) > 1000
        and min(abs(ns[i] - ns[j]) for i in range(3) for j in range(i)) > 1,
        "decanter: outlet h_mass pairwise > 1e3 J/kg apart and n_total pairwise > 1 mol/s apart"
        " (a permuted port is caught)",
    )
    dndH = mp.lu_solve(
        Mt, mp.matrix([0, 0, 1])
    )  # mol/J: outlet amounts per unit drum enthalpy error
    hD = (Hfeed + Q) / mdot
    out["PR_DECANTER"] = {
        "feed": {
            "n_W": "40",
            "n_H": "60",
            "T": "300",
            "P": "101325",
            "m_dot": s(mdot),
            "h_mass": s(Hfeed / mdot),
            "xW_L1": s(a1),
            "xH_L2": s(a2),
            "beta_L2": s(bF2),
        },
        "Q_spec": repr(float(Q)),
        "drum": {"T": s(T3), "P": s(Pd), "h_mass": s(hD)},
        "outlets": out_ports,
        "dn_dH_mol_per_J": {"vapor": s(dndH[0]), "light": s(dndH[1]), "heavy": s(dndH[2])},
        "mutations": {
            "light_heavy_swapped_rho_order": "rho_light < rho_heavy by "
            + mp.nstr((rL2 - rL1) / rL1, 6)
        },
    }
    # a T specification on the drum at pi = C + 1 is degenerate (claim used by DEC assertions)
    ok(abs(sum(amts[k] for k in range(3)) - ntot) < mpf(10) ** (-40), "decanter: amounts close")

    # PR: E-F6-10 (e) state is PR_LL300 (std.flash at 300 K, 5 bar)
    # PR: LLE boundary path (Q5.A9 (c)): z_W = 1e-3 at 5e5 Pa, boundary T where x_W^L1(T) = 1e-3
    P5, zb = D("500000"), D("0.001")

    def bnd(T: Any) -> Any:
        return lle_pr(pr, T, P5, mpf("8e-4"), mpf("1e-20"))[0] - zb

    Tbd = findroot(bnd, mpf(320), tol=mpf(10) ** (-2 * mp.dps // 3))
    ok(D("300") < Tbd < D("400"), "PR LLE boundary between 300 K and 400 K")
    ok(pr.vapour_trial(Tbd, P5, [zb, 1 - zb]) > mpf("1e-2"), "PR LLE boundary: no vapour")
    out["PR_LLE_BOUNDARY_PATH"] = {
        "P": s(P5),
        "zW": s(zb),
        "T_boundary": s(Tbd),
        "T_from": s(Tbd - 2),
        "T_to": s(Tbd + 2),
    }

    # PR: pure-W saturation at 101325 Pa (Q4.A8, Q5.A10 (a) sanity)
    pw = PR(c, ("W",))
    Ts = findroot(
        lambda T: pw.lnphi(T, Pd, [mpf(1)], "liquid")[0] - pw.lnphi(T, Pd, [mpf(1)], "vapour")[0],
        mpf(373),
    )
    out["PR_WATER_SAT"] = {
        "P": s(Pd),
        "T_sat": s(Ts),
        "h_V": s(pw.h(Ts, Pd, [mpf(1)], "vapour")),
        "h_L": s(pw.h(Ts, Pd, [mpf(1)], "liquid")),
    }

    # ---------------- PR: heavy-oil / water density inversion (E-F6-10 (b)) ----------------
    po = PR(c, ("W", "HO"))
    P5 = D("500000")
    inv = {}
    for tag, Ts_ in (("T_a", D("300")), ("T_b", D("360"))):
        u1, u2 = lle_pr(po, Ts_, P5, mpf("1e-12"), mpf("1e-20"))  # phase 1: oil-rich (W poor)
        O, Wq = [u1, 1 - u1], [1 - u2, u2]
        ok(
            min(po.vapour_trial(Ts_, P5, O), po.vapour_trial(Ts_, P5, Wq)) > mpf("1e-2"),
            f"inversion {tag}: no vapour",
        )
        ro, rw = po.rho(Ts_, P5, O, "liquid"), po.rho(Ts_, P5, Wq, "liquid")
        inv[tag] = {
            "T": s(Ts_),
            "xW_oil": s(u1),
            "xHO_aq": s(u2),
            "rho_oil": s(ro),
            "rho_aq": s(rw),
            "dln_rho": s(log(ro) - log(rw)),
            "Pi_oil": s(po.pip(Ts_, P5, O, "liquid")),
            "Pi_aq": s(po.pip(Ts_, P5, Wq, "liquid")),
        }
        ok(abs(log(ro) - log(rw)) > mpf("1e-3"), f"inversion {tag}: |dln rho| > 1e-3 (no flag)")
    ok(
        mpf(inv["T_a"]["dln_rho"]) < 0 < mpf(inv["T_b"]["dln_rho"]),
        "inversion: oil lighter at T_a, heavier at T_b",
    )

    def dl(T: Any) -> Any:
        u1, u2 = lle_pr(po, T, P5, mpf("1e-12"), mpf("1e-20"))
        return log(po.rho(T, P5, [u1, 1 - u1], "liquid")) - log(
            po.rho(T, P5, [1 - u2, u2], "liquid")
        )

    Tx = bracket_root(dl, D("300"), D("360"))
    Txd = mpf(float(Tx))
    ok(
        abs(dl(Txd)) < mpf("1e-12"),
        "inversion: at the double nearest T_x the densities tie within 1e-12",
    )
    inv["T_x"] = s(Tx)
    inv["T_x_double"] = repr(float(Tx))
    inv["P"] = s(P5)
    inv["z"] = {"W": "0.5", "HO": "0.5"}
    out["PR_INVERSION"] = inv

    # ---------------- SL: Q8.A5 solute disappearance on a dilution path ----------------
    sl = {k: D(v) for k, v in INPUTS["SL"].items() if k != "components"}
    lnxs = -sl["dh_fus"] / R * (1 / sl["T"] - 1 / sl["T_m"])
    xs = exp(lnxs)
    nWb = sl["n_S"] * (1 - xs) / xs
    ok(
        sl["n_SW_from"] < nWb < sl["n_SW_to"],
        "SL: the dilution path brackets the solid's disappearance",
    )

    def tmS(nW: Any) -> Any:  # one liquid holding all of S (the test past the boundary)
        return lnxs - log(sl["n_S"] / (sl["n_S"] + nW))

    ok(
        tmS(sl["n_SW_from"]) < -mpf("1e-6") and tmS(sl["n_SW_to"]) > mpf("1e-6"),
        "SL: tm_S changes sign on the path",
    )
    nW1 = sl["n_SW_from"]
    nSL1 = nW1 * xs / (1 - xs)
    out["SL_DILUTION"] = {
        "x_sat": s(xs),
        "ln_x_sat": s(lnxs),
        "n_SW_boundary": s(nWb),
        "at_from": {
            "n_SW": s(nW1),
            "n_solid": s(sl["n_S"] - nSL1),
            "n_S_liquid": s(nSL1),
            "tm_S_one_liquid": s(tmS(nW1)),
        },
        "tm_S_at_to": s(tmS(sl["n_SW_to"])),
    }

    out["claims"] = claims
    return out


def emit() -> bytes:
    mp.dps = 50
    doc = compute()
    mp.dps = 60
    hi = compute()
    mp.dps = 50

    def cmp(a: Any, b: Any, path: str) -> None:
        if isinstance(a, dict):
            for k in a:
                cmp(a[k], b[k], f"{path}.{k}")
        elif isinstance(a, list):
            for i, (p, q) in enumerate(zip(a, b, strict=False)):
                cmp(p, q, f"{path}[{i}]")
        elif isinstance(a, str):
            try:
                pa, pb = mpf(a), mpf(b)
            except (ValueError, TypeError):
                return
            claim(
                abs(pa - pb) <= mpf("1e-40") * max(1, abs(pa)),
                f"50/60-digit disagreement at {path}",
            )

    with mp.workdps(60):
        cmp(doc, hi, "")
    doc["claims"].append(
        "the 50- and 60-digit chains agree to 1e-40 relative on every emitted value"
    )
    full = {
        "schema": "x08-reference-v1",
        "source": (
            "docs/derivations/scripts/x08_reference.py"
            " (mpmath 50 digits; independent of openflowsheet)"
        ),
        "registration": "docs/derivations/X08-decanter-registration.md",
        "inputs": INPUTS,
        "values": doc,
    }
    return (json.dumps(full, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode()


def floor() -> int:
    """Measured evaluation floor: equilibrium residuals in 53-bit arithmetic at the registered
    values.

    Each phase pair's max |ln f_i^p - ln f_i^q| is evaluated with every operation rounded to a
    double's 53-bit significand at the reference compositions rounded to double. Fails if any
    exceeds 1e-12 (1e-4 of the 1e-8 composition bar mapped through d ln f / dx >= 1 at these
    states)."""
    ref = json.loads(OUT.read_bytes())["values"]
    worst = mpf(0)
    with mp.workprec(53):
        c = setup()
        mg, pr = MG(c), PR(c, ("W", "H"))
        q = lambda k: mpf(float(k))  # noqa: E731
        xI, xII = q(ref["MG_LLE"]["xA_I"]), q(ref["MG_LLE"]["xA_II"])
        a, b = (
            mg.lnfL(q("300"), q("100000"), [xI, 1 - xI]),
            mg.lnfL(q("300"), q("100000"), [xII, 1 - xII]),
        )
        rows = {"MG_LLE": max(abs(a[i] - b[i]) for i in range(2))}
        v = ref["PR_VLLE"]
        T3, P = q(v["T3"]), q(v["P"])
        L1, L2, V = (
            [q(v["xW_L1"]), 1 - q(v["xW_L1"])],
            [1 - q(v["xH_L2"]), q(v["xH_L2"])],
            [q(v["yW"]), 1 - q(v["yW"])],
        )
        f1, f2, fv = (
            pr.lnf(T3, P, L1, "liquid"),
            pr.lnf(T3, P, L2, "liquid"),
            pr.lnf(T3, P, V, "vapour"),
        )
        rows["PR_VLLE"] = max(max(abs(f1[i] - f2[i]), abs(f1[i] - fv[i])) for i in range(2))
        for k, r in rows.items():
            print(f"floor {k}: max |d ln f| = {mp.nstr(r, 3)}")
            worst = max(worst, r)
    ok = worst <= mpf("1e-12")
    print(
        f"x08_reference --floor {'PASS' if ok else 'FAIL'} worst {mp.nstr(worst, 3)} (limit 1e-12)"
    )
    return 0 if ok else 1


def main(argv: list[str]) -> int:
    if "--floor" in argv:
        return floor()
    try:
        data = emit()
    except Claim as exc:
        print(f"x08_reference FAIL claim: {exc}")
        return 1
    if "--check" in argv:
        same = OUT.exists() and OUT.read_bytes() == data
        claims = len(json.loads(data)["values"]["claims"])
        print(f"x08_reference --check {'PASS' if same else 'FAIL'} ({claims} claims)")
        return 0 if same else 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(data)
    print(f"x08_reference wrote {OUT.relative_to(ROOT)} ({len(data)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
