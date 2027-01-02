"""X27, DC1: an independent falsifier of the four claims of section 5.2 of `X27-external-models.md`.

Nothing is imported from `recycle.py`. Exact parts are in rationals; the Newton parts use the
package's own `solve_newton`. One line per check; the verdict is in `docs/reviews/X27-DC1.md`.

    PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 python docs/design/prototypes/x27/dc1_check.py
"""

from __future__ import annotations

import hashlib
import itertools
import struct
import sys
from fractions import Fraction as Q

import numpy as np
import scipy.sparse as sp

from openflowsheet.numerics.newton import Evaluation, Problem, solve_newton
from openflowsheet.numerics.scaling import Scaling
from openflowsheet.numerics.solve_record import SolvePolicy, Trace
from openflowsheet.reaction.structure import echelon, exact_rows

RNG = np.random.default_rng(27)
FLOW_TOL = 3.1e-8
SETS = {  # conserved rows; the last two are null spaces of stated reactions (mixed signs)
    "CHO: H2 CO CO2 H2O CH4": [[0, 1, 1, 0, 1], [2, 0, 0, 2, 4], [0, 1, 2, 1, 0]],
    "CHONS: CO H2O CO2 H2 N2 H2S": [
        [1, 0, 1, 0, 0, 0],
        [0, 2, 0, 2, 0, 2],
        [1, 1, 2, 0, 0, 0],
        [0, 0, 0, 0, 2, 0],
        [0, 0, 0, 0, 0, 1],
    ],
    "CH: H2 C2H4 C3H6 C2H6": [[0, 2, 3, 2], [2, 4, 6, 6]],
    "shift only: CO H2O CO2 H2": [[1, 0, 0, 1], [0, 1, 0, 1], [0, 0, 1, -1]],
    "A+B=2C+D: A B C D": [[1, 0, 0, 1], [0, 1, 0, 1], [0, 0, 1, -2]],
}


def say(name, text):
    print(f"{name:<5} {text}", flush=True)


# -- the projection, in doubles as the note states it, and in rationals -------------------------


def correction(a, flow, right):
    """The scaled least-squares solution of (A diag F A^T) y = right, cut-off 1e-13."""
    m = (a * flow) @ a.T
    d = np.diag(m)
    s = np.sqrt(np.where(d > 0, d, 1.0))
    scaled = (right.T / s).T
    return (np.linalg.lstsq(m / np.outer(s, s), scaled, rcond=1e-13)[0].T / s).T


def project(a, f, b):
    lam = correction(a, f.sum(0), b - a @ f.sum(0))
    w = 1.0 + a.T @ lam
    return f * w, w


def d_project(a, f, w, df, db):
    """df: (m, C, k), db: (r, k)."""
    flow = f.sum(0)
    dlam = correction(a, flow, db - (a * w) @ df.sum(0))
    return w[None, :, None] * df + f[:, :, None] * (a.T @ dlam)[None]


def solve_q(m, right):
    """One solution of m y = right in rationals (free unknowns 0), or None when there is none."""
    n = len(m)
    rows = [[*m[i], right[i]] for i in range(n)]
    reduced, pivots = echelon(exact_rows(rows), range(n + 1))
    if n in pivots:
        return None
    y = [Q(0)] * n
    for row, p in zip(reduced, pivots, strict=True):
        y[p] = row[n]
    return y


def w_q(a, flow, b):
    r, c = len(a), len(flow)
    m = [[sum(a[i][k] * flow[k] * a[j][k] for k in range(c)) for j in range(r)] for i in range(r)]
    y = solve_q(m, [b[i] - sum(a[i][k] * flow[k] for k in range(c)) for i in range(r)])
    return y if y is None else [1 + sum(a[i][k] * y[i] for i in range(r)) for k in range(c)]


def small(low=-9, high=9):
    return Q(int(RNG.integers(low, high + 1)), int(RNG.integers(1, 8)))


def claim_1():
    # (a) exact: closure, and the derivative formula against an exact central difference
    worst, count = 0.0, 0
    for a in SETS.values():
        r, c = len(a), len(a[0])
        for _ in range(25):
            f = [[abs(small()) * Q(10) ** int(RNG.integers(-6, 1)) for _ in range(c)] for _ in "12"]
            flow = [x + y for x, y in zip(*f, strict=True)]
            if sum(x > 0 for x in flow) < c:
                continue
            b = [sum(a[i][k] * flow[k] * (1 + small() / 10**5) for k in range(c)) for i in range(r)]
            df, db = [[small() * flow[k] for k in range(c)] for _ in "12"], [small() for _ in b]
            w, t = w_q(a, flow, b), Q(1, 10**30)
            p = [x * y for x, y in zip(flow, w, strict=True)]
            assert all(sum(x * y for x, y in zip(a[i], p, strict=True)) == b[i] for i in range(r))

            def at(s, j, f=f, df=df, b=b, db=db, a=a):
                g = [[x + s * y for x, y in zip(*q, strict=True)] for q in zip(f, df, strict=True)]
                u = w_q(
                    a,
                    [x + y for x, y in zip(*g, strict=True)],
                    [x + s * y for x, y in zip(b, db, strict=False)],
                )
                return [x * y for x, y in zip(g[j], u, strict=True)]

            num = [
                [float((x - y) / (2 * t)) for x, y in zip(at(t, j), at(-t, j), strict=False)]
                for j in (0, 1)
            ]
            fl = np.array(f, float)
            out = d_project(
                np.array(a, float),
                fl,
                np.array(w, float),
                np.array(df, float)[:, :, None],
                np.array(db, float)[:, None],
            )[:, :, 0]
            worst = max(worst, np.max(np.abs(out - num)) / max(1.0, np.max(np.abs(num))))
            count += 1
    say(
        "1a",
        f"all components present: closure exact in {count} rational cases; "
        f"derivative formula against the exact quotient, largest relative gap {worst:.1e}",
    )

    # (b) smallest counterexample: an inert absent at u whose model derivative is off by eta
    a, f, eta = np.eye(2), np.array([[1.0, 0.0]]), 1e-3
    b = np.array([1.0, 0.0])
    _, w = project(a, f, b)
    df = np.array([[[1.0, 0.0], [0.0, 1.0 + eta]]])
    dp = d_project(a, f, w, df, np.eye(2))
    h = 1e-9
    p, _ = project(a, np.array([[1.0, h * (1 + eta)]]), np.array([1.0, h]))
    say(
        "1b",
        f"absent inert, dF/dn = {1 + eta}: A dp/dn = {dp[0, 1, 1]:.6f}, claimed 1; the true "
        f"one-sided derivative of p is {p[0, 1] / h:.6f}",
    )

    # (c) two rows dependent on what is present: CO2 alone carries C and O
    a = np.array(SETS["CHO: H2 CO CO2 H2O CH4"], float)
    f = np.array([[0.0, 0.0, 1.0, 0.0, 0.0]])
    dn = np.array([0.0, 1.0, 0.0, 0.0, 0.0])  # CO enters; the model passes 1 + eta of it on
    _, w = project(a, f, a @ f[0])
    dp = d_project(a, f, w, (1 + eta) * dn[None, :, None], (a @ dn)[:, None])[0, :, 0]
    say(
        "1c",
        f"only CO2 present, CO absent with dF error {eta:g}: A dp - A dn = "
        f"{np.round(a @ dp - a @ dn, 7).tolist()} (C, H, O)",
    )

    # (d) relative errors of f only, traces down to 1e-15: closure and the correction in doubles
    bad, big, rel = 0.0, 0.0, 0.0
    for a in SETS.values():
        a = np.array(a, float)
        for _ in range(4000):
            f = 10.0 ** RNG.choice([0, -5, -10, -12, -13, -14, -15], (2, a.shape[1]))
            f = f * RNG.uniform(0.2, 1, f.shape) * (RNG.random(a.shape[1]) > 0.2)
            if not f.any():
                continue
            b = a @ (f * (1 + 1e-6 * RNG.uniform(-1, 1, f.shape))).sum(0)
            p, w = project(a, f, b)
            size = np.abs(a) @ f.sum(0) + 1e-300
            bad = max(bad, np.max(np.abs(a @ p.sum(0) - b)))
            rel = max(rel, np.max(np.abs(a @ p.sum(0) - b) / size))
            big = max(big, np.max(np.abs(w - 1)[f.sum(0) > 0]))
    say(
        "1d",
        f"20000 cases, f with relative errors 1e-6, traces to 1e-15: closure {bad:.1e} mol/s "
        f"({rel:.1e} of the row's own flow at worst), largest |a.lambda| {big:.1e}",
    )

    # (e) the derivative below the cut-off: H2 trace among olefins
    a = np.array(SETS["CH: H2 C2H4 C3H6 C2H6"], float)
    for trace in (1e-10, 1e-12, 1e-14):
        f = np.array([[trace, 1.0, 0.5, 0.0]])
        _, w = project(a, f, a @ f[0])
        df = np.array([1 + eta, 0, 0, 0.0])[None, :, None]
        dp = d_project(a, f, w, df, a[:, :1])[0, :, 0]
        say(
            "1e",
            f"H2 {trace:g} among olefins, dF error {eta:g}: closure of dp "
            f"{np.max(np.abs(a @ dp - a[:, 0])):.1e}",
        )

    # (f) a defect of 1e-6 in H alone: the trace takes it, or the range test must see it
    for trace in (1e-3, 1e-4, 1e-5, 1e-12, 1e-14, 0.0):
        f = np.array([[trace, 1.0, 0.5, 0.0]])
        b = a @ f[0] * (1 + np.array([0.0, 1e-6]))
        p, w = project(a, f, b)
        seen = np.max(np.abs(w - 1)[f[0] > 0])
        say(
            "1f",
            f"H2 {trace:g}, relative H defect 1e-6: |a.lambda| {seen:.1e}, closure left "
            f"{np.max(np.abs(a @ p[0] - b)):.1e} mol/s",
        )


def claim_2():
    # the correction is at most C(A) eps for relative errors eps, whatever the traces
    for name, rows in SETS.items():
        a = np.array(rows, float)
        r, c = a.shape
        bases = [
            k for k in itertools.combinations(range(c), r) if abs(np.linalg.det(a[:, k])) > 0.5
        ]
        bound = max(np.abs(np.linalg.solve(a[:, k], a)).sum(0).max() for k in bases)
        most, sign = 0.0, 0
        for _ in range(4000):
            f = 10.0 ** RNG.uniform(-10, 0, c)
            e = 1e-6 * RNG.choice([-1.0, 1.0], c)
            p, w = project(a, f[None], a @ (f * (1 + e)))
            most = max(most, np.max(np.abs(w - 1)) / 1e-6)
            sign += int((p <= 0).any())
        say(
            "2a",
            f"{name}: |a.lambda| / eps at most {most:.2f}, derived bound {bound:.2f}; "
            f"p <= 0 in {sign} of 4000",
        )
    # the refusal's denominator for rows of either sign
    a = np.array(SETS["shift only: CO H2O CO2 H2"], float)
    n = np.array([1.0, 3.0, 0.05, 0.05])
    f = (n + 0.9 * np.array([-1, -1, 1, 1])) * (1 + 1e-6 * np.array([0, 0, 1, -1]))
    b = a @ n
    d = np.abs(b - a @ f) / np.maximum(b, 1e-6 * b.sum())
    _, w = project(a, f[None], b)
    say(
        "2b",
        f"shift, CO2 = H2 in the feed, f right to 1e-6: b = {b.round(6).tolist()}, relative "
        f"defect {d.max():.2f} (delta 1e-6), while |a.lambda| = {np.max(np.abs(w - 1)):.1e}",
    )


def claim_3_algebra():
    least, gap, pairs = np.inf, 0.0, 0
    for rows in SETS.values():
        a = np.array(rows, float)
        r, c = a.shape
        for order in itertools.permutations(range(c)):
            piv = list(echelon(exact_rows(rows), order)[1])
            least = min(least, abs(np.linalg.det(a[:, piv])))
            pairs += 1
        for _ in range(40):
            piv = list(echelon(exact_rows(rows), RNG.permutation(c))[1])
            f = RNG.uniform(0.01, 1, (2, c)) * 10.0 ** RNG.integers(-8, 1, (2, c))
            case = RNG.integers(3)
            f[0, piv[0] if case == 0 else slice(None)] *= case == 2  # absent pivot; outlet 1 empty
            n_in = f.sum(0) * (1 + 1e-6 * RNG.uniform(-1, 1, c))
            df = RNG.normal(size=(2, c, c)) * 0.3 * (f > 0)[:, :, None]  # any derivative
            p, w = project(a, f, a @ n_in)
            dp = d_project(a, f, w, df, a)
            n = f * (1 + 0.1 * RNG.uniform(-1, 1, f.shape))
            g = (n - p).ravel()
            jg = np.hstack([-dp.reshape(2 * c, c), np.eye(2 * c)])  # columns: n_in, n_1, n_2
            keep = [k for k in range(2 * c) if k not in piv]
            t = np.vstack([np.hstack([a, a]), np.eye(2 * c)[keep]])
            red = np.r_[a @ (n.sum(0) - n_in), g[keep]]
            jr = np.vstack([np.hstack([-a, a, a]), jg[keep]])
            gap = max(gap, np.max(np.abs(t @ g - red)), np.max(np.abs(t @ jg - jr)))
    say(
        "3a",
        f"|det T| = |det A_piv| >= {least:.2g} over {pairs} echelon orders; "
        f"reduced rows - T(full rows), values and Jacobian: {gap:.1e}",
    )
    say(
        "3b",
        "not every r columns will do, echelon's do: C2H4 and C3H6 for (C, H) give det "
        f"{np.linalg.det(np.array([[2, 3], [4, 6.0]])):.2g}",
    )
    for name, rows in SETS.items():
        a = np.array(rows, float)
        piv = list(echelon(exact_rows(rows), range(a.shape[1]))[1])
        e = np.abs(np.linalg.solve(a[:, piv], a))
        free = [k for k in range(a.shape[1]) if k not in piv]
        say(
            "3c",
            f"{name}: omitted residual / tau up to "
            f"{(e.sum(1) + e[:, free].sum(1)).round(2).tolist()} for pivots {piv}, two outlets",
        )


# -- a flowsheet with the package's Newton: mixer, shift reactor with a membrane, recycle -------

A5 = np.array(SETS["CHONS: CO H2O CO2 H2 N2 H2S"], float)
FEED = np.array([1.0, 3.0, 0.05, 0.05, 0.02, 1e-6])
NU = np.array([-1.0, -1.0, 1.0, 1.0, 0.0, 0.0])
CUT = np.array([0, 0, 0.1, 0.8, 0.02, 0.0])  # share of a component that permeates
POLICY = SolvePolicy(policy_id="x27-dc1", residual_tolerances={}, scales={})


def reactor(n, strong, rate=3.0, cut=CUT):
    """Outlets (retentate, permeate); CO inhibits its own conversion when `strong`."""
    x = 1.0 - np.exp(-rate * np.exp(-strong * (n[0] - 1.0)) * 4.12 / n.sum())
    out = n + NU * (n[0] * x)
    return np.array([out * (1 - cut), out * cut])


def flowsheet(
    *,
    strong=0.0,
    purge=0.05,
    eps=0.0,
    full=False,
    first=0,
    seed=0,
    feed=FEED,
    jerr=0.0,
    weigh=True,
    start=None,
    shake=None,
    rate=3.0,
    cut=CUT,
):
    """`first`: which outlet is outlet 1 (0 retentate, 1 permeate), where the pivots are."""
    c, back = 6, (1 - purge) * np.array([1, 0.5, 0.1, 1, 1, 1.0])
    names = [f"{s}.{k}" for s in ("m", "r", "p") for k in range(c)]
    pivots = () if full else echelon(exact_rows(A5), range(c))[1]
    skip = {(first, k) for k in pivots}
    keep = [(j, k) for j in (0, 1) for k in range(c) if (j, k) not in skip]
    tau = max(FLOW_TOL, 10 * max(eps, 1e-8) * 4.12)

    def raw(n):
        y = reactor(n, strong, rate, cut)
        if eps:
            key = struct.unpack("<Q", hashlib.sha256(n.tobytes() + bytes([seed])).digest()[:8])[0]
            y = y * (1 + eps * np.random.default_rng(key).uniform(-1, 1, y.shape))
        return y

    def residual(z):
        n, out = z[:c], z[c:].reshape(2, c)
        if n.sum() <= 0:
            return Evaluation("invalid_trial_state", message="no flow")
        p, _ = project(A5, raw(n), A5 @ n)
        g = out - p
        rows = [*(n - feed - back * out[0]), *(g[j, k] for j, k in keep)]
        if not full:
            rows += list(A5 @ (out.sum(0) - n))
        return Evaluation("ok", tuple(float(v) for v in rows))

    def jacobian(z):
        n = z[:c]
        moved = [n + 1e-30j * np.eye(c)[k] for k in range(c)]
        df = np.array([reactor(v, strong, rate, cut).imag / 1e-30 for v in moved])
        df = np.moveaxis(df, 0, 2)
        df = df * (1 + jerr * np.random.default_rng(5).uniform(-1, 1, df.shape))
        f = raw(n)
        _, w = project(A5, f, A5 @ n)
        dp = d_project(A5, f, w, df, A5)
        top = np.hstack([np.eye(c), -np.diag(back), np.zeros((c, c))])
        model = np.hstack([-dp.reshape(2 * c, c), np.eye(2 * c)])[[j * c + k for j, k in keep]]
        parts = [top, model]
        if not full:
            parts.append(np.hstack([-A5, A5, A5]))
        return sp.csc_matrix(np.vstack(parts))

    ids = [f"mix.{k}" for k in range(c)] + [f"ext.{j}.{k}" for j, k in keep]
    ids += [] if full else [f"bal.{e}" for e in range(len(A5))]
    tol = {i: tau if i.startswith("ext") else FLOW_TOL for i in ids}
    row = {i: 3.0 * (tol[i] / FLOW_TOL if weigh else 1.0) for i in ids}
    problem = Problem(
        tuple(names),
        tuple(ids),
        residual,
        jacobian,
        Scaling(column=dict.fromkeys(names, 3.0), row=row),
        tol,
        dict.fromkeys(names, 0.0),
    )
    n = feed.copy() if start is None else start
    z = np.r_[n, project(A5, raw(n), A5 @ n)[0].ravel()]
    if shake is not None:
        z = z * (1 + np.random.default_rng(shake).uniform(0, 2, z.size))
    return problem, z, raw, tau


def run(**options):
    problem, z, raw, tau = flowsheet(**options)
    trace = Trace()
    found = solve_newton(problem, z, POLICY, trace=trace)
    steps = [e for e in trace.events if e.kind == "step_accepted"]
    alphas = [float(e.alpha) for e in steps]
    x = np.asarray(found.x)
    full = x[6:].reshape(2, 6) - project(A5, raw(x[:6]), A5 @ x[:6])[0]
    return found, alphas, x, full, tau


def claim_3_newton():
    for label, o in (
        ("design scales, mild, eps 0", {}),
        ("design scales, mild, eps 1e-6", {"eps": 1e-6}),
        ("equal scales, CO inhibits", {"weigh": False, "shake": 5347, "seed": 347}),
    ):
        o = dict(o)
        if "shake" in o:
            r = np.random.default_rng(o.pop("seed"))
            o |= {"strong": float(r.uniform(0, 6)), "purge": float(10 ** r.uniform(-2, -0.3))}
        got = [run(full=q, **o) for q in (True, False)]
        text = " | ".join(f"{g[0].outcome} {[round(v, 3) for v in g[1]]}" for g in got)
        say(
            "3d",
            f"{label}: alphas, full set | balance rows: {text}; ends differ by "
            f"{np.max(np.abs(got[0][2] - got[1][2])):.1e}",
        )
    tally = {True: [0, 0], False: [0, 0]}
    for weigh, seed in itertools.product((True, False), range(400)):
        r = np.random.default_rng(seed)
        o = {"strong": float(r.uniform(0, 6)), "purge": float(10 ** r.uniform(-2, -0.3))}
        a, b = (run(full=q, weigh=weigh, shake=5000 + seed, **o) for q in (True, False))
        k = min(len(a[1]), len(b[1]))
        same = np.allclose(a[1][:k], b[1][:k], rtol=1e-6, atol=0)
        tally[weigh][0] += int(not same)
        tally[weigh][1] += int(same and (len(a[1]) != len(b[1]) or a[0].outcome != b[0].outcome))
    say(
        "3d",
        f"400 rough starts: step lengths differ in {tally[True][0]} (design scales) and "
        f"{tally[False][0]} (equal scales), only length or outcome in {tally[True][1]} and "
        f"{tally[False][1]}",
    )
    # smallest: A = [1 1], one outlet, pivot row 1; g = (1, 0) goes to (0.8, -0.8) at a full step
    g, new, rho = np.array([1.0, 0.0]), np.array([0.8, -0.8]), 1e3
    full = [0.5 * v @ v / rho**2 for v in (g, new)]
    red = [0.5 * (v.sum() ** 2 + (v[1] / rho) ** 2) for v in (g, new)]
    say(
        "3e",
        f"g (1, 0) -> (0.8, -0.8), n_1 + n_2 linear: merit ratio of the full set "
        f"{full[1] / full[0]:.2f} (refused), of the balance set {red[1] / red[0]:.1e} (accepted)",
    )


def claim_4():
    problem, z, _, _ = flowsheet(strong=2.0, eps=1e-6, jerr=0.3)
    rows = [i for i, name in enumerate(problem.row_ids) if name.startswith("bal")]
    z = z * (1 + 0.1 * RNG.uniform(-1, 1, z.size))
    worst, full = 0.0, 0.0
    for alpha in (1.0, 0.5, 0.25, 0.37):
        v = np.array(problem.residual(z).values)
        step = np.linalg.solve(problem.jacobian(z).toarray(), -v)
        after = np.array(problem.residual(z + alpha * step).values)[rows]
        gap = np.max(np.abs(after - (1 - alpha) * v[rows]))
        worst = max(worst, gap)
        full = gap if alpha == 1.0 else full
    say(
        "4a",
        f"df wrong by 30 %, eps 1e-6: after a full step {full:.1e} mol/s; after a step alpha "
        f"the rows are (1 - alpha) times the old ones to {worst:.1e}",
    )


def zero_pivot():
    """A pivot whose flow is exactly 0 in outlet 1."""
    no_co, no_n2 = FEED * (np.arange(6) != 0), FEED * (np.arange(6) != 4)
    for label, o in (
        ("outlet 1 the retentate", {}),
        ("outlet 1 the permeate (no CO, H2O, H2S)", {"first": 1}),
        ("the same, eps 0", {"first": 1, "eps": 0.0}),
        ("outlet 1 without flow", {"first": 1, "cut": 0 * CUT}),
        ("retentate, CO fully converted", {"rate": 1e5}),
        ("retentate, no CO in the feed", {"feed": no_co}),
        ("retentate, no N2 in the feed", {"feed": no_n2}),
    ):
        text = []
        for full in (False, True):
            tally, residue = {}, 0
            for seed in range(40):
                q = {"eps": 1e-6, "feed": FEED} | o
                lift = 1 + 0.3 * np.random.default_rng(seed).uniform(-1, 1, 6)
                q["feed"] = q["feed"] * lift
                found, _, x, _, _ = run(full=full, seed=seed, **q)
                tally[found.outcome] = tally.get(found.outcome, 0) + 1
                zero = reactor(x[:6], 0.0, q.get("rate", 3.0), q.get("cut", CUT)).ravel() == 0
                residue += int(found.outcome == "CONVERGED" and (x[6:][zero] != 0).any())
            text.append(f"{tally}, converged with a residue {residue}")
        say("5a", f"{label}: balance rows {text[0]} | full set {text[1]}")


def hidden():
    """Converged on the tested rows with an omitted row above tau."""
    over, worst, rel, runs = 0, 0.0, 0.0, 0
    for seed in range(400):
        rng = np.random.default_rng(1000 + seed)
        feed = FEED * 10.0 ** rng.uniform(-0.5, 0.5, 6)
        start = feed * (1 + rng.uniform(0, 1.5, 6))
        found, _, x, g, tau = run(
            strong=rng.uniform(0, 2),
            purge=10 ** rng.uniform(-2, -0.3),
            eps=1e-6,
            seed=seed % 250,
            feed=feed,
            start=start,
        )
        if found.outcome != "CONVERGED":
            continue
        runs += 1
        omitted = np.abs(g[0, [0, 1, 3, 4, 5]])
        over += int(omitted.max() > tau)
        worst = max(worst, omitted.max() / tau)
        own = (x[6:12] - g[0])[[0, 1, 3, 4, 5]]  # the model's own flow of each pivot
        rel = max(rel, np.max(omitted[own > 0] / own[own > 0]))
    say(
        "6a",
        f"{runs} converged solves: omitted row above tau in {over}, largest {worst:.2f} tau; "
        f"largest omitted residual over the pivot's own model flow {rel:.1e}",
    )
    # constructed: an H2 trace as pivot, every tested row at 0.9 tau, the balances exact
    rows = SETS["CHO: H2 CO CO2 H2O CH4"]
    a = np.array(rows, float)
    piv = list(echelon(exact_rows(rows), range(5))[1])
    free = [k for k in range(5) if k not in piv]
    tau = 10 * 1e-6 * 4.0
    e = np.linalg.solve(a[:, piv], a)
    g2, g1 = -0.9 * tau * np.sign(e[0]), np.zeros(5)
    g1[free] = -0.9 * tau * np.sign(e[0, free])
    g1[piv] = -e @ g2 - e[:, free] @ g1[free]
    say(
        "6b",
        f"constructed, H2 as pivot, flow scale 4 mol/s, tau {tau:.1e}: balances "
        f"{np.max(np.abs(a @ (g1 + g2))):.0e}, tested rows <= 0.9 tau, omitted H2 row "
        f"{g1[0] / tau:.2f} tau = {g1[0]:.1e} mol/s, {g1[0] / 1e-4:.1f} times an H2 trace of 1e-4",
    )


def zero_feed():
    a = A5
    f, b = np.zeros((2, 6)), np.zeros(5)
    p, w = project(a, f, b)
    df = np.zeros((2, 6, 6))
    df[0] = np.eye(6)
    dp = d_project(a, f, w, df, a)
    df[0] = np.eye(6) * 0.5
    half = d_project(a, f, w, df, a)
    say(
        "7a",
        f"zero feed, n_1 = n_in: A p - b = {np.max(np.abs(a @ p.sum(0) - b)):.0e}, "
        f"A dp - A = {np.max(np.abs(a @ dp.sum(0) - a)):.0e}; any other derivative is not repaired "
        f"(half of it: {np.max(np.abs(a @ half.sum(0) - a)):.1f})",
    )


def count():
    wrong = 0
    some = range(1, 4), range(1, 4), range(1, 7), range(3), range(1, 7)
    for k, m, c, par, r in itertools.product(*some):
        if r > c:
            continue
        unknowns = m * (c + 2) + k + m + par + 1
        rows = k + par + r + (m * c - r) + m + m + m + 1
        wrong += unknowns != rows
    say(
        "8",
        f"count, mode temperature, Q free: unequal in {wrong} cases; mode duty: one more unknown",
    )


if __name__ == "__main__":
    for check in (
        claim_1,
        claim_2,
        claim_3_algebra,
        claim_3_newton,
        claim_4,
        zero_pivot,
        hidden,
        zero_feed,
        count,
    ):
        if len(sys.argv) < 2 or check.__name__ in sys.argv[1:]:
            check()
