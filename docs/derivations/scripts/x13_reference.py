"""X13 reference values (docs/derivations/X13-spec.md sections 6 and 7): `x13_reference.json`.

`python docs/derivations/scripts/x13_reference.py` writes the file, `--check` recomputes it and
compares byte for byte. Every expectation is a closed form, or a root solved at 50 digits whose
optimality conditions are asserted here at 1e-40; `claim` refuses to emit when a statement the
document makes about its own numbers stops being true. No import of `openflowsheet`.
"""

from __future__ import annotations

import json
import math
import random
import sys
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import mpmath as mp

sys.path.insert(0, str(Path(__file__).resolve().parent))
import x13_cases  # noqa: E402
import x13_kernel as k  # noqa: E402
from x13_kernel import (  # noqa: E402
    FL,
    MP,
    Balance,
    Face,
    affinities,
    equilibrium,
    reference,
    tm_min,
    total,
)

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
            n = total(reference(Face(AMM[:3]), [1.0, 3.0, 0.0], mp.mpf(t), mp.mpf(p * ATM)))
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
    # Stiemke: some w > 0 has w.nu = 0 for all nu in span R iff no nu >= 0 other than 0 is in span R
    for name, r, want in (
        ("water-gas shift", [[-1, -1, 1, 1]], True),
        ("a set with nu = (1, 1, 1)", [[1, 1, 1]], False),
        ("A = 2 B with A = B", [[-1, 2], [-1, 1]], False),
    ):
        r = [[Fraction(x) for x in q] for q in r]
        got = not k.reachable(r, [], len(r[0]))
        claim(f"{name}: conservative is {want}", got == want)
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


GOLDEN = 0.6180339887498949


def starts(species, inlets, conserved, ideal):
    """The registered starts, ln n over S+: the default; uniform; two fixed spreads over 40 e-folds;
    and for a real method with E > 1 both spreads as two phases, in both orders."""
    bal = Balance(Face(species, ideal, FL), inlets, conserved)
    m, top = len(bal.act), math.log(float(sum(bal.feed)))
    up = [top - 40 * ((i + 1) * GOLDEN % 1) for i in range(m)]
    down = [top - 40 * (1 - (i + 1) * GOLDEN % 1) for i in range(m)]
    out = {"cap": [k.cap_start(bal)], "uniform": [[top - math.log(m)] * m]}
    out |= {"spread": [up], "spread_reversed": [down]}
    if not ideal and len(bal.piv) > 1:
        out |= {"two_phases": [up, down], "two_phases_reversed": [down, up]}
    return out


#: Binary64 measurements: printed, not written, since they depend on the platform's libm.
MEASURED: dict[str, dict] = {}


def floor(name, species, feed, t, p, ideal, want, conserved=None, more=None, limit=20):
    """The largest relative error of any amount in binary64 over every registered start; records the
    steps, and claims that every accepted step keeps G from rising above its rounding."""
    f, worst, rows = Face(species, ideal, FL), 0, {}
    for label, st in {**starts(species, feed, conserved, ideal), **(more or {})}.items():
        e = equilibrium(f, feed, float(t), float(p), conserved, starts=st)
        err = max(abs(mp.mpf(a) / b - 1) for a, b in zip(total(e), want, strict=True) if b)
        worst = max(worst, err)
        assert all(a == 0 for a, b in zip(total(e), want, strict=True) if not b)
        stage = [x for x in e.log if x[0] in ("substitution", "newton")]
        rows[label] = {a: b for a, b in e.counts.items() if a != "stage"}
        rows[label]["steps"] = len(stage)
        rises = [b[1] - a[1] - a[2] - b[2] for a, b in pairs(e.log)]
        claim(
            f"{name}, start {label}: G never rises above its rounding", not rises or max(rises) <= 0
        )
    claim(f"{name}: binary64 from every start within 1e-12 relative", worst < 1e-12, str(worst))
    most = max(q["steps"] for q in rows.values())
    claim(f"{name}: at most {limit} steps from every start", most <= limit, str(rows))
    MEASURED[name] = {
        "worst": float(worst),
        "steps": [min(q["steps"] for q in rows.values()), most],
    }
    MEASURED[name]["starts"] = rows
    return worst


def pairs(log):
    """Consecutive entries of one descent: a change of slots, or of the stage, starts a new one."""
    out = []
    for a, b in zip(log, log[1:], strict=False):
        if a[0].startswith(("slot", "stage")) or b[0].startswith(("slot", "stage")):
            continue
        out.append((a, b))
    return out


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
        eq = reference(f, feed, t_, p_)
        n = total(eq)
        kkt(f, eq, feed, t_, p_)
        if not ideal:
            b = tm_min(Face(species, False, FL), [float(x) for x in n], t, p)
            claim(f"{name} is stable against the F5 starts", b is None or b[0] > 0, str(b))
        bound = max(bound, floor(name, species, feed, t, p, ideal, n))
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
        }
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
    claim(
        "EQ6: the element sums of the feed lose the oxygen excess in binary64",
        1.0 + 1e-20 == 1.0 and (1.0 + 2 * 1e-20) - (1.0 + 1e-20) == 0.0,
    )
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
            q = reference(m, feed, t, p)
        else:
            q = reference(m, feed, t, p * mp.mpf(1e5) / 101325)  # ln(P/P0) alone (phi moves too)
        moved[label] = s(sup(total(q), ref), 6)
    m = total(reference(Face(SG, True), feed, t, p))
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
    q = reference(f, feed8, mp.mpf(700), mp.mpf(25e5), conserved=keep)
    n = total(q)
    floor("EQ8", SG, feed8, 700.0, 25e5, False, n, keep)
    kkt(f, q, feed8, mp.mpf(700), mp.mpf(25e5), conserved=keep)
    claim("EQ8: CH4 is conserved exactly", abs(n[0] - 0.5) < 1e-40)
    free = total(reference(f, feed8, mp.mpf(700), mp.mpf(25e5)))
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
    print("one-phase floor", mp.nstr(bound, 3), file=sys.stderr)
    return out


def adiabatic():
    out = {}
    for name, (species, feed, t_in, p, ideal, why) in {
        "AD1": (WGS, [1.0, 3.0, 0.0, 0.0], 600.0, 1e5, False, "exothermic"),
        "AD2": (SG, [1.0, 3.0, 0.0, 0.0, 0.2], 1000.0, 25e5, False, "endothermic, two reactions"),
    }.items():
        f = Face(species, ideal)
        h = f.enthalpy(mp.mpf(t_in), mp.mpf(p), [mp.mpf(a) for a in feed])

        g, warm = Face(species, ideal, FL), {}
        for t0 in (250.0, 600.0, 950.0):
            tf, ph, evals, _ = k.at_enthalpy(g, feed, float(h), p, t0)
            warm[t0] = (tf, ph[0], evals)
        ln = [[mp.log(mp.mpf(x)) for x in warm[600.0][1]]]
        eq = k.reference_at_enthalpy(f, feed, h, mp.mpf(p), mp.mpf(warm[600.0][0]), ln)
        t = eq.t
        claim(
            f"{name}: binary64 from 250, 600 and 950 K within 2e-9 K",
            all(abs(w[0] - t) < 2e-9 for w in warm.values()),
        )
        eq.active = eq.balance.act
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


def ascent(out):
    """The derivation check's point where Newton's direction climbs: VL3's one-phase reaction
    equilibrium n0, 5 % of the attainable amount of its witness W split off (feasible)."""
    f, t, p = Face(AMM), mp.mpf(300), mp.mpf(1e7)
    feed = [1.0, 4.0, 0.0, 0.5]
    n0 = total(reference(f, feed, t, p, slots=1))
    w = tm_min(Face(AMM, False, FL), [float(x) for x in n0], 300.0, 1e7)[1]
    w = [MP.num(float(f"{x:.9e}")) for x in w]  # ten digits: the point is then platform-free
    part = mp.mpf("0.05") * min(a / b for a, b in zip(n0, w, strict=True))
    two = [[a - part * b for a, b in zip(n0, w, strict=True)], [part * b for b in w]]
    bal = Balance(f, feed)
    g = [f.g0(t)[i] + mp.log(p / MP.num(k.P0)) for i in bal.act]
    z = k.look(f, bal, t, p, [[mp.log(x) for x in q] for q in two], g, False)
    kers = k.kernels(f, bal, t, p, z, False, force=True)
    us = k.rand_step(bal, z, kers, MP)[2]
    up = k.slope(z, us)
    claim(
        "VL3 ascent: some K_p is not positive definite", k.kernels(f, bal, t, p, z, False) is None
    )
    claim(
        "VL3 ascent: Newton's direction has slope +14.95 (n_tot per e-fold)", abs(up - 14.95) < 0.01
    )
    for j in (10, 16):  # along the straight line, which keeps the balances exactly
        q = [
            [mp.log(a * (1 + u / 2**j)) for a, u in zip(n, v, strict=True)]
            for n, v in zip(two, us, strict=True)
        ]
        rise = k.look(f, bal, t, p, q, g, False).G - z.G
        claim(f"VL3 ascent: G rises along Newton's direction at step 2^-{j}", rise > 0, str(rise))
    new, gain = k.substitution(bal, z)
    fall = z.G - k.look(f, bal, t, p, new, g, False).G
    claim("VL3 ascent: the substitution step lowers G by more than its bound D", fall > gain > 0.01)
    # why G alone, off the balances, is no merit: EQ2, one full Newton step from a feasible point
    e, te, pe = Face(SG, True), mp.mpf(1000), mp.mpf(25e5)
    b2 = Balance(e, [1.0, 3.0, 0.0, 0.0, 0.0])
    g2 = [e.g0(te)[i] + mp.log(pe / MP.num(k.P0)) for i in b2.act]
    best = k.look(e, b2, te, pe, reference(e, [1.0, 3.0, 0.0, 0.0, 0.0], te, pe).ln, g2, True).G
    z2 = k.look(e, b2, te, pe, b2.project([k.cap_start(b2)]), g2, True)
    u2 = k.rand_step(b2, z2, k.kernels(e, b2, te, pe, z2, True), MP)[2]
    off = [[a + u for a, u in zip(z2.phases[0].ln, u2[0], strict=True)]]
    below = k.look(e, b2, te, pe, off, g2, True).G - best
    above = k.look(e, b2, te, pe, b2.project(off), g2, True).G - best
    claim("EQ2: the unprojected full step lands below the minimum of G", below < -0.01, str(below))
    claim("EQ2: the projected full step lies between", 0 < above < z2.G - best, str(above))
    out["globalization_controls"] = {
        "vl3_ascent_start": [[s(x) for x in q] for q in two],
        "vl3_newton_slope": s(up, 12),
        "vl3_substitution_D": s(gain, 12),
        "vl3_substitution_fall_of_G": s(fall, 12),
        "eq2_unprojected_G_minus_minimum": s(below, 6),
        "eq2_projected_G_minus_minimum": s(above, 6),
    }
    return [[float(mp.log(x)) for x in q] for q in two]


# -- near-stoichiometric and trace feeds -------------------------------------------------------------  # noqa: E501


def oxidation(fuel, oxide, t, a, b, inert=0, p=1e5):
    """2 X + O2 = 2 XO in an ideal gas from X = a, O2 = b: [X, O2, XO] from one monotone equation in
    ln e, e the distance to complete conversion. Independent of the solver."""
    g = Face((fuel, "O2", oxide), True).g0(mp.mpf(t))
    lnk, m = 2 * g[0] + g[1] - 2 * g[2], min(a / 2, b)

    def at(y):
        e = mp.exp(y)
        return [a - 2 * m + 2 * e, b - m + e, 2 * m - 2 * e]

    def gap(y):
        x, o, w = at(y)
        return 2 * mp.log(w / x) - mp.log(o / (x + o + w + inert) * MP.num(p) / MP.num(k.P0)) - lnk

    lo, hi = mp.mpf(-400), mp.log(m) - mp.mpf(10) ** -30
    for _ in range(230):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if gap(mid) > 0 else (lo, mid)
    return at(lo)


def scaled_condition(bal, n, piv):
    """Condition of sum_i n_i B_i B_i' after scaling with the basis amounts (section 2.2)."""
    rows, piv = k.rref(bal.all, [*piv, *(i for i in range(len(n)) if i not in piv)])
    m = mp.matrix(len(rows), len(rows))
    for e, r in enumerate(rows):
        for f, q in enumerate(rows):
            m[e, f] = sum(
                MP.num(x) * MP.num(y) * a for x, y, a in zip(r, q, n, strict=True)
            ) / mp.sqrt(n[piv[e]] * n[piv[f]])
    ev = mp.eigsy(m, eigvals_only=True)
    bound = 1 + sum(MP.num(x) ** 2 for r in rows for i, x in enumerate(r) if i not in piv)
    return max(ev) / min(ev), bound


def near_stoichiometric():
    out, h2o, big = {}, ("H2", "O2", "H2O"), mp.mpf(1)
    cases = {
        "ST1": (h2o, [[2.0, 1.0, 0.0]], 500.0, None),
        "ST2": (("CO", "O2", "CO2"), [[2.0, 1.0, 0.0]], 500.0, None),
        "ST3": (("CO", "O2", "CO2"), [[2.0, 1.0, 0.0]], 700.0, None),
        "ST4": (("CH4", "O2", "CO2", "H2O", "CO", "H2"), [[1.0, 2.0, *[0.0] * 4]], 600.0, None),
        "TR1": ((*h2o, "Ar"), [[2e-15, 1e-15, 0.0, 1.0]], 500.0, None),
        "TR2": (WIDE, [[0.0, 1.0, 0.0, 1e-18, 1.0, 0.0, 1e-20, 0.0, 0.0]], 700.0, None),
    }
    for i, x in enumerate((1e-6, 1e-12, 1e-20)):
        cases[f"ST{5 + 2 * i}"] = (h2o, [[2.0, 1.0, 0.0], [0.0, x, 0.0]], 500.0, f"O2 excess {x}")
        cases[f"ST{6 + 2 * i}"] = (h2o, [[2.0, 1.0, 0.0], [x, 0.0, 0.0]], 500.0, f"H2 excess {x}")
    for name, (species, inlets, t, note) in cases.items():
        f = Face(species, True)
        eq = reference(f, inlets, mp.mpf(t), mp.mpf(1e5))
        n, feed = total(eq), [MP.num(a) for a in eq.balance.feed]
        kkt(f, eq, eq.balance.feed, mp.mpf(t), mp.mpf(1e5))
        if len(species) < 5:
            own = oxidation(species[0], species[2], t, feed[0], feed[1], feed[3] if feed[3:] else 0)
            claim(
                f"{name}: the scalar equation gives the same amounts",
                all(abs(a / b - 1) < 1e-35 for a, b in zip(own, n, strict=False)),
            )
        floor(name, species, inlets, t, 1e5, True, n)
        # the rejected basis: pivots in the order of the feed, never re-chosen
        fixed = [i for i in sorted(range(len(n)), key=lambda i: (-feed[i], i)) if i in eq.active]
        act = [n[i] for i in eq.active]
        kept, bound = scaled_condition(
            eq.balance,
            act,
            k.rref(eq.balance.all, sorted(range(len(act)), key=lambda i: -act[i]))[1],
        )
        lost, _ = scaled_condition(
            eq.balance, act, k.rref(eq.balance.all, [eq.active.index(i) for i in fixed])[1]
        )
        big = max(big, kept)
        claim(
            f"{name}: condition with the current basis below 1 + sum B^2", kept < bound, str(kept)
        )
        out[name] = {
            "note": note or "stoichiometric"
            if name.startswith("ST")
            else "two elements at trace level",
            "species": list(species),
            "inlets": inlets,
            "T": t,
            "P": 1e5,
            "face": "ideal",
            "n": [s(x) for x in n],
            "condition_current_basis": s(kept, 3),
            "condition_feed_basis": s(lost, 3),
        }
    claim(
        "ST1: the checker's H2, 1.40022168603e-15",
        abs(mp.mpf(out["ST1"]["n"][0]) / mp.mpf("1.40022168603e-15") - 1) < 1e-11,
    )
    claim("condition with the current basis below 10 in every case", big < 10, str(big))
    claim(
        "ST1: condition with the feed's basis above 1e15",
        mp.mpf(out["ST1"]["condition_feed_basis"]) > 1e15,
    )

    # control: the feed's basis kept through the solve
    class Fixed(Balance):
        def at(self, n):
            return self.rows, self.rhs

    keep, k.Balance, failed = k.Balance, Fixed, []
    try:
        for name, (species, inlets, t, _) in cases.items():
            want = [mp.mpf(v) for v in out[name]["n"]]
            try:
                got = total(equilibrium(Face(species, True, FL), inlets, t, 1e5))
                if max(abs(mp.mpf(a) / b - 1) for a, b in zip(got, want, strict=True) if b) > 1e-10:
                    failed.append(name)
            except (ArithmeticError, ValueError):
                failed.append(name)
    finally:
        k.Balance = keep
    out["fails_with_the_feed_basis"] = failed
    claim(
        "control: ST1 to ST10 all fail with the feed's basis",
        {f"ST{i}" for i in range(1, 11)} <= set(failed),
        str(failed),
    )
    return out


def extents(doc):
    """What n = n_I + N xi can hold in binary64: each extent is the change of a species that the
    feed lacks where possible, given exactly and rounded once. The best case of an extent form."""
    out = {}
    for name, e in {**doc["equilibrium"], **doc["two_phase"], **doc["near_stoichiometric"]}.items():
        if not isinstance(e, dict) or "species" not in e or name == "EQ8":
            continue
        feed = [math.fsum(q) for q in zip(*e.get("inlets", [e.get("feed")]), strict=True)]
        want = [mp.mpf(x) for x in e["n"]]
        act = [i for i, x in enumerate(want) if x]
        rows = [[r[i] for i in act] for r in k.element_matrix(e["species"])[1]]
        m, piv = k.rref(rows, sorted(range(len(act)), key=lambda i: -feed[act[i]]))
        worst = 0
        xi = {j: float(want[act[j]] - feed[act[j]]) for j in range(len(act)) if j not in piv}
        for r, c in zip(m, piv, strict=True):
            got = feed[act[c]] + sum(-float(r[j]) * x for j, x in xi.items())
            worst = max(worst, abs(got / want[act[c]] - 1))
        for j, x in xi.items():
            worst = max(worst, abs((feed[act[j]] + x) / want[act[j]] - 1))
        out[name] = s(worst, 2)
    good = {"EQ1", "EQ2", "EQ3", "EQ4", "EQ6"}
    claim("extents hold EQ1 to EQ4 and EQ6 within 1e-14", all(mp.mpf(out[c]) < 1e-14 for c in good))
    lost = ("EQ5", "VL2", "VL3", "ST1", "ST2", "ST3", "ST4", "TR2")
    claim(
        "extents lose EQ5, VL2, VL3, ST1 to ST4 and TR2 by more than 1e-10",
        all(mp.mpf(out[c]) > 1e-10 for c in lost),
        str(out),
    )
    return out


def sweeps():
    """Convergence only, no expectation: random systems, and VL2's feed through its critical region."""  # noqa: E501
    rng, names, most, worst, solves = random.Random(13), list(k.DATA), 0, 0.0, 0
    for c in range(120):
        species = rng.sample(names, rng.randint(3, 7))
        fed = rng.randint(1, min(4, len(species)))
        feed = [10 ** -rng.choice([rng.uniform(0, 1), rng.uniform(0, 25)]) for _ in range(fed)]
        feed += [0.0] * (len(species) - fed)
        t, p, ideal, first = rng.uniform(300, 1000), 10 ** rng.uniform(5, 7.3), c % 4 == 0, None
        for st in starts(species, feed, None, ideal).values():
            e = equilibrium(Face(species, ideal, FL), feed, t, p, starts=st)
            most, solves = (
                max(most, sum(x[0] in ("substitution", "newton") for x in e.log)),
                solves + 1,
            )
            first = first or total(e)
            worst = max(
                worst, max(abs(a / b - 1) for a, b in zip(total(e), first, strict=True) if b)
            )
    claim(
        "120 random systems: every start converges to the same amounts within 1e-11",
        worst < 1e-11,
        str(worst),
    )
    phases = {1: 0, 2: 0}
    for t in range(250, 421, 10):
        for j in range(16):
            e = equilibrium(
                Face(AMM, False, FL), [1.0, 4.0, 0.0, 0.5], float(t), 1e6 * 30 ** (j / 15)
            )
            phases[len(e.phases)] += 1
            most = max(most, sum(x[0] in ("substitution", "newton") for x in e.log))
    claim(
        "VL2's feed, 250 to 420 K, 10 to 300 bar, 288 points: all converge",
        sum(phases.values()) == 288,
    )
    claim("no solve of the two sweeps takes more than 25 steps", most <= 25, str(most))
    MEASURED["sweeps"] = {
        "solves": solves,
        "worst": worst,
        "most_steps": most,
        "vl2_phases": phases,
    }


# -- (h, P): entropy, derivatives, the jump ------------------------------------------------------------  # noqa: E501


def specified_enthalpy(doc):
    out, f = {}, Face(WGS)
    feed, p, tin = [mp.mpf(x) for x in (1, 3, 0, 0)], mp.mpf(1e5), mp.mpf(600)
    h, ad = f.enthalpy(tin, p, feed), doc["adiabatic"]["AD1"]
    t0, x0 = mp.mpf(ad["T"]), mp.mpf(ad["n"][2])

    def on(x):  # (T, G, S) of the extent x at AD1's enthalpy and pressure
        n = amounts([1.0, 3.0, 0.0, 0.0], x)
        t = f.solve_t(p, n, h, t0)
        mu = [
            g + mp.log(a / 4 * p / MP.num(k.P0)) + q
            for g, a, q in zip(f.g0(t), n, f.phase(t, p, n)[0], strict=True)
        ]
        g = f.r * t * _dot(n, mu)
        return t, g, (h - g) / t

    best, near = on(x0), [on(x0 + d) for d in (mp.mpf("-0.01"), mp.mpf("0.01"))]
    last = on(mp.mpf("0.999999"))
    claim(
        "AD1: the entropy at (h, P) is largest at the registered state",
        all(q[2] < best[2] for q in near) and last[2] < best[2],
    )
    claim(
        "AD1: G at (h, P) still falls beyond it, by more than 1e4 J/s at 0.999999",
        near[1][1] < best[1] and last[1] < best[1] - 1e4,
    )
    out["AD1_entropy_W_per_K"] = s(best[2], 20)
    out["AD1_gibbs_W"] = s(best[1], 20)
    out["AD1_least_entropy_gap_at_extent_plus_minus_0.01"] = s(best[2] - max(q[2] for q in near), 6)
    out["AD1_at_extent_0.999999"] = {"T": s(last[0], 12), "G": s(last[1], 12), "S": s(last[2], 12)}

    # derivatives: (2.4) against central differences at 50 digits, S+ held
    def columns(name, face, feed, h, p, t, ln, d):
        frac = lambda n: [Fraction(int(mp.nint(x * 10**30)), 10**30) for x in n]  # noqa: E731
        base = k.reference_at_enthalpy(face, frac(feed), h, p, t, ln)
        tan, act, rows, worst = (
            k.tangent(face, base.balance, base.state, base.t, p),
            base.balance.act,
            {},
            0,
        )
        for j in [*range(len(feed)), "H", "P"]:
            e = [MP.num(i == j) for i in range(len(feed))]
            dh, dp = MP.num(j == "H"), MP.num(j == "P")
            step = d * (1 if j not in ("H", "P") else abs(h) if j == "H" else p)
            ends = [
                k.reference_at_enthalpy(
                    face,
                    frac([a + v * x for a, x in zip(feed, e, strict=True)]),
                    h + v * dh,
                    p + v * dp,
                    base.t,
                    base.ln,
                    reach=act,
                )
                for v in (step, -step)
            ]
            dn, dt = tan(e, dh, dp)
            tot = [sum(c) for c in zip(*dn, strict=True)]
            num = [
                (sum(q[i] for q in ends[0].phases) - sum(q[i] for q in ends[1].phases)) / (2 * step)
                for i in act
            ]
            size = max(abs(x) for x in num)
            worst = max(worst, max(abs(a - b) for a, b in zip(tot, num, strict=True)) / size)
            worst = max(worst, abs(dt / ((ends[0].t - ends[1].t) / (2 * step)) - 1))
            rows[str(j) if j in ("H", "P") else face.species[j]] = {
                "dn": [s(x, 20) for x in tot],
                "dT": s(dt, 20),
            }
        claim(
            f"{name}: (2.4) equals central differences within 1e-18 relative",
            worst < 1e-18,
            str(worst),
        )
        return rows, tan

    ln = [[mp.log(mp.mpf(x)) for x in ad["n"]]]
    rows, tan = columns("AD1", f, feed, h, p, t0, ln, mp.mpf(10) ** -12)
    hot = (f.enthalpy(tin, p, [*feed[:2], mp.mpf(10) ** -20, 0]) - h) * mp.mpf(10) ** 20
    dn, dt = tan([0, 0, 1, 0], hot)
    claim(
        "AD1: a product absent from the feed has d n_CO2/d n_I,CO2 = 0.95113, not 0",
        abs(dn[0][2] - mp.mpf("0.95113366")) < 1e-8 and abs(dt + mp.mpf("82.168694")) < 1e-6,
    )
    out["AD1_columns_at_fixed_enthalpy_flow"] = rows
    out["AD1_adiabatic_column_CO2"] = {
        "dn": [s(x, 20) for x in dn[0]],
        "dT": s(dt, 20),
        "note": "the added CO2 enters at 600 K",
    }
    vl = doc["two_phase"]["VL1"]
    ln = [[mp.log(mp.mpf(x)) for x in vl[q]] for q in ("vapour_like", "liquid_like")]
    hv = mp.mpf(vl["enthalpy_flow_W"])
    rows, _ = columns(
        "VL1 at its own enthalpy", f, feed, hv, mp.mpf(25e5), mp.mpf(440), ln, mp.mpf(10) ** -12
    )
    out["VL1_columns_at_fixed_enthalpy_flow"] = rows
    g = Face(WGS, False, FL)
    for start in (250.0, 600.0, 950.0):
        t, ph, _, jump = k.at_enthalpy(g, [1.0, 3.0, 0.0, 0.0], float(hv), 25e5, start)
        claim(
            f"VL1 at its own enthalpy, start {start} K: 440 K, two phases",
            abs(t - 440) < 2e-9 and len(ph) == 2 and not jump,
        )
    # pi = E + 1: one component, the enthalpy inside the jump
    f, p = Face(("NH3",)), mp.mpf(1e6)

    def gap(t):
        low, high = (f.phase(t, p, [mp.mpf(1)], q)[0][0] for q in ("low", "high"))
        return low - high

    ts = mp.findroot(
        gap, (mp.mpf(297), mp.mpf(299)), tol=mp.mpf(10) ** -80, verify=False, maxsteps=40
    )
    claim("HJ1: equal fugacities at 1e-40", abs(gap(ts)) < 1e-40)
    hl, hg = (f.enthalpy(ts, p, [mp.mpf(1)], q) for q in ("low", "high"))
    spec = float(hl + (hg - hl) / 4)
    beta = (MP.num(spec) - hl) / (hg - hl)
    for start in (250.0, 600.0, 950.0):
        t, ph, _, jump = k.at_enthalpy(Face(("NH3",), False, FL), [1.0], spec, 1e6, start)
        claim(
            f"HJ1, start {start} K: the jump is found and split by the lever rule",
            jump and abs(t - ts) < 2e-9 and abs(ph[0][0] - beta) < 1e-9,
        )
    bal, phases = Balance(f, [1.0]), []
    for a, root in ((beta, "high"), (1 - beta, "low")):
        fug, _, vol = f.phase(ts, p, [a], root)
        phases.append(
            SimpleNamespace(ln=[mp.log(a)], n=[a], tot=a, full=[a], f=fug, v=vol, root=root)
        )
    dt = k.tangent(f, bal, SimpleNamespace(phases=phases), ts, p)(
        [mp.mpf(0)], mp.mpf(0), mp.mpf(1)
    )[1]
    clap = ts * (phases[0].v - phases[1].v) / (hg - hl)
    claim(
        "HJ1: the bordered system with pi = E + 1 gives the Clapeyron slope within 1e-18",
        abs(dt / clap - 1) < 1e-18,
        str(dt / clap - 1),
    )
    out["HJ1"] = {
        "species": ["NH3"],
        "feed": [1.0],
        "P": 1e6,
        "enthalpy_flow_W": spec,
        "T": s(ts),
        "vapour": s(beta),
        "liquid": s(1 - beta),
        "dT_dP_K_per_Pa": s(clap, 20),
    }
    return out


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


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
            "the one-phase reaction equilibrium is intrinsically unstable; Newton can ascend",
        ),
    }.items():
        f, t_, p_ = Face(species), mp.mpf(t), mp.mpf(p)
        eq = reference(f, feed, t_, p_)
        kkt(f, eq, feed, t_, p_, ("min", "min"))
        mus = []
        for q, root in zip(eq.phases, ("min", "min"), strict=True):
            fi, tot = f.phase(t_, p_, q, root)[0], sum(q)
            mus.append([mp.log(a / tot) + b for a, b in zip(q, fi, strict=False)])
        claim(f"{name}: equal fugacities at 1e-38", sup(*mus) < mp.mpf(10) ** -38)
        g = Face(species, False, FL)
        for q, root in zip(eq.phases, ("min", "min"), strict=True):
            b = tm_min(g, [float(x) for x in q], t, p, root)
            claim(
                f"{name}: no witness from the {root} phase",
                b is None or b[0] > -1e-9,
                str(b and b[0]),
            )
        more = {}
        for part in (0.05, 0.2, 0.5):  # the converged amounts of the ideal stage, split
            e0 = total(equilibrium(Face(species, True, FL), feed, t, p))
            w = tm_min(g, e0, t, p)[1]
            more[f"split_{part}"] = [
                [math.log(x) for x in e0 if x],
                [math.log(part * sum(e0) * x) for x in w if x],
            ]
        if name == "VL3":
            more["ascent"] = ascent(out)
        floor(name, species, feed, t, p, False, total(eq), more=more)
        n = total(eq)
        h = sum(f.enthalpy(t_, p_, q, r) for q, r in zip(eq.phases, ("min", "min"), strict=True))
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
    one = total(reference(f, [1.0, 3.0, 0.0, 0.0], mp.mpf(440), mp.mpf(25e5), slots=1))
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
        n = total(reference(f, [1.0, 3.0, 0.0, 0.0], t, mp.mpf(25e5), slots=1))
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


def shift_rate(face, feed, x, t, p, law, order=1):
    """r = k ((a_CO a_H2O)^m - (a_CO2 a_H2 / K)^m), a = f/P0, K = exp(-sum nu g0/RT), mol/(m3 s),
    for the shift written with m = `order` times its coefficients; x is that reaction's extent."""
    n = amounts(feed, order * x)
    f, tot = face.phase(t, p, n)[0], sum(n)
    a = [u / tot * mp.exp(q) * p / MP.num(k.P0) for u, q in zip(n, f, strict=False)]
    kq = mp.exp(-sum(v * g for v, g in zip(NU, face.g0(t), strict=False)))
    return rate_factor(*law, t) * ((a[0] * a[1]) ** order - (a[2] * a[3] / kq) ** order)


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
    eq = total(reference(f, feed, t, mp.mpf(p)))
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
    # KC5: only products fed; forward orders 2 (CO), 1 (H2O): reverse orders 1, 0, 1, 1
    feed5, zero = [0.0, 0.0, 1.0, 1.0], MP.num(0)
    a = [zero, zero, MP.num(1) / 2, MP.num(1) / 2]
    claim(
        "KC5: both terms of the rate vanish at the feed, the equilibrium lies elsewhere",
        a[0] ** 2 * a[1] == 0 and a[0] * a[2] * a[3] == 0,
    )
    back = total(reference(f, feed5, t, MP.num(1e5)))[0]
    claim("KC5: the equilibrium of the same feed has CO above 0.2", back > 0.2, str(back))
    out["KC5"] = {
        "why": "consistent, and at rest away from equilibrium: a vanishing product of orders",
        "feed": feed5,
        "T": 700.0,
        "P": 1e5,
        "orders": {"CO": 2, "H2O": 1},
        "extent": "0",
        "CO_at_equilibrium": s(back),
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


def reduced_order(f):
    """PF4: the shift written with 1.5 times its coefficients, forward orders 1.5 and 1.5: reverse
    orders 0, 0, 1.5, 1.5. CO2 is fed, H2 is not, so the rate has a term in xi^1.5 at the inlet."""
    feed, p, law, v = [1.0, 1.0, 0.5, 0.0], 1e5, (8.0, 0.0, 700.0), 1.0
    with mp.workdps(24):
        rate = lambda x: shift_rate(  # noqa: E731
            f, feed, x, mp.mpf(700), mp.mpf(p), law, mp.mpf("1.5")
        )
        vol = lambda x: mp.quad(  # noqa: E731
            lambda y: 2 * y / rate(y * y), mp.linspace(0, mp.sqrt(x), 7)
        )
        x = mp.mpf("0.25")
        for _ in range(12):
            dx = (MP.num(v) - vol(x)) * rate(x)
            x += dx
            if abs(dx) < 1e-19:
                break
        claim("PF4: the quadrature reference is converged at 1e-17", abs(vol(x) - v) < 1e-17)
        disc = {n: march(rate, v, n) for n in (4, 8, 16, 32, 64, 128)}
    e = {n: abs(d - x) for n, d in disc.items()}
    ratio = {n: e[n] / e[2 * n] for n in (4, 8, 16, 32, 64)}
    est = {n: abs(disc[n] - disc[4 * n]) * 4 / 3 / e[n] for n in (4, 8, 16, 32)}
    claim(
        "PF4: order 2.5, not 5: 5.5 to 6 per doubling at 32 and 64 elements",
        all(5.5 < ratio[n] < 6 for n in (32, 64)),
        str(ratio),
    )
    claim(
        "PF4: the three-grid estimate is 1 to 1.5 times the error",
        all(1 < q < 1.5 for q in est.values()),
        str(est),
    )
    claim("PF4: the error at 8 elements is below 1e-7 all the same", e[8] < 1e-7, str(e[8]))
    return {
        "why": "a non-integer reverse order of a species absent at the inlet: order 1.5 + 1",
        "feed": feed,
        "T": 700.0,
        "P": p,
        "law": law,
        "V_m3": v,
        "nu_factor": 1.5,
        "face": "cubic.pr-v1 (k_ij = 0)",
        "extent_exact": s(x, 16),
        "extent_discrete": {str(n): s(d, 16) for n, d in disc.items()},
        "error": {str(n): s(q, 3) for n, q in e.items()},
        "ratio_per_doubling": {str(n): s(q, 3) for n, q in ratio.items()},
    }


def ignition(a):
    """The estimates against the error on adiabatic first-order ignition, x' = Da (1 - x) exp(E d x
    / (1 + d x)), in binary64; the error against 1024 elements."""
    a = [[float(x) for x in r] for r in a]

    def run(da, ea, dt, n):
        x = 0.0
        for _ in range(n):
            u = [x] * 3
            for _ in range(60):
                q = [math.exp(ea * dt * z / (1 + dt * z)) for z in u]
                f = [da * (1 - z) * y for z, y in zip(u, q, strict=True)]
                g = [
                    da * y * ((1 - z) * ea * dt / (1 + dt * z) ** 2 - 1)
                    for z, y in zip(u, q, strict=True)
                ]
                res = [u[i] - x - _dot(a[i], f) / n for i in range(3)]
                m = [[(i == j) - a[i][j] * g[j] / n for j in range(3)] for i in range(3)]
                du = k.linsolve(m, res, FL)
                u = [z - d for z, d in zip(u, du, strict=True)]
                if not all(-0.5 < z < 1.5 for z in u):
                    return None
                if max(abs(d) for d in du) < 1e-14:
                    break
            else:
                return None
            if min(u) < 0 or max(u) > 1:
                return None
            x = u[2]
        return x

    two, three = [], []
    for ea, dt in ((20, 0.5), (15, 1.0), (30, 0.5)):
        for i in range(40):
            da = 0.01 + 0.01 * i
            best = run(da, ea, dt, 1024)
            xs = {n: run(da, ea, dt, n) for n in (2, 4, 8, 16, 32, 64)}
            for n in (2, 4, 8, 16):
                if (
                    best is None
                    or None in (xs[n], xs[2 * n], xs[4 * n])
                    or abs(xs[n] - best) < 1e-9
                ):
                    continue
                err = abs(xs[n] - best)
                two.append(32 / 31 * abs(xs[n] - xs[2 * n]) / err)
                three.append(4 / 3 * abs(xs[n] - xs[4 * n]) / err)
    MEASURED["ignition"] = {
        "cases": len(two),
        "two_grid_below": sum(q < 1 for q in two),
        "two_grid_least": min(two),
        "three_grid_least": min(three),
    }
    claim(
        "ignition: the two-grid estimate with 32/31 falls below the error in most cases",
        sum(q < 1 for q in two) > len(two) / 2,
    )
    claim("ignition: the three-grid estimate never does", min(three) > 1, str(min(three)))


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
    est = {n: abs(disc[n] - disc[4 * n]) * 4 / 3 for n in (4, 8, 16)}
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
        "PF2: (4/3)|xi_N - xi_4N| is 1 to 1.5 times the error at 4, 8 and 16 elements",
        all(1 < est[n] / e[n] < 1.5 for n in (4, 8, 16)),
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
        "estimate_three_grids": {str(n): s(q, 3) for n, q in est.items()},
    }
    out["PF4"] = reduced_order(f)
    ignition(a)
    out["PF3"] = {
        "why": "PF2 at V = 5 m3, 40 elements: the outlet is AD1's state",
        "extent_discrete": s(long, 18),
        "extent_equilibrium": s(ad, 18),
    }
    return out


def record_claims():
    """The records are M01's, L01's and S10's form of the same source (section 13.5)."""
    claim(
        "b_k of every record is a_(k+1) with its decimal exponent raised by 3k, rounded once",
        all(
            k.RECORDS[c]["b"]
            == [float(Decimal(a).scaleb(3 * j)) for j, a in enumerate(d[5].split()[:5])]
            for c, d in k.DATA.items()
        ),
    )
    again = {c: k.record(c) for c in k.DATA}  # at 50 digits; k.RECORDS was made at 15
    claim(
        "h (2 decimals) and s (4 decimals) of every record are the polynomial's at 50 digits",
        all(again[c][x] == k.RECORDS[c][x] for c in again for x in ("h", "s")),
    )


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
    record_claims()
    doc["published"] = published()
    doc["structure"] = structure()
    doc["equilibrium"] = equilibria()
    doc["adiabatic"] = adiabatic()
    adiabatic_extent = mp.mpf(doc["adiabatic"]["AD1"]["n"][2])
    doc["two_phase"] = two_phase()
    doc["globalization_controls"] = doc["two_phase"].pop("globalization_controls")
    doc["near_stoichiometric"] = near_stoichiometric()
    sweeps()
    doc["extent_form_best_relative_error"] = extents(doc)
    doc["specified_enthalpy"] = specified_enthalpy(doc)
    doc["stirred_tank"] = stirred()
    doc["plug_flow"] = plug_flow()
    lib = SimpleNamespace(claim=claim, s=s, kkt=kkt, floor=floor, measured=MEASURED)
    doc["phase_changes"] = x13_cases.fixed(lib)
    doc["joint"] = x13_cases.specified(lib)
    x13_cases.controls(lib)
    doc["plug_flow"]["PF5"] = x13_cases.ignition(lib, radau()[0])
    doc["synthetic_records"] = {
        c: dict(
            zip(
                (
                    "elements",
                    "molar_mass",
                    "critical_temperature",
                    "critical_pressure",
                    "acentric_factor",
                    "cp_b0_b4",
                    "formation_ig_h",
                    "formation_ig_s",
                ),
                v,
                strict=True,
            )
        )
        for c, v in k.SYNTHETIC.items()
    }
    doc["claims"] = CLAIMS
    return json.dumps(doc, indent=1) + "\n"


def main():
    text = build()
    for name, row in MEASURED.items():
        print("measured", name, json.dumps(row), file=sys.stderr)
    if "--check" in sys.argv[1:]:
        ok = OUT.exists() and OUT.read_text() == text
        print(f"x13_reference: {'OK' if ok else 'STALE'} ({len(CLAIMS)} claims)")
        return 0 if ok else 1
    OUT.write_text(text)
    print(f"x13_reference: wrote {OUT.name} ({len(CLAIMS)} claims)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
