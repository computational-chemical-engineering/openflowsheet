#!/usr/bin/env python3
"""W3.1b reference values for the row-5 panel (docs/derivations/W3-row5-panel.md).

Independent of `openflowsheet` (never imported). Reuses the Peng-Robinson and saturation/flash routines of
`w3_vcm_reference.py` (registration W3.1a, same directory) by import: same registered data, same 50 digits.

- PB, the phase-boundary case: Seider's stream 9 through valve 9-10 into an adiabatic drum, the valve's p_spec on
  both sides of the bubble pressure P* of the isenthalpic outlet.
- HR, the hard recycle: a feed into a T-specified drum whose liquid is split into a purge (fraction phi) and a
  recycle; closed form r* = (1 - phi)/phi * L_F (L_F the once-through liquid of the feed at the drum's T, P).
- Rulings: molar masses against IUPAC standard atomic-weight intervals; ADR 0061 D7's molar-mass balance of the two
  Seider reactions (exact rationals of the stored doubles).
- The measured-dataset default: PR saturation pressures of EDC at the registered temperatures (CoolProp's reference
  EOS beside them, labelled as an EOS, not as a measurement).

Usage: w3_panel_reference.py           write benchmarks/w3/panel/reference.json
       w3_panel_reference.py --check   recompute and compare byte for byte (exit 1 on any difference)
"""

# ruff: noqa: N802, N803, N806, N812, N814, E501, B023
from __future__ import annotations

import json
import math
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any

import mpmath as mp

sys.path.insert(0, str(Path(__file__).resolve().parent))
import w3_vcm_reference as V  # noqa: E402
from w3_vcm_reference import (  # noqa: E402
    ATM,
    PR,
    PRM,
    REG,
    Claim,
    D,
    claim,
    norm,
    ph_flash,
    s,
    single_T,
    ss_incipient,
    tp_flash,
    wilson_seed,
)

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "benchmarks" / "w3" / "panel" / "reference.json"
VCM = ROOT / "benchmarks" / "w3" / "reference.json"
COMP = V.COMP
TAU_TM = mp.mpf("1e-8")  # phase/stability.py TAU_TM (E-F5-3)
BAND = (mp.mpf("1e-9"), mp.mpf("1e-7"))  # E-F5-3: registered feeds outside it
EPS_FUG = mp.mpf("1e-10")  # the flash's fugacity target (registration W3 section 6)

# ---- PB: registered inputs (panel section 3) ------------------------------------------------------------------
PB_STATES = [  # id, p_spec (Pa, exact decimal), side, starts
    ("PB-A", "1215900", "liquid", ["prop"]),
    ("PB-B", "1094880", "liquid", ["prop", "hint"]),
    ("PB-C", "1094865.334", "near", ["prop"]),
    ("PB-D", "1094850", "two-phase", ["prop", "hint"]),
    ("PB-E", "1013250", "two-phase", ["prop"]),
]
PB_HINT = {"T_K": "277.27", "P_Pa": "1013250"}  # S-hint seed on s10 (amounts: stream 9's)
PB_T9, PB_P9 = "279.15", "2634450"  # 6 C, 26 atm

# ---- HR: registered inputs (panel section 4) ------------------------------------------------------------------
C3 = ["HCl", "VC", "EDC"]
HR_F = {"HCl": "20", "VC": "50", "EDC": "30"}  # mol/s
HR_TF, HR_TD, HR_PD = "400", "330", "486360"  # K, K, Pa (4.8 atm)
HR_PHI = ["0.1", "0.01", "0.001"]
HR_SEED_DT = "5"  # seed T = T_D - 5 K
HR_SEED = {"HCl": "0", "VC": "0", "EDC": "30"}  # mol/s, the tear hint (pure EDC at the EDC feed)

# ---- Rulings: IUPAC 2013 standard atomic-weight intervals (Meija et al., Pure Appl. Chem. 88 (2016) 265) -------
IUPAC = {
    "H": ("1.00784", "1.00811"),
    "C": ("12.0096", "12.0116"),
    "Cl": ("35.446", "35.457"),
    "N": ("14.00643", "14.00728"),
    "O": ("15.99903", "15.99977"),
}
FORMULA = {
    "C2H4": {"C": 2, "H": 4},
    "Cl2": {"Cl": 2},
    "EDC": {"C": 2, "H": 4, "Cl": 2},
    "VC": {"C": 2, "H": 3, "Cl": 1},
    "HCl": {"H": 1, "Cl": 1},
}
DATASET_T = ["300", "330", "360", "390", "420"]


def Kw(z: dict[str, Any], T: Any, P: Any) -> dict[str, Any]:
    return {c: PRM.Pc[c] / P * mp.exp(D("5.373") * (1 + PRM.w[c]) * (1 - PRM.Tc[c] / T)) for c in z}


# ---------------------------------------------------------------------------------------------------------------
def phase_boundary() -> dict[str, Any]:
    nF = V.F_LBMOL * V.LBMOL_H
    n4 = nF / D("0.6")
    n = {"EDC": n4 - nF, "VC": D("0.6") * n4, "HCl": D("0.6") * n4}
    ntot = sum(n.values())
    z = norm(n)
    T9, P9 = D(PB_T9), D(PB_P9)
    claim(P9 == 26 * ATM, "P9 = 26 atm")
    h9 = PRM.phase(z, T9, P9, "L")["h"]
    vcm = json.loads(VCM.read_text())
    claim(
        abs(h9 - D(vcm["streams"][8]["h_J_mol"])) < mp.mpf("1e-12") * abs(h9),
        "h9 equals W3.1a stream 9",
    )
    st: dict[str, Any] = {"w": None}

    def tm_liquid(P: Any) -> tuple[Any, Any, dict[str, Any]]:
        TL = single_T(z, P, "L", "h", h9, T9)
        if st["w"] is None:
            st["w"] = wilson_seed(z, TL, P, "L")
        S, w = ss_incipient(z, TL, P, "L", st["w"])
        st["w"] = w
        return 1 - S, TL, w

    Pstar = mp.findroot(
        lambda P: tm_liquid(P)[0],
        (D("10.8") * ATM, D("10.81") * ATM),
        solver="secant",
        tol=mp.mpf(10) ** -70,
        verify=False,
    )
    tmS, Tstar, wstar = tm_liquid(Pstar)
    claim(abs(tmS) < mp.mpf("1e-40"), "P* residual")
    dtm = mp.diff(lambda P: tm_liquid(P)[0], Pstar)
    PF = PR("float")
    states = []
    for sid, ps, side, starts in PB_STATES:
        P = D(ps)
        tm, TL, w = tm_liquid(P)
        # double-precision floor of tm at the reference state
        lf = PF.phase({c: float(v) for c, v in z.items()}, float(TL), float(P), "L")
        vf = PF.phase({c: float(v) for c, v in w.items()}, float(TL), float(P), "V")
        tmf = 1.0 - sum(float(z[c]) * math.exp(lf["lnphi"][c] - vf["lnphi"][c]) for c in z)
        row: dict[str, Any] = {
            "id": sid,
            "p_spec_Pa": ps,
            "side": side,
            "starts": starts,
            "p_minus_pstar_Pa": s(P - Pstar),
            "tm_liquid": s(tm),
            "tm_over_tau_tm": s(tm / TAU_TM),
            "tm_floor_double": s(abs(D(repr(tmf)) - tm)),
            "T_liquid_K": s(TL),
        }
        if side == "liquid":
            claim(tm > BAND[1], f"{sid}: liquid side above the band")
            row.update(
                T_K=s(TL), beta="0", vapor_mol_s="0", liquid_mol_s=s(ntot), signature="LIQUID"
            )
        elif side == "near":
            claim(abs(tm) < BAND[0] / 10, f"{sid}: |tm| ten times below the band")
            row.update(
                T_K=s(TL),
                beta="0",
                vapor_mol_s="0",
                liquid_mol_s=s(ntot),
                signature="LIQUID (near)",
            )
        else:
            claim(tm < -BAND[1], f"{sid}: two-phase side below the band")
            f = ph_flash(z, P, h9, TL, {c: wilson_seed(z, TL, P, "L")[c] / z[c] for c in z})
            claim(0 < f["beta"] < 1, f"{sid}: two-phase")
            claim(f["beta"] * ntot > mp.mpf("1e-3"), f"{sid}: vapour amount far above tau_beta")
            row.update(
                T_K=s(f["T"]),
                beta=s(f["beta"]),
                vapor_mol_s=s(f["beta"] * ntot),
                liquid_mol_s=s((1 - f["beta"]) * ntot),
                x={c: s(f["x"][c]) for c in z},
                y={c: s(f["y"][c]) for c in z},
                signature="VAPOR+LIQUID",
                dT_vs_liquid_root_K=s(f["T"] - TL),
            )
        claim(D(row["tm_floor_double"]) < mp.mpf("1e-12"), f"{sid}: tm floor")
        states.append(row)
    a = next(r for r in states if r["id"] == "PB-A")
    claim(
        abs(D(a["T_K"]) - D(vcm["streams"][9]["T_K"])) < mp.mpf("1e-14"), "PB-A T equals W3.1a T10"
    )
    tms = [D(r["tm_liquid"]) for r in states]
    claim(
        all(
            abs(tms[i] - tms[j]) > mp.mpf("1e-6")
            for i in range(len(tms))
            for j in range(i + 1, len(tms))
        ),
        "PB decisive values tm pairwise distinct by more than 100 tau_tm",
    )
    Ts = {r["id"]: D(r["T_K"]) for r in states}
    claim(
        min(abs(Ts["PB-A"] - Ts["PB-C"]), abs(Ts["PB-E"] - Ts["PB-C"])) > mp.mpf("1e-2"),
        "PB-A and PB-E temperatures at least 0.01 K from the boundary cluster (3600 x the T tolerance)",
    )
    # S-hint seed: two-phase at TP
    TH, PH = D(PB_HINT["T_K"]), D(PB_HINT["P_Pa"])
    bH, _, _ = tp_flash(z, TH, PH, {c: Kw(z, TH, PH)[c] for c in z})
    claim(D("0.005") < bH < D("0.5"), "hint seed two-phase")
    return {
        "n_mol_s": {c: s(n.get(c, mp.mpf(0))) for c in COMP},
        "n_tot_mol_s": s(ntot),
        "T9_K": PB_T9,
        "P9_Pa": PB_P9,
        "h9_J_mol": s(h9),
        "P_star_Pa": s(Pstar),
        "T_star_K": s(Tstar),
        "dtm_dP_per_Pa": s(dtm),
        "tau_tm": "1e-8",
        "band": ["1e-9", "1e-7"],
        "states": states,
        "hint": {**PB_HINT, "beta_TP": s(bH)},
    }


# ---------------------------------------------------------------------------------------------------------------
def hard_recycle() -> dict[str, Any]:
    F = {c: D(HR_F[c]) for c in C3}
    nF = sum(F.values())
    TD, PD, TF = D(HR_TD), D(HR_PD), D(HR_TF)
    claim(PD == D("4.8") * ATM, "P_D = 4.8 atm")
    zF = norm(F)
    bF, xF, yF = tp_flash(zF, TD, PD, Kw(zF, TD, PD))
    claim(D("0.1") < bF < D("0.9"), "feed two-phase at the drum state")
    Td, _ = V.sat_T(zF, PD, "V", 380)
    claim(TF - Td > 10, "feed vapour at T_F")
    LF = {c: (1 - bF) * nF * xF[c] for c in C3}
    VF = {c: bF * nF * yF[c] for c in C3}
    hF = PRM.phase(zF, TF, PD, "V")["h"]
    hL, hV = PRM.phase(xF, TD, PD, "L")["h"], PRM.phase(yF, TD, PD, "V")["h"]
    Q = bF * nF * hV + (1 - bF) * nF * hL - nF * hF

    def tear(r: dict[str, Any], phi: Any, K: dict[str, Any]) -> tuple[dict[str, Any], Any]:
        nd = {c: F[c] + r[c] for c in C3}
        nt = sum(nd.values())
        b, x, _ = tp_flash(norm(nd), TD, PD, K)
        return {c: (1 - phi) * (1 - b) * nt * x[c] for c in C3}, b

    K0 = {c: yF[c] / xF[c] for c in C3}
    # sensitivity of the once-through liquid to ln K (fixed K, Rachford-Rice): the flash-target floor
    sens = mp.mpf(0)
    for j in C3:
        for sgn in (1, -1):
            K = dict(K0)
            K[j] = K[j] * mp.exp(sgn * mp.mpf("1e-20"))
            b = mp.findroot(
                lambda bb: sum(zF[c] * (K[c] - 1) / (1 + bb * (K[c] - 1)) for c in C3), bF
            )
            L = {c: (1 - b) * nF * zF[c] / (1 + b * (K[c] - 1)) for c in C3}
            sens = max(sens, max(abs(L[c] / LF[c] - 1) for c in C3) / mp.mpf("1e-20"))
    rows = []
    for ps in HR_PHI:
        phi = D(ps)
        r = {c: (1 - phi) / phi * LF[c] for c in C3}
        rt, bD = tear(r, phi, K0)
        claim(
            max(abs(rt[c] / r[c] - 1) for c in C3) < mp.mpf("1e-40"),
            f"phi {ps}: closed form is the tear's fixed point",
        )
        J = mp.matrix(3, 3)
        hs_ = mp.mpf("1e-18")
        for j, cj in enumerate(C3):
            rp, rm = dict(r), dict(r)
            rp[cj] += hs_ * r[cj]
            rm[cj] -= hs_ * r[cj]
            tp_, tm_ = tear(rp, phi, K0)[0], tear(rm, phi, K0)[0]
            for i, ci in enumerate(C3):
                J[i, j] = (tp_[ci] - tm_[ci]) / (2 * hs_ * r[cj])
        ev = sorted((abs(e) for e in mp.eig(J)[0]), reverse=True)
        claim(abs(ev[0] - (1 - phi)) < mp.mpf("1e-25"), f"phi {ps}: spectral radius 1 - phi")
        sv = mp.svd_r(mp.eye(3) - J, compute_uv=False)
        kappa = max(sv) / min(sv)
        # registered seed (same for every phi): pure EDC at the EDC feed amount, T_D - 5 K, P_D; off the tie line
        seed = {c: HR_SEED[c] for c in C3}
        rs = {c: D(seed[c]) for c in C3}
        TS = TD - D(HR_SEED_DT)
        Tsat_seed, _ = V.sat_T({"EDC": mp.mpf(1)}, PD, "L", 416)
        claim(Tsat_seed - TS > 50, f"phi {ps}: seed liquid (pure EDC far below its saturation T)")
        nd0 = {c: F[c] + rs[c] for c in C3}
        b0, _, _ = tp_flash(norm(nd0), TD, PD, K0)
        claim(0 < b0 < 1, f"phi {ps}: drum two-phase at x0")
        # reduced Newton on h(r) = T(r) - r from the seed: the predicted iteration count to 1e-10
        rk, k_newton = dict(rs), 0
        while True:
            tk, _ = tear(rk, phi, K0)
            res = max(abs(tk[c] - rk[c]) for c in C3) / max(abs(r[c]) for c in C3)
            if res < mp.mpf("1e-10"):
                break
            claim(k_newton < 30, f"phi {ps}: reduced Newton did not converge")
            Jk = mp.matrix(3, 3)
            for j, cj in enumerate(C3):
                rp = dict(rk)
                rp[cj] += mp.mpf("1e-20") * max(abs(rk[cj]), 1)
                tp_, _ = tear(rp, phi, K0)
                for i, ci in enumerate(C3):
                    Jk[i, j] = (tp_[ci] - tk[ci]) / (rp[cj] - rk[cj])
            dx = mp.lu_solve(mp.eye(3) - Jk, mp.matrix([tk[c] - rk[c] for c in C3]))
            rk = {c: rk[c] + dx[i] for i, c in enumerate(C3)}
            k_newton += 1
        dist = max(abs(rs[c] - r[c]) for c in C3) / max(abs(r[c]) for c in C3)
        n_sub = mp.ceil(mp.log(mp.mpf("1e-10") / dist) / mp.log(1 - phi))
        floor = sens * EPS_FUG
        rows.append(
            {
                "phi": ps,
                "recycle_mol_s": {c: s(r[c]) for c in C3},
                "recycle_ratio": s(sum(r.values()) / nF),
                "purge_mol_s": {c: s(LF[c]) for c in C3},
                "vapor_mol_s": {c: s(VF[c]) for c in C3},
                "drum_feed_mol_s": {c: s(F[c] + r[c]) for c in C3},
                "drum_beta": s(bD),
                "drum_liquid_mol_s": {c: s(r[c] / (1 - phi)) for c in C3},
                "tear_jacobian_abs_eigenvalues": [s(e) for e in ev],
                "kappa2_I_minus_J": s(kappa),
                "seed_mol_s": seed,
                "seed_T_K": s(TS),
                "seed_subcooling_K": s(Tsat_seed - TS),
                "x0_drum_beta": s(b0),
                "x0_relative_distance": s(dist),
                "predicted_reduced_newton_iterations": k_newton,
                "predicted_substitution_passes": int(n_sub),
                "flow_floor_rel": s(floor),
            }
        )
    claim(len({r_["drum_beta"] for r_ in rows}) == len(rows), "drum beta differs across phi")
    return {
        "F_mol_s": HR_F,
        "T_F_K": HR_TF,
        "T_D_K": HR_TD,
        "P_D_Pa": HR_PD,
        "feed_dew_T_K": s(Td),
        "once_through": {
            "beta": s(bF),
            "x": {c: s(xF[c]) for c in C3},
            "y": {c: s(yF[c]) for c in C3},
        },
        "drum_duty_W": s(Q),
        "h_feed_J_mol": s(hF),
        "lnK_sensitivity_of_L": s(sens),
        "states": rows,
    }


# ---------------------------------------------------------------------------------------------------------------
def rulings() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for c in COMP:
        M = D(REG[c]["M"]) * 1000
        lo = sum(D(IUPAC[e][0]) * k for e, k in FORMULA[c].items())
        hi = sum(D(IUPAC[e][1]) * k for e, k in FORMULA[c].items())
        claim(lo <= M <= hi, f"{c}: M inside the IUPAC interval")
        out[c] = {
            "M_g_mol": REG[c]["M"],
            "interval_g_mol": [s(lo), s(hi)],
            "rel_margin_to_nearest_edge": s(min(M - lo, hi - M) / M),
            "rel_half_width": s((hi - lo) / 2 / M),
        }
    n2 = [sum(D(IUPAC["N"][i]) * 2 for _ in [0]) for i in (0, 1)]
    co = [D(IUPAC["C"][i]) + D(IUPAC["O"][i]) for i in (0, 1)]
    lo_e = D(out["C2H4"]["interval_g_mol"][0])
    claim(n2[1] < lo_e and co[1] < lo_e, "C2H4's interval is disjoint from N2's and CO's")
    out["isobar_gap_rel"] = {
        "C2H4_minus_N2": s((lo_e - n2[1]) / lo_e),
        "C2H4_minus_CO": s((lo_e - co[1]) / lo_e),
    }
    M = {c: Fraction(float(REG[c]["M"])) for c in COMP}
    eps = Fraction(1, 2**52)
    rx = {"R-100": {"C2H4": -1, "Cl2": -1, "EDC": 1}, "F-100": {"EDC": -1, "VC": 1, "HCl": 1}}
    d7 = {}
    for k, nu in rx.items():
        num = sum(v * M[c] for c, v in nu.items())
        den = sum(abs(v) * M[c] for c, v in nu.items())
        claim(abs(num) > 4 * eps * den, f"{k}: D7 molar-mass notice expected")
        d7[k] = {
            "sum_nu_M_kg_mol": s(D(float(num))),
            "rel": s(D(float(num / den))),
            "over_4eps": s(D(float(abs(num) / (4 * eps * den)))),
        }
    out["adr0061_d7"] = d7
    return out


def dataset() -> dict[str, Any]:
    import CoolProp.CoolProp as CPL

    rows = []
    for t in DATASET_T:
        T = D(t)
        P = mp.findroot(
            lambda P: PRM.phase({"EDC": mp.mpf(1)}, T, P, "L")["lnphi"]["EDC"]
            - PRM.phase({"EDC": mp.mpf(1)}, T, P, "V")["lnphi"]["EDC"],
            (
                CPL.PropsSI("P", "T", float(T), "Q", 0, "Dichloroethane"),
                CPL.PropsSI("P", "T", float(T), "Q", 0, "Dichloroethane") * 1.01,
            ),
            solver="secant",
        )
        pe = CPL.PropsSI("P", "T", float(T), "Q", 0, "Dichloroethane")
        rows.append(
            {
                "T_K": t,
                "Psat_PR_Pa": s(P),
                "Psat_reference_EOS_Pa": f"{pe:.6e}",
                "ln_PR_over_EOS": f"{float(mp.log(P / D(repr(pe)))):.5f}",
            }
        )
    return {
        "component": "EDC",
        "claim": "cubic.pr-v1 saturation pressure of EDC with the W3 records",
        "measured_dataset": "not acquired (panel section 5)",
        "rows": rows,
        "reference_EOS_note": "CoolProp 8.0.0 Thol-THESIS-2015: an equation of state, not a measurement",
    }


def build() -> dict[str, Any]:
    return {
        "schema": "w3-panel-reference-v1",
        "generator": "docs/derivations/scripts/w3_panel_reference.py",
        "imports": "w3_vcm_reference.py (PR, saturation, flash); never openflowsheet",
        "digits": V.DIGITS,
        "phase_boundary": phase_boundary(),
        "hard_recycle": hard_recycle(),
        "rulings": rulings(),
        "dataset_default": dataset(),
    }


def main(argv: list[str]) -> int:
    try:
        new = (json.dumps(build(), indent=1) + "\n").encode()
    except Claim as e:
        print(f"REFUSED: {e}")
        return 1
    if "--check" in argv:
        old = OUT.read_bytes() if OUT.exists() else b""
        print(
            ("PASS: " if old == new else "FAIL: ")
            + f"{OUT.relative_to(ROOT)} "
            + ("reproduced byte for byte" if old == new else "differs from the recomputation")
        )
        return 0 if old == new else 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(new)
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
