"""Reference values of `docs/derivations/F7-absent.md`: the one-sided derivative in the column of a
component that a flash point does not hold.

No OpenFlowsheet code. Peng-Robinson (k_ij = 0) is written here from its Helmholtz energy in
(T, V, n), with the constants of `cubic.pr-v1` (R, Omega_a, Omega_b, kappa of 1976; T_c, P_c,
omega and c_p/R = sum b_k (T/1000 K)^k of its five components, from the method's data lock).
Enthalpy and entropy are zero for each pure ideal gas at 298.15 K and 1e5 Pa (native datum).

Two routes that share only the equation of state, at 60 digits:

- *direct*: the flash is solved with N_c = 0 and with N_c = eps, 2 eps (eps = 1e-22 of the total),
  and the one-sided difference is taken. The derivation gives only a start value for Newton.
- *closed*: the formula of the document's section 1, with partials of ln phi, v and h by central
  differences at 60 digits.

The script refuses to emit when a claim fails; the claims are listed in the JSON.

    python3 docs/derivations/scripts/f7_absent.py          # write f7_absent.json
    python3 docs/derivations/scripts/f7_absent.py --check  # recompute, compare bytes
"""

from __future__ import annotations

import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import mpmath as mp

mp.mp.dps = 60
OUT = Path(__file__).resolve().with_suffix(".json")
CLAIMS: list[str] = []
M = mp.mpf

NAMES = ("C2H4", "Cl2", "EDC", "VC", "HCl")
TC = [M(v) for v in ("282.35", "416.865", "561.58", "425.0", "324.68")]
PC = [M(v) for v in ("5041700.0", "7642400.0", "5226100.0", "5600300.0", "8313500.0")]
OMEGA = [M(v) for v in ("0.0866", "0.07", "0.2686", "0.1601", "0.1293")]
CP = [
    [M(v) for v in row.split()]
    for row in (
        "3.781088 -7.70325 63.428583 -85.130455 37.758185",
        "2.667442 8.501385 -16.89269 16.150081 -6.003375",
        "13.187508 -42.70504 151.87217 -174.407706 69.608137",
        "1.463623 17.875243 0.894533 -19.211839 11.611304",
        "3.435371 0.759163 -3.022544 4.827475 -2.227201",
    )
]
R = M("8.31446261815324")
T0, P0 = M("298.15"), M(100000)
ROOT2 = mp.sqrt(2)
KAPPA = [M("0.37464") + M("1.54226") * w - M("0.26992") * w * w for w in OMEGA]
AC = [mp.sqrt(M("0.45724") * R**2 * t**2 / p) for t, p in zip(TC, PC, strict=True)]
B = [M("0.07780") * R * t / p for t, p in zip(TC, PC, strict=True)]


def claim(ok: bool, text: str) -> None:
    if not ok:
        raise SystemExit(f"f7_absent: claim failed: {text}")
    CLAIMS.append(text)


def out(x: Any, digits: int = 15) -> float:
    return float(mp.nstr(x, digits))


# The equation of state in (T, V, n) --------------------------------------------------------------


class Phase:
    """One phase at (T, V, n): P, H, S, U and ln(f_i / n_i) of every component."""

    def __init__(self, t: Any, v: Any, n: Sequence[Any]) -> None:
        total = mp.fsum(n)
        root = [a * (1 + k * (1 - mp.sqrt(t / tc))) for a, k, tc in zip(AC, KAPPA, TC, strict=True)]
        slope = [-a * k / (2 * mp.sqrt(t * tc)) for a, k, tc in zip(AC, KAPPA, TC, strict=True)]
        s, ds = mp.fdot(n, root), mp.fdot(n, slope)
        b = mp.fdot(n, B)
        d, dd = s * s, 2 * s * ds
        log = mp.log((v + (1 + ROOT2) * b) / (v + (1 - ROOT2) * b))
        quad = v * v + 2 * b * v - b * b
        c = 2 * ROOT2 * b
        self.t, self.v, self.n, self.total = t, v, tuple(n), total
        self.p = total * R * t / (v - b) - d / quad
        self.ln_f_n = [  # ln(f_i / n_i): finite at n_i = 0
            mp.log(R * t / (v - b))
            + total * bi / (v - b)
            - (2 * s * ri / c * log - d * bi / (c * b) * log + d * bi * v / (b * quad)) / (R * t)
            for ri, bi in zip(root, B, strict=True)
        ]
        th, th0 = t / 1000, T0 / 1000
        h = [
            1000 * R * mp.fsum(q * (th ** (k + 1) - th0 ** (k + 1)) / (k + 1) for k, q in
                               enumerate(row))
            for row in CP
        ]  # fmt: skip
        s0 = [
            R * (row[0] * mp.log(t / T0) + mp.fsum(q * (th**k - th0**k) / k for k, q in
                                                   enumerate(row) if k))
            for row in CP
        ]  # fmt: skip
        self.u = mp.fdot(n, h) - total * R * t - (d - t * dd) / c * log
        self.h = self.u + self.p * v
        mixing = mp.fsum(ni * mp.log(ni * R * t / (v * P0)) for ni in n if ni > 0)
        self.s = mp.fdot(n, s0) - R * mixing - total * R * mp.log(v / (v - b)) + dd / c * log


def volume(t: Any, p: Any, n: Sequence[Any], liquid: bool) -> Any:
    """The volume of the phase at (T, P, n) on the liquid or the vapour side."""
    total, b = mp.fsum(n), mp.fdot(n, B)
    start = b * M("1.25") if liquid else total * R * t / p
    v = start
    for _ in range(200):
        f = Phase(t, v, n).p - p
        step = f / mp.diff(lambda w: Phase(t, w, n).p, v)
        v -= step
        if abs(step) < abs(v) * M(10) ** (-mp.mp.dps + 8):
            return v
    raise SystemExit("f7_absent: no volume")


# The flash at a fixed set of phases --------------------------------------------------------------

SPECS = {"TP": ("t", "p"), "PH": ("p", "h"), "UV": ("u", "v"), "TV": ("t", "v"), "PS": ("p", "s")}
State = tuple[Phase, ...]


def total_of(state: State, name: str) -> Any:
    if name in ("t", "p"):
        return getattr(state[0], name)
    return mp.fsum(getattr(q, name) for q in state)


def solve(base: State, spec: str, target: dict[str, Any], z: Sequence[Any]) -> State:
    """The state with the total amounts z and the two values of `spec`, from `base`: Newton on
    T, each phase's V and, with two phases, the first one's share of each component."""
    held = [i for i, a in enumerate(z) if a > 0]
    two = len(base) == 2

    def unpack(y: Sequence[Any]) -> State:
        if not two:
            return (Phase(y[0], y[1], z),)
        first = [M(0)] * len(z)
        for k, i in enumerate(held):
            first[i] = y[3 + k] * z[i]
        rest = [a - f for a, f in zip(z, first, strict=True)]
        return (Phase(y[0], y[1], first), Phase(y[0], y[2], rest))

    def f(*y: Any) -> list[Any]:
        state = unpack(y)
        rows = [total_of(state, name) / target[name] - 1 for name in SPECS[spec]]
        if two:
            one, other = state
            rows.append(one.p / other.p - 1)
            rows += [
                one.ln_f_n[i] + mp.log(one.n[i]) - other.ln_f_n[i] - mp.log(other.n[i])
                for i in held
            ]
        return rows

    y = [base[0].t, *(q.v for q in base)]
    if two:
        for i in held:
            if base[0].n[i] + base[1].n[i] > 0:
                y.append(base[0].n[i] / (base[0].n[i] + base[1].n[i]))
            else:
                y.append(shares(base, i)[0])
    found = mp.findroot(f, y, tol=M(10) ** (-2 * mp.mp.dps + 24), maxsteps=40)
    return unpack(list(found) if len(y) > 1 else [found])


def shares(state: State, c: int) -> list[Any]:
    """Section 1: the part of the entering amount that each phase takes."""
    weight = [mp.exp(-q.ln_f_n[c]) for q in state]
    return [w / mp.fsum(weight) for w in weight]


def values(state: State) -> dict[str, Any]:
    found = {k: total_of(state, k) for k in ("t", "p", "v", "u", "h")}
    for k, q in enumerate(state):
        found |= {f"n[{k}][{NAMES[i]}]": a for i, a in enumerate(q.n)}
    return found


def direct(base: State, spec: str, c: int) -> dict[str, Any]:
    z = [mp.fsum(q.n[i] for q in base) for i in range(len(NAMES))]
    target = {name: total_of(base, name) for name in SPECS[spec]}
    eps = mp.fsum(z) * M(10) ** -22
    seen = [values(base)]
    for k in (1, 2):
        moved = [a + (k * eps if i == c else 0) for i, a in enumerate(z)]
        seen.append(values(solve(base, spec, target, moved)))
    return {k: (4 * seen[1][k] - seen[2][k] - 3 * seen[0][k]) / (2 * eps) for k in seen[0]}


def closed(base: State, spec: str, c: int) -> dict[str, Any]:
    """Section 1's linear system over (ln n_jp of the present components, T, P)."""
    held = [i for i, a in enumerate(base[0].n) if a > 0]
    part = shares(base, c)
    t, p = base[0].t, base[0].p
    liquid = [q.v < 4 * mp.fdot(q.n, B) for q in base]

    def of(k: int, dt: Any, dp: Any, i: int | None, dn: Any) -> list[Any]:
        """ln phi of `held`, then v and h (molar) of phase k at a moved (T, P, n)."""
        n = [a + (dn if j == i else 0) for j, a in enumerate(base[k].n)]
        q = Phase(t + dt, volume(t + dt, p + dp, n, liquid[k]), n)
        total = q.total
        return [q.ln_f_n[j] + mp.log(total / q.p) for j in held] + [
            q.v / total, q.h / total, q.u / total]  # fmt: skip

    def slope(k: int, what: str, i: int | None = None) -> list[Any]:
        size = {"t": t, "p": p, "n": base[k].total}[what] * M(10) ** -18
        ends = []
        for sign in (1, -1):
            step = [size * sign if what == w else M(0) for w in "tpn"]
            ends.append(of(k, step[0], step[1], i, step[2]))
        return [(a - b) / (2 * size) for a, b in zip(*ends, strict=True)]

    pi, width = len(base), len(held)
    d_t = [slope(k, "t") for k in range(pi)]
    d_p = [slope(k, "p") for k in range(pi)]
    d_n = [{i: slope(k, "n", i) for i in (*held, c)} for k in range(pi)]
    here = [of(k, M(0), M(0), None, M(0)) for k in range(pi)]
    size = pi * width + 2
    j, rhs = mp.zeros(size, size), mp.zeros(size, 1)
    row = 0

    def ln_f(k: int, a: int, sign: int) -> None:
        total = base[k].total
        for b, i in enumerate(held):
            own = (1 / base[k].n[i] if a == b else 0) + d_n[k][i][a] - 1 / total
            j[row, k * width + b] += sign * own * base[k].n[i]
        j[row, size - 2] += sign * d_t[k][a]
        j[row, size - 1] += sign * d_p[k][a]
        rhs[row] += sign * (d_n[k][c][a] - 1 / total) * part[k]

    if pi == 2:
        for a in range(width):
            ln_f(0, a, 1)
            ln_f(1, a, -1)
            row += 1
    for b, i in enumerate(held):
        for k in range(pi):
            j[row, k * width + b] = base[k].n[i]
        row += 1
    place = {"v": width, "h": width + 1, "u": width + 2}
    extensive = {}
    for name, at in place.items():
        line = mp.zeros(1, size)
        for k in range(pi):
            total = base[k].total
            for b, i in enumerate(held):
                line[k * width + b] = (here[k][at] + total * d_n[k][i][at]) * base[k].n[i]
            line[size - 2] += total * d_t[k][at]
            line[size - 1] += total * d_p[k][at]
        extra = mp.fsum((here[k][at] + base[k].total * d_n[k][c][at]) * part[k] for k in range(pi))
        extensive[name] = (line, extra)
    for name in SPECS[spec]:
        if name in ("t", "p"):
            j[row, size - 2 if name == "t" else size - 1] = 1
        else:
            line, extra = extensive[name]
            for b in range(size):
                j[row, b] = line[b]
            rhs[row] = extra
        row += 1
    du = mp.lu_solve(j, -rhs)
    found = {"t": du[size - 2], "p": du[size - 1]}
    for name, (line, extra) in extensive.items():
        found[name] = mp.fsum(line[b] * du[b] for b in range(size)) + extra
    for k in range(pi):
        for i, name in enumerate(NAMES):
            at = held.index(i) if i in held else None
            found[f"n[{k}][{name}]"] = (
                part[k] if i == c else M(0) if at is None else base[k].n[i] * du[k * width + at]
            )
    return found


# The registered states ---------------------------------------------------------------------------


def amounts(**given: str) -> list[Any]:
    return [M(given.get(name, "0")) for name in NAMES]


def one(t: str, p: str, z: Sequence[Any], liquid: bool) -> State:
    return (Phase(M(t), volume(M(t), M(p), z, liquid), z),)


def pair(t: str, p: str, z: Sequence[Any], first: Sequence[Any]) -> State:
    """Liquid and vapour of two present components at (T, P), from liquid amounts near `first`."""
    temperature, pressure = M(t), M(p)
    rest = [a - b for a, b in zip(z, first, strict=True)]
    start = (
        Phase(temperature, volume(temperature, pressure, first, True), first),
        Phase(temperature, volume(temperature, pressure, rest, False), rest),
    )
    return solve(start, "TP", {"t": temperature, "p": pressure}, z)


def saturated(t: str, liquid: Sequence[Any], vapour: Sequence[Any], guess: str) -> State:
    """Liquid and vapour of one present component on its saturation line at T."""
    temperature, c = M(t), next(i for i, a in enumerate(liquid) if a > 0)
    v = [volume(temperature, M(guess), n, side) for n, side in ((liquid, True), (vapour, False))]

    def f(a: Any, b: Any) -> list[Any]:
        low, high = Phase(temperature, a, liquid), Phase(temperature, b, vapour)
        fugacity = [q.ln_f_n[c] + mp.log(q.n[c]) for q in (low, high)]
        return [low.p / high.p - 1, fugacity[0] - fugacity[1]]

    a, b = mp.findroot(f, v, tol=M(10) ** (-2 * mp.mp.dps + 24), maxsteps=60)
    return (Phase(temperature, a, liquid), Phase(temperature, b, vapour))


def cases() -> dict[str, tuple[State, tuple[str, ...], tuple[str, ...]]]:
    """id: (state, entering components, specifications)."""
    mix, every = amounts(EDC="2", VC="3"), ("TP", "PH", "UV", "TV")
    light = ("C2H4", "Cl2", "HCl")
    return {
        "A1": (one("430", "500000", mix, False), light, every),
        "A2": (pair("390", "1200000", mix, amounts(EDC="1.56", VC="0.9")), light, every),
        "A3": (one("350", "500000", amounts(EDC="5"), True), ("VC", "HCl"), every),
        "A4": (
            saturated("430", amounts(EDC="2"), amounts(EDC="3"), "600000"),
            ("VC", "HCl"),
            every[1:],
        ),
    }


def tabulated() -> dict[str, Any]:
    table: dict[str, Any] = {}
    worst = M(0)
    for name, (state, entering, specs) in cases().items():
        record: dict[str, Any] = {
            "T": out(state[0].t),
            "P": out(state[0].p),
            "phases": [{"n": [out(a) for a in q.n], "v": out(q.v / q.total)} for q in state],
            "H": out(total_of(state, "h")),
            "V": out(total_of(state, "v")),
            "U": out(total_of(state, "u")),
            "S": out(total_of(state, "s")),
            "columns": {},
        }
        for component in entering:
            c = NAMES.index(component)
            part = shares(state, c)
            claim(mp.fsum(part) == 1 or abs(mp.fsum(part) - 1) < M(10) ** -50,
                  f"{name}, {component}: the shares sum to 1")  # fmt: skip
            for spec in specs:
                a, b = direct(state, spec, c), closed(state, spec, c)
                for key, value in b.items():
                    size = {"t": state[0].t, "p": state[0].p}.get(key, M(1))
                    size = size if key in ("t", "p") or key[0] == "n" else abs(
                        total_of(state, key))  # fmt: skip
                    worst = max(worst, abs(a[key] - value) / max(abs(value), size * M(10) ** -9))
                    if abs(value) < size * M(10) ** -20:
                        b[key] = M(0)
                record["columns"][f"{component}/{spec}"] = {k: out(v, 12) for k, v in b.items()}
        table[name] = record
    claim(worst < M(10) ** -20, "direct and closed agree to 1e-20 relative in every entry")
    return table


def singular_tp() -> None:
    """A4: at pi = C_present + 1 the TP system has no solution for a column."""
    state = cases()["A4"][0]
    try:
        found = closed(state, "TP", NAMES.index("VC"))
    except ZeroDivisionError:
        found = {}
    claim(not found or abs(found["v"]) > M(10) ** 20,
          "A4 at (T, P): the system is singular, no column exists")  # fmt: skip


def entropy() -> dict[str, Any]:
    """(P, S) fixed: dT/dN_c = R (dT/dS) ln(N_c) + const, so no one-sided derivative."""
    found = {}
    c = NAMES.index("HCl")
    for name in ("A1", "A2"):
        state = cases()[name][0]
        z = [mp.fsum(q.n[i] for q in state) for i in range(len(NAMES))]
        target = {"p": total_of(state, "p"), "s": total_of(state, "s")}
        step = target["s"] * M(10) ** -15
        ends = [
            solve(state, "PS", {**target, "s": target["s"] + k * step}, z)[0].t for k in (1, -1)
        ]
        slope = (ends[0] - ends[1]) / (2 * step)
        quotients = {}
        for power in (6, 12, 24):
            eps = M(10) ** -power
            moved = [a + (eps if i == c else 0) for i, a in enumerate(z)]
            quotients[power] = (solve(state, "PS", target, moved)[0].t - state[0].t) / eps
        measured = (quotients[24] - quotients[12]) / (-12 * mp.log(10))
        claim(abs(measured / (R * slope) - 1) < M(10) ** -8,
              f"{name} at (P, S): dT/dN_c = R (dT/dS) ln N_c + const")  # fmt: skip
        found[name] = {
            "R dT/dS, K/mol": out(R * slope, 8),
            "quotient, K/mol": {f"1e-{k}": out(v, 8) for k, v in quotients.items()},
        }
    return found


def traces() -> dict[str, Any]:
    """The derivative at N_c = x N against the one at +0.0 (HCl)."""
    c, found = NAMES.index("HCl"), {}
    for name, spec in (("A1", "PH"), ("A2", "TP"), ("A2", "PH")):
        state = cases()[name][0]
        base = [mp.fsum(q.n[i] for q in state) for i in range(len(NAMES))]
        target = {k: total_of(state, k) for k in SPECS[spec]}
        limit, rows = closed(state, spec, c), {}
        for power in (2, 4, 6, 8):
            held = mp.fsum(base) * M(10) ** -power
            ends = [
                solve(state, spec, target, [a + (held * (1 + k * M(10) ** -12) if i == c else 0)
                                            for i, a in enumerate(base)])
                for k in (1, -1)
            ]  # fmt: skip
            up, down = (values(q) for q in ends)
            step = 2 * held * M(10) ** -12
            rows[f"1e-{power}"] = {k: out((up[k] - down[k]) / step, 10)
                                   for k in ("v", "t", "n[0][HCl]")}  # fmt: skip
        off = [abs(M(r["v"]) / limit["v"] - 1) for r in rows.values()]
        claim(all(a < 20 * M(10) ** -p for a, p in zip(off, (2, 4, 6, 8), strict=True)),
              f"{name} {spec}: dV/dN_c at x is dV/dN_c at 0 within 20 x")  # fmt: skip
        claim(off[0] > M(10) ** -3, f"{name} {spec}: at x = 1e-2 the two differ by over 1e-3")
        found[f"{name}/{spec}"] = {"limit": {k: out(limit[k], 10) for k in rows["1e-2"]}, **rows}
    return found


def rcond(a: Any) -> Any:
    try:
        inverse = a**-1
    except ZeroDivisionError:
        return M(0)
    return 1 / (mp.mnorm(a, 1) * mp.mnorm(inverse, 1))


def ranks() -> dict[str, Any]:
    """A drum at a steady start, and a loop in the algebraic block (section 4)."""
    state = cases()["A2"][0]
    c, present = NAMES.index("HCl"), [NAMES.index("EDC"), NAMES.index("VC")]
    z = [mp.fsum(q.n[i] for q in state) for i in range(len(NAMES))]
    energy, space = total_of(state, "u"), total_of(state, "v")
    gas = M("0.6") / (state[0].p - M(1000000))  # F_V = 0.6 mol/s into 10 bar, F_L = 0.4 mol/s
    head = M("0.4") / state[0].total

    def outflow(q: State) -> list[Any]:
        rate = (head * q[0].total, gas * (q[1].p - M(1000000)))
        return [
            mp.fsum(f * w.n[i] / w.total for f, w in zip(rate, q, strict=True))
            for i in (*present, c)
        ] + [mp.fsum(f * w.h / w.total for f, w in zip(rate, q, strict=True))]

    here = outflow(state)
    size = [M(1)] * 3 + [mp.fsum(z) * R * state[0].t]
    a = mp.zeros(4, 4)
    for column, i in enumerate((*present, c, None)):
        eps = size[column] * M(10) ** -22
        ends = []
        for k in (1, 2):
            moved = [v + (k * eps if j == i else 0) for j, v in enumerate(z)]
            target = {"u": energy + (k * eps if i is None else 0), "v": space}
            ends.append(outflow(solve(state, "UV", target, moved)))
        for row in range(4):
            slope = (4 * ends[0][row] - ends[1][row] - 3 * here[row]) / (2 * eps)
            a[row, column] = -slope * size[column] / size[row]
    own = -mp.fsum(
        f * s / w.total for f, s, w in zip((M("0.4"), M("0.6")), shares(state, c), state,
                                            strict=True))  # fmt: skip
    claim(all(a[2, k] == 0 for k in (0, 1, 3)), "the absent component's row reads its column only")
    claim(abs(a[2, 2] / own - 1) < M(10) ** -20, "its entry is minus the sum of F_p s_p / n_p")
    today = a.copy()
    today[2, 2] = M(0)
    claim(rcond(a) > M(10) ** -4, "the drum's steady start is regular with the derivative")
    claim(mp.det(today) == 0, "with a zero column in the amount rows it is exactly singular")
    loop = {}
    for label, liquid in (("HCl", shares(state, c)[0]), ("liquid only", M(1))):
        true = mp.matrix([[1, -1], [-liquid, 1]])
        zero = mp.matrix([[1, -1], [0, 1]])
        loop[label] = {
            "s_L": out(liquid, 12),
            "rcond": out(rcond(true), 8),
            "rcond with zero rows": out(rcond(zero), 8),
        }
    claim(loop["liquid only"]["rcond"] == 0, "a component that never leaves the loop: singular")
    claim(loop["liquid only"]["rcond with zero rows"] == 0.25, "zero rows hide it: 0.25")
    return {
        "drum": {
            "entry, 1/s": out(own, 12),
            "rcond": out(rcond(a), 8),
            "rcond with zero rows": 0.0,
            "columns": "N_EDC, N_VC, N_HCl, U",
            "rows": "balances of EDC, VC, HCl, then energy",
            "scaled matrix": [[out(a[i, k], 12) for k in range(4)] for i in range(4)],
        },
        "loop": loop,
    }


def steps() -> dict[str, Any]:
    """dN/dt = -N / tau (section 3): order 1 stays positive, order 2 need not; and the number of
    order-1 steps from 1 mol to below the smallest normal double."""
    ratio, older, old = M(4), M(1), M(1) / 5  # h / tau; two order-1 steps from 1 mol
    first = old / (1 + ratio)
    second = (2 * old - older / 2) / (M(3) / 2 + ratio)
    claim(first > 0 > second, "after 1 and 0.2 mol at h = 4 tau order 1 is positive, order 2 not")
    smallest = M(sys.float_info.min)
    count = {k: int(mp.floor(-mp.log(smallest) / mp.log(1 + M(k)))) + 1 for k in ("0.1", "1", "10")}
    claim(1 / smallest < M(sys.float_info.max), "1/N_c is finite at the smallest normal double")
    claim(1 / M("4e-309") > M(sys.float_info.max), "1/N_c overflows at 4e-309 mol")
    return {
        "order 1, mol": out(first),
        "order 2, mol": out(second),
        "steps to underflow by h/tau": count,
    }


def document() -> str:
    table = tabulated()
    singular_tp()
    result = {
        "authority": "docs/derivations/F7-absent.md",
        "components": list(NAMES),
        "units": "SI, mol; a column is d/dN_c at N_c = +0.0; phase 0 of a pair is the liquid",
        "cases": table,
        "entropy": entropy(),
        "traces": traces(),
        "rank": ranks(),
        "steps": steps(),
        "claims": CLAIMS,
    }
    return json.dumps(result, indent=1) + "\n"


def main() -> int:
    text = document()
    if "--check" in sys.argv[1:]:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            print("f7_absent: the JSON is stale")
            return 1
        print(f"f7_absent: {len(CLAIMS)} claims hold; the JSON is current")
        return 0
    OUT.write_text(text, encoding="utf-8")
    print(f"f7_absent: {len(CLAIMS)} claims hold; wrote {OUT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
