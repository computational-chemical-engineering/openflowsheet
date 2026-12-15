"""Reference values for `docs/derivations/VS1-certificate-checks.md` (LINE07-VS1).

What the verifier's certificate checks at a claimed state, on F5 (the X08 decanter, Peng-Robinson
`single`, W/H at 101 325 Pa) and on the registration's Margules system (MG, `split`): the shared
tangent plane at the three-phase drum, the target inside the enthalpy jump, the thermal premises of
the uniqueness argument, the responses of the negative controls (a wrong claimed T, a wrong lever,
a metastable claimed phase set, a stream with a wrong h) and the discrete flip threshold that makes
re-flashing a saturated stream from (P, h) ill-posed.

Independent of OpenFlowsheet: it reuses the 50-digit models of `x08_reference.py` (which imports
nothing of openflowsheet) and recomputes the X08 chain it needs from the same inputs, asserting
agreement with `benchmarks/x08/reference.json`. Every claim the derivation makes about these numbers
is asserted here; the script refuses to emit when one fails (rule 4). The chain is computed at 50
and 60 digits and must agree to 1e-30.

    PATH=<main>/.venv/bin:$PATH python docs/derivations/scripts/vs1_reference.py          # write
    PATH=<main>/.venv/bin:$PATH python docs/derivations/scripts/vs1_reference.py --check  # compare
"""

# ruff: noqa: N803, N806
# The derivation's physical symbols (T3, P, HD, Tm, M1, ...), as x08_reference.py's naming waiver.
from __future__ import annotations

import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))

import x08_reference as xr  # noqa: E402  (the registration's independent 50-digit models)
from mpmath import diff, exp, log, mp, mpf, sqrt  # noqa: E402

OUT = HERE / "vs1_reference.json"
X08 = ROOT / "benchmarks" / "x08" / "reference.json"
#: FL1's separately written chain for the same jump (docs/derivations/FL1-ph-flash-set-change.md).
FL1 = HERE / "fl1_reference.json"

#: X08-WO3's tau_E at F5 in W (docs/F6_DECISIONS.md A22; pinned in tests/x08/test_decanter.py).
TAU_E = 0.03513054025519541
TAU_TM = mpf("1e-8")  # ADR 0064 Q5: a witness iff tm* < -tau_tm
TAU_EQ = mpf("1e-10")  # ADR 0064 D1 / phase_check: the ln-fugacity row
TAU_BETA = mpf("1e-12")  # ADR 0064 D1: the removal rule
DELTAS_T = ("1e-4", "-1e-4")  # K, the wrong-T control
GRID = (mpf(-60), mpf("0.25"), 481)  # logit u = ln(w_W / w_H): start, step, count
BISECT = 140  # bisection steps on u (2^-140 * 0.25 < 1e-42)


def s(x: Any) -> str:
    return mp.nstr(x, 40, strip_zeros=False, min_fixed=-5, max_fixed=8)


# ------------------------------------------------------------------------------------------------
# The binary tangent-plane landscape on the minimum-Gibbs root (an exhaustive scan in logit)
# ------------------------------------------------------------------------------------------------
def landscape(lnphi: Callable[[list], list], d: list) -> list[tuple[Any, Any, Any]]:
    """Every stationary point of Michelsen's tm* found on the logit grid: (u, w_W, tm*).

    Stationarity in u = ln(W_W / W_H): g(u) = (d_W - ln phi_W(w)) - (d_H - ln phi_H(w)) - u = 0;
    there W_i = exp(d_i - ln phi_i(w)) and tm* = 1 - sum W. A sign change of g across a jump of the
    minimum-Gibbs root is no stationary point and is discarded (|g| at the bisected point
    > 1e-20)."""

    def at(u: Any) -> tuple[list, list]:
        w0 = 1 / (1 + exp(-u))
        w = [w0, 1 - w0]
        return w, lnphi(w)

    def g(u: Any) -> Any:
        _, lp = at(u)
        return (d[0] - lp[0]) - (d[1] - lp[1]) - u

    start, step, count = GRID
    us = [start + k * step for k in range(count)]
    gs = [g(u) for u in us]
    found = []
    for k in range(count - 1):
        if gs[k] == 0 or gs[k] * gs[k + 1] < 0:
            a, b, ga = us[k], us[k + 1], gs[k]
            for _ in range(BISECT):
                m = (a + b) / 2
                gm = g(m)
                if (gm < 0) == (ga < 0):
                    a, ga = m, gm
                else:
                    b = m
            u = (a + b) / 2
            if abs(g(u)) > mpf("1e-20"):
                continue  # a jump of the root, not a stationary point
            w, lp = at(u)
            tm = 1 - sum(exp(d[i] - lp[i]) for i in range(2))
            found.append((u, w[0], tm))
    return found


def logit(x: list) -> Any:
    return log(x[0] / x[1])


# ------------------------------------------------------------------------------------------------
# The chain
# ------------------------------------------------------------------------------------------------
def compute() -> dict[str, Any]:  # noqa: C901, PLR0915 - one linear chain, kept in one place on purpose
    claims: list[str] = []

    def ok(cond: Any, what: str) -> None:
        xr.claim(bool(cond), what)
        claims.append(what)

    ref = json.loads(X08.read_bytes())["values"]
    c = xr.setup()
    pr = xr.PR(c, ("W", "H"))
    mg = xr.MG(c)
    R = c["R"]
    P = xr.D("101325")
    out: dict[str, Any] = {}

    def lnphi_g(T: Any, Pp: Any) -> Callable[[list], list]:
        return lambda w: pr.lnphi(T, Pp, w, "gibbs")

    def dplane(T: Any, Pp: Any, x: list, root: str) -> list:
        return [log(x[i]) + lp for i, lp in enumerate(pr.lnphi(T, Pp, x, root))]

    # -- A. The F5 drum: the X08 chain recomputed (x08_reference.py, PR_VLLE and PR_DECANTER) --
    v3 = xr.vlle_pr(pr, P, (mpf(335), mpf("1e-3"), mpf("1e-20"), mpf("0.2")))
    T3, xW1, xH2, yW = v3["T"], v3["xW_L1"], v3["xH_L2"], v3["yW"]
    for key, val in (("T3", T3), ("xW_L1", xW1), ("xH_L2", xH2), ("yW", yW)):
        r = mpf(ref["PR_VLLE"][key])
        ok(abs(val - r) <= mpf("1e-40") * abs(r), f"drum: {key} reproduces x08 PR_VLLE to 1e-40")
    phases = {"V": ([yW, 1 - yW], "vapour"), "L1": ([xW1, 1 - xW1], "liquid"),
              "L2": ([1 - xH2, xH2], "liquid")}  # fmt: skip
    h = {p: pr.h(T3, P, x, rt) for p, (x, rt) in phases.items()}
    nW, nH = xr.D("40"), xr.D("60")
    ntot = nW + nH
    Tf = xr.D("300")
    a1, a2 = xr.lle_pr(pr, Tf, P, mpf("4e-4"), mpf("1e-21"))
    bF2 = (nW / ntot - a1) / ((1 - a2) - a1)
    Hfeed = ntot * (
        (1 - bF2) * pr.h(Tf, P, [a1, 1 - a1], "liquid") + bF2 * pr.h(Tf, P, [1 - a2, a2], "liquid")
    )
    nV0 = mpf("0.2") * ntot
    nL20 = (nW - nV0 * yW - (ntot - nV0) * xW1) / ((1 - xH2) - xW1)
    Q = mpf(float(nV0 * h["V"] + (ntot - nV0 - nL20) * h["L1"] + nL20 * h["L2"] - Hfeed))
    HD = Hfeed + Q
    Mt = mp.matrix([[yW, xW1, 1 - xH2], [1, 1, 1], [h["V"], h["L1"], h["L2"]]])
    amts = mp.lu_solve(Mt, mp.matrix([nW, ntot, HD]))
    n = {"V": amts[0], "L1": amts[1], "L2": amts[2]}
    for p, port in (("V", "vapor"), ("L1", "light"), ("L2", "heavy")):
        r = mpf(ref["PR_DECANTER"]["outlets"][port]["n_total"])
        ok(abs(n[p] - r) <= mpf("1e-35") * r, f"drum: n_{p} reproduces x08 PR_DECANTER to 1e-35")
    ok(repr(float(Q)) == ref["PR_DECANTER"]["Q_spec"], "drum: Q_spec reproduces x08 bitwise")

    # A1. the shared tangent plane (Baker, Pierce and Luks): d_i equal at every phase
    d = {p: dplane(T3, P, x, rt) for p, (x, rt) in phases.items()}
    spread = max(abs(d[p][i] - d[q][i]) for p in d for q in d for i in range(2))
    ok(spread < mpf("1e-40"), "drum: d_i = ln x_i + ln phi_i equal at V, L1, L2 to 1e-40")
    tm_sib = max(
        abs(sum(phases[p][0][i] * (d[p][i] - d[q][i]) for i in range(2))) for p in d for q in d
    )
    ok(tm_sib < mpf("1e-40"), "drum: tm*(x_p) = 0 against every phase's plane to 1e-40")
    for p, (x, rt) in phases.items():
        ok(
            pr.root(T3, P, x, "gibbs")[0] == pr.root(T3, P, x, rt)[0],
            f"drum: {p} holds its minimum-Gibbs root",
        )

    # A2. the measured double floor of the rows the certificate evaluates at the drum
    with mp.workprec(53):
        c53 = xr.setup()
        pr53 = xr.PR(c53, ("W", "H"))
        q = lambda v: mpf(float(v))  # noqa: E731
        T53, P53 = q(T3), q(P)
        x53 = {"V": [q(yW), 1 - q(yW)], "L1": [q(xW1), 1 - q(xW1)], "L2": [1 - q(xH2), q(xH2)]}
        d53 = {}
        for p in x53:
            lp53 = pr53.lnphi(T53, P53, x53[p], phases[p][1])
            d53[p] = [log(x53[p][i]) + lp53[i] for i in range(2)]
        floor_eq = max(abs(d53[p][i] - d53[q_][i]) for p in d53 for q_ in d53 for i in range(2))
        floor_tm = max(
            abs(sum(x53[p][i] * (d53[p][i] - d53[q_][i]) for i in range(2)))
            for p in d53
            for q_ in d53
        )
    floor_eq, floor_tm = mpf(floor_eq), mpf(floor_tm)
    ok(
        floor_eq <= TAU_EQ / 1000,
        "drum: 53-bit equilibrium floor <= 1e-13 (1e-3 of the row's 1e-10)",
    )
    ok(floor_tm <= TAU_TM / 10000, "drum: 53-bit sibling tm* floor <= 1e-12 (1e-4 of tau_tm)")

    # A3. the lever matrix at pi = C + 1 (rows W, total, H scaled by max |h_p|)
    hs = max(abs(h[p]) for p in h)
    Ms = mp.matrix([[yW, xW1, 1 - xH2], [1, 1, 1], [h["V"] / hs, h["L1"] / hs, h["L2"] / hs]])
    cond = mp.mnorm(Ms, mp.inf) * mp.mnorm(mp.inverse(Ms), mp.inf)
    ok(cond < mpf(100), "drum: the scaled lever matrix is regular, cond_inf < 1e2")

    # A4. the target inside the enthalpy jump at T3 (H6): H_- (L1 + L2) < H_D < H_+ (V + L2)
    nL2m = (nW - ntot * xW1) / ((1 - xH2) - xW1)
    Hm = (ntot - nL2m) * h["L1"] + nL2m * h["L2"]
    nL2p = (nW - ntot * yW) / ((1 - xH2) - yW)
    Hp = (ntot - nL2p) * h["V"] + nL2p * h["L2"]
    ok(0 < nL2m < ntot and 0 < nL2p < ntot, "drum: both jump-end levers are positive")
    ok(Hm < HD < Hp, "drum: H_- < H_D < H_+ (the PQ target lies inside the jump at T3)")
    ok(all(n[p] > 1 for p in n), "drum: three phases, each > 1 mol/s")
    fl1 = json.loads(FL1.read_bytes())["values"]["jump"]["drum"]
    for mine, key in ((Hm / ntot, "h_minus_molar"), (Hp / ntot, "h_plus_molar"),
                      ((HD - Hm) / (Hp - Hm), "drum_theta")):  # fmt: skip
        r = mpf(fl1[key])
        ok(abs(mine - r) <= mpf("1e-30") * abs(r), f"drum: {key} agrees with FL1's chain to 1e-30")

    # A5. premises of the uniqueness argument at the claimed phases
    prem: dict[str, Any] = {}
    for p, (x, rt) in phases.items():
        cp = diff(lambda T, x=x, rt=rt: pr.h(T, P, x, rt), T3)
        am2 = diff(lambda T, x=x: pr.mix(T, x)[1], T3, 2)
        _, am, _, bm = pr.mix(T3, x)
        v = pr.vol(T3, P, x, rt)
        dn = v**2 + 2 * bm * v - bm**2
        dpdv = -R * T3 / (v - bm) ** 2 + am * (2 * v + 2 * bm) / dn**2
        ok(cp > 0, f"drum: c_p of {p} > 0")
        ok(am2 > 0, f"drum: a_m'' > 0 at {p} (C_v residual >= 0)")
        ok(dpdv < 0, f"drum: (dP/dv)_T < 0 at {p} (mechanically stable root)")
        prem[p] = {"c_p_J_per_mol_K": s(cp), "a_m_TT": s(am2), "dP_dv_T": s(dpdv)}

    # A6. the drum's binary landscape at T3: every non-trivial stationary point has tm* > 0
    pts = landscape(lnphi_g(T3, P), d["V"])
    us = {p: logit(phases[p][0]) for p in phases}
    trivial = [pt for pt in pts if any(abs(pt[0] - us[p]) <= mpf("1e-8") for p in us)]
    other = [pt for pt in pts if pt not in trivial]
    ok(len(trivial) == 3, "drum: the scan finds V, L1 and L2 as stationary points")
    ok(len(other) == 0, "drum: the min-Gibbs landscape has no other stationary point on the grid")
    ok(all(abs(pt[2]) < mpf("1e-40") for pt in trivial), "drum: tm* = 0 at the three phases")

    def tm_red(u: Any) -> Any:  # tm(w) = sum w_i (ln w_i + ln phi_i(w) - d_i), min-Gibbs root
        w0 = 1 / (1 + exp(-u))
        w = [w0, 1 - w0]
        lp = pr.lnphi(T3, P, w, "gibbs")
        return sum(w[i] * (log(w[i]) + lp[i] - d["V"][i]) for i in range(2))

    ends = (tm_red(GRID[0]), tm_red(GRID[0] + GRID[1] * (GRID[2] - 1)))
    ok(min(ends) > 0, "drum: tm > 0 at both grid ends (the pure-component sides)")

    # A7. the wrong-T control: responses of the equilibrium and spec rows at fixed amounts
    lnf0 = {p: pr.lnf(T3, P, x, rt) for p, (x, rt) in phases.items()}
    wrong_t = {}
    for dstr in DELTAS_T:
        dT = mpf(dstr)
        lnf1 = {p: pr.lnf(T3 + dT, P, x, rt) for p, (x, rt) in phases.items()}
        row = {}
        for first in phases:
            row[first] = max(
                abs(lnf1[p][i] - lnf1[first][i]) for p in phases if p != first for i in range(2)
            )
            ok(
                row[first] >= 100 * TAU_EQ,
                f"wrong T {dstr}: equilibrium row >= 1e-8 (first {first})",
            )
        dH = sum(n[p] * (pr.h(T3 + dT, P, phases[p][0], phases[p][1]) - h[p]) for p in phases)
        ok(abs(dH) >= 10 * TAU_E, f"wrong T {dstr}: |spec| >= 10 tau_E")
        wrong_t[dstr] = {
            "equilibrium_row_by_first_phase": {k: s(v) for k, v in row.items()},
            "equilibrium_row_resolution_K_by_first_phase": {
                k: s(TAU_EQ * abs(dT) / v) for k, v in row.items()
            },
            "spec_row_resolution_K": s(mpf(TAU_E) * abs(dT) / abs(dH)),
            "spec_row_W": s(abs(dH)),
            "dlnf_by_phase": {p: [s(lnf1[p][i] - lnf0[p][i]) for i in range(2)] for p in phases},
        }

    # A8. the wrong-lever control: a null vector of the composition rows keeps the balance
    rW = [yW, xW1, 1 - xH2]
    rH = [1 - yW, 1 - xW1, xH2]
    vv = [
        rW[1] * rH[2] - rW[2] * rH[1],
        rW[2] * rH[0] - rW[0] * rH[2],
        rW[0] * rH[1] - rW[1] * rH[0],
    ]
    vmax = max(abs(t) for t in vv)
    vv = [t / vmax for t in vv]
    if vv[0] > 0:
        vv = [-t for t in vv]
    order = ("V", "L1", "L2")
    svh = sum(vv[k] * h[order[k]] for k in range(3))
    eps = mpf(100) * mpf(TAU_E) / svh
    ok(max(abs(sum(vv[k] * r[k] for k in range(3))) for r in (rW, rH)) < mpf("1e-40"),
       "wrong lever: the shift keeps both component balances to 1e-40")  # fmt: skip
    ok(all(n[order[k]] + eps * vv[k] > 0 for k in range(3)), "wrong lever: every amount stays > 0")
    ok(max(abs(eps * vv[k]) / n[order[k]] for k in range(3)) < mpf("1e-4"),
       "wrong lever: a relative shift below 1e-4")  # fmt: skip

    # -- B. the saturated outlets --
    flip_b = (yW - xW1) / ((1 - xH2) - xW1)
    hcond = (1 - flip_b) * h["L1"] + flip_b * h["L2"]
    flipH = TAU_BETA * n["V"] * (h["V"] - hcond) / min(flip_b, 1 - flip_b)
    ok(0 < flip_b < 1, "stream V: its condensate splits into L1 and L2 at T3")
    ok(flipH * 1000 < TAU_E, "stream V: the (P, h) re-flash flips its phase set below tau_E / 1e3")
    mdot = {p: n[p] * (phases[p][0][0] * pr.M[0] + phases[p][0][1] * pr.M[1]) for p in n}
    ok(abs(mdot["V"] - mpf(ref["PR_DECANTER"]["outlets"]["vapor"]["m_dot"])) < mpf("1e-35"),
       "stream V: m_dot reproduces x08")  # fmt: skip
    mV = float(mdot["V"])
    streams = {
        "outlets": {
            p: {"T": s(T3), "n_total": s(n[p]), "m_dot": s(mdot[p]), "h_molar": s(h[p])} for p in n
        },
        "wrong_h": {
            "connection": "V",
            "m_dot_V": repr(mV),
            "dh_fail_J_per_kg": repr(100 * TAU_E / mV),
            "dh_pass_J_per_kg": repr(0.01 * TAU_E / mV),
        },
        "reflash_flip": {
            "condensate_L2_fraction": s(flip_b),
            "h_V_minus_h_condensate_J_per_mol": s(h["V"] - hcond),
            "dH_star_W": s(flipH),
            "tau_E_over_dH_star": s(TAU_E / flipH),
        },
    }

    # -- C. metastable claimed phase sets --
    # C1. the drum's (P, H_D) as a superheated L1 + L2 pair at T_m > T3 (no vapour)
    def lle(T: Any, g: tuple) -> tuple[Any, Any]:
        return xr.lle_pr(pr, T, P, g[0], g[1])

    def hll(T: Any, g: tuple) -> tuple[Any, tuple]:
        e1, e2 = lle(T, g)
        m2 = (nW - ntot * e1) / ((1 - e2) - e1)
        H = (ntot - m2) * pr.h(T, P, [e1, 1 - e1], "liquid") + m2 * pr.h(
            T, P, [1 - e2, e2], "liquid"
        )
        return H - HD, (e1, e2)

    g = (xW1, xH2)
    lo, hi = T3, None
    T = T3
    while hi is None:
        T += 5
        f, g2 = hll(T, g)
        if f > 0:
            hi = T
        else:
            lo, g = T, g2
        ok(T < T3 + 100, "metastable drum: H_LL reaches H_D within 100 K")
    glo = g
    for _ in range(BISECT):
        m = (lo + hi) / 2
        f, gm = hll(m, glo)
        if f > 0:
            hi = m
        else:
            lo, glo = m, gm
    Tm = (lo + hi) / 2
    fm, (e1, e2) = hll(Tm, glo)
    ok(abs(fm) < mpf("1e-25") * abs(HD), "metastable drum: H_LL(T_m) = H_D to 1e-25 relative")
    M1, M2 = [e1, 1 - e1], [1 - e2, e2]
    lf1, lf2 = pr.lnf(Tm, P, M1, "liquid"), pr.lnf(Tm, P, M2, "liquid")
    ok(max(abs(lf1[i] - lf2[i]) for i in range(2)) < mpf("1e-40"), "metastable drum: LLE to 1e-40")
    ok(pr.pip(Tm, P, M1, "liquid") > 1 and pr.pip(Tm, P, M2, "liquid") > 1,
       "metastable drum: both slots on liquid-like roots (PIP > 1)")  # fmt: skip
    ok(pr.root(Tm, P, M1, "liquid")[2] == 3 and pr.root(Tm, P, M2, "liquid")[2] == 3,
       "metastable drum: three real roots at both liquids")  # fmt: skip
    m2 = (nW - ntot * e1) / ((1 - e2) - e1)
    ok(0 < m2 < ntot, "metastable drum: positive lever")
    dm = dplane(Tm, P, M1, "liquid")
    pts_m = landscape(lnphi_g(Tm, P), dm)
    neg_m = [pt for pt in pts_m if pt[2] < -TAU_TM]
    ok(len(neg_m) == 1, "metastable drum: exactly one stationary point with tm* < -tau_tm")
    ok(neg_m[0][2] < mpf("-1e-3"), "metastable drum: its tm* < -1e-3 (a clear witness)")
    held = {k: pr.root(Tm, P, x, "gibbs")[0] == pr.root(Tm, P, x, "liquid")[0]
            for k, x in (("L1", M1), ("L2", M2))}  # fmt: skip
    gm_root = {}
    for k, x in (("L1", M1), ("L2", M2)):
        lpg = pr.lnphi(Tm, P, x, "gibbs")
        lpl = pr.lnphi(Tm, P, x, "liquid")
        gm_root[k] = sum(x[i] * (lpg[i] - lpl[i]) for i in range(2))  # tm* of the slot as-is
    meta_drum = {
        "T_m": s(Tm),
        "T_m_minus_T3": s(Tm - T3),
        "xW_L1": s(e1),
        "xH_L2": s(e2),
        "n_L1": s(ntot - m2),
        "n_L2": s(m2),
        "witness_tm_star": s(neg_m[0][2]),
        "witness_w_W": s(neg_m[0][1]),
        "held_root_is_min_gibbs": held,
        "as_is_tm_on_min_gibbs_root": {k: s(v) for k, v in gm_root.items()},
    }

    # C2. PR at 300 K: one hexane-rich liquid between the binodal and the spinodal (TP, pi = 1)
    Tt = xr.D("300")
    xb = a1
    ok(
        abs(xb - mpf(ref["PR_DECANTER"]["feed"]["xW_L1"])) < mpf("1e-40"),
        "PR TP: binodal = x08 feed L1",
    )

    def sp(lx: Any) -> Any:
        xw = exp(lx)
        return (
            diff(lambda t: pr.lnf(Tt, P, [t, 1 - t], "liquid")[0], xw) * xw
        )  # d ln f_W / d ln x_W

    lgrid = [log(xb) + k * mpf("0.1") for k in range(80)]
    sv = [sp(t) for t in lgrid]
    k0 = next(k for k in range(len(sv) - 1) if sv[k] > 0 >= sv[k + 1])
    a, b = lgrid[k0], lgrid[k0 + 1]
    for _ in range(BISECT):
        m = (a + b) / 2
        if sp(m) > 0:
            a = m
        else:
            b = m
    xs = exp((a + b) / 2)
    zw_str = mp.nstr(exp((log(xb) + log(xs)) / 2), 2)
    zw = xr.D(zw_str)
    ok(xb < zw < xs, "PR TP: binodal < z_W < spinodal (metastable single liquid)")
    ok(sp(log(zw)) > 0, "PR TP: d ln f_W / d ln x_W > 0 at z_W (locally stable)")
    zt = [zw, 1 - zw]
    ok(
        pr.root(Tt, P, zt, "gibbs")[0] == pr.root(Tt, P, zt, "liquid")[0],
        "PR TP: z on its min-Gibbs root",
    )
    pts_t = landscape(lnphi_g(Tt, P), dplane(Tt, P, zt, "liquid"))
    neg_t = [pt for pt in pts_t if pt[2] < -TAU_TM]
    ok(len(neg_t) == 1, "PR TP: exactly one stationary point with tm* < -tau_tm")
    ok(neg_t[0][1] > mpf("0.99"), "PR TP: the witness is water-rich")
    ok(neg_t[0][2] < -100 * TAU_TM, "PR TP: witness tm* < -1e-6")
    meta_tp = {
        "T": "300",
        "P": "101325",
        "z_W": zw_str,
        "z_W_double": repr(float(zw)),
        "binodal_xW": s(xb),
        "spinodal_xW": s(xs),
        "witness_tm_star": s(neg_t[0][2]),
        "witness_w_W": s(neg_t[0][1]),
    }

    # C3. MG (split) at 300 K, 1e5 Pa: one liquid at z_A = 0.25 (closed-form spinodal)
    Tg, Pg = xr.D("300"), xr.D("100000")
    zA = xr.D("0.25")
    xsg = mpf(1) / 2 - sqrt(mpf(1) / 4 - 1 / (2 * mg.A))
    xbg = mg.x_lle()
    ok(abs(xbg - mpf(ref["MG_LLE"]["xA_I"])) < mpf("1e-40"), "MG: binodal = x08 MG_LLE")
    ok(xbg < zA < xsg, "MG: binodal < z_A < spinodal")
    ok(1 / zA + 1 / (1 - zA) - 2 * mg.A > 0, "MG: d2(g/RT)/dx2 > 0 at z_A (locally stable)")
    zg = [zA, 1 - zA]
    lnf_ref = mg.lnfL(Tg, Pg, zg)
    tmL, wL = mg.tm_liquid_min(Tg, Pg, lnf_ref, zg)
    tmV = mg.tm_vapour(Tg, Pg, lnf_ref)
    ok(tmL is not None and tmL < -100 * TAU_TM, "MG: a liquid witness with tm* < -1e-6")
    ok(tmV > mpf("0.1"), "MG: no vapour witness (tm*_V > 0.1)")
    meta_mg = {
        "T": "300", "P": "100000", "z_A": "0.25",
        "binodal_xA": s(xbg), "spinodal_xA": s(xsg),
        "witness_tm_star": s(tmL), "witness_w_A": s(wL), "vapour_tm_star": s(tmV),
    }  # fmt: skip

    # -- E. the canonical rule: V at (T3, P) with an incipient L2 slot of amount fraction f --
    canon = {}
    for fstr in ("3e-12", "3e-13"):
        f = mpf(fstr)
        yv = [(yW - f * (1 - xH2)) / (1 - f), ((1 - yW) - f * xH2) / (1 - f)]
        lv, l2 = pr.lnf(T3, P, yv, "vapour"), pr.lnf(T3, P, [1 - xH2, xH2], "liquid")
        res = max(abs(lv[i] - l2[i]) for i in range(2))
        ok(
            res < TAU_EQ / 5,
            f"canonical f = {fstr}: equilibrium row < 2e-11 (only tau_beta decides)",
        )
        ok((f > TAU_BETA) == (fstr == "3e-12"), f"canonical f = {fstr}: on its side of tau_beta")
        canon[fstr] = {"equilibrium_row": s(res), "y_W": s(yv[0])}

    # -- D. the verifier's start count per point (D-VS1-3): pi bases x 3 generators + near_pure --
    starts = {"decanter#drum": 3 * 3 + 2, "feed": 2 * 3 + 2}
    ok(bF2 > TAU_BETA and 1 - bF2 > TAU_BETA, "feed point: two liquids at 300 K (pi = 2)")

    out["drum"] = {
        "T3": s(T3), "P": s(P),
        "phases": {p: {"x_W": s(phases[p][0][0]), "root": phases[p][1], "n_total": s(n[p]),
                       "h_molar": s(h[p]), "d": [s(d[p][i]) for i in range(2)]} for p in phases},
        "H_D_W": s(HD), "H_minus_W": s(Hm), "H_plus_W": s(Hp),
        "target_fraction_in_jump": s((HD - Hm) / (Hp - Hm)),
        "lever_cond_inf_scaled": s(cond),
        "premises": prem,
        "floor_53bit": {"equilibrium_row": s(floor_eq), "sibling_tm_star": s(floor_tm)},
        "stationary_points": [{"u": s(u), "w_W": s(w), "tm_star": s(t)} for u, w, t in pts],
        "tm_at_grid_ends": [s(e) for e in ends],
        "wrong_T": wrong_t,
        "wrong_lever": {"v_by_phase": dict(zip(order, (s(t) for t in vv), strict=True)),
                        "sum_v_h_J_per_mol": s(svh), "epsilon_mol_per_s": s(eps),
                        "spec_row_W": s(100 * mpf(TAU_E))},
    }  # fmt: skip
    out["streams"] = streams
    out["metastable"] = {
        "drum_LL": meta_drum,
        "pr_tp_single_liquid": meta_tp,
        "mg_tp_single_liquid": meta_mg,
    }
    out["canonical"] = canon
    out["starts"] = starts
    out["constants"] = {
        "tau_E_W": repr(TAU_E),
        "tau_tm": "1e-8",
        "tau_eq": "1e-10",
        "tau_beta": "1e-12",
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
            for i, (p, q) in enumerate(zip(a, b, strict=True)):
                cmp(p, q, f"{path}[{i}]")
        elif isinstance(a, str):
            try:
                pa, pb = mpf(a), mpf(b)
            except (ValueError, TypeError):
                xr.claim(a == b, f"50/60-digit disagreement at {path}")
                return
            xr.claim(
                abs(pa - pb) <= mpf("1e-30") * max(1, abs(pa)), f"50/60 disagreement at {path}"
            )

    with mp.workdps(60):
        cmp(doc, hi, "")
    doc["claims"].append("the 50- and 60-digit chains agree to 1e-30 on every emitted value")
    full = {
        "schema": "vs1-reference-v1",
        "source": "docs/derivations/scripts/vs1_reference.py (mpmath; models of x08_reference.py)",
        "derivation": "docs/derivations/VS1-certificate-checks.md",
        "values": doc,
    }
    return (json.dumps(full, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode()


def main(argv: list[str]) -> int:
    try:
        data = emit()
    except xr.Claim as exc:
        print(f"vs1_reference FAIL claim: {exc}")
        return 1
    claims = len(json.loads(data)["values"]["claims"])
    if "--check" in argv:
        same = OUT.exists() and OUT.read_bytes() == data
        print(f"vs1_reference --check {'PASS' if same else 'FAIL'} ({claims} claims)")
        return 0 if same else 1
    OUT.write_bytes(data)
    print(f"vs1_reference wrote {OUT.relative_to(ROOT)} ({len(data)} bytes, {claims} claims)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
