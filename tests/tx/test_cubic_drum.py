"""F7's drum on `cubic.pr-v1` (`tests/f7/cubic_drum.py`) under `bdf.variable`: the first property
kernel in that integrator (`docs/design/TX-design.md` section 9, WO2b and WO2c). It is judged over
the usual size of each quantity (2.2, "The scale of a global error"), against its run at 1e-8."""

from __future__ import annotations

import functools
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parents[1] / "f7"))

import numpy as np
import pytest
from cubic_drum import DRUM  # type: ignore[import-not-found]
from flow_cases import cubic  # type: ignore[import-not-found]

from openflowsheet.dynamic import start
from openflowsheet.units_v2.binding import owner_of

POINT = "drum#contents"
ONE, TWO = "FLUID", "FLUID+FLUID.2"
#: s, in which the pressure changes by its nominal at both events: the tau_e of an instant's band.
SLOW = 8.0
#: s; none is an event's instant.
GRID = np.arange(0.5, 80.01, 0.5)
#: K, the scale of a temperature.
KELVIN = 300.0


@functools.cache
def _run(rtol: float) -> Any:
    return cubic(rtol)


def _temperature(made: Any, t: float) -> float:
    problem = made.case.problem
    inputs = problem.point_inputs(POINT, made.at(t))
    problem.model.open(POINT, inputs)
    return float(problem.model.evaluate(POINT, inputs).temperature)


def _error(made: Any, reference: Any) -> float:
    """E_S: over the nominal and the largest value so far of the reference, at the grid's times;
    of every column, and of the temperature of the contents over `KELVIN`, whose zero nobody
    chooses."""
    problem, rows = made.case.problem, reference.result.rows
    nominal = np.array([problem.scaling.column[v] for v in problem.variable_ids])
    largest = np.maximum.accumulate([np.abs(row.x) for row in rows])
    times = np.array([row.t for row in rows])
    worst = 0.0
    for t in GRID:
        size = nominal + largest[np.searchsorted(times, t, side="right") - 1]
        worst = max(worst, float((np.abs(made.at(t) - reference.at(t)) / size).max()))
    kelvin = max(abs(_temperature(made, t) - _temperature(reference, t)) for t in GRID[15::32])
    return max(worst, kelvin / KELVIN)


def test_the_blocks_are_the_instances() -> None:
    problem = _run(1e-4).case.problem
    norm = _run(1e-4).control.settings.norm
    found: dict[int, set[str]] = {}
    for name, block in zip(problem.variable_ids, norm.blocks, strict=True):
        found.setdefault(int(block), set()).add(owner_of(name))
    assert list(found.values()) == [{"I", "feed"}, {"V", "L", "drum"}]


@pytest.mark.parametrize("rtol", [1e-4, 1e-6])
def test_the_error_over_the_usual_sizes(rtol: float) -> None:
    assert _error(_run(rtol), _run(1e-8)) <= 100.0 * rtol


def test_a_duty_that_is_a_little_off_is_refused() -> None:
    """Control: 0.1 % of the duty is 2.5 times the band."""
    off = cubic(1e-6, duties=(-1.4014e4, 1.001e4))
    assert _error(off, _run(1e-8)) > 200.0 * 1e-6


@pytest.mark.parametrize("rtol", [1e-4, 1e-6, 1e-8])
def test_liquid_appears_and_leaves(rtol: float) -> None:
    made = _run(rtol)
    assert made.result.end is None and made.control.rejected == 0
    assert made.state.closure.max() <= 1e-10
    born, heated, gone = made.result.groups
    assert born.changes[0] == ("phase_set", POINT, ONE, TWO)
    assert heated.breakpoint and heated.t == 40.0
    assert gone.changes[0] == ("phase_set", POINT, TWO, ONE)
    assert abs(born.t - 11.0820883) <= 100.0 * rtol * SLOW  # instants of the run at 1e-10
    assert abs(gone.t - 62.2879883) <= 100.0 * rtol * SLOW
    assert dict(born.jump)[POINT] <= 0.01


def test_a_set_that_is_taken_back_has_its_own_slope(monkeypatch: pytest.MonkeyPatch) -> None:
    """FINDING TX-WO2-15. The liquid valve is open, so the new liquid is gone in the shortest step
    and the set before comes back, until the guard ends the run. The slope is then made in the set
    that came back (2.5), not kept from the other one. Five times and not four: the second firing is
    too long after the first to be one in a row with it (F7-FIX-C, B4)."""
    sets, slope_at = [], start.slope_at

    def seen(problem: Any, *given: Any) -> Any:
        sets.append("+".join(problem.model.signature(POINT)))
        return slope_at(problem, *given)

    monkeypatch.setattr(start, "slope_at", seen)
    made = cubic(1e-6, [(f"{DRUM}/liquid_opening/value", 1.0)])
    assert made.result.end.code == "event_chattering"
    taken_back = [g for g in made.result.groups if g.changes and g.changes[0][3] == ONE]
    assert len(taken_back) == 5
    assert sets == [ONE, *[TWO, ONE] * 5]
