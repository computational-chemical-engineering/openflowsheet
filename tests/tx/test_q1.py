"""Q1.A11 (b) and Q1.A13 (a) to (f) of `docs/roadmap/foundation-rulings.md` on `bdf.variable`, by
their own texts: Q1.A11 (b) up to the drain event (ADR 0066 A-5; what follows it is X26's), Q1.A13
(e) with the band of `F7-rulings.md` section 4.

Q1.A13 has a fixed length of 0.125 s. It is run so, with `h_initial` and `h_max`, and once more
with the control's own steps."""

from __future__ import annotations

import functools
from typing import Any

import pytest
from cases import Case, Chosen, chosen  # type: ignore[import-not-found]
from loop_support import SpecProblem, output  # type: ignore[import-not-found]

from openflowsheet.dynamic.events import Event
from openflowsheet.dynamic.reader import Volume
from openflowsheet.orchestrator.dynamic_policy import F7_DYNAMIC_V1
from openflowsheet.units_v2.types import DiscreteState, EventAction

RTOLS = (1e-4, 1e-6, 1e-8)

# -- the drained vessel, Q1.A11 (b) ----------------------------------------------------------------

SPECIFIC = 8.314462618 / 0.028  # J/(kg K)
C_V, C_P, T_0, FLOW = 2.5 * SPECIFIC, 3.5 * SPECIFIC, 300.0, 0.01
DUTY = FLOW * SPECIFIC * T_0


def _vessel() -> Case:
    sizes = {"m": 1.0, "U": 1e5, "T": 300.0}
    problem = SpecProblem(
        ["m", "U", "T"],
        [
            ("m_hold", lambda x, p: -p["flow"], "m"),
            ("u_hold", lambda x, p: p["duty"] - p["flow"] * C_P * x["T"], "U"),
            ("state", lambda x, p: x["U"] - x["m"] * C_V * x["T"], None),
        ],
        {"flow": FLOW, "duty": DUTY},
        kinds={"U": "internal_energy"},
        lower={"m": 0.0},
        scales=sizes,
    )

    def fluxes(x: Any) -> list[tuple[float, ...]]:
        return [(-FLOW,), (DUTY, -FLOW * C_P * x[2])]

    start = {"m": 1.0, "U": C_V * T_0, "T": T_0}
    volume = Volume("V#cv", "V", ("m",), (1.0,))
    return Case(problem, start, sizes, fluxes, volumes=(volume,))


@pytest.mark.parametrize("rtol", RTOLS)
def test_the_drained_vessel(rtol: float) -> None:
    """1 kg at 300 K, 0.01 kg/s out, the duty that holds T: empty at 100 s."""
    made = chosen(_vessel(), 200.0, rtol)
    end = made.result.end
    assert (end.code, dict(end.params)) == ("holdup_dormancy_unsupported", {"unit": "V"})
    last = made.result.rows[-1]
    assert abs(last.t - 100.0) <= 1e-9 * 100.0
    assert 0.0 <= last.x[0] <= 1e-8  # the drain defect
    assert max(abs(row.x[2] - T_0) for row in made.result.rows) <= 1e-8 * T_0
    assert made.closure() <= 1e-10 and made.state.closure.max() <= 1e-10


# -- simultaneous events, Q1.A13 -------------------------------------------------------------------

STEP, AT = 0.125, 0.95
TAU_LOC = 1e-14 * (AT + STEP)
BAND = 10.0 * F7_DYNAMIC_V1.event_floor("time")
FIXED = {"h_initial": STEP, "h_max": STEP}


def _two_events(delta: float, priorities: tuple[int, int], reverse: bool) -> Case:
    """x' = 1; a reads t and b reads x, both rising."""
    problem = SpecProblem(
        ["x"], [("rate", lambda x, p: 1.0 + 0.0 * x["x"], "x")], {"d_a": 0.0, "d_b": 0.0}
    )
    events = [
        Event(name, f"g_{name}", "rising", priority, (EventAction("assign", f"d_{name}", 1.0),))
        for name, priority in zip("ab", priorities, strict=True)
    ]
    outputs = (
        output("g_a", lambda x, p: p["t"] - AT),
        output("g_b", lambda x, p: x["x"] - (AT + delta)),
    )
    states = tuple(DiscreteState(name, "probe", None, 0.0) for name in ("d_a", "d_b"))
    events = events[::-1] if reverse else events
    return Case(
        problem, {"x": 0.0}, {"x": 1.0}, lambda x: [(1.0,)],
        events=tuple(events), outputs=outputs, states=states,
    )  # fmt: skip


@functools.cache
def _run(
    delta: float, own: bool, priorities: tuple[int, int] = (0, 0), reverse: bool = False
) -> Chosen:
    numbers = {} if own else FIXED
    return chosen(_two_events(delta, priorities, reverse), 1.5, 1e-6, **numbers)


def _names(made: Chosen) -> list[list[str]]:
    return [[name for name, _ in group.events] for group in made.result.groups]


@pytest.mark.parametrize("own", [False, True])
def test_one_group_at_one_instant(own: bool) -> None:
    """(a): one re-initialisation, and the order of the scenario's list does not matter."""
    made = _run(0.0, own)
    (group,) = made.result.groups
    assert group.events == (("a", (("d_a", 1.0),)), ("b", (("d_b", 1.0),)))
    assert abs(group.t - AT) <= TAU_LOC and not group.near_threshold
    assert [row.order for row in made.result.rows].count(0) == 2  # the start is the other
    assert _run(0.0, own, reverse=True).result.groups == made.result.groups


@pytest.mark.parametrize("own", [False, True])
def test_the_priority_goes_first(own: bool) -> None:
    """(b)."""
    assert _names(_run(0.0, own, (1, 0))) == [["b", "a"]]


@pytest.mark.parametrize("own", [False, True])
@pytest.mark.parametrize(
    ("delta", "groups", "near"),
    [
        (5e-15, [["a", "b"]], [False]),
        (5e-14, [["a", "b"]], [True]),
        (5e-13, [["a"], ["b"]], [True, False]),
        (1e-6, [["a"], ["b"]], [False, False]),
    ],
)
def test_two_events_a_little_apart(
    delta: float, groups: list[list[str]], near: list[bool], own: bool
) -> None:
    """(c) to (f)."""
    made = _run(delta, own)
    assert _names(made) == groups
    assert [group.near_threshold for group in made.result.groups] == near
    assert [row.order for row in made.result.rows].count(0) == 1 + len(groups)
    assert abs(made.result.groups[0].t - AT) <= TAU_LOC
    if len(groups) == 2:
        late = made.result.groups[1].t - (AT + delta)
        assert -TAU_LOC <= late <= TAU_LOC + BAND


def test_the_steps_are_those_of_the_text() -> None:
    before = [row.t for row in _run(0.0, False).result.rows if row.t < AT]
    assert before == [k * STEP for k in range(8)]
