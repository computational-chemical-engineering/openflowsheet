"""X27, DC2: a falsifier of the repaired projection (claims 2 to 4 of section 5.2), of the opening
rule (5.3) and of the refusals of `X27-external-models.md` at commit 611eee7f6.

The projection under test is `fix1.py`'s; the reference for claim 3 is in rationals and is this
file's own. The Newton parts use the package's `solve_newton`. The verdict is in
`docs/reviews/X27-DC2.md`; the labels there are this output's. About 30 s, one thread:

    PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 python docs/design/prototypes/x27/dc2_check.py
"""

from __future__ import annotations

import sys
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path

import numpy as np
import scipy.sparse as sp

sys.path.insert(0, str(Path(__file__).parent))
import dc1_check as dc1  # noqa: E402
import fix1  # noqa: E402

from openflowsheet.numerics.newton import Evaluation, Problem, solve_newton  # noqa: E402
from openflowsheet.numerics.scaling import Scaling  # noqa: E402
from openflowsheet.numerics.solve_record import Trace  # noqa: E402

FLOW_TOL, DUST, C = 3.1e-8, 1e-13, 6
TAU = 10 * 1e-6 * 4.12  # the row tolerance at eps 1e-6 and a nominal flow of 4.12 mol/s
SETS = {name: np.array(rows, float) for name, rows in dc1.SETS.items()}
A5 = dc1.A5


def say(name, text):
    print(f"{name:<4} {text}", flush=True)


# -- claim 2 ------------------------------------------------------------------------------------


def closure():
    """A sum dp - A dn for df of any size, sign and cancellation, several components absent."""
    for scale in (1e-3, 1.0, 1e3, 1e5):
        for tiny in (False, True):
            rng, flows, other, count, over = np.random.default_rng(1), 0.0, 0.0, 0, 0
            for a in SETS.values():
                c = a.shape[1]
                for _ in range(700):
                    f = scale * 10.0 ** rng.choice([0, 0, -3, -6, -9, -12, -12.9], (2, c))
                    f *= rng.uniform(0.2, 1, (2, c)) * (rng.random(c) > 0.4)
                    f *= rng.random((2, c)) > 0.2
                    if f.sum() < 0.2 * scale:
                        continue
                    f = fix1.clean(f)
                    _, w = fix1.project(a, f, a @ (f.sum(0) * (1 + 1e-6 * rng.uniform(-1, 1, c))))
                    df = rng.normal(size=(2, c, c + 2)) * (rng.random((2, c, c + 2)) > 0.3)
                    if tiny:
                        df *= 10.0 ** rng.choice([0, -3, -6, -9, -12, -15, -20], (1, c, c + 2))
                    cancels = rng.random((c, c + 2)) > 0.7
                    df[1][cancels] = -df[0][cancels]
                    df[:, :, c:] *= np.array([scale / 300, scale / 1e5])
                    db = np.hstack([a, np.zeros((len(a), 2))])
                    typical = np.r_[np.full(c, 0.1 * f.sum()), 300.0, 1e5]
                    dp = fix1.d_project(a, f, w, df, db, typical)
                    gap = np.abs(a @ dp.sum(0) - db).max(0)
                    flows = max(flows, gap[:c].max())
                    other = max(other, (gap * typical)[c:].max() / scale)
                    count, over = count + c, over + int((gap[:c] > 1e-12).sum())
            say(
                "2a",
                f"flow {scale:g} mol/s, df {'down to 1e-20' if tiny else 'of order 1'}: a flow "
                f"column open by at most {flows:.1e} per mol/s ({over} of {count} above 1e-12), a "
                f"T or P column by {other:.1e} of the flow per typical step",
            )
    a, flow = SETS["CHO: H2 CO CO2 H2O CH4"], np.array([[0, 0, 1.0, 0, 0], np.zeros(5)])
    worst = 0.0
    for size in 10.0 ** np.arange(-22, 1, 0.02):  # CO enters CO2 and the model lets out `size`
        df = np.zeros((2, 5, 5))
        df[1, 1, 1] = size
        dp = fix1.d_project(a, flow, np.ones(5), df, a, np.full(5, 0.1))
        worst = max(worst, np.abs(a @ dp.sum(0) - a)[:, 1].max())
    say("2b", f"CO enters CO2, the model lets out 1e-22 to 1 of it: column open by {worst:.1e}")
    for typical in (0.1, 0.0):
        df[1, 1, 1] = 1.001
        dp = fix1.d_project(a, flow, np.ones(5), df, a, np.full(5, typical))[:, 1, 1]
        say("2c", f"CO enters into outlet 2, typical {typical}: dp of CO by outlet {dp.tolist()}")
        made = np.zeros((2, 5, 6))  # a parameter makes CO and H2O, both absent, from CO2 and H2
        made[0, :, 5] = np.array([-1, 1.001, -1, 1, 0]) * 0.1
        f = np.array([[0.5, 0, 1.0, 0, 0], np.zeros(5)])
        db, size = np.hstack([a, np.zeros((3, 1))]), np.r_[np.full(5, 0.1), typical]
        dp = fix1.d_project(a, f, np.ones(5), made, db, size)[0, :, 5]
        say("2d", f"a parameter makes CO, its typical {typical}: dp of outlet 1 {dp}")


# -- claim 3 ------------------------------------------------------------------------------------


def solved(m, right):
    """A solution of m x = right in rationals, or None."""
    n, k, pivots = len(right), 0, []
    m = [[*row, right[i]] for i, row in enumerate(m)]
    for col in range(n):
        at = next((i for i in range(k, n) if m[i][col] != 0), None)
        if at is None:
            continue
        m[k], m[at] = m[at], m[k]
        m[k] = [v / m[k][col] for v in m[k]]
        for i in range(n):
            if i != k and m[i][col] != 0:
                m[i] = [x - m[i][col] * y for x, y in zip(m[i], m[k], strict=True)]
        pivots.append(col)
        k += 1
    if any(m[i][n] != 0 for i in range(k, n)):
        return None
    x = [Q(0)] * n
    for i, col in enumerate(pivots):
        x[col] = m[i][n]
    return x


def exact_p(a, f, b):
    r, c = range(len(a)), range(len(a[0]))
    flow = [sum(row[k] for row in f) for k in c]
    m = [[sum(a[i][k] * a[e][k] * flow[k] for k in c) for e in r] for i in r]
    x = solved(m, [b[i] - sum(a[i][k] * flow[k] for k in c) for i in r])
    return x and [[row[k] * (1 + sum(a[i][k] * x[i] for i in r)) for k in c] for row in f]


def one_sided():
    """dp where an absent component enters, against the rational quotient of p at h = 1e-60."""
    for trace in (1.0, 1e-4, 1e-8, 1e-12):
        rng, gaps, values, h = np.random.default_rng(1), [], [], Q(1, 10**60)
        for a in SETS.values():
            r, c = a.shape
            rows = [[Q(int(v)) for v in row] for row in a]
            null = np.linalg.svd(a)[2][r:].T
            for _ in range(250):
                flow = rng.uniform(0.1, 1, c) * (rng.random(c) > 0.5)
                flow *= np.where(rng.random(c) > 0.75, trace, 1.0)
                i = int(rng.integers(c))
                made = np.eye(c)[i] + null @ rng.normal(size=c - r)
                if flow.sum() < 0.1 or flow[i] > 0 or (made[flow == 0] < 0).any():
                    continue
                made = made * (1 + 1e-3 * rng.uniform(-1, 1, c))
                s = rng.uniform(0.05, 0.95, c)
                f, df = np.array([flow * s, flow * (1 - s)]), np.zeros((2, c, c))
                df[:, :, i] = made * s, made * (1 - s)
                if (fix1.clean(f) != f).any():
                    continue
                fq = [[Q(float(v)) for v in row] for row in f]
                dq = [[Q(float(v)) for v in row] for row in df[:, :, i]]
                lift = [1 + Q(float(v)) for v in 1e-6 * rng.uniform(-1, 1, c)]
                b = [sum(e[k] * (fq[0][k] + fq[1][k]) * lift[k] for k in range(c)) for e in rows]
                near = [
                    [x + h * y for x, y in zip(u, v, strict=True)]
                    for u, v in zip(fq, dq, strict=True)
                ]
                p0 = exact_p(rows, fq, b)
                p1 = exact_p(rows, near, [v + h * e[i] for v, e in zip(b, rows, strict=True)])
                if p0 is None or p1 is None:
                    continue
                true = [
                    [float((y - x) / h) for x, y in zip(u, v, strict=True)]
                    for u, v in zip(p0, p1, strict=True)
                ]
                p, w = fix1.project(a, f, np.array([float(v) for v in b]))
                dp = fix1.d_project(a, f, w, df, a, np.full(c, 0.1 * flow.sum()))[:, :, i]
                gaps.append(np.abs(dp - np.array(true)).max())
                values.append(np.abs(p - np.array(p0, float)).max())
        say(
            "3a",
            f"present traces {trace:g}: {len(gaps)} cases, p against rationals {max(values):.1e}, "
            f"dp against the one-sided quotient: largest {max(gaps):.1e}, median "
            f"{np.median(gaps):.1e}",
        )


def cleaned(a, f, w, df, db, typical=None):
    """`d_project` with the derivative of a cleaned flow cleaned as its value is."""
    size = 1.0 if typical is None else typical
    dust = (fix1.clean(f) == 0)[:, :, None] & (np.abs(df) * size <= 1e-10 * f.sum())
    return fix1.d_project(a, f, w, np.where(dust, 0.0, df), db, typical)


def heated(k0, rise, derivative):
    """One reactant, f_c = exp(-k), k = k0 exp(0.02 T), product 1 - f_c; the row T = `rise`."""
    a, b = np.ones((1, 2)), np.ones(1)

    def model(t):
        k = k0 * np.exp(0.02 * t)
        f, down = np.array([[np.exp(-k), 1 - np.exp(-k)]]), -np.exp(-k) * k * 0.02
        p, w = fix1.project(a, f, b)
        df = np.array([[[down], [-down]]])
        return p[0], derivative(a, f, w, df, np.zeros((1, 1)), np.array([300.0]))[0, :, 0]

    def jacobian(x):
        j = np.eye(3)
        j[1:, 0] = -model(x[0])[1]
        return sp.csc_matrix(j)

    names, rows = ("T", "c", "d"), ("row T", "row c", "row d")
    problem = Problem(
        names,
        rows,
        lambda x: Evaluation("ok", tuple(np.r_[x[0] - rise, x[1:] - model(x[0])[0]])),
        jacobian,
        Scaling(
            column=dict(zip(names, (300.0, 3.0, 3.0), strict=True)),
            row=dict(zip(rows, (300.0, 39.0, 39.0), strict=True)),
        ),
        dict(zip(rows, (1e-6, 4e-7, 4e-7), strict=True)),
        {"c": 0.0, "d": 0.0},
    )
    trace = Trace()
    found = solve_newton(problem, np.r_[0.0, model(0.0)[0]], dc1.POLICY, trace=trace)
    alphas = [round(float(e.alpha), 2) for e in trace.events if e.kind == "step_accepted"]
    return f"{found.outcome} {alphas}"


def dust():
    """A reactant that is converted to below 1e-13 of the flow: value 0, derivative not 0."""
    for rate in (30.0, 48.0, 100.0, 600.0, 1e5):
        text = []
        for derivative in (fix1.d_project, cleaned):
            dc1.project, dc1.d_project, ended = fix1.project, derivative, Counter()
            for seed in range(40):
                start = dc1.FEED * (1 + np.random.default_rng(seed).uniform(0, 0.5, C))
                problem, z, *_ = dc1.flowsheet(full=True, eps=0.0, rate=rate, start=start)
                ended[fix1.from_state(problem, z)[0].outcome] += 1
            text.append(str(dict(ended)))
        dc1.d_project = fix1.d_project
        say("3b", f"recycle, CO slip exp(-{rate:g}): {text[0]} | df cleaned too: {text[1]}")
    for k0, rise in ((31, 1), (100, 1), (100, -10), (3, 30), (10, 10), (10, -10)):
        say(
            "3c" if k0 > 30 else "3d",
            f"slip exp(-{k0}) = {np.exp(-k0):.0e}, T {rise:+d} K: "
            f"{heated(k0, rise, fix1.d_project)} | df cleaned too: {heated(k0, rise, cleaned)}",
        )
    blocked, by = 0, Counter()
    for seed in range(400):  # fix1's rough starts, its line F3
        r = np.random.default_rng(seed)
        o = {"strong": float(r.uniform(0, 6)), "purge": float(10 ** r.uniform(-2, -0.3))}
        problem, z, raw, _ = dc1.flowsheet(full=True, eps=1e-6, shake=5000 + seed, **o)
        found = fix1.from_state(problem, fix1.opened(z, raw))[0]
        blocked += found.outcome == "BOUND_BLOCKED"
        by.update(found.blocked_by)
    say("3e", f"fix1's 400 rough starts: {blocked} BOUND_BLOCKED, by {dict(by)} (r.0 is CO)")


# -- claim 4 and the opening rule ----------------------------------------------------------------


class Net:
    """Streams of six flows; units {name: (inlets, (retentate, permeate))}, the reactor of DC1;
    `back`: the (stream, share) that come back to the mixer, whose outlet is stream `m`."""

    def __init__(self, streams, units, back=()):
        self.units, self.back, self.feed = units, back, dc1.FEED.copy()
        self.at = {n: slice(i * C, (i + 1) * C) for i, n in enumerate(streams)}
        self.size = C * len(streams)

    def inlet(self, x, unit):
        return sum(x[self.at[k]] for k in self.units[unit][0])

    def answer(self, x, unit):
        n = self.inlet(x, unit)
        return fix1.project(A5, dc1.reactor(n, 0.0), A5 @ n)[0]

    def mixed(self, x):
        return self.feed + sum((q * x[self.at[k]] for k, q in self.back), np.zeros(C))

    def refused(self, x):
        flows = [self.inlet(x, u) for u in self.units]
        return any(n.sum() <= 0 or (dc1.reactor(n, 0.0) < -DUST * n.sum()).any() for n in flows)

    def values(self, x):
        rows = [x[self.at["m"]] - self.mixed(x)]
        for unit, (_, outlets) in self.units.items():
            rows += [x[self.at[k]] - p for k, p in zip(outlets, self.answer(x, unit), strict=True)]
        return np.concatenate(rows)

    def jacobian(self, x):
        one = np.eye(C)
        rows = [np.zeros((C, self.size))]
        rows[0][:, self.at["m"]] += one
        for k, q in self.back:
            rows[0][:, self.at[k]] -= q * one
        for unit, (inlets, outlets) in self.units.items():
            n = self.inlet(x, unit)
            df = np.array([dc1.reactor(n + 1e-30j * e, 0.0).imag / 1e-30 for e in one])
            f, df = dc1.reactor(n, 0.0), np.moveaxis(df, 0, 2)
            dp = fix1.d_project(A5, f, fix1.project(A5, f, A5 @ n)[1], df, A5)
            for k, block in zip(outlets, dp, strict=True):
                rows.append(np.zeros((C, self.size)))
                rows[-1][:, self.at[k]] += one
                for i in inlets:
                    rows[-1][:, self.at[i]] -= block
        return np.vstack(rows)

    def opened(self, x, order):
        x = x.copy()
        for unit in order:
            for k, p in zip(self.units[unit][1], self.answer(x, unit), strict=True):
                x[self.at[k]] = p
        return x

    def stored(self):
        """The solution at the present feed."""
        x = np.tile(self.feed, self.size // C)
        for _ in range(400):
            x[self.at["m"]] = self.mixed(x)
            x = self.opened(x, self.units)
        for _ in range(2):
            x = x - np.linalg.solve(self.jacobian(x), self.values(x))
        return np.maximum(x, 0.0)

    def open_by(self, x, unit):
        out = sum(x[self.at[k]] for k in self.units[unit][1])
        return float(np.abs(A5 @ (out - self.inlet(x, unit))).max())

    def solve(self, x):
        names = tuple(f"{s}.{k}" for s in self.at for k in range(C))
        rows = tuple(f"row {i}" for i in range(self.size))
        tol = {r: FLOW_TOL if i < C else TAU for i, r in enumerate(rows)}

        def residual(z):
            if self.refused(z):
                return Evaluation("invalid_trial_state", message="a negative flow")
            return Evaluation("ok", tuple(float(v) for v in self.values(z)))

        problem = Problem(
            names,
            rows,
            residual,
            lambda z: sp.csc_matrix(self.jacobian(z)),
            Scaling(column=dict.fromkeys(names, 3.0), row={r: 3 * tol[r] / FLOW_TOL for r in rows}),
            tol,
            dict.fromkeys(names, 0.0),
        )
        return fix1.from_state(problem, x)


SERIES = {"E1": (("m",), ("a", "u")), "E2": (("a",), ("b", "v"))}
NETS = {
    "E1 to E2, no recycle": Net("maubv", SERIES),
    "E1 to E2 in a recycle": Net("maubv", SERIES, (("b", 0.5),)),
    "E1 and E2 feed each other": Net("maubv", SERIES | {"E1": (("m", "v"), ("a", "u"))}),
    "E1 feeds itself": Net("mau", {"E1": (("m", "u"), ("a", "u"))}),
}


def opening():
    """A stored solution, the feed a little higher, the opening rule in either order."""
    for name, net in NETS.items():
        for change in (1e-7, 1e-6, 5e-6):
            net.feed, text = dc1.FEED.copy(), []
            start = net.stored()
            net.feed = dc1.FEED * (1 + change)
            start[net.at["m"]] = net.mixed(start)
            units = list(net.units)
            for order in [units, units[::-1]][: len(units)]:
                found, _, x = net.solve(net.opened(start, order))
                left = max(net.open_by(x, u) for u in units)
                text.append(f"{' '.join(order)}: {found.outcome} it {found.iterations}, {left:.1e}")
            say("4a", f"{name}, feed +{change:g}, opened in the order {' | '.join(text)} mol/s")


def product():
    """B at the end against B_0 prod(1 - alpha), from starts that leave B_0 open."""
    for name, net in NETS.items():
        net.feed = dc1.FEED.copy()
        star, ended, off, above, unfull, short = net.stored(), Counter(), 0.0, [], 0, 0
        for seed in range(100):
            r = np.random.default_rng(seed)
            x = star * (1 + 10 ** r.uniform(-7, 0) * r.uniform(-1, 1, star.size))
            if net.refused(x):
                continue
            x = net.opened(x, list(net.units)[::-1])
            if net.refused(x):
                continue
            first = {u: net.open_by(x, u) for u in net.units}
            found, alphas, x = net.solve(x)
            ended[found.outcome] += 1
            rest = np.prod([1 - a for a in alphas])
            off = max(off, *(abs(net.open_by(x, u) - rest * b) for u, b in first.items()))
            short += any(a < 1 for a in alphas)
            if found.converged:
                unfull += bool(alphas) and max(alphas) < 1
                left = max(net.open_by(x, u) for u in net.units)
                above += [(found.iterations, left)] if left > FLOW_TOL else []
        say(
            "4b",
            f"{name}: {dict(ended)}, {short} with a shortened step; off the product by {off:.1e}; "
            f"converged without a full step {unfull}; converged above 3.1e-8 (iterations, mol/s): "
            f"{[(i, float(f'{b:.1e}')) for i, b in above]}",
        )
    dc1.project, dc1.d_project, off, short, first = fix1.project, fix1.d_project, 0.0, 0, 0.0
    for seed in range(400):  # fix1's rough starts, the outlets as given
        r = np.random.default_rng(seed)
        o = {"strong": float(r.uniform(0, 6)), "purge": float(10 ** r.uniform(-2, -0.3))}
        problem, z, *_ = dc1.flowsheet(full=True, eps=1e-6, shake=5000 + seed, **o)
        _, alphas, x = fix1.from_state(problem, z)
        rest = np.prod([1 - a for a in alphas]) * fix1.balance(z)
        off, first = max(off, abs(fix1.balance(x) - rest)), max(first, fix1.balance(z))
        short += any(a < 1 for a in alphas)
    say(
        "4c",
        f"fix1's 400 rough starts, outlets as given, B_0 up to {first:.1f} mol/s, {short} with a "
        f"shortened step: off the product by {off:.1e}",
    )


# -- refusals and rank ---------------------------------------------------------------------------


def tests(a, f, n, floor=0.0):
    """The refusals of 5.2 at delta = 1e-5; `floor`: an absolute allowance, a share of the flow."""
    clean, b = fix1.clean(f).sum(0), a @ n
    size = np.maximum(np.abs(a) @ n, np.abs(a) @ clean)
    allowed = floor * f.sum() * np.abs(a).sum(1)
    p, w = fix1.project(a, f, b)
    why = []
    if (np.abs(b - a @ clean) > 1e-5 * size + allowed).any():
        why.append("defect")
    if (np.abs(w - 1) * clean > 0.1 * clean + floor * f.sum()).any():
        why.append("correction")
    if (np.abs(a @ p.sum(0) - b) > np.maximum(fix1.OPEN, 1e-14 * size) + allowed).any():
        why.append("open")
    return why


def refusals():
    """An exact model whose only carrier of an element is a trace: A sum f = A n to roundoff."""
    for total, trace, share in (
        (4.12, 1e-15, 0.0),
        (4.12, 2e-12, 0.02),
        (4.12, 2e-12, 0.15),
        (4.12, 1e-8, 4e-5),
        (1e4, 5e-10, 0.0),
    ):
        n = dc1.FEED * total / 4.12
        n[4] = trace
        f = dc1.reactor(n, 0.0, cut=np.where(np.arange(C) == 4, share, dc1.CUT))
        say(
            "5a",
            f"exact model, flow {total:g}, N2 {trace:g} mol/s, {share:g} of it permeates: refused "
            f"by {tests(A5, f, n)} | with an allowance of 4e-13 of the flow: "
            f"{tests(A5, f, n, 4 * DUST)}",
        )
    rng, old, new, count = np.random.default_rng(3), 0, 0, 0
    for a in SETS.values():
        for _ in range(2000):
            n = 10.0 ** rng.uniform(-18, 0, a.shape[1])
            n[rng.integers(n.size)] = 1.0
            s = 10.0 ** rng.uniform(-8, 0, n.size)
            f, count = np.array([n * (1 - s), n * s]), count + 1
            old, new = old + bool(tests(a, f, n)), new + bool(tests(a, f, n, 4 * DUST))
    say("5b", f"exact splitters, traces to 1e-18: {old} of {count} refused | with it: {new}")


def rank():
    for purge in (0.05, 0.0):
        problem, z, *_ = dc1.flowsheet(full=True, purge=purge)
        j = problem.jacobian(z).toarray()
        s = np.linalg.svd(j)[1]
        say(
            "6a",
            f"recycle, purge {purge}: rank of the 12 flow rows {np.linalg.matrix_rank(j[C:])}; the "
            f"whole matrix, smallest over largest singular value {s[-1] / s[0]:.1e}",
        )


if __name__ == "__main__":
    for check in (closure, one_sided, dust, opening, product, refusals, rank):
        check()
