"""F6GAP reference values and the second trial's frozen record (F6GAP-rulings.md).

Writes `docs/derivations/scripts/f6gap_reference.json` from committed inputs only, never from the
implementation: `s05_reference.json` (IAPWS-95 at 50 digits, mpmath), `s07_reference.json` (the
CoolProp library's own values), `f6wo6_corpus.json` and `benchmarks/f6/equivalence-trial1.json`
(the frozen trial-1 record). Decimal arithmetic at 50 digits; every expectation is a string of
25 significant digits. It refuses to emit (exit 1) when a claim below fails.

    python docs/derivations/scripts/f6gap_reference.py          # write
    python docs/derivations/scripts/f6gap_reference.py --check  # byte-compare with the file
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from decimal import Decimal, getcontext
from pathlib import Path

getcontext().prec = 50
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = HERE / "f6gap_reference.json"
INPUTS = {
    "s05": HERE / "s05_reference.json",
    "s07": HERE / "s07_reference.json",
    "corpus": HERE / "f6wo6_corpus.json",
    "equivalence": ROOT / "benchmarks" / "f6" / "equivalence-trial1.json",
}
R = Decimal("8.314462618")  # J/(mol K), CODATA 2018 exact; only bounds use it
TAU_TM = Decimal("1e-8")  # verify/phase_check TAU_TM (ADR 0064 D4.1)
P_C_IAPWS = Decimal("22064000")  # IAPWS-95 critical pressure, Pa
MIN_NORMAL = sys.float_info.min  # 2.2250738585072014e-308
CLAIMS: list[tuple[str, bool]] = []


def claim(text: str, holds: bool) -> None:
    CLAIMS.append((text, bool(holds)))


def s(x: Decimal) -> str:
    return format(x.normalize() if x == x.to_integral() else x, ".25g")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def gap1(s05: dict, s07: dict) -> dict:
    sat, tsat = s05["saturation"], s05["tsat"]
    p_lo, p_hi = Decimal(sat["273.16"]["Psat"]), Decimal(sat["647"]["Psat"])
    states = []
    for key, betas, why in (
        (
            "101325",
            ("0.0", "0.25", "1.0"),
            "both edges and an interior beta at a published boiling point",
        ),
        ("1.0e6", ("0.0", "1.0"), "both edges at a second pressure (dTsat/dP 6.4x smaller)"),
    ):
        p = Decimal(tsat[key]["P"])
        states.append(
            {
                "id": f"W-{key}",
                "method": "composed.iapws95-v1",
                "component": "H2O",
                "P": float(p),
                "betas": [float(b) for b in betas],
                "why": why,
                "T": s(Decimal(tsat[key]["Tsat"])),
                "dT_dP": s(Decimal(tsat[key]["dTsat_dP"])),
                "source": f"s05_reference.json tsat/{key}",
            }
        )
    # W-450: P is the double nearest p_sigma(450 K); h' and h'' at 450 K close the enthalpy
    # and its beta column.
    s450 = sat["450"]
    p_exact = Decimal(s450["Psat"])
    p_double = float(p_exact)
    slope = 1 / Decimal(s450["dPsat_dT"])
    t_shift = abs(Decimal(p_double) - p_exact) * slope
    claim("W-450: |P_double - p_sigma(450 K)| * dTsat/dP < 1e-12 K", t_shift < Decimal("1e-12"))
    h_l, h_v = Decimal(s450["h_l"]), Decimal(s450["h_v"])
    latent = h_v - h_l
    betas = (Decimal("0.0"), Decimal("0.25"), Decimal("1.0"))
    states.append(
        {
            "id": "W-450",
            "method": "composed.iapws95-v1",
            "component": "H2O",
            "P": p_double,
            "betas": [float(b) for b in betas],
            "why": "closed-form enthalpy flow and its beta column from h' and h'' at 450 K",
            "T": "450",
            "T_shift_from_P_rounding_K": s(t_shift),
            "dT_dP": s(slope),
            "h_L": s(h_l),
            "h_V": s(h_v),
            "latent": s(latent),
            "enthalpy_flow_per_mol": {str(float(b)): s((1 - b) * h_l + b * h_v) for b in betas},
            "beta_column_per_mol": s(latent),
            "dropped_zero_slot_column": {"0.0": s(-h_l), "1.0": s(h_v)},
            "saturation_row_at_1e-5_K": s(latent / (R * Decimal(450) ** 2) * Decimal("1e-5")),
            "source": "s05_reference.json saturation/450",
        }
    )
    claim(
        "W-450: the dropped-slot column differs from the latent by > 0.3 relative at both edges",
        min(abs(-h_l - latent), abs(h_v - latent)) / latent > Decimal("0.3"),
    )
    r134a = s07["fluids"]["R134a"]
    t_r = Decimal(str(r134a["tsat"]["tsat_mid"]["Tsat"]))
    sat_mid = r134a["saturation"]["sat_mid"]
    states.append(
        {
            "id": "R-327353",
            "method": "composed.coolprop-heos-v1",
            "component": "R134a",
            "P": float(r134a["tsat"]["tsat_mid"]["P"]),
            "betas": [0.0, 1.0],
            "why": "the second delegating pure-fluid method, both edges",
            "T": s(t_r),
            "saturation_row_at_1e-5_K": s(
                Decimal(str(sat_mid["dh_vap"]))
                / (R * Decimal(str(sat_mid["T"])) ** 2)
                * Decimal("1e-5")
            ),
            "source": f"s07_reference.json fluids/R134a/tsat/tsat_mid (CoolProp {s07['coolprop_version']})",  # noqa: E501
        }
    )
    for st in states:
        if "saturation_row_at_1e-5_K" in st:
            claim(
                f"{st['id']}: a 1e-5 K claim error moves the saturation row above 10 TAU_TM",
                Decimal(st["saturation_row_at_1e-5_K"]) > 10 * TAU_TM,
            )
        p = Decimal(st["P"]) if st["method"].endswith("iapws95-v1") else None
        if p is not None:
            claim(f"{st['id']}: P inside the IAPWS-95 Tsat domain", p_lo < p < p_hi)
    trial = [
        {
            "id": "TH-C1/C",
            "method": "composed.iapws95-v1",
            "P": 1.0e4,
            "betas": [0.0],
            "why": "TH-C1's condenser outlet (trial-1 refusal)",
        },
        {
            "id": "TH-C2/C",
            "method": "composed.coolprop-heos-v1",
            "P": 1.0e6,
            "betas": [0.0],
            "why": "TH-C2's condenser outlet",
        },
        {
            "id": "TH-C2/E",
            "method": "composed.coolprop-heos-v1",
            "P": 2.0e5,
            "betas": [1.0],
            "why": "TH-C2's evaporator outlet",
        },
    ]
    for st in trial:
        if st["method"].endswith("iapws95-v1"):
            claim(f"{st['id']}: P inside the IAPWS-95 Tsat domain", p_lo < Decimal(st["P"]) < p_hi)
    outside = [500.0, 22050000.0, float(P_C_IAPWS), 2.3e7]
    for p in outside:
        claim(
            f"P {p!r} outside the IAPWS-95 Tsat domain [{p_lo:.16g}, {p_hi:.16g}]",
            not (p_lo <= Decimal(p) <= p_hi),
        )
    claim(
        "p_sigma(647 K) < P_c, so the band (p_sigma(647 K), P_c] is outside the domain",
        p_hi < P_C_IAPWS,
    )
    return {
        "states": states,
        "trial_states": trial,
        "refusals": {
            "pressure_outside_tsat_domain": {
                "method": "composed.iapws95-v1",
                "P": outside,
                "domain": [s(p_lo), s(p_hi)],
                "pattern": "no_saturation: Tsat at {P!r} Pa outside [611.6547710078928, 22038405.726924013] Pa",  # noqa: E501
            },
            "beta_outside_unit_interval": {"betas": [-0.001, 1.001, "nan", "inf"]},
            "mixture_face": {
                "methods": ["composed.wilson-ig-v2", "composed.pr-c1-v1"],
                "refusal": "construct_unavailable(state_point_spec:beta/P, design-lane)",
            },
        },
        "tau_tm": s(TAU_TM),
    }


def gap2() -> dict:
    trace = (1e-300, 1e-12)
    for t in trace:
        claim(
            f"trace {t!r} is a normal double and so is t/1.0 (no underflow to +0.0)",
            t >= MIN_NORMAL,
        )
    # the trace's own entropy contribution n_c (s_c - R ln x_c), bounded with |s_c| < 1e3 J/(mol K)
    contribution = Decimal("1e-300") * (Decimal(1000) + R * Decimal(-math.log(1e-300)))
    claim("1e-300 mol/s contributes < 1e-290 W/K to S", contribution < Decimal("1e-290"))
    return {
        "method": "composed.wilson-ig-v2",
        "components": ["CH3OH", "C2H5OH", "H2O"],
        "molar_masses": [0.03204, 0.04607, 0.018015],
        "z": [0.4, 0.0, 0.6],
        "absent": "C2H5OH",
        "states": [
            {
                "id": "Z1",
                "T0": 380.0,
                "P": 5.0e4,
                "phases": "VAPOR",
                "why": "one-phase vapour round trip (GP-M1-like)",
            },
            {
                "id": "Z2",
                "T0": 357.0,
                "P": 9.0e4,
                "phases": "VAPOR+LIQUID",
                "why": "two-phase round trip (GP-M2's outlet is two-phase)",
            },
            {
                "id": "GP-M1",
                "inlet": [370.0, 4.0e4],
                "P": 5.0e4,
                "why": "the trial case's isentropic outlet",
            },
            {
                "id": "GP-M2",
                "inlet": [375.0, 1.5e5],
                "P": 9.0e4,
                "why": "the trial case's isentropic outlet",
            },
        ],
        "trace_amounts": list(trace),
        "signed_zero": "-0.0",
        "full_support_control": [0.4, 0.2, 0.4],
    }


GAP_OF = {
    "construct_unavailable(state_point_spec:beta/P, design-lane)": "GAP-1",
    "construct_unavailable(flash:PS:zero_amount, design-lane)": "GAP-2",
    "construct_unavailable(initializer:cycle, F6-WO5)": "GAP-3",
    "initializer_failed(M): isentropic_state_two_phase(M)": "GAP-4",
    "anchor_unavailable(composed.wilson-ig-v2, CH3OH, ig, out_of_domain)": "step2-wilson-P3",
}


def trial(corpus: dict, equivalence: dict) -> dict:
    compared = [c for c in corpus["cases"] if c["status"] == "compared"]
    ids = sorted(c["revision_id"] for c in compared)
    cases = equivalence["cases"]
    claim("the frozen ids are exactly equivalence.json's compared cases", ids == sorted(cases))
    claim(
        "corpus counts 87 / 9 / 78",
        (
            len(corpus["cases"]),
            len(compared),
            sum(c["status"] != "compared" for c in corpus["cases"]),
        )
        == (87, 9, 78),
    )
    rows = []
    for c in sorted(compared, key=lambda c: c["revision_id"]):
        rid = c["revision_id"]
        one, two = cases[rid]["step1"], cases[rid]["step2"]
        gaps1 = sorted({GAP_OF[r] for r in one["refusals"]})
        gaps2 = sorted({GAP_OF[r] for r in two.get("refusals", [])} if two else set())
        claim(
            f"{rid}: every trial-1 refusal maps to a registered gap",
            all(r in GAP_OF for r in one["refusals"] + (two.get("refusals", []) if two else [])),
        )
        claim(
            f"{rid}: a step-1 case is equivalent iff it has no refusal",
            one["equivalent"] == (not gaps1),
        )
        rows.append(
            {
                "revision_id": rid,
                "case": c["case"],
                "basis": c["basis"],
                "document_sha256": c["document_sha256"],
                "step1_trial1": {
                    "equivalent": one["equivalent"],
                    "verdicts": one["verdicts"],
                    "gaps": gaps1,
                },
                "step2_in_denominator": c["step2"] == "compare",
                "step2_trial1": {"equivalent": bool(two and two.get("equivalent")), "gaps": gaps2},
            }
        )
    s1 = sum(r["step1_trial1"]["equivalent"] for r in rows)
    s2 = sum(r["step2_trial1"]["equivalent"] for r in rows if r["step2_in_denominator"])
    d2 = sum(r["step2_in_denominator"] for r in rows)
    claim(
        "trial-1 counts 4 of 9 and 1 of 4 reproduce",
        (s1, s2, d2) == (4, 1, 4)
        and equivalence["counts"]["step1_equivalent"] == 4
        and equivalence["counts"]["step2_equivalent"] == 1,
    )
    moved = {
        g: sorted(r["revision_id"] for r in rows if g in r["step1_trial1"]["gaps"])
        for g in ("GAP-1", "GAP-2", "GAP-3", "GAP-4")
    }
    claim(
        "GAP-1 holds TH-C1, TH-C2; GAP-2 GP-M1, GP-M2; GAP-3 TH-R1; GAP-4 GP-M2",
        moved
        == {
            "GAP-1": ["S11-TH-C1", "S11-TH-C2"],
            "GAP-2": ["S11-GP-M1", "S11-GP-M2"],
            "GAP-3": ["S11-TH-R1"],
            "GAP-4": ["S11-GP-M2"],
        },
    )
    return {
        "frozen_case_ids": ids,
        "cases": rows,
        "trial1_counts": {"step1": [s1, 9], "step2": [s2, d2]},
        "cases_per_gap": moved,
        "inputs_sha256": {
            k: sha256(v) for k, v in INPUTS.items() if k in ("corpus", "equivalence")
        },
    }


def build() -> bytes:
    data = {k: json.loads(v.read_text()) for k, v in INPUTS.items()}
    doc = {
        "format": "f6gap-reference-v1",
        "ruling": "docs/derivations/F6GAP-rulings.md",
        "generator": "docs/derivations/scripts/f6gap_reference.py",
        "gap1": gap1(data["s05"], data["s07"]),
        "gap2": gap2(),
        "trial": trial(data["corpus"], data["equivalence"]),
    }
    failed = [text for text, holds in CLAIMS if not holds]
    if failed:
        sys.exit("refusing to emit; failed claims:\n  " + "\n  ".join(failed))
    doc["claims"] = [text for text, _ in CLAIMS]
    return (json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode()


def main() -> int:
    out = build()
    if "--check" in sys.argv[1:]:
        if not OUT.exists() or OUT.read_bytes() != out:
            print(f"FAIL f6gap_reference --check: {OUT.name} differs from a fresh build")
            return 1
        print(f"PASS f6gap_reference --check ({len(CLAIMS)} claims)")
        return 0
    OUT.write_bytes(out)
    print(f"PASS f6gap_reference written ({len(CLAIMS)} claims)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
