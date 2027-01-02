"""The projection of an external unit's answer, its derivative and its limits (X27-WO3; gates G4 and
G20 of `docs/design/X27-external-models.md`). The cases and seeds are those of `closure`,
`one_sided`, `floors` and `refusals` in `docs/design/prototypes/x27/fix2.py`, `claim_1` in
`dc1_check.py` and `one_sided` in `dc2_check.py`. Where a value is expected, it is from rationals or
60 digits (this file's own algebra), from a quotient, or a balance that the inlets give."""

from __future__ import annotations

from collections.abc import Callable
from decimal import Decimal, localcontext
from fractions import Fraction as Q
from typing import Any

import numpy as np
import pytest
from external_sheets import CUT, ELEMENTS, FEED, ROWS, SETS, SHIFT, filled, reactor

from openflowsheet.units_v2.external_block import (
    OPEN_FLOW,
    Conserved,
    ExternalAnswer,
    ExternalBlock,
    ExternalCalls,
    ExternalInterface,
    ExternalPort,
    Inputs,
    Movable,
    judge,
    project,
    project_derivative,
)

# -- this file's own exact algebra: numbers are rationals or decimals -----


def solved(matrix: Any, right: Any) -> Any:
    """A solution of matrix x = right by elimination, free unknowns 0, or None."""
    size, pivots = len(right), []
    rows = [[*row, right[i]] for i, row in enumerate(matrix)]
    for column in range(size):
        k = len(pivots)
        at = max(range(k, size), key=lambda i: abs(rows[i][column]), default=None)
        if at is None or rows[at][column] == 0:
            continue
        rows[k], rows[at] = rows[at], rows[k]
        rows[k] = [v / rows[k][column] for v in rows[k]]
        for i in range(size):
            if i != k:
                rows[i] = [x - rows[i][column] * y for x, y in zip(rows[i], rows[k], strict=True)]
        pivots.append(column)
    if any(rows[i][size] != 0 for i in range(len(pivots), size)):
        return None
    found = [right[0] * 0] * size
    for i, column in enumerate(pivots):
        found[column] = rows[i][size]
    return found


def exact_closed(a: Any, f: Any, n: Any) -> Any:
    """p_jc = f_jc (1 + a_c . lambda), (A diag F A^T) lambda = A (n - F), in the numbers given."""
    r, c = range(len(a)), range(len(a[0]))
    flow = [sum(row[k] for row in f) for k in c]
    m = [[sum(a[i][k] * a[e][k] * flow[k] for k in c) for e in r] for i in r]
    x = solved(m, [sum(a[i][k] * (n[k] - flow[k]) for k in c) for i in r])
    return x and [[row[k] * (1 + sum(a[i][k] * x[i] for i in r)) for k in c] for row in f]


def rational(array: Any) -> Any:
    return [[Q(float(v)) for v in row] for row in np.atleast_2d(array)]


def moved(base: Any, step: Any, change: Any) -> Any:
    return [
        [x + step * y for x, y in zip(u, v, strict=True)] for u, v in zip(base, change, strict=True)
    ]


# -- claims 1 to 3 -----


def test_claim_1_against_rationals() -> None:
    """All components present: the closed flows and the derivative against an exact quotient."""
    rng, count, values, slopes = np.random.default_rng(27), 0, 0.0, 0.0

    def small() -> Q:
        return Q(int(rng.integers(-9, 10)), int(rng.integers(1, 8)))

    for name, a in SETS.items():
        c = len(a[0])
        for _ in range(40):
            f = [[abs(small()) * Q(10) ** int(rng.integers(-6, 1)) for _ in range(c)] for _ in "12"]
            flow = [x + y for x, y in zip(*f, strict=True)]
            if min(flow) <= 0:
                continue
            n = [[x * (1 + small() / 10**5) for x in flow]]
            # the derivative of a flow that is 0 is taken as 0 (step 0)
            df = [[small() * x * (y > 0) for x, y in zip(flow, row, strict=True)] for row in f]
            dn = [[small() for _ in flow]]
            t = Q(1, 10**30)
            up, down = (exact_closed(a, moved(f, s, df), moved(n, s, dn)[0]) for s in (t, -t))
            slope = np.array(moved(up, -1, down) / np.array(2 * t), float)
            exact = exact_closed(a, f, n[0])
            kept = moved([[x + y for x, y in zip(*exact, strict=True)]], -1, n)[0]
            assert all(sum(x * y for x, y in zip(row, kept, strict=True)) == 0 for row in a)
            got = project(ROWS[name], np.array(f, float), np.array(n[0], float))
            dp, replaced = project_derivative(
                ROWS[name],
                got,
                np.array(df, float)[:, :, None],
                Inputs(np.array(dn, float).T, np.array([False]), np.ones(1)),
            )
            assert replaced == ()
            values = max(values, np.abs(got.closed - np.array(exact, float)).max())
            scale = max(1.0, np.abs(slope).max())
            slopes, count = max(slopes, np.abs(dp[:, :, 0] - slope).max() / scale), count + 1
    assert count > 150
    assert values < 1e-13
    assert slopes < 1e-11


def _closure_case(rng: Any, conserved: Conserved, scale: float, tiny: bool) -> Any:
    """One case of `closure`: (f, n, df, dn, zero inputs, typical), or None."""
    c = conserved.matrix.shape[1]
    f = scale * 10.0 ** rng.choice([0, 0, -3, -6, -9, -12, -12.9, -14, -18], (2, c))
    f = f * rng.uniform(0.2, 1, (2, c))
    f *= (rng.random(c) > 0.4) * (rng.random((2, c)) > 0.2)
    if f.sum() < 0.2 * scale:
        return None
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
    return f, n, df, dn, np.r_[u == 0, False, False], typical


@pytest.mark.parametrize("tiny", [False, True])
@pytest.mark.parametrize("scale", [1e-3, 1.0, 1e3, 1e5])
def test_claim_2_for_any_derivative(scale: float, tiny: bool) -> None:
    """G4: A sum dp = A dn with two inlets, traces and absences, whatever df is."""
    rng, gaps, other, value, replaced = np.random.default_rng(1), [], 0.0, 0.0, 0
    for conserved in ROWS.values():
        a, c = conserved.matrix, conserved.matrix.shape[1]
        for _ in range(700):
            case = _closure_case(rng, conserved, scale, tiny)
            if case is None:
                continue
            f, n, df, dn, zero, typical = case
            got = project(conserved, f, n)
            dp, changed = project_derivative(conserved, got, df, Inputs(dn, zero, typical))
            gap = np.abs(a @ (dp.sum(0) - dn)).max(0)
            gaps.append(gap[: 2 * c])
            other = max(other, (gap * typical)[2 * c :].max() / scale)
            value = max(value, np.abs(a @ (got.closed.sum(0) - n)).max() / scale)
            replaced += len(changed)
            # no entry of an input above 0 in the row of a flow 0: the core keeps it on its bound
            assert not dp[:, :, ~zero][got.closed == 0].any()
    flat = np.concatenate(gaps)
    assert flat.size == (20460 if tiny else 19922)  # the cases of `fix2.py`
    assert flat.max() <= 1e-11
    assert (flat > 1e-12).mean() <= 1e-3
    assert replaced > 900
    assert other < 1e-13
    assert value < 1e-13


def test_claim_3_against_a_quotient() -> None:
    """Where an absent component enters, dp is the one-sided derivative of p itself."""
    rng, gaps, h = np.random.default_rng(7), [], 1e-8
    for conserved in ROWS.values():
        a = conserved.matrix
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
            n, dn = flow * (1 + 1e-6 * rng.uniform(-1, 1, c)), np.eye(c)[i]
            got = project(conserved, f, n)
            if np.abs(a @ (got.closed.sum(0) - n)).max() > OPEN_FLOW:
                continue
            dp, _ = project_derivative(
                conserved, got, df[:, :, None], Inputs(dn[:, None], np.array([True]), np.ones(1))
            )
            after = project(conserved, f + h * df, n + h * dn).closed
            gaps.append(np.abs(dp[:, :, 0] - (after - got.closed) / h).max())
    assert len(gaps) == 2314
    assert max(gaps) <= 2e-5


def _entering_case(rng: Any, a: Any, null: Any, trace: float) -> Any:
    """DC2's 3a: (f, df, n, i) with component i absent and entering, or None."""
    r, c = a.shape
    flow = rng.uniform(0.1, 1, c) * (rng.random(c) > 0.5)
    flow *= np.where(rng.random(c) > 0.75, trace, 1.0)
    i = int(rng.integers(c))
    made = np.eye(c)[i] + null @ rng.normal(size=c - r)
    if flow.sum() < 0.1 or flow[i] > 0 or (made[flow == 0] < 0).any():
        return None
    made = made * (1 + 1e-3 * rng.uniform(-1, 1, c))
    s = rng.uniform(0.05, 0.95, c)
    f = np.array([flow * s, flow * (1 - s)])
    if ((f > 0) & (f <= 1e-13 * f.sum())).any():
        return None
    return f, np.array([made * s, made * (1 - s)]), flow, i


@pytest.mark.parametrize(
    ("trace", "bound"), [(1.0, 2e-5), (1e-4, 2e-5), (1e-8, 2e-5), (1e-12, 3e-4)]
)
def test_claim_3_against_rationals(trace: float, bound: float) -> None:
    """DC2's 3a: an absent component enters beside traces, against the exact quotient at 1e-60.
    The model's derivative is wrong by 1e-3. DC2 measured 1.1e-5, 7.3e-6, 7.3e-6 and 2.2e-4: a
    trace of 1e-12 weighs as little as the component that enters, and takes part of its error."""
    rng, h, count, values, slopes = np.random.default_rng(1), Q(1, 10**60), 0, 0.0, 0.0
    for name, conserved in ROWS.items():
        a = conserved.matrix
        null = np.linalg.svd(a)[2][len(a) :].T
        rows = [[Q(v) for v in row] for row in SETS[name]]
        for _ in range(250):
            case = _entering_case(rng, a, null, trace)
            if case is None:
                continue
            f, df, flow, i = case
            lift = 1e-6 * rng.uniform(-1, 1, flow.size)
            fq, dq, n = rational(f), rational(df), rational(f.sum(0) * (1 + lift))
            step = [[Q(int(k == i)) for k in range(flow.size)]]
            before = exact_closed(rows, fq, n[0])
            after = exact_closed(rows, moved(fq, h, dq), moved(n, h, step)[0])
            if before is None or after is None:
                continue
            true = np.array(moved(after, -1, before) / np.array(h), float)
            got = project(conserved, f, np.array(n[0], float))
            dp, _ = project_derivative(
                conserved,
                got,
                df[:, :, None],
                Inputs(np.array(step, float).T, np.array([True]), np.array([0.1 * flow.sum()])),
            )
            values = max(values, np.abs(got.closed - np.array(before, float)).max())
            slopes, count = max(slopes, np.abs(dp[:, :, 0] - true).max()), count + 1
    assert count > 100
    assert values < 1e-13
    assert slopes <= bound


def test_an_absent_inert_enters() -> None:
    """G4, DC1's case: its derivative is 1 to 1e-12, though the model's is off by 1e-3."""
    two, n = Conserved(("1", "2"), ("A", "B"), np.eye(2)), np.array([1.0, 0.0])
    got = project(two, n[None], n)
    df = np.array([[[1.0, 0.0], [0.0, 1.001]]])
    dp, replaced = project_derivative(
        two, got, df, Inputs(np.eye(2), np.array([False, True]), np.full(2, 0.1))
    )
    assert abs(dp[0, 1, 1] - 1.0) <= 1e-12
    assert replaced == ()


@pytest.mark.parametrize("typical", [0.1, 0.01, 1e-6])
def test_an_entering_component_stays_in_its_outlet(typical: float) -> None:
    """H6: CO enters into outlet 2, whatever its typical flow."""
    conserved, n = ROWS["CHO: H2 CO CO2 H2O CH4"], np.array([0, 0, 1.0, 0, 0])
    got, df = project(conserved, np.array([n, 0 * n]), n), np.zeros((2, 5, 1))
    df[1, 1, 0] = 1.001
    dp, replaced = project_derivative(
        conserved, got, df, Inputs(np.eye(5)[:, [1]], np.array([True]), np.array([typical]))
    )
    assert dp[:, 1, 0] == pytest.approx([0.0, 1.0], abs=1e-12)
    assert replaced == ()


def test_a_component_that_the_model_keeps_passes_to_the_largest_outlet() -> None:
    """Step 3: no derivative for an entering CO; and H2 that is made from nothing is
    taken back without it."""
    conserved, n = ROWS["CHO: H2 CO CO2 H2O CH4"], np.array([0, 0, 1.0, 0, 0])
    got, df = project(conserved, np.array([0.3 * n, 0.7 * n]), n), np.zeros((2, 5, 2))
    df[0, 0, 1] = 1.0
    dn = np.zeros((5, 2))
    dn[1, 0] = 1.0
    dp, replaced = project_derivative(
        conserved, got, df, Inputs(dn, np.array([True, True]), np.array([0.1, 1.0]))
    )
    assert replaced == (0,)
    assert dp[1, :, 0].tolist() == dn[:, 0].tolist()
    assert not dp[0].any()
    assert not dp[:, :, 1].any()


def test_a_component_of_which_nothing_is_left_passes() -> None:
    """Step 0 (c): up to m d sum(f) kappa_c the inlet's flow goes on, with derivative 1."""
    conserved = ROWS["CHO: H2 CO CO2 H2O CH4"]
    # H2 stands in the H row only, 2 of 8: kappa 4; CO in C and O, 1 of 3 and 1 of 4: kappa 4
    assert conserved.room.tolist() == [4.0, 4.0, 3.0, 4.0, 3.0]
    f = np.array([[0, 0, 0.3, 0, 0], [0, 0, 0.7, 0, 0]])
    for share, passes in ((0.99, True), (1.01, False)):
        n = np.array([share * 2 * 1e-13 * 4, 0, 1.0, 0, 0])
        got = project(conserved, f, n)
        assert got.passed.tolist() == [passes, False, False, False, False]
        assert got.outlet == 1
        assert got.flows[:, 0].tolist() == [0.0, n[0] if passes else 0.0]
        dn = np.eye(5)[:, [0]]
        dp, replaced = project_derivative(
            conserved, got, np.full((2, 5, 1), 0.0), Inputs(dn, np.array([False]), np.array([0.1]))
        )
        assert dp[:, 0, 0] == pytest.approx([0.0, 1.0], abs=1e-12)
        assert replaced == (() if passes else (0,))


# -- G4: the block's derivative against 60 digits -----

LEAKS = (0.0, 0.01, 0.1, 1.5, 0.02, 0.0)


def two_feeds(u: Any, exp: Callable[[Any], Any], number: Callable[[Any], Any]) -> list[Any]:
    """A reactor with two inlets and a permeate in any kind of number: u is n_a (6), T_a, P_a,
    n_b (6), T_b, P_b, the volume. Its balances are open by some 1e-6, smoothly."""
    a, t_a, p, b, t_b, volume = u[:6], u[6], u[7], u[8:14], u[14], u[16]
    n = [x + y for x, y in zip(a, b, strict=True)]
    total = sum(n[1:], n[0])
    t = (sum(a[1:], a[0]) * t_a + sum(b[1:], b[0]) * t_b) / total
    load = number(8) * volume / total
    x = 1 - exp(-load * exp(number(-6000) * (1 / t - 1 / number(650))))
    made = [v + number(s) * n[0] * x for v, s in zip(n, SHIFT, strict=True)]
    made = [v * (1 + number(k - 2) * t / number(10**9)) for k, v in enumerate(made)]
    stays = [exp(-number(k) * p / number(2000000) * volume / total) for k in LEAKS]
    hot = t + number(1200) * n[0] * x / total
    one = [v * s for v, s in zip(made, stays, strict=True)]
    two = [v * (1 - s) for v, s in zip(made, stays, strict=True)]
    return [*one, hot, *two, hot - p / number(10**5), p - total * total * volume, p / 20]


def _two_feeds_model(question: Any, purpose: str) -> ExternalAnswer:
    u = np.array(question, dtype=float)
    y = [float(v) for v in two_feeds(u, np.exp, float)]
    if purpose != "jacobian":
        return ExternalAnswer("ok", y)
    columns = [
        [complex(v).imag / 1e-30 for v in two_feeds(u + 1e-30j * row, np.exp, float)]
        for row in np.eye(u.size)
    ]
    return ExternalAnswer("ok", y, np.array(columns).T.tolist())


def _reference(u: list[Decimal]) -> list[Decimal]:
    """The closed answer in decimals."""
    y = two_feeds(u, lambda v: v.exp(), lambda v: Decimal(str(v)))
    n = [x + z for x, z in zip(u[:6], u[8:14], strict=True)]
    a = [[Decimal(v) for v in row] for row in SETS["CHONS: CO H2O CO2 H2 N2 H2S"]]
    y[:6], y[7:13] = exact_closed(a, [y[:6], y[7:13]], n)
    return y


@pytest.mark.parametrize("linearizes", [True, False])
@pytest.mark.parametrize("inert", [0.02, 1e-9])
def test_the_derivative_against_60_digits(inert: float, linearizes: bool) -> None:
    """G4: with the model's derivative to 1e-9 scaled. With differences the error is the model's
    own curvature times the step; it is shown here to be of that size, no more."""
    interface = ExternalInterface(
        unit="R1",
        ports=(
            ExternalPort("a", True, 4.0),
            ExternalPort("b", True, 1.0),
            ExternalPort("one", False, 4.0, pressure_given=False),
            ExternalPort("two", False, 4.0, pressure_given=False),
        ),
        conserved=ELEMENTS,
        parameters=(Movable("volume", 1.0, 0.1, 10.0),),
        linearizes=linearizes,
    )
    block = ExternalBlock("R1#ext", interface, ExternalCalls(_two_feeds_model))
    u = [1.0, 3.0, 0.05, 0.05, inert, 1e-6, 620.0, 20e5]
    u += [0.1, 0.2, 0.3, 0.4, 0.0, 1e-7, 500.0, 19e5, 1.0]
    got, count = filled(block, u), len(u)
    with localcontext() as context:
        context.prec = 60
        base, h = [Decimal(v) for v in u], Decimal(10) ** -20
        value = np.array([float(v) for v in _reference(base)])
        true = np.zeros_like(got)
        for i in range(count):
            up, down = (_reference([v + s * (k == i) for k, v in enumerate(base)]) for s in (h, -h))
            true[:, i] = [float((x - y) / (2 * h)) for x, y in zip(up, down, strict=True)]
    of_input = np.r_[np.full(6, 0.4), 300.0, 2e6, np.full(6, 0.1), 300.0, 2e6, 1.0]
    of_output = np.r_[np.full(6, 5.0), 600.0, np.full(6, 5.0), 600.0, 2e6, 2e6]
    assert np.abs((np.array(block.values(u)) - value) / of_output).max() <= 1e-14
    error = np.abs((got - true) * of_input / of_output[:, None]).max()
    assert error <= (1e-9 if linearizes else 1e-4)
    assert np.abs(true[:, 15]).max() == 0.0  # the second inlet's pressure: no effect


# -- G20: the limits -----


@pytest.mark.parametrize("reacts", [False, True])
def test_an_exact_model_is_never_refused(reacts: bool) -> None:
    """G20, DC2's 5b: 10000 exact splitters and 10000 exact reactors, traces to 1e-18."""
    rng, count, told = np.random.default_rng(3), 0, []
    for conserved in ROWS.values():
        a, c = conserved.matrix, conserved.matrix.shape[1]
        null = np.linalg.svd(a)[2][len(a) :].T
        null = null / np.abs(null).max(0)
        for _ in range(2000):
            n = 10.0 ** rng.uniform(-18, 0, c)
            n[rng.integers(c)] = 1.0
            out = n.copy()
            if reacts:  # reactions run to between 0 and all of their reactant
                for v in (null * rng.choice([-1, 1], null.shape[1])).T:
                    room = np.min(-out[v < -1e-9] / v[v < -1e-9])
                    out = np.maximum(out + v * room * rng.choice([0.5, 0.99, 1.0]), 0.0)
            s = 10.0 ** rng.uniform(-8, 0, c)
            f, count = np.array([out * (1 - s), out * s]), count + 1
            got = project(conserved, f, n)
            tests = judge(conserved, f, n, got, 1e-5)
            limited = (tests.defect, tests.correction, tests.left_open)
            told += [t for t in limited if t is not None and not t.passes] + [*tests.noticed]
    assert count == 10000
    assert told == []


def test_the_allowance_is_what_step_0_removes() -> None:
    """An exact model whose inert is half dust: the whole correction is step 0's own."""
    n = FEED.copy()
    n[4] = 2e-12
    f = reactor(n, cut=np.where(np.arange(6) == 4, 0.15, CUT))
    got = project(ELEMENTS, f, n)
    assert got.flows[1, 4] == 0.0 < f[1, 4]
    assert got.correction[4] == pytest.approx(got.own[4], rel=1e-3)
    assert got.correction[4] == pytest.approx(0.15 * 2e-12, rel=1e-3)
    tests = judge(ELEMENTS, f, n, got, 1e-5)
    assert tests.correction is not None
    assert tests.correction.passes
    assert tests.noticed == ()


HEXANE = Conserved(
    ("C", "H", "O"),
    ("CO2", "H2O", "H2", "C6H14"),
    np.array([[1.0, 0, 0, 6], [0, 2, 2, 14], [2, 1, 0, 0]]),
)
MAKES = np.array([-6.0, 12, -19, 1])  # 6 CO2 + 19 H2 = C6H14 + 12 H2O


@pytest.mark.parametrize("total", [1.0, 50.0, 300.0, 1e3, 1e4])
@pytest.mark.parametrize("trace", ["made", "used"])
def test_an_exact_model_with_a_product_below_the_roundoff_is_not_refused(
    trace: str, total: float
) -> None:
    """X27-DC3, part 5: step 0 takes C6H14 away, and a trace alone can close what is then open.
    `made`: H2O, absent in the feed, would get a flow of 0 or less; it keeps its flow, and the rows
    stay open by its correction. `used`: H2 is corrected upwards, and the rows close."""
    share = {"made": [0.5, 0, 0.5, 0], "used": [0.5, 0.5, 19 * 1.6e-13 + 2.2e-13, 0]}[trace]
    n = np.array(share) * total
    answer = np.array([(n + MAKES * 1.6e-13 * total) / 2] * 2)
    got = project(HEXANE, answer, n)
    tests = judge(HEXANE, answer, n, got, 1e-5)
    assert tests.defect.passes and tests.correction is not None and tests.correction.passes
    assert tests.left_open.passes
    assert np.all(got.closed[got.flows > 0] > 0) and not got.closed[got.flows == 0].any()
    left = np.abs(HEXANE.matrix @ (got.closed.sum(0) - n)).max()
    if trace == "used":
        assert left < 1e-14 * total
    else:
        assert got.factor[1] == 1.0
        assert left <= 1.001 * abs(got.correction[1]) * 2 < 1e-10 * total
