"""The band of an event that reads algebraic columns (`docs/design/TX-design.md` 2.6, "Band";
R2 of `docs/derivations/F7-rulings.md`): ten times its scale times what the state is known to."""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from typing import Any

import casadi as ca
import numpy as np
import pytest
from cases import opened  # type: ignore[import-not-found]
from event_cases import (  # type: ignore[import-not-found]
    Crossing,
    drum,
    robertson_recorded,
    with_events,
)
from flow_cases import cubic  # type: ignore[import-not-found]
from registered import CASES  # type: ignore[import-not-found]

from openflowsheet.compile.spec import ProblemSpec
from openflowsheet.dynamic.corrector import CorrectorSettings
from openflowsheet.dynamic.functional import FunctionalOutput, FunctionalProblem
from openflowsheet.dynamic.reader import WatchReader
from openflowsheet.orchestrator.dynamic_policy import F7_DYNAMIC_V1

#: Without the floors of the kinds the band is that of the state alone.
BARE = dataclasses.replace(F7_DYNAMIC_V1, event_floors=dict.fromkeys(F7_DYNAMIC_V1.event_floors, 0))


def _bands(case: Any, noise: float, policy: Any = BARE) -> dict[str, float]:
    problem, start = case.problem, opened(case.problem, case.start).x
    reader = WatchReader(problem, case.posed(1.0).spec, policy, (), noise, (start, 0.0))
    return {key[1]: w.band for key, w in reader.read(start, 0.0, {}).items() if w.band is not None}


@pytest.mark.parametrize(
    ("rtol", "noise"), [(1e-10, 1e-11), (1e-6, 1e-11), (4e-5, 1e-11), (1e-4, 6e-11), (1e-3, 6e-9)]
)
def test_the_band_of_the_drums_events(rtol: float, noise: float) -> None:
    case = drum()
    found = _bands(case, case.settings(rtol).event_noise)
    assert found == pytest.approx(dict.fromkeys(("vapour_appears", "vapour_vanishes"), 10 * noise))


def test_with_a_jacobian_per_iteration_it_is_the_corrector_s_own() -> None:
    assert set(_bands(drum(), CorrectorSettings().event_noise).values()) == {1e-12}


def test_a_function_of_a_differential_column_has_its_floor_only() -> None:
    case = robertson_recorded()
    noise = case.settings(1e-3).event_noise
    assert _bands(case, noise) == {"C_rises": 0.0}
    floor = F7_DYNAMIC_V1.event_floor("amount")
    assert _bands(case, noise, F7_DYNAMIC_V1) == {"C_rises": 10.0 * floor}


# -- what a function reads, and whether it is linear, from the structure (2.6, "How") --------------

#: Two pressures, a level and a holdup; a parameter; the time is the functional problem's own.
COLUMNS = ("P1", "P2", "level", "n")
#: Functions that are linear in the algebraic columns, with their derivatives by them.
LINEAR: dict[str, tuple[Callable[[Any, Any], Any], dict[int, float]]] = {
    "P - a": (lambda x, p: x["P1"] - 2.45e6, {0: 1.0}),
    "a multiple": (lambda x, p: 1e6 * (x["P1"] - 2.45e6) / 1e5, {0: 10.0}),
    "P1 - P2": (lambda x, p: x["P1"] - x["P2"], {0: 1.0, 1: -1.0}),
    "level - a": (lambda x, p: x["level"] - 1e-6, {2: 1.0}),
    "a sum": (lambda x, p: 2.0 * x["P1"] + 3.0 * x["P2"] - x["level"], {0: 2.0, 1: 3.0, 2: -1.0}),
    "P - f(n)": (lambda x, p: x["P1"] - x["n"] ** 2, {0: 1.0}),
    "a set-point": (lambda x, p: x["P1"] - p["k"], {0: 1.0}),
    "one that moves": (lambda x, p: x["P1"] - 5.0 * p["t"], {0: 1.0}),
}
#: Those that are not, with the columns they read.
OTHER: dict[str, tuple[Callable[[Any, Any], Any], set[int]]] = {
    "a holdup as coefficient": (lambda x, p: x["n"] * x["level"] - 1.0, {2}),
    "a parameter as coefficient": (lambda x, p: p["k"] * x["P1"] - 1.0, {0}),
    "the time as coefficient": (lambda x, p: p["t"] * x["P1"] - 1.0, {0}),
    "abs(P1 - P2)": (lambda x, p: ca.fabs(x["P1"] - x["P2"]) - 3.0, {0, 1}),
    "the larger": (lambda x, p: ca.fmax(x["P1"], x["P2"]) - 3.0, {0, 1}),
    "a choice by the holdup": (lambda x, p: ca.if_else(x["n"] > 0.5, x["P1"], 2.0 * x["P1"]), {0}),
    "logarithm": (lambda x, p: ca.log10(x["level"] + 1e-12) + 4.0, {2}),
    "root": (lambda x, p: ca.sqrt(x["level"]) - 0.01, {2}),
    "quotient": (lambda x, p: x["level"] / (x["level"] + 1e-6) - 0.5, {2}),
    "cube": (lambda x, p: ((x["P1"] - 2.45e6) / 1e5) ** 3, {0}),
}


def _slopes(build: Callable[[Any, Any], Any]) -> dict[int, float | None]:
    """The derivatives by the three algebraic columns at two empty vessels."""
    spec = ProblemSpec("functions", COLUMNS, (), ("k",), {"k": 1.0})
    output = FunctionalOutput("g", "event", "dimensionless", lambda x, o, p, a: build(x, p))
    empty = np.array([1e5, 1e5, 0.0, 0.0])
    found = FunctionalProblem(spec, (output,)).slopes(empty, 0.0, {"k": 1.0})["g"]
    return {column: c for column, c in found.items() if column != 3}


@pytest.mark.parametrize("name", LINEAR)
def test_a_linear_function_has_constant_slopes(name: str) -> None:
    build, slopes = LINEAR[name]
    assert _slopes(build) == slopes


@pytest.mark.parametrize("name", OTHER)
def test_any_other_function_has_a_slope_that_moves(name: str) -> None:
    """The second derivatives of `abs(P1 - P2)` and of the larger one are 0 at the opening."""
    build, columns = OTHER[name]
    found = _slopes(build)
    assert set(found) == columns
    assert None in found.values()


def test_a_constant_that_is_not_finite_is_no_slope() -> None:
    make, _ = CASES["TX-3"]
    steep = Crossing("steep", lambda x, p: ca.inf * x["y"] - 1.0, "falling")
    case = with_events(make(), [Crossing("half", lambda x, p: x["y"] - 0.45, "falling"), steep])
    problem, start = case.problem, opened(case.problem, case.start).x
    reader = WatchReader(problem, case.posed(1.0).spec, BARE, (), 1e-11, (start, 0.0))
    assert reader.linear == {"half"}


def _level(build: Callable[[Any], Any]) -> Callable[[Any], Any]:
    return lambda x: build(x["drum~x[level]"])


def test_a_slope_that_is_not_finite_at_the_opening_concerns_nobody() -> None:
    """sqrt(level) - 0.01 on a drum without liquid."""
    declared = [
        ("root", _level(lambda v: ca.sqrt(v) - 0.01), "dimensionless", "rising", None),
        ("level", _level(lambda v: v - 1e-4), "dimensionless", "rising", None),
    ]
    made = cubic(1e-4, declared=declared, t_end=13.0)
    assert made.result.end is None
    assert made.state.reader.linear == {"level_event"}
    fired = {event[0]: g.t for g in made.result.groups for event in g.events}
    assert abs(fired["root_event"] - fired["level_event"]) < 1e-7


# -- the band of a linear event follows the size of what it reads (2.6, "Band", R5) ----------------

BAR = 1e5


def _declared(case: Any, **built: Callable[[Any, Any], Any]) -> tuple[Any, Any]:
    """TX-3 with events on its algebraic columns x and y, and its opening."""
    case = with_events(case, [Crossing(name, build, "falling") for name, build in built.items()])
    return case, opened(case.problem, case.start).x


def test_the_band_of_a_linear_event_is_read_at_the_state() -> None:
    """The others keep the nominal of their kind, 1 for a pure number."""
    make, _ = CASES["TX-3"]
    case, start = _declared(
        make(),
        line=lambda x, p: 5.0 * x["x"] - 2.0 * x["y"],
        square=lambda x, p: 5.0 * x["x"] ** 2 - 1.0,
        small=lambda x, p: 1e-3 * x["y"],
    )
    problem, noise = case.problem, 1e-11
    sizes = problem.scaling.column
    reader = WatchReader(problem, case.posed(1.0).spec, BARE, (), noise, (start, 0.0))
    reader.follow(sizes)
    for factor in (1.0, 1e3):
        x = factor * start
        found = {k[1]: w.band for k, w in reader.read(x, 0.0, {}).items() if k[0] == "event"}
        size = 5.0 * (x[1] + sizes["x"]) + 2.0 * (x[2] + sizes["y"])
        assert found["line"] == pytest.approx(10.0 * noise * size, rel=1e-14)
        assert found["square"] == found["small"] == pytest.approx(10.0 * noise, rel=1e-14)


def _pressure(build: Callable[[Any], Any]) -> Callable[[Any], Any]:
    return lambda x: build(x["drum~x[p]"])


@pytest.mark.parametrize("rtol", [1e-4, 1e-6])
def test_each_crossing_of_the_drum_s_rows_is_one_event(rtol: float) -> None:
    """The liquid appears at 11.08 s; log10(level + 1e-12) + 4 has a slope that runs over ten
    decades, and keeps the band of its kind."""
    declared = [
        ("P", _pressure(lambda p: p - 24.5 * BAR), "pressure", "falling", None),
        ("many", _pressure(lambda p: 1e6 * (p - 24.5 * BAR)), "pressure", "falling", None),
        ("cube", _pressure(lambda p: ((p / BAR) - 24.5) ** 3), "dimensionless", "falling", None),
        ("low", _level(lambda v: v - 1e-4), "dimensionless", "rising", None),
        ("log", _level(lambda v: ca.log10(v + 1e-12) + 4.0), "dimensionless", "rising", None),
        ("tiny", _pressure(lambda p: 1e-12 * (p / BAR - 24.5)), "dimensionless", "falling", None),
    ]
    made = cubic(rtol, declared=declared, t_end=13.0)
    assert made.state.reader.linear == {"P_event", "many_event", "low_event", "tiny_event"}
    at: dict[str, list[float]] = {}
    for g in made.result.groups:
        for event in g.events:
            at.setdefault(event[0], []).append(g.t)
    assert set(at) == {f"{name}_event" for name in ("P", "many", "cube", "low", "log")}
    assert all(len(times) == 1 for times in at.values())
    same = {"P": ("many", "cube"), "low": ("log",)}
    for name, others in same.items():
        for other in others:
            assert abs(at[f"{other}_event"][0] - at[f"{name}_event"][0]) <= 1e-7
    names = made.case.problem.variable_ids
    p, level = (names.index(f"drum~x[{of}]") for of in ("p", "level"))
    for name, column, passed in (("P", p, 24.5 * BAR), ("low", level, 1e-4)):
        (t,) = at[f"{name}_event"]
        sides = [(row.x[column] > passed) != (name == "low") for row in made.result.rows]
        after = sides.index(False)
        assert not any(sides[after:])
        assert made.result.rows[after - 1].t <= t <= made.result.rows[after].t
    # the last one is below what its kind can show, and that is said
    assert [notice.params["event"] for notice in made.state.in_band()] == ["tiny_event"]
    # a watch of another kind whose subject has an event's name says nothing about that event
    (tiny,) = (kept for key, kept in made.state.memory.items() if key[1] == "tiny_event")
    made.state.memory["phase_set", "P_event", "vapor"] = tiny
    assert [notice.params["event"] for notice in made.state.in_band()] == ["tiny_event"]
