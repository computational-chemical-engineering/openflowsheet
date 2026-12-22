"""X13 reference values (docs/derivations/X13-spec.md sections 6 and 7): `x13_reference.json`.

`python docs/derivations/scripts/x13_reference.py` writes the file, `--check` recomputes it and
compares byte for byte. Every expectation is a closed form, or a root solved at 50 digits whose
optimality conditions are asserted here at 1e-40; `claim` refuses to emit when a statement the
document makes about its own numbers stops being true. No import of `openflowsheet`.
"""

from __future__ import annotations

import json
import sys
from fractions import Fraction
from pathlib import Path

import mpmath as mp

sys.path.insert(0, str(Path(__file__).resolve().parent))
import x13_kernel as k  # noqa: E402
from x13_kernel import FL, MP, Face, affinities, equilibrium, tm_min, total  # noqa: E402

OUT = Path(__file__).with_suffix(".json")
CLAIMS: list[str] = []
SG = ("CH4", "H2O", "CO", "CO2", "H2")
WGS = ("CO", "H2O", "CO2", "H2")
AMM = ("N2", "H2", "NH3", "Ar")
WIDE = (*SG, "O2", "N2", "NH3", "Ar")
NU = (-1, -1, 1, 1)  # CO + H2O = CO2 + H2
ATM = 101325.0


def claim(name, ok, detail=""):
    if not ok:
        raise SystemExit(f"claim {name} is false {detail}")
    CLAIMS.append(name)


def s(x, digits=40):
    return mp.nstr(mp.mpf(x), digits, min_fixed=0, max_fixed=0) if x else "0"


def sup(a, b):
    return max(abs(x - y) for x, y in zip(a, b, strict=False))


# -- records and published constants ----------------------------------------------------------------  # noqa: E501

#: NIST-JANAF Thermochemical Tables, 4th ed. (Chase 1998), janaf.nist.gov tables C-093, C-095, H-064,  # noqa: E501
#: C-067, H-083 (read 2026-12-22): log10 K_f at 600, 700, 800, 900, 1000 K, and S(298.15 K).
JANAF = {
    "CO": ((14.320, 12.948, 11.916, 11.109, 10.461), 197.653),
    "CO2": ((34.404, 29.505, 25.829, 22.969, 20.679), 213.795),
    "H2O": ((18.631, 15.582, 13.287, 11.496, 10.060), 188.834),
    "CH4": ((1.993, 0.943, 0.138, -0.500, -1.018), 186.251),
    "NH3": ((-1.382, -2.029, -2.524, -2.916, -3.234), 192.774),
}
REACTIONS = {
    "water_gas_shift": {"CO": -1, "H2O": -1, "CO2": 1, "H2": 1},
    "methane_reforming": {"CH4": -1, "H2O": -1, "CO": 1, "H2": 3},
    "ammonia": {"N2": -1, "H2": -3, "NH3": 2},
}
#: F. Haber, Z. Elektrochem. 20 (1914) 600, percent NH3 in equilibrium with N2 + 3 H2, as reprinted in  # noqa: E501
#: Ministry of Munitions, Physical and Chemical Data of Nitrogen Fixation (London 1918), p. 18.
HABER = {
    673.15: {1: 0.44, 30: 10.7, 100: 25.1, 200: 36.3},
    773.15: {1: 0.129, 30: 3.62, 100: 10.4, 200: 17.6},
}


def published():
    out = {"log10_K": {}, "haber_percent_nh3": {}, "entropy_vs_janaf": {}}
    worst = 0
    for name, nu in REACTIONS.items():
        f = Face(tuple(nu), ideal=True)
        rows = {}
        for i, t in enumerate((600, 700, 800, 900, 1000)):
            ours = -sum(v * g for v, g in zip(nu.values(), f.g0(mp.mpf(t)), strict=False)) / mp.log(
                10
            )  # noqa: E501
            theirs = sum(v * JANAF[c][0][i] for c, v in nu.items() if c in JANAF)
            worst = max(worst, abs(ours - theirs))
            rows[str(t)] = {"registered": s(ours), "janaf": f"{theirs:.3f}"}
        out["log10_K"][name] = rows
    claim(
        "log10 K of the three reactions within 0.03 of NIST-JANAF at 600 to 1000 K",
        worst < 0.03,
        str(worst),
    )
    out["log10_K"]["worst_difference"] = s(worst, 3)
    for c, (_, sj) in JANAF.items():
        out["entropy_vs_janaf"][c] = s(k.RECORDS[c]["s"] - sj, 3)
    claim(
        "s0 within 0.13 J/(mol K) of NIST-JANAF",
        all(abs(k.RECORDS[c]["s"] - v[1]) < 0.13 for c, v in JANAF.items()),
    )
    for t, row in HABER.items():
        for p, y in row.items():
            n = total(equilibrium(Face(AMM[:3]), [1.0, 3.0, 0.0], mp.mpf(t), mp.mpf(p * ATM)))
            ours = 100 * n[2] / sum(n)
            out["haber_percent_nh3"][f"{t} K, {p} atm"] = {
                "registered": s(ours),
                "haber_1914": str(y),
            }
            claim(
                f"ammonia at {t} K, {p} atm within {5 if p <= 100 else 10} % of Haber (1914)",
                abs(ours / y - 1) < (0.05 if p <= 100 else 0.10),
                str(ours),
            )
    return out


# -- structure (exact) ------------------------------------------------------------------------------  # noqa: E501


def structure():
    out = {}
    cases = {
        "absent_element": (WIDE, "CH4 H2O", "CH4 H2O CO CO2 H2 O2"),
        "all_elements": (WIDE, "CH4 H2O N2 Ar", " ".join(WIDE)),
        "forced_zero": (("CO", "CO2", "O2"), "CO", "CO"),
        "forced_zero_released": (("CO", "CO2", "O2"), "CO CO2", "CO CO2 O2"),
        "inert_only": (AMM, "Ar", "Ar"),
        "no_reaction_possible": (AMM, "N2 Ar", "N2 Ar"),
        "product_only": (AMM, "NH3", "N2 H2 NH3"),
    }
    for name, (species, feed, want) in cases.items():
        rows = k.element_matrix(species)[1]
        r = k.null_space(rows, len(species))
        got = [
            species[i]
            for i in k.reachable(r, [species.index(c) for c in feed.split()], len(species))
        ]
        claim(f"S+ of {name}", got == want.split(), str(got))
        out[name] = {
            "species": list(species),
            "feed_support": feed.split(),
            "reachable": got,
            "independent_reactions_of_the_species_list": len(r),
        }
    # `forced_zero` cannot be found from element amounts: every element is present
    claim(
        "forced_zero has no absent element",
        all(any(r) for r in k.element_matrix(("CO", "CO2", "O2"))[1]),
    )
    return out


# -- equilibrium cases --------------------------------------------------------------------------------  # noqa: E501


def kkt(face, eq, feed, t, p, roots=("min",), conserved=None):
    """Asserts the optimality conditions at 50 digits: conserved amounts, and the affinity of every
    independent reaction over S+ in every phase, and between phases."""
    rows = conserved or k.element_matrix(face.species)[1]
    n = total(eq)
    for r in rows:
        a, b = (
            sum(c * x for c, x in zip(r, n, strict=False)),
            sum(Fraction(c) * Fraction(x) for c, x in zip(r, feed, strict=False)),
        )
        assert abs(a - MP.num(b)) <= mp.mpf(10) ** -40 * (1 + abs(MP.num(b)))
    act = [[1 if i == j else 0 for i in range(len(n))] for j in range(len(n)) if j not in eq.active]
    reactions = k.null_space([list(r) for r in rows] + act, len(n))
    for q, root in zip(eq.phases, roots, strict=False):
        assert all(abs(a) < mp.mpf(10) ** -38 for a in affinities(face, q, t, p, reactions, root))
    return reactions


def floor(species, feed, t, p, ideal, want, **kw):
    """The largest relative error of the same algorithm in binary64, over every amount."""
    f = Face(species, ideal, FL)
    got = total(equilibrium(f, feed, float(t), float(p), **kw))
    return max(abs(mp.mpf(a) / b - 1) for a, b in zip(got, want, strict=False) if b)


CASES = {
    # id: species, feed mol/s, T K, P Pa, ideal, why
    "EQ1": (WGS, [1.0, 1.0, 0.0, 0.0], 700.0, 1e5, True, "closed form: x/(1 - x) = sqrt(K)"),
    "EQ2": (
        SG,
        [1.0, 3.0, 0.0, 0.0, 0.0],
        1000.0,
        25e5,
        True,
        "two reactions, three absent products, mole change",
    ),
    "EQ3": (
        SG,
        [1.0, 3.0, 0.0, 0.0, 0.0],
        1000.0,
        25e5,
        False,
        "EQ2 on cubic.pr-v1: ln phi enters",
    ),
    "EQ4": (AMM, [1.0, 3.0, 0.0, 0.1], 700.0, 150 * ATM, False, "strong non-ideality; an inert"),
    "EQ5": (
        WIDE,
        [1.0, 3.0, 0.0, 0.0, 0.0, 0.0, 1e-20, 0.0, 0.0],
        800.0,
        1e5,
        True,
        "a trace element (N), a trace product (O2), an absent element (Ar)",
    ),
    "EQ6": (
        ("CO", "CO2", "O2"),
        [1.0, 1e-20, 0.0],
        1000.0,
        1e5,
        True,
        "the oxygen excess is a trace: lost when element amounts are summed in binary64",
    ),
    "EQ7": (
        ("CO", "CO2", "O2"),
        [1.0, 0.0, 0.0],
        1000.0,
        1e5,
        True,
        "forced zeros with no absent element: the outlet is the feed",
    ),
}


def equilibria():
    out, bound = {}, 0
    for name, (species, feed, t, p, ideal, why) in CASES.items():
        f = Face(species, ideal)
        t_, p_ = mp.mpf(t), mp.mpf(p)
        eq = equilibrium(f, feed, t_, p_)
        n = total(eq)
        kkt(f, eq, feed, t_, p_)
        if not ideal:
            b = tm_min(Face(species, False, FL), [float(x) for x in n], t, p)
            claim(f"{name} is stable against the F5 starts", b is None or b[0] > 0, str(b))
        e = floor(species, feed, t, p, ideal, n)
        bound = max(bound, e)
        claim(f"{name}: binary64 reproduces every amount within 1e-11 relative", e < 1e-11, str(e))
        out[name] = {
            "why": why,
            "species": list(species),
            "feed": feed,
            "T": t,
            "P": p,
            "face": "ideal" if ideal else "cubic.pr-v1 (k_ij = 0)",
            "n": [s(x) for x in n],
            "ln_n": [s(mp.log(x)) if x else None for x in n],
            "enthalpy_flow_W": s(f.enthalpy(t_, p_, n)),
            "v_m3_per_mol": s(f.phase(t_, p_, n)[2]),
            "steps": eq.counts,
        }
        print(name, "double floor", mp.nstr(e, 3), eq.counts, file=sys.stderr)
    # closed forms
    f = Face(WGS, True)
    kq = mp.exp(-sum(v * g for v, g in zip(NU, f.g0(mp.mpf(700)), strict=False)))
    x = mp.sqrt(kq) / (1 + mp.sqrt(kq))
    claim("EQ1 is x = sqrt(K)/(1 + sqrt(K))", abs(mp.mpf(out["EQ1"]["n"][2]) - x) < 1e-38)
    n = [mp.mpf(v) for v in out["EQ5"]["n"]]
    claim(
        "EQ5: nitrogen conserved to its own magnitude",
        abs((2 * n[6] + n[7]) / (2 * mp.mpf(1e-20)) - 1) < 1e-38,
    )
    claim(
        "EQ5: O2 is between 1e-30 and 1e-20 mol/s and Ar is exactly 0",
        1e-30 < n[5] < 1e-20 and n[8] == 0,
    )
    f = Face(("CO", "CO2", "O2"), True)
    kq = mp.exp(
        -sum(v * g for v, g in zip((2, -2, 1), f.g0(mp.mpf(1000)), strict=False))
    )  # 2 CO2 = 2 CO + O2  # noqa: E501
    y = mp.mpf(out["EQ6"]["n"][2])
    claim(
        "EQ6: n_O2 = K n_CO2^2 n_tot / n_CO^2 to leading order",
        abs(y / (kq * mp.mpf(1e-20) ** 2) - 1) < 1e-15,
    )
    claim("EQ7: the outlet is the feed", [mp.mpf(v) for v in out["EQ7"]["n"]] == [1, 0, 0])
    # controls
    g = Face(("CO", "CO2", "O2"), True, FL)
    try:
        bad = total(equilibrium(g, CASES["EQ6"][1], 1000.0, 1e5, plain=True))
        lost = abs(bad[1] / 1e-20 - 1) > 0.1
    except (ArithmeticError, ZeroDivisionError, ValueError, OverflowError):
        lost = True
    claim("EQ6: element amounts summed in binary64 lose the trace or fail", lost)
    a, b = ([mp.mpf(v) for v in out[c]["n"]] for c in ("EQ2", "EQ3"))
    claim(
        "EQ2 and EQ3 differ by more than 1e-4 mol/s in every amount",
        min(abs(u - v) for u, v in zip(a, b, strict=False)) > 1e-4,
    )
    # mutation controls on EQ3: each defect moves an amount by more than 1e-3 mol/s
    f, feed, t, p = Face(SG), CASES["EQ3"][1], mp.mpf(1000), mp.mpf(25e5)
    ref = [mp.mpf(v) for v in out["EQ3"]["n"]]
    moved = {}
    for label, change in {
        "s0 datum of every component set to 0": lambda r: r.update(s=0.0),
        "h0 datum of every component set to 0": lambda r: r.update(h=0.0),
        "P0 = 101325 Pa": None,
    }.items():
        m = Face(SG)
        m.rec = [dict(r) for r in m.rec]
        if change:
            for r in m.rec:
                change(r)
            q = equilibrium(m, feed, t, p)
        else:
            q = equilibrium(m, feed, t, p * mp.mpf(1e5) / 101325)  # ln(P/P0) alone (phi moves too)
        moved[label] = s(sup(total(q), ref), 6)
    m = total(equilibrium(Face(SG, True), feed, t, p))
    moved["ln phi dropped"] = s(sup(m, ref), 6)
    claim(
        "EQ3: every mutation moves an amount by more than 1e-3 mol/s",
        all(mp.mpf(v) > 1e-3 for v in moved.values()),
        str(moved),
    )
    out["EQ3"]["mutations_max_change_mol_per_s"] = moved
    duty = f.enthalpy(t, p, ref) - f.enthalpy(t, p, [MP.num(a) for a in feed])
    claim("EQ3: the isothermal duty is positive and above 1e5 W", duty > 1e5, str(duty))
    out["EQ3"]["duty_W_from_the_feed_at_the_same_T_and_P"] = s(duty)
    # restricted equilibrium: only the shift reacts, CH4 is conserved
    nu5 = [0, -1, -1, 1, 1]
    keep = k.null_space([nu5], 5)
    f = Face(SG)
    feed8 = [0.5, 2.0, 1.0, 0.1, 0.3]
    q = equilibrium(f, feed8, mp.mpf(700), mp.mpf(25e5), conserved=keep)
    n = total(q)
    kkt(f, q, feed8, mp.mpf(700), mp.mpf(25e5), conserved=keep)
    claim("EQ8: CH4 is conserved exactly", abs(n[0] - 0.5) < 1e-40)
    free = total(equilibrium(f, feed8, mp.mpf(700), mp.mpf(25e5)))
    claim(
        "EQ8: the unrestricted equilibrium differs by more than 0.1 mol/s of CH4",
        abs(free[0] - n[0]) > 0.1,
        str(free[0]),
    )
    out["EQ8"] = {
        "why": "equilibrium of a declared reaction set (the shift only) beside a species that could react",  # noqa: E501
        "species": list(SG),
        "feed": feed8,
        "T": 700.0,
        "P": 25e5,
        "face": "cubic.pr-v1 (k_ij = 0)",
        "reactions": [nu5],
        "n": [s(v) for v in n],
        "extent": s(n[3] - mp.mpf(0.1)),
        "n_unrestricted": [s(v) for v in free],
    }
    claim("binary64 floor of the one-phase cases below 1e-11 relative", bound < 1e-11)
    return out


def adiabatic():
    out = {}
    for name, (species, feed, t_in, p, ideal, why) in {
        "AD1": (WGS, [1.0, 3.0, 0.0, 0.0], 600.0, 1e5, False, "exothermic"),
        "AD2": (SG, [1.0, 3.0, 0.0, 0.0, 0.2], 1000.0, 25e5, False, "endothermic, two reactions"),
    }.items():
        f = Face(species, ideal)
        h = f.enthalpy(mp.mpf(t_in), mp.mpf(p), [mp.mpf(a) for a in feed])

        def gap(t):
            return f.enthalpy(t, mp.mpf(p), total(equilibrium(f, feed, t, mp.mpf(p)))) - h  # noqa: B023

        t = mp.findroot(
            gap, (mp.mpf(800), mp.mpf(810)), tol=mp.mpf(10) ** -60, verify=False, maxsteps=40
        )
        eq = equilibrium(f, feed, t, mp.mpf(p))
        kkt(f, eq, feed, t, mp.mpf(p))
        n = total(eq)
        claim(f"{name}: energy closes at 1e-30 W", abs(f.enthalpy(t, mp.mpf(p), n) - h) < 1e-30)
        claim(
            f"{name}: T_out differs from T_in by more than 50 K and is inside [200, 1000] K",
            abs(t - t_in) > 50 and 200 < t < 1000,
            str(t),
        )
        frozen = f.solve_t(mp.mpf(p), [mp.mpf(a) for a in feed], h, mp.mpf(t_in))
        claim(f"{name}: without reaction T_out = T_in", abs(frozen - t_in) < 1e-30)
        out[name] = {
            "why": why,
            "species": list(species),
            "feed": feed,
            "T_in": t_in,
            "P": p,
            "face": "cubic.pr-v1 (k_ij = 0)",
            "T": s(t),
            "n": [s(x) for x in n],
            "enthalpy_flow_W": s(h),
        }
    return out


def split(face, feed, t, p, fraction="0.2"):
    """The two-phase equilibrium from the ideal-solution composition and its least-tm trial."""
    num = face.n
    e0 = equilibrium(Face(face.species, True, num), feed, t, p)
    n = total(e0)
    b = tm_min(face, n, t, p)
    if b is None or b[0] > -1e-9:
        return None
    w, tot = b[1], sum(n)
    dense = face.phase(t, p, w)[2] < face.phase(t, p, n)[2]
    st = [
        [num.log(n[i]) for i in e0.active],
        [num.log(num.num(fraction) * tot * w[i]) for i in e0.active],
    ]
    eq = equilibrium(
        face, feed, t, p, phases=("high", "low") if dense else ("low", "high"), start=st
    )
    if not dense:
        eq.phases.reverse()
    return eq


def two_phase():
    out = {}
    for name, (species, feed, t, p, why) in {
        "VL1": (
            WGS,
            [1.0, 3.0, 0.0, 0.0],
            440.0,
            25e5,
            "condensing steam moves the shift equilibrium",
        ),
        "VL2": (AMM, [1.0, 4.0, 0.0, 0.5], 340.0, 1e7, "ammonia condenses; nitrogen is a trace"),
        "VL3": (
            AMM,
            [1.0, 4.0, 0.0, 0.5],
            300.0,
            1e7,
            "the one-phase Newton fails: the one-phase state is intrinsically unstable",
        ),
    }.items():
        f, t_, p_ = Face(species), mp.mpf(t), mp.mpf(p)
        eq = split(f, feed, t_, p_)
        kkt(f, eq, feed, t_, p_, ("high", "low"))
        mus = []
        for q, root in zip(eq.phases, ("high", "low"), strict=False):
            fi, tot = f.phase(t_, p_, q, root)[0], sum(q)
            mus.append([mp.log(a / tot) + b for a, b in zip(q, fi, strict=False)])
        claim(f"{name}: equal fugacities at 1e-38", sup(*mus) < mp.mpf(10) ** -38)
        g = Face(species, False, FL)
        for q, root in zip(eq.phases, ("high", "low"), strict=False):
            b = tm_min(g, [float(x) for x in q], t, p, root)
            claim(
                f"{name}: no witness from the {root} phase",
                b is None or b[0] > -1e-9,
                str(b and b[0]),
            )
        worst, steps = 0, []
        for frac in ("0.05", "0.2", "0.5"):
            e = split(g, feed, t, p, frac)
            steps.append(e.counts["newton"])
            worst = max(
                worst,
                *(
                    abs(mp.mpf(a) / b - 1)
                    for u, v in zip(e.phases, eq.phases, strict=False)
                    for a, b in zip(u, v, strict=False)
                ),
            )
        claim(
            f"{name}: binary64 from splits 0.05, 0.2, 0.5 within 1e-10 relative",
            worst < 1e-10,
            str(worst),
        )
        print(name, "double floor", mp.nstr(worst, 3), steps, file=sys.stderr)
        n = total(eq)
        h = sum(f.enthalpy(t_, p_, q, r) for q, r in zip(eq.phases, ("high", "low"), strict=False))
        out[name] = {
            "why": why,
            "species": list(species),
            "feed": feed,
            "T": t,
            "P": p,
            "face": "cubic.pr-v1 (k_ij = 0)",
            "vapour_like": [s(x) for x in eq.phases[0]],
            "liquid_like": [s(x) for x in eq.phases[1]],
            "n": [s(x) for x in n],
            "enthalpy_flow_W": s(h),
        }
    f = Face(WGS)
    one = total(equilibrium(f, [1.0, 3.0, 0.0, 0.0], mp.mpf(440), mp.mpf(25e5), phases=("high",)))
    two = [mp.mpf(x) for x in out["VL1"]["n"]]
    claim(
        "VL1: the one-phase (metastable) CO amount differs by more than 5 %",
        abs(one[0] / two[0] - 1) > 0.05,
        str(one[0] / two[0]),
    )
    claim(
        "VL1: the one-phase state has a witness",
        tm_min(Face(WGS, False, FL), [float(x) for x in one], 440.0, 25e5, "high")[0] < -0.1,
    )
    out["VL1"]["n_metastable_one_phase"] = [s(x) for x in one]

    # the appearance temperature of the liquid at VL1's feed and pressure
    def tm_at(t):
        n = total(equilibrium(f, [1.0, 3.0, 0.0, 0.0], t, mp.mpf(25e5), phases=("high",)))
        return tm_min(f, n, t, mp.mpf(25e5), "high")[0]

    with mp.workdps(30):
        t = mp.findroot(tm_at, (mp.mpf(459), mp.mpf(460)), tol=1e-40, verify=False, maxsteps=12)
        gap = abs(tm_at(t))
    claim("VL1: the appearance temperature solves tm* = 0 at 1e-12", gap < 1e-12, str(gap))
    claim("VL1: one phase 0.5 K above, two 0.5 K below", tm_at(t + 0.5) > 0 > tm_at(t - 0.5))
    out["VL1"]["liquid_appears_at_K"] = s(t, 12)
    return out


# -- kinetics ------------------------------------------------------------------------------------------  # noqa: E501


def rate_factor(k_ref, ea, t_ref, t):
    return MP.num(k_ref) * mp.exp(-MP.num(ea) / MP.num(k.R) * (1 / t - 1 / MP.num(t_ref)))


def amounts(feed, x):
    return [MP.num(a) + v * x for a, v in zip(feed, NU, strict=False)]


def shift_rate(face, feed, x, t, p, law):
    """r = k (a_CO a_H2O - a_CO2 a_H2 / K), a = f/P0, K = exp(-sum nu g0/RT): mol/(m3 s)."""
    n = amounts(feed, x)
    f, tot = face.phase(t, p, n)[0], sum(n)
    a = [u / tot * mp.exp(q) * p / MP.num(k.P0) for u, q in zip(n, f, strict=False)]
    kq = mp.exp(-sum(v * g for v, g in zip(NU, face.g0(t), strict=False)))
    return rate_factor(*law, t) * (a[0] * a[1] - a[2] * a[3] / kq)


def stirred():
    out = {}
    # KC1: irreversible, first order in the partial pressure of CO: independent of the method
    feed, p, law, v = [1.0, 1.0, 0.0, 0.0], 2e5, (2.0, 8e4, 700.0), 1.5
    da = rate_factor(*law, mp.mpf(700)) * MP.num(v) * MP.num(p) / MP.num(k.P0) / 2
    out["KC1"] = {
        "why": "closed form xi = Da/(1 + Da), on every method",
        "feed": feed,
        "T": 700.0,
        "P": p,
        "law": law,
        "V_m3": v,
        "Da": s(da),
        "extent": s(da / (1 + da)),
    }
    # KC4: a mole change: N2 + 3 H2 -> 2 NH3, r = k a_N2, D = k V P/P0 = 6
    d = 2 * da
    x = ((4 + d) - mp.sqrt((4 + d) ** 2 - 8 * d)) / 4
    claim("KC4: xi = D x_N2 at n_tot = 4 - 2 xi", abs(x - d * (1 - x) / (4 - 2 * x)) < 1e-45)
    claim(
        "KC4: D = 6 and xi = (10 - sqrt(52))/4", d == 6 and abs(x - (10 - mp.sqrt(52)) / 4) < 1e-45
    )
    out["KC4"] = {
        "why": "closed form with a mole change, on a method without entropy",
        "species": ["N2", "H2", "NH3"],
        "feed": [1.0, 3.0, 0.0],
        "T": 700.0,
        "P": p,
        "law": law,
        "V_m3": v,
        "extent": s(x),
    }
    # KC2: reversible, isothermal
    feed, p, law = [1.0, 2.0, 0.1, 0.0], 25e5, (0.05, 6e4, 700.0)
    f, t = Face(WGS), mp.mpf(700)
    eq = total(equilibrium(f, feed, t, mp.mpf(p)))
    xe = eq[2] - MP.num(feed[2])
    claim(
        "KC2: the rate vanishes at the equilibrium of the same method",
        abs(shift_rate(f, feed, xe, t, mp.mpf(p), law)) < 1e-35,
    )
    rows = {}
    for v in (0.1, 10.0, 1e6):
        x = mp.findroot(
            lambda x: x - v * shift_rate(f, feed, x, t, mp.mpf(p), law),  # noqa: B023
            (  # noqa: B023
                xe * mp.mpf("0.9"),
                xe * mp.mpf("0.99"),
            ),
            tol=mp.mpf(10) ** -80,
            verify=False,
            maxsteps=60,
        )
        claim(
            f"KC2 at V = {v}: residual at 1e-38",
            abs(x - v * shift_rate(f, feed, x, t, mp.mpf(p), law)) < 1e-38 * v * 1e3,
        )
        rows[str(v)] = s(x)
    gap = [xe - mp.mpf(rows[str(v)]) for v in (0.1, 10.0, 1e6)]
    claim(
        "KC2: below equilibrium, approaching it as 1/V",
        gap[0] > gap[1] > gap[2] > 0 and gap[2] < 1e-5,
    )
    out["KC2"] = {
        "why": "reversible; tends to the Gibbs reactor's state",
        "feed": feed,
        "T": 700.0,
        "P": p,
        "law": law,
        "extent_by_V_m3": rows,
        "extent_equilibrium": s(xe),
    }
    # KC3: adiabatic, irreversible: three steady states
    feed, p, law, v, t_in = [1.0, 3.0, 0.0, 0.0], 1e5, (4.0, 1.2e5, 640.0), 1.0, 500.0
    h = f.enthalpy(mp.mpf(t_in), mp.mpf(p), amounts(feed, 0))

    def gap3(x):
        t = f.solve_t(mp.mpf(p), amounts(feed, x), h, 500 + 270 * x)
        return x - MP.num(v) * rate_factor(*law, t) * (1 - x) / 4 * MP.num(p) / MP.num(k.P0)

    g = Face(WGS, False, FL)
    hf = float(h)
    vals = []
    for i in range(1, 400):
        x = i / 400
        t = g.solve_t(p, [a + n * x for a, n in zip(feed, NU, strict=False)], hf, 500 + 270 * x)
        vals.append(x - v * float(rate_factor(*law, mp.mpf(t))) * (1 - x) / 4 * p / k.P0)
    signs = [i for i in range(1, len(vals)) if vals[i] * vals[i - 1] < 0]
    claim(
        "KC3: three steady states", len(signs) == 3 or (len(signs) == 2 and vals[0] > 0), str(signs)
    )
    roots = [
        mp.findroot(gap3, x0, tol=mp.mpf(10) ** -80, verify=False, maxsteps=60)
        for x0 in (
            (mp.mpf("0.0019"), mp.mpf("0.0021")),
            (mp.mpf("0.505"), mp.mpf("0.51")),
            (mp.mpf("0.968"), mp.mpf("0.972")),
        )
    ]
    for start, want in ((mp.mpf(0), 0), (mp.mpf("0.97"), 2)):
        x = start
        for _ in range(12):  # Newton on the extent, a forward difference at 50 digits
            e = mp.mpf(10) ** -25
            x -= gap3(x) * e / (gap3(x + e) - gap3(x))
        claim(
            f"KC3: Newton from xi = {start} reaches root {want + 1}", abs(x - roots[want]) < 1e-20
        )
    claim(
        "KC3: the roots are distinct and ordered",
        0 < roots[0] < 0.01 < roots[1] < 0.6 < 0.9 < roots[2] < 1,
    )
    out["KC3"] = {
        "why": "three steady states: which one is reached depends on the start",
        "feed": feed,
        "T_in": t_in,
        "P": p,
        "law": law,
        "V_m3": v,
        "extents": [s(x) for x in roots],
        "temperatures_K": [
            s(f.solve_t(mp.mpf(p), amounts(feed, x), h, 500 + 270 * x)) for x in roots
        ],
    }
    return out


W6 = mp.sqrt(6)


def radau():
    q = mp.sqrt(6)
    a = [
        [(88 - 7 * q) / 360, (296 - 169 * q) / 1800, (-2 + 3 * q) / 225],
        [(296 + 169 * q) / 1800, (88 + 7 * q) / 360, (-2 - 3 * q) / 225],
        [(16 - q) / 36, (16 + q) / 36, mp.mpf(1) / 9],
    ]
    return a, [(4 - q) / 10, (4 + q) / 10, mp.mpf(1)]


def march(rate, volume, elements):
    """The specification's discrete plug-flow reactor (Radau IIA, three stages) in the extent."""
    a, _ = radau()
    x, dv = mp.mpf(0), MP.num(volume) / elements
    for _ in range(elements):
        u = [x] * 3
        for _ in range(60):
            r = [rate(z) for z in u]
            res = [u[i] - x - dv * sum(a[i][j] * r[j] for j in range(3)) for i in range(3)]
            d = mp.mpf(10) ** (-mp.mp.dps // 2)
            dr = [(rate(z + d) - r[j]) / d for j, z in enumerate(u)]
            m = [[(1 if i == j else 0) - dv * a[i][j] * dr[j] for j in range(3)] for i in range(3)]
            du = k.linsolve(m, res, MP)
            u = [z - e for z, e in zip(u, du, strict=False)]
            if max(abs(e) for e in du) < mp.mpf(10) ** (6 - mp.mp.dps):
                break
        else:
            raise ArithmeticError("march")
        x = u[2]
    return x


def plug_flow():
    out = {}
    a, c = radau()
    claim(
        "Radau IIA(3): row sums are the nodes, the last row the weights with B(5)",
        all(abs(sum(r) - x) < 1e-45 for r, x in zip(a, c, strict=False))
        and all(
            abs(sum(b * x**q for b, x in zip(a[2], c, strict=False)) - mp.mpf(1) / (q + 1)) < 1e-45
            for q in range(5)
        ),
    )
    z = mp.mpf("0.75")
    stab = lambda y: (1 - 2 * y / 5 + y**2 / 20) / (1 + 3 * y / 5 + 3 * y**2 / 20 + y**3 / 60)  # noqa: E731
    one = march(lambda x: 1 - x, z, 1)
    claim("one element on x' = 1 - x is 1 - R(-z)", abs(1 - one - stab(z)) < 1e-40)

    # positivity of the stages on first-order decay
    def stages(y):
        m = [[(1 if i == j else 0) + y * a[i][j] for j in range(3)] for i in range(3)]
        return k.linsolve(m, [mp.mpf(1)] * 3, MP)

    lim = mp.findroot(
        lambda y: min(stages(y)[:2]), (mp.mpf(3), mp.mpf(4)), tol=1e-60, verify=False, maxsteps=80
    )
    claim(
        "every stage is positive on first-order decay below the limit k dV, one is negative above",
        all(min(stages(lim * i / 200)) > 0 for i in range(1, 200))
        and min(stages(lim * mp.mpf("1.01"))) < 0,
        str(lim),
    )
    out["stage_positivity_limit_k_dV"] = s(lim, 20)
    # PF1
    feed, p, law, v = [1.0, 1.0, 0.0, 0.0], 2e5, (2.0, 8e4, 700.0), 1.5
    da = rate_factor(*law, mp.mpf(700)) * MP.num(v) * MP.num(p) / MP.num(k.P0) / 2
    out["PF1"] = {
        "why": "KC1's law in plug flow: the discrete and the exact outlet are both closed forms, on every method",  # noqa: E501
        "feed": feed,
        "T": 700.0,
        "P": p,
        "law": law,
        "V_m3": v,
        "Da": s(da),
        "extent_exact": s(1 - mp.exp(-da)),
        "extent_discrete": {str(n): s(1 - stab(da / n) ** n) for n in (1, 2, 4, 8, 16)},
    }
    err = {n: abs(stab(da / n) ** n - mp.exp(-da)) for n in (4, 8, 16)}
    claim(
        "PF1: the error falls by 26 to 36 per doubling",
        all(26 < err[n] / err[2 * n] < 36 for n in (4, 8)),
        str(err),
    )
    # PF2: adiabatic, reversible; the reference by quadrature V(xi) = int d xi / r
    feed, p, law, v, t_in = [1.0, 3.0, 0.0, 0.0], 1e5, (10.0, 6e4, 700.0), 1.0, 600.0
    f = Face(WGS)
    with mp.workdps(34):
        h = f.enthalpy(mp.mpf(t_in), mp.mpf(p), amounts(feed, 0))
        temp = lambda x: f.solve_t(mp.mpf(p), amounts(feed, x), h, 600 + 253 * x)  # noqa: E731
        rate = lambda x: shift_rate(f, feed, x, temp(x), mp.mpf(p), law)  # noqa: E731
        vol = lambda x: mp.quad(lambda y: 1 / rate(y), mp.linspace(0, x, 9))  # noqa: E731
        x = mp.mpf("0.785")
        for _ in range(8):
            dx = (MP.num(v) - vol(x)) * rate(x)
            x += dx
            if abs(dx) < 1e-24:
                break
        claim(
            "PF2: the quadrature reference is converged at 1e-20",
            abs(vol(x) - v) < 1e-20
            and abs(mp.quad(lambda y: 1 / rate(y), mp.linspace(0, x, 14)) - v) < 1e-20,
        )
        exact, t_out = +x, temp(x)
    with mp.workdps(24):
        disc = {n: march(rate, v, n) for n in (4, 8, 16, 32, 64)}
        long = march(rate, 5.0, 40)
    e = {n: abs(d - exact) for n, d in disc.items()}
    est = {n: abs(disc[n] - disc[2 * n]) * 32 / 31 for n in (4, 8, 16, 32)}
    print(
        "PF2 errors",
        {n: mp.nstr(q, 4) for n, q in e.items()},
        "ratios",
        [mp.nstr(e[n] / e[2 * n], 4) for n in (4, 8, 16, 32)],
        file=sys.stderr,
    )
    claim(
        "PF2: order 5 is reached: 24 to 40 per doubling from 16 elements",
        all(24 < e[n] / e[2 * n] < 40 for n in (16, 32)),
        str(e),
    )
    claim(
        "PF2: the doubling estimate is within a factor 1.5 of the error at 16 and 32 elements",
        all(1 / 1.5 < est[n] / e[n] < 1.5 for n in (16, 32)),
        str(est),
    )
    ad = adiabatic_extent
    claim(
        "PF3: at V = 5 m3 the outlet is AD1's equilibrium within 1e-12",
        abs(long - ad) < 1e-12,
        str(long - ad),
    )
    out["PF2"] = {
        "why": "adiabatic and reversible: the reference is a quadrature, not the scheme",
        "feed": feed,
        "T_in": t_in,
        "P": p,
        "law": law,
        "V_m3": v,
        "face": "cubic.pr-v1 (k_ij = 0)",
        "extent_exact": s(exact, 20),
        "T_out_exact": s(t_out, 20),
        "extent_discrete": {str(n): s(d, 20) for n, d in disc.items()},
        "error": {str(n): s(q, 3) for n, q in e.items()},
    }
    out["PF3"] = {
        "why": "PF2 at V = 5 m3, 40 elements: the outlet is AD1's state",
        "extent_discrete": s(long, 18),
        "extent_equilibrium": s(ad, 18),
    }
    return out


adiabatic_extent = None


def build():
    global adiabatic_extent
    mp.mp.dps = 50
    doc = {
        "what": "X13 reference values; docs/derivations/X13-spec.md",
        "generator": "docs/derivations/scripts/x13_reference.py",
        "constants": {
            "R": k.R,
            "T0": k.T0,
            "P0": k.P0,
            "omega_a": k.OMEGA_A,
            "omega_b": k.OMEGA_B,
            "kappa": k.KAPPA,
        },
        "records": {
            c: {
                "elements": d[0],
                "molar_mass": d[1],
                "critical_temperature": d[2],
                "critical_pressure": d[3],
                "acentric_factor": d[4],
                "nasa7_low_a1_a7": d[5].split(),
                "cp_b0_b4": k.RECORDS[c]["b"],
                "formation_ig_h": k.RECORDS[c]["h"],
                "formation_ig_s": k.RECORDS[c]["s"],
            }
            for c, d in k.DATA.items()
        },
    }
    doc["published"] = published()
    doc["structure"] = structure()
    doc["equilibrium"] = equilibria()
    doc["adiabatic"] = adiabatic()
    adiabatic_extent = mp.mpf(doc["adiabatic"]["AD1"]["n"][2])
    doc["two_phase"] = two_phase()
    doc["stirred_tank"] = stirred()
    doc["plug_flow"] = plug_flow()
    doc["claims"] = CLAIMS
    return json.dumps(doc, indent=1) + "\n"


def main():
    text = build()
    if "--check" in sys.argv[1:]:
        ok = OUT.exists() and OUT.read_text() == text
        print(f"x13_reference: {'OK' if ok else 'STALE'} ({len(CLAIMS)} claims)")
        return 0 if ok else 1
    OUT.write_text(text)
    print(f"x13_reference: wrote {OUT.name} ({len(CLAIMS)} claims)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
