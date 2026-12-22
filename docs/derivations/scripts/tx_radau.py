"""Radau IIA collocation in decimal arithmetic: the high-order reference of `tx_reference.py`.

Integrates M dv/dt = F(t, v) with M = diag(1 on the first nd rows, 0 elsewhere), s stages, order
2s - 1 for the differential and (index 1, stiffly accurate) the algebraic columns alike (Hairer and
Wanner, Solving ODEs II, IV.5 and VI.1). Steps come from a prescribed mesh, not from an error
estimate: the error bound is the difference of two runs with different s and mesh (`tx_reference`).
An event is located by solving for the step length whose end point has g = 0, so its accuracy is
the integrator's own and no interpolant enters.
"""

from __future__ import annotations

from collections.abc import Callable
from decimal import Decimal, getcontext
from fractions import Fraction
from typing import Any

from tx_cases import Case, Event, Ops

PREC = 40
getcontext().prec = PREC
OPS = Ops(n=Decimal, exp=Decimal.exp)
ZERO, ONE = Decimal(0), Decimal(1)
NEWTON = Decimal("1e-30")  # update, relative to the case's scales
MASK = Decimal("1e-24")  # |g| below this at a segment's start is the event just taken
FD = Decimal("1e-20")


def solve(a: list[list[Decimal]], b: list[Decimal]) -> list[Decimal]:
    """Gaussian elimination with partial pivoting; `a` and `b` are overwritten."""
    n = len(b)
    for k in range(n):
        p = max(range(k, n), key=lambda i: abs(a[i][k]))
        if p != k:
            a[k], a[p], b[k], b[p] = a[p], a[k], b[p], b[k]
        row, piv = a[k], a[k][k]
        for i in range(k + 1, n):
            ri = a[i]
            if ri[k]:
                f = ri[k] / piv
                for j in range(k + 1, n):
                    if row[j]:
                        ri[j] -= f * row[j]
                b[i] -= f * b[k]
    for k in range(n - 1, -1, -1):
        row = a[k]
        b[k] = (b[k] - sum((row[j] * b[j] for j in range(k + 1, n)), ZERO)) / row[k]
    return b


def radau_tableau(s: int) -> tuple[list[Decimal], list[list[Decimal]]]:
    """Nodes: the roots of d^(s-1)/dx^(s-1) [x^(s-1) (x-1)^s]; A from the collocation conditions."""
    poly = [Fraction(1)]
    for _ in range(s):  # (x - 1)^s, ascending coefficients
        poly = [
            (poly[i - 1] if i else Fraction(0)) - (poly[i] if i < len(poly) else Fraction(0))
            for i in range(len(poly) + 1)
        ]
    poly = [Fraction(0)] * (s - 1) + poly
    for _ in range(s - 1):
        poly = [i * c for i, c in enumerate(poly)][1:]
    coeffs = [Decimal(c.numerator) / Decimal(c.denominator) for c in poly]

    def val(x: Decimal) -> Decimal:
        out = ZERO
        for c in reversed(coeffs):
            out = out * x + c
        return out

    nodes, grid = [], [Decimal(i) / 4000 for i in range(4000)]
    for lo, hi in zip(grid, grid[1:] + [Decimal("0.99999")], strict=True):
        if val(lo) * val(hi) < 0:
            for _ in range(140):
                mid = (lo + hi) / 2
                if val(lo) * val(mid) <= 0:
                    hi = mid
                else:
                    lo = mid
            nodes.append((lo + hi) / 2)
    nodes.append(ONE)
    if len(nodes) != s:
        raise SystemExit(f"radau_tableau({s}): found {len(nodes)} nodes")
    vander = [[c**k for c in nodes] for k in range(s)]
    a = []
    for c in nodes:
        rhs = [c ** (k + 1) / (k + 1) for k in range(s)]
        a.append(solve([list(r) for r in vander], rhs))
    return nodes, a


_TABLEAUX: dict[int, tuple[list[Decimal], list[list[Decimal]]]] = {}


def tableau(s: int) -> tuple[list[Decimal], list[list[Decimal]]]:
    if s not in _TABLEAUX:
        _TABLEAUX[s] = radau_tableau(s)
    return _TABLEAUX[s]


class Problem:
    def __init__(self, case: Case) -> None:
        self.case, self.n, self.nd = case, len(case.columns), case.nd
        self.scale = [Decimal(case.scales[c]) for c in case.columns]

    def f(self, t: Decimal, v: list[Decimal], reg: dict[str, int]) -> list[Decimal]:
        return self.case.rows(OPS, t, v, reg)

    def jac(
        self, t: Decimal, v: list[Decimal], reg: dict[str, int], f0: list[Decimal]
    ) -> list[list[Decimal]]:
        cols = []
        for j in range(self.n):
            w = list(v)
            w[j] += FD * self.scale[j]
            f1 = self.f(t, w, reg)
            cols.append([(p - q) / (FD * self.scale[j]) for p, q in zip(f1, f0, strict=True)])
        return [[cols[j][i] for j in range(self.n)] for i in range(self.n)]

    def consistent(self, t: Decimal, v: list[Decimal], reg: dict[str, int]) -> list[Decimal]:
        """Solve the algebraic rows for the algebraic columns at fixed differential columns."""
        v, nd = list(v), self.nd
        if nd == self.n:
            return v
        for _ in range(60):
            f0 = self.f(t, v, reg)
            jac = self.jac(t, v, reg, f0)
            dz = solve([r[nd:] for r in jac[nd:]], [-x for x in f0[nd:]])
            for i, d in enumerate(dz):
                v[nd + i] += d
            if max(abs(d) / self.scale[nd + i] for i, d in enumerate(dz)) < NEWTON:
                return v
        raise SystemExit(f"{self.case.id}: no consistent point at t = {t}")

    def step(
        self, s: int, t: Decimal, h: Decimal, v: list[Decimal], reg: dict[str, int]
    ) -> list[Decimal]:
        c, a = tableau(s)
        n, nd = self.n, self.nd
        slope = self.f(t, v, reg)[:nd]
        stages = [[*(x + ci * h * y for x, y in zip(v, slope, strict=False)), *v[nd:]] for ci in c]
        last = Decimal(10)
        for it in range(80):
            fs, js, back = [], [], []
            for i in range(s):
                fi = self.f(t + c[i] * h, stages[i], reg)
                ji = self.jac(t + c[i] * h, stages[i], reg, fi)
                # eliminate the stage's algebraic columns: dz = e - b dx
                gz = [r[nd:] for r in ji[nd:]]
                e = solve([list(r) for r in gz], fi[nd:]) if nd < n else []
                b = (
                    [solve([list(r) for r in gz], [r[q] for r in ji[nd:]]) for q in range(nd)]
                    if nd < n
                    else []
                )
                fs.append(
                    [
                        fi[r] - sum((ji[r][nd + k] * e[k] for k in range(n - nd)), ZERO)
                        for r in range(nd)
                    ]
                )
                js.append(
                    [
                        [
                            ji[r][q] - sum((ji[r][nd + k] * b[q][k] for k in range(n - nd)), ZERO)
                            for q in range(nd)
                        ]
                        for r in range(nd)
                    ]
                )
                back.append((e, b))
            mat, rhs = [], []
            for i in range(s):
                for r in range(nd):
                    row = [ZERO] * (s * nd)
                    for j in range(s):
                        w = h * a[i][j] / self.scale[r]
                        for q in range(nd):
                            row[j * nd + q] = -w * js[j][r][q] * self.scale[q]
                    row[i * nd + r] += ONE
                    mat.append(row)
                    rhs.append(
                        (
                            v[r]
                            + h * sum((a[i][j] * fs[j][r] for j in range(s)), ZERO)
                            - stages[i][r]
                        )
                        / self.scale[r]
                    )
            dx = solve(mat, rhs)
            full = []
            for i in range(s):
                part = [dx[i * nd + q] * self.scale[q] for q in range(nd)]
                e, b = back[i]
                part += [
                    -e[k] - sum((b[q][k] * part[q] for q in range(nd)), ZERO) for k in range(n - nd)
                ]
                full.append(part)
            size = max(abs(x) / w for part in full for x, w in zip(part, self.scale, strict=True))
            damp = 5 / size if it < 5 and size > 5 else ONE
            for i in range(s):
                for q in range(n):
                    stages[i][q] += damp * full[i][q]
            if size < NEWTON or (size < Decimal("1e-26") and size >= last):
                return stages[-1]
            last = size
        raise SystemExit(f"{self.case.id}: collocation Newton failed at t = {t}, h = {h}, {size}")


Mesh = Callable[[str, dict[str, int]], tuple[str, str, str]]


def run(
    case: Case,
    v0: list[Decimal],
    s: int,
    mesh: Mesh,
    restart: Callable[[Problem, Decimal, list[Decimal], dict[str, int], str], list[Decimal]],
    extra: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Integrate `case` over its grid. `mesh(event id, reg)` gives (h0, growth, h_max) of the
    segment that event opens; `restart` maps the state across an event (its re-initialisation)."""
    pb = Problem(case)
    reg = dict(case.reg0)
    t, v = ZERO, pb.consistent(ZERO, v0, reg)
    stops = sorted(
        {Decimal(x) for x in (*case.grid, *extra)} | {Decimal(b) for b, _ in case.breaks}
    )
    breaks = {Decimal(b): assign for b, assign in case.breaks}
    out: dict[str, Any] = {"grid": {}, "events": [], "steps": 0}
    h0, growth, h_max = (Decimal(x) for x in mesh("start", reg))
    h, masked = h0, set()

    def active(e: Event) -> bool:
        return all(reg[k] == w for k, w in e.when.items())

    def g(e: Event, tt: Decimal, vv: list[Decimal]) -> Decimal:
        val = case.g(OPS, tt, vv, reg, e.id)  # type: ignore[misc]
        return val if e.direction == "rising" else -val

    for stop in stops:
        while t < stop:
            hh = min(h, stop - t)
            if stop - t - hh < h / 100:
                hh = stop - t
            new = pb.step(s, t, hh, v, reg)
            hit = None
            for e in case.events:
                if not active(e):
                    continue
                before, after = g(e, t, v), g(e, t + hh, new)
                if e.id in masked and abs(before) < MASK:
                    if e.assign and after > 0:
                        raise SystemExit(
                            f"{case.id}: {e.id} is violated right after t = {t}: sliding"
                        )
                    continue
                if before < 0 <= after:
                    lo, hi, glo, ghi = ZERO, hh, before, after
                    side = 0
                    for _ in range(200):  # Illinois on the step length
                        mid = hi - ghi * (hi - lo) / (ghi - glo)
                        vm = pb.step(s, t, mid, v, reg)
                        gm = g(e, t + mid, vm)
                        if abs(gm) < Decimal("1e-28") or hi - lo < Decimal("1e-30") * (t + hh):
                            break
                        if gm < 0:
                            lo, glo = mid, gm
                            ghi = ghi / 2 if side == 1 else ghi
                            side = 1
                        else:
                            hi, ghi = mid, gm
                            glo = glo / 2 if side == -1 else glo
                            side = -1
                    if hit is None or mid < hit[1]:
                        hit = (e, mid, vm)
            out["steps"] += 1
            if hit is None:
                t, v = t + hh, new
                h = min(h * growth, h_max)
                continue
            e, dh, vm = hit
            rate = pb.f(t + dh, vm, reg)
            t += dh
            before_state = dict(zip(case.columns, vm, strict=True))
            old = dict(reg)
            reg |= e.assign
            v = restart(pb, t, vm, reg, e.id)
            out["events"].append(
                {
                    "id": e.id,
                    "t": t,
                    "before": before_state,
                    "reg_before": old,
                    "rate": rate,
                    "after": dict(zip(case.columns, v, strict=True)),
                    "reg": dict(reg),
                }
            )
            if e.assign:
                h0, growth, h_max = (Decimal(x) for x in mesh(e.id, reg))
                h = h0
            masked = {x.id for x in case.events}
        out["grid"][stop] = list(v)
        if stop in breaks and stop < stops[-1]:
            reg |= breaks[stop]
            v = pb.consistent(t, v, reg)
            h0, growth, h_max = (Decimal(x) for x in mesh("break", reg))
            h = h0
    out["reg"] = reg
    return out
