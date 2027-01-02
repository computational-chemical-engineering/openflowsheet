"""X27-FIX2: the projection, its limits and the opening order after DC2 (`X27-external-models.md`,
5.2, 5.3, Revision 2). `project`, `d_project`, `limits` and `flow_order` are the reference code of
WO3 and WO5; the rest measures them, on the flowsheets of `dc1_check.py`, `dc2_check.py`, `fix1.py`
and `recycle.py`, which are used unchanged. The output is the last part of `measured.txt`. Run all
checks, or those named:

    PYTHONPATH=src:.:scripts python docs/design/prototypes/x27/fix2.py [check ...]
"""

from __future__ import annotations

import contextlib
import io
import sys
from collections import Counter
from itertools import permutations
from pathlib import Path
from typing import NamedTuple

import numpy as np
import scipy.sparse as sp

sys.path.insert(0, str(Path(__file__).parent))
import dc1_check as dc1  # noqa: E402
import dc2_check as dc2  # noqa: E402
import fix1  # noqa: E402

from openflowsheet.numerics.newton import Evaluation, Problem, solve_newton  # noqa: E402
from openflowsheet.numerics.scaling import Scaling  # noqa: E402
from openflowsheet.numerics.solve_record import Trace  # noqa: E402

DUST = 1e-13  # of the total flow: below it a flow is the roundoff of the model
OPEN, CORRECTION, NOTICE = 3.1e-10, 0.1, 1e-3
GAP = 1e-12  # step 3: what the derivative of a column may leave open
A5, C = dc1.A5, 6


# -- the reference code --------------------------------------------------------------------------


class Projected(NamedTuple):
    """One projected answer. `f`: the flows as used, after step 0; `own`: the correction that step
    0 itself caused; `total`: sum of the model's flows; `to`: the outlet that takes what passes."""

    p: np.ndarray
    w: np.ndarray
    f: np.ndarray
    q: np.ndarray
    own: np.ndarray
    passes: np.ndarray
    total: float
    to: int


def project(a, f, n):
    """The answer f (m, C) of the model for the inlet flows n (C), closed: A sum_j p_j = A n."""
    total, raw = f.sum(), f.sum(0)
    f = np.where(np.abs(f) > DUST * total, f, 0.0)
    to = int(np.argmax(f.sum(1)))
    size = np.abs(a)
    ratio = np.divide(size.sum(1)[:, None], size, out=np.zeros_like(size), where=size > 0).max(0)
    passes = (f.sum(0) == 0) & (n > 0) & (n <= len(f) * DUST * total * ratio)
    f[to, passes] = n[passes]
    flow = f.sum(0)
    right = np.column_stack([a @ n - a @ flow, a @ (raw - flow)])
    q, own = fix1.least(a, np.sqrt(flow), right).T
    w = 1.0 + np.divide(q, flow, out=np.zeros_like(q), where=flow > 0)
    return Projected(f * w, w, f, q, own, passes, total, to)


def d_project(a, got, df, dn, at_zero, typical):
    """dp (m, C, k) for the model's df (m, C, k); dn (C, k): the change of the inlet flows with each
    input; at_zero (k): the input is a flow and is 0 now; typical (k) > 0."""
    f, w, flow = got.f, got.w, got.f.sum(0)
    there = flow > 0
    leaves = at_zero & (df * typical > DUST * got.total)  # enters with this input, past the dust
    df = np.where((f == 0)[:, :, None] & ~leaves, 0.0, df)
    df[:, got.passes] = 0.0
    df[got.to, got.passes] = dn[got.passes]
    size = np.abs(df).sum(0)
    share = np.where(
        there[None, :, None],
        np.divide(f, flow, out=np.zeros_like(f), where=there)[:, :, None],
        np.divide(np.abs(df), size, out=np.zeros_like(df), where=size > 0),
    )
    db = a @ dn
    right = db - a @ (w[:, None] * df.sum(0))
    enters = np.where(there[:, None], 0.0, DUST * typical * size)
    plain = ~enters.any(0)
    q = np.zeros_like(size)
    if plain.any():
        q[:, plain] = fix1.least(a, np.sqrt(flow), right[:, plain])
    for i in np.flatnonzero(~plain):
        q[:, i] = fix1.least(a, np.sqrt(flow + enters[:, i]), right[:, [i]])[:, 0]
    dp = w[None, :, None] * df + share * q[None]
    gap = np.abs(a @ dp.sum(0) - db).max(0)
    for i in np.flatnonzero(gap > GAP * (1.0 + np.abs(a).sum(1).max() * size.max(0))):
        SEEN["passed"] += 1
        dp[:, :, i] = 0.0
        dp[got.to, :, i] = dn[:, i]
    return dp


def limits(a, f, n, got, delta):
    """The tests of a call that fail, and those components whose correction is a notice."""
    size = np.maximum(np.abs(a) @ n, np.abs(a) @ np.abs(f).sum(0))
    dust = len(f) * DUST * got.total
    allowed = dust * np.abs(a).sum(1)
    flow, part = got.f.sum(0), np.abs(got.q) - np.abs(got.own) - dust
    why = []
    if (np.abs(a @ (n - f.sum(0))) > delta * size + allowed).any():
        why.append("defect")
    if (part > CORRECTION * flow).any():
        why.append("correction")
    if (np.abs(a @ (got.p.sum(0) - n)) > np.maximum(OPEN, 1e-14 * size) + allowed).any():
        why.append("open")
    return why, np.flatnonzero(part > NOTICE * flow)


def flow_order(units):
    """{unit: (inlets, outlets)}: the units so that each comes after those that feed it directly,
    else in the order given; or the units that are left because of a closed ring."""
    left, order = dict(units), []
    while left:
        ready = [u for u in left if not any(set(left[v][1]) & set(left[u][0]) for v in left)]
        if not ready:
            return order, list(left)
        order.append(ready[0])
        del left[ready[0]]
    return order, []


# -- the same flowsheets with it -----------------------------------------------------------------

SEEN = {"passed": 0}
NOW = {"n": None, "rules": "fix2"}
REACTOR, NOTE = dc1.reactor, (fix1.project, fix1.d_project)


def reactor(n, *args, **more):
    """DC1's reactor; its inlet is kept, since DC1's flowsheet gives the projection b only."""
    NOW["n"] = np.real(n).copy()
    return REACTOR(n, *args, **more)


def as_fix1(a, f, b):
    if NOW["rules"] != "fix2":
        return NOTE[0](a, f, b)
    got = project(a, f, NOW["n"])
    return got.p, got.w


def d_as_fix1(a, f, w, df, db, typical=None):
    if NOW["rules"] == "note":
        return NOTE[1](a, f, w, df, db, typical)
    n, k = NOW["n"], df.shape[2]
    if NOW["rules"] == "1e-10":  # DC2's own correction
        size = 1.0 if typical is None else typical
        dust = (fix1.clean(f) == 0)[:, :, None] & (np.abs(df) * size <= 1e-10 * f.sum())
        return NOTE[1](a, f, w, np.where(dust, 0.0, df), db, typical)
    dn = np.eye(n.size, k)
    size = (
        np.r_[np.full(n.size, 0.1 * n.sum()), np.ones(k - n.size)] if typical is None else typical
    )
    return d_project(a, project(a, f, n), df, dn, np.r_[n == 0, np.zeros(k - n.size, bool)], size)


class External(fix1.External):
    """The unit of `recycle.py` with the projection of this file."""

    def values(self, u):
        NOW["n"] = np.array(u[:C])
        return super().values(u)

    def jacobian(self, u):
        NOW["n"] = np.array(u[:C])
        return super().jacobian(u)


dc1.reactor = reactor
dc1.project = fix1.project = as_fix1
dc1.d_project = fix1.d_project = d_as_fix1
fix1.External = External


def say(name, text):
    print(f"{name:<3} {text}", flush=True)


# -- claims 2 and 3 ------------------------------------------------------------------------------


def closure():
    """A sum dp = A dn for any df, two inlets, traces and absences; what the row of a 0 holds."""
    for scale in (1e-3, 1.0, 1e3, 1e5):
        for tiny in (False, True):
            rng, worst, other, value = np.random.default_rng(1), 0.0, 0.0, 0.0
            count, over, foreign, SEEN["passed"] = 0, 0, 0, 0
            for a in dc2.SETS.values():
                c = a.shape[1]
                for _ in range(700):
                    levels = [0, 0, -3, -6, -9, -12, -12.9, -14, -18]
                    f = scale * 10.0 ** rng.choice(levels, (2, c)) * rng.uniform(0.2, 1, (2, c))
                    f *= (rng.random(c) > 0.4) * (rng.random((2, c)) > 0.2)
                    if f.sum() < 0.2 * scale:
                        continue
                    n = f.sum(0) * (1 + 1e-6 * rng.uniform(-1, 1, c))
                    half = rng.choice([0.0, 0.3, 1.0], c)
                    u = np.r_[n * half, n * (1 - half)]
                    df = rng.normal(size=(2, c, 2 * c + 2)) * (rng.random((2, c, 2 * c + 2)) > 0.3)
                    if tiny:
                        df *= 10.0 ** rng.choice([0, -3, -6, -9, -12, -15, -20], (1, c, 2 * c + 2))
                    cancels = rng.random((c, 2 * c + 2)) > 0.7
                    df[1][cancels] = -df[0][cancels]
                    df[:, :, 2 * c :] *= np.array([scale / 300, scale / 1e5])
                    dn = np.hstack([np.eye(c), np.eye(c), np.zeros((c, 2))])
                    typical = np.r_[np.full(2 * c, 0.1 * n.sum()), 300.0, 1e5]
                    got = project(a, f, n)
                    zero = np.r_[u == 0, False, False]
                    dp = d_project(a, got, df, dn, zero, typical)
                    gap = np.abs(a @ (dp.sum(0) - dn)).max(0)
                    worst = max(worst, gap[: 2 * c].max())
                    over += int((gap[: 2 * c] > 1e-12).sum())
                    other = max(other, (gap * typical)[2 * c :].max() / scale)
                    value = max(value, np.abs(a @ (got.p.sum(0) - n)).max() / scale)
                    foreign += int((dp[:, :, ~zero][got.p == 0] != 0).any(1).sum())
                    count += 2 * c
            say(
                "C2",
                f"flow {scale:g} mol/s, df {'down to 1e-20' if tiny else 'of order 1'}, {count} "
                f"flow columns: open by at most {worst:.1e} per mol/s ({over} above 1e-12); T and "
                f"P by {other:.1e} of the flow per typical step; values {value:.1e} of the flow; "
                f"{SEEN['passed']} columns passed on; entries of an input above 0 in the row of a "
                f"flow 0: {foreign}",
            )


def one_sided():
    """dp against a quotient of p itself, where an absent component enters (claim 3)."""
    rng, gaps, h = np.random.default_rng(7), [], 1e-8
    for a in dc2.SETS.values():
        r, c = a.shape
        null = np.linalg.svd(a)[2][r:].T
        for _ in range(3000):
            flow = rng.uniform(0.1, 1, c) * (rng.random(c) > 0.5)
            i = int(rng.integers(c))
            made = np.eye(c)[i] + null @ rng.normal(size=c - r)
            if not flow.any() or flow[i] > 0 or (made[flow == 0] < 0).any():
                continue
            made = made * (1 + 1e-3 * rng.uniform(-1, 1, c))
            s = rng.uniform(0, 1, c)
            f, df = np.array([flow * s, flow * (1 - s)]), np.array([made * s, made * (1 - s)])
            n = flow * (1 + 1e-6 * rng.uniform(-1, 1, c))
            dn = np.eye(c)[i]
            got = project(a, f, n)
            if np.abs(a @ (got.p.sum(0) - n)).max() > OPEN:
                continue
            dp = d_project(a, got, df[:, :, None], dn[:, None], np.array([True]), np.ones(1))
            quotient = (project(a, f + h * df, n + h * dn).p - got.p) / h
            gaps.append(np.abs(dp[:, :, 0] - quotient).max())
    say(
        "C3",
        f"{len(gaps)} cases where an absent component enters, model derivative wrong by 1e-3: dp "
        f"against the quotient of p: largest {max(gaps):.1e}, median {np.median(gaps):.1e}",
    )


# -- H1: a cleaned flow --------------------------------------------------------------------------


def tally(rules, seeds=40, lift=0.5, **options):
    """DC1's recycle from starts between 0 and `lift` above the feed."""
    NOW["rules"], ended, its, left, rest = rules, Counter(), 0, 0.0, 0
    base = options.pop("base", None)
    for seed in range(seeds):
        start = (dc1.FEED if base is None else base) * (
            1 + np.random.default_rng(seed).uniform(0, lift, C)
        )
        problem, z, *_ = dc1.flowsheet(full=True, start=start, **options)
        found, _, x = fix1.from_state(problem, z)
        ended[found.outcome] += 1
        its, left = max(its, found.iterations), max(left, fix1.balance(x))
        rest += int(found.converged and x[C] > 0)
    NOW["rules"] = "fix2"
    return f"{dict(ended)} it {its}", left, rest


def dust():
    """DC2's 3b and 3c; then an inert trace of which the permeate's part is cleaned."""
    for rate in (30.0, 48.0, 100.0, 600.0, 1e5):
        for eps in (0.0, 1e-6):
            old, new = (tally(r, rate=rate, eps=eps) for r in ("note", "fix2"))
            say(
                "H1",
                f"CO slip exp(-{rate:g}), eps {eps:g}: the note's {old[0]} | now {new[0]}, "
                f"element {new[1]:.1e} mol/s, CO above 0 in {new[2]}",
            )
    for trace in (1e-8, 1e-10, 1e-12, 1e-14, 1e-16, 0.0):
        for share, first in ((0.02, 1.0), (1e-5, 1.0), (1e-5, 1e2), (1e-5, 1e9)):
            feed, cut = dc1.FEED.copy(), dc1.CUT.copy()
            feed[4], cut[4] = trace, share
            base = feed.copy()
            base[4] = max(trace, 1e-18) * first
            text = [
                f"{r}: {tally(r, feed=feed, base=base, cut=cut)[0]}"
                for r in ("note", "1e-10", "fix2")
            ]
            say(
                "H1",
                f"inert {trace:g} mol/s, {share:g} of it permeates, start {base[4]:g}: "
                + " | ".join(text),
            )
    for name, share in (("equal outlets", 0.5), ("outlet 1 empty", 1.0), ("outlet 2 empty", 0.0)):
        feed = dc1.FEED.copy()
        feed[4] = 1e-15
        text = tally("fix2", feed=feed, base=feed, cut=np.full(C, share))
        say("H1", f"{name}, inert 1e-15 mol/s: {text[0]}, element {text[1]:.1e} mol/s")
    for k0, rise in ((31, 1), (100, 1), (100, -10), (600, 10)):
        say("H1", f"slip exp(-{k0}), T {rise:+d} K: {heated(k0, rise)}")


def traces():
    """Random recycles: CO2, H2, N2, H2S from 1e-18 to 0.1 mol/s or absent, shares from 1e-12 to 1,
    CO partly converted or converted to below the dust; the traces start up to 1e3 times off."""
    for rules in ("note", "1e-10", "fix2"):
        ended, by, left, its, NOW["rules"] = Counter(), Counter(), 0.0, 0, rules
        for seed in range(600):
            r = np.random.default_rng(seed)
            feed, cut = dc1.FEED.copy(), 10.0 ** r.uniform(-12, 0, C)
            feed[2:] = 10.0 ** r.uniform(-18, -1, 4) * (r.random(4) > 0.2)
            start = feed * np.r_[1 + r.uniform(0, 0.5, 2), 10.0 ** r.uniform(-3, 3, 4)]
            start[2:] = np.minimum(start[2:], 0.2)
            rate = float(10 ** r.uniform(-1, 0.5) if seed % 2 else 10 ** r.uniform(1.5, 3))
            o = {"purge": float(10 ** r.uniform(-2, 0)), "eps": float(r.choice([0, 1e-6]))}
            problem, z, *_ = dc1.flowsheet(
                full=True, feed=feed, start=start, cut=cut, rate=rate, **o
            )
            found, _, x = fix1.from_state(problem, z)
            ended[found.outcome] += 1
            by.update(problem.variable_ids.index(v) % C for v in found.blocked_by)
            if found.converged:
                left, its = max(left, fix1.balance(x)), max(its, found.iterations)
        say(
            "H1",
            f"600 random recycles, rules {rules}: {dict(ended)}, blocked by component {dict(by)}; "
            f"element {left:.1e} mol/s, at most {its} iterations",
        )
    NOW["rules"] = "fix2"


def floors():
    """H6: an absent component enters the second outlet; a parameter at which a product starts."""
    a, n = dc2.SETS["CHO: H2 CO CO2 H2O CH4"], np.array([0, 0, 1.0, 0, 0])
    got = project(a, np.array([n, 0 * n]), n)
    df = np.zeros((2, 5, 1))
    df[1, 1, 0] = 1.001
    for size in (0.1, 0.01, 1e-6):
        dp = d_project(a, got, df, np.eye(5)[:, [1]], np.array([True]), np.array([size]))
        say("H6", f"CO enters into outlet 2, typical {size:g}: dp of CO by outlet {dp[:, 1, 0]}")


def heated(k0, rise):
    """DC2's smallest case: one reactant, slip exp(-k), k = k0 exp(0.02 T); the row T = `rise`."""
    a, n, k_at = np.ones((1, 2)), np.array([1.0, 0.0]), lambda t: k0 * np.exp(0.02 * t)

    def model(t):
        k = k_at(t)
        got = project(a, np.array([[np.exp(-k), 1 - np.exp(-k)]]), n)
        df = np.array([[[-np.exp(-k) * k * 0.02], [np.exp(-k) * k * 0.02]]])
        zero, size = np.array([False]), np.array([300.0])
        return got.p[0], d_project(a, got, df, np.zeros((2, 1)), zero, size)[0, :, 0]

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


# -- H2: the limits ------------------------------------------------------------------------------


def told(a, f, n, delta=1e-5):
    got = project(a, np.atleast_2d(f), n)
    why, notice = limits(a, np.atleast_2d(f), n, got, delta)
    return f"refused by {why}" if why else f"accepted, notice on {[int(c) for c in notice]}"


def refusals():
    for total, trace, share in (
        (4.12, 1e-15, 0.0),
        (4.12, 2e-12, 0.02),
        (4.12, 2e-12, 0.15),
        (4.12, 1e-8, 4e-5),
        (1e4, 5e-10, 0.0),
    ):
        n = dc1.FEED * total / 4.12
        n[4] = trace
        f = REACTOR(n, 0.0, cut=np.where(np.arange(C) == 4, share, dc1.CUT))
        say(
            "H2",
            f"5a, exact model, flow {total:g}, N2 {trace:g} mol/s, {share:g} permeates: "
            f"{told(A5, f, n)}",
        )
    for made in (False, True):
        rng, old, new, notes, count = np.random.default_rng(3), 0, Counter(), 0, 0
        for a in dc2.SETS.values():
            c = a.shape[1]
            null = np.linalg.svd(a)[2][len(a) :].T
            null = null / np.abs(null).max(0)
            for _ in range(2000):
                n = 10.0 ** rng.uniform(-18, 0, c)
                n[rng.integers(c)] = 1.0
                out = n.copy()
                if made:  # an exact reactor: reactions run to between 0 and all of their reactant
                    for v in (null * rng.choice([-1, 1], null.shape[1])).T:
                        room = np.min(-out[v < -1e-9] / v[v < -1e-9])
                        out = np.maximum(out + v * room * rng.choice([0.5, 0.99, 1.0]), 0.0)
                s = 10.0 ** rng.uniform(-8, 0, c)
                f, count = np.array([out * (1 - s), out * s]), count + 1
                got = project(a, f, n)
                why, notice = limits(a, f, n, got, 1e-5)
                NOW["rules"] = "note"
                old, notes = old + bool(dc2.tests(a, f, n)), notes + bool(notice.size and not why)
                NOW["rules"] = "fix2"
                new.update([" and ".join(why) or "accepted"])
        say(
            "H2",
            f"5b, {count} exact {'reactors' if made else 'splitters'}, traces to 1e-18: the "
            f"note refuses {old} | now {dict(new)}, notices {notes}",
        )
    n = dc1.FEED.copy()
    f = REACTOR(n, 0.0)
    half = REACTOR(n, 0.0, rate=1.5)
    moved = np.array([f[0] + 0.5 * f[1], 0.5 * f[1]])
    say(
        "H2",
        f"wrong model, CO slip {half[0][0] / f[0][0]:.1f} times too high: {told(A5, half, n)}",
    )
    say("H2", f"wrong model, half of the permeate in the retentate: {told(A5, moved, n)}")
    for trace, error in ((0.02, 2e-5), (1e-6, 1e-4), (1e-9, 1e-2), (1e-11, 0.05), (1e-12, 0.9)):
        n[4] = trace
        f = REACTOR(n, 0.0)
        f[:, 4] *= 1 - error
        say("H2", f"wrong model, N2 {trace:g} mol/s of 4.1, {error:g} of it lost: {told(A5, f, n)}")
    a = dc2.SETS["CH: H2 C2H4 C3H6 C2H6"]
    for trace in (1e-3, 1e-4, 1e-5, 1e-12, 1e-14, 0.0):  # fix1's lines F7, one outlet
        n = np.array([trace, 1.0, 0.5, 0.0])
        lost = 0.5e-6 * (a[1] @ n)
        f = n - np.array([lost, 0, 0, 0]) if trace >= 1e-5 else n + np.array([0, -1, 0, 1]) * lost
        say("H2", f"olefins, H2 {trace:g}, 1e-6 of H open, delta 1e-6: {told(a, f, n, 1.0001e-6)}")
    a, n = dc2.SETS["shift only: CO H2O CO2 H2"], np.array([1.0, 3.0, 0.05, 0.05])
    f = (n + 0.9 * np.array([-1, -1, 1, 1])) * (1 + 1e-6 * np.array([0, 0, 1, -1]))
    say(
        "H2", f"shift, a row CO2 - H2 that is 0 in the feed, delta 1e-6: {told(a, f, n, 1.0001e-6)}"
    )


# -- H3: the opening order -----------------------------------------------------------------------


class Net(dc2.Net):
    """DC2's flowsheets, and `mixers` {outlet: inlet}: a mixer with one inlet on a connection."""

    def __init__(self, streams, units, back=(), mixers=None):
        super().__init__(streams, units, back)
        self.mixers = mixers or {}

    def values(self, x):  # its rows at the flow tolerance, whatever `solve` gives them
        more = [
            (x[self.at[o]] - x[self.at[i]]) * dc2.TAU / dc2.FLOW_TOL for o, i in self.mixers.items()
        ]
        return np.concatenate([super().values(x), *more])

    def jacobian(self, x):
        rows = [super().jacobian(x)]
        for o, i in self.mixers.items():
            rows.append(np.zeros((C, self.size)))
            rows[-1][:, self.at[o]] = np.eye(C) * dc2.TAU / dc2.FLOW_TOL
            rows[-1][:, self.at[i]] -= np.eye(C) * dc2.TAU / dc2.FLOW_TOL
        return np.vstack(rows)

    def opened(self, x, order):
        x = super().opened(x, order)
        if order is self.units:  # only `stored` asks this: it iterates to the solution
            for o, i in self.mixers.items():
                x[self.at[o]] = x[self.at[i]]
        return x


CHAIN = dc2.SERIES | {"E3": (("b",), ("c", "z"))}
NETS = {
    "E1 to E2": (Net("maubv", dc2.SERIES), (("E1", "E2"), ("E2", "E1"))),
    "E1 to E2 in a recycle": (
        Net("maubv", dc2.SERIES, (("b", 0.5),)),
        (("E1", "E2"), ("E2", "E1")),
    ),
    "E1 to E2 to E3 in a recycle": (
        Net("maubvcz", CHAIN, (("c", 0.5),)),
        tuple(permutations(CHAIN)),
    ),
    "E1 and E2 feed each other": (
        Net("maubv", dc2.SERIES | {"E1": (("m", "v"), ("a", "u"))}),
        (("E1", "E2"), ("E2", "E1")),
    ),
    "the same, a mixer on one connection": (
        Net("maubvw", dc2.SERIES | {"E1": (("m", "w"), ("a", "u"))}, mixers={"w": "v"}),
        (("E1", "E2"), ("E2", "E1")),
    ),
    "E1 feeds itself": (Net("mau", {"E1": (("m", "u"), ("a", "u"))}), (("E1",),)),
    "the same, a mixer on the connection": (
        Net("mauw", {"E1": (("m", "w"), ("a", "u"))}, mixers={"w": "u"}),
        (("E1",),),
    ),
}


def opening():
    """A stored solution, the feed a little higher: the largest |B| of the state accepted."""
    for name, (net, plans) in NETS.items():
        for plan in plans:
            order, ring = flow_order({u: net.units[u] for u in plan})
            if ring:
                say(
                    "H3",
                    f"{name}, plan {' '.join(plan)}: refused, external_ring({', '.join(ring)})",
                )
                continue
            left, its, ends = [], [], Counter()
            for change in (1e-7, 1e-6, 5e-6, 0.3):
                net.feed = dc1.FEED.copy()
                start = net.stored()
                net.feed = dc1.FEED * (1 + change)
                start[net.at["m"]] = net.mixed(start)
                found, _, x = net.solve(net.opened(start, order))
                left.append(max(net.open_by(x, u) for u in net.units))
                its.append(found.iterations)
                ends[found.outcome] += 1
            say(
                "H3",
                f"{name}, plan {' '.join(plan)}, opened {' '.join(order)}: {dict(ends)}, it "
                f"{its} at a feed higher by 1e-7, 1e-6, 5e-6, 0.3; |B| {max(left):.1e} mol/s",
            )


# -- the restart that moves an inlet -------------------------------------------------------------


def restart():
    """An inlet moved by up to 3.1e-8 per component at the end (a flash outlet set to 0), and the
    closing opening: the rule applied once more to that end state."""
    worst, again, its = 0.0, 0.0, 0
    for seed in range(40):
        problem, z, raw, _ = dc1.flowsheet(full=True, eps=1e-6, seed=seed)
        x = fix1.from_state(problem, z)[2]
        x[:C] = np.maximum(x[:C] - 3.0e-8 * np.random.default_rng(seed).uniform(0.5, 1, C), 0.0)
        found, _, x = fix1.from_state(problem, x)
        worst = max(worst, fix1.balance(x))
        found, _, x = fix1.from_state(problem, fix1.opened(x, raw))
        again, its = max(again, fix1.balance(x)), max(its, found.iterations)
        assert found.converged
    say(
        "S",
        f"an inlet moved by 1.5e-8 to 3e-8 mol/s per component after the solve, 40 cases: |B| "
        f"{worst:.1e} mol/s; opened once more: {again:.1e}, at most {its} iterations more",
    )


# -- H4, not solved here -------------------------------------------------------------------------


def steep():
    """A reactant whose slip falls steeply, above the dust: how often the core blocks."""
    for rate in (3.0, 5.0, 8.0, 12.0, 16.0, 20.0, 25.0, 28.0):
        say(
            "H4",
            f"recycle, CO slip exp(-{rate:g}), start 0 to 50 % above the feed: "
            f"{tally('fix2', rate=rate)[0]}; 0 to 5 %: {tally('fix2', rate=rate, lift=0.05)[0]}",
        )
    for k0, rise in (
        (3, 10),
        (3, 30),
        (5, 10),
        (10, 3),
        (10, 10),
        (10, -10),
        (20, 1),
        (20, 3),
        (20, 10),
    ):
        say("H4", f"slip exp(-{k0}) = {np.exp(-k0):.0e}, T {rise:+d} K: {heated(k0, rise)}")


# -- the earlier cases again ---------------------------------------------------------------------


def again(check, old, new):
    text = io.StringIO()
    with contextlib.redirect_stdout(text):
        check()
    for line in text.getvalue().splitlines():
        if line.startswith(old):
            say(new, line[len(old) :].strip())


def cases():
    again(fix1.cases, "F2", "R2")


def small():
    again(fix1.warm, "F4", "R4")
    again(fix1.enters, "F5 new,", "R5")
    again(fix1.damped, "F8", "R8")


def rough():
    ended, gap, left, short = Counter(), 0.0, 0.0, 0
    for seed in range(400):
        r = np.random.default_rng(seed)
        o = {"strong": float(r.uniform(0, 6)), "purge": float(10 ** r.uniform(-2, -0.3))}
        problem, z, raw, _ = dc1.flowsheet(full=True, eps=1e-6, shake=5000 + seed, **o)
        found, alphas, x = fix1.from_state(problem, z)
        gap = max(gap, abs(fix1.balance(x) - np.prod([1 - t for t in alphas]) * fix1.balance(z)))
        short += any(t < 1 for t in alphas)
        found, _, x = fix1.from_state(problem, fix1.opened(z, raw))
        ended[found.outcome] += 1
        left = max(left, fix1.balance(x))
    say(
        "R3",
        f"400 rough starts, opened: {dict(ended)}, element {left:.1e} mol/s; outlets as given, "
        f"{short} with a shortened step: off the product of (1 - alpha) by {gap:.1e} mol/s",
    )


def recycles():
    again(fix1.recycles, "F1", "R1")


if __name__ == "__main__":
    CHECKS = (
        closure,
        one_sided,
        dust,
        traces,
        floors,
        refusals,
        opening,
        restart,
        steep,
        cases,
        small,
        rough,
        recycles,
    )
    for check in CHECKS:
        if len(sys.argv) < 2 or check.__name__ in sys.argv[1:]:
            check()
