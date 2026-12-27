"""W1 to W21 of `docs/derivations/scripts/f7_rulings.json` as tests of the step loop (FR-7 of
`docs/derivations/F7-rulings.md`): one clock x' = 1, x(0) = 0, one event that reads it, at the
registered band, step and location tolerance. The expected instants are the JSON's.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable
from pathlib import Path
from typing import Any

import casadi as ca
import pytest
from loop_support import SpecProblem, loop_problem, opened, output, with_band

from openflowsheet.dynamic.events import Event
from openflowsheet.dynamic.location import Memory
from openflowsheet.dynamic.stepper import RunResult, StepSettings, run
from openflowsheet.orchestrator.dynamic_policy import F7_DYNAMIC_V1
from openflowsheet.units_v2.types import DiscreteState, EventAction

_JSON = Path(__file__).resolve().parents[2] / "docs/derivations/scripts/f7_rulings.json"
REGISTERED = json.loads(_JSON.read_text())["watch"]
CASES, STATES = REGISTERED["registered"], REGISTERED["states"]
TAU = 1e-12
#: Bands: W1 to W8 and W20, the others.
NARROW, WIDE = 1e-14, 1e-8


def clock(
    g: Callable[[Any, Any], Any],
    step: float,
    band: float,
    *,
    t_end: float = 1.0,
    writes: tuple[tuple[str, float], ...] = (),
    more: tuple[tuple[Event, Callable[[Any, Any], Any]], ...] = (),
    initial: float = 0.0,
    refuses: Callable[[Any], bool] = lambda x: False,
) -> RunResult:
    """The event `w` fires when `g(t, z)` falls through zero; z is a state the actions write."""
    problem = SpecProblem(
        ["x"], [("rate", lambda x, p: 1.0 + 0.0 * x["x"], "x")], {"z": initial}, refuses=refuses
    )
    actions = tuple(EventAction("assign", name, value) for name, value in writes)
    events = [Event("w", "g", "falling", 0, actions), *(event for event, _ in more)]
    outputs = [
        output("g", lambda x, p: g(x["x"], p["z"])),
        *(output(event.function, _on_clock(build)) for event, build in more),
    ]
    given = loop_problem(
        problem,
        t_end,
        events=events,
        outputs=outputs,
        states=[DiscreteState("z", "probe", None, initial)],
        policy=with_band(F7_DYNAMIC_V1, band, TAU),
    )
    return run(given, opened(problem, {"x": 0.0}), StepSettings(step))


def _on_clock(build: Callable[[Any, Any], Any]) -> Callable[[Any, Any], Any]:
    return lambda x, p: build(x["x"], p["z"])


def fired(result: RunResult, name: str = "w") -> list[float]:
    return [r.t for r in result.groups for event, _ in r.events if event == name]


FUNCTIONS: dict[str, Callable[[Any, Any], Any]] = {
    "W1": lambda t, z: t * (0.3 - t),
    "W2": lambda t, z: -t,
    "W3": lambda t, z: t,
    "W4": lambda t, z: t * t * (0.3 - t),
    "W5": lambda t, z: t * (0.3 - t) - 1e-17,
    "W6": lambda t, z: (t - 0.5) ** 2,
    "W7": lambda t, z: (t - 0.5) ** 2 - 0.01,
    "W8": lambda t, z: (t - 0.5) ** 2 - 0.01,
    "W9": lambda t, z: t * (1.0 / 16.0 - t),
    "W10": lambda t, z: t * t * (0.5 - t),
    "W11": lambda t, z: 10.0 * t * (t - 0.3) * (t - 1.0 - 1e-8),
    "W12": lambda t, z: -(ca.fmax(t - 0.7, 0.0) ** 2),
    "W13": lambda t, z: 1e-8 - t * t,
    "W14": lambda t, z: -t,
    "W15": lambda t, z: t * (t - 0.2) * (t - 0.4) * (0.7 - t),
}


@pytest.mark.parametrize("case", ["W1", "W2", "W3", "W4", "W5", "W6", "W7", "W8"])
def test_the_instant_of_a_crossing(case: str) -> None:
    registered = CASES[case]
    result = clock(FUNCTIONS[case], float(registered["step"]), NARROW)
    found = fired(result)
    assert result.end is None
    if registered["event"] is None:
        assert found == []
    else:
        assert len(found) == 1 and abs(found[0] - registered["event"]) <= 2.0 * TAU
        ((_, solves),) = result.groups[0].solves
        assert solves <= 12 + math.ceil(math.log2(float(registered["step"]) / TAU)) + 1
    assert bool(result.touched) == registered["touched"]


@pytest.mark.parametrize("case", ["W9", "W10", "W11", "W12", "W13", "W14"])
def test_the_event_is_where_the_function_leaves_its_band(case: str) -> None:
    registered = CASES[case]
    late = 1e-3 if case == "W14" else 0.0
    refuses = (lambda x: 0.0 < x["x"] < late) if late else (lambda x: False)
    result = clock(FUNCTIONS[case], 1.0, WIDE, refuses=refuses)
    (found,) = fired(result)
    exit_ = registered["exit"]
    # the JSON's exits have 10 digits
    assert exit_ * (1.0 - 1e-9) <= found <= exit_ * (1.0 + 1e-9) + TAU
    ((_, solves),) = result.groups[0].solves
    assert solves <= 12 + math.ceil(math.log2(1.0 / TAU)) + 1


def test_a_function_that_leaves_twice_is_found_at_an_exit() -> None:
    (found,) = fired(clock(FUNCTIONS["W15"], 1.0, WIDE))
    exits = CASES["W15"]["exits"]
    assert min(abs(found - at) for at in exits) <= TAU + 1e-9


def _peak(t: Any, z: Any) -> Any:
    return -0.5 + 4.0 * t * (1.0 - t)


def test_a_crossing_born_below_does_not_fire() -> None:
    assert STATES["W16a"]["expected"] is None and fired(clock(_peak, 1.0, WIDE)) == []
    (found,) = fired(clock(_peak, 0.25, WIDE))
    assert abs(found - STATES["W16b"]["expected"]) <= 1e-9 + TAU
    hump = clock(lambda t, z: -((t - 0.5) ** 2) - WIDE / 2.0, 0.25, WIDE, t_end=1.5)
    assert STATES["W18a"]["expected"] is None and fired(hump) == []


def _mover(at: float, value: float) -> tuple[Event, Callable[[Any, Any], Any]]:
    """An event at the instant `at` that writes z."""
    event = Event("move", "m", "falling", 1, (EventAction("assign", "z", value),))
    return event, lambda t, z: at - t


def test_a_group_that_moves_a_function_past_its_band() -> None:
    # W17a: G = z is 0, in its band, and a group at 0.5 moves it to -0.4
    moved = clock(lambda t, z: z, 1.0, WIDE, more=(_mover(0.5, -0.4),))
    assert STATES["W17a"]["expected"] is True and len(fired(moved)) == 1
    assert fired(moved)[0] == fired(moved, "move")[0]
    # W17b: it fired in the step, and the same group moves it further down
    again = clock(lambda t, z: 0.5 - t + z, 1.0, WIDE, more=(_mover(0.5, -0.4),))
    assert STATES["W17b"]["expected"] is False and len(fired(again)) == 1


def test_a_group_that_lifts_a_function_into_its_band_does_not_arm_it() -> None:
    # W18b: below at -0.4, a group at 0.5 puts it at 1e-14, and it falls from there
    def g(t: Any, z: Any) -> Any:
        return -0.4 + z - ca.fmax(t - 0.5, 0.0)

    result = clock(g, 1.0, WIDE, more=(_mover(0.5, 0.4 + 1e-14),))
    assert STATES["W18b"]["expected"] is None
    assert len(fired(result, "move")) == 1 and fired(result) == []


def test_an_event_that_fired_waits_until_it_is_above_its_band() -> None:
    # W19: it fires at G just below 0 and goes on down
    once = clock(lambda t, z: 0.5 - t, 0.25, WIDE, writes=(("z", 1.0),))
    assert STATES["W19"]["expected"] is None and len(fired(once)) == 1
    # W20a: fired in another's group at G* = 5e-14 > delta; it then crosses zero and does not fire
    near = clock(lambda t, z: 0.5 + 5e-14 - t, 1.0, NARROW, writes=(("z", 2.0),),
                 more=(_mover(0.5, 2.0),))  # fmt: skip
    assert STATES["W20a"]["expected"] is None and len(fired(near)) == 1
    # W20b: the action raises it to 1, and it falls at 2 per second: again 0.5 s later
    lifted = clock(lambda t, z: ca.if_else(z > 0.5, 1.0 - 2.0 * (t - 0.5), 0.5 - t), 1.0, NARROW,
                   t_end=1.5, writes=(("z", 1.0),))  # fmt: skip
    first, second = fired(lifted)
    assert abs(second - first - STATES["W20b"]["expected"]) <= 2.0 * TAU


def test_a_condition_whose_set_was_refused_fires_at_every_opening() -> None:
    # W21 on the memory; the loop's part, `Regroup.reopened`, has its test with a phase
    memory, firings = Memory("in_band", WIDE, WIDE), 0
    for _ in range(5):
        firings += memory.past(-1.1 * WIDE - 1.0) and memory.level == WIDE
        memory = Memory("in_band", WIDE, WIDE)
    assert firings == STATES["W21"]["firings_in_5_steps"]
