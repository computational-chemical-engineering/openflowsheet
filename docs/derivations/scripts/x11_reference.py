"""X11 rest reference values (docs/derivations/X11-registration.md, sections 2 to 6).

    python docs/derivations/scripts/x11_reference.py           # write the JSON and the tables
    python docs/derivations/scripts/x11_reference.py --check   # regenerate in memory, compare bytes

Needs CoolProp 8.0.0 and mpmath 1.3.0 (numpy only for the measured sensitivities), and
`openflowsheet.canonical` (ADR 0002 D3's canonical JSON, used only to spell and hash the tables).
CoolProp is a generation-time dependency only: the committed tables carry its numbers, and no
test or runtime path imports it for X11.

Writes `benchmarks/x11/reference.json` and the fit tables `benchmarks/x11/tables/*.json`, each
table file being exactly the canonical JSON bytes of its normalised table (no trailing newline),
so that the SHA-256 of the file's bytes is the table's document SHA (registration section 1.3).

The expected fit of every table is computed twice, independently: in exact rational arithmetic
(`fractions.Fraction`, normal equations solved by Gauss-Jordan elimination) and with mpmath at 80
digits (LU on the normal equations). The registered doubles are the correctly rounded exact
solution; every claim below is asserted, and the script refuses to write when one fails.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any

import mpmath as mp

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from openflowsheet.canonical import canonical_json, document_sha256  # noqa: E402

OUT = ROOT / "benchmarks" / "x11" / "reference.json"
TABLES = ROOT / "benchmarks" / "x11" / "tables"

R_TEXT = "8.31446261815324"  # J/(mol K), exact (ADR 0061 D4: R = 8.31446261815324 exactly)
R = Fraction(R_TEXT)
TABLE_FORMAT = "openflowsheet-fit-table-v1"
FIT_FORMAT = "openflowsheet-fit-v1"
N_MAX = 10000
P = 5  # coefficients of cp_ig_poly4_theta

CLAIMS: list[str] = []


def claim(cid: str, ok: bool, what: str) -> None:
    if not ok:
        raise SystemExit(f"x11_reference: claim {cid} fails: {what}")
    CLAIMS.append(cid)


def sig(x: Any, n: int = 3) -> str:
    return mp.nstr(mp.mpf(x), n, min_fixed=0, max_fixed=0)


# ---------------------------------------------------------------------------------------------
# The table and the fit, as the registration (section 1.3) defines them
# ---------------------------------------------------------------------------------------------


def make_table(points: list[tuple[float, float]]) -> dict[str, Any]:
    """The normalised table: points sorted ascending by (T, c_p), duplicates kept."""
    return {
        "table_format": TABLE_FORMAT,
        "variable": {"name": "T", "kind": "temperature", "unit": "K"},
        "result": {"kind": "molar_heat_capacity", "unit": "J/(mol K)"},
        "points": [[float(x), float(y)] for x, y in sorted(points)],
    }


def theta(x: float) -> Fraction:
    return Fraction(x) / 1000


def exact_fit(table: dict[str, Any], r: Fraction = R) -> list[Fraction]:
    """The exact minimiser of sum_i (y_i/R - sum_k b_k theta_i^k)^2 over b (OLS on c_p/R)."""
    s = [Fraction(0)] * (2 * P - 1)
    h = [Fraction(0)] * P
    for x, y in table["points"]:
        t, yr, pw = theta(x), Fraction(y) / r, Fraction(1)
        for k in range(2 * P - 1):
            s[k] += pw
            if k < P:
                h[k] += pw * yr
            pw *= t
    a = [[s[j + k] for k in range(P)] + [h[j]] for j in range(P)]
    for i in range(P):
        piv = a[i][i]
        if piv == 0:
            raise ValueError("singular normal equations")
        for row in range(P):
            if row != i and a[row][i] != 0:
                f = a[row][i] / piv
                a[row] = [u - f * v for u, v in zip(a[row], a[i], strict=True)]
    return [a[i][P] / a[i][i] for i in range(P)]


def mp_fit(table: dict[str, Any], dps: int = 80) -> list[Any]:
    with mp.workdps(dps):
        rr = mp.mpf(R_TEXT)
        th = [mp.mpf(x) / 1000 for x, _ in table["points"]]
        a = mp.matrix([[t**k for k in range(P)] for t in th])
        y = mp.matrix([mp.mpf(v) / rr for _, v in table["points"]])
        b = mp.lu_solve(a.T * a, a.T * y)
        return [b[k] for k in range(P)]


def round_decimal(x: Fraction, d: int) -> Fraction:
    return Fraction(round(x * 10**d), 10**d)  # Fraction.__round__ is half-even


def decimal_margin(x: Fraction, d: int) -> Fraction:
    """Absolute distance of x from its nearest decimal rounding boundary (half-integer of 10^-d)."""
    s = x * 10**d
    frac = s - math.floor(s)
    return abs(frac - Fraction(1, 2)) / 10**d


def binary_margin(x: Fraction) -> Fraction:
    """Relative distance of x from the nearest binary64 rounding midpoint around float(x)."""
    d = float(x)
    lo = (Fraction(d) + Fraction(math.nextafter(d, -math.inf))) / 2
    hi = (Fraction(d) + Fraction(math.nextafter(d, math.inf))) / 2
    return min(abs(x - lo), abs(hi - x)) / abs(x)


def stored(b: list[Fraction], rounding: int | None) -> list[float]:
    return [float(round_decimal(v, rounding) if rounding is not None else v) for v in b]


def residual_stats(
    table: dict[str, Any], coeffs: list[float]
) -> tuple[dict[str, float], list[Fraction]]:
    """max_abs, max_rel, rms of r_i = y_i - R sum_k b_k theta_i^k with the stored doubles b_k."""
    bf = [Fraction(c) for c in coeffs]
    res, rel = [], []
    for x, y in table["points"]:
        t = theta(x)
        r = Fraction(y) - R * sum(bk * t**k for k, bk in enumerate(bf))
        res.append(r)
        rel.append(abs(r) / Fraction(y))
    m_abs = max(abs(r) for r in res)
    m_rel = max(rel)
    msq = sum(r * r for r in res) / len(res)
    out = {"max_abs": float(m_abs), "max_rel": float(m_rel), "rms": math.sqrt(float(msq))}
    return out, [m_abs, m_rel, msq]


def transformation(n: int, rounding: int | None, stats: dict[str, float]) -> str:
    return canonical_json(
        {
            "fit_format": FIT_FORMAT,
            "objective": "ols",
            "n_points": n,
            "rounding": None if rounding is None else {"decimals": rounding},
            "residuals": {
                "max_abs": stats["max_abs"],
                "max_rel": stats["max_rel"],
                "rms": stats["rms"],
                "unit": "J/(mol K)",
            },
        }
    ).decode("ascii")


def fit_case(cid: str, table: dict[str, Any], rounding: int | None) -> dict[str, Any]:
    b = exact_fit(table)
    bm = mp_fit(table)
    with mp.workdps(80):
        agree = max(
            abs((mp.mpf(v.numerator) / v.denominator - w) / w) for v, w in zip(b, bm, strict=True)
        )
    claim(
        "C3",
        agree < mp.mpf("1e-60"),
        f"{cid}: exact and 80-digit fits agree to 1e-60 (worst {agree})",
    )
    if rounding is None:
        margin = min(binary_margin(v) for v in b)
        claim(
            "C4",
            margin > Fraction(1, 10**40),
            f"{cid}: each b_k is > 1e-40 rel from a binary64 midpoint",
        )
    else:
        margin = min(decimal_margin(v, rounding) for v in b)
        claim(
            "C4",
            margin > Fraction(1, 10**30),
            f"{cid}: each b_k is > 1e-30 from a {rounding}-decimal boundary",
        )
    coeffs = stored(b, rounding)
    stats, exact_stats = residual_stats(table, coeffs)
    claim(
        "C5",
        all(binary_margin(v) > Fraction(1, 10**40) for v in exact_stats if v != 0),
        f"{cid}: the residual statistics are > 1e-40 rel from a binary64 midpoint",
    )
    return {
        "rounding": None if rounding is None else {"decimals": rounding},
        "coefficients": dict(zip(("b0", "b1", "b2", "b3", "b4"), coeffs, strict=True)),
        "residuals": stats,
        "validity_T": [table["points"][0][0], table["points"][-1][0]],
        "transformation": transformation(len(table["points"]), rounding, stats),
        "margin": sig(float(margin), 3),
    }


# ---------------------------------------------------------------------------------------------
# Synthetic cases (section 2.1)
# ---------------------------------------------------------------------------------------------

S1_TRUTH = ["3.5", "-1.25", "2.0", "0.75", "-0.5"]
GRID_S = list(range(200, 1001, 50))  # 17 temperatures, K


def truth_cp(temp: int, b: list[str]) -> Any:
    with mp.workdps(50):
        t = mp.mpf(temp) / 1000
        return mp.mpf(R_TEXT) * sum(mp.mpf(bk) * t**k for k, bk in enumerate(b))


def synthetic() -> dict[str, dict[str, Any]]:
    s1 = make_table([(float(tk), float(truth_cp(tk, S1_TRUTH))) for tk in GRID_S])
    s2 = make_table(
        [
            (float(tk), float(truth_cp(tk, S1_TRUTH) * (1 + mp.mpf("1e-3") * (-1) ** i)))
            for i, tk in enumerate(GRID_S)
        ]
    )
    return {"S1": s1, "S2": s2}


# ---------------------------------------------------------------------------------------------
# Seider VCM (section 2.2): CoolProp 8.0.0's ideal-gas part, W3's registered coefficients
# ---------------------------------------------------------------------------------------------

COOLPROP = {
    "C2H4": "Ethylene",
    "Cl2": "Chlorine",
    "EDC": "Dichloroethane",
    "VC": "VinylChloride",
    "HCl": "HydrogenChloride",
}
GRID_W3 = list(range(240, 801, 10))  # 57 temperatures, K (W3 registration section 3)
# W3 registration section 3 (git show wp/W3:docs/derivations/W3-seider-vcm-registration.md,
# branch head 5597418b),
# its table "b_0 ... b_4" and "fit max rel. residual, 240-800 K", copied as printed.
W3_B = {
    "C2H4": ["3.781088", "-7.703250", "63.428583", "-85.130455", "37.758185"],
    "Cl2": ["2.667442", "8.501385", "-16.892690", "16.150081", "-6.003375"],
    "EDC": ["13.187508", "-42.705040", "151.872170", "-174.407706", "69.608137"],
    "VC": ["1.463623", "17.875243", "0.894533", "-19.211839", "11.611304"],
    "HCl": ["3.435371", "0.759163", "-3.022544", "4.827475", "-2.227201"],
}
W3_MAXREL = {
    "C2H4": "4.27e-3",
    "Cl2": "2.64e-4",
    "EDC": "7.05e-4",
    "VC": "1.74e-3",
    "HCl": "6.93e-5",
}
CP_TERMS = {"IdealGasHelmholtzLogTau", "IdealGasHelmholtzPlanckEinstein"}
NO_CP_TERMS = {"IdealGasHelmholtzLead", "IdealGasHelmholtzEnthalpyEntropyOffset"}


def seider() -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    import CoolProp
    from CoolProp import CoolProp as cpl  # noqa: N813 (CoolProp names its module in CamelCase)

    claim(
        "C1",
        CoolProp.__version__ == "8.0.0",
        f"CoolProp 8.0.0 required, found {CoolProp.__version__}",
    )
    tables, info = {}, {}
    for c, name in COOLPROP.items():
        js = json.loads(cpl.get_fluid_param_string(name, "JSON"))
        eos = (js[0] if isinstance(js, list) else js)["EOS"][0]
        types = [t["type"] for t in eos["alpha0"]]
        claim(
            "C2",
            set(types) <= CP_TERMS | NO_CP_TERMS
            and types.count("IdealGasHelmholtzLogTau") == 1
            and types.count("IdealGasHelmholtzPlanckEinstein") == 1,
            f"{c}: alpha0 holds one LogTau, one PlanckEinstein, only cp-free others ({types})",
        )
        la = next(t for t in eos["alpha0"] if t["type"] == "IdealGasHelmholtzLogTau")
        pe = next(t for t in eos["alpha0"] if t["type"] == "IdealGasHelmholtzPlanckEinstein")
        r_eos = float(eos["gas_constant"])
        with mp.workdps(50):
            tr = mp.mpf(repr(eos["STATES"]["reducing"]["T"]))

            def cp0_over_r(temp: Any, la: Any = la, pe: Any = pe, tr: Any = tr) -> Any:
                tau = tr / temp
                v = 1 + mp.mpf(repr(la["a"]))
                for n_k, t_k in zip(pe["n"], pe["t"], strict=True):
                    u = mp.mpf(repr(t_k)) * tau
                    v += mp.mpf(repr(n_k)) * u**2 * mp.exp(u) / (mp.exp(u) - 1) ** 2
                return v

            st = cpl.AbstractState("HEOS", name)
            worst = mp.mpf(0)
            pts = []
            for tk in GRID_W3:
                v = cp0_over_r(mp.mpf(tk))
                st.update(cpl.DmolarT_INPUTS, 1e-10, float(tk))
                worst = max(worst, abs(mp.mpf(st.cp0molar()) / mp.mpf(repr(r_eos)) / v - 1))
                pts.append((float(tk), float(mp.mpf(R_TEXT) * v)))
        claim(
            "C6",
            worst < mp.mpf("1e-14"),
            f"{c}: CoolProp cp0molar/R_eos equals the 50-digit terms to 1e-14 ({worst})",
        )
        tab = make_table(pts)
        tables[f"seider-{c}"] = tab
        # W3's route (50-digit data, no binary64 table) against this one (the binary64 table)
        with mp.workdps(60):
            a = mp.matrix([[(mp.mpf(tk) / 1000) ** k for k in range(P)] for tk in GRID_W3])
            y = mp.matrix([cp0_over_r(mp.mpf(tk)) for tk in GRID_W3])
            b50 = mp.lu_solve(a.T * a, a.T * y)
            bex = exact_fit(tab)
            data_effect = max(
                abs(mp.mpf(v.numerator) / v.denominator - b50[k]) for k, v in enumerate(bex)
            )
        dmargin = min(decimal_margin(v, 6) for v in bex)
        claim(
            "C7",
            mp.mpf(dmargin.numerator) / dmargin.denominator > 1000 * data_effect,
            f"{c}: the 6-decimal margin exceeds 1000x the binary64 table's effect on b",
        )
        info[c] = {
            "coolprop_name": name,
            "eos": eos.get("BibTeX_EOS"),
            "r_eos": r_eos,
            "r_eos_over_r_minus_1": sig(mp.mpf(repr(r_eos)) / mp.mpf(R_TEXT) - 1, 4),
            "cp0molar_check_worst_rel": sig(worst, 3),
            "data_effect_on_b_abs": sig(data_effect, 3),
            "w3_b": W3_B[c],
            "w3_max_rel": W3_MAXREL[c],
        }
    return tables, info


# ---------------------------------------------------------------------------------------------
# Sensitivities (section 6): what a wrong implementation would change
# ---------------------------------------------------------------------------------------------


def sensitivities(
    tables: dict[str, dict[str, Any]], expected: dict[str, list[float]]
) -> dict[str, Any]:
    import numpy as np

    out: dict[str, Any] = {}
    for tid, tab in tables.items():
        b = exact_fit(tab)
        ref = [float(v) for v in b]
        x = np.array([p[0] for p in tab["points"]]) / 1000.0
        y = np.array([p[1] for p in tab["points"]]) / float(R_TEXT)
        a = np.vander(x, P, increasing=True)
        lst = np.linalg.lstsq(a, y, rcond=None)[0]
        ulps = max(abs(float(v) - r) / math.ulp(r) for v, r in zip(lst, ref, strict=True))
        # R as the binary64 nearest 8.31446261815324 instead of the exact decimal
        rd = [float(v) for v in exact_fit(tab, Fraction(float(R_TEXT)))]
        r_bits = sum(1 for u, v in zip(rd, ref, strict=True) if u != v)
        # relative weighting (objective sum ((y - f)/y)^2) instead of OLS
        w = 1.0 / y
        rel = np.linalg.lstsq(a * w[:, None], y * w, rcond=None)[0]
        rel_d = max(abs(u - v) / abs(v) for u, v in zip(rel, ref, strict=True))
        # interpolation through the first five points; dropping the last point
        i5 = np.linalg.solve(a[:5], y[:5])
        i5_d = max(abs(u - v) / abs(v) for u, v in zip(i5, ref, strict=True))
        drop = [float(v) for v in exact_fit({**tab, "points": tab["points"][:-1]})]
        drop_d = max(abs(u - v) / abs(v) for u, v in zip(drop, ref, strict=True))
        out[tid] = {
            "lstsq_float64_max_ulps": sig(ulps, 3),
            "r_binary64_coefficients_changed": r_bits,
            "relative_weighting_max_rel": sig(rel_d, 3),
            "interpolation_5_max_rel": sig(i5_d, 3),
            "drop_last_point_max_rel": sig(drop_d, 3),
        }
        if (
            tid != "s1-exact"
        ):  # S1 is an exact quartic: every objective returns its truth (why S2 exists)
            claim(
                "C8",
                rel_d > 1e-6 and i5_d > 1e-6 and drop_d > 1e-9,
                f"{tid}: each wrong objective moves b by > 1e-9 rel",
            )
    return out


# ---------------------------------------------------------------------------------------------


def build() -> tuple[dict[str, Any], dict[str, bytes]]:
    syn = synthetic()
    sei, sei_info = seider()
    tables = {"s1-exact": syn["S1"], "s2-perturbed": syn["S2"], **sei}
    files = {f"{tid}.json": canonical_json(tab) for tid, tab in tables.items()}
    for fname, data in files.items():
        claim(
            "C9",
            hashlib.sha256(data).hexdigest() == document_sha256(json.loads(data)),
            f"{fname}: file SHA = document SHA",
        )

    cases: dict[str, Any] = {}
    for tid, tab in tables.items():
        cases[tid] = {
            "file": f"benchmarks/x11/tables/{tid}.json",
            "table_sha256": document_sha256(tab),
            "n_points": len(tab["points"]),
            "fits": {"none": fit_case(tid, tab, None), "decimal6": fit_case(tid, tab, 6)},
        }

    # S1: the known answer (section 2.1)
    s1 = cases["s1-exact"]["fits"]
    truth = [float(v) for v in S1_TRUTH]
    claim(
        "C10",
        list(s1["decimal6"]["coefficients"].values()) == truth,
        "S1: the 6-decimal fit returns the truth exactly",
    )
    s1_dev = max(
        abs(u - v) / abs(v) for u, v in zip(s1["none"]["coefficients"].values(), truth, strict=True)
    )
    claim(
        "C11",
        0 < s1_dev < 1e-11,
        f"S1: the unrounded fit is within 1e-11 rel of the truth and not equal ({s1_dev})",
    )
    claim(
        "C12",
        0 < s1["decimal6"]["residuals"]["max_rel"] < 1e-15,
        "S1: the residual vanishes to the table's rounding",
    )
    s2 = cases["s2-perturbed"]["fits"]
    claim(
        "C13",
        s2["none"]["residuals"]["max_rel"] > 5e-4,
        "S2: the residual does not vanish (non-vanishing control)",
    )
    claim(
        "C14",
        s2["none"]["coefficients"] != s1["none"]["coefficients"],
        "S2's fit differs from S1's (the perturbation is not fitted away)",
    )
    # Seider: W3's registered values reproduced
    for c in COOLPROP:
        f6 = cases[f"seider-{c}"]["fits"]["decimal6"]
        claim(
            "C15",
            list(f6["coefficients"].values()) == [float(v) for v in W3_B[c]],
            f"{c}: the 6-decimal fit of the binary64 table equals W3's registered b_k",
        )
        claim(
            "C16",
            sig(f6["residuals"]["max_rel"], 3) == sig(W3_MAXREL[c], 3),
            f"{c}: max rel residual {f6['residuals']['max_rel']} prints as W3's {W3_MAXREL[c]}",
        )
    # every registered coefficient is non-zero and of both signs somewhere (no accidental zero)
    allb = [
        v
        for case in cases.values()
        for fit in case["fits"].values()
        for v in fit["coefficients"].values()
    ]
    claim(
        "C17",
        all(v != 0 for v in allb) and any(v < 0 for v in allb) and any(v > 0 for v in allb),
        "no registered b_k is zero; both signs occur",
    )
    # the registered tables are pairwise distinct and their SHAs too
    shas = [case["table_sha256"] for case in cases.values()]
    claim("C18", len(set(shas)) == len(shas), "the registered tables have distinct SHAs")

    sens = sensitivities(tables, {})

    refusals = {
        "R1": {
            "what": "8 points, 4 distinct temperatures (300, 400, 500, 600 K, each twice)",
            "points": [
                [float(tk), float(truth_cp(tk, S1_TRUTH) * (1 + mp.mpf("1e-3") * s))]
                for tk in (300, 400, 500, 600)
                for s in (1, -1)
            ],
            "code": "fit_data_insufficient",
            "params": {"distinct": "4", "required": "5"},
        },
        "R2": {
            "what": "form ln_psat_abcd_theta with the S1 table",
            "code": "fit_form_unsupported",
            "params": {"form": "ln_psat_abcd_theta"},
        },
        "R3": {
            "what": "S1's table with the c_p of its third submitted point set to 0",
            "code": "fit_table_invalid",
            "params": {"pointer": "/points/2/1"},
        },
        "R4": {
            "what": "S1's table with result unit J/(kg K)",
            "code": "fit_table_invalid",
            "params": {"pointer": "/result/unit"},
        },
        "R5": {
            "what": "S1's table with the first submitted T set to 0",
            "code": "fit_table_invalid",
            "params": {"pointer": "/points/0/0"},
        },
        "R6": {
            "what": "10001 points (T = 200 + 0.08 i K, c_p from the S1 truth)",
            "code": "fit_table_invalid",
            "params": {"pointer": "/points"},
        },
    }
    claim(
        "C19",
        len({float(p[0]) for p in refusals["R1"]["points"]}) == 4 < P,
        "R1 has 4 < 5 distinct temperatures",
    )

    ref = {
        "schema": "openflowsheet-x11-reference-v1",
        "source": "docs/derivations/X11-registration.md",
        "generator": "docs/derivations/scripts/x11_reference.py",
        "versions": {"mpmath": mp.__version__, "coolprop": "8.0.0"},
        "R": R_TEXT,
        "table_format": TABLE_FORMAT,
        "fit_format": FIT_FORMAT,
        "n_max": N_MAX,
        "s1_truth": S1_TRUTH,
        "cases": cases,
        "seider": sei_info,
        "sensitivities": sens,
        "refusals": refusals,
    }
    ref["claims"] = (
        f"{len(set(CLAIMS))} distinct claims asserted "
        f"({', '.join(sorted(set(CLAIMS), key=lambda x: int(x[1:])))})"
    )
    return ref, files


def dump(d: dict[str, Any]) -> str:
    return json.dumps(d, indent=1, sort_keys=True, ensure_ascii=True) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    ref, files = build()
    if args.check:
        ok = OUT.is_file() and OUT.read_text() == dump(ref)
        on_disk = sorted(p.name for p in TABLES.glob("*.json")) if TABLES.is_dir() else []
        ok = (
            ok
            and on_disk == sorted(files)
            and all((TABLES / n).read_bytes() == b for n, b in files.items())
        )
        print(f"x11_reference --check: {'PASS' if ok else 'FAIL'} ({ref['claims']})")
        sys.exit(0 if ok else 1)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    OUT.write_text(dump(ref))
    for n, b in files.items():
        (TABLES / n).write_bytes(b)
    print(f"wrote {OUT.relative_to(ROOT)} and {len(files)} tables ({ref['claims']})")
