"""What must fail on the registered cases, and what must still end (`docs/design/TX-design.md`
section 9, WO2; the mutations of `docs/derivations/TX-registration.md` section 7)."""

from __future__ import annotations

import dataclasses
import functools
from collections.abc import Callable
from typing import Any

import numpy as np
import pytest
from cases import (  # type: ignore[import-not-found]
    REFERENCE,
    Case,
    Leaning,
    chosen,
    dimer,
    heated,
    robertson,
    washed,
)
from event_cases import (  # type: ignore[import-not-found]
    drum,
    drum_with_loop,
    level_loop,
    two_tanks,
)
from registered import CASES, events_of, registered  # type: ignore[import-not-found]

from openflowsheet.dynamic.corrector import CorrectorSettings
from openflowsheet.dynamic.formula import HistoryRow
from openflowsheet.dynamic.inputs import TimeInput
from openflowsheet.dynamic.stepper import _Loop

C = 100.0
GROSS = 1e-10  # TX-A7

# -- the mutations ---------------------------------------------------------------------------------

#: By case: a maker of the mutated problem and its place in the registered list.
MUTATIONS: list[tuple[str, int, Callable[[], Case]]] = [
    ("TX-1", 0, functools.partial(heated, late=10.0)),
    ("TX-1", 1, functools.partial(heated, lost=0.01)),
    ("TX-2", 0, functools.partial(two_tanks, ramp_as_step=True)),
    ("TX-2", 1, functools.partial(two_tanks, integral=0.0)),
    ("TX-3", 0, functools.partial(dimer, units=1.0)),
    ("TX-4", 0, functools.partial(drum, work=0.0)),
    ("TX-4", 1, functools.partial(drum, late=2.0)),
    ("TX-6", 0, functools.partial(robertson, k3=0.99e4)),
    ("TX-7B", 0, functools.partial(level_loop, rule="frozen")),
    ("TX-7B", 1, functools.partial(level_loop, rule="running")),
    ("TX-9B", 0, functools.partial(drum_with_loop, "frozen")),
    ("TX-9B", 1, functools.partial(drum_with_loop, "running")),
]


@pytest.mark.parametrize(("case_id", "place", "maker"), MUTATIONS)
def test_a_mutation_fails(case_id: str, place: int, maker: Callable[[], Case]) -> None:
    """Each misses TX-A1 at rtol = 1e-6, by the registered distance."""
    expected = float(REFERENCE["cases"][case_id]["mutations"][place]["E"])
    error = chosen(_consistent(maker()), CASES[case_id][1], 1e-6).error(case_id)
    assert error > C * 1e-6
    assert error == pytest.approx(expected, rel=0.02)


def _consistent(case: Case) -> Case:
    """The mutated rows at their own start: the algebraic columns follow from the held ones."""
    problem = case.problem
    x = np.array([case.start[name] for name in problem.variable_ids])
    held = [problem.variable_ids.index(pair.column) for pair in problem.pairs]
    rows = [problem.row_ids.index(pair.row) for pair in problem.pairs]
    free = np.setdiff1d(np.arange(len(x)), held)
    left = np.setdiff1d(np.arange(len(x)), rows)
    for _ in range(20 if len(free) else 0):
        block = problem.jacobian(x).toarray()[np.ix_(left, free)]
        x[free] -= np.linalg.solve(block, np.array(problem.residual(x))[left])
    return dataclasses.replace(case, start=dict(zip(problem.variable_ids, x, strict=True)))


def test_a_vessel_emptied_at_the_last_output_fails() -> None:
    """The mutation of TX-5: at 120 s, before the event, the contents are thrown away."""
    made = registered("TX-5", 1e-6)
    kept = [row for row in made.result.rows if row.t < 120.0]
    last = dataclasses.replace(kept[-1], t=120.0, x=made.at(120.0) * np.array([0.0, 0.0, 1.0]))
    result = dataclasses.replace(made.result, rows=[*kept, last])
    error = dataclasses.replace(made, result=result).error("TX-5")
    assert error == pytest.approx(2.167e-2, rel=1e-3) and error > C * 1e-6


# -- a tight tolerance -----------------------------------------------------------------------------


@pytest.mark.parametrize("case_id", ("TX-4", "TX-9B"))
def test_the_drums_end_at_1e_10(case_id: str) -> None:
    made = registered(case_id, 1e-10)
    assert made.result.end is None
    assert made.error(case_id) <= C * 1e-10 and made.closure() <= GROSS
    assert [name for name, _, _ in made.events] == [event["id"] for event in events_of(case_id)]


IDLE = TimeInput("k1", "piecewise_constant", (1e2, 1e4, 1e6, 1e8, 1e10), (0.04,) * 6)


def _with_idle_breakpoints() -> Any:
    case = dataclasses.replace(robertson(Leaning), inputs=(IDLE,))
    return chosen(case, 4e10, 1e-10, max_steps=4000)


def test_restarts_that_change_nothing() -> None:
    """TX-6 at 1e-10, its Jacobian 3 % off, with breakpoints at which no input moves."""
    made = _with_idle_breakpoints()
    assert made.result.end is None and made.closure() <= GROSS
    assert made.error("TX-6") <= C * 1e-10


def test_the_rows_own_value_does_not_pass_a_restart(monkeypatch: pytest.MonkeyPatch) -> None:
    """Control (section 3, rule 5): the new step starts from X and its predictor from x, so the
    error does not fall with the length."""

    def carried(self: _Loop, x: Any) -> None:
        newest = self.state.history[0]
        row = HistoryRow(0.0, 0, x, newest.own, newest.q)
        self.state.restart(row)
        self._recorded(row)

    monkeypatch.setattr(_Loop, "_restarted", carried)
    end = _with_idle_breakpoints().result.end
    assert end is not None and end.params["reason"] == "step_too_short"
    assert float(end.params["time"]) == pytest.approx(1e4, rel=1e-3)


# -- the norm per block on the acceptance case -----------------------------------------------------


@pytest.mark.parametrize("apart", (True, False))
def test_a_quiet_remainder_beside_the_drum(apart: bool) -> None:
    """1000 constant columns at 1e-8: as a block of their own TX-A1 is met, in one block with the
    drum it is missed."""
    blocks = np.repeat([0, 1], [8, 1000]) if apart else None
    made = chosen(drum_with_loop(quiet=1000), 4000.0, 1e-8, blocks=blocks)
    assert (made.error("TX-9B") <= C * 1e-8) == apart


# -- a trace ---------------------------------------------------------------------------------------


def test_a_trace_is_washed_out_with_its_own_steps() -> None:
    """Down to below the smallest normal double; at order 2 all the way in `test_row_test.py`."""
    made = chosen(washed(1e-6), 4000.0, 1e-6, h_max=4.0)
    assert made.result.end is None
    (gone,) = made.result.underflows
    assert gone.t < 4000.0
    assert all(row.x[0] == 0.0 for row in made.result.rows if row.t >= gone.t)


# -- the signed ledger rule ------------------------------------------------------------------------


def test_the_signed_rule_on_a_case_with_events() -> None:
    """ADR 0066 A-8 with a Jacobian per iteration stays runnable (DECISION LINE08-TX-SWITCH): the
    same bands and events on the drum."""
    made = chosen(drum(), 4000.0, 1e-6, corrector=CorrectorSettings())
    assert made.result.end is None
    assert made.error("TX-4") <= C * 1e-6 and made.closure() <= GROSS
    for (name, t, _), event in zip(made.events, events_of("TX-4"), strict=True):
        assert name == event["id"]
        assert abs(t - float(event["t"])) <= C * 1e-6 * float(event["tau_e"])
