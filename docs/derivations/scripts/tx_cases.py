"""The registered dynamic cases of `docs/derivations/TX-registration.md`: data and equations.

One definition of every right-hand side, written so that three arithmetics evaluate it: `decimal`
(the reference generator `tx_reference.py`), `float`, and CasADi symbols (the IDAS probe
`tx_idas_probe.py`). Nothing here is OpenFlowsheet code and nothing here integrates.

A case is semi-explicit with a constant 0/1 mass matrix (ADR 0066 D4): the first `nd` rows are
dx_i/dt = F_i and the other rows are 0 = F_i. `rows(o, t, v, reg)` returns F for the column vector
`v` (differential columns first) in the discrete state `reg` (a dict of ints).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from types import SimpleNamespace
from typing import Any


@dataclass(frozen=True)
class Ops:
    """The arithmetic: `n` turns a decimal string into a number, `exp` is the exponential."""

    n: Callable[[str], Any]
    exp: Callable[[Any], Any]


@dataclass(frozen=True)
class Event:
    id: str
    direction: str  # "rising" | "falling"
    when: dict[str, int]  # the discrete states in which the event is active
    assign: dict[str, int] = field(default_factory=dict)  # its action
    empty: bool = False  # Q1.R8's drain action on the whole volume


@dataclass(frozen=True)
class Case:
    id: str
    title: str
    data: dict[str, str]
    columns: tuple[str, ...]
    units: tuple[str, ...]
    nd: int
    scales: dict[str, str]  # the scale s_q every normalised error of the case uses
    rows: Callable[[Ops, Any, list[Any], dict[str, int]], list[Any]]
    grid: tuple[str, ...]
    reg0: dict[str, int] = field(default_factory=dict)
    breaks: tuple[tuple[str, dict[str, int]], ...] = ()  # time events: time, assignments
    events: tuple[Event, ...] = ()
    g: Callable[[Ops, Any, list[Any], dict[str, int], str], Any] | None = None
    initial: str = "specified"  # or "steady_at_t0"


_NUMBERS: dict[tuple[int, Ops], SimpleNamespace] = {}


def numbers(case_data: dict[str, str], o: Ops) -> SimpleNamespace:
    """The case's data in the arithmetic `o` (parsed once)."""
    key = (id(case_data), o)
    if key not in _NUMBERS:
        _NUMBERS[key] = SimpleNamespace(**{k: o.n(w) for k, w in case_data.items()})
    return _NUMBERS[key]


def _steps(start: int, stop: int, step: int) -> tuple[str, ...]:
    return tuple(str(t) for t in range(start, stop + 1, step))


# TX-1: linear heated tank ------------------------------------------------------------------------

TX1_DATA = {
    "k": "0.002",  # 1/s, outflow = k m
    "c": "4000",  # J/(kg K); the liquid has v = 0, so h = u
    "T_ref": "300",
    "T_in": "350",  # K
    "Q": "40000",  # W
    "F_0": "2",  # kg/s before t_s
    "F_1": "3",  # kg/s from t_s
    "t_s": "400",
    "m_0": "400",  # kg
    "U_0": "32000000",  # J (T_0 = 320 K)
}


def tx1_rows(o: Ops, t: Any, v: list[Any], reg: dict[str, int]) -> list[Any]:
    d = numbers(TX1_DATA, o)
    m, u, f_out, temp = v
    f_in = d.F_1 if reg["inflow"] else d.F_0
    return [
        f_in - f_out,
        f_in * d.c * (d.T_in - d.T_ref) - f_out * d.c * (temp - d.T_ref) + d.Q,
        f_out - d.k * m,
        u - m * d.c * (temp - d.T_ref),
    ]


TX1 = Case(
    "TX-1",
    "linear heated tank with an inflow step",
    TX1_DATA,
    ("m", "U", "F_out", "T"),
    ("kg", "J", "kg/s", "K"),
    2,
    {"m": "1500", "U": "3e8", "F_out": "3", "T": "100"},
    tx1_rows,
    _steps(0, 2000, 100),
    {"inflow": 0},
    (("400", {"inflow": 1}),),
)

# TX-2: two interacting tanks, PI level loop, no saturation ---------------------------------------

TX2_DATA = {
    "k12": "0.02",  # kg/s per kg of level difference
    "M": "1000",  # kg, content of tank 2 at level 1
    "F_max": "20",  # kg/s at u = 1
    "sp": "0.5",
    "K_c": "-2",
    "tau_i": "80",  # s
    "bias": "0.3",
    "F_0": "10",
    "F_1": "13",  # kg/s; linear ramp from F_0 at t_a to F_1 at t_b
    "t_a": "100",
    "t_b": "200",
}


def tx2_inflow(o: Ops, t: Any, reg: dict[str, int]) -> Any:
    d = numbers(TX2_DATA, o)
    if reg["ramp"] == 0:
        return d.F_0
    if reg["ramp"] == 2:
        return d.F_1
    return d.F_0 + (d.F_1 - d.F_0) * (t - d.t_a) / (d.t_b - d.t_a)


def tx2_rows(o: Ops, t: Any, v: list[Any], reg: dict[str, int]) -> list[Any]:
    d = numbers(TX2_DATA, o)
    m1, m2, r, f12, pv, u = v
    err = d.sp - pv
    return [
        tx2_inflow(o, t, reg) - f12,
        f12 - d.F_max * u,
        err,
        f12 - d.k12 * (m1 - m2),
        pv - m2 / d.M,
        u - (d.bias + d.K_c * (err + r / d.tau_i)),
    ]


TX2 = Case(
    "TX-2",
    "two interacting tanks under a PI level loop, inflow ramp",
    TX2_DATA,
    ("m1", "m2", "r", "F12", "pv", "u"),
    ("kg", "kg", "s", "kg/s", "1", "1"),
    3,
    {"m1": "1000", "m2": "500", "r": "10", "F12": "10", "pv": "1", "u": "1"},
    tx2_rows,
    _steps(0, 1000, 50),
    {"ramp": 0},
    (("100", {"ramp": 1}), ("200", {"ramp": 2})),
    initial="steady_at_t0",
)

# TX-3: index-1 DAE with an algebraic loop (monomer and dimer) -----------------------------------

TX3_DATA = {
    "k": "0.1",  # 1/s, consumption of the monomer
    "K": "10",  # 1/mol, y = K x^2 (amounts in 1 m3)
    "n_0": "2.1",  # mol of monomer units: x_0 = 0.3, y_0 = 0.9 exactly
}


def tx3_rows(o: Ops, t: Any, v: list[Any], reg: dict[str, int]) -> list[Any]:
    d = numbers(TX3_DATA, o)
    n, x, y = v
    return [-d.k * x, n - x - 2 * y, y - d.K * x * x]


TX3 = Case(
    "TX-3",
    "fast dimerisation loop (index 1) with first-order consumption",
    TX3_DATA,
    ("n", "x", "y"),
    ("mol", "mol", "mol"),
    1,
    {"n": "2.1", "x": "0.3", "y": "0.9"},
    tx3_rows,
    _steps(0, 200, 10),
)

# TX-4 and TX-9: binary flash drum, rigid volume, flooded -> boiling -> flooded -------------------

DRUM_DATA = {
    "R": "8.31446261815324",
    "T_r": "300",
    "P_r": "100000",
    "c_p": "100",  # J/(mol K), both phases
    "v_0": "0.0001",  # m3/mol, both liquids at P_r
    "kappa": "1e-9",  # 1/Pa; kappa = 0 is SYN-001's liquid
    "T_b_A": "320",
    "T_b_B": "360",
    "L_A": "25000",
    "L_B": "30000",
    "V": "1",  # m3
    "F": "10",  # mol/s
    "z_A": "0.5",
    "z_B": "0.5",
    "T_F": "320",
    "P_F": "150000",  # the initial drum pressure: the unheated drum is at rest
    "P_b": "100000",  # back pressure of both outlets
    "C_L": "0.0002",  # mol/(s Pa) at u = 1
    "C_V": "0.0002",  # mol/(s Pa) at void fraction 1
    "Q_1": "100000",  # W on [0, t_c)
    "Q_2": "20000",  # W from t_c
    "t_c": "2000",
}

PI9_DATA = {
    "sp": "0.8",
    "K_c": "-4",
    "tau_i": "500",
    "bias": "0.5",
    "out_max": "1",
}


def pi_rate(c: Any, err: Any, unsat: Any, limit: Any, rule: int) -> Any:
    """dr/dt while the output is held at `limit`. 2: back-calculation with tracking time tau_i (the
    law, `F7-rulings.md` R1); 0: frozen (the counterexample); 1: no anti-windup (a mutation)."""
    if rule == 0:
        return err * 0
    if rule == 1:
        return err
    return err + (limit - unsat) / c.K_c


def drum_g(o: Ops, d: Any, p: Any) -> Any:
    """Integral of v_L dP from P_r to P, J/mol."""
    dp = p - d.P_r
    return d.v_0 * (dp - d.kappa * dp * dp / 2)


def drum_k(o: Ops, d: Any, temp: Any, p: Any) -> tuple[Any, Any]:
    poynting = drum_g(o, d, p) / (d.R * temp)
    return (
        d.P_r / p * o.exp(d.L_A / d.R * (1 / d.T_b_A - 1 / temp) + poynting),
        d.P_r / p * o.exp(d.L_B / d.R * (1 / d.T_b_B - 1 / temp) + poynting),
    )


def drum_split(v: list[Any]) -> tuple[Any, Any, Any, Any, Any]:
    """(T, P, psi, r, u) of a TX-4 or TX-9 column vector; r and u are None for TX-4."""
    return (v[3], v[4], v[5], None, None) if len(v) == 6 else (v[4], v[5], v[6], v[3], v[7])


def drum_parts(o: Ops, v: list[Any], reg: dict[str, int]) -> dict[str, Any]:
    """Every derived quantity of the drum at the column vector v."""
    d = numbers(DRUM_DATA, o)
    n_a, n_b = v[0], v[1]
    temp, p, psi, _, _ = drum_split(v)
    n = n_a + n_b
    k_a, k_b = drum_k(o, d, temp, p)
    den_a, den_b = 1 + psi * (k_a - 1), 1 + psi * (k_b - 1)
    x_a, x_b = n_a / n / den_a, n_b / n / den_b
    y_a, y_b = k_a * x_a, k_b * x_b
    v_l = d.v_0 * (1 - d.kappa * (p - d.P_r))
    v_v = d.R * temp / p
    h_l = d.c_p * (temp - d.T_r) + drum_g(o, d, p)
    h_v = d.c_p * (temp - d.T_r) + y_a * d.L_A + y_b * d.L_B
    phi = n * psi * v_v / d.V
    vapour = reg["vapour"]
    return {
        "d": d,
        "n": n,
        "x": (x_a, x_b),
        "y": (y_a, y_b),
        "v_l": v_l,
        "v_v": v_v,
        "h_l": h_l,
        "h_v": h_v,
        "phi": phi,
        "rr": n_a / n * (k_a - 1) / den_a + n_b / n * (k_b - 1) / den_b,
        "F_V": d.C_V * phi * (p - d.P_b) if vapour else o.n("0"),
    }


def drum_rows(o: Ops, t: Any, v: list[Any], reg: dict[str, int]) -> list[Any]:
    q = drum_parts(o, v, reg)
    d = q["d"]
    u_int = v[2]
    _, p, psi, r, u = drum_split(v)
    valve = o.n("1") if u is None else u
    f_l = d.C_L * valve * (p - d.P_b)
    f_v = q["F_V"]
    h_f = d.c_p * (d.T_F - d.T_r) + drum_g(o, d, d.P_F)
    heat = d.Q_2 if reg["heater"] else d.Q_1
    rows = [
        d.F * d.z_A - f_l * q["x"][0] - f_v * q["y"][0],
        d.F * d.z_B - f_l * q["x"][1] - f_v * q["y"][1],
        d.F * h_f - f_l * q["h_l"] - f_v * q["h_v"] + heat,
    ]
    n = q["n"]
    closure = [
        # the three algebraic rows, scaled as registered: volume/V, energy/(c_p s_T V/v_0), split
        n * ((1 - psi) * q["v_l"] + psi * q["v_v"]) / d.V - 1,
        (n * ((1 - psi) * q["h_l"] + psi * q["h_v"]) - p * d.V - u_int)
        / (d.c_p * 100 * d.V / d.v_0),
        q["rr"] if reg["vapour"] else psi,
    ]
    if r is None:
        return rows + closure
    c = numbers(PI9_DATA, o)
    err = c.sp - (1 - q["phi"])
    unsat = c.bias + c.K_c * (err + r / c.tau_i)
    if reg["valve"] == 0:
        rate, law = err, valve - unsat
    else:
        rate, law = pi_rate(c, err, unsat, c.out_max, reg["rule"]), valve - c.out_max
    return [*rows, rate, *closure, law]


def drum_event(o: Ops, t: Any, v: list[Any], reg: dict[str, int], eid: str) -> Any:
    d = numbers(DRUM_DATA, o)
    if eid == "vapour_appears":
        temp, p, _, _, _ = drum_split(v)
        k_a, k_b = drum_k(o, d, temp, p)
        return (v[0] * k_a + v[1] * k_b) / (v[0] + v[1]) - 1
    if eid == "vapour_vanishes":
        return drum_split(v)[2]
    c = numbers(PI9_DATA, o)
    err = c.sp - (1 - drum_parts(o, v, reg)["phi"])
    return c.bias + c.K_c * (err + v[3] / c.tau_i) - c.out_max


_PHASE_EVENTS = (
    Event("vapour_appears", "rising", {"vapour": 0}, {"vapour": 1}),
    Event("vapour_vanishes", "falling", {"vapour": 1}, {"vapour": 0}),
)
_DRUM_COLUMNS = ("N_A", "N_B", "U", "T", "P", "psi")
_DRUM_UNITS = ("mol", "mol", "J", "K", "Pa", "1")
_DRUM_SCALES = {
    "N_A": "5000",
    "N_B": "5000",
    "U": "5e7",
    "T": "100",
    "P": "100000",
    "psi": "0.003",
}

TX4 = Case(
    "TX-4",
    "flash drum heated through its bubble point and cooled back, fixed valve",
    DRUM_DATA,
    _DRUM_COLUMNS,
    _DRUM_UNITS,
    3,
    _DRUM_SCALES,
    drum_rows,
    _steps(0, 4000, 200),
    {"vapour": 0, "heater": 0},
    (("2000", {"heater": 1}),),
    _PHASE_EVENTS,
    drum_event,
)


TX9 = Case(
    "TX-9",
    "TX-4's drum with a PI level loop that saturates and recovers",
    DRUM_DATA | {f"pi_{k}": w for k, w in PI9_DATA.items()},
    ("N_A", "N_B", "U", "r", "T", "P", "psi", "u"),
    ("mol", "mol", "J", "s", "K", "Pa", "1", "1"),
    4,
    _DRUM_SCALES | {"r": "100", "u": "1"},
    drum_rows,
    _steps(0, 4000, 200),
    {"vapour": 0, "heater": 0, "valve": 1, "rule": 0},
    (("2000", {"heater": 1}),),
    (
        *_PHASE_EVENTS,
        Event("out_max_reached", "rising", {"valve": 0}, {"valve": 1}),
        Event("out_max_left", "falling", {"valve": 1}, {"valve": 0}),
    ),
    drum_event,
)

# TX-5: evacuate a rigid gas vessel to empty, then refill it (extends Q1.A11) ---------------------

TX5_DATA = {
    "M": "0.028",  # kg/mol
    "R": "8.314462618",  # Q1.A11's value
    "cv_R": "2.5",
    "cp_R": "3.5",
    "T_0": "300",
    "m_0": "1",  # kg
    "F_p": "0.004",  # kg/s, pump
    "k": "0.01",  # 1/s, choked orifice: outflow = F_p + k m
    "F_in": "0.01",  # kg/s from t_r
    "T_in": "300",
    "t_r": "200",
}


def tx5_rows(o: Ops, t: Any, v: list[Any], reg: dict[str, int]) -> list[Any]:
    d = numbers(TX5_DATA, o)
    m, u, temp = v
    r_s = d.R / d.M
    f_out = d.F_p + d.k * m if reg["pump"] else o.n("0")
    f_in = d.F_in if reg["inflow"] else o.n("0")
    return [
        f_in - f_out,
        f_in * d.cp_R * r_s * d.T_in - f_out * d.cp_R * r_s * temp + f_out * r_s * d.T_0,
        (u - m * d.cv_R * r_s * temp) / (d.cv_R * r_s * d.T_0),
    ]


def tx5_event(o: Ops, t: Any, v: list[Any], reg: dict[str, int], eid: str) -> Any:
    return v[0]


TX5 = Case(
    "TX-5",
    "evacuation of a rigid gas vessel to empty, dormancy, refill",
    TX5_DATA,
    ("m", "U", "T"),
    ("kg", "J", "K"),
    2,
    {"m": "1", "U": "222708.8", "T": "100"},
    tx5_rows,
    _steps(0, 300, 20),
    {"pump": 1, "inflow": 0},
    (("200", {"inflow": 1}),),
    (Event("drained", "falling", {"pump": 1}, {"pump": 0}, empty=True),),
    tx5_event,
)

# TX-6: Robertson's stiff batch reaction ----------------------------------------------------------

TX6_DATA = {
    "k1": "0.04",  # 1/s
    "k2": "3e7",  # 1/(mol s) in 1 m3
    "k3": "1e4",
    "A_0": "1",
}


def tx6_rows(o: Ops, t: Any, v: list[Any], reg: dict[str, int]) -> list[Any]:
    d = numbers(TX6_DATA, o)
    a, b, c = v
    r1, r2, r3 = d.k1 * a, d.k2 * b * b, d.k3 * b * c
    return [r3 - r1, r1 - r3 - r2, r2]


def tx6_event(o: Ops, t: Any, v: list[Any], reg: dict[str, int], eid: str) -> Any:
    return v[2] - o.n("0.01")


TX6 = Case(
    "TX-6",
    "Robertson's stiff batch kinetics, one record-only event",
    TX6_DATA,
    ("A", "B", "C"),
    ("mol", "mol", "mol"),
    3,
    {"A": "1", "B": "3.65e-5", "C": "1"},
    tx6_rows,
    ("0", *(f"4e{k}" for k in range(-1, 11))),
    {},
    (),
    (Event("C_rises", "rising", {}),),
    tx6_event,
)

# TX-7: a level loop that saturates and recovers --------------------------------------------------

TX7_DATA = {
    "M": "1000",  # kg at level 1
    "F_max": "20",  # kg/s at u = 1
    "sp": "0.5",
    "K_c": "-3",
    "tau_i": "200",
    "bias": "0.5",
    "out_max": "1",
    "F_0": "10",
    "F_1": "23",  # kg/s on [t_a, t_b): more than the valve can pass
    "t_a": "50",
    "t_b": "150",
    "m_0": "500",
    "r_0": "0",
}


def _tx7(cid: str, title: str, data: dict[str, str]) -> Case:
    def unsat(o: Ops, v: list[Any]) -> Any:
        d = numbers(data, o)
        return d.bias + d.K_c * (d.sp - v[2] + v[1] / d.tau_i)

    def rows(o: Ops, t: Any, v: list[Any], reg: dict[str, int]) -> list[Any]:
        d = numbers(data, o)
        m, _, pv, u = v
        f_in = d.F_1 if reg["pulse"] else d.F_0
        err = d.sp - pv
        if reg["valve"] == 0:
            rate, law = err, u - unsat(o, v)
        else:
            rate, law = pi_rate(d, err, unsat(o, v), d.out_max, reg["rule"]), u - d.out_max
        return [f_in - d.F_max * u, rate, pv - m / d.M, law]

    def event(o: Ops, t: Any, v: list[Any], reg: dict[str, int], eid: str) -> Any:
        return unsat(o, v) - numbers(data, o).out_max

    return Case(
        cid,
        title,
        data,
        ("m", "r", "pv", "u"),
        ("kg", "s", "1", "1"),
        2,
        {"m": "1000", "r": "10", "pv": "1", "u": "1"},
        rows,
        _steps(0, 1000, 50),
        {"pulse": 0, "valve": 0, "rule": 0},
        (("50", {"pulse": 1}), ("150", {"pulse": 0})),
        (
            Event("out_max_reached", "rising", {"valve": 0}, {"valve": 1}),
            Event("out_max_left", "falling", {"valve": 1}, {"valve": 0}),
        ),
        event,
    )


TX7 = _tx7(
    "TX-7", "PI level loop that saturates and recovers (integral frozen while saturated)", TX7_DATA
)
TX7S = _tx7(
    "TX-7S",
    "TX-7 with a faster integral and a smaller recovery: the frozen rule has no solution",
    TX7_DATA | {"tau_i": "6", "F_0": "14", "r_0": "-0.4"},
)

# TX-8: a tank coupled to a co-simulated jacket ---------------------------------------------------

TX8_DATA = {
    "mc": "1000000",  # J/K, tank contents (constant mass)
    "Fc": "1000",  # W/K, through-flow heat capacity rate
    "T_in": "300",
    "T_ref": "300",
    "T_0": "300",
    "C_j": "200000",  # J/K, jacket (inside the child)
    "UA": "2000",  # W/K (inside the child)
    "q_h": "50000",  # W, electrical heating of the jacket (inside the child)
    "T_j0": "300",
    "H": "10",  # s, exchange step
    "t_end": "1000",
}


def fluxes(cid: str, o: Ops, t: Any, v: list[Any], reg: dict[str, int]) -> list[tuple[int, Any]]:
    """The separate terms (differential column, signed flux) of the conserved balances of a case;
    per column they sum to its row. The ledger integrates each one (ADR 0066 D15)."""
    if cid == "TX-1":
        d = numbers(TX1_DATA, o)
        f_in = d.F_1 if reg["inflow"] else d.F_0
        return [
            (0, f_in),
            (0, -v[2]),
            (1, f_in * d.c * (d.T_in - d.T_ref)),
            (1, -v[2] * d.c * (v[3] - d.T_ref)),
            (1, d.Q),
        ]
    if cid in ("TX-4", "TX-9", "TX-9B"):
        q = drum_parts(o, v, reg)
        d = q["d"]
        _, p, _, _, u = drum_split(v)
        f_l = d.C_L * (o.n("1") if u is None else u) * (p - d.P_b)
        h_f = d.c_p * (d.T_F - d.T_r) + drum_g(o, d, d.P_F)
        return [
            (0, d.F * d.z_A),
            (0, -f_l * q["x"][0]),
            (0, -q["F_V"] * q["y"][0]),
            (1, d.F * d.z_B),
            (1, -f_l * q["x"][1]),
            (1, -q["F_V"] * q["y"][1]),
            (2, d.F * h_f + (d.Q_2 if reg["heater"] else d.Q_1)),
            (2, -f_l * q["h_l"]),
            (2, -q["F_V"] * q["h_v"]),
        ]
    if cid == "TX-6":
        d = numbers(TX6_DATA, o)
        r1, r2, r3 = d.k1 * v[0], d.k2 * v[1] * v[1], d.k3 * v[1] * v[2]
        return [(0, -r1), (0, r3), (1, r1), (1, -r3), (1, -r2), (2, r2)]
    return []


def back_calculated(case: Case, cid: str, title: str) -> Case:
    """`case` under the law of `F7-rulings.md` R1 (rule 2 of `pi_rate`)."""
    return replace(case, id=cid, title=title, reg0=case.reg0 | {"rule": 2})


TX7B = back_calculated(TX7, "TX-7B", "TX-7 (back-calculation)")
TX9B = back_calculated(TX9, "TX-9B", TX9.title + " (back-calculation)")

CASES = {c.id: c for c in (TX1, TX2, TX3, TX4, TX5, TX6, TX7, TX9, TX7B, TX9B)}
