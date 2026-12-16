# ruff: noqa: N802, N803, N806, N818
# The derivation's physical symbols (T, P, Z, D for mpf) and the `Claim` exception, as in
# x08_reference.py.
"""Reference values for `docs/derivations/STAB1-trial-coverage.md` (LINE07-STAB1).

The tangent-plane test of one fluid phase on the three binary faces of the X08 Peng-Robinson
system (`docs/derivations/X08-decanter-registration.md` section 2, system PR: W, H, HO) at
P = 101 325 Pa, judged by an oracle that does not search: a dense scan of the tangent-plane
distance on the two outer real roots of the cubic (the smallest and the largest root Z > B), in
the logit u = ln(x1/x2) over [-U, U] at two steps, with every stationary point refined at 50
digits. The PR arithmetic is the X08 generator's independent 50-digit implementation
(`x08_reference.py` beside this file; it imports nothing of OpenFlowsheet).

What is computed, per registered state (a feed z on its least-Gibbs root at (T, P)):
- the plane d_i = ln z_i + ln phi_i(z) and the starts of the trial sets: Wilson vapour (z K),
  Wilson liquid (z / K), the ideal-gas stationary point exp(d), the near-pure vertices; for each,
  the root count and the least-Gibbs root at its composition (which branch the envelope takes);
- per outer branch b (smallest, largest root): every local minimum of tpd_b(x) = sum x_i (ln x_i
  + ln phi_i^b(x) - d_i), with x, tpd, tm* = 1 - exp(-tpd), W = x exp(-tpd), the root count, and
  whether b is the least-Gibbs root there; the trivial minimum (x = z on the reference root);
- the switching points of the envelope (the smallest and largest roots of equal Gibbs energy),
  which are its concave kinks, and the envelope basins they bound;
- the oracle's verdict: unstable iff the least non-trivial branch minimum has tm* < -tau_tm.
Plus, on the W/H face at z = (0.1, 99.9) mol: the fixed-T split at 340 K, the PH answer at the
target H = n h_L(341 K, z) (the v1 answer's enthalpy), and the bubble point (where the vapour
branch's tm* vanishes). Fix round (LINE07-STAB1-FIX): state SB-300, codex's synthetic binary
(`INPUTS["synthetic"]`, its own P, its three-root windows scanned at `windows_step`), where the
reference is a stationary maximum; the default skip rule S and the draft rule S0 side by side; the
production probe's values (`stab1_panel_probe.py`) as cross-checks.

Every claim the derivation makes about these numbers is asserted here; the script refuses to
emit when one fails (rule 4). Refined values are recomputed at 60 digits and must agree with the
50-digit chain to 1e-40 relative (the scan itself runs once, at 20 digits; its two steps must find
the same stationary points).

    PATH=<main>/.venv/bin:$PATH python docs/derivations/scripts/stab1_reference.py          # write
    PATH=<main>/.venv/bin:$PATH python docs/derivations/scripts/stab1_reference.py --check
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

from mpmath import exp, findroot, log, mp, mpf, sqrt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = HERE / "stab1_reference.json"
X08_JSON = ROOT / "benchmarks" / "x08" / "reference.json"
DIGITS = 40
SCAN_DPS = 20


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
    "system": "X08 registration section 2, system PR (W, H, HO); its three binary faces; and "
    "codex's synthetic binary SB (STAB1-CHK item 2), state SB-300",
    "P": "101325",
    "synthetic": {
        "SB": {
            "components": ["S1", "S2"],
            "T_c": "343.235",
            "P_c": "1256981",
            "omega": "0",
            "k_ij": "0.775",
            "M": "0.1",
            "cp_ig_b0": "4",
            "source": "docs/derivations/STAB1-CHK-codex.md item 2 (both components equal, k_ij "
            "symmetric); M and cp_ig_b0 enter no tangent-plane quantity",
        },
    },
    "tau_tm": "1e-8",
    "tau_comp": "1e-6",
    "wilson_constant": "5.373",
    "near_pure_others": "1e-10",
    "scan": {
        "variable": "u = ln(x1/x2)",
        "U_inner": "20",
        "step_inner": "0.1",
        "U": "160",
        "step_outer": "0.5",
        "check": "the same grid at half both steps",
        "digits": str(SCAN_DPS),
        "why_U": "the aqueous minimum on W/HO lies at u = 124 (x_HO = 1.8e-54, 340 K)",
        "windows_step": "0.002",
        "why_windows": "a state's three-root windows narrower than step_inner (SB-300: x1 in "
        "(0.892, 0.903) and (0.097, 0.108)) are scanned at windows_step (halved for the check)",
    },  # fmt: skip
    "states": {
        "WH-340": {
            "face": ["W", "H"],
            "n_mol": ["0.1", "99.9"],
            "T": "340",
            "why": "the defect (codex STAB-1, FL1 check claim 3): v1 certifies single L1",
        },
        "WH-341": {
            "face": ["W", "H"],
            "n_mol": ["0.1", "99.9"],
            "T": "341",
            "why": "the defect at the T of the v1 PH answer",
        },
        "WH-339": {
            "face": ["W", "H"],
            "n_mol": ["0.1", "99.9"],
            "T": "339",
            "why": "the defect one kelvin above the bubble point",
        },
        "WH-338": {
            "face": ["W", "H"],
            "n_mol": ["0.1", "99.9"],
            "T": "338",
            "why": "stable side of the bubble point: the vapour minimum is positive and is "
            "the least non-trivial minimum, so tm_min tells whether it was reached",
        },
        "WH-z2-335": {
            "face": ["W", "H"],
            "n_mol": ["0.2", "99.8"],
            "T": "335",
            "why": "two negative basins on two branches (aqueous liquid, vapour): the "
            "witness must be the deeper (aqueous), which v1 already finds",
        },
        "WO-340": {
            "face": ["W", "HO"],
            "n_mol": ["0.1", "99.9"],
            "T": "340",
            "why": "feed in the one-root region; aqueous liquid and vapour minima both "
            "near the W vertex on different branches; stable",
        },
        "WO-z5-380": {
            "face": ["W", "HO"],
            "n_mol": ["5", "95"],
            "T": "380",
            "why": "vapour witness at the W vertex, where the envelope takes the "
            "vapour root: the liquid-branch twin reaches the aqueous minimum",
        },
        "HO-z5-450": {
            "face": ["H", "HO"],
            "n_mol": ["5", "95"],
            "T": "450",
            "why": "near-ideal face (k_ij = 0), Wilson K accurate: stable control",
        },
        "HO-z5-500": {
            "face": ["H", "HO"],
            "n_mol": ["5", "95"],
            "T": "500",
            "why": "near-ideal face: vapour witness v1 already finds (control)",
        },
        "SB-300": {
            "face": ["S1", "S2"],
            "system": "SB",
            "P": "1000000",
            "n_mol": ["0.89621", "0.10379"],
            "T": "300",
            "scan_windows": [["-2.40", "-2.05"], ["2.05", "2.40"]],
            "why": "codex STAB1-CHK item 2: the reference is a stationary maximum of its own "
            "(largest of three) root, so the equal-K Wilson starts end trivial there on root 2; "
            "the draft skip rule fired on that end, while exp(d) held on the largest root ends "
            "elsewhere (x1 0.877, tm* -1.9e-4): endpoint equivalence fails; the near-pure jobs "
            "find the deeper witness, so the verdict does not depend on the skip",
        },
    },
    "ph": {
        "state": "WH-340",
        "T_target": "341",
        "rule": "H = n h(341 K, z) on the least-Gibbs (liquid) root: the v1 answer's enthalpy",
    },
    "measured": {
        "source": "docs/derivations/STAB-1-codex.md (codex on wp/RR f7952f53), verbatim numbers",
        "v1_tm_min_WH340": "0.56282754",
        "wilson_vapour_x1_WH340": "0.00033634",
        "wilson_liquid_x1_WH340": "0.00296927",
        "exp_d_x1_WH340": "0.10614944",
        "tm_star_WH340": "-0.043274496",
        "y_W_WH340": "0.10070038",
        "scan_tpd_WH340": "-0.04236432",
        "scan_tpd_WH341": "-0.07020451",
        "ph_H": "-2329502.22802",
        "ph_T": "339.998060949665",
        "ph_x_W": "0.000583773154",
        "ph_y_W": "0.0612288557",
        "ph_beta_V": "0.00686332393",
        "ph_dG_RT": "0.012189",
        "tp340_beta_V": "0.00687848",
        "codex_stab1_chk": {
            "source": "docs/derivations/STAB1-CHK-codex.md item 2 (codex on f7952f53), verbatim",
            "SB300_g_roots": ["-0.41112362", "-0.40926273", "-0.41170414"],
            "SB300_F_z1_minus_1e-5": "5.10623e-5",
            "SB300_F_z1_plus_1e-5": "-5.11937e-5",
            "SB300_exp_d_end_x1": "0.877047302543",
            "SB300_exp_d_end_tm_star": "-0.00019227065027",
            "SB300_near_pure_deeper_tm_star": "-0.14678898",
        },
        "fix_round_probe": {
            "source": "docs/derivations/scripts/stab1_panel_probe.py at f7952f53 (fix round), repr",
            "SB300_job2_x1": "0.8770473025430295",
            "SB300_job2_tm_star": "-0.00019227065024951528",
            "SB300_near_pure_S1_tm_star": "-0.14678898052322253",
            "SB300_near_pure_S2_x1": "0.8770473025432519",
            "WO340_job2_rescored_tm_star": "0.7571601579334012",
            "least_retained_score_of_v1_jobs_without_a_witness": "1.0289247232009302e-10",
        },
    },
}


def s(x: Any, digits: int = DIGITS) -> str:
    return mp.nstr(x, digits, strip_zeros=False, min_fixed=-5, max_fixed=8)


def close(a: Any, b: Any, tol: Any) -> bool:
    return abs(mpf(a) - mpf(b)) <= mpf(tol)


# ------------------------------------------------------------------------------------------------
# The cubic at a composition: every root, ln phi on a given root, the residual Gibbs energy
# ------------------------------------------------------------------------------------------------
def at(pr: Any, T: Any, P: Any, x: list) -> tuple[list, tuple]:
    Z, aux = pr.Zroots(T, P, x)
    claim(len(Z) in (1, 3), "the PR cubic has one or three admissible roots at every point used")
    return Z, aux


def lnphi_z(pr: Any, x: list, Z: Any, aux: tuple) -> list:
    """`PR.lnphi`'s formula on the given root."""
    aij, am, _dam, bm, A, B = aux
    s2 = sqrt(2)
    L = log((Z + (1 + s2) * B) / (Z + (1 - s2) * B))
    out = []
    for i in range(pr.n):
        sa = sum(x[j] * aij[i][j] for j in range(pr.n))
        out.append(
            pr.b[i] / bm * (Z - 1)
            - log(Z - B)
            - A / (2 * s2 * B) * (2 * sa / am - pr.b[i] / bm) * L
        )
    return out


def gres(pr: Any, Z: Any, aux: tuple) -> Any:
    """sum_i x_i ln phi_i on root Z (the least is the least-Gibbs root at x)."""
    return pr.gres(Z, aux[4], aux[5])


def xu(u: Any) -> list:
    return [1 / (1 + exp(-u)), 1 / (1 + exp(u))]


def ux(x: list) -> Any:
    return log(x[0] / x[1])


def pick(Z: list, branch: str) -> Any:
    return Z[0] if branch == "smallest" else Z[-1]


def tpd_F(pr: Any, T: Any, P: Any, x: list, d: list, branch: str) -> tuple[Any, Any, int]:
    """tpd on the branch and F = d tpd / d x1 along the face (its sign is that of d tpd / du)."""
    Z, aux = at(pr, T, P, x)
    lp = lnphi_z(pr, x, pick(Z, branch), aux)
    g = [log(x[i]) + lp[i] - d[i] for i in range(2)]
    return x[0] * g[0] + x[1] * g[1], g[0] - g[1], len(Z)


# ------------------------------------------------------------------------------------------------
# One state
# ------------------------------------------------------------------------------------------------
def plane(pr: Any, T: Any, P: Any, z: list) -> dict[str, Any]:
    Z, aux = at(pr, T, P, z)
    g = [gres(pr, q, aux) for q in Z]
    k = min(range(len(Z)), key=lambda i: g[i])
    claim(k != 1 or len(Z) == 1, "the reference is never the middle root")
    lp = lnphi_z(pr, z, Z[k], aux)
    claim(all(abs(a - b) < mpf(10) ** (-mp.dps + 5)
              for a, b in zip(lp, pr.lnphi(T, P, z, "liquid" if k == 0 else "vapour"),
                              strict=True)),
          "lnphi_z reproduces x08_reference PR.lnphi on the reference root")  # fmt: skip
    d = [log(z[i]) + lp[i] for i in range(2)]
    branches = ["smallest", "largest"] if len(Z) == 1 else ["smallest" if k == 0 else "largest"]
    return {"Z": Z, "root": k, "count": len(Z), "d": d, "ref_branches": branches}


def start_region(pr: Any, T: Any, P: Any, w: list) -> dict[str, Any]:
    t = sum(w)
    x = [w[0] / t, w[1] / t]
    Z, aux = at(pr, T, P, x)
    g = [gres(pr, q, aux) for q in Z]
    k = min(range(len(Z)), key=lambda i: g[i])
    return {"x1": x[0], "u": ux(x), "count": len(Z),
            "envelope_root": "only" if len(Z) == 1
            else ("smallest" if k == 0 else "largest")}  # fmt: skip


def grid(halve: bool, windows: list | None = None) -> list:
    """u from -U to U: step_outer beyond U_inner, step_inner inside (both halved for the check);
    inside each of a state's `scan_windows`, windows_step instead (halved for the check)."""
    sc = INPUTS["scan"]
    ui, uo = mpf(sc["U_inner"]), mpf(sc["U"])
    hi, ho = mpf(sc["step_inner"]), mpf(sc["step_outer"])
    if halve:
        hi, ho = hi / 2, ho / 2
    out = []
    u = -uo
    while u < -ui:
        out.append(u)
        u += ho
    k = 0
    while -ui + k * hi < ui:
        out.append(-ui + k * hi)
        k += 1
    u = ui
    while u <= uo:
        out.append(u)
        u += ho
    if windows:
        hw = mpf(sc["windows_step"]) / (2 if halve else 1)
        spans = [(mpf(a), mpf(b)) for a, b in windows]
        out = [u for u in out if not any(a <= u <= b for a, b in spans)]
        for a, b in spans:
            k = 0
            while a + k * hw <= b:
                out.append(a + k * hw)
                k += 1
        out.sort()
    return out


def scan(pr: Any, T: Any, P: Any, d: list, us: list) -> list[dict[str, Any]]:
    pts = []
    for u in us:
        x = xu(u)
        Z, aux = at(pr, T, P, x)
        row: dict[str, Any] = {"u": u, "count": len(Z)}
        for b in ("smallest", "largest"):
            lp = lnphi_z(pr, x, pick(Z, b), aux)
            g = [log(x[i]) + lp[i] - d[i] for i in range(2)]
            row[b] = (x[0] * g[0] + x[1] * g[1], g[0] - g[1], gres(pr, pick(Z, b), aux))
        if len(Z) == 3:
            claim(
                gres(pr, Z[1], aux) > min(row["smallest"][2], row["largest"][2]),
                "Lemma 1: the middle root never has the least Gibbs energy (every scanned point)",
            )
        pts.append(row)
    return pts


def brackets(pts: list, branch: str, kind: str) -> list[tuple[Any, Any]]:
    """Sign changes of F on a branch between neighbours of equal root count: minima (- to +),
    maxima (+ to -)."""
    out = []
    for a, b in zip(pts, pts[1:], strict=False):
        if a["count"] != b["count"]:
            continue
        fa, fb = a[branch][1], b[branch][1]
        if (kind == "min" and fa < 0 <= fb) or (kind == "max" and fa > 0 >= fb):
            out.append((a["u"], b["u"]))
    return out


def switches(pts: list) -> list[tuple[Any, Any]]:
    out = []
    for a, b in zip(pts, pts[1:], strict=False):
        if a["count"] == b["count"] == 3:
            da = a["smallest"][2] - a["largest"][2]
            db = b["smallest"][2] - b["largest"][2]
            if da * db < 0:
                out.append((a["u"], b["u"]))
    return out


def refine_stationary(pr: Any, T: Any, P: Any, d: list, branch: str, br: tuple) -> Any:
    def f(u: Any) -> Any:
        return tpd_F(pr, T, P, xu(u), d, branch)[1]

    u = findroot(f, (mpf(br[0]), mpf(br[1])), solver="anderson")
    claim(mpf(br[0]) - mpf("1e-30") <= u <= mpf(br[1]) + mpf("1e-30"),
          "every refined stationary point lies inside its scan bracket")  # fmt: skip
    return u


def refine_switch(pr: Any, T: Any, P: Any, br: tuple) -> Any:
    def f(u: Any) -> Any:
        x = xu(u)
        Z, aux = at(pr, T, P, x)
        return gres(pr, Z[0], aux) - gres(pr, Z[-1], aux)

    return findroot(f, (mpf(br[0]), mpf(br[1])), solver="anderson")


def state(name: str, spec: dict[str, Any], scans: dict[str, Any]) -> dict[str, Any]:  # noqa: C901
    c = X.setup()
    if "system" in spec:  # a synthetic system: its components join the X08 PR inputs here only
        syn = INPUTS["synthetic"][spec["system"]]
        for comp in syn["components"]:
            for key in ("T_c", "P_c", "omega", "M", "cp_ig_b0"):
                c["PR"][key][comp] = D(syn[key])
        c["PR"]["kij"]["|".join(syn["components"])] = D(syn["k_ij"])
    pr = X.PR(c, tuple(spec["face"]))
    T, P = D(spec["T"]), D(spec.get("P", INPUTS["P"]))
    n = [D(v) for v in spec["n_mol"]]
    z = [n[0] / sum(n), n[1] / sum(n)]
    ref = plane(pr, T, P, z)
    d = ref["d"]
    tc, pc, om = pr.Tc, pr.Pc, pr.w
    K = [
        pc[i] / P * exp(D(INPUTS["wilson_constant"]) * (1 + om[i]) * (1 - tc[i] / T))
        for i in range(2)
    ]
    starts = {
        "wilson_vapour": start_region(pr, T, P, [z[0] * K[0], z[1] * K[1]]),
        "wilson_liquid": start_region(pr, T, P, [z[0] / K[0], z[1] / K[1]]),
        "ideal_vapour": start_region(pr, T, P, [exp(d[0]), exp(d[1])]),
        f"near_pure[{spec['face'][0]}]": start_region(
            pr, T, P, [mpf(1), D(INPUTS["near_pure_others"])]
        ),
        f"near_pure[{spec['face'][1]}]": start_region(
            pr, T, P, [D(INPUTS["near_pure_others"]), mpf(1)]
        ),
    }
    if name not in scans:  # the scan does not depend on the refinement's precision
        with mp.workdps(SCAN_DPS):
            dd = [+v for v in d]
            win = spec.get("scan_windows")
            scans[name] = (
                scan(pr, T, P, dd, grid(False, win)),
                scan(pr, T, P, dd, grid(True, win)),
            )
    coarse, fine = scans[name]
    tau_comp, tau_tm = D(INPUTS["tau_comp"]), D(INPUTS["tau_tm"])
    out: dict[str, Any] = {
        "z": [s(v) for v in z], "T": spec["T"], "reference_root": ref["root"],
        "reference_root_count": ref["count"], "d": [s(v) for v in d],
        "wilson_K": [s(v) for v in K],
        "starts": {k: {"x1": s(v["x1"]), "u": s(v["u"]), "root_count": v["count"],
                       "envelope_root": v["envelope_root"]} for k, v in starts.items()},
    }  # fmt: skip
    # the reference is a stationary point of its own root's tpd (F(z) = 0 by the plane's d); which
    # kind, from F's sign at z1 -/+ 1e-5 on that root (a binary has one composition direction)
    refb = "largest" if ref["root"] == len(ref["Z"]) - 1 and ref["count"] == 3 else "smallest"
    hz = mpf("1e-5")
    Fm, cm = tpd_F(pr, T, P, [z[0] - hz, z[1] + hz], d, refb)[1:]
    Fp, cp = tpd_F(pr, T, P, [z[0] + hz, z[1] - hz], d, refb)[1:]
    claim(cm == cp == ref["count"], "the reference's root count holds at z1 -/+ 1e-5")
    out["reference_stationary"] = {
        "kind": "minimum" if Fm < 0 < Fp else "maximum" if Fm > 0 > Fp else "other",
        "F_at_z1_minus_1e-5": s(Fm), "F_at_z1_plus_1e-5": s(Fp),
    }  # fmt: skip
    minima: list[dict[str, Any]] = []
    branches: dict[str, Any] = {}
    for b in ("smallest", "largest"):
        bc, bf = brackets(coarse, b, "min"), brackets(fine, b, "min")
        claim(len(bc) == len(bf), "the scan's two steps find the same number of minima per branch")
        mins = []
        for br, brf in zip(bc, bf, strict=True):
            u = refine_stationary(pr, T, P, d, b, br)
            claim(
                mpf(brf[0]) - mpf("1e-30") <= u <= mpf(brf[1]) + mpf("1e-30"),
                "the fine scan brackets the same stationary points as the coarse scan",
            )
            x = xu(u)
            tpd, F, cnt = tpd_F(pr, T, P, x, d, b)
            claim(abs(F) < mpf(10) ** (-mp.dps + 8), "every refined stationary point has F = 0")
            Z, aux = at(pr, T, P, x)
            gs = [gres(pr, q, aux) for q in Z]
            least = min(range(len(Z)), key=lambda i: gs[i])
            on_least = (b == "smallest" and least == 0) or (b == "largest" and least == len(Z) - 1)
            trivial = (
                max(abs(x[0] - z[0]), abs(x[1] - z[1])) <= tau_comp and b in ref["ref_branches"]
            )
            tm = 1 - exp(-tpd)
            if trivial:
                claim(abs(tpd) < mpf("1e-40"), "a trivial minimum has tpd = 0 to 1e-40")
                tpd = tm = mpf(0)
            row = {"branch": b, "u": s(u), "x": [s(v) for v in x], "tpd": s(tpd), "tm_star": s(tm),
                   "W": [s(v * exp(-tpd)) for v in x], "root_count": cnt,
                   "branch_is_least_gibbs": on_least, "trivial": trivial}  # fmt: skip
            mins.append(row)
            minima.append({**row, "_tm": tm, "_least": on_least, "_trivial": trivial, "_u": u,
                           "_x": x, "_tpd": tpd})  # fmt: skip
        branches[b] = {"minima": mins, "maxima_brackets": len(brackets(coarse, b, "max"))}
    out["branches"] = branches
    claim(
        out["reference_stationary"]["kind"] != "minimum" or any(m["_trivial"] for m in minima),
        "every state whose reference is a local minimum of its root's tpd has it as a (trivial) "
        "branch minimum of the scan",
    )
    nontrivial = [m for m in minima if not m["_trivial"]]
    least = min(nontrivial, key=lambda m: m["_tm"]) if nontrivial else None
    if least is not None:
        claim(
            least["_least"] or least["_tm"] >= 0,
            "Lemma 2: the least branch minimum, if negative, lies where its branch is least-Gibbs",
        )
    grid_env = min(min(p["smallest"][0], p["largest"][0]) for p in fine)
    least_tpd = min([mpf(m["tpd"]) for m in nontrivial] + [mpf(0)])
    claim(
        grid_env >= least_tpd - mpf("1e-12"),
        "no scanned point lies below the least refined minimum (both steps' grids)",
    )
    sw = [refine_switch(pr, T, P, br) for br in switches(coarse)]
    out["switches_u"] = [s(v) for v in sw]
    out["switches_x1"] = [s(xu(v)[0]) for v in sw]
    out["oracle"] = {
        "result": "fail" if least is not None and least["_tm"] < -tau_tm else "pass",
        "least_nontrivial": None if least is None else
        {"branch": least["branch"], "x": least["x"], "tm_star": least["tm_star"], "W": least["W"]},
        "grid_envelope_min_tpd": s(grid_env, 12),
    }  # fmt: skip

    # -- where each start's 1-D descent ends: on the envelope (v1's rule) and held on the largest
    # root (v2's ideal_vapour job). The walk follows the sign of F on the fine grid (d tpd / du =
    # x1 x2 F; the tpd values themselves are flat to below 20 digits near a vertex), on the
    # least-Gibbs branch at each point (the envelope; continuous by Lemma 1, also at folds) or on
    # the held branch, and stops at the first F sign change from - to +: a minimum bracket ------
    def end(start_u: Any, held: str | None) -> dict[str, Any]:
        if abs(xu(start_u)[0] - z[0]) < mpf(10) ** (-mp.dps + 10) and (
            held is None or held in ref["ref_branches"]
        ):
            # a start at z on the reference's root: the gradient vanishes there, so the
            # minimiser ends at its start, converged and trivial, whatever kind of stationary
            # point z is (SB-300: a maximum)
            return {"branch": held or refb, "x1": s(z[0]), "trivial": True, "tm_star": s(mpf(0)),
                    "root_count": ref["count"], "branch_is_least_gibbs": True,
                    "stationary_start": True}  # fmt: skip

        def br(i: int) -> str:
            p = fine[i]
            return held or ("smallest" if p["smallest"][2] <= p["largest"][2] else "largest")

        k = min(range(len(fine)), key=lambda i: abs(fine[i]["u"] - start_u))
        step = 1 if fine[k][br(k)][1] < 0 else -1
        while 0 < k + step < len(fine) - 1:
            if (fine[k + step][br(k + step)][1] < 0) != (step == 1):
                break
            k += step
        lo, hi = (k, k + 1) if step == 1 else (k - 1, k)
        claim(
            0 <= lo and hi < len(fine) - 1 and lo > 0, "every descent ends at an interior bracket"
        )
        claim(br(lo) == br(hi), "no descent ends at a kink of the envelope (its kinks are concave)")
        b = br(lo)
        cands = [
            m
            for m in minima
            if m["branch"] == b
            and fine[lo]["u"] - mpf("1e-30") <= m["_u"] <= fine[hi]["u"] + mpf("1e-30")
        ]
        claim(len(cands) == 1, "every descent ends in a bracket holding one refined minimum of its "
              "branch")  # fmt: skip
        m = cands[0]
        e = {"branch": b, "x1": m["x"][0], "trivial": m["_trivial"], "tm_star": m["tm_star"],
             "root_count": m["root_count"], "branch_is_least_gibbs": m["_least"],
             "stationary_start": False}  # fmt: skip
        if not m["_least"] and not m["_trivial"]:
            # superseded: rescored on the least-Gibbs root at its W (STAB1 sec 6.3), W = x s with
            # s = exp(-tpd_b): tm*_least(W) = 1 + s (tpd_least(x) + ln s - 1)
            xm = m["_x"]
            Zm, auxm = at(pr, T, P, xm)
            gm = [gres(pr, q, auxm) for q in Zm]
            lpm = lnphi_z(pr, xm, Zm[min(range(len(Zm)), key=lambda i: gm[i])], auxm)
            tpd_l = sum(xm[i] * (log(xm[i]) + lpm[i] - d[i]) for i in range(2))
            sc = exp(-m["_tpd"])
            e["rescored_tm_star"] = s(1 + sc * (tpd_l + log(sc) - 1))
        return e

    order = ["wilson_vapour", "wilson_liquid"] + [f"near_pure[{c}]" for c in spec["face"]]
    v1_starts = order
    for k, v in starts.items():
        out["starts"][k]["envelope_descent_ends"] = end(v["u"], None)
        out["starts"][k]["largest_descent_ends"] = end(v["u"], "largest")
    # the draft skip rule S0 (Amendment 5 as first proposed, rejected for now): an envelope v1 job
    # ended converged on the largest of three roots; the measurement counted trivial ends too
    trig = [
        k for k in v1_starts
        if out["starts"][k]["envelope_descent_ends"]["branch"] == "largest"
        and out["starts"][k]["envelope_descent_ends"]["root_count"] == 3
    ]  # fmt: skip
    out["draft_skip_S0"] = {
        "fires": bool(trig),
        "trigger_trivial_only": bool(trig)
        and all(out["starts"][k]["envelope_descent_ends"]["trivial"] for k in trig),
        "fires_excluding_trivial": any(
            not out["starts"][k]["envelope_descent_ends"]["trivial"] for k in trig
        ),
        "triggers": trig,
    }
    # the held job's first evaluation: tm* at W = exp(d) (unnormalised) on the largest root
    w0 = [exp(d[0]), exp(d[1])]
    x0 = [w0[0] / sum(w0), w0[1] / sum(w0)]
    Z0, aux0 = at(pr, T, P, x0)
    lp0 = lnphi_z(pr, x0, Z0[-1], aux0)
    out["tm_star_at_exp_d_on_largest"] = s(
        1 + sum(w0[i] * (d[i] + lp0[i] - d[i] - 1) for i in range(2))
    )

    # -- the expected reports: each job's end from its descent, scored as the amendment says ----
    def report(jobs: list[tuple[str, dict[str, Any]]]) -> dict[str, Any]:
        """STAB1 sec 6.2-6.3 and 64-n on the emulated ends: a stationary end is a minimum (tm_min);
        a superseded end is none, but its rescored value can be a witness; tm_min also takes the
        witness. Retention is not emulated: the panel probe measures that no v1 job retains a
        witness its end does not carry (stab1_panel_probe.py)."""
        wit, tmin = None, None
        for trial, e in jobs:
            if e["trivial"]:
                continue
            if e["branch_is_least_gibbs"]:  # stationary
                tm = mpf(e["tm_star"])
                tmin = tm if tmin is None or tm < tmin else tmin
            else:  # superseded (a held job's end off its least-Gibbs root): no minimum
                tm = mpf(e["rescored_tm_star"])
            if tm < -tau_tm and (wit is None or tm < wit[1]):
                wit = (trial, tm, e["x1"])
        if wit is not None and (tmin is None or wit[1] < tmin):
            tmin = wit[1]
        return {
            "result": "fail" if wit else "pass",
            "tm_min": None if tmin is None else s(tmin),
            "witness": None
            if wit is None
            else {"trial": wit[0], "tm_star": s(wit[1]), "x1": wit[2]},
        }

    v1_jobs = [(k, out["starts"][k]["envelope_descent_ends"]) for k in order]
    held = out["starts"]["ideal_vapour"]["largest_descent_ends"]
    v1_report = report(v1_jobs)
    # the default skip rule S (fix round): job 2 is not run once a witness is retained
    skip = v1_report["witness"] is not None
    out["skip_rule_predicts_skip"] = skip
    v2_jobs = v1_jobs + ([] if skip else [("ideal_vapour", held)])
    ideal_class = ("trivial" if held["trivial"] else
                   "superseded" if not held["branch_is_least_gibbs"] else "stationary")  # fmt: skip
    ideal_witness = (not held["trivial"]) and mpf(
        held["tm_star"] if held["branch_is_least_gibbs"] else held["rescored_tm_star"]
    ) < -tau_tm
    gains = ideal_class == "stationary" and not any(
        not e["trivial"] and e["branch_is_least_gibbs"]
        and abs(mpf(e["x1"]) - mpf(held["x1"])) <= tau_comp for _, e in v1_jobs
    )  # fmt: skip
    out["expected"] = {
        "v1": v1_report,
        "v2": report(v2_jobs),
        "v2_skip_off": report(v1_jobs + [("ideal_vapour", held)]),
        "ideal_vapour_job": {"run": not skip, "class": None if skip else ideal_class,
                             "witness": False if skip else ideal_witness},
        "ideal_vapour_job_skip_off": {"run": True, "class": ideal_class, "witness": ideal_witness,
                                      "adds_a_minimum": gains},
    }  # fmt: skip
    claim(
        out["expected"]["v2"]["result"] == out["oracle"]["result"],
        "on every panel state the expected v2 verdict is the oracle's",
    )
    if out["oracle"]["result"] == "fail":
        claim(
            close(
                out["expected"]["v2"]["witness"]["tm_star"],
                out["oracle"]["least_nontrivial"]["tm_star"],
                "1e-35",
            ),
            "on every unstable panel state v2's expected witness is the oracle's least",
        )
    else:
        lst = out["oracle"]["least_nontrivial"]
        claim(
            lst is None
            or not lst["branch"]
            or close(out["expected"]["v2"]["tm_min"], lst["tm_star"], "1e-35"),
            "on every stable panel state v2's expected tm_min is the oracle's least non-trivial "
            "minimum",
        )
    out["_minima"] = minima
    out["_sw"] = sw
    out["_starts"] = starts
    out["_pr"], out["_T"], out["_P"], out["_z"], out["_d"] = pr, T, P, z, d
    return out


def envelope_basin(minimum_u: Any, sw: list, maxima: list) -> tuple[Any, Any]:
    """The envelope's descent interval around a minimum: bounded by the nearest concave kinks
    (switching points) or smooth maxima on either side."""
    walls = sorted(list(sw) + list(maxima))
    lo = max([w for w in walls if w < minimum_u], default=mpf("-inf"))
    hi = min([w for w in walls if w > minimum_u], default=mpf("inf"))
    return lo, hi


# ------------------------------------------------------------------------------------------------
# The W/H two-phase answers at z = (0.1, 99.9) mol
# ------------------------------------------------------------------------------------------------
def split_tp(pr: Any, T: Any, P: Any, z: list, guess: tuple) -> dict[str, Any]:
    def F(u: Any, y: Any, beta: Any) -> tuple:
        x, yy = [exp(u), 1 - exp(u)], [y, 1 - y]
        fl, fv = pr.lnf(T, P, x, "liquid"), pr.lnf(T, P, yy, "vapour")
        return (fl[0] - fv[0], fl[1] - fv[1], (1 - beta) * x[0] + beta * y - z[0])

    u, y, beta = findroot(F, (log(guess[0]), guess[1], guess[2]))
    return {"x": [exp(u), 1 - exp(u)], "y": [y, 1 - y], "beta": beta}


def split_ph(pr: Any, P: Any, z: list, h_target: Any, guess: tuple) -> dict[str, Any]:
    def F(T: Any, u: Any, y: Any, beta: Any) -> tuple:
        x, yy = [exp(u), 1 - exp(u)], [y, 1 - y]
        fl, fv = pr.lnf(T, P, x, "liquid"), pr.lnf(T, P, yy, "vapour")
        hm = (1 - beta) * pr.h(T, P, x, "liquid") + beta * pr.h(T, P, yy, "vapour")
        return (fl[0] - fv[0], fl[1] - fv[1], (1 - beta) * x[0] + beta * y - z[0],
                (hm - h_target) / 1000)  # fmt: skip

    T, u, y, beta = findroot(F, (guess[0], log(guess[1]), guess[2], guess[3]))
    return {"T": T, "x": [exp(u), 1 - exp(u)], "y": [y, 1 - y], "beta": beta}


def bubble(pr: Any, P: Any, z: list, guess: tuple) -> dict[str, Any]:
    """The bubble point: the vapour branch's stationary point has sum W = 1 (tm* = 0)."""

    def F(T: Any, y: Any) -> tuple:
        lpl = pr.lnphi(T, P, z, "liquid")
        lpv = pr.lnphi(T, P, [y, 1 - y], "vapour")
        return (log(y) + lpv[0] - log(z[0]) - lpl[0], log(1 - y) + lpv[1] - log(z[1]) - lpl[1])

    T, y = findroot(F, guess)
    return {"T": T, "y": [y, 1 - y]}


def two_phase_stability(pr: Any, T: Any, P: Any, x: list, y: list, label: str) -> dict[str, Any]:
    """The oracle at a two-phase answer: the plane of L1 at x; y must be a trivial point of the
    largest branch (tm* = 0) and no branch minimum may be negative."""
    with mp.workdps(SCAN_DPS):
        d20 = [log(x[i]) + pr.lnphi(T, P, x, "liquid")[i] for i in range(2)]
        pts = scan(pr, T, P, d20, grid(False))
    d = [log(x[i]) + pr.lnphi(T, P, x, "liquid")[i] for i in range(2)]
    least = mpf("inf")
    vap = None
    for b in ("smallest", "largest"):
        for br in brackets(pts, b, "min"):
            u = refine_stationary(pr, T, P, d, b, br)
            xx = xu(u)
            tpd = tpd_F(pr, T, P, xx, d, b)[0]
            if b == "smallest" and max(abs(xx[0] - x[0]), abs(xx[1] - x[1])) <= mpf("1e-6"):
                continue
            if b == "largest" and max(abs(xx[0] - y[0]), abs(xx[1] - y[1])) <= mpf("1e-6"):
                vap = 1 - exp(-tpd)
                continue
            least = min(least, 1 - exp(-tpd))
    claim(
        vap is not None and abs(vap) < mpf("1e-30"),
        f"{label}: the vapour of the answer is a stationary point of the largest branch, tm* = 0",
    )
    claim(least > 0, f"{label}: no other branch minimum is negative (the answer is stable)")
    return {"vapour_tm_star_below_1e-30": True, "least_other_tm_star": s(least)}


def compute(scans: dict[str, Any]) -> dict[str, Any]:  # noqa: C901 - one chain, kept together
    CLAIMS.clear()
    x08 = json.loads(X08_JSON.read_text("utf-8"))
    claim(
        x08["inputs"]["PR"] == X.INPUTS["PR"],
        "the PR inputs are benchmarks/x08/reference.json's inputs.PR",
    )
    tau_tm = D(INPUTS["tau_tm"])
    out: dict[str, Any] = {"states": {}}
    st = {name: state(name, spec, scans) for name, spec in INPUTS["states"].items()}
    meas = INPUTS["measured"]

    # -- the defect: the vapour basin is a basin of the largest branch, entered by no v1 start ----
    for name in ("WH-340", "WH-341", "WH-339"):
        r = st[name]
        vap = [m for m in r["_minima"] if m["branch"] == "largest" and not m["_trivial"]]
        claim(len(vap) == 1, f"{name}: the largest branch has one non-trivial minimum (the vapour)")
        v = vap[0]
        claim(v["_tm"] < -tau_tm and v["_least"], f"{name}: the vapour minimum is negative and "
              "lies where the largest root is least-Gibbs")  # fmt: skip
        claim(r["oracle"]["result"] == "fail", f"{name}: the oracle rejects single L1")
        claim(
            r["reference_root"] == 0 and r["reference_root_count"] == 3,
            f"{name}: the reference is the smallest of three roots",
        )
        lo, hi = envelope_basin(v["_u"], r["_sw"], [])
        for k in ("wilson_vapour", "wilson_liquid"):
            outside = not (lo < r["_starts"][k]["u"] < hi)
            claim(outside and r["_starts"][k]["envelope_root"] == "smallest",
                  f"{name}: the Wilson starts lie outside the vapour minimum's envelope basin, on "
                  "the smallest root")  # fmt: skip
        claim(lo < r["_starts"]["ideal_vapour"]["u"] < hi
              and r["_starts"]["ideal_vapour"]["envelope_root"] == "largest",
              f"{name}: exp(d) lies inside the vapour minimum's envelope basin")  # fmt: skip
        claim(r["branches"]["largest"]["maxima_brackets"] == 0
              and all(p["count"] == 3 for p in scans[name][1]),
              f"{name}: the largest branch exists on the whole face and has no maximum, so "
              "every start held on it descends to the vapour minimum")  # fmt: skip
        se = r["starts"]
        for k in ("wilson_vapour", "wilson_liquid", "near_pure[W]", "near_pure[H]"):
            e = se[k]["envelope_descent_ends"]
            claim(
                e["branch"] == "smallest",
                f"{name}: every v1 start's envelope descent ends on "
                "the smallest branch (the trivial or the aqueous minimum), never at the vapour",
            )
        claim(se["wilson_vapour"]["envelope_descent_ends"]["trivial"]
              and se["wilson_liquid"]["envelope_descent_ends"]["trivial"]
              and se["near_pure[H]"]["envelope_descent_ends"]["trivial"]
              and not se["near_pure[W]"]["envelope_descent_ends"]["trivial"],
              f"{name}: the Wilson and near-pure H starts descend to the feed, near-pure W to the "
              "aqueous minimum (v1's outcomes)")  # fmt: skip
        claim(se["ideal_vapour"]["envelope_descent_ends"]["branch"] == "largest"
              and all(se[k]["largest_descent_ends"]["branch"] == "largest"
                      and not se[k]["largest_descent_ends"]["trivial"] for k in se),
              f"{name}: exp(d) descends to the vapour on the envelope, and every start held on "
              "the largest root descends to the vapour")  # fmt: skip
        claim(not r["skip_rule_predicts_skip"], f"{name}: the skip rule does not drop ideal_vapour")
        claim(
            mpf(r["tm_star_at_exp_d_on_largest"]) < -tau_tm,
            f"{name}: the held job's first "
            "evaluation (W = exp(d) on the largest root) is already a witness",
        )
        out["states"][name] = {
            "vapour_envelope_basin_u": [s(lo), s(hi)],
            "vapour_envelope_basin_x1": [s(xu(lo)[0]), s(xu(hi)[0])],
        }
    r = st["WH-340"]
    v = [m for m in r["_minima"] if m["branch"] == "largest" and not m["_trivial"]][0]
    aq = [m for m in r["_minima"] if m["branch"] == "smallest" and not m["_trivial"]]
    claim(len(aq) == 1 and aq[0]["_tm"] > 0, "WH-340: the one non-trivial smallest-branch minimum "
          "(aqueous) is positive")  # fmt: skip
    claim(
        close(v["_tm"], meas["tm_star_WH340"], "5e-10")
        and close(mpf(v["x"][0]), meas["y_W_WH340"], "5e-9"),
        "WH-340: the vapour minimum reproduces codex's tm* and y_W to their printed digits",
    )
    claim(
        close(aq[0]["_tm"], meas["v1_tm_min_WH340"], "5e-9"),
        "WH-340: v1's measured tm_min is the aqueous minimum (v1 reaches only the smallest branch)",
    )
    sr = r["_starts"]
    claim(close(sr["wilson_vapour"]["x1"], meas["wilson_vapour_x1_WH340"], "5e-9")
          and close(sr["wilson_liquid"]["x1"], meas["wilson_liquid_x1_WH340"], "5e-9")
          and close(sr["ideal_vapour"]["x1"], meas["exp_d_x1_WH340"], "5e-9"),
          "WH-340: the starts' compositions reproduce codex's normalised values")  # fmt: skip
    for nm, key in (("WH-340", "scan_tpd_WH340"), ("WH-341", "scan_tpd_WH341")):
        vv = [m for m in st[nm]["_minima"] if m["branch"] == "largest" and not m["_trivial"]][0]
        claim(
            mpf(vv["tpd"]) - mpf("5e-9") <= mpf(meas[key]) <= mpf(vv["tpd"]) + mpf("1e-6"),
            f"{nm}: codex's scan TPD (8 digits) lies at or above the refined vapour minimum, "
            "within 1e-6",
        )

    # -- the stable side, the second basin, the other faces ------------------------------------
    r = st["WH-338"]
    lst = r["oracle"]["least_nontrivial"]
    claim(
        r["oracle"]["result"] == "pass" and lst["branch"] == "largest" and mpf(lst["tm_star"]) > 0,
        "WH-338: stable, and its least non-trivial minimum is the vapour (positive)",
    )
    r = st["WH-z2-335"]
    neg = [m for m in r["_minima"] if not m["_trivial"] and m["_tm"] < -tau_tm]
    claim(
        {m["branch"] for m in neg} == {"smallest", "largest"}
        and r["oracle"]["least_nontrivial"]["branch"] == "smallest",
        "WH-z2-335: negative minima on both branches; the deeper is the aqueous liquid",
    )
    r = st["WO-340"]
    claim(
        r["reference_root_count"] == 1 and r["oracle"]["result"] == "pass",
        "WO-340: the feed has one root and is stable",
    )
    claim(
        r["_starts"]["ideal_vapour"]["count"] == 3, "WO-340: exp(d) lies in the three-root region"
    )
    r = st["WO-z5-380"]
    sm = [m for m in r["_minima"] if m["branch"] == "smallest" and not m["_trivial"]
          and mpf(m["x"][0]) > mpf("0.99")]  # fmt: skip
    claim(
        len(sm) == 1 and not sm[0]["_least"],
        "WO-z5-380: one aqueous minimum of the smallest branch at the W vertex, where the "
        "largest root is least-Gibbs (the envelope cannot reach it)",
    )
    claim(
        r["_starts"]["near_pure[W]"]["envelope_root"] == "largest",
        "WO-z5-380: at the near-pure W start the envelope takes the largest root",
    )
    claim(
        r["oracle"]["result"] == "fail" and r["oracle"]["least_nontrivial"]["branch"] == "largest",
        "WO-z5-380: the vapour witness is the least",
    )
    # -- the skip rules: S (the default, fix round) and the draft S0 (rejected for now) ---------
    skipped = sorted(k for k, v in st.items() if v["skip_rule_predicts_skip"])
    claim(
        skipped == ["HO-z5-500", "SB-300", "WH-z2-335", "WO-z5-380"],
        "the default skip rule S drops ideal_vapour exactly at WH-z2-335, WO-z5-380, HO-z5-500 "
        "and SB-300, the states where a v1 job already has a witness; job 2 runs at the other six",
    )
    for v in st.values():
        claim(
            v["expected"]["v2_skip_off"]["result"] == v["expected"]["v2"]["result"]
            and v["expected"]["v2_skip_off"]["witness"] == v["expected"]["v2"]["witness"]
            and v["expected"]["v2_skip_off"]["tm_min"] == v["expected"]["v2"]["tm_min"],
            "with S off, the verdict, the reported witness and tm_min are unchanged at every "
            "panel state",
        )
    gain = sorted(k for k, v in st.items()
                  if v["skip_rule_predicts_skip"]
                  and v["expected"]["ideal_vapour_job_skip_off"]["adds_a_minimum"])  # fmt: skip
    claim(
        gain == ["WH-z2-335"],
        "with S off, job 2 adds a minimum (D5's minima) at a skipped state only at WH-z2-335 (the "
        "vapour minimum beside the deeper aqueous witness)",
    )
    fired = sorted(k for k, v in st.items() if v["draft_skip_S0"]["fires"])
    claim(
        fired == ["HO-z5-450", "HO-z5-500", "SB-300", "WO-z5-380"],
        "the draft rule S0 fires at WO-z5-380, HO-z5-450, HO-z5-500 and SB-300",
    )
    for nm in ("WO-z5-380", "HO-z5-450", "HO-z5-500"):
        vmin = [m for m in st[nm]["_minima"] if m["branch"] == "largest" and not m["_trivial"]]
        claim(len(vmin) == 1 and st[nm]["starts"]["ideal_vapour"]["largest_descent_ends"]["x1"]
              == vmin[0]["x"][0] and not st[nm]["draft_skip_S0"]["trigger_trivial_only"],
              f"{nm}: S0's trigger is a non-trivial end, and ideal_vapour held on the largest "
              "root reaches the same (unique) vapour minimum: S0 is exact here")  # fmt: skip
    claim(
        mpf(st["WH-338"]["tm_star_at_exp_d_on_largest"]) > tau_tm,
        "WH-338: the held job's first evaluation is not a witness (a cap there is inconclusive)",
    )

    # -- SB-300 (codex STAB1-CHK item 2): a trivial end at a composition maximum ---------------
    r = st["SB-300"]
    cx = meas["codex_stab1_chk"]
    pr_sb, T_sb, P_sb, z_sb = r["_pr"], r["_T"], r["_P"], r["_z"]
    Zs, auxs = at(pr_sb, T_sb, P_sb, z_sb)
    claim(
        len(Zs) == 3 and r["reference_root"] == 2
        and all(close(gres(pr_sb, q, auxs), g, "5e-9")
                for q, g in zip(Zs, cx["SB300_g_roots"], strict=True)),
        "SB-300: three roots at z with sum x ln phi reproducing codex's to 8 digits; the largest "
        "(root 2) is least-Gibbs and is the reference",
    )  # fmt: skip
    rs = r["reference_stationary"]
    claim(
        rs["kind"] == "maximum"
        and close(rs["F_at_z1_minus_1e-5"], cx["SB300_F_z1_minus_1e-5"], "5e-11")
        and close(rs["F_at_z1_plus_1e-5"], cx["SB300_F_z1_plus_1e-5"], "5e-11"),
        "SB-300: z is a stationary maximum of tpd on its own root (F > 0 at z1 - 1e-5, F < 0 at "
        "z1 + 1e-5, codex's values to their printed digits)",
    )
    claim(
        all(v["reference_stationary"]["kind"] == "minimum" for k, v in st.items() if k != "SB-300"),
        "at every other panel state the reference is a local minimum of its root's tpd",
    )
    claim(
        r["branches"]["largest"]["maxima_brackets"] >= 1 and len(r["switches_x1"]) == 2,
        "SB-300: the window scan resolves the maximum at z and both switching points",
    )
    se = r["starts"]
    for k in ("wilson_vapour", "wilson_liquid"):
        e = se[k]["envelope_descent_ends"]
        claim(
            close(se[k]["x1"], z_sb[0], "1e-40") and e["stationary_start"] and e["trivial"]
            and e["branch"] == "largest" and e["root_count"] == 3,
            "SB-300: both Wilson starts are z (equal K) and end there, trivial, on the largest of "
            "three roots (the gradient vanishes at a maximum too)",
        )  # fmt: skip
    claim(
        r["draft_skip_S0"]["fires"] and r["draft_skip_S0"]["trigger_trivial_only"]
        and not r["draft_skip_S0"]["fires_excluding_trivial"],
        "SB-300: S0 fires on the trivial Wilson ends alone; with trivial ends excluded it does not",
    )  # fmt: skip
    h2 = se["ideal_vapour"]["largest_descent_ends"]
    pb = meas["fix_round_probe"]
    claim(
        close(h2["x1"], cx["SB300_exp_d_end_x1"], "5e-13")
        and close(h2["tm_star"], cx["SB300_exp_d_end_tm_star"], "3e-14")
        and h2["root_count"] == 1 and h2["branch_is_least_gibbs"] and not h2["trivial"],
        "SB-300: exp(d) held on the largest root ends at codex's x1 (to its 12 decimals) and tm* "
        "(to 3e-14: codex's last printed digit is 2 units off), with one root there",
    )  # fmt: skip
    claim(
        close(h2["x1"], pb["SB300_job2_x1"], "3e-13")
        and close(h2["tm_star"], pb["SB300_job2_tm_star"], "3e-15")
        and close(np1_tm := se["near_pure[S1]"]["envelope_descent_ends"]["tm_star"],
                  pb["SB300_near_pure_S1_tm_star"], "3e-15")
        and close(se["near_pure[S2]"]["envelope_descent_ends"]["x1"],
                  pb["SB300_near_pure_S2_x1"], "3e-13") and mpf(np1_tm) < 0,
        "SB-300: the production probe's ends agree with the reference within the floors "
        "(|dx1| <= 3e-13, |dtm*| <= 3e-15)",
    )  # fmt: skip
    wo = st["WO-340"]["starts"]["ideal_vapour"]["largest_descent_ends"]
    claim(
        close(wo["rescored_tm_star"], pb["WO340_job2_rescored_tm_star"], "1e-12")
        and mpf(wo["rescored_tm_star"]) > 0,
        "WO-340: the superseded job 2 end rescored on its least-Gibbs root reproduces the probe "
        "and is positive (no witness)",
    )
    claim(
        mpf(pb["least_retained_score_of_v1_jobs_without_a_witness"]) > 0,
        "measured: at every panel state no v1 job without a final witness retains one (the "
        "expected reports do not model retention; on the panel they need not)",
    )
    claim(
        abs(mpf(h2["x1"]) - z_sb[0]) > mpf("0.01"),
        "SB-300: job 2 ends more than 0.01 in x1 from S0's triggering end: S0's endpoint "
        "equivalence fails here",
    )
    np1, np2 = (
        se["near_pure[S1]"]["envelope_descent_ends"],
        se["near_pure[S2]"]["envelope_descent_ends"],
    )
    claim(
        close(np1["tm_star"], cx["SB300_near_pure_deeper_tm_star"], "5e-9")
        and close(np2["x1"], h2["x1"], "1e-30")
        and r["expected"]["v1"]["witness"]["trial"] == "near_pure[S1]"
        and r["oracle"]["result"] == "fail"
        and close(r["expected"]["v1"]["witness"]["tm_star"],
                  r["oracle"]["least_nontrivial"]["tm_star"], "1e-35"),
        "SB-300: near_pure[S1] reaches codex's deeper witness, the oracle's least; near_pure[S2] "
        "reaches job 2's end; so S skips job 2 and the verdict does not depend on it",
    )  # fmt: skip
    claim(st["HO-z5-450"]["oracle"]["result"] == "pass", "HO-z5-450: stable")
    claim(st["HO-z5-500"]["oracle"]["result"] == "fail"
          and st["HO-z5-500"]["oracle"]["least_nontrivial"]["branch"] == "largest",
          "HO-z5-500: a vapour witness")  # fmt: skip
    wrong = sorted(
        k for k, v in st.items() if v["expected"]["v1"]["result"] != v["oracle"]["result"]
    )
    claim(
        wrong == ["WH-339", "WH-340", "WH-341"],
        "v1's expected verdict is wrong exactly at WH-339, WH-340 and WH-341 on the panel",
    )
    claim(
        st["WH-338"]["expected"]["v1"]["tm_min"] != st["WH-338"]["expected"]["v2"]["tm_min"],
        "WH-338: v1 and v2 pass with different tm_min (the vapour minimum is reached only by v2)",
    )
    claim(
        st["WO-340"]["expected"]["ideal_vapour_job"]
        == {"run": True, "class": "superseded", "witness": False}
        and st["WO-340"]["expected"]["v1"] == st["WO-340"]["expected"]["v2"],
        "WO-340: the held job ends where the liquid root is least-Gibbs (superseded); v2 = v1",
    )
    gaps = []
    for v in st.values():
        rep: list[Any] = []  # one entry per point (a one-root minimum is a row on both branches)
        for m in v["_minima"]:
            if not m["_trivial"] and m["_least"] and all(abs(m["_u"] - q) > mpf("1e-20")
                                                         for q, _ in rep):  # fmt: skip
                rep.append((m["_u"], m["_tm"]))
        gaps += [abs(a[1] - b[1]) for i, a in enumerate(rep) for b in rep[i + 1 :]]
    claim(
        mpf("0.05") < min(gaps) < mpf("0.06"),
        "the closest pair of distinct reported minima in one "
        "panel state differs by 0.055 in tm* (WH-z2-335): a wrong basin moves tm* by at least that",
    )
    r = st["WH-340"]
    vv = [m for m in r["_minima"] if m["branch"] == "largest" and not m["_trivial"]][0]
    claim(
        mpf("7e-4") < mpf(r["tm_star_at_exp_d_on_largest"]) - vv["_tm"] < mpf("9e-4"),
        "WH-340: a job stopped at its start (exp(d)) is 8.0e-4 above the vapour minimum in tm*",
    )
    aqo = [m for m in st["WO-340"]["_minima"] if m["branch"] == "smallest" and not m["_trivial"]][0]
    claim(
        mpf(120) < aqo["_u"] < mpf(130) < mpf(INPUTS["scan"]["U"]),
        "WO-340: the aqueous minimum lies at u between 120 and 130, inside the scan's U",
    )
    out["min_reported_minimum_gap"] = s(min(gaps))
    for face in (["W", "H"], ["W", "HO"], ["H", "HO"]):
        claim(
            {v["oracle"]["result"] for k, v in st.items()
             if INPUTS["states"][k]["face"] == face} == {"pass", "fail"},
            "the panel holds both verdicts on each X08 face",
        )  # fmt: skip

    # -- the two-phase answers at z = (0.1, 99.9) mol ------------------------------------------
    r = st["WH-340"]
    pr, P, z = r["_pr"], r["_P"], r["_z"]
    tp = split_tp(pr, D("340"), P, z, (mpf("6e-4"), mpf("0.06"), mpf("0.0069")))
    claim(close(tp["beta"], meas["tp340_beta_V"], "5e-9"), "TP 340 K: beta_V reproduces codex")
    out["tp340"] = {
        "x": [s(v) for v in tp["x"]],
        "y": [s(v) for v in tp["y"]],
        "beta_V": s(tp["beta"]),
        "stability": two_phase_stability(pr, D("340"), P, tp["x"], tp["y"], "TP 340 K"),
    }
    ntot = sum(D(v) for v in INPUTS["states"]["WH-340"]["n_mol"])
    h341 = pr.h(D(INPUTS["ph"]["T_target"]), P, z, "liquid")
    claim(close(ntot * h341, meas["ph_H"], "5e-6"), "the PH target reproduces codex's H")
    ph = split_ph(pr, P, z, h341, (mpf("339.998"), mpf("5.8e-4"), mpf("0.061"), mpf("0.0069")))
    claim(
        close(ph["T"], meas["ph_T"], "1e-9")
        and close(ph["x"][0], meas["ph_x_W"], "5e-13")
        and close(ph["y"][0], meas["ph_y_W"], "5e-11")
        and close(ph["beta"], meas["ph_beta_V"], "5e-12"),
        "PH: the two-phase answer reproduces codex's T, x_W, y_W, beta_V to their printed digits",
    )
    Tph = ph["T"]
    lfl = pr.lnf(Tph, P, ph["x"], "liquid")
    lfv = pr.lnf(Tph, P, ph["y"], "vapour")
    lfz = pr.lnf(Tph, P, z, "liquid")
    g2 = (1 - ph["beta"]) * sum(ph["x"][i] * lfl[i] for i in range(2)) + ph["beta"] * sum(
        ph["y"][i] * lfv[i] for i in range(2)
    )
    g1 = sum(z[i] * lfz[i] for i in range(2))
    dg = (g1 - g2) * ntot
    claim(
        close(dg, meas["ph_dG_RT"], "5e-7"),
        "PH: G of single L1 at the answer's T exceeds the split's by codex's 0.012189 RT (100 mol)",
    )
    out["ph"] = {
        "H_target_J": s(ntot * h341),
        "h_target_J_per_mol": s(h341),
        "T": s(ph["T"]),
        "x": [s(v) for v in ph["x"]],
        "y": [s(v) for v in ph["y"]],
        "beta_V": s(ph["beta"]),
        "dG_single_minus_split_RT_100mol": s(dg),
        "stability": two_phase_stability(pr, Tph, P, ph["x"], ph["y"], "PH answer"),
    }
    bub = bubble(pr, P, z, (mpf("338.3"), mpf("0.105")))
    Tb = bub["T"]
    Tb_double = D(repr(float(Tb)))
    lpl = pr.lnphi(Tb_double, P, z, "liquid")
    dd = [log(z[i]) + lpl[i] for i in range(2)]

    def Fv(u: Any) -> Any:
        return tpd_F(pr, Tb_double, P, xu(u), dd, "largest")[1]

    ub = findroot(Fv, ux(bub["y"]))
    tm_b = 1 - exp(-tpd_F(pr, Tb_double, P, xu(ub), dd, "largest")[0])
    claim(
        D("338.48") < Tb < D("338.50"),
        "the bubble point of z lies at 338.49 K, between WH-338 and WH-339 (0.51 K below WH-339)",
    )
    kw_ratio = (ph["y"][0] / ph["x"][0]) / mpf(st["WH-340"]["wilson_K"][0])
    claim(
        mpf(320) < kw_ratio < mpf(340),
        "the PH answer's K_W is about 330 times Wilson's K_W at 340 K",
    )
    claim(abs(tm_b) < mpf("1e-12") and abs(tm_b) > 0,
          "at the double nearest the bubble point the vapour minimum's tm* vanishes to 1e-12, "
          "and is not exactly zero")  # fmt: skip
    t338 = [m for m in st["WH-338"]["_minima"] if m["branch"] == "largest" and not m["_trivial"]]
    t339 = [m for m in st["WH-339"]["_minima"] if m["branch"] == "largest" and not m["_trivial"]]
    claim(
        t338[0]["_tm"] > mpf("1e-3") and t339[0]["_tm"] < mpf("-1e-3"),
        "the vapour minimum's tm* is above +1e-3 at 338 K and below -1e-3 at 339 K",
    )
    out["bubble"] = {"T": s(Tb), "T_double": repr(float(Tb)), "y": [s(v) for v in bub["y"]],
                     "tm_star_at_T_double": s(tm_b, 6)}  # fmt: skip

    for name, r in st.items():
        out["states"].setdefault(name, {})
        out["states"][name].update({k: v for k, v in r.items() if not k.startswith("_")})
    out["claims"] = list(CLAIMS)
    return out


def emit() -> bytes:
    scans: dict[str, Any] = {}
    mp.dps = 50
    doc = compute(scans)
    mp.dps = 60
    hi = compute(scans)
    mp.dps = 50

    def cmp(a: Any, b: Any, path: str) -> None:
        if isinstance(a, dict):
            claim(set(a) == set(b), f"50/60 key sets differ at {path}")
            for k in a:
                cmp(a[k], b[k], f"{path}.{k}")
        elif isinstance(a, list):
            for i, (p, q) in enumerate(zip(a, b, strict=True)):
                cmp(p, q, f"{path}[{i}]")
        elif isinstance(a, str) and _numeric(a):
            claim(a == b or _close(a, b, path), f"50/60 disagreement at {path}")
        else:
            claim(a == b, f"50/60 disagreement at {path}")

    with mp.workdps(60):
        cmp({k: v for k, v in doc.items() if k != "claims"},
            {k: v for k, v in hi.items() if k != "claims"}, "")  # fmt: skip
    doc["claims"].append(
        "the 50- and 60-digit chains agree to 1e-40 relative on every emitted "
        "value (values emitted to fewer digits: to their last digit)"
    )
    full = {
        "schema": "stab1-reference-v1",
        "source": (
            "docs/derivations/scripts/stab1_reference.py (mpmath 50 digits, 40 emitted; the "
            "PR arithmetic of x08_reference.py; independent of openflowsheet)"
        ),
        "registration": "docs/derivations/STAB1-trial-coverage.md",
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
    digits = len(a.replace("-", "").replace(".", "").split("e")[0].lstrip("0")) or 1
    tol = max(mpf("1e-40"), mpf(10) ** (-digits + 1))
    if "grid_envelope_min_tpd" in path or "tm_star_at_T_double" in path:
        tol = max(tol, mpf("1e-30"))
    return abs(pa - pb) <= tol * max(1, abs(pa))


def main(argv: list[str]) -> int:
    try:
        data = emit()
    except Claim as exc:
        print(f"stab1_reference FAIL claim: {exc}")
        return 1
    if "--check" in argv:
        same = OUT.exists() and OUT.read_bytes() == data
        claims = len(json.loads(data)["values"]["claims"])
        print(f"stab1_reference --check {'PASS' if same else 'FAIL'} ({claims} claims)")
        return 0 if same else 1
    OUT.write_bytes(data)
    print(f"stab1_reference wrote {OUT.relative_to(ROOT)} ({len(data)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
