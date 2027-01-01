"""X27-FIX1: the repaired flow rows and projection (`X27-external-models.md`, 5.1, 5.2, Revision 1).

All m C model rows of an external unit stand in the flowsheet; no balance row does. The balances
follow from a projection that is closed in its values and in its derivative. Measured on DC1's
cases (`dc1_check.py`) and on the recycle (`recycle.py`), whose flowsheets are used unchanged with
the projection below in place of theirs. The output is the last part of `measured.txt`. Run:

    PYTHONPATH=src:.:scripts python docs/design/prototypes/x27/fix1.py
"""

from __future__ import annotations

import contextlib
import io
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import dc1_check as dc1  # noqa: E402
import recycle as rec  # noqa: E402

from openflowsheet.numerics.newton import solve_newton  # noqa: E402
from openflowsheet.numerics.scaling import Scaling  # noqa: E402
from openflowsheet.numerics.solve_record import Trace  # noqa: E402

FLOW_TOL = 3.1e-8
DUST = 1e-13  # of the total flow: below it a flow is the roundoff of the model, and is 0
OPEN = 1e-2 * FLOW_TOL  # mol/s: what the projection may leave open
LIMIT = 0.1  # the largest relative correction
SEEN = {"left": 0.0, "ratio": 0.0, "passed": 0}


def least(a, s, right):
    """q = s v, v the smallest solution of (a diag s) v = right, in two passes."""
    g = a * s
    size = np.linalg.norm(g, axis=1)
    size = np.where(size > 0, size, 1.0)
    inverse = np.linalg.pinv(g / size[:, None], rcond=1e-12)
    q = s[:, None] * (inverse @ (right / size[:, None]))
    return q + s[:, None] * (inverse @ ((right - a @ q) / size[:, None]))


def clean(f):
    return np.where(np.abs(f) > DUST * f.sum(), f, 0.0)


def project(a, f, b):
    """(p, w): p_jc = f_jc w_c with A sum_j p_j = b."""
    f = clean(f)
    flow = f.sum(0)
    there = flow > 0
    q = least(a, np.sqrt(flow), (b - a @ flow)[:, None])[:, 0]
    w = 1.0 + np.divide(q, flow, out=np.zeros_like(q), where=there)
    p = f * w
    SEEN["left"] = max(SEEN["left"], float(np.max(np.abs(a @ p.sum(0) - b))))
    SEEN["ratio"] = max(SEEN["ratio"], float(np.max(np.abs(w - 1.0))))
    return p, w


def d_project(a, f, w, df, db, typical=None):
    """dp (m, C, k) for df (m, C, k) and db (r, k): A sum_j dp_j = db for any df. `typical`: of the
    inputs, for the weight of a component that is absent and enters."""
    f = clean(f)
    flow, k = f.sum(0), df.shape[2]
    there = flow > 0
    typical = np.ones(k) if typical is None else typical
    size = np.abs(df).sum(0)  # (C, k)
    share = np.where(
        there[None, :, None],
        np.divide(f, flow, out=np.zeros_like(f), where=there)[:, :, None],
        np.divide(np.abs(df), size, out=np.zeros_like(df), where=size > 0),
    )
    right = db - a @ (w[:, None] * df.sum(0))
    enters = np.where(there[:, None], 0.0, DUST * typical * size)
    plain = ~enters.any(0)  # inputs by which nothing enters: one factorisation for all of them
    q = np.zeros_like(size)
    if plain.any():
        q[:, plain] = least(a, np.sqrt(flow), right[:, plain])
    for i in np.flatnonzero(~plain):
        q[:, i] = least(a, np.sqrt(flow + enters[:, i]), right[:, [i]])[:, 0]
    dp = w[None, :, None] * df + share * q[None]
    # an input whose component the model does not let out at all: it passes to outlet 1
    gap = np.abs(a @ dp.sum(0) - db).max(0)
    for i in np.flatnonzero(gap > 1e-9 * (1.0 + np.abs(a).sum(1).max() * size.max(0))):
        SEEN["passed"] += 1
        dp[:, :, i] = 0.0
        if i < a.shape[1]:
            dp[0, i, i] = 1.0
    return dp


rec.newton._NewtonRun._rejection = rec._CORE  # `recycle` widens the line search; not here
OLD = dc1.project, dc1.d_project
dc1.project, dc1.d_project = project, d_project


class External(rec.External):
    """`recycle.External` with the projection of this file; 2 outlets of (n, T, P)."""

    parts = (slice(0, rec.NU), slice(rec.NU + 2, 2 * rec.NU + 2))

    def _flows(self, y):
        return np.array([y[s] for s in self.parts])

    def values(self, u):
        y = self.raw(u).copy()
        for s, row in zip(
            self.parts, project(rec.A, self._flows(y), rec.A @ u[: rec.NU])[0], strict=False
        ):
            y[s] = row
        return y

    def jacobian(self, u):
        j, f = self.raw_jacobian(u).copy(), self._flows(self.raw(u))
        _, w = project(rec.A, f, rec.A @ u[: rec.NU])
        db = np.zeros((len(rec.A), u.size))
        db[:, : rec.NU] = rec.A
        typical = np.r_[np.full(rec.NU, 0.1 * u[: rec.NU].sum()), 300.0, u[rec.NU + 1], 1.0]
        dp = d_project(rec.A, f, w, np.array([j[s] for s in self.parts]), db, typical)
        for s, block in zip(self.parts, dp, strict=False):
            j[s] = block
        return j


def other_order(problem, z):
    """The same flowsheet with the permeate as outlet 1: its variables and rows come first."""
    at = {n: i for i, n in enumerate(problem.variable_ids)}
    names = sorted(at, key=lambda n: (not n.startswith("p."), at[n]))
    rows = {n: i for i, n in enumerate(problem.row_ids)}
    ids = sorted(rows, key=lambda n: (not n.startswith("ext.p"), rows[n]))
    v, r = [at[n] for n in names], [rows[n] for n in ids]
    back = np.argsort(v)

    def residual(x):
        got = problem.residual(x[back])
        return got if got.values is None else replace(got, values=tuple(got.values[i] for i in r))

    swapped = replace(
        problem,
        variable_ids=tuple(names),
        row_ids=tuple(ids),
        residual=residual,
        jacobian=lambda x: problem.jacobian(x[back])[r][:, v].tocsc(),
        scaling=Scaling(column=problem.scaling.column, row=problem.scaling.row),
    )
    return swapped, z[v], back


def recycles():
    for purge in (0.5, 0.05, 0.005):
        star = rec.exact(purge)
        for eps in (1e-8, 1e-6, 1e-4):
            for method in ("exact", "fd"):
                for order in ("retentate", "permeate"):
                    ok, its, calls, flows, temps, left, own = 0, [], [], [], [], [], []
                    for salt in range(20):
                        ext = External(eps=eps, method=method, salt=salt, delta=2 * np.sqrt(eps))
                        problem, z = rec.flowsheet(
                            ext, purge, energy="Q", balances=False, tau=10 * eps
                        )
                        back = np.arange(z.size)
                        if order == "permeate":
                            problem, z, back = other_order(problem, z)
                        found = solve_newton(problem, z, rec.POLICY, trace=Trace())
                        x = np.asarray(found.x)[back]
                        ok += found.converged
                        its.append(found.iterations)
                        calls.append(ext.calls)
                        flows.append(rec.flow_error(x, star))
                        temps.append(abs(x[rec.IX["r.T"]] - star[rec.IX["r.T"]]))
                        worst, relative = rec.unit_defect(x)
                        left.append(worst)
                        own.append(relative)
                    print(
                        f"F1 purge {purge} eps {eps:.0e} {method:<5} first {order:<9} ok {ok}/20 "
                        f"it {np.median(its):.0f} (max {max(its)}) calls {np.median(calls):.0f} "
                        f"(max {max(calls)}) flow {max(flows):.1e} T {max(temps):.1e} K "
                        f"element {max(left):.1e} mol/s, {max(own):.0e} of its own flow",
                        flush=True,
                    )


CASES = (
    ("outlet 1 the retentate", {}),
    ("outlet 1 the permeate (no CO, H2O, H2S)", {"first": 1}),
    ("the same, eps 0", {"first": 1, "eps": 0.0}),
    ("outlet 1 without flow", {"first": 1, "cut": 0 * dc1.CUT}),
    ("retentate, CO fully converted", {"rate": 1e5}),
    ("retentate, no CO in the feed", {"feed": dc1.FEED * (np.arange(6) != 0)}),
    ("retentate, no N2 in the feed", {"feed": dc1.FEED * (np.arange(6) != 4)}),
    ("CO converted to about the dust limit", {"rate": 48.0}),
    ("df wrong by 1e-3, CO fully converted", {"rate": 1e5, "jerr": 1e-3}),
    ("df wrong by 1e-3, no CO in the feed", {"feed": dc1.FEED * (np.arange(6) != 0), "jerr": 1e-3}),
)


def balance(x):
    out = x[6:].reshape(2, 6).sum(0)
    return float(np.max(np.abs(dc1.A5 @ (out - x[:6]))))


def cases():
    for label, o in CASES:
        tally, residue, largest, left, rows, its = {}, 0, 0.0, 0.0, 0.0, 0
        for seed in range(40):
            q = {"eps": 1e-6, "feed": dc1.FEED} | o
            lift = 1 + 0.3 * np.random.default_rng(seed).uniform(-1, 1, 6)
            q["feed"] = q["feed"] * lift
            found, _, x, g, tau = dc1.run(full=True, seed=seed, **q)
            tally[found.outcome] = tally.get(found.outcome, 0) + 1
            n = clean(dc1.reactor(x[:6], 0.0, q.get("rate", 3.0), q.get("cut", dc1.CUT)))
            rest = np.abs(x[6:][n.ravel() == 0]).max(initial=0.0)
            residue, largest = residue + int(found.converged and rest > 0), max(largest, rest)
            left, rows = max(left, balance(x)), max(rows, np.abs(g).max() / tau)
            its = max(its, found.iterations)
        print(
            f"F2 {label}: {tally}, with a residue {residue} ({largest:.0e} mol/s), at most {its} "
            f"iterations, element {left:.1e} mol/s, largest flow row {rows:.2f} tau",
            flush=True,
        )


def from_state(problem, z, **more):
    trace = Trace()
    found = solve_newton(problem, z, dc1.POLICY, trace=trace, **more)
    alphas = [float(e.alpha) for e in trace.events if e.kind == "step_accepted"]
    return found, alphas, np.asarray(found.x)


def opened(z, raw):
    """The rule of the opening: the outlets are the projected answer at the inlets of z."""
    return np.r_[z[:6], project(dc1.A5, raw(z[:6]), dc1.A5 @ z[:6])[0].ravel()]


def rough():
    """Balances at a converged state from rough starts; then the product of (1 - alpha). First the
    set with r balance rows in place of the pivots' rows, for the number that converge."""
    for full, rule in ((False, False), (False, True), (True, False), (True, True)):
        ended, over, short, no_full, left, gap = {}, 0, 0, 0, 0.0, 0.0
        for seed in range(400):
            r = np.random.default_rng(seed)
            o = {"strong": float(r.uniform(0, 6)), "purge": float(10 ** r.uniform(-2, -0.3))}
            problem, z, raw, _ = dc1.flowsheet(full=full, eps=1e-6, shake=5000 + seed, **o)
            z = opened(z, raw) if rule else z
            found, alphas, x = from_state(problem, z)
            ended[found.outcome] = ended.get(found.outcome, 0) + 1
            gap = max(gap, abs(balance(x) - np.prod([1 - a for a in alphas]) * balance(z)))
            if not found.converged:
                continue
            over += balance(x) > FLOW_TOL
            short += bool(alphas) and alphas[-1] < 1
            no_full += not any(a == 1.0 for a in alphas)
            left = max(left, balance(x))
        print(
            f"F3 400 rough starts, {'all model rows' if full else 'balance rows'}, outlets "
            f"{'opened by the rule' if rule else 'left as given'}: {dict(sorted(ended.items()))}; "
            f"last step short in {short}, no full step in {no_full}; element above 3.1e-8 in "
            f"{over}, largest {left:.1e} mol/s; off the product of (1 - alpha) by {gap:.1e}",
            flush=True,
        )


def damped():
    """Every step shortened to alpha, the last one too, by hand: the balances at convergence."""
    for alpha in (0.9, 0.5, 0.25):
        text = []
        for rule in (False, True):
            left, steps, ended = 0.0, [], 0
            for seed in range(40):
                start = dc1.FEED * (1 + np.random.default_rng(seed).uniform(0, 1, 6))
                problem, z, raw, _ = dc1.flowsheet(full=True, eps=1e-6, seed=seed, start=start)
                z = z * (1 + np.random.default_rng(900 + seed).uniform(0, 0.5, z.size))
                z = opened(z, raw) if rule else z
                tol = problem.tolerance_vector()
                for k in range(200):
                    values = np.array(problem.residual(z).values)
                    if (np.abs(values) <= tol).all():
                        ended += 1
                        left = max(left, balance(z))
                        steps.append(k)
                        break
                    z = z - alpha * np.linalg.solve(problem.jacobian(z).toarray(), values)
            text.append(f"{ended}/40 in {max(steps)} steps, element {left:.1e} mol/s")
        print(
            f"F8 every step {alpha} of a full one, outlets as given: {text[0]} | by the rule: "
            f"{text[1]}",
            flush=True,
        )


def one_sided():
    """The derivative where components are absent, against a one-sided quotient of p."""
    rng, gaps, count = np.random.default_rng(7), [], 0
    for a in dc1.SETS.values():
        a = np.array(a, float)
        r, c = a.shape
        null = np.linalg.svd(a)[2][r:].T  # what reactions can do
        for _ in range(3000):
            flow = rng.uniform(0.1, 1, c) * (rng.random(c) > 0.5)
            i = int(rng.integers(c))
            made = np.eye(c)[i] + null @ rng.normal(size=c - r)
            if not flow.any() or flow[i] > 0 or (made[flow == 0] < 0).any():
                continue
            made = made * (1 + 1e-3 * rng.uniform(-1, 1, c))  # the model's own error
            split = rng.uniform(0, 1, c)
            f = np.array([flow * split, flow * (1 - split)])
            df = np.array([made * split, made * (1 - split)])
            b, h = a @ (flow * (1 + 1e-6 * rng.uniform(-1, 1, c))), 1e-8
            if np.max(np.abs(a @ project(a, f, b)[0].sum(0) - b)) > OPEN:
                continue
            p, w = project(a, f, b)
            dp = d_project(a, f, w, df[:, :, None], a[:, [i]])[:, :, 0]
            quotient = (project(a, f + h * df, b + h * a[:, i])[0] - p) / h
            gaps.append(np.max(np.abs(dp - quotient)))
            count += 1
    print(
        f"F6 {count} cases where an absent component enters, model derivative wrong by 1e-3: dp "
        f"against the one-sided quotient of p, largest gap {max(gaps):.1e}, median "
        f"{np.median(gaps):.1e}"
    )


def warm():
    """A converged state used again after a small change of the feed, unit directly on the feed."""
    for change in (1e-7, 1e-6, 3e-6, 1e-5):
        text = []
        for rule in (False, True):
            problem, z, raw, tau = dc1.flowsheet(full=True, eps=1e-6, purge=1.0)
            _, _, x = from_state(problem, z)
            feed = dc1.FEED * (1 + change)
            problem, _, raw, tau = dc1.flowsheet(full=True, eps=1e-6, purge=1.0, feed=feed)
            z = np.r_[feed, x[6:]]
            z = opened(z, raw) if rule else z
            found, alphas, x = from_state(problem, z)
            text.append(f"{found.outcome} it {found.iterations} element {balance(x):.1e}")
        print(f"F4 feed {change:.0e} higher, old outlets: {text[0]} | by the rule: {text[1]} mol/s")


def enters():
    """CO2 and N2 in the feed, absent from the start: the next step brings them in."""
    for name, forms in (("old projection", OLD), ("new", (project, d_project))):
        dc1.project, dc1.d_project = forms
        for jerr in (0.0, 1e-3, 1e-1):
            tally, its, first, left = {}, [], 0.0, 0.0
            for seed in range(40):
                problem, _, raw, _ = dc1.flowsheet(full=True, eps=1e-6, jerr=jerr, seed=seed)
                n = dc1.FEED * np.array([1, 1, 0, 0, 0, 0.0])
                z = np.r_[n, forms[0](dc1.A5, raw(n), dc1.A5 @ n)[0].ravel()]
                step = np.linalg.solve(
                    problem.jacobian(z).toarray(), -np.array(problem.residual(z).values)
                )
                first = max(first, balance(z + step))
                found, _, x = from_state(problem, z)
                tally[found.outcome] = tally.get(found.outcome, 0) + 1
                its.append(found.iterations)
                left = max(left, balance(x))
            print(
                f"F5 {name}, df wrong by {jerr:g}: after the first full step the element balance "
                f"is open by {first:.1e} mol/s; {tally}, at most {max(its)} iterations, end "
                f"{left:.1e}",
                flush=True,
            )
    dc1.project, dc1.d_project = project, d_project


def closure():
    """A sum dp = A dn for any df; the worst of random cases, traces and absences included."""
    rng = np.random.default_rng(2027)
    SEEN["passed"] = 0
    worst, count, value, least_p = 0.0, 0, 0.0, np.inf
    for a in dc1.SETS.values():
        a = np.array(a, float)
        c = a.shape[1]
        for _ in range(4000):
            f = 10.0 ** rng.choice([0, -3, -6, -9, -12, -14, -16], (2, c)) * rng.uniform(
                0.2, 1, (2, c)
            )
            f *= rng.random(c) > 0.3
            f *= rng.random((2, c)) > 0.2
            if not f.any():
                continue
            f = clean(f)
            b = a @ (f.sum(0) * (1 + 1e-6 * rng.uniform(-1, 1, c)))
            p, w = project(a, f, b)
            df = rng.normal(size=(2, c, c + 2)) * (rng.random((2, c, c + 2)) > 0.5)
            db = np.hstack([a, np.zeros((len(a), 2))])
            dp = d_project(a, f, w, df, db)
            value = max(value, np.max(np.abs(a @ p.sum(0) - b)))
            worst = max(worst, np.max(np.abs(a @ dp.sum(0) - db)))
            least_p = min(least_p, p.min())
            assert ((p == 0) == (f == 0)).all()
            count += 1
    print(
        f"F6 {count} cases, any df: A p - b at most {value:.1e} mol/s, A dp - A dn at most "
        f"{worst:.1e}; {SEEN['passed']} of {count * 7} columns passed on to outlet 1; smallest p "
        f"{least_p:.0e}"
    )
    with contextlib.redirect_stdout(io.StringIO()) as text:
        dc1.claim_1()
    print("F6 DC1's rational check with this projection:", text.getvalue().splitlines()[0][6:])
    # the two counterexamples of DC1, and the trace
    eta = 1e-3
    a, f = np.eye(2), np.array([[1.0, 0.0]])
    _, w = project(a, f, np.array([1.0, 0.0]))
    dp = d_project(a, f, w, np.array([[[1.0, 0.0], [0.0, 1 + eta]]]), np.eye(2))
    print(
        f"F6 1b, the absent inert: dp_2/dn_2 = {dp[0, 1, 1]:.15f} (the one-sided derivative is 1)"
    )
    a = np.array(dc1.SETS["CHO: H2 CO CO2 H2O CH4"], float)
    f = np.array([[0, 0, 0.7, 0, 0], [0, 0, 0.3, 0, 0.0]])
    dn = np.eye(5)[1]
    _, w = project(a, f, a @ f.sum(0))
    df = np.array([0.6, 0.4])[:, None, None] * (1 + eta) * dn[None, :, None]
    dp = d_project(a, f, w, df, (a @ dn)[:, None])[:, :, 0]
    print(f"F6 1c, CO enters CO2: dp of CO {dp[:, 1].tolist()}, of CO2 {dp[:, 2].tolist()}")
    a = np.array(dc1.SETS["CH: H2 C2H4 C3H6 C2H6"], float)
    for trace in (1e-10, 1e-12, 1e-14):
        f = np.array([[trace, 1.0, 0.5, 0.0]])
        _, w = project(a, f, a @ f[0])
        dp = d_project(a, f, w, np.array([1 + eta, 0, 0, 0.0])[None, :, None], a[:, :1])[0, :, 0]
        print(
            f"F6 1e, H2 {trace:g} among olefins: closure of dp "
            f"{np.max(np.abs(a @ dp - a[:, 0])):.1e}"
        )


def refusals():
    """What each test of a call gives: the defect, the correction, the closure left."""

    def tell(label, a, f, n, delta=1e-6):
        b, flow = a @ n, clean(f).sum(0)
        size = np.maximum(np.abs(a) @ n, np.abs(a) @ flow)
        defect = np.max(np.abs(b - a @ flow) / np.where(size > 0, size, 1.0))
        p, w = project(a, f, b)
        left, most = np.max(np.abs(a @ p.sum(0) - b)), np.max(np.abs(w - 1.0))
        why = [
            t
            for t, bad in (
                ("defect", defect > delta * (1 + 1e-9)),
                ("correction", most > LIMIT),
                ("open", left > max(OPEN, 1e-14 * size.max())),
            )
            if bad
        ]
        print(
            f"F7 {label}: defect {defect:.1e}, correction {most:.1e}, left {left:.1e} mol/s: "
            f"{'refused, ' + ' and '.join(why) if why else 'accepted'}"
        )

    a = np.array(dc1.SETS["CH: H2 C2H4 C3H6 C2H6"], float)
    for trace in (1e-3, 1e-4, 1e-5, 1e-12, 1e-14, 0.0):
        n = np.array([trace, 1.0, 0.5, 0.0])  # the model loses 1e-6 of the H, as one H2 too many
        f = n - np.array([0.5e-6 * (a[1] @ n), 0, 0, 0]) if trace >= 1e-5 else n * 1.0
        if trace < 1e-5:  # C2H4 to C2H6 without the H2: H is made from nothing
            f = n + np.array([0, -1, 0, 1]) * 0.5e-6 * (a[1] @ n)
        tell(f"olefins, H2 {trace:g}, 1e-6 of H open", a, f[None], n)
    a = np.array(dc1.SETS["shift only: CO H2O CO2 H2"], float)
    n = np.array([1.0, 3.0, 0.05, 0.05])
    f = (n + 0.9 * np.array([-1, -1, 1, 1])) * (1 + 1e-6 * np.array([0, 0, 1, -1]))
    tell("shift, a row CO2 - H2 that is 0 in the feed", a, f[None], n)


if __name__ == "__main__":
    for check in (closure, one_sided, refusals, cases, rough, damped, warm, enters, recycles):
        if len(sys.argv) < 2 or check.__name__ in sys.argv[1:]:
            check()
