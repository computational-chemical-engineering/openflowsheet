"""The start step after a change of the open set (`docs/design/TX-design.md` 2.5; the check
D08-TX-CHECK5 for events before its end).

The flash keeps a bubble of over 1e-12 of the contents, here 3.17e-8 mol of which 59 % is N2. So N2
at f mol/s has no solved step shorter than `1.87e-8 / f` s, and every longer one is solved
(`docs/TX_DECISIONS.md`, TX-FIX-A)."""

from __future__ import annotations

import functools
import itertools
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parents[1] / "f7"))

import drum_runs  # type: ignore[import-not-found]
import numpy as np
import pytest
import test_drum_downstream  # type: ignore[import-not-found]
from flow_cases import (  # type: ignore[import-not-found]
    as_controlled,
    controlled,
    cubic,
    gas_into_liquid,
)
from method_runs import MethodRun  # type: ignore[import-not-found]
from tank_support import composed  # type: ignore[import-not-found]

from openflowsheet.dynamic import location
from openflowsheet.dynamic.control import ErrorControl, Estimates
from openflowsheet.dynamic.corrector import StepRefusedError
from openflowsheet.dynamic.formula import BDF_VARIABLE
from openflowsheet.dynamic.search import StepSearch
from openflowsheet.dynamic.start import Restart, StartSettings
from openflowsheet.dynamic.stepper import StepSettings
from openflowsheet.dynamic.trials import Trials

RTOL = 1e-6
VESSEL, DRUM = "V1#cv", "drum#contents"
#: Pa: the vessel of `gas_into_liquid` at t = 0.
P_START = 3e6
#: mol: what must have come in before a step is solved.
BUBBLE = 1.87e-8


@functools.cache
def _gas(feed: float, heat: float) -> Any:
    return gas_into_liquid(feed, heat)


def _late(made: Any) -> float:
    """How far the start step's own solution is from the state before it, in weights of P."""
    x, start = made.result.rows[0].x, made.result.starts[0].x
    p = made.case.problem.variable_ids.index("V1~x[p]")
    return float(abs(start[p] - x[p]) / made.control.settings.norm.weights(x)[p])


def _growth(made: Any) -> float:
    """What the ledger's recurrence makes of one unit of rounding in every step of a run that begins
    with a start step (TX-design section 3, "Rounding"): the most over the steps."""
    (start,) = made.result.starts
    rows = made.result.rows[start.before :]
    ends, units = [0.0, -start.slope_length], [np.zeros(len(rows)), np.zeros(len(rows))]
    for k, row in enumerate(rows):
        held = min(row.order + 1, len(ends))
        formula = BDF_VARIABLE.formula(row.s - ends[0], [ends[0] - s for s in ends[:held]])
        made_of = -formula.past(units[:held]) / formula.a
        made_of[k] += 1.0
        ends, units = [row.s, *ends], [made_of, *units]
    return float(max(np.abs(unit).sum() for unit in units))


@pytest.mark.parametrize(("feed", "heat"), [(1e-6, 0.0), (1e-6, 1e3), (1e-6, 1e5), (1e-7, 1e3)])
def test_a_gas_that_enters_a_liquid(feed: float, heat: float) -> None:
    """The bubble's first steps have no solution up to 0.019 or 0.19 s. The run starts from the
    state at the instant all the same.

    The closure is the rounding of the contents, 3.6 units in the last place in each step, times
    what the doubled lengths of the starting phase make of it: 966 times where that goes to order 4
    (2.0e-13), 6 to 38 times in the other three (at most 5.4e-15)."""
    made = _gas(feed, heat)
    result = made.result
    assert result.end is None and result.rows[-1].t == 5.0
    (born,), (start,) = result.groups, result.starts
    assert born.t == 0.0 and [point for point, _ in born.jump] == [VESSEL]
    assert born.jump[0][1] <= 0.01
    first = result.rows[start.before]
    assert first.order == 1 and first.s >= 2.0 * start.s > 0.0
    assert start.slope_length == first.s and start.t == start.s
    assert BUBBLE <= start.s * feed <= 2.0 * BUBBLE
    assert made.state.closure.max() <= 4.0 * np.finfo(float).eps * _growth(made) < 1e-10


def test_the_pressure_with_a_duty_is_that_of_fixed_steps() -> None:
    row = _gas(1e-6, 1e3).result.rows[-1]
    p = _gas(1e-6, 1e3).case.problem.variable_ids.index("V1~x[p]")
    assert row.x[p] - P_START == pytest.approx(5187.0, rel=0.01)  # `bdf.fixed1` at 1 s


def test_the_start_step_itself_is_no_restart_state() -> None:
    """Control: at delta, 0.33 and 0.66 s, the pressure is over 100 and 200 weights further."""
    assert _late(_gas(1e-7, 1e3)) > 100.0
    assert _late(_gas(3e-8, 1e3)) > 200.0


def test_a_first_step_as_long_as_delta_would_show_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Control: the differential columns of a first step of length delta are on the line by
    construction, so the first step is at least twice as long."""
    seen: list[Any] = []
    judge = ErrorControl.judge

    def kept(self: ErrorControl, trial: Any, past: Any) -> bool:
        if past[0].s == 0.0 and not seen:
            found = Estimates(trial, past, self.settings.norm)
            seen.append(np.abs(found.difference(2)) / self.settings.norm.weights(past[0].x))
        return judge(self, trial, past)

    monkeypatch.setattr(ErrorControl, "judge", kept)
    made = gas_into_liquid(1e-6, 1e5)
    columns = [
        made.case.problem.variable_ids.index(p.column) for p in made.case.spec.differential_map
    ]
    honest = seen.pop()[columns].max()
    begin = Restart.__init__

    def as_long(self: Restart, *given: Any) -> None:
        begin(self, *given[:-1], StartSettings(least=1.0))

    monkeypatch.setattr(Restart, "__init__", as_long)
    gas_into_liquid(1e-6, 1e5)
    assert seen.pop()[columns].max() < 1e-6 * honest


def test_too_little_gas_ends_typed() -> None:
    end = gas_into_liquid(1e-8, 0.0).result.end
    assert end is not None and end.code == "reinitialisation_failed"


# -- events before the end of the start step -------------------------------------------------------


def _above(name: str, more: float, write: Any = None) -> Any:
    return name, lambda x: x["V1~x[p]"] - (P_START + more), "pressure", "rising", write


def _due(name: str, made: Any, more: float) -> None:
    """The one bracket of the event holds the time at which P, whose slope with 1 kW is 1038 to
    1080 Pa/s, passes `more`."""
    (found,) = [event for event in made.result.unlocated if event.key[1] == f"{name}_event"]
    assert found.after < more / 1038.0 and more / 1080.0 < found.until


def test_an_event_in_steps_without_a_solution_has_a_bracket_only() -> None:
    """At 3e-8 mol/s no step from t = 0 up to 0.62 s has a solution, and P passes 300 Pa more at
    0.29 s. It passes 3000 Pa more at 2.86 s, where the steps are solved."""
    made = gas_into_liquid(3e-8, 1e3, declared=[_above("few", 300.0), _above("many", 3000.0)])
    assert made.result.end is None
    _due("few", made, 300.0)
    (few,) = made.result.unlocated
    assert few.after == 0.0
    assert few.until * 3e-8 == pytest.approx(BUBBLE, rel=0.01)
    (many,) = [g for g in made.result.groups if g.events]
    assert many.events[0][0] == "many_event"
    assert 3000.0 / 1080.0 < many.t < 3000.0 / 1038.0


def test_so_it_has_in_a_later_step(monkeypatch: pytest.MonkeyPatch) -> None:
    """The refusals are planted: none of the model's is known behind the first step. No step that
    ends between 2.5 and 3 s has a solution, and P passes 3000 Pa more in there."""
    solved = Trials._solved

    def refusing(self: Trials, asked: float, s: float) -> Any:
        if 2.5 < s < 3.0:
            raise StepRefusedError("domain", "planted")
        return solved(self, asked, s)

    monkeypatch.setattr(Trials, "_solved", refusing)
    made = gas_into_liquid(1e-7, 1e3, declared=[_above("many", 3000.0)])
    assert made.result.end is None and not any(g.events for g in made.result.groups)
    _due("many", made, 3000.0)
    (many,) = made.result.unlocated
    assert 0.0 < many.after <= 2.5 and 3.0 <= many.until < 3.0 + 1e-6


def test_two_events_there_have_one_bracket() -> None:
    """Due at 0.005 and 0.014 s; no step up to 0.0187 s has a solution."""
    made = gas_into_liquid(1e-6, 1e3, declared=[_above("b", 5.0), _above("a", 15.0)])
    assert made.result.end is None and not any(g.events for g in made.result.groups)
    _due("b", made, 5.0)
    _due("a", made, 15.0)
    first, second = made.result.unlocated
    assert (first.after, first.until) == (second.after, second.until)


#: Pa above the start. At 1e-6 mol/s no step up to 0.0187 s has a solution, and P passes the first
#: five of them before that.
SIX = (5.0, 10.0, 15.0, 19.0, 19.6, 40.0)


def _six(declared: Sequence[float]) -> tuple[dict[str, tuple[float, float]], dict[str, float]]:
    """The brackets and the instants of the events at `declared`."""
    made = gas_into_liquid(1e-6, 1e3, declared=[_above(f"p{more:g}", more) for more in declared])
    assert made.result.end is None
    brackets = {u.key[1]: (u.after, u.until) for u in made.result.unlocated}
    return brackets, {e[0]: g.t for g in made.result.groups for e in g.events}


def test_the_other_events_do_not_decide_which_is_located() -> None:
    """Together, in reverse order and each alone the answers are the same: the instant to the last
    bit, a bracket up to where a search ends at the edge of the solved steps, which rounding
    makes uncertain by 2e-10 s."""
    brackets, instants = _six(SIX)
    assert set(brackets) == {f"p{more:g}_event" for more in SIX[:-1]}
    for after, until in brackets.values():
        assert after == 0.0 and until == pytest.approx(0.018672, abs=1e-6)
    assert set(instants) == {"p40_event"}
    assert instants["p40_event"] == pytest.approx(0.0373237, abs=1e-7)
    for declared in (SIX[::-1], *([more] for more in SIX)):
        names = {f"p{more:g}_event" for more in declared}
        between, at = _six(declared)
        assert between == {
            name: pytest.approx(brackets[name], abs=1e-9) for name in names & set(brackets)
        }
        assert at == {name: instants[name] for name in names & set(instants)}


def test_one_past_at_the_end_of_a_step_that_another_ends(monkeypatch: pytest.MonkeyPatch) -> None:
    """Planted: no step from before 1.2 s that ends between 1.7 and 1.9 s has a solution. P passes
    1300 Pa more at 1.25 s, but the search for it ends at 1.9 s; the step ends at 1500 Pa more,
    1.44 s. The event is past there, so it is reported in that step, and not again after it."""
    solved = Trials._solved
    searched = StepSearch._locate

    def refusing(self: Trials, asked: float, s: float) -> Any:
        if self.time(self.history[0].s) < 1.2 and 1.7 < self.time(s) < 1.9:
            raise StepRefusedError("domain", "planted")
        return solved(self, asked, s)

    def bisected(self: StepSearch, trials: Trials, key: Any, trial: Any) -> Any:
        """The search for `hidden` begins at a refused length."""
        if key[1] != "hidden_event":
            return searched(self, trials, key, trial)
        begun = self._state.t
        with monkeypatch.context() as planted:
            planted.setattr(location, "_between", _begins_at(1.8 - begun))
            return searched(self, trials, key, trial)

    monkeypatch.setattr(Trials, "_solved", refusing)
    monkeypatch.setattr(StepSearch, "_locate", bisected)
    declared = [_above("hidden", 1300.0), _above("acts", 1500.0, (_duty(), 1e3))]
    made = gas_into_liquid(1e-7, 1e3, declared=declared)
    assert made.result.end is None
    _due("hidden", made, 1300.0)
    (hidden,) = made.result.unlocated
    (acts,) = [g for g in made.result.groups if g.events]
    assert acts.events[0][0] == "acts_event" and hidden.until <= acts.t < 1.7


def _begins_at(length: float) -> Any:
    """`location._between` with a first trial at `length`, then by halves."""
    first = [length]

    def between(low: Any, high: Any, keep: Any) -> float:
        return first.pop() if first else 0.5 * float(low[0] + high[0])

    return between


def test_an_event_behind_them_has_its_instant() -> None:
    """At 1e-7 mol/s the steps are solved from 0.19 s on."""
    made = gas_into_liquid(1e-7, 1e3, declared=[_above("few", 300.0)])
    assert made.result.end is None and made.result.unlocated == []
    (found,) = [g for g in made.result.groups if g.events]
    assert 300.0 / 1080.0 < found.t < 300.0 / 1038.0


def _duty() -> str:
    probe = _gas(3e-8, 1e3).case.problem
    (duty,) = [name for name in probe.parameters if "duty" in name.lower()]
    return str(duty)


def test_such_an_event_with_an_action_ends_the_run() -> None:
    made = gas_into_liquid(3e-8, 1e3, declared=[_above("few", 300.0, (_duty(), 0.0))])
    end = made.result.end
    assert end is not None and end.code == "event_location_failed"
    assert dict(end.params) == {"event": "few_event"} and made.result.steps == 0


def test_so_it_does_beside_one_without_an_action() -> None:
    """The run's record has the two times of the event that ended it."""
    acting = _above("p400", 400.0, (_duty(), 0.0))
    made = gas_into_liquid(3e-8, 1e3, declared=[_above("p300", 300.0), acting])
    end = made.result.end
    assert end is not None and end.code == "event_location_failed"
    assert dict(end.params) == {"event": "p400_event"} and made.result.steps == 0
    (found,) = made.result.unlocated
    assert found.key[1] == "p400_event" and found.after == 0.0
    assert found.until == pytest.approx(0.62248, abs=1e-5)


# -- phases that appear and leave ------------------------------------------------------------------


def _water(rtol: float = RTOL) -> Any:
    """A vessel full of water boils from 0.03 s on, and the bubble collapses at 7.47105 s."""
    vessel = MethodRun(composed("composed.iapws95-v1"), [1.0], 420.0, 5e5)
    _, given, opening = vessel.given(((5.0,), (-4e6, 8e6)), 15.0)
    return controlled(given, opening, rtol)


def _flooded(monkeypatch: pytest.MonkeyPatch) -> Any:
    """The vapour of a drum of 1 m3 leaves at 361.5 s; its outlet's flow jumps."""
    made = as_controlled(monkeypatch, drum_runs, RTOL)
    fed = drum_runs.feed([5.0], [100.0, 200.0])
    drum_runs.drum_run(drum_runs.drum(1.0, [fed], 400.0), StepSettings(1.0))
    return made[0]


def _limit(made: Any, point: str) -> float:
    problem, blocks = made.case.problem, made.control.settings.norm.blocks
    column = problem.variable_ids.index(problem.compiled.points[point].spec_inputs[-1])
    width = len(problem.variable_ids) if blocks is None else int(np.sum(blocks == blocks[column]))
    return StartSettings().jump_limit(width)


@pytest.mark.parametrize("rtol", [1e-4, 1e-5, 1e-6, 1e-7, 1e-8])
def test_water_boils_and_the_bubble_collapses(rtol: float) -> None:
    """The instant converges with rtol. With the volume row 5e4 tolerances open (before R-1453) the
    old set had a state up to 2.5 ms past it, P jumped by 1.9e4 weights at 1e-6, and the runs at
    1e-4, 1e-7 and 1e-8 ended typed."""
    made = _water(rtol)
    assert made.result.end is None and made.result.rows[-1].t == 15.0
    born, gone = [g for g in made.result.groups if g.changes]
    assert gone.t == pytest.approx(7.4710506, abs=max(0.4 * rtol, 1e-5))
    if rtol >= RTOL:
        assert dict(born.jump)[VESSEL] < 0.1
        assert dict(gone.jump)[VESSEL] < _limit(made, VESSEL)


def test_a_drum_floods(monkeypatch: pytest.MonkeyPatch) -> None:
    made = _flooded(monkeypatch)
    assert made.result.end is None and made.result.rows[-1].t == 400.0
    assert made.state.closure.max() <= 1e-10
    jumps = [weights for g in made.result.groups for _, weights in g.jump]
    assert jumps and max(jumps) < 1.0 < _limit(made, DRUM)


def test_a_heater_behind_a_liquid_that_appears(monkeypatch: pytest.MonkeyPatch) -> None:
    made = as_controlled(monkeypatch, test_drum_downstream, RTOL)
    test_drum_downstream._run(0.0, 6.0, 1.0)
    assert made[0].result.end is None and made[0].result.rows[-1].t == 6.0


def test_a_new_phase_alone_is_no_criterion(monkeypatch: pytest.MonkeyPatch) -> None:
    """Control: with a start step only where a phase is new, the run ends where one leaves."""
    make = Restart._made

    def where_new(self: Restart, h: float, longest: float) -> bool:
        state = self._state
        before = [len(v) for k, v in state.origin.sets.items() if k[0] == "phase_set"]
        now = [len(v) for k, v in state.sets().items() if k[0] == "phase_set"]
        return any(n > b for n, b in zip(now, before, strict=True)) and make(self, h, longest)

    monkeypatch.setattr(Restart, "_made", where_new)
    made = _water()
    assert made.result.end is not None
    assert made.result.rows[-1].t == pytest.approx(7.47105, abs=1e-5)


# -- events at the instant of an appearance --------------------------------------------------------


def _times(made: Any) -> list[tuple[float, float]]:
    return [(row.t, row.s) for row in made.result.rows]


def test_an_event_on_the_column_that_jumps() -> None:
    """The enthalpy of the liquid's outlet falls below 0 as the liquid appears, long before delta:
    the step ends there and shows no start row."""
    write = ("q_drum~p", -1.3e4)
    made = cubic(
        1e-6, (), [("h_L", lambda x: x["L~h"], "specific_enthalpy", "falling", write)], 12.0
    )
    assert made.result.end is None and made.control.rejected == 0
    born, acted = made.result.groups
    assert born.changes and acted.events[0][0] == "h_L_event"
    assert 0.0 < acted.t - born.t < 1e-8
    assert made.result.starts == [] and dict(born.jump)[DRUM] < 1.0
    assert all(b[0] >= a[0] for a, b in itertools.pairwise(_times(made)))


def test_an_event_with_an_action_at_the_appearance() -> None:
    """One group: the held solve in the set before, the seed, the start step."""
    plain = cubic(1e-6, t_end=12.0)
    (born,) = plain.result.groups
    p = plain.at(born.t)[plain.case.problem.variable_ids.index("drum~x[p]")]
    write = ("q_drum~p", -1.3e4)
    declared = [("low", lambda x: x["drum~x[p]"] - p, "pressure", "falling", write)]
    made = cubic(1e-6, (), declared, 12.0)
    assert made.result.end is None and made.control.rejected == 0
    (both,) = made.result.groups
    assert both.changes and both.events[0][0] == "low_event" and both.attempts == 1
    (start,) = made.result.starts
    assert made.result.rows[start.before].s >= 2.0 * start.s
