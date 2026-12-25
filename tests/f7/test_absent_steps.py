"""F7.AB11 to F7.AB13 (`docs/derivations/F7-absent.md` section 6): a component that is absent, one
that enters, one that is washed out, and an order-2 step that would go below zero. The control of
each runs without its rule."""

from __future__ import annotations

from typing import Any

import numpy as np
import pytest
from loop_support import SpecProblem, bdf, loop_problem, opened
from vessel_runs import VesselRun

from openflowsheet.compile.spec import DomainError
from openflowsheet.dynamic.corrector import SMALLEST
from openflowsheet.dynamic.stepper import RunResult, StepSettings, run

HCL = 4


def _vessel(steps: int, h: float, *, feed: float = 0.0, held: float = 0.0) -> tuple[Any, RunResult]:
    vessel = VesselRun("C3", 1)
    vessel.feed[HCL] = vessel.state[vessel.rest.dynamic.into.amounts[HCL]] = feed
    vessel.state[vessel.rest.dynamic.amounts[HCL]] = held
    return vessel.run(((), (vessel.duty,)), steps * h, StepSettings(h))


def _columns(case: Any, result: RunResult) -> tuple[np.ndarray, np.ndarray]:
    """N_c and its outlet amount in every row."""
    at = [case.problem.variable_ids.index(v) for v in (case.amounts[HCL], case.out.amounts[HCL])]
    held, out = np.array([row.x for row in result.rows])[:, at].T
    return held, out


def test_an_absent_component_stays_exactly_absent() -> None:
    case, result = _vessel(100, 0.125)
    assert result.end is None and result.steps == 100
    for values in _columns(case, result):
        assert not np.any(values) and not np.any(np.signbit(values))


def test_a_component_enters_however_little_it_is() -> None:
    case, result = _vessel(1, 0.125, feed=1e-12)
    held, _ = _columns(case, result)
    assert held[-1] > 0.0
    (entry,) = [b for b in result.ledger_document()["balances"] if b["column"] == case.amounts[HCL]]
    assert abs(entry["closure"]) <= 1e-12 * 1e-12 * 0.125
    assert held[-1] == pytest.approx(1.25e-13, rel=0.1)
    # the control: at N_c = +0.0 the row is not 0, and yet within its tolerance, so that a test of
    # the rows alone accepts the start as the step's end
    row = case.problem.row_ids.index("V1.n_hold[HCl]")
    assert 0.0 < case.problem.residual(result.rows[0].x)[row] <= 1e-9


def test_a_component_is_washed_out() -> None:
    """h = 10 tau from 1 mol: below the smallest normal double after 296 steps. (The outlet
    amount is N_c / tau and gets there first, which costs a few halved steps.)"""
    vessel = VesselRun("C3", 1)
    at = vessel.rest.dynamic
    tau = sum(vessel.state[v] for v in at.amounts) / vessel.state[at.flow]
    case, result = _vessel(400, 10.0 * tau, held=1.0)
    held, _ = _columns(case, result)
    assert result.end is None and result.steps >= 400
    assert np.all(held[:291] > 0.0) and held[-1] == 0.0 and not np.signbit(held[-1])
    assert [u.column for u in result.underflows] == [case.amounts[HCL]]
    # the control: the Jacobian at the smallest normal double, and below it, where rule 6 never goes
    x = result.rows[0].x.copy()
    finite = []
    for amount in (SMALLEST, 4e-310):
        x[case.problem.variable_ids.index(case.amounts[HCL])] = amount
        try:
            finite.append(bool(np.all(np.isfinite(case.problem.jacobian(x).data))))
        except (DomainError, RuntimeError):
            finite.append(False)
    assert finite == [True, False]


def test_a_second_order_step_below_zero_is_repeated_at_first_order() -> None:
    """N' = -N / tau, 1 then 0.2 mol, h = 4 tau: order 2 gives -0.0182 mol, order 1 0.04 mol."""

    def result(lower: dict[str, float]) -> RunResult:
        problem = SpecProblem(["N"], [("n", lambda x, p: -x["N"], "N")], {"p": 0.0}, lower=lower)
        given = loop_problem(problem, 8.0)
        return run(given, opened(problem, {"N": 1.0}), StepSettings(4.0, integrator=bdf(2)))

    kept = result({"N": 0.0}).rows
    assert [row.order for row in kept] == [0, 1, 1]
    assert kept[1].x[0] == pytest.approx(0.2, rel=1e-14)
    assert kept[2].x[0] == pytest.approx(0.04, rel=1e-9)
    # without the bound the order-2 step stands
    assert result({}).rows[2].x[0] == pytest.approx(-0.2 / 11.0, rel=1e-9)
