"""A run whose state is refused soon after a restart (`docs/design/TX-design.md` 2.4, "Too short"):
no length below 2^-48 of the time since the restart is attempted, by whatever path it is asked for,
and the run ends `step_too_short` (FINDING TX-WO8a-D)."""

from __future__ import annotations

import dataclasses
import random
from collections.abc import Iterator
from typing import Any

import pytest
from cases import Case, Chosen, chosen  # type: ignore[import-not-found]
from loop_support import SpecProblem, output  # type: ignore[import-not-found]

from openflowsheet.dynamic.corrector import StepRefusedError
from openflowsheet.dynamic.events import Event
from openflowsheet.dynamic.inputs import TimeInput
from openflowsheet.dynamic.trials import Trial, Trials
from openflowsheet.units_v2.types import DiscreteState, EventAction

DUTY, LEAK, HEAT, COLD = 5e4, 1000.0, 1e6, 300.0
#: The evaluation is refused above this temperature, which the tank has at EDGE, s. No event is
#: there.
HOT, EDGE = 306.4, 136.9624
SCALES = {"U": 1e8, "T": 100.0, "q": 5e4}
NUMBERS = (2.0**-48, 1e-300)


def _tank(restart: float, hot: float = HOT) -> Case:
    """A breakpoint at `restart`, at which the duty does not change."""
    rows = [
        ("energy", lambda x, p: LEAK * (COLD - x["T"]) + x["q"], "U"),
        ("content", lambda x, p: (x["U"] - HEAT * (x["T"] - COLD)) / HEAT, None),
        ("duty", lambda x, p: x["q"] - p["duty"], None),
    ]
    problem = SpecProblem(
        list(SCALES), rows, {"duty": DUTY}, scales=SCALES, refuses=lambda x: x["T"] > hot
    )
    start = {"U": 0.0, "T": COLD, "q": DUTY}
    idle = TimeInput("duty", "piecewise_constant", (restart,), (DUTY, DUTY))
    return Case(problem, start, SCALES, lambda x: [(DUTY, LEAK * (COLD - x[1]))], (idle,))


@pytest.fixture
def attempts(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[tuple[float, float]]]:
    """(s, h) of every solve."""
    made: list[tuple[float, float]] = []
    solved = Trials._solved

    def counted(self: Trials, asked: float, s: float) -> Trial:
        made.append((self.history[0].s, asked))
        return solved(self, asked, s)

    monkeypatch.setattr(Trials, "_solved", counted)
    yield made
    part, least = NUMBERS
    assert all(h >= max(part * s, least) for s, h in made)


def _ends_at_the_edge(made: Chosen, solves: int) -> None:
    end = made.result.end
    assert end is not None and end.code == "time_step_refused"
    assert end.params["reason"] == "step_too_short"
    assert made.result.rows[-1].t == pytest.approx(EDGE, abs=1e-3)
    assert solves <= 500


#: FINDING TX-WO12-A: from some step on the state does not move by one ulp, a step twice as long is
#: refused, and both lengths are above 2^-48 s. No accepted rule ends that before `max_steps`.
STANDS = pytest.mark.xfail(strict=True, reason="FINDING TX-WO12-A: the state stands, s goes on")


@pytest.mark.parametrize(
    "restart",
    [
        100.0,
        126.9,
        133.0,
        *(pytest.param(at, marks=STANDS) for at in (135.0, 136.0, 136.5, 136.9)),
    ],
)
def test_an_edge_after_a_breakpoint(restart: float, attempts: list[Any]) -> None:
    """At 133 s it ended in a `ZeroDivisionError`: 2^-30 of the first attempt is less than an ulp
    of s."""
    _ends_at_the_edge(chosen(_tank(restart), 1000.0, 1e-6, max_steps=200), len(attempts))


def test_an_edge_after_an_event(attempts: list[Any]) -> None:
    """The tank is at 306.2 K some 4.6 s before; the event sets a duty that is the same."""
    case = dataclasses.replace(
        _tank(1.0),
        events=(Event("warm", "warm", "rising", 0, (EventAction("assign", "duty", DUTY),)),),
        outputs=(output("warm", lambda x, p: x["T"] - 306.2, "temperature"),),
        states=(DiscreteState("duty", "test", None, DUTY),),
        inputs=(),
    )
    made = chosen(case, 1000.0, 1e-6, max_steps=200)
    assert len(made.result.groups) == 1 and made.result.rows[-1].s < 10.0
    _ends_at_the_edge(made, len(attempts))


REASONS = ("domain", "below_bound", "not_converged", "singular")


@pytest.mark.parametrize("part", [0.5, 0.9, 0.97])
def test_refusals_at_random(
    part: float, monkeypatch: pytest.MonkeyPatch, attempts: list[Any]
) -> None:
    """From a random step on, a solve is refused with the probability `part`: the run ends, and no
    two rows between two restarts have one s."""
    counted = Trials._solved
    ends = set()
    for seed in range(20):
        rnd = random.Random(seed)
        sound = rnd.randrange(60)

        def refusing(
            self: Trials, asked: float, s: float, rnd: Any = rnd, sound: int = len(attempts) + sound
        ) -> Trial:
            found = counted(self, asked, s)
            if len(attempts) > sound and rnd.random() < part:
                raise StepRefusedError(rnd.choice(REASONS), "planted")  # type: ignore[arg-type]
            return found

        monkeypatch.setattr(Trials, "_solved", refusing)
        made = chosen(_tank(rnd.uniform(0.0, 100.0), 400.0), 1000.0, 1e-6, max_steps=300).result
        ends.add(None if made.end is None else made.end.params["reason"])
        for before, after in zip(made.rows, made.rows[1:], strict=False):
            assert after.s > before.s or after.s == 0.0
    assert ends <= {None, "step_too_short", "step_limit", *REASONS}
    assert part == 0.5 or "step_too_short" in ends
