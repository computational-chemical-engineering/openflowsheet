"""The corrector of `bdf.variable`: the two values of a holdup, the row test and the bounds
(`docs/design/TX-design.md` 2.3 and section 3; ADR 0083 D3), at imposed lengths and orders."""

from __future__ import annotations

import dataclasses
import math
import sys
import zlib
from typing import Any

import numpy as np
import pytest
from cases import (  # type: ignore[import-not-found]
    POLICY,
    Case,
    Leaning,
    chosen,
    dimer,
    imposed,
    robertson,
    tank,
    washed,
)
from event_cases import Crossing, with_events  # type: ignore[import-not-found]
from loop_support import SpecProblem, loop_problem, opened  # type: ignore[import-not-found]

from openflowsheet.compile.spec import DomainError
from openflowsheet.dynamic.control import ImposedControl
from openflowsheet.dynamic.corrector import Solved, StepRefusedError
from openflowsheet.dynamic.formula import BDF_VARIABLE, HistoryRow
from openflowsheet.dynamic.operators import held_operator, held_start
from openflowsheet.dynamic.row_corrector import RowCorrector, settled
from openflowsheet.dynamic.stepper import Along, StepSettings, run
from openflowsheet.numerics.solve_record import Trace
from openflowsheet.orchestrator.dynamic_policy import F7_DYNAMIC_V1
from openflowsheet.phase.contract import solve

GROSS = 1e-10  # TX-A7
NO_TEST = 1e300


# -- the start of TX-3 (TX-A8) ---------------------------------------------------------------------


def test_the_start_of_the_dimer_from_the_registered_guess() -> None:
    """The other root, x = -0.35, y = 1.225, satisfies the rows."""
    case, held = dimer(), {"n": 2.1}
    operator = held_operator(case.problem, case.problem.pairs, held)
    start = held_start(case.problem, np.array([2.1, 1.0, 1.0]), held)
    found = solve(operator, start, F7_DYNAMIC_V1.solve, trace=Trace())
    assert found.converged and found.x[0] == 2.1
    assert abs(found.x[1] - 0.3) <= 1e-10 * 0.3 and abs(found.x[2] - 0.9) <= 1e-10 * 0.9


# -- the two values --------------------------------------------------------------------------------


#: The starting phase of TX-6: the length doubles over the orders, then six steps at each length.
START = [(1e-4, 1), (1e-4, 1), (2e-4, 2), (4e-4, 3), (4e-4, 3), (4e-4, 3), (4e-4, 3)] + [
    (4e-4 * 2.0**k, 4) for k in range(1, 26) for _ in range(6)
]


#: On to 1.7e11 s, where B is 5e-14 mol and 1.6e-4 mol pass through it in a step.
LONG = START + [(4e-4 * 2.0**k, 4) for k in range(26, 46) for _ in range(6)]


def test_the_ledger_closes_to_the_present_defect() -> None:
    """TX-A7 at every step. X - x(0) - q is rounding; x - X is the defect of one step."""
    case = robertson(Leaning)
    made = imposed(case, LONG, case.settings(1e-4))
    assert made.result.end is None
    carried, own = made.closures()
    assert np.abs(carried).max() <= 1e-13
    assert 1e-12 < np.abs(own).max() <= 3e-11
    assert np.abs(carried + own).max() <= GROSS


def test_a_radical_keeps_the_solvers_value() -> None:
    """B is far below what passes through it: its own value is off by many times B and is negative
    in some steps; the state is the quasi-steady one of dB/dt = 0."""
    case = robertson(Leaning)
    made = imposed(case, LONG, case.settings(1e-4))
    late = [row for row in made.rows if row.s > 1e3]
    ratio = [row.own[1] / row.x[1] for row in late]
    assert min(ratio) < -100.0
    for row in late:
        a, b, c = row.x
        assert b > 0.0 and b == pytest.approx(0.04 * a / (3e7 * b + 1e4 * c), rel=1e-4)


def test_without_the_row_test_the_closure_is_lost() -> None:
    """Control: the weights alone let a defect of 1e-6 of gross pass."""
    case = robertson(Leaning)
    made = imposed(case, LONG, case.settings(1e-6, row_test=NO_TEST))
    _, own = made.closures()
    assert np.abs(own).max() > 1e4 * GROSS


@pytest.mark.parametrize(
    ("numbers", "least"),
    [({}, 1e-11), ({"row_test": NO_TEST}, 100.0 * GROSS)],
    ids=["row test", "neither"],
)
def test_one_value_per_row_adds_the_defects_up(
    monkeypatch: pytest.MonkeyPatch, numbers: Any, least: float
) -> None:
    """Control: X replaced by x. The part of the closure that was rounding is then the sum of the
    defects of all steps."""
    judged = RowCorrector._judged

    def one_value(self: RowCorrector, *given: Any) -> tuple[Solved | None, str | None]:
        solved, row = judged(self, *given)
        if solved is not None:
            solved = dataclasses.replace(solved, own=solved.x[self.columns])
        return solved, row

    monkeypatch.setattr(RowCorrector, "_judged", one_value)
    case = robertson(Leaning)
    carried, _ = imposed(case, LONG, case.settings(1e-6, **numbers)).closures()
    assert np.abs(carried).max() > least


# -- a row that cannot close -----------------------------------------------------------------------


class _Noisy(SpecProblem):  # type: ignore[misc]
    """Its balance row has a relative noise of up to 1e-9, a function of the bits of x."""

    def residual(self, x: Any) -> tuple[float, ...]:
        first, *rest = super().residual(x)
        noise = zlib.crc32(np.asarray(x, dtype=np.float64).tobytes()) / 2.0**32
        return (first + 2e-9 * float(x[1]) * (noise - 0.5), *rest)


NOISY = [(1000.0, 1)] * 3


def test_a_row_that_cannot_close_is_refused_by_name() -> None:
    case = tank(_Noisy)
    end = imposed(case, NOISY, case.settings(1e-6)).result.end
    assert end is not None and end.code == "time_step_refused"
    assert dict(end.params) == {"reason": "balance_row_not_closed", "time": "0", "row": "mass"}


def test_a_defect_of_1e_9_passes_without_the_row_test() -> None:
    """Control: the same steps are then accepted, with x and X that far apart."""
    case = tank(_Noisy)
    made = imposed(case, NOISY, case.settings(1e-6, row_test=NO_TEST))
    assert made.result.end is None
    assert np.abs(made.closures()[1]).max() > GROSS


# -- bounds, zeros and underflow -------------------------------------------------------------------


def test_an_exact_zero_stays_zero() -> None:
    case = washed(0.0)
    made = imposed(case, [(1.0, k) for k in (1, 2, 3, 4, 5, 5, 5, 5)], case.settings(1e-6))
    for row in made.rows:
        assert row.x[0] == row.own[0] == row.x[2] == 0.0
        assert not np.signbit([row.x[0], row.own[0], row.x[2]]).any()


WASH = [(1.0, 1)] + [(1.0, 1)] + [(1.0, 2)] * 1700


def _orders_after(made: Any, s: float) -> set[int]:
    return {row.order for row in made.rows if row.s > s}


def test_a_trace_is_washed_out_to_zero_at_order_2() -> None:
    case = washed(1e-6)
    made = imposed(case, WASH, case.settings(1e-6))
    assert made.result.end is None
    (gone,) = made.result.underflows
    held = [row for row in made.rows if row.s < gone.t]
    assert len(held) > 900 and all(row.own[0] == pytest.approx(row.x[0], rel=1e-10) for row in held)
    assert held[-1].x[0] < 1e3 * sys.float_info.min
    assert all(row.x[0] == row.own[0] == 0.0 for row in made.rows if row.s >= gone.t)
    assert all(row.x[0] == row.own[0] == 0.0 for row in made.history)
    assert _orders_after(made, gone.t) == {2}


def test_older_rows_that_keep_the_trace_lose_the_order(monkeypatch: pytest.MonkeyPatch) -> None:
    """Control: with the trace in the older row, order 2 asks for less than nothing and the step is
    refused `below_bound`; the loop has to repeat it at order 1."""
    monkeypatch.setattr(HistoryRow, "without", lambda self, columns, places: self)
    case = washed(1e-6)
    made = imposed(case, WASH, case.settings(1e-6))
    (gone,) = made.result.underflows
    assert 1 in _orders_after(made, gone.t)


def test_a_component_made_by_another_leaves_its_bound() -> None:
    """Rule 4 comes before the row test (`tests/f7/test_corrector.py`): the first update is below
    every limit, and N is at 0 with a row that is not."""
    problem = SpecProblem(
        ["y", "N", "out"],
        [
            ("y_hold", lambda x, p: p["make"] + 0.0 * x["y"], "y"),
            ("n_hold", lambda x, p: 3.0 * x["y"] ** 2 - x["out"], "N"),
            ("outlet", lambda x, p: x["out"] - 0.25 * x["N"], None),
        ],
        {"make": 1e-14},
        lower={"y": 0.0, "N": 0.0},
    )
    case = Case(problem, dict.fromkeys(("y", "N", "out"), 0.0),
                dict.fromkeys(("y", "N", "out"), 1.0), lambda x: [(1e-14,), (x[2],)])  # fmt: skip
    made, held, _ = imposed(case, [(0.5, 1)], case.settings(1e-6)).rows[-1].x
    assert made == pytest.approx(5e-15, rel=1e-14, abs=0.0)
    assert held == pytest.approx(1.5 * made**2 / 1.125, rel=1e-12, abs=0.0)


def test_an_amount_that_would_go_below_zero_is_refused() -> None:
    problem = SpecProblem(["N"], [("n_hold", lambda x, p: p["feed"] + 0.0 * x["N"], "N")],
                          {"feed": -1.0}, lower={"N": 0.0})  # fmt: skip
    case = Case(problem, {"N": 1.0}, {"N": 1.0}, lambda x: [(-1.0,)])
    made = imposed(case, [(0.75, 1), (0.5, 1)], case.settings(1e-6))
    assert made.rows[1].x[0] == 0.25
    assert made.result.end is not None and made.result.end.params["reason"] == "below_bound"


# -- the iteration ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("size", "last", "enough"),
    [
        (1e-5, None, True),
        (1.01e-5, None, False),
        (0.149, 0.149 / 0.4, True),  # rate 0.4: two thirds of the update may be left
        (0.151, 0.151 / 0.4, False),
        (0.1, 0.1 / 0.6, True),
        (0.101, 0.101 / 0.6, False),
        (0.09, 0.0, True),
    ],
)
def test_when_an_update_is_the_last(size: float, last: float | None, enough: bool) -> None:
    assert settled(size, last, POLICY.integrator.corrector) == enough


class _Counting(SpecProblem):  # type: ignore[misc]
    made = 0

    def jacobian(self, x: Any) -> Any:
        self.made += 1
        return super().jacobian(x)


def test_one_jacobian_per_attempt() -> None:
    case = robertson(_Counting)
    before = case.problem.made
    made = imposed(case, START, case.settings(1e-6))
    assert made.result.solves == len(START)
    assert len(START) <= case.problem.made - before <= 1.2 * len(START)


def test_a_wrong_matrix_is_made_anew_once() -> None:
    """1e6 s from the start in one step: the first matrix knows no B. The refusal is typed."""
    case = robertson(_Counting)
    corrector = RowCorrector(case.problem, case.problem.pairs, case.settings(1e-6))
    start = np.array([1.0, 0.0, 0.0])
    with pytest.raises(StepRefusedError) as refused:
        corrector.solve(1e-6, -1e-6 * start, start, start)
    assert refused.value.reason == "not_converged" and case.problem.made == 2


# -- the algebraic rows of a settled state ---------------------------------------------------------


class _Rounding(SpecProblem):  # type: ignore[misc]
    """Its algebraic row carries `noise`, of the other sign at every evaluation."""

    noise, made = 0.0, 0

    def residual(self, x: Any) -> tuple[float, ...]:
        mass, outflow = super().residual(x)
        self.noise = -self.noise
        return mass, outflow + self.noise

    def jacobian(self, x: Any) -> Any:
        self.made += 1
        return super().jacobian(x)


def _rounding_step(noise: float, tolerance: float) -> tuple[Solved, _Rounding, float]:
    """10 s of the tank in one step of order 1, and its algebraic row there without the noise."""
    case = tank(_Rounding)
    problem = case.problem
    problem.noise, problem.row_tolerance = noise, {"mass": 1e-9, "outflow": tolerance}
    start = opened(problem, case.start).x
    problem.made = 0
    corrector = RowCorrector(problem, problem.pairs, case.settings(1e-4))
    solved = corrector.solve(0.1, -0.1 * start[:1], start, start)
    return solved, problem, abs(float(SpecProblem.residual(problem, solved.x)[1]))


@pytest.mark.parametrize("rtol", [1e-3, 1e-4])
def test_a_settled_state_with_an_open_algebraic_row_gets_a_further_update(rtol: float) -> None:
    """The weights are wide at a loose rtol, the tolerance of a row is not."""

    def step(tolerance: float) -> tuple[int, float]:
        case = dimer()
        problem = case.problem
        problem.row_tolerance = dict.fromkeys(problem.row_ids, tolerance)
        start = opened(problem, case.start).x
        corrector = RowCorrector(problem, problem.pairs, case.settings(rtol))
        solved = corrector.solve(0.5, -0.5 * start[:1], start, start)
        return solved.iterations, float(np.abs(problem.residual(solved.x)[1:]).max())

    (plain, left), (more, less) = step(math.inf), step(1e-9)
    assert left > 1e-9 >= less and more > plain


def test_a_row_whose_rounding_is_over_its_tolerance_does_not_use_the_updates_up() -> None:
    """An update more with the matrix gains nothing, nor does the other matrix of the attempt: the
    state is taken with 3 updates more and not refused after 8, with the row as near as its rounding
    lets it. Where the rounding is below the tolerance nothing more is made."""
    noise = 1e-8
    quiet, problem, _ = _rounding_step(noise, 1e-7)
    assert problem.made == 1
    loud, problem, left = _rounding_step(noise, 1e-9)
    assert problem.made == 2 and loud.iterations == quiet.iterations + 3
    assert left <= 1.01 * noise


# -- once more, where an event reads an algebraic column (2.6, "Band") -----------------------------


class _Refusing(SpecProblem):  # type: ignore[misc]
    """The residual number `refused` has no value."""

    calls, refused = 0, 0

    def residual(self, x: Any) -> Any:
        self.calls += 1
        if self.calls == self.refused:
            raise DomainError("refused")
        return super().residual(x)


def _dimer_step(rtol: float, once_more: bool, refused: int = 0) -> tuple[Solved, _Refusing]:
    """2 s from the start of TX-3 in one step of order 1, its algebraic rows not judged."""
    case = dimer()
    problem = case.problem
    problem.__class__ = _Refusing
    problem.calls, problem.refused = 0, refused
    problem.row_tolerance = dict.fromkeys(problem.row_ids, math.inf)
    corrector = RowCorrector(problem, problem.pairs, case.settings(rtol), once_more)
    start = opened(problem, case.start).x
    return corrector.solve(0.5, -0.5 * start[:1], start, start), problem


def test_a_further_update_with_the_same_matrix() -> None:
    x = (math.sqrt(1.2**2 + 80.0 * 2.1) - 1.2) / 40.0  # 20 x^2 + 1.2 x = 2.1
    exact = np.array([2.1 - 0.2 * x, x, 10.0 * x**2])
    plain, _ = _dimer_step(1e-4, False)
    further, _ = _dimer_step(1e-4, True)
    assert further.iterations == plain.iterations + 1
    left, less = (float(np.abs(found.x - exact).max()) for found in (plain, further))
    assert left > 1e-9 and less < 0.1 * left
    assert further.own == pytest.approx((further.rates + 0.5 * 2.1) / 0.5, rel=1e-15)


def test_where_the_further_update_is_refused_the_state_before_it_stands() -> None:
    plain, problem = _dimer_step(1e-4, False)
    kept, _ = _dimer_step(1e-4, True, refused=problem.calls + 1)
    assert kept.x.tobytes() == plain.x.tobytes() and kept.own.tobytes() == plain.own.tobytes()


def test_only_an_event_on_an_algebraic_column_asks_for_it() -> None:
    """Neither event fires in 5 s; the one on the held amount leaves every bit of the run."""

    def rows(*events: Crossing) -> list[bytes]:
        case = with_events(dimer(), events)
        return [row.x.tobytes() for row in chosen(case, 5.0, 1e-4).result.rows]

    held = Crossing("held", lambda x, p: x["n"] - 0.1, "falling")
    read = Crossing("read", lambda x, p: x["y"] - 0.1, "falling")
    assert rows(held) == rows()
    assert rows(read) != rows()


# -- the loop --------------------------------------------------------------------------------------


def test_the_control_belongs_to_the_run() -> None:
    case = robertson()
    settings = StepSettings(1.0, corrector=case.settings(1e-6), integrator=BDF_VARIABLE)
    given = loop_problem(case.problem, sum(h for h, _ in START[:20]), balances=case.balances)
    result = run(given, opened(case.problem, case.start), settings,
                 Along(control=ImposedControl(START[:20])))  # fmt: skip
    rows = imposed(case, START[:20], case.settings(1e-6)).rows
    assert [row.order for row in result.rows] == [0, *(k for _, k in START[:20])]
    assert [row.x.tobytes() for row in result.rows] == [row.x.tobytes() for row in rows]
    with pytest.raises(ValueError, match="19 imposed steps end before the horizon"):
        run(
            given,
            opened(case.problem, case.start),
            settings,
            Along(control=ImposedControl(START[:19])),
        )
