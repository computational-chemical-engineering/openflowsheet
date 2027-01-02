"""Registration CMP-R12: cases, expectations, tolerances and control sizes, before any tool runs.

Normative text: `docs/derivations/CMP-R12-registration.md`. Three files are written:

* `benchmarks/cmp/r12_registration.json`: the registered cases, the tools' inputs and settings, the
  compared quantities with expectation and tolerance, the pairs and the controls with their sizes;
* `benchmarks/cmp/r12_inputs.json`: of that, what a tool script may read: no expectation, no
  tolerance, no control size;
* `benchmarks/cmp/r12_probes.json`: states that are NOT registered, on which a tool may be tried.

Row 1 is IAPWS-95 in full (56 residual terms) at 40 digits, by the functions of `s05_reference.py`
on `s05_iapws95_coefficients.json`. Row 2 is the 50-digit kernel `x13_kernel.py` and its committed
`x13_reference.json`. Nothing of `openflowsheet`, of IDAES or of TESPy is imported, and no answer of
a tool is read. CoolProp 8.0.0 enters once: its IF97 backend gives the size of the control C-IF97,
from IF97's forward equations only (T, P and saturation inputs; no backward equation), and along
TESPy's calls, backward equations included. Amendment 1 (section 15) adds `rule_limits`, each with
the largest effect that it lets through, and `given_temperature_read_back`.

    PATH=ENV/bin:$PATH python docs/derivations/scripts/cmp_r12_reference.py --emit
    PATH=ENV/bin:$PATH python docs/derivations/scripts/cmp_r12_reference.py --check

Exit 0: the files are byte-identical to what is computed here and every claim holds. Exit 1: they
differ. Exit 2: CoolProp 8.0.0 is missing, so nothing was checked. About 6 minutes.
"""

from __future__ import annotations

import argparse
import copy
import importlib
import json
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import mpmath as mp

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s05_reference as w  # noqa: E402
import x13_kernel as k  # noqa: E402

ROOT = HERE.parents[2]
OUT = ROOT / "benchmarks" / "cmp"
M_H2O = "0.018015268"
#: The digit in which IDAES's n_39 differs from the release (registration section 3).
IDAES_N39 = "-0.0016554050063743"
CLAIMS: list[str] = []
#: The limits of rules 2c and 2d and of the floor, as Amendment 1 (section 15) has them.
LIMITS = {
    "flow, relative": "1e-12",
    "pressure, Pa": "1e-3",
    "given temperature, K": "5e-6",
    "power of a machine, in tolerances": "0.05",
    "saturation of the condensate, W": "5e-4",
    "adiabatic Q, W": "1e-3",
    "energy of the cycle, W": "5e-4",
    "energy of the turbine, W": "0.1",
    "energy of a reactor, W": "1e-3",
    "element, of the total feed": "1e-8",
    "affinity over RT": "1e-7",
    "|A - B|, in tolerances": "0.1",
}
#: TESPy's run B is no floor if its first scaled residual is not above this (section 15, A1.2).
FIRST_RESIDUAL_OF_B = "1e-3"
#: IAPWS R7-97(2012): the greatest |T(p, h) - T| of the backward equations, in K, of region 1
#: (Eq. 12) and of subregion 2a (Table 23), where the given temperatures of row 1 lie.
RELEASE_MAXIMUM = {"T_feed": 23.6e-3, "T_boiler": 9.3e-3, "T_in": 9.3e-3}


def claim(condition: bool, text: str) -> None:
    if not condition:
        raise SystemExit(f"claim failed: {text}")
    CLAIMS.append(text)


def text(x: Any, digits: int = 25) -> str:
    return str(mp.nstr(mp.mpf(x), digits)) if x else "0.0"


def short(x: Any, digits: int = 3) -> float:
    return float(mp.nstr(mp.mpf(x), digits))


# -- row 1: water --------------------------------------------------------------------------------


def at(t: Any, p: Any, liquid: bool) -> dict[str, Any]:
    """h, s, v at (T, P) on one branch; the root must meet P and be mechanically stable."""
    rho = w.rho_root(t, p, 1000 if liquid else p / (w.R_S * t), False)
    state = w.at_rho(t, rho)
    good = abs(state["p"] / p - 1) < mp.mpf(10) ** (10 - mp.mp.dps) and state["dp_drho"] > 0
    claim(good and (rho > 900) == liquid, f"the root at {text(t, 7)} K, {text(p, 7)} Pa is right")
    return dict(state)


def t_of(key: str, value: Any, p: Any, guess: Any) -> Any:
    """T of the liquid at P with the given h or s."""
    start = (mp.mpf(guess), mp.mpf(guess) + mp.mpf("0.01"))
    tol = mp.mpf(10) ** (-2 * mp.mp.dps + 20)
    return mp.findroot(lambda t: at(t, p, True)[key] / value - 1, start, tol=tol)


def expansion(a: dict[str, Any], sat: dict[str, Any], eta: Any) -> tuple[Any, Any, Any]:
    """(w per mole, h, beta) of the wet turbine outlet; the lever rule in s, then in h."""
    liq, vap = sat["liq"], sat["vap"]
    x = (a["s"] - liq["s"]) / (vap["s"] - liq["s"])
    work = eta * (liq["h"] + x * (vap["h"] - liq["h"]) - a["h"])
    beta = (a["h"] + work - liq["h"]) / (vap["h"] - liq["h"])
    claim(0 < x < 1 and 0 < beta < 1, "the isentropic and the actual turbine outlet are wet")
    return work, a["h"] + work, beta


def cycle(i: dict[str, str]) -> dict[str, Any]:
    n, t1, lo, hi = (w.d(i[c]) for c in ("n", "T_feed", "P_low", "P_high"))
    feed = at(t1, lo, True)
    isen = at(t_of("s", feed["s"], hi, t1), hi, True)
    w_p = (isen["h"] - feed["h"]) / w.d(i["eta_pump"])
    t2 = t_of("h", feed["h"] + w_p, hi, t1)
    steam = at(w.d(i["T_boiler"]), hi, False)
    sat = w.fb04_tsat(lo, (i["T_sat_seed"], "985", str(float(lo) / 461.5 / float(t1))))
    claim(t1 < sat["T"], "the feed is a liquid below its saturation temperature")
    w_t, h4, beta = expansion(steam, sat, w.d(i["eta_turbine"]))
    q_b = steam["h"] - feed["h"] - w_p
    return {
        "W_pump": n * w_p,
        "Q_boiler": n * q_b,
        "W_turbine": n * w_t,
        "Q_condenser": n * (sat["liq"]["h"] - h4),
        "efficiency": (-w_t - w_p) / q_b,
        "T_pump_outlet": t2,
        "T_turbine_outlet": sat["T"],
        "beta_turbine_outlet": beta,
        "T_condenser_outlet": sat["T"],
        "_v_pump_outlet": at(t2, hi, True)["v"],
    }


def turbine(i: dict[str, str]) -> dict[str, Any]:
    n, p2 = w.d(i["n"]), w.d(i["P_out"])
    steam = at(w.d(i["T_in"]), w.d(i["P_in"]), False)
    sat = w.fb04_tsat(p2, (i["T_sat_seed"], "960", str(float(p2) / 461.5 / 365)))
    w_t, _, beta = expansion(steam, sat, w.d(i["eta"]))
    return {"W_turbine": n * w_t, "T_turbine_outlet": sat["T"], "beta_turbine_outlet": beta}


@contextmanager
def idaes_terms() -> Iterator[None]:
    """IAPWS-95 as IDAES 2.13.0 evaluates it: residual terms 1 to 54 and its own n_39."""
    full, cut = w.C, copy.deepcopy(w.C)
    cut["nonanalytic"] = dict.fromkeys(cut["nonanalytic"], [])
    cut["power"]["n"][38] = mp.mpf(IDAES_N39)
    w.C = cut
    try:
        yield
    finally:
        w.C = full


class If97:
    """IF97 in binary64 through CoolProp 8.0.0, forward equations only, as molar h and s."""

    def __init__(self, cp: Any) -> None:
        self.cp, self.m = cp, float(M_H2O)

    def of(self, key: str, a: str, x: float, b: str, y: float) -> float:
        scale = 1.0 if key == "T" else self.m
        return float(self.cp.PropsSI(key, a, x, b, y, "IF97::Water")) * scale

    def t_of(self, key: str, value: float, p: float, guess: float) -> float:
        lo, hi = guess - 1.0, guess + 5.0
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if self.of(key, "T", mid, "P", p) < value else (lo, mid)
        return 0.5 * (lo + hi)

    def wet(self, h1: float, s1: float, p: float, eta: float) -> tuple[float, float, float, float]:
        hl, hv, sl, sv = (self.of(c, "P", p, "Q", q) for c in "HS" for q in (0.0, 1.0))
        work = eta * (hl + (s1 - sl) / (sv - sl) * (hv - hl) - h1)
        return work, (h1 + work - hl) / (hv - hl), hl, self.of("T", "P", p, "Q", 0.0)

    def cycle(self, i: dict[str, str]) -> dict[str, float]:
        n, t1, lo, hi = (float(i[c]) for c in ("n", "T_feed", "P_low", "P_high"))
        h1, s1 = (self.of(c, "T", t1, "P", lo) for c in "HS")
        t_s = self.t_of("S", s1, hi, t1)
        w_p = (self.of("H", "T", t_s, "P", hi) - h1) / float(i["eta_pump"])
        h3, s3 = (self.of(c, "T", float(i["T_boiler"]), "P", hi) for c in "HS")
        w_t, beta, hl, t_sat = self.wet(h3, s3, lo, float(i["eta_turbine"]))
        q_b = h3 - h1 - w_p
        return {
            "W_pump": n * w_p,
            "Q_boiler": n * q_b,
            "W_turbine": n * w_t,
            "Q_condenser": n * (hl - h3 - w_t),
            "efficiency": (-w_t - w_p) / q_b,
            "T_pump_outlet": self.t_of("H", h1 + w_p, hi, t1),
            "T_turbine_outlet": t_sat,
            "beta_turbine_outlet": beta,
            "T_condenser_outlet": t_sat,
        }

    def turbine(self, i: dict[str, str]) -> dict[str, float]:
        h1, s1 = (self.of(c, "T", float(i["T_in"]), "P", float(i["P_in"])) for c in "HS")
        w_t, beta, _, t_sat = self.wet(h1, s1, float(i["P_out"]), float(i["eta"]))
        return {
            "W_turbine": float(i["n"]) * w_t,
            "T_turbine_outlet": t_sat,
            "beta_turbine_outlet": beta,
        }

    def along_tespy(self, case: dict[str, Any]) -> dict[str, float]:
        """The turbine by the calls that TESPy makes: h(p, T), s(h, p), h(p, s), h(p, Q = 0). In the
        last but one the back end leaves its own lever rule by about 15 J/kg."""
        i, cp = case["inputs"], importlib.import_module("CoolProp")
        cycle = case["kind"] == "cycle"
        keys = ("T_boiler", "P_high", "P_low", "eta_turbine") if cycle else ("T_in", "P_in", "P_out", "eta")  # noqa: E501  # fmt: skip
        t1, p1, p2, eta = (float(i[c]) for c in keys)
        state, flow = cp.AbstractState("IF97", "Water"), float(i["n"]) * self.m

        def at(pair: str, a: float, b: float) -> Any:
            state.update(getattr(cp, pair), a, b)
            return state

        h1 = at("PT_INPUTS", p1, t1).hmass()
        s1 = at("HmassP_INPUTS", h1, p1).smass()
        h2 = h1 + eta * (at("PSmass_INPUTS", p2, s1).hmass() - h1)
        hv, hl = at("PQ_INPUTS", p2, 1.0).hmass(), at("PQ_INPUTS", p2, 0.0).hmass()
        out = {
            "W_turbine": flow * (h2 - h1),
            "T_turbine_outlet": state.T(),
            "beta_turbine_outlet": (h2 - hl) / (hv - hl),
        }
        return {**out, "Q_condenser": flow * (hl - h2)} if cycle else out

    def read_back(self, t: float, p: float) -> float:
        """T(p, h(p, T)) - T: what a given T is read back off by, from IF97's two equations."""
        cp = importlib.import_module("CoolProp")
        state = cp.AbstractState("IF97", "Water")
        state.update(cp.PT_INPUTS, p, t)
        state.update(cp.HmassP_INPUTS, state.hmass(), p)
        return float(state.T()) - t


# -- row 2: reactors -----------------------------------------------------------------------------


def one_root(face: Any, t: Any, p: Any, n: list[Any], where: str) -> None:
    """The cubic has one real root above B, so a 'vapour root' and a 'least G root' are one."""
    x = [a / sum(n) for a in n]
    claim(len(face.roots(t, p, x)[0]) == 1, f"{where}: the cubic has one real root above B")


def reactor(case: dict[str, Any], name: str, start: Any = None) -> dict[str, Any]:
    """Amounts and Q (outlet T given) or T (adiabatic). With `start`, a T near the answer, the
    gas is ideal: the control C-PHI."""
    ideal = start is not None
    face = k.Face(case["species"], ideal)
    feed, p = [mp.mpf(float(x)) for x in case["feed"]], mp.mpf(float(case["P"]))
    t_in = mp.mpf(float(case["T_in"]))
    h = face.enthalpy(t_in, p, feed)
    doubles = [float(x) for x in case["feed"]]
    if case["T_out"] is not None:
        t = mp.mpf(float(case["T_out"]))
        n = k.total(k.reference(face, doubles, t, p))
    elif ideal:  # `at_enthalpy` serves the real face only: here the secant on H(T) = h
        last: dict[str, Any] = {}

        def gap(t_: Any) -> Any:
            last["n"] = k.total(k.reference(face, doubles, t_, p))
            return face.enthalpy(t_, p, last["n"]) - h

        guess = mp.mpf(start)
        t = mp.findroot(gap, (guess, guess + 1), tol=mp.mpf(10) ** -40)
        n = last["n"]
    else:
        begin = k.at_enthalpy(k.Face(case["species"], False, k.FL), doubles, float(h), float(p),
                              float(t_in))  # fmt: skip
        ln = [[mp.log(mp.mpf(x)) for x in begin[1][0]]]
        found = k.reference_at_enthalpy(face, doubles, h, p, mp.mpf(begin[0]), ln)
        t, n = found.t, k.total(found)
    if case["T_out"] is None:
        claim(abs(face.enthalpy(t, p, n) - h) < mp.mpf(10) ** -15, f"{name}: the energy closes")
    if not ideal:
        one_root(face, t_in, p, feed, f"{name} feed")
        one_root(face, t, p, n, f"{name} outlet")
    out = {f"n_{c}": v for c, v in zip(case["species"], n, strict=True)}
    if case["T_out"] is not None:
        return {**out, "Q": face.enthalpy(t, p, n) - h}
    return {**out, "T_outlet": t}


# -- the registration ----------------------------------------------------------------------------

#: kind: (absolute part, relative part). An amount's absolute part is 1e-6 of the total feed.
ALLOWANCE = {
    "power": ("1e-2", "1e-6"),
    "duty": ("1e-2", "1e-6"),
    "temperature_water": ("1e-4", "0"),
    "temperature_reactor": ("1e-3", "0"),
    "quality": ("1e-6", "0"),
    "efficiency": ("1e-6", "1e-6"),
}
SG, WGS = ["CH4", "H2O", "CO", "CO2", "H2"], ["CO", "H2O", "CO2", "H2"]
AMM = ["N2", "H2", "NH3", "Ar"]

CASES: dict[str, dict[str, Any]] = {
    "TH-C1": {
        "row": "1",
        "kind": "cycle",
        "inputs": {
            "n": "1.0", "T_feed": "318.15", "P_low": "1.0e4", "P_high": "3.0e6",
            "eta_pump": "0.75", "T_boiler": "673.15", "eta_turbine": "0.85", "T_sat_seed": "319",
        },
    },
    "FB-04": {
        "row": "1",
        "kind": "turbine",
        "inputs": {
            "n": "100", "T_in": "623.15", "P_in": "3.0e6", "P_out": "7.5e4", "eta": "0.85",
            "T_sat_seed": "365",
        },
    },
    "EQ3": {
        "row": "2", "kind": "reactor", "species": SG, "feed": ["1.0", "3.0", "0", "0", "0"],
        "inert": [], "T_in": "1000", "P": "2500000", "T_out": "1000",
    },
    "AD2": {
        "row": "2", "kind": "reactor", "species": SG, "feed": ["1.0", "3.0", "0", "0", "0.2"],
        "inert": [], "T_in": "1000", "P": "2500000", "T_out": None,
    },
    "AD1": {
        "row": "2", "kind": "reactor", "species": WGS, "feed": ["1.0", "3.0", "0", "0"],
        "inert": [], "T_in": "600", "P": "100000", "T_out": None,
    },
    "EQ4": {
        "row": "2", "kind": "reactor", "species": AMM, "feed": ["1.0", "3.0", "0", "0.1"],
        "inert": ["Ar"], "T_in": "600", "P": "15198750", "T_out": "700",
    },
}  # fmt: skip

#: Not registered: where a tool may be tried. Every state differs from every registered one.
PROBES: dict[str, dict[str, Any]] = {
    "PROBE-W1": {
        "row": "1",
        "kind": "cycle",
        "inputs": {
            "n": "2.0", "T_feed": "320", "P_low": "2.0e4", "P_high": "5.0e6",
            "eta_pump": "0.8", "T_boiler": "723.15", "eta_turbine": "0.8", "T_sat_seed": "333",
        },
    },
    "PROBE-W2": {
        "row": "1",
        "kind": "turbine",
        "inputs": {
            "n": "50", "T_in": "650", "P_in": "6.0e6", "P_out": "1.0e5", "eta": "0.9",
            "T_sat_seed": "372.7",
        },
    },
    "PROBE-R1": {
        "row": "2", "kind": "reactor", "species": SG, "feed": ["1.0", "2.5", "0", "0.2", "0"],
        "inert": [], "T_in": "850", "P": "1000000", "T_out": "900",
    },
    "PROBE-R2": {
        "row": "2", "kind": "reactor", "species": SG, "feed": ["1.0", "2.5", "0", "0", "0.1"],
        "inert": [], "T_in": "980", "P": "1000000", "T_out": None,
    },
    "PROBE-R3": {
        "row": "2", "kind": "reactor", "species": WGS, "feed": ["1.0", "2.0", "0", "0"],
        "inert": [], "T_in": "550", "P": "200000", "T_out": None,
    },
    "PROBE-R4": {
        "row": "2", "kind": "reactor", "species": AMM, "feed": ["1.0", "2.5", "0", "0.2"],
        "inert": ["Ar"], "T_in": "550", "P": "10000000", "T_out": "650",
    },
}  # fmt: skip

#: IDAES's two settings by row: A is the compared run, B measures the floor. B has tighter stops
#: and, after the initializer, multiplies every free variable by 1 + displace and 1 - displace in
#: turn: from the initializer's own solution both would stop at the same bits, a void check.
SETTINGS = {
    "1": {
        "A": {"ipopt": {"tol": 1e-8, "constr_viol_tol": 1e-6, "max_iter": 500}, "displace": 0.0},
        "B": {"ipopt": {"tol": 1e-10, "constr_viol_tol": 1e-7, "max_iter": 500}, "displace": 0.01},
    },
    "2": {
        "A": {"ipopt": {"tol": 1e-8, "constr_viol_tol": 1e-8, "max_iter": 500}, "displace": 0.0},
        "B": {"ipopt": {"tol": 1e-10, "constr_viol_tol": 1e-9, "max_iter": 500}, "displace": 0.01},
    },
}


def kind_of(name: str, row: str) -> str:
    if name.startswith("n_"):
        return "amount"
    if name.startswith("T_"):
        return "temperature_water" if row == "1" else "temperature_reactor"
    return {"W": "power", "Q": "duty", "b": "quality", "e": "efficiency"}[name[0]]


def tolerances(case: dict[str, Any], values: dict[str, Any]) -> dict[str, Any]:
    out = {}
    for name, v in values.items():
        kind = kind_of(name, case["row"])
        if kind == "amount":
            out[name] = mp.mpf("1e-6") * sum(mp.mpf(x) for x in case["feed"])
        else:
            a, r = ALLOWANCE[kind]
            out[name] = mp.mpf(a) + mp.mpf(r) * abs(v)
    return out


def evaluate(case: dict[str, Any], name: str) -> dict[str, Any]:
    if case["kind"] == "reactor":
        with mp.workdps(50):  # x13_reference.py's own precision
            return reactor(case, name)
    return (cycle if case["kind"] == "cycle" else turbine)(case["inputs"])


def sizes(other: dict[str, Any], values: dict[str, Any], tol: dict[str, Any]) -> dict[str, Any]:
    """Signed difference (4 digits) and its size in tolerances, per quantity."""
    return {
        q: {"difference": short(other[q] - values[q], 4),
            "in_tolerances": short(abs(other[q] - values[q]) / tol[q])}
        for q in values if q in other
    }  # fmt: skip


def largest(found: dict[str, Any]) -> float:
    return max(float(v["in_tolerances"]) for v in found.values())


def idaes_pump(i: dict[str, str], v_out: Any) -> Any:
    """The work of IDAES's own `Pump`: V_out (P_high - P_low) / efficiency (registration 3)."""
    return w.d(i["n"]) * v_out * (w.d(i["P_high"]) - w.d(i["P_low"])) / w.d(i["eta_pump"])


def water_controls(
    values: dict[str, dict[str, Any]], tol: dict[str, dict[str, Any]], if97: If97, v_out: Any
) -> dict[str, Any]:
    """C-IF97 on both cases, C-PUMP on TH-C1, and the terms that IDAES leaves out."""
    out: dict[str, Any] = {"C-IF97": {}, "C-IF97-TESPy": {}, "C-PUMP": {}}
    out["idaes_omitted_terms"] = {}
    for name in ("TH-C1", "FB-04"):
        case = CASES[name]
        other = getattr(if97, case["kind"])(case["inputs"])
        out["C-IF97"][name] = sizes(other, values[name], tol[name])
        claim(largest(out["C-IF97"][name]) > 10, f"C-IF97 moves {name} by more than 10 tolerances")
        out["C-IF97-TESPy"][name] = sizes(if97.along_tespy(case), values[name], tol[name])
        for q, size in out["C-IF97-TESPy"][name].items():
            ratio = size["difference"] / out["C-IF97"][name][q]["difference"]
            claim(0.7 < ratio < 1.3, f"C-IF97 along TESPy's calls: {name} {q} keeps sign and size")
        claim(
            largest(out["C-IF97-TESPy"][name]) > 10,
            f"C-IF97 along TESPy's calls moves {name} by more than 10 tolerances",
        )
        with idaes_terms():
            cut = evaluate(case, name)
        out["idaes_omitted_terms"][name] = sizes(cut, values[name], tol[name])
        claim(
            largest(out["idaes_omitted_terms"][name]) < 1e-5,
            f"{name}: the two terms that IDAES leaves out move nothing by 1e-5 tolerance",
        )
    other = {"W_pump": idaes_pump(CASES["TH-C1"]["inputs"], v_out)}
    out["C-PUMP"]["TH-C1"] = sizes(other, values["TH-C1"], tol["TH-C1"])
    claim(largest(out["C-PUMP"]["TH-C1"]) > 3, "C-PUMP moves W_pump by more than 3 tolerances")
    return out


def reactor_controls(values: dict[str, Any], tol: dict[str, Any]) -> dict[str, Any]:
    out = {}
    for name, case in CASES.items():
        if case["kind"] == "reactor":
            with mp.workdps(50):
                near = values[name].get("T_outlet", mp.mpf(1))
                other = reactor(case, name, near)
            out[name] = sizes(other, values[name], tol[name])
            claim(largest(out[name]) > 10, f"C-PHI moves {name} by more than 10 tolerances")
    return out


# -- Amendment 1: what the limits of rules 2c and 2d let through ----------------------------------

#: The pressure at which each temperature of row 1 is given.
GIVEN_AT = {"TH-C1": {"T_feed": "P_low", "T_boiler": "P_high"}, "FB-04": {"T_in": "P_in"}}
#: One atom more of an element, as a sum of species (the coefficients may be negative).
ATOMS = {
    "H": {"H2": 0.5},
    "O": {"H2O": 1, "H2": -1},
    "C": {"CO": 1, "H2O": -1, "H2": 1},
    "N": {"N2": 0.5},
    "Ar": {"Ar": 1},
}
REACTIONS = (
    {"CH4": -1, "H2O": -1, "CO": 1, "H2": 3},
    {"CO": -1, "H2O": -1, "CO2": 1, "H2": 1},
    {"N2": -1, "H2": -3, "NH3": 2},
)
Shift = dict[str, Any]


def nudged(case: dict[str, Any], key: str, step: Any, entry_: int | None = None) -> dict[str, Any]:
    """The case with one input, or one entry of a list, displaced."""
    other = copy.deepcopy(case)
    inputs = other.get("inputs", other)
    if entry_ is None:
        inputs[key] = repr(float(inputs[key]) + step)
    else:
        inputs[key][entry_] = repr(float(inputs[key][entry_]) + step)
    return other


def combined(*terms: tuple[Any, Shift]) -> Shift:
    return {q: mp.fsum(mp.mpf(a) * s[q] for a, s in terms) for q in terms[0][1]}


def water_effects(name: str, tol: dict[str, Any], if97: If97) -> Iterator[tuple[str, Shift]]:
    """Per limit, the shift of every compared quantity, from differences of IF97's forward
    equations: their derivatives stand for IAPWS-95's, and an evaluation takes milliseconds."""
    case = CASES[name]
    solve, i = getattr(if97, case["kind"]), case["inputs"]
    base = solve(i)

    def slope(key: str, step: float) -> Shift:
        moved = solve(nudged(case, key, step)["inputs"])
        return {q: (moved[q] - base[q]) / step for q in base}

    for key in GIVEN_AT[name]:
        yield "given temperature, K", combined((LIMITS["given temperature, K"], slope(key, 0.01)))
    for key in (x for x in i if x.startswith("P_")):
        step = 1e-3 * float(i[key])
        yield "pressure, Pa", combined((LIMITS["pressure, Pa"], slope(key, step)))
    carried = {q: v if q[0] in "WQ" else 0.0 for q, v in base.items()}
    yield "flow, relative", combined((LIMITS["flow, relative"], carried))
    for key in (x for x in i if x.startswith("eta")):
        machine = "W_pump" if key == "eta_pump" else "W_turbine"
        per_watt = slope(key, 1e-4)
        per_watt = {q: v / per_watt[machine] for q, v in per_watt.items()}
        allowed = float(LIMITS["power of a machine, in tolerances"]) * float(tol[machine])
        yield "power of a machine, in tolerances", combined((allowed, per_watt))
        energy = f"energy of the {case['kind']}, W"
        yield energy, combined((LIMITS[energy], per_watt))
    if case["kind"] == "cycle":
        p, t = float(i["P_low"]), base["T_condenser_outlet"]
        c_p = (if97.of("H", "T", t - 0.01, "P", p) - if97.of("H", "T", t - 0.11, "P", p)) / 0.1
        watt = {"Q_condenser": 1.0, "T_condenser_outlet": 1 / (float(i["n"]) * c_p)}
        limit = "saturation of the condensate, W"
        yield limit, combined((LIMITS[limit], dict.fromkeys(base, 0.0) | watt))


def reactor_effects(name: str) -> Iterator[tuple[str, Shift]]:
    """The same for a reactor, from differences of the 50-digit kernel. An error in an element or
    in an affinity leaves the feed's enthalpy as it is, so its part through H is taken off."""
    case, step = CASES[name], mp.mpf("1e-3")
    base = reactor(case, name)
    face, species = k.Face(case["species"], False), case["species"]
    p, feed = mp.mpf(float(case["P"])), [mp.mpf(float(x)) for x in case["feed"]]
    t_in = mp.mpf(float(case["T_in"]))

    def slope(key: str, by: Any, entry_: int | None = None) -> Shift:
        moved = reactor(nudged(case, key, float(by), entry_), name)
        return {q: (moved[q] - base[q]) / by for q in base}

    def enthalpy(t: Any, n: list[Any]) -> Any:
        return face.enthalpy(t, p, n)

    per_k = slope("T_in", step)
    per_watt = combined((step / (enthalpy(t_in + step, feed) - enthalpy(t_in, feed)), per_k))
    given = [per_k] if case["T_out"] is None else [per_k, slope("T_out", step)]
    for shift in given:
        yield "given temperature, K", combined((LIMITS["given temperature, K"], shift))
    yield "pressure, Pa", combined((LIMITS["pressure, Pa"], slope("P", p / 1000)))
    yield "energy of a reactor, W", combined((LIMITS["energy of a reactor, W"], per_watt))
    if case["T_out"] is None:
        yield "adiabatic Q, W", combined((LIMITS["adiabatic Q, W"], per_watt))
    more = {}
    for j, c in enumerate(species):
        fuller = [x + step * (j == m) for m, x in enumerate(feed)]
        h = (enthalpy(t_in, fuller) - enthalpy(t_in, feed)) / step
        per_mole = slope("feed", step, j)
        more[c] = combined((1, per_mole), (-h, per_watt))
        yield "flow, relative", combined((mp.mpf(LIMITS["flow, relative"]) * feed[j], per_mole))
    limit = "element, of the total feed"
    for e in dict.fromkeys(a for c in species for a in k.MODEL[c][0]):
        atom = combined(*((a, more[c]) for c, a in ATOMS[e].items()))
        yield limit, combined((mp.mpf(LIMITS[limit]) * sum(feed), atom))
    t = base.get("T_outlet", mp.mpf(float(case["T_out"] or 0)))
    n = [base[f"n_{c}"] for c in species]
    for shift in affinity_shifts(species, n):
        changed = [x + 1000 * shift[c] for x, c in zip(n, species, strict=True)]
        h = (enthalpy(t, changed) - enthalpy(t, n)) / 1000
        amounts = dict.fromkeys(base, mp.mpf(0)) | {f"n_{c}": x for c, x in shift.items()}
        yield "affinity over RT", combined((1, amounts), (-h, per_watt))


def affinity_shifts(species: list[str], n: list[Any]) -> Iterator[dict[str, Any]]:
    """The amounts' shift at constant T when one affinity is off by its limit: the ideal part of
    the Hessian of G, sum(nu_r nu_s / n) - dn_r dn_s / n_total."""
    nus = [[r.get(c, 0) for c in species] for r in REACTIONS if set(r) <= set(species)]
    hessian = mp.matrix(len(nus))
    for a, u in enumerate(nus):
        for b, v in enumerate(nus):
            hessian[a, b] = sum(x * y / m for x, y, m in zip(u, v, n, strict=True))
            hessian[a, b] -= mp.mpf(sum(u) * sum(v)) / sum(n)
    for r in range(len(nus)):
        off = mp.matrix([mp.mpf(LIMITS["affinity over RT"]) * (r == m) for m in range(len(nus))])
        extent = mp.lu_solve(hessian, off)
        yield {c: sum(e * nu[j] for e, nu in zip(extent, nus, strict=True))
               for j, c in enumerate(species)}  # fmt: skip


def rule_limits(tol: dict[str, dict[str, Any]], if97: If97) -> dict[str, Any]:
    """Every limit with the compared quantity that it lets move most, in tolerances."""
    itself = "|A - B|, in tolerances"
    worst: dict[str, tuple[Any, str]] = {itself: (mp.mpf(LIMITS[itself]), "each")}
    kept = len(CLAIMS)
    for name, case in CASES.items():
        with mp.workdps(50):
            reacts = case["kind"] == "reactor"
            effects = reactor_effects(name) if reacts else water_effects(name, tol[name], if97)
            for limit, shift in effects:
                for q, allowed in tol[name].items():
                    found = (abs(mp.mpf(shift[q])) / allowed, f"{name} {q}")
                    worst[limit] = max(worst.get(limit, (mp.mpf(0), "")), found)
    del CLAIMS[kept:]  # they held at displaced states, which are not registered
    claim(set(worst) == set(LIMITS), "every limit of rules 2c and 2d has a computed effect")
    out = {}
    for limit, number in LIMITS.items():
        size, where = worst[limit]
        claim(size <= mp.mpf("0.1"), f"{limit}: moves no compared quantity by over 0.1 tolerance")
        out[limit] = {
            "limit": number, "moves_at_most_in_tolerances": short(size, 2), "quantity": where,
        }  # fmt: skip
    return out


def given_temperature_read_back(
    values: dict[str, Any], tol: dict[str, Any], sizes_: dict[str, Any], if97: If97
) -> dict[str, Any]:
    """Rule 2c in C-IF97 of TESPy: the T that the back end's own T(p, h) gives for its own
    h(p, T_given), less T_given. A run with the back end of the pairs would show zero there."""
    out: dict[str, Any] = {}
    for name, given in GIVEN_AT.items():
        case, i = CASES[name], CASES[name]["inputs"]
        out[name] = {}
        for key, pressure in given.items():
            off = if97.read_back(float(i[key]), float(i[pressure]))
            limit = float(LIMITS["given temperature, K"])
            claim(abs(off) > 20 * limit, f"{name}: {key} on IF97 is read back off by 20 limits")
            claim(abs(off) < RELEASE_MAXIMUM[key], f"{name}: {key} is off by less than in R7-97")
            out[name][key] = short(off, 6)
        key = "T_boiler" if case["kind"] == "cycle" else "T_in"
        other = sizes(if97.along_tespy(nudged(case, key, -out[name][key])), values[name], tol[name])
        for q, size in other.items():
            gap = abs(size["difference"] - sizes_[name][q]["difference"])
            listed = abs(sizes_[name][q]["difference"])
            claim(gap <= 0.05 * listed, f"{name} {q}: T(p, h) = T_given would keep C-IF97's size")
    return out


def against_committed(values: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """The registered numbers equal the committed references they come from."""
    fb = json.loads((ROOT / "benchmarks/f5/fb04/reference.json").read_text(encoding="utf-8"))
    for ours, theirs in (
        (values["FB-04"]["W_turbine"], fb["W"]),
        (values["FB-04"]["T_turbine_outlet"], fb["outlet"]["T"]),
        (values["FB-04"]["beta_turbine_outlet"], fb["outlet"]["beta_VAPOR"]),
    ):
        number = theirs["value"] if isinstance(theirs, dict) else theirs
        claim(abs(ours / mp.mpf(number) - 1) < 1e-25, "FB-04 equals its 50-digit registration")
    x13 = json.loads((HERE / "x13_reference.json").read_text(encoding="utf-8"))
    for name in ("EQ3", "EQ4", "AD1", "AD2"):
        entry = x13["equilibrium"].get(name) or x13["adiabatic"][name]
        found = [values[name][f"n_{c}"] for c in entry["species"]]
        worst = max(abs(a - mp.mpf(b)) for a, b in zip(found, entry["n"], strict=True))
        claim(worst < 1e-30, f"{name}: the amounts equal X13's registration")
        if name in x13["adiabatic"]:
            claim(abs(values[name]["T_outlet"] - mp.mpf(entry["T"])) < 1e-30, f"{name}: and its T")
    duty = mp.mpf(x13["equilibrium"]["EQ3"]["duty_W_from_the_feed_at_the_same_T_and_P"])
    claim(abs(values["EQ3"]["Q"] - duty) < 1e-25, "EQ3: the duty equals X13's registration")
    import yaml

    path = ROOT / "benchmarks/s11/thermal_reference.yaml"
    old = yaml.safe_load(path.read_text(encoding="utf-8"))["flowsheets"]["TH-C1"]
    gap = {
        q: short(values["TH-C1"][q] - mp.mpf(old[q]), 3)
        for q in ("W_pump", "Q_boiler", "W_turbine", "Q_condenser", "efficiency")
    }
    gap["T_pump_outlet"] = short(
        values["TH-C1"]["T_pump_outlet"] - mp.mpf(old["pump_outlet"]["T"]), 3
    )
    claim(
        all(abs(v) < 1e-7 for v in gap.values()),
        "TH-C1: CoolProp's committed reference is within 1e-7 W, 1e-7 K of IAPWS-95 at 40 digits",
    )
    return gap


def records() -> dict[str, Any]:
    """X13's nine records as the tool takes them; the literals of `x13_reference.json`."""
    out = {}
    for c in dict.fromkeys(SG + WGS + AMM):
        elements, m, t_c, p_c, omega = k.MODEL[c]
        r = k.RECORDS[c]
        out[c] = {
            "elements": elements, "M": m, "T_c": t_c, "P_c": p_c, "omega": omega,
            "b": [float(x) for x in r["b"]], "h": float(r["h"]), "s": float(r["s"]),
        }  # fmt: skip
    return out


def entry(case: dict[str, Any], values: dict[str, Any], tol: dict[str, Any]) -> dict[str, Any]:
    kept = {a: b for a, b in case.items()}
    if case["row"] == "1":
        kept["inputs"] = {a: b for a, b in case["inputs"].items() if a != "T_sat_seed"}
        kept["mass_flow_kg_per_s"] = repr(float(case["inputs"]["n"]) * float(M_H2O))
    kept["expected"] = {q: text(v) for q, v in values.items()}
    kept["tolerance"] = {q: text(v, 10) for q, v in tol.items()}
    return kept


def build() -> dict[str, dict[str, Any]]:
    cp = importlib.import_module("CoolProp.CoolProp")
    mp.mp.dps = 40
    values = {name: evaluate(case, name) for name, case in CASES.items()}
    v_out = values["TH-C1"].pop("_v_pump_outlet")
    tol = {name: tolerances(CASES[name], v) for name, v in values.items()}
    gap = against_committed(values)
    controls = water_controls(values, tol, If97(cp), v_out)
    controls["C-PHI"] = reactor_controls(values, tol)
    limits = rule_limits(tol, If97(cp))
    read_back = given_temperature_read_back(values, tol, controls["C-IF97-TESPy"], If97(cp))
    registered = {json.dumps(c, sort_keys=True) for c in CASES.values()}
    probes = {}
    for name, case in PROBES.items():
        claim(json.dumps(case, sort_keys=True) not in registered, f"{name} is not registered")
        found, control = evaluate(case, name), {}
        if case["kind"] == "cycle":
            control = {"W_pump": idaes_pump(case["inputs"], found.pop("_v_pump_outlet"))}
        elif case["kind"] == "reactor":
            with mp.workdps(50):
                control = reactor(case, name, found.get("T_outlet", mp.mpf(1)))
        probes[name] = entry(case, found, tolerances(case, found))
        probes[name]["control"] = {q: text(v) for q, v in control.items()}
    for name, v in values.items():
        row = list(v.values())
        claim(all(abs(x) > 1e-3 for x in row), f"{name}: no expectation is zero or near it")
    pairs = [
        {"id": f"R{CASES[c]['row']}-{c}-{t}", "case": c, "tool": t, "booked": c != "EQ4"}
        for c, t in (
            ("TH-C1", "IDAES"), ("TH-C1", "TESPy"), ("FB-04", "IDAES"), ("FB-04", "TESPy"),
            ("EQ3", "IDAES"), ("AD2", "IDAES"), ("AD1", "IDAES"), ("EQ4", "IDAES"),
        )
    ]  # fmt: skip
    registration = {
        "what": "CMP-R12: cases, expectations, tolerances and controls, fixed before any tool ran",
        "authority": "docs/derivations/CMP-R12-registration.md",
        "generator": "docs/derivations/scripts/cmp_r12_reference.py",
        "rule": "abs(ours - tool) <= tolerance, for every quantity of the case",
        "allowance": {
            **{a: {"absolute": b[0], "relative": b[1]} for a, b in ALLOWANCE.items()},
            "amount": {"absolute": "1e-6 of the total feed", "relative": "0"},
        },
        "floor_limit_in_tolerances": "0.1",
        "rule_limits": limits,
        "first_residual_of_TESPy_B_above": FIRST_RESIDUAL_OF_B,
        "given_temperature_read_back_K_in_C-IF97-TESPy": read_back,
        "pairs": pairs,
        "cases": {n: entry(CASES[n], v, tol[n]) for n, v in values.items()},
        "controls": controls,
        "coolprop_reference_minus_expected_TH-C1": {a: -b for a, b in gap.items()},
        "settings": {
            "IDAES": SETTINGS,
            "TESPy": {
                "A": {"solve": {"mode": "design"}},
                "B": {
                    "solve": {
                        "mode": "design", "min_iter": 10, "block_solve": False,
                        "increment_filter": None, "init_previous": False,
                    }
                },
            },
        },
        "records": records(),
        "claims": CLAIMS,
    }  # fmt: skip
    trial = {
        "what": "CMP-R12: states that are NOT registered, for trying a tool",
        "generator": "docs/derivations/scripts/cmp_r12_reference.py",
        "settings": SETTINGS,
        "records": records(),
        "probes": probes,
    }
    hidden = {"expected", "tolerance"}
    inputs = {
        "what": "CMP-R12: what a tool script may read. It holds no expectation",
        "generator": "docs/derivations/scripts/cmp_r12_reference.py",
        "settings": registration["settings"],
        "records": records(),
        "cases": {
            n: {a: b for a, b in c.items() if a not in hidden}
            for n, c in registration["cases"].items()
        },
    }
    told = json.dumps(inputs)
    claim(
        not any(text(v)[:9] in told for x in values.values() for v in x.values()),
        "the tool scripts' input holds no expected number",
    )
    return {"r12_registration": registration, "r12_inputs": inputs, "r12_probes": trial}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else "")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--emit", action="store_true")
    mode.add_argument("--check", action="store_true")
    emit = parser.parse_args().emit
    try:
        version = importlib.import_module("CoolProp").__version__
    except ImportError:
        version = "absent"
    if version != "8.0.0":
        print(f"NOT CHECKED: CoolProp 8.0.0 is needed for C-IF97, found {version}")
        return 2
    status = 0
    for name, document in build().items():
        path = OUT / f"{name}.json"
        fresh = json.dumps(document, indent=1, ensure_ascii=False) + "\n"
        if emit:
            OUT.mkdir(parents=True, exist_ok=True)
            path.write_text(fresh, encoding="utf-8")
        elif not path.exists() or path.read_text(encoding="utf-8") != fresh:
            print(f"DIFFERS: {path.relative_to(ROOT)}")
            status = 1
    print(f"{'wrote' if emit else 'checked'} three files; {len(CLAIMS)} claims hold")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
