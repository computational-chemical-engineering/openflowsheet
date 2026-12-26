"""F7's drum on `cubic.pr-v1` (`tests/f7/cubic_drum.py`) under `bdf.variable`: the first property
kernel in that integrator, the early warning of `docs/design/TX-design.md` section 9 (WO2b).

**It does not pass yet.** A phase that appears needs no held solve (R-1265), so the run restarts
from the state of the set before. There the enthalpy of the outlet of the new phase is that of no
phase; in the new set it is 279 kJ/kg less. The first step's error test reads that jump, at every
length, until the step is too short (FINDING TX-WO2b-2). `_consistent` is a proposal, in this file
only, with which the rest of the integrator is judged: the algebraic columns of that state are taken
from a step 1e-3 of the first one long, in the new set."""

from __future__ import annotations

import dataclasses
import functools
from collections.abc import Sequence
from typing import Any

import numpy as np
import pytest
from cases import Chosen, finished  # type: ignore[import-not-found]
from cubic_drum import (  # type: ignore[import-not-found]
    DRUM,
    P_OUT,
    documents,
    duty,
    filled,
    molar_volume,
    opened,
    outlet_pressures,
)

from openflowsheet.dynamic import stepper
from openflowsheet.dynamic.control import ControlSettings, ErrorControl
from openflowsheet.dynamic.row_corrector import RowCorrectorSettings
from openflowsheet.dynamic.search import StepSearch
from openflowsheet.dynamic.weights import WeightedNorm, blocks_of
from openflowsheet.units_v2.binding import owner_of

POINT = "drum#contents"
ONE, TWO = "FLUID", "FLUID+FLUID.2"
#: s, in which the pressure changes by its nominal at both events: the tau_e of an instant's band.
SLOW = 8.0
#: s; none is an event's instant.
GRID = np.arange(0.5, 80.01, 0.5)


def _consistent(step: Any) -> Any:
    """`StepSearch.step` with the proposal, once per phase that appears."""

    def made(self: StepSearch, h: float, end: float | None, order: int, smallest: float) -> Any:
        state = self._state
        if state.newborn and state.slope is not None and self not in done:
            done.add(self)
            short = self._trials(1).tried(1e-3 * h)
            assert short is not None
            x = short.solved.x.copy()
            x[self._corrector.columns] = state.x[self._corrector.columns]
            state.history = [dataclasses.replace(state.history[0], x=x)]
            state.lay_slope(h)
        return step(self, h, end, order, smallest)

    done: set[StepSearch] = set()  # one phase appears in a run here
    return made


def _run(rtol: float, changes: Sequence[tuple[str, Any]] = ()) -> Chosen:
    """80 s of the prototype: cooled to 40 s, then heated."""
    volume = (f"{DRUM}/volume/value", 100.0 * molar_volume())
    revision = outlet_pressures(documents([volume, *changes]), P_OUT)
    given, opening = opened(filled(revision, [duty([40.0], [-1.4e4, 1.0e4])], 80.0))
    problem = given.problem
    leaves = {c["id"]: c["from"]["instance"] for c in revision["connections"]}
    atol = rtol * np.array([problem.scaling.column[v] for v in problem.variable_ids])
    norm = WeightedNorm(rtol, atol, blocks_of(problem.variable_ids, owner_of, leaves))
    control = ErrorControl(ControlSettings(norm))
    loop = finished(given, opening, RowCorrectorSettings(norm), control)
    return Chosen(given, loop.result, control, loop.state)


@functools.cache
def _proposed(rtol: float) -> Chosen:
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(StepSearch, "step", _consistent(StepSearch.step))
        return _run(rtol)


def _errors(made: Chosen, reference: Chosen) -> tuple[float, float]:
    """E against `reference` over the policy's nominals, and over scales as the registration has
    them, of the size of the values: the larger of the nominal and the largest |x| of the run. The
    nominal pressure is 1 bar and the drum is at 26 bar."""
    problem = made.case.problem
    nominal = np.array([problem.scaling.column[v] for v in problem.variable_ids])
    sizes = np.maximum(nominal, np.max([np.abs(row.x) for row in reference.result.rows], axis=0))
    apart = np.max([np.abs(made.at(t) - reference.at(t)) for t in GRID], axis=0)
    return float((apart / nominal).max()), float((apart / sizes).max())


def test_the_blocks_are_the_instances() -> None:
    problem = _proposed(1e-4).case.problem
    norm = _proposed(1e-4).control.settings.norm
    found: dict[int, set[str]] = {}
    for name, block in zip(problem.variable_ids, norm.blocks, strict=True):
        found.setdefault(int(block), set()).add(owner_of(name))
    assert list(found.values()) == [{"I", "feed"}, {"V", "L", "drum"}]


@pytest.mark.xfail(strict=True, reason="FINDING TX-WO2b-2: the restart where a phase appears")
def test_the_drum_as_built() -> None:
    made = _run(1e-6)
    assert made.result.end is None
    assert _errors(made, _proposed(1e-8))[0] <= 100.0 * 1e-6


@pytest.mark.parametrize(
    "rtol",
    [1e-4, pytest.param(1e-6, marks=pytest.mark.xfail(strict=True, reason="TX-WO2b-1: 191"))],
)
def test_the_error_over_the_nominals_with_the_proposal(rtol: float) -> None:
    assert _errors(_proposed(rtol), _proposed(1e-8))[0] <= 100.0 * rtol


@pytest.mark.parametrize("rtol", [1e-4, 1e-6])
def test_the_error_over_the_sizes_with_the_proposal(rtol: float) -> None:
    assert _errors(_proposed(rtol), _proposed(1e-8))[1] <= 100.0 * rtol


@pytest.mark.parametrize("rtol", [1e-4, 1e-6, 1e-8])
def test_liquid_appears_and_leaves_with_the_proposal(rtol: float) -> None:
    made = _proposed(rtol)
    assert made.result.end is None and made.control.rejected == 0
    assert made.state.closure.max() <= 1e-10
    born, heated, gone = made.result.groups
    assert born.changes[0] == ("phase_set", POINT, ONE, TWO)
    assert heated.breakpoint and heated.t == 40.0
    assert gone.changes[0] == ("phase_set", POINT, TWO, ONE)
    assert abs(born.t - 11.0820883) <= 100.0 * rtol * SLOW  # instants of the run at 1e-10
    assert abs(gone.t - 62.2879883) <= 100.0 * rtol * SLOW


def test_a_set_that_is_taken_back_has_its_own_slope(monkeypatch: pytest.MonkeyPatch) -> None:
    """FINDING TX-WO2-15. The liquid valve is open, so the new liquid is gone in the shortest step
    and the set before comes back, four times, until the guard ends the run. The slope is then
    made in the set that came back (2.5), not kept from the other one."""
    sets, slope_at = [], stepper.slope_at

    def seen(problem: Any, *given: Any) -> Any:
        sets.append("+".join(problem.model.signature(POINT)))
        return slope_at(problem, *given)

    monkeypatch.setattr(stepper, "slope_at", seen)
    made = _run(1e-6, [(f"{DRUM}/liquid_opening/value", 1.0)])
    assert made.result.end.code == "event_chattering"
    taken_back = [g for g in made.result.groups if g.changes and g.changes[0][3] == ONE]
    assert len(taken_back) == 4
    assert sets == [ONE, *[TWO, ONE] * 4]
