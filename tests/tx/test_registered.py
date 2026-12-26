"""`bdf.variable` with its own steps on the registered set (`docs/derivations/TX-registration.md`
section 8): TX-A1, A2, A3, A5 to A11 and A17, and gate G2 of `docs/design/TX-design.md` section 10.
A4 is `test_order_table.py`, A16 `test_idas.py`."""

from __future__ import annotations

import dataclasses
import itertools
from typing import Any

import numpy as np
import pytest
from cases import REFERENCE, Case, chosen  # type: ignore[import-not-found]
from event_cases import (  # type: ignore[import-not-found]
    drum,
    level_loop,
    two_tanks,
    vessel,
)
from registered import (  # type: ignore[import-not-found]
    CASES,
    IDAS,
    PROBE,
    events_of,
    registered,
)

from openflowsheet.dynamic.control import ErrorControl
from openflowsheet.dynamic.index import IndexGuard
from openflowsheet.dynamic.operators import held_operator, held_start
from openflowsheet.dynamic.search import StepSearch
from openflowsheet.numerics.solve_record import Trace
from openflowsheet.orchestrator.dynamic_policy import F7_DYNAMIC_V1
from openflowsheet.phase.contract import solve

C = 100.0
GROSS = 1e-10  # TX-A7
RTOLS = (1e-4, 1e-6, 1e-8)
WITH_LEDGER = ("TX-1", "TX-4", "TX-5", "TX-6", "TX-9B")
WITH_EVENTS = ("TX-4", "TX-6", "TX-7B", "TX-9B")
NEAR_SINGULAR = 1e-7  # TX-A17


@pytest.mark.parametrize("rtol", RTOLS)
@pytest.mark.parametrize("case_id", CASES)
def test_a_registered_case(case_id: str, rtol: float) -> None:
    """TX-A1, or A5 at 1e-4, and A6; and G2's check of the control, since the registered bands alone
    pass a wrong one."""
    made = registered(case_id, rtol)
    assert (made.result.end is not None) == (case_id == "TX-5")
    assert made.error(case_id) <= C * rtol
    assert made.result.steps <= 5 * IDAS["cases"][case_id][f"{rtol:g}"]["steps"]
    assert made.result.steps <= 1.5 * PROBE[case_id][rtol][0]
    if rtol == 1e-8:
        assert made.orders[4] > 0 and made.orders[5] > 0


@pytest.mark.parametrize("case_id", CASES)
def test_the_error_follows_the_tolerance(case_id: str) -> None:
    """TX-A5."""
    loose, tight = (registered(case_id, rtol).error(case_id) for rtol in (1e-4, 1e-8))
    assert loose >= 100.0 * tight


@pytest.mark.parametrize("rtol", RTOLS)
@pytest.mark.parametrize("case_id", WITH_LEDGER)
def test_the_ledger_closes_at_every_step(case_id: str, rtol: float) -> None:
    """TX-A7, over the registration's gross and over the product's own."""
    made = registered(case_id, rtol)
    assert made.closure() <= GROSS
    assert made.state.closure.max() <= GROSS


@pytest.mark.parametrize("rtol", RTOLS)
def test_an_integral_at_rest_closes_too(rtol: float) -> None:
    """TX-7B's r is 0 until the pulse and gets rounding only; over that alone its closure is 1."""
    assert registered("TX-7B", rtol).state.closure.max() <= 1e-10


# -- the events ------------------------------------------------------------------------------------


def _agree(found: list[Any], case: Case, expected: list[Any], rtol: float) -> None:
    """TX-A2. The states that only time changes are not the events' to write."""
    assert [name for name, _, _ in found] == [event["id"] for event in expected]
    regimes = {state.id for state in case.states}
    for (_, t, states), event in zip(found, expected, strict=True):
        assert abs(t - float(event["t"])) <= C * rtol * float(event["tau_e"])
        after = event["discrete_after"]
        assert states == {name: float(after[name]) for name in regimes}


@pytest.mark.parametrize("rtol", RTOLS)
@pytest.mark.parametrize("case_id", WITH_EVENTS)
def test_the_events(case_id: str, rtol: float) -> None:
    made = registered(case_id, rtol)
    _agree(made.events, made.case, events_of(case_id), rtol)


@dataclasses.dataclass(frozen=True)
class _Located:
    """An event `name` in a step from `t` of length `full`; `g` at the step solved to the located
    `length`, and `later` at one 100 tau_loc longer."""

    name: str
    t: float
    full: float
    length: float
    g: float
    later: float
    x: Any


#: tau_loc = c_loc (|t| + |h|) of ADR 0083 D5: the test's own numbers, not the locator's.
OF_DIFFERENTIAL, OF_ALGEBRAIC = 1e-14, 1e-10
READS_DIFFERENTIAL_ONLY = {"C_rises"}


def _tau(name: str, t: float, h: float) -> float:
    part = OF_DIFFERENTIAL if name in READS_DIFFERENTIAL_ONLY else OF_ALGEBRAIC
    return part * (abs(t) + abs(h))


def _locations(case_id: str, rtol: float, monkeypatch: pytest.MonkeyPatch) -> tuple[Any, Any]:
    """The run and what its location found, with the function evaluated by the case itself."""
    maker, t_end = CASES[case_id]
    case, found = maker(), []
    functions = {output.id: output.build for output in case.outputs}
    locate = StepSearch._locate

    def seen(self: StepSearch, trials: Any, key: Any, trial: Any) -> Any:
        hit = locate(self, trials, key, trial)
        t = trials.history[0].s + self._state.t_r

        def g(length: float) -> float:
            x = trials.solve(length).solved.x
            named = dict(zip(case.problem.variable_ids, map(float, x), strict=True))
            return float(functions[key[1]](named, None, case.problem.parameters, None))

        later = g(hit.length + 100.0 * _tau(key[1], t, hit.length))
        x = trials.solve(hit.length).solved.x
        found.append(_Located(key[1], t, trial.h, hit.length, g(hit.length), later, x))
        return hit

    monkeypatch.setattr(StepSearch, "_locate", seen)
    return chosen(case, t_end, rtol), found


@pytest.mark.parametrize("rtol", (1e-6, 1e-8))
@pytest.mark.parametrize("case_id", WITH_EVENTS)
def test_the_location(case_id: str, rtol: float, monkeypatch: pytest.MonkeyPatch) -> None:
    """TX-A3 as ADR 0083 D5 has it. Its control: the same step to a length 100 tau_loc longer."""
    made, found = _locations(case_id, rtol, monkeypatch)
    expected = events_of(case_id)
    ends = [row.x for row in made.result.rows if row.order]
    assert [at.name for at in found] == [event["id"] for event in expected]
    for at, event in zip(found, expected, strict=True):
        band = 10.0 * abs(float(event["dg_dt"])) * _tau(at.name, at.t, at.length)
        assert abs(at.g) <= band < abs(at.later)
        assert at.length < at.full or at.g == 0.0
        if at.name != "C_rises":  # recorded only: the step stands
            assert any(np.array_equal(x, at.x) for x in ends)


# -- the start -------------------------------------------------------------------------------------


def _is(case: Case, x: Any, expected: dict[str, float]) -> None:
    for name, value in zip(case.problem.variable_ids, x, strict=True):
        assert abs(value - expected[name]) <= 1e-10 * case.scales[name]


def test_the_steady_start_of_the_tanks() -> None:
    """TX-A8: r_0 = -8 s, from a guess that is not steady."""
    case = two_tanks()
    guess = {"m1": 900.0, "m2": 600.0, "r": 0.0, "F12": 6.0, "pv": 0.6, "u": 0.3}
    start = np.array([guess[name] for name in case.problem.variable_ids])
    found = solve(case.problem, start, F7_DYNAMIC_V1.solve, trace=Trace())
    assert found.converged
    _is(case, found.x, {"m1": 1e3, "m2": 5e2, "r": -8.0, "F12": 10.0, "pv": 0.5, "u": 0.5})


def test_the_start_of_the_drum() -> None:
    """TX-A8: T and P follow from the amounts and the energy."""
    case = drum()
    held = {name: case.start[name] for name in ("N_A", "N_B", "U")}
    operator = held_operator(case.problem, case.problem.pairs, held)
    guess = {**case.start, "T": 330.0, "P": 1.2e5}
    start = np.array([guess[name] for name in case.problem.variable_ids])
    found = solve(
        operator, held_start(case.problem, start, held), F7_DYNAMIC_V1.solve, trace=Trace()
    )
    assert found.converged
    _is(case, found.x, {**held, "T": 320.0, "P": 1.5e5, "psi": 0.0})


# -- the drain (TX-A9) -----------------------------------------------------------------------------


@pytest.mark.parametrize("rtol", RTOLS)
def test_the_drain_ends_the_run(rtol: float) -> None:
    made, (event,) = registered("TX-5", rtol), events_of("TX-5")
    assert made.result.end.code == "holdup_dormancy_unsupported"
    assert dict(made.result.end.params) == {"unit": "vessel"}
    last = made.result.rows[-1]
    assert abs(last.t - float(event["t"])) <= C * rtol * float(event["tau_e"])
    assert last.t > 120.0 and 0.0 <= last.x[0] <= 1e-8


def test_a_shortened_step_is_judged(monkeypatch: pytest.MonkeyPatch) -> None:
    """Control: behind a step whose end is below the bound there is no complete one. If the halving
    that is valid is taken as it is, the drain is 0.056 s late, over its band of 0.025 s."""
    judge = ErrorControl.judge

    def full_steps_only(self: ErrorControl, trial: Any, past: Any) -> bool:
        return trial.h < self.h or judge(self, trial, past)

    monkeypatch.setattr(ErrorControl, "judge", full_steps_only)
    late = chosen(vessel(), 200.0, 1e-6).result.rows[-1].t - float(events_of("TX-5")[0]["t"])
    assert late > C * 1e-6 * 250.0


# -- the level loop --------------------------------------------------------------------------------


@pytest.mark.parametrize("rtol", (1e-6, 1e-8))
def test_the_integral_follows_the_limit(rtol: float) -> None:
    """TX-A10: r relaxes to tau_i (1 - b) / K_c while the output is on its limit, whatever the
    level; so the output returns at 591.107 kg and not at the level at which it left."""
    made = registered("TX-7B", rtol)
    (_, reached, _), (_, left, _) = made.events
    m, r = (made.case.problem.variable_ids.index(name) for name in "mr")
    rest = 200.0 * 0.5 / -3.0
    begun = made.at(reached)[r]
    for t in (100.0, 150.0):
        closed = rest + (begun - rest) * np.exp(-(t - reached) / 200.0)
        assert abs(made.at(t)[r] - closed) <= C * rtol * 10.0
    level = float(events_of("TX-7B")[1]["at"]["m"])
    assert abs(made.at(left)[m] - level) <= C * rtol * 1000.0
    assert level < 591.11 < 655.0 < made.at(reached)[m]


@pytest.mark.parametrize("rtol", (1e-6, 1e-8))
def test_the_loop_that_the_frozen_integral_cannot_end(rtol: float) -> None:
    """TX-A11: two regime events and the registered trajectory."""
    made = chosen(level_loop("TX-7S"), _last_time("TX-7S"), rtol)
    assert made.result.end is None
    _agree(made.events, made.case, events_of("TX-7S"), rtol)
    assert made.error("TX-7S") <= C * rtol


def _last_time(case_id: str) -> float:
    return max(map(float, REFERENCE["cases"][case_id]["back_calculation"]["grid"]))


# -- the algebraic block (TX-A17) ------------------------------------------------------------------


@pytest.mark.parametrize("case_id", CASES)
def test_the_condition_after_every_event(case_id: str) -> None:
    made = registered(case_id, 1e-6)
    problem = made.case.problem
    first = IndexGuard(problem, problem.pairs).algebraic_condition(made.result.rows[0].x)
    groups = [group.algebraic for group in made.result.groups if group.attempts]
    restarts = sum(row.order == 0 for row in made.result.rows[1:])
    assert len(groups) == restarts
    for found in (first, *groups):
        assert found.rcond_1 > NEAR_SINGULAR and found.limitation is None


# -- a rejected first step -------------------------------------------------------------------------


def test_a_first_length_that_is_too_long() -> None:
    """A given first length of 100 s is refused after every restart, and the events stay."""
    maker, t_end = CASES["TX-4"]
    made = chosen(maker(), t_end, 1e-6, h_initial=100.0)
    assert made.control.rejected > registered("TX-4", 1e-6).control.rejected
    _agree(made.events, made.case, events_of("TX-4"), 1e-6)
    assert made.error("TX-4") <= C * 1e-6
    times = [row.t for row in made.result.rows]
    assert all(late >= early for early, late in itertools.pairwise(times))
