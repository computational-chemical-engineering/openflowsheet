"""X27-DC3: the rule "w_c = 1 where |q_c| >= F_c" of 5.2, step 1, against its alternatives.

Each rule replaces `project` of `units_v2/external_block.py` in this process only; the derivative
(step 2) reads the same w. Run with `PYTHONPATH=src` from the root of the tree, one thread, 6 min.
The arguments 1 (parts 1, 2), 3 (3, 4), 5, 6 (6, 7), 8 and 9 choose parts. The results are in
`docs/reviews/X27-DC3.md`."""

import hashlib
import itertools
import struct
import sys
from collections import Counter

import numpy as np
import scipy.sparse as sp

sys.path.insert(0, "tests/x27")
import external_sheets as es

import openflowsheet.units_v2.external_block as eb

AS_IT_IS, AS_JUDGED = eb.project, eb.judge


def rule(where, difference=False, again=False):
    """`where(q, F)`: the components with w = 1. `difference`: b - A F formed as A (n - F).
    `again`: they leave the small system, which is then solved once more."""

    def project(conserved, answer, feed):
        got, a = AS_IT_IS(conserved, answer, feed), conserved.matrix
        flow, q, own = got.flows.sum(0), got.correction, got.own
        if difference:
            right = np.column_stack([a @ (feed - flow), a @ (answer.sum(0) - flow)])
            q, own = eb._least(a, np.sqrt(flow), right).T
        out = (flow > 0) & where(q, flow)
        used = np.where(out, 0.0, q)
        if again and out.any():
            root = np.sqrt(np.where(out, 0.0, flow))
            used = eb._least(a, root, (a @ (feed - flow))[:, None])[:, 0]
        w = 1.0 + eb._ratio(used, flow)
        return got._replace(closed=got.flows * w, factor=w, correction=q, own=own)

    return project


RULES = {
    "as it is": rule(lambda q, f: f < 0),
    "the brief's": rule(lambda q, f: np.abs(q) >= f),
    "|q| >= 0.5 F": rule(lambda q, f: np.abs(q) >= 0.5 * f),
    "|q| >= 0.1 F": rule(lambda q, f: np.abs(q) >= 0.1 * f),
    "solved again": rule(lambda q, f: np.abs(q) >= f, again=True),
    "q <= -F": rule(lambda q, f: q <= -f),
    "A (n - F) only": rule(lambda q, f: f < 0, difference=True),
    "A (n - F), q <= -F": rule(lambda q, f: q <= -f, difference=True),
}
HEXANE = es.conserved([[1, 0, 0, 6], [0, 2, 2, 14], [2, 1, 0, 0]], ["CO2", "H2O", "H2", "C6H14"])
MAKES = np.array([-6.0, 12.0, -19.0, 1.0])  # 6 CO2 + 19 H2 = C6H14 + 12 H2O


def table(name, cases, run):
    """Outcomes of `run(case)` over the cases under each rule."""
    print(name)
    for label, project in RULES.items():
        eb.project = project
        ended = Counter(run(case) for case in cases)
        print(f"  {label:20s}", dict(ended), flush=True)
    eb.project = AS_IT_IS


def finding():
    """1. Finding 1: the start is the feed. 2. The same with the trace at its own steady state."""

    def one(case):
        trace, purge, eps, seed, steady = case
        feed = np.array([0, 3.0, 1.0, trace, 0.02 * (purge if steady else 1), 0])
        start = feed.copy()
        if steady:
            feed[1:3] *= 1 + 0.3 * np.random.default_rng(seed).uniform(-1, 1, 2)
            start = feed * np.array([1, 1.3, 1, 1 / purge, 1 / purge, 1])
        case = es.sheet(feed=feed, start=start, rate=0.0, eps=eps, seed=seed, purge=purge)
        return case.solve()[0].outcome

    small, seeds = (1e-20, 1e-17, 1e-16), range(40)
    for steady, purges in ((0, (0.05,)), (1, (0.05, 1e-2, 1e-3, 1e-4))):
        for traces in (small, (1e-15,)):
            cases = list(itertools.product(traces, purges, (1e-6, 0.0), seeds, [steady]))
            name = f"{1 + steady}. Finding 1, {'steady trace, ' if steady else ''}purges {purges}"
            table(f"{name}, trace {traces}", cases, one)


class Net:
    """A recycle round one unit with any A; `law(n)` gives the outlets (2, C)."""

    def __init__(self, conserved, law, feed, start, back, eps, seed):
        self.c, self.a, self.feed, self.start = len(feed), conserved, feed, start
        self.back, self.law, self.eps, self.seed = back, law, eps, seed
        self.total = float(feed.sum())
        port = eb.ExternalPort
        outlets = [port(k, False, self.total, pressure_given=False) for k in ("one", "two")]
        unit = eb.ExternalInterface(
            unit="R1",
            ports=(port("feed", True, self.total), *outlets),
            conserved=conserved,
            repeatability=eps,
        )
        self.block = eb.ExternalBlock("R1#ext", unit, eb.ExternalCalls(self.model))
        self.at = [*range(self.c), *range(self.c + 1, 2 * self.c + 1)]

    def model(self, question, purpose):
        c, n, (t, p) = self.c, np.array(question[: self.c]), question[self.c :]
        out = self.law(n)
        if self.eps:
            digest = hashlib.sha256(n.tobytes() + bytes([self.seed])).digest()
            noise = np.random.default_rng(struct.unpack("<Q", digest[:8])[0])
            out = out * (1 + self.eps * noise.uniform(-1, 1, out.shape))
        y = [*out[0], t, *out[1], t, p, p]
        if purpose != "jacobian":
            return eb.ExternalAnswer("ok", y)
        moved = [self.law(n + 1e-30j * row).imag / 1e-30 for row in np.eye(c)]
        j = np.zeros((len(y), c + 2))
        j[:c, :c], j[c + 1 : 2 * c + 1, :c] = np.moveaxis(np.array(moved), 0, 2)
        j[[c, 2 * c + 1], c] = 1.0
        j[-2:, c + 1] = 1.0
        return eb.ExternalAnswer("ok", y, j.tolist())

    def outcome(self):
        c, state = self.c, es.STATE
        tau = max(es.FLOW_TOL, 10 * max(self.eps, 1e-8) * self.total)

        def closed(n):
            return np.array(self.block.values([*n, *state]))[self.at]

        def residual(z):
            try:
                rows = [*(z[:c] - self.feed - self.back * z[c : 2 * c]), *(z[c:] - closed(z[:c]))]
            except es.DomainError as error:
                return es.Evaluation("invalid_trial_state", message=str(error))
            return es.Evaluation("ok", tuple(float(v) for v in rows))

        def jacobian(z):
            j = np.eye(3 * c)
            j[:c, c : 2 * c] = -np.diag(self.back)
            j[c:, :c] = -es.filled(self.block, [*z[:c], *state])[self.at, :c]
            return sp.csc_matrix(j)

        names = tuple(f"{s}.{k}" for s in ("m", "one", "two") for k in self.a.components)
        tol = {k: es.FLOW_TOL if k.startswith("m.") else tau for k in names}
        scaling = es.Scaling(
            column=dict.fromkeys(names, self.total),
            row={k: self.total * tol[k] / es.FLOW_TOL for k in names},
        )
        problem = es.Problem(
            names, names, residual, jacobian, scaling, tol, dict.fromkeys(names, 0.0)
        )
        start = np.r_[self.start, closed(self.start)]
        found = es.solve_newton(problem, start, es.POLICY, trace=es.Trace())
        x = np.asarray(found.x)
        out = x[c:].reshape(2, c).sum(0)
        self.balance = float(np.abs(self.a.matrix @ (out - x[:c])).max())
        return found.outcome


BUTENES = es.conserved([[4, 4, 0, 0], [8, 8, 2, 2], [0, 0, 1, 0]], ["iC4", "nC4", "H2O", "H2"])
OLEFINS = es.conserved(
    [[2, 3, 4, 0, 0], [4, 6, 8, 2, 2], [0, 0, 0, 1, 0]], ["C2H4", "C3H6", "C4H8", "H2O", "H2"]
)
#: Rows; then per component but the trace of H2: feed, made by the reaction, share to outlet two,
#: and share that returns.
NETS = {
    "3. butenes isomerise": (BUTENES, [1, 0, 1], [-1, 1, 0], [0.01, 0.3, 0.2], [1, 0.5, 0.5]),
    "4. 3 C2H4 = 2 C3H6": (
        OLEFINS,
        [1, 0.1, 0.2, 1],
        [-1, 2 / 3, 0, 0],
        [0.01, 0.3, 0.1, 0.2],
        [1, 0.5, 0.5, 0.5],
    ),
}


def recycle(net, trace, purge, seed):
    """The trace starts at its own steady state, the first component and H2O 50 % high."""
    conserved, feed, makes, cut, back = net
    r = np.random.default_rng(seed)
    feed = np.array([*feed, trace]) * (1 + 0.3 * r.uniform(-1, 1, len(feed) + 1))
    rate, makes, cut = r.uniform(0.1, 2), np.array([*makes, 0.0]), np.array([*cut, 0.0])

    def law(n):
        made = n + makes * (n[0] * (1 - np.exp(-rate * 2 / n.sum())))
        return np.array([made * (1 - cut), made * cut])

    start = feed.copy()
    start[[0, -2]] *= 1.5
    start[-1] /= purge
    back = (1 - purge) * np.array([*back, 1.0])
    return Net(conserved, law, feed, start, back, 1e-6 * (seed % 2), seed)


def reacting():
    """3, 4. The bulk reacts, and the trace of H2 alone closes H against C and O."""
    for name, net in NETS.items():
        for traces in ((1e-18,), (1e-17, 1e-16), (1e-15,)):
            cases = list(itertools.product([net], traces, (0.05, 1e-3, 1e-4), range(40)))
            table(f"{name}, trace {traces}", cases, lambda case: recycle(*case).outcome())


def row():
    """8. The row of the trace in the derivative, at the start: entries of the other inputs."""
    for label in ("the brief's", "q <= -F", "A (n - F), q <= -F"):
        eb.project, most = RULES[label], 0.0
        for seed in range(40):
            case = recycle(NETS["4. 3 C2H4 = 2 C3H6"], 1e-17, 0.05, seed)
            entries = es.filled(case.block, [*case.start, *es.STATE])[4, :4]
            most = max(most, float(np.abs(entries).max()))
        print(f"8. {label:20s} largest entry of another flow in the row of H2: {most:.1e}")
    eb.project = AS_IT_IS


def refusals():
    """5. Exact models, a product below the roundoff: what stays open, over its limit, and p."""
    print("5. exact model, C6H14 made at 0.8e-13 of the flow in each outlet")
    for name, k, base in (
        ("A: H2O made, none in the feed", 1, [0.5, 0, 0.5, 0]),
        ("B: a trace of H2 used up by 93 %", 2, [0.5, 0.5, 19 * 1.6e-13 + 2.2e-13, 0]),
    ):
        for total in (1.0, 50.0, 300.0, 1e3, 1e4):
            n = np.array(base) * total
            f = np.array([(n + MAKES * 1.6e-13 * total) / 2] * 2)
            for label in (
                "as it is",
                "the brief's",
                "solved again",
                "q <= -F",
                "A (n - F), q <= -F",
            ):
                got = RULES[label](HEXANE, f, n)
                tests = eb.judge(HEXANE, f, n, got, 1e-5)
                left = tests.left_open
                print(
                    f"  {name}, {total:g} mol/s, {label:20s} w {got.factor[k]:9.2e}"
                    f" p {got.closed.sum(0)[k]:9.2e} correction passes {tests.correction.passes}"
                    f" open {left.value:.1e} limit {left.limit:.1e} {left.passes}"
                )


def allowed(conserved, answer, feed, got, defect):
    """The three tests with sum_c |A_ec q_c| over the components with w = 1 added to the third."""
    tests = AS_JUDGED(conserved, answer, feed, got, defect)
    left = np.abs(conserved.matrix @ (got.closed.sum(0) - feed))
    kept = np.where((got.flows.sum(0) > 0) & (got.factor == 1.0), np.abs(got.correction), 0.0)
    dust = len(answer) * eb.ROUNDOFF * got.total * conserved.row_size
    carried = np.maximum(conserved.size @ feed, conserved.size @ np.abs(answer).sum(0))
    limit = np.maximum(eb.OPEN_FLOW, eb.OPEN_SHARE * carried) + dust + conserved.size @ kept
    return tests._replace(left_open=eb._worst(conserved.rows, left, limit))


def remainder():
    """9. Claim 4: case A in a recycle that H2O and C6H14 leave; B at the end over the flow."""
    cut = np.array([0.0, 0.5, 0.2, 0.5])

    def law(n):
        made = n + MAKES * (1.6e-13 * n.sum())
        return np.array([made * (1 - cut), made * cut])

    last = "A (n - F), q <= -F"
    for label, judge in (
        ("as it is", AS_JUDGED),
        ("the brief's", AS_JUDGED),
        (last, AS_JUDGED),
        (last, allowed),
    ):
        eb.project, eb.judge = RULES[label], judge
        for total, purge in itertools.product((1.0, 1e2, 1e4), (0.05, 1e-3, 1e-4)):
            ended, most = Counter(), 0.0
            for seed in range(40):
                r = np.random.default_rng(seed)
                feed = np.array([0.5, 0, 0.5, 0]) * total * purge * (1 + 0.3 * r.uniform(-1, 1, 4))
                start = feed * r.uniform(1, 3, 4) * 0.4 / purge
                back = np.array([1 - purge, 0, 1 - purge, 0])
                case = Net(HEXANE, law, feed, start, back, 1e-6 * (seed % 2), seed)
                try:
                    outcome = case.outcome()
                except es.DomainError:
                    outcome = "start refused"
                ended[outcome] += 1
                if outcome == "CONVERGED":
                    most = max(most, case.balance / total)
            name = label + (", allowance" if judge is allowed else "")
            print(f"9. {name:30s} {total:g} mol/s, purge {purge:g} {dict(ended)} |B| {most:.1e}")
    eb.project, eb.judge = AS_IT_IS, AS_JUDGED


def bounds():
    """6. K = the largest row sum of |B^-1 A| over the bases B times the largest kappa_c, and the
    flow up to which the bound sum_c |A_ec| (1 + K) m d Sf / 0.9 stays within 'left open'.
    7. Claim 2 with the rules on."""
    sets = {name: np.array(rows, float) for name, rows in es.SETS.items()}
    sets["CHO with C6H14"] = HEXANE.matrix
    print("6. K, and the flow in mol/s up to which the bound stays within the limit")
    for name, a in sets.items():
        r, c = a.shape
        bases = [list(b) for b in itertools.combinations(range(c), r)]
        bases = [b for b in bases if abs(np.linalg.det(a[:, b])) > 1e-9]
        size = max(np.abs(np.linalg.solve(a[:, b], a)).sum(1).max() for b in bases)
        row = np.abs(a).sum(1)
        size *= max(1.0, es.conserved(a, range(c), "12345").room.max())
        over = (row * ((1 + size) / 0.9 - 1)).max() * 2e-13
        print(f"  {name:32s} K {size:5.1f}  {3.1e-10 / over:8.1f} mol/s")
    for label in ("the brief's", "q <= -F", "A (n - F), q <= -F"):
        rng, gap, met, low = np.random.default_rng(3), 0.0, 0, np.inf
        for _ in range(20000):
            made = 1e-13 * rng.uniform(0.3, 1.9)
            n = np.array([0.5, 1e-13 * rng.uniform(0, 1), 0.5, 0.0])
            f = np.maximum(n + MAKES * made, 0) * (1 + 1e-13 * rng.uniform(-1, 1, 4))
            f[1] *= rng.uniform(0.2, 1)
            f = np.array([f / 2, f / 2])
            got = RULES[label](HEXANE, f, n)
            if not (got.factor[(got.correction != 0) & (got.flows.sum(0) > 0)] == 1).any():
                continue
            df = rng.normal(size=(2, 4, 4))
            inputs = eb.Inputs(np.eye(4), n == 0, np.full(4, 0.1))
            dp, _ = eb.project_derivative(HEXANE, got, df, inputs)
            met, low = met + 1, min(low, got.closed[got.flows > 0].min())
            gap = max(gap, np.abs(HEXANE.matrix @ (dp.sum(0) - np.eye(4))).max())
        print(
            f"7. {label:20s} rule met {met} times: A sum dp - A dn {gap:.1e}, smallest p {low:.1e}"
        )


if __name__ == "__main__":
    wanted = sys.argv[1:]
    for key, part in (
        ("1", finding),
        ("3", reacting),
        ("5", refusals),
        ("6", bounds),
        ("8", row),
        ("9", remainder),
    ):
        if not wanted or key in wanted:
            part()
