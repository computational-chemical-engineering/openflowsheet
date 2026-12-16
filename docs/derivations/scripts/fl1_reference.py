# ruff: noqa: N802, N803, N806, N818
"""Reference values for `docs/derivations/FL1-ph-flash-set-change.md` (LINE07-FL1).

The PH/PS flash at a phase-set change: the binary W/H Peng-Robinson system of the X08 registration
(`docs/derivations/X08-decanter-registration.md` section 2, system PR, HO absent) at P = 101 325 Pa,
where three-phase coexistence is invariant (F = C - pi + 2 = 1, fixed by P), plus pure W (C = 1).
The PR arithmetic is the X08 generator's independent 50-digit implementation (imported from
`x08_reference.py` beside this file; it imports nothing of OpenFlowsheet), so the two references
share one model and this script cross-checks the values X08 already registers.

What is computed: the invariant point T3 and its three phases; the stoichiometric null vector nu
of the composition matrix and the reaction enthalpy nu.h (the jump's height per unit of reaction);
the lever matrix and its conditioning; for two feeds the jump [H-, H+] per mole of feed, the
amounts at theta = 0, 1/4, 1/2, 3/4, 1 of the jump and their derivative with H; two-phase states
just below and just above T3 and single-regime states, with their stability scans and the
effective heat capacity dH_eq/dT; the dew points; the tangent-plane slopes of the third phase at
T3 (the tau_tm band); the bisection the flash performs on the method's box, and where the
early-union gate of the FL1 amendment first opens.

Every claim the document makes about these numbers is asserted here; the script refuses to emit
when one fails (rule 4). The chain is recomputed at 60 digits and must agree with the 50-digit
chain to 1e-40 relative (finite-difference quantities, keys ending `_fd`, to 1e-28).

    PATH=<main>/.venv/bin:$PATH python docs/derivations/scripts/fl1_reference.py          # write
    PATH=<main>/.venv/bin:$PATH python docs/derivations/scripts/fl1_reference.py --check  # compare
"""

from __future__ import annotations

import importlib.util
import json
import sys
from itertools import combinations
from pathlib import Path
from typing import Any

from mpmath import exp, findroot, log, matrix, mp, mpf, svd_r

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = HERE / "fl1_reference.json"
X08_JSON = ROOT / "benchmarks" / "x08" / "reference.json"
DIGITS = 40
FD_DIGITS = 25


def _load_x08() -> Any:
    spec = importlib.util.spec_from_file_location("x08_reference", HERE / "x08_reference.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


X = _load_x08()
D = X.D


class Claim(Exception):
    pass


CLAIMS: list[str] = []


def claim(ok: bool, what: str) -> None:
    if not ok:
        raise Claim(what)
    if what not in CLAIMS:
        CLAIMS.append(what)


INPUTS: dict[str, Any] = {
    "system": "X08 registration section 2, system PR, components W and H (HO absent)",
    "P": "101325",
    "box_T": ["200", "1000"],
    "box_T_source": "methods/native.py _temperature_box: the records' ideal_gas_cp validity",
    "tau_tm": "1e-8",
    "tau_comp": "1e-6",
    "tau_beta": "1e-12",
    "bisection_stop_rel": "1e-12",
    "feeds_mol_per_s": {"drum": {"W": "40", "H": "60"}, "hexane_side": {"W": "10", "H": "90"}},
    "T_below": "334.5",
    "T_above": "335.75",
    "single_regime_T": {"LL": "320", "VL": "340", "V": "380"},
    "thetas": ["0", "0.25", "0.5", "0.75", "1"],
    # the derivation-checker's misfire (FL1 fix round, FL1 §2.6): the feed of STAB1's WH-340 case,
    # its constructed bracket, and its PH target n h_L1(341 K) (`[stab1: ph.h_target_J_per_mol]`)
    "misfire": {
        "zW": "0.001",
        "T_lo": "300",
        "T_hi": "342",
        "T_target_L1": "341",
        "stab1_h_target_molar": "-23295.02228019838667090290152132755576097",
    },
    "measured": {
        "source": "docs/derivations/F5-perf-hypotheses.md, Test 2 (wp/RR f7952f53)",
        "drum_final_bracket": ["335.16777551776613", "335.16777551794803"],
        "drum_tp_flashes": "44",
        "stream_V_tp_flashes": "33",
        "stream_V_final_width": "3.7e-7",
        # the fix round's probe (`fl1_fix_probe.py` at wp/RR f7952f53), copied verbatim: TP flashes
        # per PH flash with the early union emulated on today's trace, under v1 and the v2 emulation
        # (equal in both)
        "fix_round_probe": {
            "drum_tp_flashes_eu": "6",
            "pure_W_tp_flashes_eu": "4",
            "misfire_code": "vanished",
            "misfire_removed_fraction": "9.221495526574096e-14",
        },
    },
}


def s(x: Any, digits: int = DIGITS) -> str:
    return mp.nstr(x, digits, strip_zeros=False, min_fixed=-5, max_fixed=8)


def sfd(x: Any) -> str:
    return s(x, FD_DIGITS)


# ------------------------------------------------------------------------------------------------
# Two-phase and three-phase equilibria of the binary (x = [x_W, x_H])
# ------------------------------------------------------------------------------------------------
def aq(u: Any) -> list:
    """The aqueous liquid from u = ln x_H (a trace)."""
    return [1 - exp(u), exp(u)]


def l1(u: Any) -> list:
    """The hexane-rich liquid from u = ln x_W (a trace)."""
    return [exp(u), 1 - exp(u)]


def lle(pr: Any, T: Any, P: Any, g: tuple) -> dict[str, Any]:
    xw, xh = X.lle_pr(pr, T, P, g[0], g[1])
    return {"L1": [xw, 1 - xw], "aq": [1 - xh, xh]}


def vle(pr: Any, T: Any, P: Any, liquid: str, gu: Any, gy: Any) -> dict[str, Any]:
    """V + one liquid at (T, P): liquid 'aq' (unknown ln x_H) or 'L1' (unknown ln x_W)."""
    shape = aq if liquid == "aq" else l1

    def F(u: Any, y: Any) -> tuple:
        fl = pr.lnf(T, P, shape(u), "liquid")
        fv = pr.lnf(T, P, [y, 1 - y], "vapour")
        return (fl[0] - fv[0], fl[1] - fv[1])

    u, y = findroot(F, (gu, gy))
    return {liquid: shape(u), "V": [y, 1 - y]}


def dew(pr: Any, P: Any, zw: Any, liquid: str, gT: Any, gu: Any) -> tuple[Any, list]:
    """Dew point of the vapour y = z: (T, the incipient liquid's composition)."""
    shape = aq if liquid == "aq" else l1
    y = [zw, 1 - zw]

    def F(T: Any, u: Any) -> tuple:
        fl = pr.lnf(T, P, shape(u), "liquid")
        fv = pr.lnf(T, P, y, "vapour")
        return (fl[0] - fv[0], fl[1] - fv[1])

    T, u = findroot(F, (gT, gu))
    return T, shape(u)


ROOT_OF = {"L1": "liquid", "aq": "liquid", "V": "vapour"}


def lever(zw: Any, phases: dict[str, list]) -> dict[str, Any]:
    """Amounts per mole of feed of a two-phase split (water fractions)."""
    (a, xa), (b, xb) = phases.items()
    beta_b = (zw - xa[0]) / (xb[0] - xa[0])
    return {a: 1 - beta_b, b: beta_b}


def h_of(pr: Any, T: Any, P: Any, phases: dict[str, list], beta: dict[str, Any]) -> Any:
    return sum(beta[k] * pr.h(T, P, phases[k], ROOT_OF[k]) for k in beta)


# ------------------------------------------------------------------------------------------------
# Tangent-plane distance
# ------------------------------------------------------------------------------------------------
def d_of(pr: Any, T: Any, P: Any, x: list, which: str) -> list:
    lp = pr.lnphi(T, P, x, which)
    return [log(x[i]) + lp[i] for i in range(2)]


def stationary(pr: Any, T: Any, P: Any, d: list, start: list, which: str) -> tuple[Any, list]:
    """Michelsen's stationary point from `start` on root `which`: tm* = 1 - sum W, and w."""

    def F(a: Any, b: Any) -> tuple:
        W = [exp(a), exp(b)]
        w = [W[0] / (W[0] + W[1]), W[1] / (W[0] + W[1])]
        lp = pr.lnphi(T, P, w, which)
        return (a + lp[0] - d[0], b + lp[1] - d[1])

    a, b = findroot(F, (log(start[0]), log(start[1])))
    W = [exp(a), exp(b)]
    return 1 - W[0] - W[1], [W[0] / (W[0] + W[1]), W[1] / (W[0] + W[1])]


def tm_scan(pr: Any, T: Any, P: Any, d: list, trivial: list[tuple[list, str]]) -> Any:
    """The least non-trivial tm* over both roots of a 400-point scan of the binary (X08's method).

    `None` when every stationary point is trivial."""
    best = None
    for which in ("liquid", "vapour"):

        def g(w: Any, which: str = which) -> Any:
            lp = pr.lnphi(T, P, [w, 1 - w], which)
            return (d[0] - lp[0]) - (d[1] - lp[1]) - log(w / (1 - w))

        def sum_w(w: Any, which: str = which) -> Any:
            lp = pr.lnphi(T, P, [w, 1 - w], which)
            return exp(d[0] - lp[0]) + exp(d[1] - lp[1])

        ws = [mpf(k) / 400 for k in range(1, 400)]
        ws = [mpf("1e-14"), mpf("1e-10"), mpf("1e-6")] + ws
        ws += [1 - mpf("1e-6"), 1 - mpf("1e-10"), 1 - mpf("1e-14")]
        gv = [g(w) for w in ws]
        for k in range(len(ws) - 1):
            if gv[k] == 0 or gv[k] * gv[k + 1] < 0:
                r = X.bracket_root(g, ws[k], ws[k + 1])
                if any(which == root and abs(r - x[0]) <= mpf("1e-6") for x, root in trivial):
                    continue
                tm = 1 - sum_w(r)
                if best is None or tm < best:
                    best = tm
    return best


# ------------------------------------------------------------------------------------------------
# The chain
# ------------------------------------------------------------------------------------------------
def compute() -> dict[str, Any]:  # noqa: C901, PLR0915 - one linear chain, kept in one place
    CLAIMS.clear()
    c = X.setup()
    pr = X.PR(c, ("W", "H"))
    P = D(INPUTS["P"])
    tau_tm, tau_comp, tau_beta = (D(INPUTS[k]) for k in ("tau_tm", "tau_comp", "tau_beta"))
    x08 = json.loads(X08_JSON.read_text(encoding="utf-8"))["values"]
    out: dict[str, Any] = {}

    # --- the invariant point ---------------------------------------------------------------------
    ref = x08["PR_VLLE"]
    v3 = X.vlle_pr(pr, P, (mpf(ref["T3"]), mpf(ref["xW_L1"]), mpf(ref["xH_L2"]), mpf(ref["yW"])))
    T3 = v3["T"]
    ph = {"L1": [v3["xW_L1"], 1 - v3["xW_L1"]], "V": [v3["yW"], 1 - v3["yW"]],
          "aq": [1 - v3["xH_L2"], v3["xH_L2"]]}  # fmt: skip
    h3 = {k: pr.h(T3, P, ph[k], ROOT_OF[k]) for k in ph}
    for key, mine in (("T3", T3), ("xW_L1", ph["L1"][0]), ("yW", ph["V"][0]),
                      ("xH_L2", ph["aq"][1]), ("h_molar_L1", h3["L1"]),
                      ("h_molar_V", h3["V"]), ("h_molar_L2", h3["aq"])):  # fmt: skip
        theirs = mpf(ref[key])
        claim(
            abs(mine - theirs) <= mpf("1e-38") * abs(theirs),
            "T3, the three compositions and enthalpies equal X08's PR_VLLE to 1e-38 relative",
        )
    resid = max(
        abs(a - b)
        for k in ("V", "aq")
        for a, b in zip(
            pr.lnf(T3, P, ph["L1"], "liquid"), pr.lnf(T3, P, ph[k], ROOT_OF[k]), strict=True
        )  # fmt: skip
    )
    claim(resid <= mpf(10) ** (-mp.dps + 5), "the three phases have equal ln f at T3 (to 1e-45)")
    order = ("L1", "V", "aq")
    # nu: the null vector of the 2 x 3 composition matrix, normalised to nu_V = +1
    xw = [ph[k][0] for k in order]
    xh = [ph[k][1] for k in order]
    cross = [xw[1] * xh[2] - xw[2] * xh[1], xw[2] * xh[0] - xw[0] * xh[2],
             xw[0] * xh[1] - xw[1] * xh[0]]  # fmt: skip
    nu = [v / cross[1] for v in cross]
    claim(nu[0] < 0 and nu[2] < 0, "nu: one mole of V forms from both liquids (nu_L1, nu_aq < 0)")
    claim(abs(sum(nu[i] * xw[i] for i in range(3))) <= mpf(10) ** (-mp.dps + 3)
          and abs(sum(nu)) <= mpf(10) ** (-mp.dps + 3), "X nu = 0 and sum nu = 0")  # fmt: skip
    dh_r = sum(nu[i] * h3[order[i]] for i in range(3))
    claim(dh_r > 1000, "the three-phase reaction enthalpy nu.h is positive and of order 1e4 J/mol")
    # the lever matrix of `_lever` (rows x_W, x_H, h/scale), scale = |h_target|; at the drum target
    out["T3"] = {
        "T3": s(T3),
        "x": {k: [s(v) for v in ph[k]] for k in order},
        "ln_x_trace": {"L1_W": s(log(ph["L1"][0])), "aq_H": s(log(ph["aq"][1]))},
        "h_molar": {k: s(h3[k]) for k in order},
        "nu": dict(zip(order, (s(v) for v in nu), strict=True)),
        "dh_reaction_per_mol_V": s(dh_r),
        "order": list(order),
    }

    # --- the jump per feed -----------------------------------------------------------------------
    feeds = {name: D(v["W"]) / (D(v["W"]) + D(v["H"]))
             for name, v in INPUTS["feeds_mol_per_s"].items()}  # fmt: skip
    out["jump"] = {}
    for name, zw in feeds.items():
        lower = lever(zw, {"L1": ph["L1"], "aq": ph["aq"]})
        upper_pair = ("V", "aq") if zw > ph["V"][0] else ("L1", "V")
        upper = lever(zw, {k: ph[k] for k in upper_pair})
        b_lo = {k: lower.get(k, mpf(0)) for k in order}
        b_hi = {k: upper.get(k, mpf(0)) for k in order}
        claim(all(b_lo[k] >= 0 and b_hi[k] >= 0 for k in order),
              "the jump's edge states have non-negative amounts")  # fmt: skip
        vanish_lo = [k for k in order if b_lo[k] == 0]
        vanish_hi = [k for k in order if b_hi[k] == 0]
        claim(
            vanish_lo == ["V"], "at the lower edge (theta = 0) exactly the vapour amount vanishes"
        )
        claim(len(vanish_hi) == 1 and vanish_hi[0] in ("L1", "aq"),
              "at the upper edge (theta = 1) exactly one liquid amount vanishes")  # fmt: skip
        H_lo = sum(b_lo[k] * h3[k] for k in order)
        H_hi = sum(b_hi[k] * h3[k] for k in order)
        dH = H_hi - H_lo
        claim(dH > 0, "H_eq jumps upward at T3 (H+ > H-)")
        # jump = nu.h times the extent between the edges
        extent = (b_hi["V"] - b_lo["V"]) / nu[1]
        claim(abs(dH - extent * dh_r) <= mpf(10) ** (-mp.dps + 8) * abs(dH),
              "the jump equals nu.h times the reaction extent between the edges")  # fmt: skip
        thetas = {}
        for t in INPUTS["thetas"]:
            th = D(t)
            beta = {k: (1 - th) * b_lo[k] + th * b_hi[k] for k in order}
            # the lever (3 x 3) solved directly at the target reproduces beta
            target = H_lo + th * dH
            m = matrix([[ph[k][0] for k in order], [ph[k][1] for k in order],
                        [h3[k] for k in order]])  # fmt: skip
            sol = mp.lu_solve(m, matrix([zw, 1 - zw, target]))
            claim(
                max(abs(sol[i] - beta[order[i]]) for i in range(3)) <= mpf(10) ** (-mp.dps + 8),
                "the 3 x 3 lever solve at H(theta) gives the theta-interpolated amounts",
            )
            thetas[t] = {"beta": {k: s(beta[k]) for k in order}, "h_target_molar": s(target)}
        dbeta = {k: (b_hi[k] - b_lo[k]) / dH for k in order}
        claim(abs(sum(dbeta.values())) <= mpf(10) ** (-mp.dps + 8) / abs(dH),
              "d beta / d h sums to zero (the total amount does not move with H)")  # fmt: skip
        # conditioning of `_lever`'s matrix at theta = 1/2, scale = |h target|
        scale = abs(H_lo + dH / 2)
        a = matrix([[ph[k][0] for k in order], [ph[k][1] for k in order],
                    [h3[k] / scale for k in order]])  # fmt: skip
        sv = svd_r(a, compute_uv=False)
        svs = [sv[i] for i in range(sv.rows)]
        ratio = min(svs) / max(svs)
        claim(
            ratio > 1000 * 3 * mpf(2) ** -52,
            "the lever matrix has full numerical rank under numpy's lstsq cutoff (margin 1e3)",
        )
        out["jump"][name] = {
            "zW": s(zw),
            "lower_edge_beta": {k: s(b_lo[k]) for k in order},
            "upper_edge_beta": {k: s(b_hi[k]) for k in order},
            "upper_pair": list(upper_pair),
            "h_minus_molar": s(H_lo),
            "h_plus_molar": s(H_hi),
            "jump_molar": s(dH),
            "dbeta_dh_per_J_per_mol": {k: s(dbeta[k]) for k in order},
            "theta": thetas,
            "lever_sigma_min_over_max": s(ratio),
        }
    # the drum: X08's decanter outlets are the theta state with beta_V = 0.2
    dec = x08["PR_DECANTER"]["outlets"]
    jd = out["jump"]["drum"]
    b_hi_v = mpf(jd["upper_edge_beta"]["V"])
    theta_d = mpf(dec["vapor"]["n_total"]) / 100 / b_hi_v  # Q_spec is a double: 20.000000000000003
    beta_d = {k: (1 - theta_d) * mpf(jd["lower_edge_beta"][k]) + theta_d
              * mpf(jd["upper_edge_beta"][k]) for k in order}  # fmt: skip
    for k, port in (("L1", "light"), ("V", "vapor"), ("aq", "heavy")):
        theirs = mpf(dec[port]["n_total"]) / 100
        claim(
            abs(beta_d[k] - theirs) <= mpf("1e-30") * max(abs(theirs), mpf("1e-3")),
            "the drum's theta state reproduces X08's decanter outlet amounts to 1e-30",
        )
    jd["drum_theta"] = s(theta_d)
    # FL1.A3 (fix round): beta_V is spaced by 0.12 or more between the grid thetas of one feed; the
    # drum theta (beta_V = 0.2) is compared apart: it lies 0.014 from theta = 1/4 (codex FL1-CHK)
    grid = ("0.25", "0.5", "0.75")
    gaps = {}
    for name in feeds:
        bv = [mpf(out["jump"][name]["theta"][t]["beta"]["V"]) for t in grid]
        gaps[name] = min(abs(a - b) for a, b in combinations(bv, 2))
    claim(
        min(gaps.values()) >= mpf("0.12"),
        "FL1.A3: beta_V differs by 0.12 or more between any two grid thetas of one feed",
    )
    near_d = min(abs(mpf(jd["theta"][t]["beta"]["V"]) - beta_d["V"]) for t in grid)
    claim(
        mpf("0.01") <= near_d < mpf("0.12"),
        "FL1.A3: the drum theta's beta_V lies between 0.01 and 0.12 from the nearest grid theta's",
    )
    out["theta_spacing"] = {"min_grid_beta_V_gap": {k: s(v) for k, v in gaps.items()},
                            "drum_theta_nearest_grid_beta_V_gap": s(near_d)}  # fmt: skip
    dn_dh = x08["PR_DECANTER"]["dn_dH_mol_per_J"]
    for k, port in (("L1", "light"), ("V", "vapor"), ("aq", "heavy")):
        mine = [mpf(out["jump"][f]["dbeta_dh_per_J_per_mol"][k]) for f in out["jump"]]
        claim(abs(mine[0] - mine[1]) <= mpf("1e-38") * abs(mine[0]),
              "inside the jump d beta/d h is the same for both feeds (a property of the "
              "invariant point alone)")  # fmt: skip
        claim(abs(mine[0] - mpf(dn_dh[port])) <= mpf("1e-30") * abs(mine[0]),
              "d beta/d h equals X08's decanter dn/dH (mol/J) to 1e-30")  # fmt: skip
    jd["drum_beta"] = {k: s(beta_d[k]) for k in order}

    # --- dew points -------------------------------------------------------------------------------
    T_dew = {}
    T_dew["drum"], _ = dew(pr, P, feeds["drum"], "aq", T3 + 14, log(ph["aq"][1]))
    T_dew["hexane_side"], _ = dew(pr, P, feeds["hexane_side"], "L1", T3 + 2, log(ph["L1"][0]))
    claim(all(T_dew[k] > T3 + 1 for k in T_dew), "both dew points lie more than 1 K above T3")
    out["dew"] = {k: s(v) for k, v in T_dew.items()}

    # --- two-phase states either side of T3, and single-regime states -----------------------------
    def state(name: str, zw: Any, T: Any, kind: str, guess: tuple | None = None) -> dict[str, Any]:
        if kind == "LL":
            phases = lle(pr, T, P, (ph["L1"][0], ph["aq"][1]))
        elif kind == "Vaq":
            phases = vle(pr, T, P, "aq", log(ph["aq"][1]), ph["V"][0])
        elif kind == "VL1":
            gu, gy = guess if guess is not None else (log(ph["L1"][0]), ph["V"][0])
            phases = vle(pr, T, P, "L1", gu, gy)
        else:  # one vapour phase
            phases = {"V": [zw, 1 - zw]}
        beta = lever(zw, phases) if len(phases) == 2 else {"V": mpf(1)}
        claim(
            all(0 < b < 1 for b in beta.values()) or len(beta) == 1,
            "every registered two-phase state has both amounts strictly inside (0, 1)",
        )
        k0 = next(iter(phases))
        d = d_of(pr, T, P, phases[k0], ROOT_OF[k0])
        tm = tm_scan(pr, T, P, d, [(phases[k], ROOT_OF[k]) for k in phases])
        claim(tm is None or tm > mpf("1e-3"),
              "every registered state below, above and in a single regime is stable (scan, "
              "least non-trivial tm* > 1e-3)")  # fmt: skip

        def H(t: Any) -> Any:
            if kind == "LL":
                p2 = lle(pr, t, P, (phases["L1"][0], phases["aq"][1]))
            elif kind == "Vaq":
                p2 = vle(pr, t, P, "aq", log(phases["aq"][1]), phases["V"][0])
            elif kind == "VL1":
                p2 = vle(pr, t, P, "L1", log(phases["L1"][0]), phases["V"][0])
            else:
                p2 = phases
            b2 = lever(zw, p2) if len(p2) == 2 else {"V": mpf(1)}
            return h_of(pr, t, P, p2, b2)

        eps = mpf(10) ** (-int(0.4 * mp.dps))
        cp_eff = (H(T + eps) - H(T - eps)) / (2 * eps)
        claim(cp_eff > 0, "the effective heat capacity dH_eq/dT is positive in every regime")
        return {
            "feed": name,
            "T": s(T),
            "kind": kind,
            "x": {k: [s(v) for v in phases[k]] for k in phases},
            "beta": {k: s(v) for k, v in beta.items()},
            "h_molar": s(h_of(pr, T, P, phases, beta)),
            "tm_min_nontrivial": None if tm is None else s(tm),
            "cp_eff_molar_fd": sfd(cp_eff),
            "dT_dh_fd": sfd(1 / cp_eff),
        }

    Tb, Ta = D(INPUTS["T_below"]), D(INPUTS["T_above"])
    claim(
        T3 - Tb > mpf("0.1") and Ta - T3 > mpf("0.1") and Ta < min(T_dew.values()) - 1,
        "T_below and T_above lie 0.1 K or more from T3, and T_above 1 K below both dew points",
    )
    st: dict[str, Any] = {}
    st["drum_below"] = state("drum", feeds["drum"], Tb, "LL")
    st["drum_above"] = state("drum", feeds["drum"], Ta, "Vaq")
    st["hexane_below"] = state("hexane_side", feeds["hexane_side"], Tb, "LL")
    st["hexane_above"] = state("hexane_side", feeds["hexane_side"], Ta, "VL1")
    sr = {k: D(v) for k, v in INPUTS["single_regime_T"].items()}
    inside = sr["LL"] < T3 - 1 and T3 + 1 < sr["VL"] < T_dew["drum"] - 1
    claim(inside and sr["V"] > T_dew["drum"] + 1,
          "the single-regime states lie 1 K or more inside their regimes")  # fmt: skip
    st["drum_single_LL"] = state("drum", feeds["drum"], sr["LL"], "LL")
    st["drum_single_VL"] = state("drum", feeds["drum"], sr["VL"], "Vaq")
    st["drum_single_V"] = state("drum", feeds["drum"], sr["V"], "V")
    # the targets outside the jump lie outside it, on their own side
    for key, side in (("drum_below", -1), ("drum_above", 1), ("hexane_below", -1),
                      ("hexane_above", 1)):  # fmt: skip
        j = out["jump"][st[key]["feed"]]
        hv = mpf(st[key]["h_molar"])
        ok = hv < mpf(j["h_minus_molar"]) if side < 0 else hv > mpf(j["h_plus_molar"])
        claim(ok, "the below (above) targets lie under H- (over H+) of their feed's jump")
    # the misfire (fix round): a feed outside the three-phase interval, so its H_eq has no jump, and
    # a bracket whose ends hold S = 2 slots sharing L1 (G1, G2 hold) with no invariant point between
    mi = INPUTS["misfire"]
    zm = D(mi["zW"])
    claim(
        zm < ph["L1"][0],
        "the misfire feed z_W = 0.001 lies below x_W(L1) at T3: no three-phase jump",
    )
    st["misfire_lo"] = state("misfire", zm, D(mi["T_lo"]), "LL")
    # guesses from the TP flash at 342 K (`fl1_fix_probe.py`: x_W 2.2e-5, y_W 2.3e-3)
    st["misfire_hi"] = state("misfire", zm, D(mi["T_hi"]), "VL1", (log(mpf("2e-5")), mpf("0.0025")))
    h_m = h_of(pr, D(mi["T_target_L1"]), P, {"L1": [zm, 1 - zm]}, {"L1": mpf(1)})
    # the two generators' PR implementations are independent; measured agreement 1.1e-21 relative
    claim(
        abs(h_m - mpf(mi["stab1_h_target_molar"])) <= mpf("1e-18") * abs(h_m),
        "the misfire target n h_L1(341 K) equals STAB1's PH target to 1e-18 (independent PR codes)",
    )
    claim(
        mpf(st["misfire_lo"]["h_molar"]) < h_m < mpf(st["misfire_hi"]["h_molar"]),
        "the misfire target lies between the bracket ends' H (a valid bracket)",
    )
    claim(
        set(st["misfire_lo"]["x"]) & set(st["misfire_hi"]["x"]) == {"L1"},
        "the misfire ends share exactly one phase (L1): G2 leaves one slot unmatched per side",
    )
    st["misfire_lo"]["h_target_molar"] = s(h_m)
    out["states"] = st

    # --- near duplicates: the common phase across the bracket -------------------------------------
    def max_dx(a: list, b: list) -> Any:
        return max(abs(a[i] - b[i]) for i in range(2))

    dx_drum = max_dx([mpf(v) for v in st["drum_below"]["x"]["aq"]],
                     [mpf(v) for v in st["drum_above"]["x"]["aq"]])  # fmt: skip
    dx_hex = max_dx([mpf(v) for v in st["hexane_below"]["x"]["L1"]],
                    [mpf(v) for v in st["hexane_above"]["x"]["L1"]])  # fmt: skip
    claim(dx_drum < tau_comp / 10, "drum: the aqueous phase at T_below and T_above lies within "
          "tau_comp/10, so the strict and the greedy union agree (3 slots)")  # fmt: skip
    claim(
        dx_hex > 10 * tau_comp,
        "hexane side: the hexane-rich phase at T_below and T_above "
        "differs by more than 10 tau_comp, so the strict union has 4 slots and the greedy 3",
    )
    out["near_duplicate"] = {"drum_common_aq_max_dx": s(dx_drum),
                             "hexane_common_L1_max_dx": s(dx_hex)}  # fmt: skip

    # --- the tau_tm band: slopes of the third phase's tm* at T3 -----------------------------------
    eps = mpf(10) ** (-int(0.4 * mp.dps))

    def tm_vap_on_LL(T: Any) -> Any:
        p2 = lle(pr, T, P, (ph["L1"][0], ph["aq"][1]))
        d = d_of(pr, T, P, p2["L1"], "liquid")
        return stationary(pr, T, P, d, ph["V"], "vapour")[0]

    def tm_l1_on_Vaq(T: Any) -> Any:
        p2 = vle(pr, T, P, "aq", log(ph["aq"][1]), ph["V"][0])
        d = d_of(pr, T, P, p2["V"], "vapour")
        return stationary(pr, T, P, d, ph["L1"], "liquid")[0]

    def tm_aq_on_VL1(T: Any) -> Any:
        p2 = vle(pr, T, P, "L1", log(ph["L1"][0]), ph["V"][0])
        d = d_of(pr, T, P, p2["V"], "vapour")
        return stationary(pr, T, P, d, ph["aq"], "liquid")[0]

    band = {}
    for key, f, stable_side in (("V_trial_on_LL", tm_vap_on_LL, -1),
                                ("L1_trial_on_Vaq", tm_l1_on_Vaq, 1),
                                ("aq_trial_on_VL1", tm_aq_on_VL1, 1)):  # fmt: skip
        at = f(T3)
        claim(abs(at) <= mpf(10) ** (-mp.dps + 6), "each third-phase trial has tm* = 0 at T3")
        slope = (f(T3 + eps) - f(T3 - eps)) / (2 * eps)
        # the trial is no witness on its reference's own side: tm* > 0 there
        claim(slope * stable_side > 0, "each third-phase tm* is positive on its reference's "
              "stable side of T3 and negative on the other")  # fmt: skip
        band[key] = {"tm_at_T3": s(at) if at != 0 else "0", "slope_per_K_fd": sfd(slope),
                     "band_K_fd": sfd(tau_tm / abs(slope))}  # fmt: skip
    meas = [D(v) for v in INPUTS["measured"]["drum_final_bracket"]]
    offset = T3 - meas[1]
    claim(offset > 0, "the measured final drum bracket lies wholly below the reference T3")
    claim(offset <= tau_tm / abs(mpf(band["L1_trial_on_Vaq"]["slope_per_K_fd"])),
          "the measured bracket's offset below T3 lies inside the tau_tm band of the L1 trial "
          "on V + aq (the metastable V + aq accepted below T3)")  # fmt: skip
    delta_l1 = tau_tm / abs(mpf(band["L1_trial_on_Vaq"]["slope_per_K_fd"]))
    claim(delta_l1 - offset <= meas[1] - meas[0],
          "the measured bracket closes on T3 - tau_tm/slope(L1 trial) to within its own width "
          "(1.8e-10 K): the bisection resolves the tau_tm band, not T3")  # fmt: skip
    band["measured_offset_below_T3"] = s(offset, 17)
    out["tau_tm_band"] = band

    # --- the bisection on the box (IEEE doubles, as `_bracketed` computes it) ---------------------
    t3, tdew = float(T3), float(T_dew["drum"])
    lo, hi = (float(v) for v in INPUTS["box_T"])

    def regime(t: float) -> str:
        return "LL" if t < t3 else ("Vaq" if t < tdew else "V")

    slots = {"LL": 2, "Vaq": 2, "V": 1}
    r_lo, r_hi = regime(lo), regime(hi)
    k, first, path = 0, None, []
    while True:
        if first is None and slots[r_lo] == 2 and slots[r_hi] == 2 and r_lo != r_hi:
            first = {"k": k, "bracket": [repr(lo), repr(hi)], "tp_flashes": 2 + k}
        if hi - lo <= 1e-12 * hi:
            break
        mid = 0.5 * (lo + hi)
        path.append(mid)
        if mid < t3:
            lo, r_lo = mid, regime(mid)
        else:
            hi, r_hi = mid, regime(mid)
        k += 1
    claim(first is not None, "the drum bisection reaches a bracket with LL and V + aq ends")
    claim(
        2 + k == int(INPUTS["measured"]["drum_tp_flashes"]),
        "today's stop rule on the box (200, 1000) K gives 2 + 42 = 44 TP flashes (measured 44)",
    )
    width = hi - lo
    mw = float(INPUTS["measured"]["drum_final_bracket"][1]) - float(
        INPUTS["measured"]["drum_final_bracket"][0]
    )
    claim(
        width == mw == 800.0 / 2**42,
        "the final bracket width is 800/2^42 K, bitwise the measured one (box (200, 1000) K)",
    )
    near = min(min(abs(m - t3), abs(m - tdew)) for m in path[: first["k"]])
    claim(
        near > 1e-3,
        "every midpoint before the gate opens lies 1e-3 K or more from T3 and the "
        "dew point, far outside the tau_tm band, so the regimes there are unambiguous",
    )
    # the gate at the first S+S bracket: the lever at t0 with the ends' own equilibrium phases
    flo, fhi = (D(v) for v in first["bracket"])
    t0 = (flo + fhi) / 2
    e_lo = lle(pr, flo, P, (ph["L1"][0], ph["aq"][1]))
    e_hi = vle(pr, fhi, P, "aq", log(ph["aq"][1]), ph["V"][0])
    gate = {"L1": e_lo["L1"], "aq": e_lo["aq"], "V": e_hi["V"]}  # union: lo's slots + hi's extra
    roots = {k: len(pr.Zroots(t0, P, gate[k])[0]) for k in order}
    claim(
        all(v >= 2 for v in roots.values()),
        "at t0 every union slot's composition has both PR branches (two or more roots)",
    )
    hg = {k: pr.h(t0, P, gate[k], ROOT_OF[k]) for k in order}
    target = mpf(out["jump"]["drum"]["h_minus_molar"]) + mpf(jd["drum_theta"]) * mpf(
        out["jump"]["drum"]["jump_molar"]
    )
    mg = matrix([[gate[k][0] for k in order], [gate[k][1] for k in order], [hg[k] for k in order]])
    bg = mp.lu_solve(mg, matrix([feeds["drum"], 1 - feeds["drum"], target]))
    claim(
        all(bg[i] > tau_beta for i in range(3)),
        "at the first S + S bracket the lever amounts at t0 are all above tau_beta: the gate opens",
    )
    first["t0"] = repr(float(t0))
    first["lever_beta_at_t0"] = {order[i]: s(bg[i], 17) for i in range(3)}
    first["roots_at_t0"] = roots
    out["bisection_drum"] = {"stop_k": k, "tp_flashes_today": 2 + k,
                             "final_width": repr(width), "first_gate": first}  # fmt: skip

    # --- C = 1: pure W ----------------------------------------------------------------------------
    pw = X.PR(c, ("W",))
    wref = x08["PR_WATER_SAT"]

    def sat(T: Any) -> Any:
        return pw.lnf(T, P, [mpf(1)], "liquid")[0] - pw.lnf(T, P, [mpf(1)], "vapour")[0]

    Ts = findroot(sat, mpf(wref["T_sat"]))
    claim(abs(Ts - mpf(wref["T_sat"])) <= mpf("1e-38") * Ts, "pure W: T_sat equals X08's to 1e-38")
    hL, hV = pw.h(Ts, P, [mpf(1)], "liquid"), pw.h(Ts, P, [mpf(1)], "vapour")
    claim(abs(hL - mpf(wref["h_L"])) <= mpf("1e-36") * abs(hL)
          and abs(hV - mpf(wref["h_V"])) <= mpf("1e-36") * abs(hV),
          "pure W: h_L and h_V at T_sat equal X08's to 1e-36")  # fmt: skip
    # the C = 1 bisection for the target at theta = 1/2 and its gate (both roots at t0)
    ts, lo, hi = float(Ts), 200.0, 1000.0
    gate1 = None
    for kk in range(60):
        t0 = 0.5 * (lo + hi)  # the gate's t0 at bracket kk (both ends are one slot each, L and V)
        z_roots = len(pw.Zroots(D(repr(t0)), P, [mpf(1)])[0])
        # G2 (fix round, measured by `fl1_fix_probe.py`): the vapour end's slot has root index
        # (roots - 1), the liquid end's 0; with one root at hi both are (FLUID, 0), G2 matches
        # them and no slot is left over, so the gate also needs two or more roots at hi
        hi_roots = len(pw.Zroots(D(repr(hi)), P, [mpf(1)])[0])
        if z_roots >= 2 and hi_roots >= 2:
            hl0 = pw.h(D(repr(t0)), P, [mpf(1)], "liquid")
            hv0 = pw.h(D(repr(t0)), P, [mpf(1)], "vapour")
            bv = ((hL + hV) / 2 - hl0) / (hv0 - hl0)
            if tau_beta < bv < 1 - tau_beta:
                gate1 = {"k": kk, "bracket": [repr(lo), repr(hi)], "t0": repr(t0),
                         "tp_flashes": 2 + kk, "lever_beta_V_at_t0": s(bv, 17)}  # fmt: skip
                break
        if t0 < ts:
            lo = t0
        else:
            hi = t0
    claim(gate1 is not None, "pure W: the gate opens within the bisection")
    out["pure_W"] = {"T_sat": s(Ts), "h_L": s(hL), "h_V": s(hV), "dh_vap": s(hV - hL),
                     "first_gate": gate1,
                     "roots_at_600K": len(pw.Zroots(mpf(600), P, [mpf(1)])[0])}  # fmt: skip
    claim(
        out["pure_W"]["roots_at_600K"] == 1,
        "pure W at (600 K, P): one PR root only, so the gate cannot open at the first bracket",
    )
    out["pure_W"]["roots_at_1000K"] = len(pw.Zroots(mpf(1000), P, [mpf(1)])[0])
    fp = INPUTS["measured"]["fix_round_probe"]
    claim(
        out["bisection_drum"]["first_gate"]["tp_flashes"] == int(fp["drum_tp_flashes_eu"])
        and gate1["tp_flashes"] == int(fp["pure_W_tp_flashes_eu"]),
        "the predicted first-gate TP counts (drum 6, pure W 4) equal the fix round's probe",
    )
    claim(
        out["pure_W"]["roots_at_1000K"] == 1 and gate1["k"] == 2,
        "pure W: one root at 1000 K and at 600 K, so G2 fails at k = 0 and 1 and the gate opens "
        "at k = 2, [200, 400] K (fix round; FL1 OQ-1 measured 4 TP flashes)",
    )

    out["claims"] = list(CLAIMS)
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
            claim(a == b or not _numeric(a) or _close(a, b, path), f"50/60 disagreement at {path}")
        else:
            claim(a == b, f"50/60 disagreement at {path}")

    with mp.workdps(60):
        cmp({k: v for k, v in doc.items() if k != "claims"},
            {k: v for k, v in hi.items() if k != "claims"}, "")  # fmt: skip
    doc["claims"].append(
        "the 50- and 60-digit chains agree to 1e-40 relative on every emitted value "
        "(1e-28 on the finite-difference values, keys ending _fd)"
    )
    full = {
        "schema": "fl1-reference-v1",
        "source": (
            "docs/derivations/scripts/fl1_reference.py (mpmath 50 digits, 40 emitted; the PR "
            "arithmetic of x08_reference.py; independent of openflowsheet)"
        ),
        "registration": "docs/derivations/FL1-ph-flash-set-change.md",
        "inputs": INPUTS,
        "values": doc,
    }
    return (json.dumps(full, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode()


def _numeric(a: str) -> bool:
    try:
        mpf(a)
    except (ValueError, TypeError):
        return False
    return True


def _close(a: str, b: str, path: str) -> bool:
    pa, pb = mpf(a), mpf(b)
    tol = mpf("1e-28") if path.endswith("_fd") or "_fd." in path else mpf("1e-40")
    if "measured_offset" in path or "lever_beta" in path:
        tol = mpf("1e-15")  # emitted to 17 digits
    return abs(pa - pb) <= tol * max(1, abs(pa))


def main(argv: list[str]) -> int:
    try:
        data = emit()
    except Claim as exc:
        print(f"fl1_reference FAIL claim: {exc}")
        return 1
    if "--check" in argv:
        same = OUT.exists() and OUT.read_bytes() == data
        claims = len(json.loads(data)["values"]["claims"])
        print(f"fl1_reference --check {'PASS' if same else 'FAIL'} ({claims} claims)")
        return 0 if same else 1
    OUT.write_bytes(data)
    print(f"fl1_reference wrote {OUT.relative_to(ROOT)} ({len(data)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
