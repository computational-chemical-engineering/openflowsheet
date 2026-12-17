"""X17 reference values: dilute-gas transport (Lucas, Chung, Wilke, Mason-Saxena, Chapman-Enskog)
at 50 digits, and the CoolProp pure-fluid states.

Registration: `docs/derivations/X17-registration.md`. Outputs: `benchmarks/x17/reference.json` and
`benchmarks/x17/oracle-inputs.json` (the inputs `x17_oracle.py` evaluates `chemicals` at).

    python docs/derivations/scripts/x17_reference.py           # write
    python docs/derivations/scripts/x17_reference.py --check   # regenerate in memory, compare bytes

Independent of OpenFlowsheet: nothing under `src/` is imported. The correlations are written here
from the registration's section 4 (which cites the papers) with the constants printed there, and
evaluated with mpmath at 50 digits. The records are read from `benchmarks/m01/components.yaml`
(NH3) and `benchmarks/l01/components.yaml` (the other nine), data not code. The new record values
(critical volume, dipole moment, Lucas Q) are section 3's table. CoolProp 8.0.0 is the accurate
fluid of the (b) comparisons and the delegate of `transport.coolprop-v1`. The committed oracle file
`benchmarks/x17/oracle-chemicals.json` (chemicals 1.5.2, made by `x17_oracle.py`) is compared, not
regenerated, here. Every claim the registration makes about these numbers is asserted below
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
from CoolProp import CoolProp as CP

mp.mp.dps = 50
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "benchmarks/x17/reference.json"
ORACLE_IN = ROOT / "benchmarks/x17/oracle-inputs.json"
ORACLE = ROOT / "benchmarks/x17/oracle-chemicals.json"

R = mp.mpf("8.31446261815324")
KB = mp.mpf("1.380649e-23")
NA = mp.mpf("6.02214076e23")
DEBYE = mp.mpf("1e-21") / mp.mpf("299792458")  # C m, exact
BAR, ATM = mp.mpf(100000), mp.mpf(101325)
RHO_R_MAX = mp.mpf("0.05")  # registration decision 1 (S-KG domain)
TSTAR = (mp.mpf("0.3"), mp.mpf(100))  # Neufeld's range

# Section 3: new record values. Dipole moments: Nelson, Lide and Maryott, NSRDS-NBS 10 (1967);
# zero by molecular symmetry where marked 0. Lucas quantum parameter Q (Lucas 1980, via Poling).
NEW = {
    "H2": {"cp": "Hydrogen", "dipole_D": "0", "Q": "0.76"},
    "N2": {"cp": "Nitrogen", "dipole_D": "0", "Q": None},
    "Ar": {"cp": "Argon", "dipole_D": "0", "Q": None},
    "CH4": {"cp": "Methane", "dipole_D": "0", "Q": None},
    "H2O": {"cp": "Water", "dipole_D": "1.85", "Q": None},
    "CO2": {"cp": "CarbonDioxide", "dipole_D": "0", "Q": None},
    "O2": {"cp": "Oxygen", "dipole_D": "0", "Q": None},
    "C2H6": {"cp": "Ethane", "dipole_D": "0", "Q": None},
    "C3H8": {"cp": "n-Propane", "dipole_D": "0.084", "Q": None},
    "NH3": {"cp": "Ammonia", "dipole_D": "1.47", "Q": None},
}
ORDER = list(NEW)

CLAIMS: list[str] = []


def claim(cid: str, ok: bool, what: str) -> None:
    if not ok:
        raise SystemExit(f"x17_reference: claim {cid} fails: {what}")
    CLAIMS.append(cid)


def s(x, n: int = 20) -> str:
    return mp.nstr(mp.mpf(x), n, min_fixed=0, max_fixed=0)


def records() -> dict:
    out = {}
    for path, ids in (
        ("benchmarks/l01/components.yaml", None),
        ("benchmarks/m01/components.yaml", {"NH3"}),
    ):
        doc = yaml.safe_load((ROOT / path).read_text())
        for c in doc["components"]:
            if c["id"] not in NEW or (ids and c["id"] not in ids) or c["id"] in out:
                continue
            p = c["parameters"]
            out[c["id"]] = {
                "cas": c["identifiers"]["cas"],
                "M": mp.mpf(str(c["molecular_weight"]["value"])),
                "Tc": mp.mpf(str(p["critical_temperature"]["value"])),
                "Pc": mp.mpf(str(p["critical_pressure"]["value"])),
                "omega": mp.mpf(str(p["acentric_factor"]["value"])),
                "b": [mp.mpf(str(p[f"ideal_gas_cp_b{k}"]["value"])) for k in range(5)],
                "cp_T": (
                    p["ideal_gas_cp_lower_temperature"]["value"],
                    p["ideal_gas_cp_upper_temperature"]["value"],
                ),
                "src": path,
            }
    for cid, rec in out.items():
        n = NEW[cid]
        rec["fluid"] = n["cp"]
        rec["Vc"] = 1 / mp.mpf(repr(CP.PropsSI("rhomolar_critical", n["cp"])))
        rec["Zc"] = rec["Pc"] * rec["Vc"] / (R * rec["Tc"])
        rec["dipole_D"] = mp.mpf(n["dipole_D"])
        rec["Q"] = mp.mpf(n["Q"]) if n["Q"] else None
    return out


# ---- Section 4 closed forms -------------------------------------------------------------------


def lucas_mu(c: dict, T, *, polar: bool = True, quantum: bool = True):
    """Lucas (1980) low-pressure viscosity, Pa s (registration eq. L1-L5)."""
    Tr = T / c["Tc"]
    M = c["M"] * 1000  # g/mol
    Pc = c["Pc"] / BAR
    xi = mp.mpf("0.176") * (c["Tc"] / (M**3 * Pc**4)) ** (mp.mpf(1) / 6)
    mur = mp.mpf("52.46") * c["dipole_D"] ** 2 * Pc / c["Tc"] ** 2
    FP = mp.mpf(1)
    if polar and mur >= mp.mpf("0.022"):
        FP = 1 + mp.mpf("30.55") * (mp.mpf("0.292") - c["Zc"]) ** mp.mpf("1.72")
        if mur >= mp.mpf("0.075"):
            FP = 1 + mp.mpf("30.55") * (mp.mpf("0.292") - c["Zc"]) ** mp.mpf("1.72") * abs(
                mp.mpf("0.96") + mp.mpf("0.1") * (Tr - mp.mpf("0.7"))
            )
    FQ = mp.mpf(1)
    if quantum and c["Q"] is not None:
        d = Tr - 12
        FQ = (
            mp.mpf("1.22")
            * c["Q"] ** mp.mpf("0.15")
            * (1 + mp.mpf("0.00385") * (d**2) ** (1 / M) * mp.sign(d))
        )
    bracket = (
        mp.mpf("0.807") * Tr ** mp.mpf("0.618")
        - mp.mpf("0.357") * mp.exp(mp.mpf("-0.449") * Tr)
        + mp.mpf("0.340") * mp.exp(mp.mpf("-4.058") * Tr)
        + mp.mpf("0.018")
    )
    return bracket * FP * FQ / xi * mp.mpf("1e-7")  # micropoise -> Pa s


def cv_ig(c: dict, T):
    th = T / 1000
    return R * (sum(b * th**k for k, b in enumerate(c["b"])) - 1)


def chung_lambda(c: dict, T, mu, *, cv=None):
    """Chung et al. (1984, 1988) dilute-gas conductivity, W/(m K) (registration eq. C1-C2)."""
    cv = cv_ig(c, T) if cv is None else cv
    alpha = cv / R - mp.mpf("1.5")
    w = c["omega"]
    beta = mp.mpf("0.7862") - mp.mpf("0.7109") * w + mp.mpf("1.3168") * w**2
    Z = 2 + mp.mpf("10.5") * (T / c["Tc"]) ** 2
    psi = 1 + alpha * (
        mp.mpf("0.215") + mp.mpf("0.28288") * alpha - mp.mpf("1.061") * beta + mp.mpf("0.26665") * Z
    ) / (mp.mpf("0.6366") + beta * Z + mp.mpf("1.061") * alpha * beta)
    return mp.mpf("3.75") * psi * R * mu / c["M"]


def tgs2(c: dict):
    """Tee, Gotoh and Stewart (1966) Lennard-Jones estimates: sigma in m, epsilon/k in K."""
    sig_A = (mp.mpf("2.3551") - mp.mpf("0.0874") * c["omega"]) * (c["Tc"] / (c["Pc"] / ATM)) ** (
        mp.mpf(1) / 3
    )
    eps = (mp.mpf("0.7915") + mp.mpf("0.1693") * c["omega"]) * c["Tc"]
    return sig_A * mp.mpf("1e-10"), eps


def omega_d(ts):
    """Neufeld, Janzen and Aziz (1972) Omega(1,1)* (registration eq. D2)."""
    return (
        mp.mpf("1.06036") / ts ** mp.mpf("0.15610")
        + mp.mpf("0.19300") / mp.exp(mp.mpf("0.47635") * ts)
        + mp.mpf("1.03587") / mp.exp(mp.mpf("1.52996") * ts)
        + mp.mpf("1.76474") / mp.exp(mp.mpf("3.89411") * ts)
    )


def omega_v(ts):
    """Neufeld et al. (1972) Omega(2,2)* six-constant form (used only for the C17 sensitivity)."""
    return (
        mp.mpf("1.16145") * ts ** mp.mpf("-0.14874")
        + mp.mpf("0.52487") * mp.exp(mp.mpf("-0.77320") * ts)
        + mp.mpf("2.16178") * mp.exp(mp.mpf("-2.43787") * ts)
    )


def d_ce(ci: dict, cj: dict, T, P, *, om=omega_d):
    """First-order Chapman-Enskog binary diffusivity, m2/s (registration eq. D1)."""
    si, ei = tgs2(ci)
    sj, ej = tgs2(cj)
    sig = (si + sj) / 2
    ts = T / mp.sqrt(ei * ej)
    mred = ci["M"] * cj["M"] / ((ci["M"] + cj["M"]) * NA)
    return mp.mpf(3) / 16 * mp.sqrt(2 * mp.pi * (KB * T) ** 3 / mred) / (
        P * mp.pi * sig**2 * om(ts)
    ), ts


def phi(mui, muj, Mi, Mj):
    return (1 + mp.sqrt(mui / muj) * (Mj / Mi) ** mp.mpf("0.25")) ** 2 / mp.sqrt(8 * (1 + Mi / Mj))


def mix(y, mus, lams, Ms):
    """Wilke (1950) viscosity and Wassiljewa / Mason-Saxena (1958, epsilon = 1) conductivity."""
    n = len(y)
    den = [sum(y[j] * phi(mus[i], mus[j], Ms[i], Ms[j]) for j in range(n)) for i in range(n)]
    mu = sum(y[i] * mus[i] / den[i] for i in range(n) if y[i] != 0)
    lam = sum(y[i] * lams[i] / den[i] for i in range(n) if y[i] != 0)
    return mu, lam, den


def rho_r(recs, names, y, T, P):
    return P * sum(yi * recs[n]["Vc"] for n, yi in zip(names, y, strict=True)) / (R * T)


# ---- float64 versions for the floor (same constants, binary64) ---------------------------------


def lucas_mu_f(c: dict, T: float) -> float:
    Tr = T / float(c["Tc"])
    M = float(c["M"]) * 1000
    Pc = float(c["Pc"]) / 1e5
    xi = 0.176 * (float(c["Tc"]) / (M**3 * Pc**4)) ** (1 / 6)
    mur = 52.46 * float(c["dipole_D"]) ** 2 * Pc / float(c["Tc"]) ** 2
    FP = 1.0
    if mur >= 0.022:
        base = 30.55 * (0.292 - float(c["Zc"])) ** 1.72
        FP = 1 + base * (abs(0.96 + 0.1 * (Tr - 0.7)) if mur >= 0.075 else 1.0)
    FQ = 1.0
    if c["Q"] is not None:
        d = Tr - 12
        FQ = (
            1.22
            * float(c["Q"]) ** 0.15
            * (1 + 0.00385 * (d * d) ** (1 / M) * math.copysign(1.0, d))
        )
    br = 0.807 * Tr**0.618 - 0.357 * math.exp(-0.449 * Tr) + 0.340 * math.exp(-4.058 * Tr) + 0.018
    return br * FP * FQ / xi * 1e-7


# ---- registered states -------------------------------------------------------------------------

PURE_T = (300, 600)
PURE_P = 1000  # Pa: the dilute limit for the (b) comparison
MIXES = {
    "MX1": {
        "T": 300,
        "P": 101325,
        "y": {"N2": "0.7809", "O2": "0.2095", "Ar": "0.0093", "CO2": "0.0003"},
    },
    "MX2": {
        "T": 300,
        "P": 100000,
        "y": {"CH4": "0.90", "C2H6": "0.06", "C3H8": "0.03", "N2": "0.01"},
    },
    "MX3": {"T": 500, "P": 101325, "y": {"N2": "0.72", "CO2": "0.10", "H2O": "0.15", "O2": "0.03"}},
    "MX4": {
        "T": 700,
        "P": 1000000,
        "y": {"H2": "0.70", "N2": "0.233", "NH3": "0.03", "Ar": "0.012", "CH4": "0.025"},
    },
}
REFUSED_DENSE = {"T": 700, "P": 15000000, "mix": "MX4"}  # the loop pressure: rho_r above the bound
CPSTATES = {
    "CP1": ("H2O", 298.15, 101325.0, "LIQUID"),
    "CP2": ("H2O", 433.15, 100000.0, "VAPOR"),
    "CP3": ("NH3", 239.0, 101325.0, "LIQUID"),
    "CP4": ("NH3", 239.0, 101325.0, "VAPOR"),
    "CP5": ("N2", 300.0, 1.0e7, "VAPOR"),
    "CP6": ("CO2", 300.0, 1.0e7, "LIQUID"),
    "CP7": ("N2", 300.0, 1.0e7, "FLUID"),
}
IAPWS_MU = [  # IAPWS R12-08 Table 4 (T K, rho kg/m3, mu micro-Pa s), mu_2 = 1
    (298.15, 998, "889.735100"),
    (298.15, 1200, "1437.649467"),
    (373.15, 1000, "307.883622"),
    (433.15, 1, "14.538324"),
    (433.15, 1000, "217.685358"),
    (873.15, 1, "32.619287"),
    (873.15, 100, "35.802262"),
    (873.15, 600, "77.430195"),
    (1173.15, 1, "44.217245"),
    (1173.15, 100, "47.640433"),
    (1173.15, 400, "64.154608"),
]
IAPWS_LAM = [
    (298.15, 998, "607.712868"),
    (298.15, 1200, "799.038144"),
]  # IAPWS R15-11 Table 4, mW/(m K)


def coolprop_state(fluid: str, T: float, P: float, family: str):
    st = CP.AbstractState("HEOS", fluid)
    if family == "LIQUID":
        st.specify_phase(CP.iphase_liquid)
    elif family == "VAPOR":
        st.specify_phase(CP.iphase_gas)
    st.update(CP.PT_INPUTS, P, T)
    return st.rhomolar(), st.viscosity(), st.conductivity()


def main() -> tuple[dict, dict]:
    recs = records()
    ref: dict = {"dps": 50, "coolprop": CoolProp.__version__, "rho_r_max": s(RHO_R_MAX, 3)}
    ref["components"] = {
        n: {
            "record": recs[n]["src"],
            "coolprop_fluid": recs[n]["fluid"],
            "critical_volume_m3_mol": s(recs[n]["Vc"], 17),
            "Zc": s(recs[n]["Zc"], 17),
            "dipole_moment_C_m": s(recs[n]["dipole_D"] * DEBYE, 17),
            "dipole_moment_D": NEW[n]["dipole_D"],
            "lucas_quantum_parameter": NEW[n]["Q"],
        }
        for n in ORDER
    }
    oin: dict = {"components": {}, "pure_states": {}, "Tstar_grid": [], "wilke_cases": {}}
    for n in ORDER:
        c = recs[n]
        oin["components"][n] = {
            "cas": c["cas"],
            "Tc_K": float(c["Tc"]),
            "Pc_Pa": float(c["Pc"]),
            "omega": float(c["omega"]),
            "M_g_mol": float(c["M"] * 1000),
            "Zc": float(c["Zc"]),
            "dipole_D": float(c["dipole_D"]),
        }

    # Pure dilute gas (group G)
    pure = {}
    floors = []
    devs = {"mu": {}, "lambda": {}}
    for n in ORDER:
        c = recs[n]
        for T in PURE_T:
            key = f"G-{n}-{T}"
            Tm = mp.mpf(T)
            mu = lucas_mu(c, Tm)
            lam = chung_lambda(c, Tm, mu)
            cv = cv_ig(c, Tm)
            pure[key] = {
                "component": n,
                "T_K": T,
                "mu_Pa_s": s(mu),
                "lambda_W_mK": s(lam),
                "Cv_J_molK": s(cv),
            }
            oin["pure_states"][key] = {"component": n, "T_K": float(T), "Cv_J_molK": float(cv)}
            floors.append(abs(mp.mpf(lucas_mu_f(c, float(T))) / mu - 1))
            cpmu = mp.mpf(repr(CP.PropsSI("V", "T", T, "P", PURE_P, c["fluid"])))
            cplam = mp.mpf(repr(CP.PropsSI("L", "T", T, "P", PURE_P, c["fluid"])))
            devs["mu"][key] = mu / cpmu - 1
            devs["lambda"][key] = lam / cplam - 1
            pure[key]["coolprop_mu_Pa_s"] = s(cpmu, 12)
            pure[key]["coolprop_lambda_W_mK"] = s(cplam, 12)
            claim("C1", c["cp_T"][0] <= T <= c["cp_T"][1], f"{key} inside the cp record's validity")
    ref["pure"] = pure
    floor = max(floors)
    ref["floor_rel_lucas_binary64"] = s(floor, 3)
    claim("C2", floor < mp.mpf("1e-14"), "binary64 floor of Lucas below 1e-14 relative")

    # Validation (b): reported, not gated; bands from the measured worst with margin
    worst_mu = max(abs(v) for v in devs["mu"].values())
    worst_lam = max(abs(v) for v in devs["lambda"].values())
    ref["b_dev_mu"] = {k: s(v, 4) for k, v in devs["mu"].items()}
    ref["b_dev_lambda"] = {k: s(v, 4) for k, v in devs["lambda"].items()}
    ref["b_worst"] = {"mu": s(worst_mu, 4), "lambda": s(worst_lam, 4)}
    polar = {"H2O", "NH3"}
    w_lnp = max(abs(v) for k, v in devs["lambda"].items() if k.split("-")[1] not in polar)
    w_lp = max(abs(v) for k, v in devs["lambda"].items() if k.split("-")[1] in polar)
    ref["b_bands"] = {"mu": "0.08", "lambda_nonpolar": "0.10", "lambda_polar": "0.35"}
    ref["b_worst_by_class"] = {"lambda_nonpolar": s(w_lnp, 4), "lambda_polar": s(w_lp, 4)}
    claim(
        "C26",
        worst_mu < mp.mpf("0.08") and w_lnp < mp.mpf("0.10") and w_lp < mp.mpf("0.35"),
        "(b) worst inside the bands",
    )

    # Lennard-Jones, Neufeld grid
    lj = {n: tgs2(recs[n]) for n in ORDER}
    ref["lennard_jones"] = {n: {"sigma_m": s(v[0]), "epsilon_k_K": s(v[1])} for n, v in lj.items()}
    grid = [mp.mpf(x) for x in ("0.3", "0.5", "1", "2", "5", "10", "30", "100")]
    oin["Tstar_grid"] = [float(t) for t in grid]

    # Mixtures (groups M and D)
    mixes = {}
    DFLOOR: list = []
    for key, m in MIXES.items():
        names = list(m["y"])
        y = [mp.mpf(v) for v in m["y"].values()]
        claim("C3", abs(sum(y) - 1) < mp.mpf("1e-45"), f"{key} fractions sum to 1 (decimal inputs)")
        T, P = mp.mpf(m["T"]), mp.mpf(m["P"])
        mus = [lucas_mu(recs[n], T) for n in names]
        lams = [chung_lambda(recs[n], T, mus[i]) for i, n in enumerate(names)]
        Ms = [recs[n]["M"] for n in names]
        mu, lam, den = mix(y, mus, lams, Ms)
        rr = rho_r(recs, names, y, T, P)
        claim(
            "C4",
            rr <= RHO_R_MAX * mp.mpf("0.9"),
            f"{key} rho_r {rr} at least 10 % inside the bound",
        )
        D = {}
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                dij, ts = d_ce(recs[names[i]], recs[names[j]], T, P)
                dji, _ = d_ce(recs[names[j]], recs[names[i]], T, P)
                claim("C5", abs(dij / dji - 1) < mp.mpf("1e-45"), "D symmetric")
                claim(
                    "C6",
                    TSTAR[0] * mp.mpf("1.1") <= ts <= TSTAR[1] / mp.mpf("1.1"),
                    f"T* {ts} inside Neufeld's range",
                )
                d2, _ = d_ce(recs[names[i]], recs[names[j]], T, 2 * P)
                claim("C7", abs(dij / d2 - 2) < mp.mpf("1e-45"), "D proportional to 1/P")
                # Poling's printed constant 0.00266 against the exact kinetic-theory constant
                si, ei = lj[names[i]]
                sj, ej = lj[names[j]]
                Mab = 2 / (1 / (Ms[i] * 1000) + 1 / (Ms[j] * 1000))
                dpol = (
                    mp.mpf("0.00266")
                    * T ** mp.mpf("1.5")
                    / (P / BAR * mp.sqrt(Mab) * ((si + sj) / 2 * 1e10) ** 2 * omega_d(ts))
                    * mp.mpf("1e-4")
                )
                claim(
                    "C8",
                    abs(dpol / dij - 1) < mp.mpf("2e-3"),
                    "0.00266 is the exact constant to 2e-3",
                )
                D[f"{names[i]}|{names[j]}"] = {"D_m2_s": s(dij), "Tstar": s(ts, 12)}
                sf, ef = float((si + sj) / 2), math.sqrt(float(ei) * float(ej))
                tf = float(T) / ef
                omf = (
                    1.06036 / tf**0.15610
                    + 0.19300 / math.exp(0.47635 * tf)
                    + 1.03587 / math.exp(1.52996 * tf)
                    + 1.76474 / math.exp(3.89411 * tf)
                )
                mf = float(Ms[i]) * float(Ms[j]) / ((float(Ms[i]) + float(Ms[j])) * 6.02214076e23)
                df = (
                    3
                    / 16
                    * math.sqrt(2 * math.pi * (1.380649e-23 * float(T)) ** 3 / mf)
                    / (float(P) * math.pi * sf**2 * omf)
                )
                DFLOOR.append(abs(mp.mpf(df) / dij - 1))
        mixes[key] = {
            "T_K": m["T"],
            "P_Pa": m["P"],
            "y": m["y"],
            "rho_r": s(rr, 12),
            "mu_i_Pa_s": {n: s(v) for n, v in zip(names, mus, strict=True)},
            "lambda_i_W_mK": {n: s(v) for n, v in zip(names, lams, strict=True)},
            "mu_Pa_s": s(mu),
            "lambda_W_mK": s(lam),
            "D": D,
        }
        oin["wilke_cases"][key] = {
            "y": [float(v) for v in y],
            "mu_Pa_s": [float(v) for v in mus],
            "M_g_mol": [float(v * 1000) for v in Ms],
        }
        # Identity I1: one component present, the rest exactly 0, equals the pure value
        y1 = [mp.mpf(1)] + [mp.mpf(0)] * (len(y) - 1)
        mu1, lam1, _ = mix(y1, mus, lams, Ms)
        claim(
            "C9", mu1 == mus[0] and lam1 == lams[0], f"{key} y = e_1 gives the pure values exactly"
        )
        # Identity I2: a zero-fraction extra component changes nothing
        mu_d, lam_d, _ = mix(
            y + [mp.mpf(0)], mus + [mus[0] * 3], lams + [lams[0] * 3], Ms + [Ms[0] * 5]
        )
        claim(
            "C10",
            abs(mu_d / mu - 1) < mp.mpf("1e-45") and abs(lam_d / lam - 1) < mp.mpf("1e-45"),
            "zero fraction inert",
        )
        # Sensitivity: permuting the molar masses (an index error) moves mu_m by far more than 1e-10
        mu_p, _, _ = mix(y, mus, lams, Ms[1:] + Ms[:1])
        mixes[key]["sens_permuted_M"] = s(abs(mu_p / mu - 1), 4)
        claim("C11", abs(mu_p / mu - 1) > mp.mpf("1e-4"), f"{key} permuted M detectable")
        # Sensitivity: Herning-Zipperer instead of Mason-Saxena for lambda (a wrong mixing rule)
        lam_hz = sum(
            y[i] * lams[i] / sum(y[j] * mp.sqrt(Ms[j] / Ms[i]) for j in range(len(y)))
            for i in range(len(y))
        )
        mixes[key]["sens_herning_zipperer_lambda"] = s(abs(lam_hz / lam - 1), 4)
        claim(
            "C12",
            abs(lam_hz / lam - 1) > mp.mpf("1e-4"),
            f"{key} wrong lambda mixing rule detectable",
        )
    ref["mixtures"] = mixes
    ref["floor_rel_D_binary64"] = s(max(DFLOOR), 3)
    claim(
        "C25",
        max(DFLOOR) < mp.mpf("1e-14"),
        "binary64 floor of the Chapman-Enskog D below 1e-14 relative",
    )

    # Refused: the loop pressure
    m = MIXES[REFUSED_DENSE["mix"]]
    names = list(m["y"])
    y = [mp.mpf(v) for v in m["y"].values()]
    rr = rho_r(recs, names, y, mp.mpf(REFUSED_DENSE["T"]), mp.mpf(REFUSED_DENSE["P"]))
    claim(
        "C13", rr >= RHO_R_MAX * mp.mpf("1.5"), "the loop-pressure state lies well above the bound"
    )
    ref["refused_dense"] = {**REFUSED_DENSE, "rho_r": s(rr, 12)}

    # Identity I3 (two identical copies of N2 at any split equal pure N2) and
    # I4 (Mason-Saxena = phi)
    c = recs["N2"]
    mu0 = lucas_mu(c, mp.mpf(300))
    lam0 = chung_lambda(c, mp.mpf(300), mu0)
    mu2, lam2, _ = mix([mp.mpf("0.3"), mp.mpf("0.7")], [mu0, mu0], [lam0, lam0], [c["M"], c["M"]])
    claim(
        "C14",
        abs(mu2 / mu0 - 1) < mp.mpf("1e-45") and abs(lam2 / lam0 - 1) < mp.mpf("1e-45"),
        "identical copies",
    )
    # Monatomic limit: Ar has Cv = 3R/2 -> Psi = 1 -> lambda = 15/4 R mu / M exactly
    ar = recs["Ar"]
    lam_ar = chung_lambda(ar, mp.mpf(300), mp.mpf("2e-5"), cv=mp.mpf("1.5") * R)
    claim(
        "C15",
        abs(lam_ar / (mp.mpf("3.75") * R * mp.mpf("2e-5") / ar["M"]) - 1) < mp.mpf("1e-45"),
        "Eucken monatomic limit",
    )
    cvar = [cv_ig(ar, mp.mpf(T)) / R for T in PURE_T]
    ref["Ar_Cv_over_R"] = [s(v, 12) for v in cvar]
    for T in PURE_T:
        row = pure[f"G-Ar-{T}"]
        lim = mp.mpf("3.75") * R * mp.mpf(row["mu_Pa_s"]) / ar["M"]
        claim(
            "C27",
            abs(mp.mpf(row["lambda_W_mK"]) / lim - 1) < mp.mpf("1e-6"),
            "Ar at G: lambda = 3.75 R mu / M to 1e-6",
        )
    claim(
        "C16",
        all(abs(v - mp.mpf("1.5")) < mp.mpf("1e-6") for v in cvar),
        "Ar record Cv/R = 1.5 to 1e-6",
    )

    # Sensitivities of the pure-component forms (smallest error worth catching)
    sens = {}
    nh = recs["NH3"]
    sens["NH3_polar_FP_dropped"] = abs(
        lucas_mu(nh, mp.mpf(300), polar=False) / lucas_mu(nh, mp.mpf(300)) - 1
    )
    sens["H2_quantum_FQ_dropped"] = abs(
        lucas_mu(recs["H2"], mp.mpf(300), quantum=False) / lucas_mu(recs["H2"], mp.mpf(300)) - 1
    )
    co2 = recs["CO2"]
    mco2 = lucas_mu(co2, mp.mpf(300))
    sens["CO2_Cp_for_Cv"] = abs(
        chung_lambda(co2, mp.mpf(300), mco2, cv=cv_ig(co2, mp.mpf(300)) + R)
        / chung_lambda(co2, mp.mpf(300), mco2)
        - 1
    )
    d11, _ = d_ce(recs["N2"], recs["O2"], mp.mpf(300), mp.mpf(101325))
    d22, _ = d_ce(recs["N2"], recs["O2"], mp.mpf(300), mp.mpf(101325), om=omega_v)
    sens["N2O2_Omega22_for_Omega11"] = abs(d22 / d11 - 1)
    ref["sensitivities"] = {k: s(v, 4) for k, v in sens.items()}
    claim(
        "C17",
        all(v > mp.mpf("1e-3") for v in sens.values()),
        "each registered slip moves a value by more than 1e-3",
    )

    # Domain bound: measured dense excess at rho_r = RHO_R_MAX (CoolProp, pure fluids)
    excess = {}
    for n in ("N2", "CH4", "CO2", "H2", "Ar"):
        f = recs[n]["fluid"]
        Tc = float(recs[n]["Tc"])
        for tr in (1.2, 2.0, 4.0):
            T = tr * Tc
            if T > CP.PropsSI("Tmax", f):
                continue
            P = float(RHO_R_MAX * R * T / recs[n]["Vc"])
            m0, k0 = CP.PropsSI("V", "T", T, "P", 100.0, f), CP.PropsSI("L", "T", T, "P", 100.0, f)
            m1, k1 = CP.PropsSI("V", "T", T, "P", P, f), CP.PropsSI("L", "T", T, "P", P, f)
            excess[f"{n}-Tr{tr}"] = {"mu": round(m1 / m0 - 1, 4), "lambda": round(k1 / k0 - 1, 4)}
    ref["dense_excess_at_bound"] = excess
    claim(
        "C18",
        max(v["mu"] for v in excess.values()) < 0.03,
        "viscosity excess at the bound below 3 %",
    )
    claim(
        "C19",
        max(v["lambda"] for v in excess.values()) < 0.07,
        "conductivity excess at the bound below 7 %",
    )

    # CoolProp source states (group P)
    cps = {}
    for key, (n, T, P, fam) in CPSTATES.items():
        rho, mu, lam = coolprop_state(recs[n]["fluid"], T, P, fam)
        alt_mu = (
            CP.PropsSI(
                "V",
                "T",
                T,
                "P|" + {"LIQUID": "liquid", "VAPOR": "gas", "FLUID": "not_imposed"}[fam],
                P,
                recs[n]["fluid"],
            )
            if fam != "FLUID"
            else CP.PropsSI("V", "T", T, "P", P, recs[n]["fluid"])
        )
        cps[key] = {
            "component": n,
            "T_K": T,
            "P_Pa": P,
            "phase": fam,
            "rhomolar": repr(rho),
            "mu_Pa_s": repr(mu),
            "lambda_W_mK": repr(lam),
            "api_floor_rel": f"{abs(alt_mu / mu - 1):.1e}",
        }
        claim(
            "C20", abs(alt_mu / mu - 1) < 1e-12, f"{key}: two CoolProp entry points agree to 1e-12"
        )
    ratio = float(mp.mpf(cps["CP3"]["mu_Pa_s"]) / mp.mpf(cps["CP4"]["mu_Pa_s"]))
    ref["CP3_over_CP4_mu"] = f"{ratio:.4g}"
    claim("C21", ratio > 10, "liquid and vapour branches at one (T, P) differ by more than x10")
    claim(
        "C22",
        cps["CP5"]["mu_Pa_s"] == cps["CP7"]["mu_Pa_s"],
        "FLUID equals the stable branch (N2 at 300 K)",
    )
    ref["coolprop_states"] = cps

    # IAPWS anchors: CoolProp's water transport reproduces the published check values
    W = CP.AbstractState("HEOS", "Water")
    worst = 0.0
    for T, rho, val in IAPWS_MU:
        W.update(CP.DmassT_INPUTS, rho, T)
        worst = max(worst, abs(W.viscosity() * 1e6 / float(val) - 1))
    for T, rho, val in IAPWS_LAM:
        W.update(CP.DmassT_INPUTS, rho, T)
        worst = max(worst, abs(W.conductivity() * 1e3 / float(val) - 1))
    ref["iapws_anchor_worst_rel"] = f"{worst:.1e}"
    claim(
        "C23",
        worst < 1e-7,
        "CoolProp water transport matches IAPWS R12-08 / R15-11 check values to 1e-7",
    )

    # Oracle comparison (committed chemicals 1.5.2 rows)
    if ORACLE.exists():
        o = json.loads(ORACLE.read_text())
        worst_o = mp.mpf(0)
        for key, row in o["lucas_chung_pure"].items():
            worst_o = max(worst_o, abs(mp.mpf(row["mu_Pa_s"]) / mp.mpf(pure[key]["mu_Pa_s"]) - 1))
            # chemicals' Chung is evaluated at its own Lucas mu; compare on the same mu
            c = recs[pure[key]["component"]]
            lam_o = chung_lambda(
                c,
                mp.mpf(pure[key]["T_K"]),
                mp.mpf(row["mu_Pa_s"]),
                cv=mp.mpf(pure[key]["Cv_J_molK"]),
            )
            worst_o = max(worst_o, abs(mp.mpf(row["lambda_W_mK"]) / lam_o - 1))
        for n, row in o["lennard_jones_tgs2"].items():
            worst_o = max(worst_o, abs(mp.mpf(row["sigma_m"]) * mp.mpf("1e-10") / lj[n][0] - 1))
            worst_o = max(worst_o, abs(mp.mpf(row["epsilon_k_K"]) / lj[n][1] - 1))
        for t, v in o["neufeld_omega11"].items():
            worst_o = max(worst_o, abs(mp.mpf(v) / omega_d(mp.mpf(t)) - 1))
        for key, v in o["wilke"].items():
            worst_o = max(worst_o, abs(mp.mpf(v) / mp.mpf(mixes[key]["mu_Pa_s"]) - 1))
        ref["oracle"] = {
            "file": "benchmarks/x17/oracle-chemicals.json",
            "version": o["oracle"],
            "worst_rel": s(worst_o, 3),
        }
        claim(
            "C24",
            worst_o < mp.mpf("1e-12"),
            f"the 50-digit forms agree with chemicals to 1e-12 (worst {worst_o})",
        )
    else:
        ref["oracle"] = None
    claims = ", ".join(sorted(set(CLAIMS), key=lambda x: int(x[1:])))
    ref["claims"] = f"{len(set(CLAIMS))} distinct claims asserted ({claims})"
    return ref, oin


def dump(d: dict) -> str:
    return json.dumps(d, indent=1, sort_keys=True, ensure_ascii=True) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    ref, oin = main()
    if a.check:
        ok = (
            OUT.read_text() == dump(ref)
            and ORACLE_IN.read_text() == dump(oin)
            and ref["oracle"] is not None
        )
        print(f"x17_reference --check: {'PASS' if ok else 'FAIL'} ({ref['claims']})")
        sys.exit(0 if ok else 1)
    OUT.write_text(dump(ref))
    ORACLE_IN.write_text(dump(oin))
    print(f"wrote {OUT.relative_to(ROOT)} and {ORACLE_IN.relative_to(ROOT)} ({ref['claims']})")
