"""The choice of order and length of `bdf.variable` (`docs/design/TX-design.md` 2.4, 2.5): the
estimates against exact rational values, and each rule on its own."""

from __future__ import annotations

import itertools
import math
from fractions import Fraction
from typing import Any

import numpy as np
import pytest
from cases import control_settings, dimer  # type: ignore[import-not-found]

from openflowsheet.dynamic import control as module
from openflowsheet.dynamic.control import (
    ErrorControl,
    Estimates,
    NoStepError,
)
from openflowsheet.dynamic.corrector import Solved, StepRefusedError
from openflowsheet.dynamic.formula import BDF_VARIABLE, HistoryRow
from openflowsheet.dynamic.ledger import Balance, Ledger
from openflowsheet.dynamic.slope import Slope, rates_at, slope_at
from openflowsheet.dynamic.trials import Trial
from openflowsheet.dynamic.weights import WeightedNorm

#: s of the new state and of the seven rows before it, newest first; all are binary fractions.
NEW = Fraction(9, 2)
ROWS = [Fraction(n, 8) for n in (28, 25, 17, 15, 8, 5, 1)]
ONE = np.ones(1)


def _row(s: Fraction | float, x: Fraction | float) -> HistoryRow:
    return HistoryRow(float(s), 0, np.array([float(x)]), np.zeros(1), np.zeros((2, 0)))


def _norm(tolerance: float) -> WeightedNorm:
    return WeightedNorm(0.0, np.array([tolerance]))


def _trial(order: int, past: list[HistoryRow], new: Fraction, x: Fraction) -> Trial:
    h = float(new) - past[0].s
    formula = BDF_VARIABLE.formula(h, [past[0].s - row.s for row in past[: order + 1]])
    solved = Solved(np.array([float(x)]), np.zeros(1), np.zeros(1), 1, ())
    return Trial(h, float(new), float(new), formula, solved, {})


def _homogeneous(degree: int, points: list[Fraction]) -> Fraction:
    """The sum of all products of `degree` of the points, repeated ones too."""
    chosen = itertools.combinations_with_replacement(points, degree)
    return sum((math.prod(some, start=Fraction(1)) for some in chosen), Fraction(0))


def _difference(power: int, m: int) -> Fraction:
    """D_m of s^power: the divided difference over the new and the m past points, times the product
    of the distances. No interpolation polynomial is formed."""
    if m > power:
        return Fraction(0)
    apart = math.prod((NEW - s for s in ROWS[:m]), start=Fraction(1))
    return _homogeneous(power - m, [NEW, *ROWS[:m]]) * apart


def _estimates(order: int, power: int) -> Estimates:
    past = [_row(s, s**power) for s in ROWS]
    return Estimates(_trial(order, past, NEW, NEW**power), past, _norm(1.0))


@pytest.mark.parametrize("power", range(1, 8))
def test_the_differences_of_a_monomial(power: int) -> None:
    found = _estimates(5, power)
    for m in range(1, 8):
        scale = float(NEW**power)
        assert found.difference(m)[0] == pytest.approx(
            float(_difference(power, m)), rel=1e-12, abs=1e-12 * scale
        )


@pytest.mark.parametrize("order", range(1, 6))
def test_the_factor_and_the_terms(order: int) -> None:
    h = NEW - ROWS[0]
    alpha = [h / (NEW - s) for s in ROWS]
    leading = sum((Fraction(1, j) for j in range(1, order + 1)), Fraction(0))
    factor = max(alpha[order], abs(alpha[order] + sum(alpha[:order]) - leading))
    found = _estimates(order, 7)
    assert found.factor == pytest.approx(float(factor), rel=1e-14)
    assert found.error == pytest.approx(float(factor * _difference(7, order + 1)), rel=1e-12)
    for j in range(max(1, order - 2), order + 1):
        sigma = math.factorial(j) * math.prod(alpha[: j + 1])
        exact = (j + 1) * sigma * _difference(7, j + 1)
        assert found.term(j) == pytest.approx(float(exact), rel=1e-12)
    assert found.term(order + 1) == pytest.approx(float(_difference(7, order + 2)), rel=1e-11)


@pytest.mark.parametrize("order", range(1, 6))
def test_at_equal_steps_the_terms_are_the_differences(order: int) -> None:
    """sigma_{j+1} is 1/(j+1) and M is 1/(k+1) there."""
    past = [_row(8 - n, Fraction(8 - n) ** 7) for n in range(7)]
    found = Estimates(_trial(order, past, Fraction(9), Fraction(9) ** 7), past, _norm(1.0))
    assert found.factor == pytest.approx(1.0 / (order + 1), rel=1e-14)
    for j in range(1, order + 1):
        assert found.term(j) == pytest.approx(found.size(j + 1), rel=1e-14)


# -- the test --------------------------------------------------------------------------------------


@pytest.mark.parametrize("order", range(1, 6))
@pytest.mark.parametrize(("error", "passes"), [(1.0 - 1e-6, True), (1.0 + 1e-6, False)])
def test_a_step_just_under_and_just_over_the_limit(order: int, error: float, passes: bool) -> None:
    past = [_row(s, s**7) for s in ROWS]
    h = NEW - ROWS[0]
    alpha = [h / (NEW - s) for s in ROWS]
    leading = sum((Fraction(1, j) for j in range(1, order + 1)), Fraction(0))
    factor = max(alpha[order], abs(alpha[order] + sum(alpha[:order]) - leading))
    size = float(factor * _difference(7, order + 1))
    control = ErrorControl(control_settings(_norm(size / error)), h=float(h), order=order)
    trial = _trial(order, past, NEW, NEW**7)
    assert control.judge(trial, past) is passes
    assert control.rejected == (0 if passes else 1)
    assert control.starting is passes


# -- the rules, on estimates that are given --------------------------------------------------------


class _Given(Estimates):
    """`terms` by order; `past` rows."""

    def __init__(
        self, order: int, terms: dict[int, float], rows: int = 7, error: float = 0.5
    ) -> None:
        self.order, self._terms, self._past = order, terms, [None] * rows  # type: ignore[assignment]
        self.__dict__["error"] = error

    def term(self, j: int) -> float:
        return self._terms[j]


@pytest.mark.parametrize(
    ("order", "terms", "lower"),
    [
        (1, {1: 1.0}, False),
        (2, {1: 0.5, 2: 1.0}, True),
        (2, {1: 0.51, 2: 1.0}, False),
        (3, {1: 1.0, 2: 1.0, 3: 1.0}, True),
        (3, {1: 1.01, 2: 0.1, 3: 1.0}, False),
        (5, {3: 0.1, 4: 1.01, 5: 1.0}, False),
    ],
)
def test_when_a_lower_order_is_indicated(order: int, terms: Any, lower: bool) -> None:
    assert _Given(order, terms).lower is lower


@pytest.mark.parametrize(
    ("order", "terms", "raising", "rows", "after"),
    [
        (1, {1: 1.0, 2: 0.49}, True, 3, 2),
        (1, {1: 1.0, 2: 0.51}, True, 3, 1),
        (1, {1: 1.0, 2: 0.49}, True, 2, 1),
        (1, {1: 1.0, 2: 0.49}, False, 7, 1),
        (3, {1: 2.0, 2: 1.5, 3: 1.0, 4: 0.9}, True, 5, 4),
        (3, {1: 2.0, 2: 1.5, 3: 1.0, 4: 1.0}, True, 5, 3),
        (3, {1: 2.0, 2: 0.8, 3: 1.0, 4: 0.9}, True, 5, 2),
        (3, {1: 2.0, 2: 0.8, 3: 1.0, 4: 0.7}, True, 5, 4),
        (3, {1: 2.0, 2: 0.8, 3: 1.0, 4: 0.9}, True, 4, 3),
        (3, {1: 0.9, 2: 0.8, 3: 1.0, 4: 0.1}, True, 5, 2),
    ],
)
def test_the_order_after_a_step(
    order: int, terms: Any, raising: bool, rows: int, after: int
) -> None:
    assert _Given(order, terms, rows).next_order(raising) == after


def _made(h: float, order: int) -> Trial:
    solved = Solved(ONE, ONE, ONE, 1, ())
    return Trial(h, h, h, BDF_VARIABLE.formula(h, [0.0, 1.0]), solved, {})


def _control(monkeypatch: pytest.MonkeyPatch, given: _Given, **numbers: Any) -> ErrorControl:
    monkeypatch.setattr(module, "Estimates", lambda *_: given)
    control = ErrorControl(control_settings(_norm(1.0), **numbers), h=8.0, order=given.order)
    control.starting = False
    return control


def test_three_failures_of_one_step(monkeypatch: pytest.MonkeyPatch) -> None:
    given = _Given(3, {1: 1.0, 2: 4.0, 3: 8.0}, error=2.0)
    control = _control(monkeypatch, given)
    assert control.ahead(100.0, 1e6).h == 8.0
    assert not control.judge(_made(8.0, 3), [])
    ahead = control.ahead(100.0, 1e6)
    assert ahead.order == 2
    assert ahead.h == pytest.approx(8.0 * 0.9 * (2.0 * 4.0 / 3.0 + 1e-4) ** (-1.0 / 3.0))
    assert not control.judge(_made(4.0, 3), [])
    assert (control.ahead(100.0, 1e6).h, control.order) == (1.0, 2)
    assert not control.judge(_made(1.0, 3), [])
    assert (control.ahead(100.0, 1e6).h, control.order) == (0.25, 1)
    assert not control.judge(_made(0.25, 3), [])
    assert (control.ahead(100.0, 1e6).h, control.order) == (0.0625, 1)
    control.accepted(_made(0.0625, 3), [])
    assert control.failures == 0


@pytest.mark.parametrize(("term", "part"), [(1e9, 0.25), (1e-9, 0.9)])
def test_the_first_failure_shortens_within_limits(
    monkeypatch: pytest.MonkeyPatch, term: float, part: float
) -> None:
    control = _control(monkeypatch, _Given(1, {1: term}, error=2.0))
    assert not control.judge(_made(8.0, 1), [])
    assert (control.h, control.order) == (part * 8.0, 1)


def test_a_step_without_a_solution_keeps_its_order(monkeypatch: pytest.MonkeyPatch) -> None:
    control = _control(monkeypatch, _Given(3, {}))
    control.starting = True
    control.ahead(1.0, 1e6)
    for reason in ("not_converged", "singular", "balance_row_not_closed"):
        assert control.refused(StepRefusedError(reason))  # type: ignore[arg-type]
    assert (control.h, control.order, control.starting) == (8.0 / 64.0, 3, True)
    assert not control.refused(StepRefusedError("domain"))
    while control.refused(StepRefusedError("not_converged")):
        pass
    assert control.h == 8.0 * 2.0**-30


@pytest.mark.parametrize(("steps", "refusals"), [(0, 10), (199, 10), (200, 11), (400, 21)])
def test_a_row_that_stays_open_ends_the_run(steps: int, refusals: int) -> None:
    """Ten refusals of one row, and more than one in twenty accepted steps."""
    control = ErrorControl(control_settings(_norm(1.0)), h=8.0, steps=steps)
    for count in range(1, refusals + 1):
        control._first = control.h = 8.0
        control.refused(StepRefusedError("balance_row_not_closed", "other")) if count < 9 else None
        control._first = control.h = 8.0
        if count < refusals:
            assert control.refused(StepRefusedError("balance_row_not_closed", "row"))
            continue
        with pytest.raises(NoStepError) as end:
            control.refused(StepRefusedError("balance_row_not_closed", "row"))
        assert (end.value.reason, end.value.row) == ("balance_row_not_closed", "row")


@pytest.mark.parametrize(
    ("order", "steps"), [(1, 1), (2, 1), (3, 4), (4, 5), (5, 6)], ids="order {}".format
)
def test_a_doubling_waits_for_the_last_one(
    monkeypatch: pytest.MonkeyPatch, order: int, steps: int
) -> None:
    terms = dict.fromkeys(range(1, 6), 1e-9) | {order: 0.0, order + 1: 1.0}
    control = _control(monkeypatch, _Given(order, terms))
    control.undoubled = 0
    lengths = []
    for _ in range(steps):
        lengths.append(control.h)
        control.accepted(_made(control.h, order), [])
    assert lengths == [8.0] * steps and control.h == 16.0


@pytest.mark.parametrize(
    ("growth", "factor"), [(1.99, 1.0), (1.01, 1.0), (0.95, 0.9), (0.7, 0.7), (0.1, 0.5)]
)
def test_the_length_after_a_step(
    monkeypatch: pytest.MonkeyPatch, growth: float, factor: float
) -> None:
    term = growth**-2.0 - 1e-4  # (2 T(1)/2 + 1e-4)^(-1/2) is the growth at order 1
    control = _control(monkeypatch, _Given(1, {1: term}, rows=2))
    control.accepted(_made(8.0, 1), [])
    assert control.h == pytest.approx(factor * 8.0, rel=1e-12)


def test_the_starting_phase(monkeypatch: pytest.MonkeyPatch) -> None:
    """One order more and twice the length per step, up to order 5 or the highest allowed."""
    given = _Given(1, dict.fromkeys(range(1, 7), 1.0))
    monkeypatch.setattr(_Given, "lower", False)
    control = _control(monkeypatch, given)
    control.starting, seen = True, []
    for order in range(1, 6):
        given.order = order
        seen.append((control.order, control.h))
        control.accepted(_made(control.h, order), [])
    assert seen == [(1, 8.0), (2, 16.0), (3, 32.0), (4, 64.0), (5, 128.0)]
    assert not control.starting
    capped = _control(monkeypatch, _Given(2, {1: 1.0, 2: 1.0}), max_order=2, h_max=9.0)
    capped.starting = True
    capped.accepted(_made(8.0, 2), [])
    assert (capped.order, capped.h, capped.starting) == (2, 8.0, False)


def test_an_order_is_raised_after_enough_equal_steps(monkeypatch: pytest.MonkeyPatch) -> None:
    control = _control(monkeypatch, _Given(2, {1: 9.0, 2: 1.0, 3: 0.9}))
    for _ in range(3):
        assert control.order == 2
        control.accepted(_made(8.0, 2), [])
    assert control.order == 3


# -- stops and limits ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("left", "h"), [(100.0, 8.0), (16.0, 8.0), (15.0, 7.5), (8.5, 4.25), (8.0, 8.0), (3.0, 3.0)]
)
def test_a_stop_ahead(left: float, h: float) -> None:
    control = ErrorControl(control_settings(_norm(1.0)), h=8.0)
    assert control.ahead(1.0, left).h == h


def test_a_length_that_s_does_not_hold() -> None:
    settings = control_settings(_norm(1.0))
    enough, less = 2.0**-48 * 1e5, 2.0**-49 * 1e5
    assert ErrorControl(settings, h=enough).ahead(1e5, 1e6).h == enough
    with pytest.raises(NoStepError, match="step_too_short"):
        ErrorControl(settings, h=less).ahead(1e5, 1e6)
    assert ErrorControl(settings, h=1e-299).ahead(0.0, 1e6).h == 1e-299
    with pytest.raises(NoStepError, match="step_too_short"):
        ErrorControl(settings, h=1e-301).ahead(0.0, 1e6)


def test_the_first_length() -> None:
    first, left = _row(0.0, 1.0), 1000.0

    def length(slope: float, **numbers: Any) -> float:
        control = ErrorControl(control_settings(_norm(1e-3), **numbers))
        control.restarted(first, Slope(np.array([slope]), ONE, ONE), left)
        return control.ahead(0.0, left).h

    assert length(0.0) == 1.0
    assert length(1e-4) == 1.0  # the norm of the slope is 0.1 per s
    assert length(-2e-2) == pytest.approx(0.025)
    assert length(-2e-2, h_initial=3.0) == 3.0
    assert length(0.0, h_max=0.5) == 0.5


# -- the slope row ---------------------------------------------------------------------------------


def test_the_slope_of_the_algebraic_columns() -> None:
    """TX-3: x + 2 K x^2 = n, so (1 + 4 K x) x' = n' and y' = 2 K x x'."""
    case = dimer()
    ledger = Ledger([Balance("n", "monomer_units", "amount", ())], "nxy", ["monomer_units"])
    x = np.array([2.1, 0.3, 0.9])
    rate = -0.1 * 0.3
    rates = rates_at(case.problem, case.problem.pairs, x)
    assert rates is not None and rates == pytest.approx([rate], rel=1e-15)
    slope = slope_at(case.problem, case.problem.pairs, ledger, x, rates)
    assert slope.x == pytest.approx([rate, rate / 13.0, 6.0 * rate / 13.0], rel=1e-14)
    row = slope.row(HistoryRow(0.0, 0, x, x[:1], np.array([[0.0], [5.0]])), 2.0)
    assert (row.s, row.x[0], row.own[0]) == (-2.0, 2.1 - 2.0 * rate, 2.1 - 2.0 * rate)
    assert row.q.tolist() == [[0.0], [5.0 - 2.0 * rate]]


# -- the floor of gross ----------------------------------------------------------------------------


@pytest.mark.parametrize(("lost", "passes"), [(5e-11, True), (2e-10, False)])
def test_a_loss_is_judged_against_the_usual_size(lost: float, passes: bool) -> None:
    """A column of 300 mol usually that holds and passes 1e-6 mol: `lost` of the usual size was not
    booked. Without a floor the smaller loss would be 1.5 % of what was there."""
    size = 300.0
    balances = [Balance("n", "row", "amount", ())]
    ledger = Ledger(balances, "n", ["row"], np.array([size]))
    held = 1e-6 + lost * size
    end = HistoryRow(1.0, 1, np.array([held]), np.array([held]), np.array([[0.0], [1e-6]]))
    start = np.array([0.0])
    (closure,) = ledger.closures(start, end)
    assert closure == pytest.approx(lost, rel=1e-6)
    assert (closure <= 1e-10) == passes
    (bare,) = Ledger(balances, "n", ["row"]).closures(start, end)
    assert bare > 1e-2
