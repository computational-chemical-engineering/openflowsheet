"""Which event is located, and which step has one that is not (`docs/design/TX-design.md` 2.5 e).

`StepSearch` on a planted step of length 1: each event's function is known in closed form, and no
length inside the planted ranges has a solution."""

from __future__ import annotations

import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from openflowsheet.dynamic.corrector import Solved, StepRefusedError
from openflowsheet.dynamic.found import Found
from openflowsheet.dynamic.search import StepSearch
from openflowsheet.dynamic.trials import Trial, Trials
from openflowsheet.dynamic.watch import Watch
from openflowsheet.orchestrator.dynamic_policy import TX_DYNAMIC_V1

#: The outlet amount whose flow may turn round.
FLOW = "F"

type Range = tuple[float, float]
type Function = Callable[[float], float]


def crossing(instant: float, at_0: float = 1.0, at_1: float = -1.0, power: float = 1.0) -> Function:
    """Falls through 0 at `instant` only, from `at_0` at 0 to `at_1` at 1."""

    def value(h: float) -> float:
        if h < instant:
            return at_0 * float((instant - h) / instant) ** power
        return at_1 * float((h - instant) / (1.0 - instant)) ** power

    return value


@dataclass
class Planted:
    """One step of length 1 with `events` (name, function), those of `acting` with an action."""

    events: Sequence[tuple[str, Function]]
    refused: Sequence[Range]
    tau: float = 1e-8
    acting: Sequence[str] = ()
    #: The flow of the outlet, negative where it has turned round.
    flow: Function = lambda h: 1.0
    trials: Any = field(init=False)

    def __post_init__(self) -> None:
        planted = self

        class PlantedTrials(Trials):
            def _solved(self, asked: float, s: float) -> Trial:
                self.solves += 1
                if any(low < asked < high for low, high in planted.refused):
                    raise StepRefusedError("domain", "planted")
                flow = planted.flow(asked)
                back = ((FLOW, -flow),) if flow < 0.0 else ()
                x = np.array([max(flow, 0.0)])
                solved = Solved(x, np.zeros(0), np.zeros(0), 1, (), back)
                nothing: Any = None
                return Trial(asked, s, s, nothing, solved, planted.watches(asked))

        nothing: Any = None
        origin: Any = SimpleNamespace(s=0.0)
        self.trials = PlantedTrials(nothing, nothing, [origin], nothing, nothing, nothing, 1)

    def watches(self, h: float) -> dict[Any, Watch]:
        found = {}
        for name, function in self.events:
            value = function(h)
            found["event", name, name] = Watch(
                "event", name, name, "two_sided", value, value >= 0.0, 0.0, crossing=True
            )
        return found

    def found(self) -> Found:
        """What the step gives, as `StepSearch.step` goes about it."""
        actions = {
            name: SimpleNamespace(actions=(name in self.acting) * (1,)) for name, _ in self.events
        }
        state: Any = SimpleNamespace(
            t=0.0,
            x=np.array([max(self.flow(0.0), 0.0)]),
            history=self.trials.history,
            time=lambda s: s,
            watches=self.watches(0.0),
            memory={},
            reader=SimpleNamespace(events=actions, location_tolerance=lambda key, t, h: self.tau),
            outlets={FLOW: ("U", "out")},
            turned=lambda solved: tuple(name for name, size in solved.held_back),
            leaves=lambda name, solved: False,  # each flow below 0 has `turned`
            open_part=lambda x: 0.0,  # the planted flow has no rows
            unproven=(),
            witnessed=lambda x: {},
            problem=SimpleNamespace(
                variable_ids=[FLOW], scaling=SimpleNamespace(column={FLOW: 1.0})
            ),
        )
        nothing: Any = None
        control: Any = SimpleNamespace(by_error=True, judge=lambda trial, history: True)
        search = StepSearch(state, nothing, nothing, TX_DYNAMIC_V1.locator, control)
        search.trials = lambda order: self.trials  # type: ignore[method-assign]
        return search.step(1.0, None, 1, 1e-6)


def _ranges(rnd: random.Random, shape: str) -> list[Range]:
    """Refused lengths: a gap at the start of the step, islands inside it, or both."""
    found = [(-1.0, 10 ** rnd.uniform(-8, -0.2))] if shape != "islands" else []
    if shape != "gap":
        for _ in range(rnd.randint(1, 4)):
            low = rnd.random()
            shortest = -9 if rnd.random() < 0.5 else -3
            found.append((low, low + 10 ** rnd.uniform(shortest, -0.7)))
    return found


def _instant(rnd: random.Random, ranges: Sequence[Range]) -> float:
    """Close to an end of a refused range, below one, or anywhere."""
    end = rnd.choice([e for low_high in ranges for e in low_high if 0.0 < e < 1.0] or [0.5])
    drawn = rnd.random()
    if drawn < 0.5:
        found = end + rnd.choice((-1, 1)) * 10 ** rnd.uniform(-11, -2)
    else:
        found = (end if drawn < 0.75 else 1.0) * rnd.random()
    return min(0.999, max(1e-12, found))


@pytest.mark.parametrize("shape", ["gap", "islands", "both"])
def test_no_instant_is_given_that_is_not_the_events(shape: str) -> None:
    """3000 steps with 1 to 4 events: an instant that is given is at most tau late, and of every
    other event the bracket holds the true one."""
    rnd = random.Random(1)
    wrong, outside, located, bracketed = [], [], 0, 0
    for case in range(3000):
        tau, ranges = 10 ** rnd.uniform(-9, -5), _ranges(rnd, shape)
        instants = [_instant(rnd, ranges) for _ in range(rnd.randint(1, 4))]
        powers = [rnd.choice((1.0, 1.0, 3.0, 0.5)) for _ in instants]
        if any(low < 1.0 < high for low, high in ranges):
            continue
        events = [
            (str(k), crossing(t, power=p))
            for k, (t, p) in enumerate(zip(instants, powers, strict=True))
        ]
        found = Planted(events, ranges, tau).found()
        assert found.trial is not None and found.trial.h == 1.0
        assert len(found.recorded) + len(found.unlocated) == len(events)
        for hit in found.recorded:
            located += 1
            if abs(hit.length - instants[int(hit.key[1])]) > tau * 1.0001:
                wrong.append((case, hit))
        for event in found.unlocated:
            bracketed += 1
            if not event.after <= instants[int(event.key[1])] <= event.until:
                outside.append((case, event))
    assert located > 1000 and bracketed > 500
    assert (len(wrong), len(outside)) == (0, 0), (located, bracketed)


# -- the step that an event without an instant belongs to ------------------------------------------

#: The first trial of `HIDDEN`'s search is at 0.5, in the range, so it ends at 0.6, above its own.
ISLAND = (0.45, 0.6)


def _names(events: Sequence[Any]) -> list[str]:
    return [event.key[1] for event in events]


def test_past_at_the_end_of_a_step_that_another_event_ends() -> None:
    events = [("hidden", crossing(0.3)), ("acts", crossing(0.4, 0.4, -0.6))]
    found = Planted(events, [ISLAND], acting=["acts"]).found()
    assert found.trial is not None and found.trial.h == pytest.approx(0.4, abs=1e-7)
    assert _names(found.hits) == ["acts"] and found.recorded == ()
    (hidden,) = found.unlocated
    assert hidden.key[1] == "hidden" and hidden.after <= 0.3 < hidden.until <= found.trial.h


def test_past_where_a_flow_turns_round() -> None:
    planted = Planted([("hidden", crossing(0.3))], [ISLAND], flow=crossing(0.4, 0.4, -0.6))
    found = planted.found()
    assert found.trial is not None and found.trial.h == pytest.approx(0.4, abs=1e-7)
    assert found.turned == FLOW and _names(found.unlocated) == ["hidden"]
    assert found.unlocated[0].after <= 0.3 < found.unlocated[0].until <= found.trial.h


@pytest.mark.parametrize("ended_by", ["event", "flow"])
def test_not_past_there_it_is_not_of_that_step(ended_by: str) -> None:
    hidden, ends = ("hidden", crossing(0.44)), crossing(0.4, 0.4, -0.6)
    if ended_by == "event":
        found = Planted([hidden, ("acts", ends)], [ISLAND], acting=["acts"]).found()
    else:
        found = Planted([hidden], [ISLAND], flow=ends).found()
    assert found.trial is not None and found.trial.h == pytest.approx(0.4, abs=1e-7)
    assert found.recorded == () and found.unlocated == ()


def test_an_action_without_an_instant_ends_the_run_only_in_its_step() -> None:
    """Past at the end of the step it ends the run; the reversal before it does so first."""
    hidden = ("hidden", crossing(0.44))
    found = Planted([hidden], [ISLAND], acting=["hidden"]).found()
    assert _names(found.failed) == ["hidden"] and found.unlocated == ()
    assert found.failed[0].after <= 0.44 < found.failed[0].until
    turned = Planted([hidden], [ISLAND], acting=["hidden"], flow=crossing(0.4, 0.4, -0.6)).found()
    assert turned.turned == FLOW and turned.failed == ()
