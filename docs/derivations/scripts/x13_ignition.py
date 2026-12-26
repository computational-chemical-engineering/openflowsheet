"""Reference states and claims for the second start of `std.cstr` (docs/derivations/X13-rulings.md,
ruling 7) and the scale of its rate row (ruling 2); the same for `std.pfr` (ruling 11), and tanks
with a recycle (ruling 12); every end that the grids of a false ignition can have (ruling 13).

`python x13_ignition.py` writes `x13_ignition.json`; `--check` compares it byte for byte. States are
solved at 50 digits on the Peng-Robinson face of `x13_kernel.py`; nothing of `openflowsheet` is
imported. `settle` is the algorithm of ruling 7 in binary64, the oracle for the order of its steps.
The claims refuse to write when one of the numbers the ruling quotes stops being true."""

from __future__ import annotations

import functools
import itertools
import json
import math
import random
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import x13_kernel as k
from mpmath import mp

OUT = Path(__file__).with_suffix(".json")
MP, FL = k.MP, k.FL
mp.dps = 50
CLAIMS: list[str] = []
SHIFT = {"CO": -1, "H2O": -1, "CO2": 1, "H2": 1}
METHANATION = {"CO": -1, "H2": -3, "CH4": 1, "H2O": 1}
FEED = {"CO": 1.0, "H2O": 1.7, "CO2": 0.05, "H2": 0.2}
SHIFT_ORDERS = {"CO": 1, "H2O": 1}
STEP = 1e-2  # ruling 7: the local error of one step over the total feed, and the first move
SETTLED = 1e-10  # the size of the last Newton step over the total feed
LEAST = 1e-6  # a step that would move less than this part of the feed is not tried again


def claim(what, holds, seen=""):
    if not holds:
        raise SystemExit(f"x13_ignition: FALSE: {what} {seen}")
    CLAIMS.append(what)


def s(x, digits=40):
    return mp.nstr(x, digits, min_fixed=-4, max_fixed=4)


class LeftDomainError(ArithmeticError):
    """A trial outside the unit's domain: `exhausted` (an amount below 0) or `domain` (T)."""


def reaction(nu, k_ref, e_a, t_ref, orders, reversible=True):
    """A reversible reaction is driven by fugacities, an irreversible one by partial pressures."""
    return SimpleNamespace(
        nu=nu, law=(k_ref, e_a, t_ref), orders=orders, reversible=reversible,
        back={c: orders.get(c, 0) + nu.get(c, 0) for c in {**orders, **nu}},
    )  # fmt: skip


class Tank:
    """f(xi) = V r(xi) - xi of an ideally mixed tank at P, adiabatic with the feed at `t` or
    isothermal at `held`, on the arithmetic `num` (`MP` or `FL`)."""

    def __init__(self, species, feed, t, p, volume, reactions, held=None, num=MP, ideal=False):
        q = num.num
        self.num, self.species, self.reactions = num, species, reactions
        self.face = k.Face(species, ideal, num)
        self.feed = [q(feed.get(c, 0.0)) for c in species]
        self.total = sum(self.feed)
        self.p, self.volume, self.held = q(p), q(volume), held
        self.heat = None if held else self.face.enthalpy(q(t), self.p, self.feed)
        self.guess = q(held or t)
        self.looks = 0

    def amounts(self, xi):
        n = [
            a + sum(r.nu.get(c, 0) * x for r, x in zip(self.reactions, xi, strict=True))
            for c, a in zip(self.species, self.feed, strict=True)
        ]
        if min(n) < 0:
            raise LeftDomainError("exhausted")
        return n

    def temperature(self, xi):
        if self.held:
            return self.num.num(self.held)
        t = self.face.solve_t(self.p, self.amounts(xi), self.heat, self.guess)
        if not 200 <= t <= 1000:
            raise LeftDomainError("domain")
        self.guess = t
        return t

    def terms(self, xi):
        """[(V times the forward rate, V times the reverse rate)]."""
        self.looks += 1
        num, n, t = self.num, self.amounts(xi), self.temperature(xi)
        ln_phi, one = self.face.phase(t, self.p, n)[0], num.num(1)
        partial = {
            c: x / sum(n) * self.p / num.num(k.P0) for c, x in zip(self.species, n, strict=True)
        }
        fugacity = {c: partial[c] * num.exp(f) for c, f in zip(self.species, ln_phi, strict=True)}
        g, found = dict(zip(self.species, self.face.g0(t), strict=True)), []
        for r in self.reactions:
            k_ref, e_a, t_ref = (num.num(v) for v in r.law)
            size = self.volume * k_ref * num.exp(-e_a / num.num(k.R) * (one / t - one / t_ref))
            a, products = fugacity if r.reversible else partial, []
            for orders in (r.orders, r.back if r.reversible else None):
                value = one if orders is not None else 0 * one
                for c, order in (orders or {}).items():
                    value = value * a[c] ** order if order else value
                products.append(value)
            inverse = num.exp(sum(v * g[c] for c, v in r.nu.items()))
            found.append((size * products[0], size * inverse * products[1]))
        return found

    def rate(self, xi):
        """f(xi), one per reaction."""
        return [ahead - back - x for (ahead, back), x in zip(self.terms(xi), xi, strict=True)]

    def slope(self, xi):
        """df/dxi by differences, on the side where the state exists (binary64)."""
        f, columns = np.array(self.rate(xi)), []
        for j in range(len(xi)):
            for size in (1e-7 * self.total, -1e-7 * self.total):
                try:
                    moved = self.rate([x + size * (i == j) for i, x in enumerate(xi)])
                except LeftDomainError:
                    continue
                columns.append((np.array(moved) - f) / size)
                break
            else:
                raise LeftDomainError("exhausted")
        return np.array(columns).T


def settle(tank, xi, most=400):
    """Ruling 7: (xi, how it ended, steps) of d(xi)/ds = f(xi) from `xi`, by linearly implicit
    Euler steps. Ends: `steady`, `rest` (f = 0 where it started), `exhausted`, `domain`, `steps`."""
    xi, total = np.array(xi, dtype=float), tank.total
    f, slope = np.array(tank.rate(xi)), tank.slope(xi)
    size = float(np.abs(f).max())
    if size == 0.0:
        return xi, "rest", 0
    step = STEP * total / size
    for m in range(1, most + 1):
        growth = float(np.linalg.eigvals(slope).real.max())
        if growth > 0.0:
            step = min(step, 0.5 / growth)
        move = np.linalg.solve(np.eye(len(xi)) / step - slope, f)
        try:
            after = np.array(tank.rate(xi + move))
        except LeftDomainError as left:
            if float(np.abs(move).max()) < LEAST * total:
                return xi, str(left), m
            step /= 4.0
            continue
        error = step / 2.0 * float(np.abs(after - f).max()) / total
        if error > STEP:
            step *= max(0.1, 0.9 * math.sqrt(STEP / error))
            continue
        xi, f, slope = xi + move, after, tank.slope(xi + move)
        if float(np.linalg.eigvals(slope).real.max()) < 0.0 and (
            float(np.abs(np.linalg.solve(slope, f)).max()) <= SETTLED * total
        ):
            return xi, "steady", m
        step *= min(10.0, 0.9 * math.sqrt(STEP / max(error, 1e-300)))
    return xi, "steps", most


def crossings(tank, high, count=400):
    """The brackets of the roots of f of a tank with one reaction between 0 and `high`."""
    found, last = [], None
    for i in range(count + 1):
        x = high * (1 - 1e-9) * i / count
        try:
            value = float(tank.rate([x])[0])
        except LeftDomainError:
            last = None
            continue
        if last is not None and last[1] * value < 0:
            found.append((last[0], x))
        last = (x, value)
    return found


def exact(tank, near):
    """The steady state next to `near` at 50 digits."""
    if len(near) == 1:
        x = [mp.findroot(lambda a: tank.rate([a])[0], (near[0], near[0] * (1 + 1e-6)),
                         tol=mp.mpf(10) ** -80, verify=False, maxsteps=40)]  # fmt: skip
    else:
        x = list(mp.findroot(lambda *a: tank.rate(a), near, tol=mp.mpf(10) ** -70, maxsteps=40))
    left = max(abs(v) for v in tank.rate(x))
    claim(f"{len(near)} reaction(s): the residual of the state is below 1e-35", left < 1e-35, left)
    return x


def state(tank, x):
    return {
        "extents": [s(v) for v in x],
        "temperature_K": s(tank.temperature(x)),
        "amounts": dict(zip(tank.species, map(s, tank.amounts(x)), strict=True)),
    }


def pair(*given, **more):
    return Tank(*given, **more), Tank(*given, **more, num=FL)


def agrees(name, found, x, tank):
    xi, ended, steps = found
    off = max(abs(float(a) - b) for a, b in zip(x, xi, strict=True))
    claim(f"{name}: the march from 0 is `steady` at the registered state within 1e-8 mol/s",
          ended == "steady" and off < 1e-8, f"{ended} {off}")  # fmt: skip
    claim(f"{name}: the march takes at most 60 steps", steps <= 60, steps)
    return {"steps": steps, "evaluations_with_difference_quotients": tank.looks}


def ignited():
    """KC6: one reaction, one steady state, ignited."""
    given = (tuple(FEED), FEED, 640.0, 1e5, 0.9)
    law = reaction(SHIFT, 4.2, 7e4, 680.0, SHIFT_ORDERS)
    sharp, tank = pair(*given, [law])
    held = crossings(tank, 1.0)
    claim("KC6: one steady state on a grid of 400 over [0, 1) mol/s", len(held) == 1, held)
    tank.looks = 0
    found = settle(tank, [0.0])
    x = exact(sharp, [mp.mpf(found[0][0])])
    out = {
        "why": "one steady state, ignited; Newton steps from extent 0 point to a negative extent",
        "feed": FEED, "T_in": 640.0, "P": 1e5, "V_m3": 0.9,
        "law": [4.2, 7e4, 680.0], "orders": SHIFT_ORDERS, **state(sharp, x),
        "march": agrees("KC6", found, x, tank),
    }  # fmt: skip
    # f is linear in k_ref but for -xi, so f'(0) + 1 is too: where the first Newton step turns back
    one = 1.0 + float(tank.slope([0.0])[0, 0])
    out["k_ref_where_the_first_newton_step_reverses"] = round(4.2 / one, 3)
    claim("KC6: f'(0) = 0 at k_ref between 1.5 and 2", 1.5 < 4.2 / one < 2.0, 4.2 / one)
    out["by_k_ref"] = {}
    for k_ref in (0.42, 1.5, 2.0, 3.0, 42.0):
        sharp, tank = pair(*given, [reaction(SHIFT, k_ref, 7e4, 680.0, SHIFT_ORDERS)])
        claim(f"KC6 at k_ref {k_ref}: one steady state", len(crossings(tank, 1.0)) == 1)
        found = settle(tank, [0.0])
        x = exact(sharp, [mp.mpf(found[0][0])])
        agrees(f"KC6 at k_ref {k_ref}", found, x, tank)
        row = state(sharp, x)
        out["by_k_ref"][str(k_ref)] = {q: row[q] for q in ("extents", "temperature_K")}
    return out


def two_reactions():
    """KC7: the shift and methanation from the feed of KC6, both reversible, ignited."""
    laws = [
        reaction(SHIFT, 4.2, 7e4, 680.0, SHIFT_ORDERS),
        reaction(METHANATION, 0.2, 1e5, 680.0, {"CO": 1, "H2": 3}),
    ]
    given = ((*FEED, "CH4"), FEED, 640.0, 1e5, 0.9, laws)
    sharp, tank = pair(*given)
    found = settle(tank, [0.0, 0.0])
    x = exact(sharp, [mp.mpf(v) for v in found[0]])
    march = agrees("KC7", found, x, tank)
    others, ended = 0, []
    for a in (0.05, 0.2, 0.35, 0.5, 0.65, 0.8, 0.95):
        for b in (-0.0, 0.01, 0.02, 0.03, 0.05, 0.08, 0.1):
            try:
                xi, how, _ = settle(tank, [a, b])
            except LeftDomainError:
                continue
            ended.append(how)
            others += (
                how == "steady"
                and max(abs(v - float(w)) for v, w in zip(xi, x, strict=False)) > 1e-7
            )
    claim(
        "KC7: marches from 30 or more other states find no other steady state",
        others == 0 and set(ended) == {"steady"} and len(ended) >= 30,
        f"{others} {len(ended)}",
    )
    ahead, back = tank.terms([float(v) for v in x])[1]
    claim("KC7: methanation is away from its equilibrium (reverse below 0.9 of forward)",
          back < 0.9 * ahead, f"{back / ahead}")  # fmt: skip
    return {
        "why": "two reactions, ignited; found from 0 and from every other start tried",
        "species": [*FEED, "CH4"], "feed": FEED, "T_in": 640.0, "P": 1e5, "V_m3": 0.9,
        "reactions": {
            "r1": {"nu": SHIFT, "law": [4.2, 7e4, 680.0], "orders": SHIFT_ORDERS},
            "r2": {"nu": METHANATION, "law": [0.2, 1e5, 680.0], "orders": {"CO": 1, "H2": 3}},
        },
        **state(sharp, x), "march": march, "other_starts": len(ended),
    }  # fmt: skip


def exhausted():
    """KC8: no steady state. r = k a_CO, isothermal, ideal: 2 (2 - xi) = xi has xi = 4/3, above
    the 1 mol/s of water that is fed."""
    law = reaction(SHIFT, 2.0, 8e4, 700.0, {"CO": 1}, reversible=False)
    feed = {"CO": 2.0, "H2O": 1.0}
    tank = Tank(tuple(SHIFT), feed, 700.0, 2e5, 1.5, [law], held=700.0, num=FL, ideal=True)
    xi, how, steps = settle(tank, [0.0])
    claim("KC8: the march ends `exhausted` within 1e-3 of all water", how == "exhausted"
          and 0.999 < xi[0] < 1.0, f"{how} {xi} {steps}")  # fmt: skip
    claim(
        "KC8: V r at the end is 2 mol/s, twice the water", abs(tank.terms([1.0])[0][0] - 2) < 1e-9
    )
    return {"why": "no steady state with positive amounts: the root 4/3 exceeds the water fed",
            "feed": feed, "T": 700.0, "P": 2e5, "V_m3": 1.5, "law": [2.0, 8e4, 700.0],
            "orders": {"CO": 1}, "root_without_the_limit": "4/3", "ends": "exhausted"}  # fmt: skip


def near_equilibrium():
    """KC2 (ruling 2): the state at 1e4 m3, and what one unit in the last place does to the row."""
    law = reaction(SHIFT, 0.05, 6e4, 700.0, SHIFT_ORDERS)
    feed, out = {"CO": 1.0, "H2O": 2.0, "CO2": 0.1}, {}
    for volume in (1e4, 1e5, 1e6):
        sharp, tank = pair(tuple(SHIFT), feed, 700.0, 25e5, volume, [law], held=700.0)
        x = exact(sharp, [mp.mpf(settle(tank, [0.0])[0][0])])
        t, n = mp.mpf(700), sharp.amounts(x)
        back, face = sharp.terms(x)[0][1], sharp.face
        mass = sum(m * a for m, a in zip(face.m, n, strict=True))
        h = face.enthalpy(t, sharp.p, n) / mass
        capacity = (face.enthalpy(t + 1, sharp.p, n) - face.enthalpy(t - 1, sharp.p, n)) / 2 / mass
        heat = sum(SHIFT[c] * p[0] for c, p in zip(tank.species, face.pure(t), strict=True))
        gain = abs(heat / (k.R * t)) * abs(h / (capacity * t))
        digit = float(back * abs(heat) / (k.R * t**2) / capacity) * math.ulp(float(h))
        by_k = float(back) * 0.01  # the row when the solver's K is 1 % off
        out[str(volume)] = {
            "extent": s(x[0]), "reverse_flow_mol_s": round(float(back), 1),
            "enthalpy_gain": round(float(gain), 1), "one_ulp_of_h_moves_the_row_by": f"{digit:.1e}",
            "row_with_K_off_by_1_percent": round(by_k, 1),
        }  # fmt: skip
        claim(f"KC2 at {volume} m3: a K 1 % off moves the row by 1e9 flow tolerances or more",
              by_k > 1e9 * 3.1e-8)  # fmt: skip
    low, high = (float(out[v]["one_ulp_of_h_moves_the_row_by"]) for v in ("10000.0", "1000000.0"))
    claim("KC2: one ulp of h is above the row's 1e-9 at 1e6 m3, 30 times below it at 1e4 m3",
          high > 1e-9 > 30 * low, f"{low} {high}")  # fmt: skip
    return out


def long_path():
    """PF6 (ruling 7): a plug flow that ignites inside an element and is at equilibrium at its end.

    The extent at the end follows from the balance dxi/dz = V (r_f - r_b) by a quadrature of
    dz = dxi / f, without a scheme in z; the end is z = 1."""
    law = reaction(SHIFT, 4.0, 1.2e5, 640.0, SHIFT_ORDERS)
    sharp, _ = pair(tuple(SHIFT), {"CO": 1.0, "H2O": 3.0}, 540.0, 1e5, 20.0, [law])

    def net(x):
        forward, back = sharp.terms([mp.mpf(x)])[0][:2]
        return forward - back

    end = mp.findroot(net, (mp.mpf("0.90"), mp.mpf("0.93")), solver="anderson", tol=1e-60)
    left = mp.mpf(1) / 10**9
    knots = [mp.mpf(v) for v in ("0", "0.01", "0.05", "0.2", "0.5", "0.8")]
    with mp.workdps(20):
        first = mp.quad(lambda x: 1 / net(x), knots, maxdegree=4)
        # the last part in y = ln(end - x), where 1 / f is smooth
        rest = mp.quad(lambda y: mp.exp(y) / net(end - mp.exp(y)),
                       [mp.log(left), mp.log(mp.mpf("1e-5")), mp.log(end - knots[-1])],
                       maxdegree=4)  # fmt: skip
        half = mp.quad(lambda x: 1 / net(x), knots[:5], maxdegree=4)
    claim("PF6: the extent is within 1e-9 of equilibrium before z = 0.9", first + rest < 0.9,
          f"{mp.nstr(first, 6)} {mp.nstr(rest, 6)}")  # fmt: skip
    return {
        "why": "an ignition inside one of 8 elements; the end is at adiabatic equilibrium",
        "feed": {"CO": 1.0, "H2O": 3.0}, "T_in": 540.0, "P": 1e5, "V_m3": 20.0,
        "law": [4.0, 1.2e5, 640.0], "orders": SHIFT_ORDERS, "elements": 8,
        "extent": s(end), "temperature_K": s(sharp.temperature([end])),
        "z_at_extent_0.5": round(float(half), 4), "z_within_1e-9": round(float(first + rest), 4),
    }  # fmt: skip


def false_ignition():
    """PF5 on the method of the service (ruling 11): what rounding does to the rows of its last
    element, and the reactor of A49, which is 1000 times smaller and ignites just after its end."""
    law = reaction(SHIFT, 0.13375, 3e5, 500.0, SHIFT_ORDERS)
    sharp, _ = pair(tuple(SHIFT), {"CO": 1.0, "H2O": 3.0}, 500.0, 1e5, 1.0, [law])

    def net(x):
        forward, back = sharp.terms([x])[0]
        return forward - back

    end = mp.findroot(net, (mp.mpf("0.93"), mp.mpf("0.94")), solver="anderson", tol=1e-60)
    t, face, n = sharp.temperature([end]), sharp.face, sharp.amounts([end])
    back = float(sharp.terms([end])[0][1])
    pure = list(zip(sharp.species, face.pure(t), face.g0(t), strict=True))
    heat = abs(sum(SHIFT[c] * p[0] for c, p, _ in pure))
    capacity = (face.enthalpy(t + 1, sharp.p, n) - face.enthalpy(t - 1, sharp.p, n)) / 2
    last, largest = back / 4 / 9, max(abs(float(g)) for _, _, g in pure)  # a_33 = 1/9, N = 4
    by_h = float(last * heat / (k.R * t**2) / capacity) * math.ulp(float(sharp.heat))
    by_g = last * math.ulp(largest)
    claim("PF5: one ulp of a node's H, and one of its largest g/(RT), each move the last row by"
          " more than 1e-9 mol/s", min(by_h, by_g) > 1e-9, f"{by_h} {by_g}")  # fmt: skip
    claim("PF5 at 1/1000 of the size: neither moves it by more than a fiftieth of 1e-9",
          max(by_h, by_g) / 1000 < 2e-11)  # fmt: skip
    claim("PF5: the reverse flow of an element is above 2e4 mol/s, and below it at 1/1000",
          back / 4 > 2e4 > back / 4000, back)  # fmt: skip
    k_ref = mp.mpf("0.13543")
    steps = [mp.mpf(v) for v in ("0", "0.01", "0.03", "0.07")]
    with mp.workdps(20):
        x = mp.mpf("0.13")  # Newton's steps on z(x) = 1, z the integral of dx / net

        def reached(x):
            return mp.quad(lambda y: 1 / net(y), [*steps, x], maxdegree=5) * law.law[0] / k_ref

        for _ in range(9):
            off = reached(x) - 1
            x = min(x - off * net(x) * k_ref / law.law[0], mp.mpf("0.4"))
        claim("A49: the extent at the outlet", abs(reached(x) - 1) < 1e-12, reached(x))
        whole = reached(mp.mpf("0.9"))
    claim("A49: the ignition is less than 0.1 % beyond the outlet", 1 < whole < 1.001, whole)
    claim("A49: the ignited outlet of the grid is wrong by more than 0.7 of the CO", end - x > 0.7)
    return {
        "why": "a grid's false ignition: rounding stops the solve at 1 mol/s, not at 0.001 mol/s",
        "feed": {"CO": 1.0, "H2O": 3.0}, "T_in": 500.0, "P": 1e5, "V_m3": 1.0,
        "law": [0.13375, 3e5, 500.0], "orders": SHIFT_ORDERS, "elements": 4,
        "equilibrium_extent": s(end), "equilibrium_temperature_K": s(t),
        "reverse_flow_mol_s": round(back), "largest_g_over_RT": round(largest, 1),
        "one_ulp_moves_the_last_row_by": {"H": f"{by_h:.1e}", "g": f"{by_g:.1e}"},
        "A49": {"size": 1e-3, "k_ref": 0.13543, "z_at_extent_0.9": round(float(whole), 6),
                "extent_exact_over_size": mp.nstr(x, 9)},
    }  # fmt: skip


def _radau():
    """The inverse of the collocation matrix of `std.pfr` (X13-spec 3.3), at 50 digits."""
    root = mp.sqrt(mp.mpf("0.06"))
    c = [mp.mpf("0.4") - root, mp.mpf("0.4") + root, mp.mpf(1)]
    powers = mp.matrix(3, 3)
    integrals = mp.matrix(3, 3)
    for i, j in itertools.product(range(3), repeat=2):
        powers[i, j], integrals[i, j] = c[i] ** j, c[i] ** (j + 1) / (j + 1)
    return powers * integrals**-1


class Grid:
    """A plug flow of `tank`'s rate on N elements whose last one alone is ignited (ruling 13)."""

    def __init__(self, name, sharp, tank, elements):
        self.name = f"{name}, N = {elements}"
        self.sharp, self.tank, self.h, self.w = sharp, tank, 1.0 / elements, _radau()
        self.plain = np.array(self.w.tolist(), dtype=float)
        self.before = 0.0
        for _ in range(elements - 1):
            self.before = self.cold(self.before)

    @staticmethod
    def net(tank, x):
        forward, back = tank.terms([x])[0]
        return forward - back

    def cold(self, x):
        """The end of an element that begins at `x`, by Newton's steps from there (binary64)."""
        y = np.full(3, x)
        for _ in range(80):
            r = np.array([self.net(self.tank, v) for v in y])
            up = np.array([self.net(self.tank, v + 1e-7) for v in y])
            move = np.linalg.solve(self.plain - self.h * np.diag((up - r) / 1e-7),
                                   self.h * r - self.plain @ (y - x))  # fmt: skip
            y = y + move
            if abs(move).max() < 1e-13:
                return float(y[2])
        raise SystemExit("x13_ignition: an element before the last has no unignited solution")

    def ignited(self, end, table):
        """The outlets of every solution of the last element whose stage 3 is at the equilibrium
        `end`. A stage is there within 1e-6 (hot), or below the extent from which its rate exceeds
        what the scheme can carry, 20 of the amount left (cold). Stages 1 and 2 give four cases."""
        w, h, x, (at, rate) = self.plain, self.h, self.before, table
        left = float(end) - x
        most = at[np.argmax(h * rate > 20.0 * left)]
        y = np.linspace(x, most, 4001) - x
        carried = h * np.interp(x + y, at, rate)
        claim(f"{self.name}: no solution with stage 2 alone cold",
              ((w[1, 0] + w[1, 2]) * left + w[1, 1] * y < 0.0).all())  # fmt: skip
        second = (carried - w[0, 0] * y - w[0, 2] * left) / w[0, 1]  # stages 1 and 2 cold: row 1
        off = w[1, 0] * y + w[1, 1] * second + w[1, 2] * left - h * np.interp(x + second, at, rate)
        inside = (second >= 0.0) & (second <= y[-1])
        claim(f"{self.name}: none with stages 1 and 2 cold",
              not (inside[1:] & inside[:-1] & (off[1:] * off[:-1] <= 0.0)).any())  # fmt: skip
        off = w[0, 0] * y + (w[0, 1] + w[0, 2]) * left - carried
        turns = np.flatnonzero(off[1:] * off[:-1] <= 0.0)
        claim(f"{self.name}: one with stage 1 alone cold", len(turns) == 1, turns)
        return [self.solved(end, None), self.solved(end, x + float(y[turns[0]]))]

    def solved(self, end, first):
        """Xi at stage 3 at 50 digits; stage 1 is at `end`, or cold and near `first`."""
        w, h, x = self.w, mp.mpf(self.h), mp.mpf(self.before)
        size = mp.mpf(10) ** -20
        slope = (self.net(self.sharp, end + size) - self.net(self.sharp, end - size)) / (2 * size)
        y = [end if first is None else mp.mpf(first), end, end]

        def off(i, v):
            z = [v if j == i else y[j] for j in range(3)]
            return sum(w[i, j] * (z[j] - x) for j in range(3)) - h * self.net(self.sharp, v)

        for _ in range(12):
            moved = 0
            for i in range(3):
                if i == 0 and first is not None:
                    new = mp.findroot(lambda v: off(0, v), (y[0], y[0] + mp.mpf("1e-5")), tol=1e-50)
                else:
                    new = y[i] + off(i, y[i]) / (h * slope)
                moved, y[i] = max(moved, abs(new - y[i])), new
            if moved < 1e-28:
                return y[2]
        raise SystemExit("x13_ignition: the last element is not solved")


def _ends(outlets):
    """(eps, order) of X13-spec 3.3 for each choice of one outlet per grid."""
    found = []
    for own, twice, fourth in itertools.product(*outlets):
        order = mp.log(abs(own - twice) / abs(twice - fourth), 2)
        found.append((float(4 * abs(own - fourth) / 3), float(order)))
    return found


def false_outlets():
    """Ruling 13: a grid that ignites in its last element has two ignited outlets. The two
    reactors of A36 and A49, and one whose order can reach 1."""
    cases = {
        "A36": (0.13375, 3e5, True, 4), "A49": (0.13543, 3e5, False, 4),
        "above_1": (0.1548828417794809, 2.6e5, True, 2),
    }  # fmt: skip
    out = {}
    for name, (k_ref, e_a, ideal, elements) in cases.items():
        law = reaction(SHIFT, k_ref, e_a, 500.0, SHIFT_ORDERS)
        given = (tuple(SHIFT), {"CO": 1.0, "H2O": 3.0}, 500.0, 1e5, 1.0, [law])
        sharp, tank = pair(*given, ideal=ideal)
        end = mp.findroot(functools.partial(Grid.net, sharp), (mp.mpf("0.93"), mp.mpf("0.94")),
                          solver="anderson", tol=1e-60)  # fmt: skip
        at = np.linspace(0.0, 0.4, 4001)
        table = at, np.array([Grid.net(tank, float(x)) for x in at])
        grids = [elements * m for m in (1, 2, 4)]
        outlets = [Grid(name, sharp, tank, n).ignited(end, table) for n in grids]
        ends, limit = _ends(outlets), 1e-6 * float(end)
        most = max(order for _, order in ends)
        passed = sum(e < limit and o >= 1.0 for e, o in ends)
        if name == "above_1":
            claim("260 kJ/mol: one of the eight ends passes both rules", passed == 1, ends)
        else:
            claim(f"{name}: eps passes at each of the eight ends", max(ends)[0] < limit)
            claim(f"{name}: the order is below 1 at each of the eight ends", most < 1.0, most)
        out[name] = {
            "law": [k_ref, e_a, 500.0], "face": "ideal" if ideal else "cubic.pr-v1",
            "equilibrium_extent": s(end, 20), "limit": f"{limit:.4e}",
            "outlets": {str(n): [mp.nstr(x, 15) for x in two]
                        for n, two in zip(grids, outlets, strict=True)},
            "ends_eps_order": [[f"{e:.4e}", f"{o:.4f}"] for e, o in ends],
        }  # fmt: skip
    return out


class Loop(Tank):
    """A tank with a separator behind it that returns the part `split` of each component at `back`
    K; xi is the tank's extent, and the feed is that of the loop."""

    def __init__(self, *given, split, back, **more):
        super().__init__(*given, **more)
        self.split, self.back = [self.num.num(split[c]) for c in self.species], back
        self.fed = self.heat

    def amounts(self, xi):
        return [n / (1 - f) for n, f in zip(super().amounts(xi), self.split, strict=True)]

    def temperature(self, xi):
        returned = [f * n for f, n in zip(self.split, self.amounts(xi), strict=True)]
        self.heat = self.fed + self.face.enthalpy(self.num.num(self.back), self.p, returned)
        return super().temperature(xi)


def recycles():
    """Ruling 12: KC6 fed at 560 and 600 K, whose state a recycle of its own outlet keeps, what the
    second start of X13-WO7 marches instead, and RC1, a recycle of another composition."""
    law, out = reaction(SHIFT, 4.2, 7e4, 680.0, SHIFT_ORDERS), {}
    for t in (560.0, 600.0):
        sharp, tank = pair(tuple(FEED), FEED, t, 1e5, 0.9, [law])
        claim(f"KC6 fed at {t} K: one steady state", len(crossings(tank, 1.0)) == 1)
        found = settle(tank, [0.0])
        x = exact(sharp, [mp.mpf(found[0][0])])
        agrees(f"KC6 fed at {t} K", found, x, tank)
        out[f"KC6_fed_at_{t:.0f}_K"] = state(sharp, x)
        # 2.2: the feed, its recycle, both once more; 2.0: a tear on the mixed inlet (ruling 13)
        for times in (2.2, 2.0):
            more = {c: times * n for c, n in FEED.items()}
            cold = settle(Tank(tuple(FEED), more, t, 1e5, 0.9, [law], num=FL), [0.0])
            name = f"march_with_{times}_times_the_feed"
            out[f"KC6_fed_at_{t:.0f}_K"][name] = round(cold[0][0], 6)
            claim(f"KC6 at 560 K: with {times} times the feed the march ends below a tenth of the"
                  " CO", t > 560.0 or cold[0][0] < 0.1, cold[0])  # fmt: skip
    given = (tuple(FEED), FEED, 570.0, 1e5, 0.9, [law])
    how = {"split": {"CO": 0.3, "H2O": 0.3, "CO2": 0.05, "H2": 0.05}, "back": 570.0}
    sharp, tank = Loop(*given, **how), Loop(*given, **how, num=FL)
    held = crossings(tank, 1.0)
    claim("RC1: one steady state", len(held) == 1, held)
    x = exact(sharp, [mp.mpf(sum(held[0])) / 2])
    alone = settle(Tank(*given, num=FL), [0.0])[0][0]
    claim("RC1: the state is not that of the tank alone", abs(alone - x[0]) > 1e-3, alone)
    out["RC1"] = {"T_in": 570.0, **how, **state(sharp, x), "alone": round(alone, 6)}
    return out


def three_states():
    """KC3 again: which of its three states a march reaches from where."""
    law = reaction(SHIFT, 4.0, 1.2e5, 640.0, {"CO": 1}, reversible=False)
    tank = Tank(tuple(SHIFT), {"CO": 1.0, "H2O": 3.0}, 500.0, 1e5, 1.0, [law], num=FL)
    roots = (1.864642852414698843e-3, 0.5075284275484798, 0.9698989626619964)
    ends = {}
    for start, want in ((0.0, 0), (0.49, 0), (0.53, 2), (0.97, 2)):
        xi, how, _ = settle(tank, [start])
        claim(f"KC3: a march from {start} ends at state {want + 1}",
              how == "steady" and abs(xi[0] - roots[want]) < 1e-8, f"{how} {xi}")  # fmt: skip
        ends[str(start)] = want + 1
    return ends


def sweep(seed=20261225, count=150):
    """One reaction, adiabatic, random: the march from 0 ends at the first root of f."""
    draw, seen = random.Random(seed), {"steady": 0, "domain": 0, "several_states": 0, "most": 0}
    while seen["steady"] + seen["domain"] < count:
        e_a, t = draw.choice((7e4, 1.2e5, 2e5)), draw.uniform(480.0, 640.0)
        water, back = draw.choice((1.0, 1.7, 3.0)), draw.random() < 0.5
        k_ref = 10.0 ** draw.uniform(-2.0, 3.0)
        law = reaction(SHIFT, k_ref, e_a, 640.0, SHIFT_ORDERS if back else {"CO": 1}, back)
        tank = Tank(tuple(SHIFT), {"CO": 1.0, "H2O": water}, t, 1e5, 1.0, [law], num=FL)
        name = f"{(e_a, t, water, back, k_ref)}"
        held, (xi, how, steps) = crossings(tank, 1.0), settle(tank, [0.0])
        if how == "domain":  # the only states of these tanks lie above 1000 K
            claim(f"sweep: no root below 1000 K where the march ends `domain`: {name}", not held)
        else:
            low, high = held[0]
            claim(f"sweep: the first root: {name}", how == "steady" and low <= xi[0] <= high
                  + 1e-9, f"{how} {xi} {held}")  # fmt: skip
            seen["several_states"] += len(held) > 1
            seen["most"] = max(seen["most"], steps)
        CLAIMS.pop()
        seen[how] += 1
    claim(f"sweep: {count} random tanks end at the first root, or `domain` where none exists", True)
    claim("sweep: at least 30 of them have several steady states", seen["several_states"] >= 30)
    return {"seed": seed, "tanks": count, **seen}


def build():
    doc = {
        "what": "reference states and claims for X13-rulings.md, rulings 2, 7, 11, 12 and 13",
        "generator": "docs/derivations/scripts/x13_ignition.py",
        "KC6": ignited(), "KC7": two_reactions(), "KC8": exhausted(),
        "PF6": long_path(), "KC2": near_equilibrium(), "KC3_marches": three_states(),
        "PF5": false_ignition(), "false_outlets": false_outlets(), "recycles": recycles(),
        "sweep": sweep(),
    }  # fmt: skip
    return json.dumps({**doc, "claims": CLAIMS}, indent=1) + "\n"


def main():
    text = build()
    if "--check" in sys.argv[1:]:
        same = OUT.exists() and OUT.read_text("utf-8") == text
        print(f"x13_ignition: {'OK' if same else 'STALE'} ({len(CLAIMS)} claims)")
        return 0 if same else 1
    OUT.write_text(text, "utf-8")
    print(f"x13_ignition: wrote {OUT.name} ({len(CLAIMS)} claims)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
