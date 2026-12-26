"""The first step of `bdf.variable` after a restart: the slope there, and the start step where the
set that is open is not the one in which the state was solved (`docs/design/TX-design.md` 2.5).

A phase that appears gets no held solve, a set opens just past its event, the kernel names another
one, a component enters: columns of the phase that is new or gone then jump at the instant, and the
error test of the first step would read the jump at every length. So a short step of order 1 is
solved in the open set. The algebraic columns of the restart state are its solution, taken back to
the instant along the slope there; the differential ones stay. The start step is no accepted step:
nothing is booked, no event is looked for in it, and it is in no history.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any

import numpy as np

from openflowsheet.dynamic.control import NoStepError, Proposal
from openflowsheet.dynamic.slope import Slope, rates_at, slope_at

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.dynamic.control import ErrorControl
    from openflowsheet.dynamic.formula import HistoryRow
    from openflowsheet.dynamic.ledger import Ledger
    from openflowsheet.dynamic.run_state import RunState
    from openflowsheet.dynamic.trials import Trial, Trials

__all__ = ["Origin", "Restart", "Start", "StartRow", "StartSettings", "entered"]


@dataclass(frozen=True, slots=True)
class StartSettings:
    """The start step's length delta begins at `part` of the first step and grows by `factor` when
    it is refused; the first step is at least `least` delta. A state that jumps by more than
    `jump + jump_root sqrt(n)` weights, n the columns of the block, is not explained by delta."""

    part: float = 1e-3
    factor: float = 2.0
    least: float = 2.0
    jump: float = 10.0
    jump_root: float = 2.0

    def jump_limit(self, columns: int) -> float:
        return float(self.jump + self.jump_root * np.sqrt(columns))


@dataclass(frozen=True, slots=True)
class Origin:
    """The state at a restart as it was solved: its row, the phase sets and routings it was solved
    in, and the balance rows' rates there (`None` where they do not evaluate, or nobody asks)."""

    row: HistoryRow
    sets: Mapping[tuple[str, str], Any]
    rates: npt.NDArray[np.float64] | None = None


@dataclass(frozen=True, slots=True)
class Start:
    """The start step behind the present restart state: its length and solution; the slope at the
    origin and `RunState.beyond` as they were before it, for another one from the same origin."""

    delta: float
    x: npt.NDArray[np.float64]
    slope: Slope
    beyond: npt.NDArray[np.float64] | None


@dataclass(frozen=True, slots=True)
class StartRow:
    """A start step as a trajectory shows it: the whole solution `x` at `s` after the restart, and
    the length of the slope row made with its rates. It comes directly before `rows[before]`, the
    first accepted step, which is longer."""

    before: int
    t: float
    s: float
    x: npt.NDArray[np.float64]
    slope_length: float


def entered(
    state: RunState, rates: npt.NDArray[np.float64], h: float
) -> tuple[npt.NDArray[np.float64], set[str]]:
    """The state with what enters within `h` in the amounts that are 0, and those columns."""
    x, names = state.x.copy(), set()
    at = state.problem.variable_ids.index
    for pair, rate in zip(state.spec.differential_map, rates, strict=True):
        column = at(pair.column)
        if pair.holdup_kind == "amount" and x[column] == 0.0 and rate > 0.0:
            x[column] = h * rate
            names.add(pair.column)
    return x, names


class Restart:
    """What `control` is told at a restart, and the start step where one is needed. `trials` gives
    the trials of an order from the present history."""

    def __init__(
        self,
        state: RunState,
        ledger: Ledger,
        control: ErrorControl,
        trials: Callable[[int], Trials],
        settings: StartSettings,
    ) -> None:
        self._state, self._ledger, self._control = state, ledger, control
        self._trials, self._settings = trials, settings
        self.solves = 0

    def ahead(self, left: float) -> Proposal:
        """The next attempt, `left` before the next stop. While no step from a start step's state
        is accepted, one shorter than twice delta gets a shorter start step first."""
        state, control = self._state, self._control
        if state.slope is None and len(state.history) == 1:
            self._begun(left)
        found = control.ahead(state.history[0].s, left)
        if state.start is None:
            return found
        least = self._settings.least
        if found.h < least * state.start.delta and not self._made(found.h, found.h / least):
            raise NoStepError("step_too_short")
        return replace(found, smallest=least * state.start.delta)

    def _begun(self, left: float) -> None:
        state, control, settings = self._state, self._control, self._settings
        state.write_inputs(state.t)
        moved = state.sets() != state.origin.sets
        rates = None if moved else rates_at(state.problem, state.spec.differential_map, state.x)
        if rates is None:
            rates = state.origin.rates
        if rates is None:
            raise NoStepError("domain")
        state.slope = self._slope(state.x, rates)
        h = control.restarted(state.history[0], state.slope, left)
        longest = min(0.25 * left, control.settings.h_max / settings.least)
        if moved and self._made(h, longest):
            assert state.start is not None
            least = settings.least * state.start.delta
            control.restarted(state.history[0], state.slope, left, least)

    def _slope(self, x: npt.NDArray[np.float64], rates: npt.NDArray[np.float64]) -> Slope:
        state = self._state
        return slope_at(state.problem, state.spec.differential_map, self._ledger, x, rates)

    def _made(self, h: float, longest: float) -> bool:
        """The start step of a first step of about `h`, at most `longest` itself; whether one is
        solved. Without one the state is the origin's again."""
        state, origin, earlier = self._state, self._state.origin, self._state.start
        assert state.slope is not None
        slope, beyond = state.slope, state.beyond
        if earlier is not None:
            slope, beyond = earlier.slope, earlier.beyond
        solved = self._solved(self._settings.part * h, longest, slope, beyond)
        state.history, state.slope, state.beyond = [origin.row], slope, beyond
        if solved is None:
            state.start = None
            return False
        delta, x = solved.formula.h, solved.solved.x
        there = self._slope(x, solved.solved.rates)
        back = x - delta * there.x
        pairs = state.spec.differential_map
        held = [state.problem.variable_ids.index(pair.column) for pair in pairs]
        back[held] = origin.row.x[held]
        state.history = [replace(origin.row, x=back)]
        state.slope, state.beyond = there, None
        state.start = Start(delta, x, slope, beyond)
        return True

    def _solved(
        self, delta: float, longest: float, slope: Slope, beyond: npt.NDArray[np.float64] | None
    ) -> Trial | None:
        """The step of order 1 from the origin of the first length, from `delta` on, that is
        solved."""
        state, factor = self._state, self._settings.factor
        state.slope = slope
        while delta <= longest:
            state.history = [state.origin.row]
            state.beyond = beyond
            if state.fired.get(("phase_set", "entering")) and state.origin.rates is not None:
                state.beyond, _ = entered(state, state.origin.rates, delta)
            state.lay_slope(delta)
            trials = self._trials(1)
            found = trials.tried(delta)
            self.solves += trials.solves
            if found is not None:
                return found
            delta = longest if delta < longest < factor * delta else factor * delta
        return None

    def jumps(self) -> tuple[tuple[str, float], ...]:
        """(point, weights): how far the restart state is from the origin, in the columns that each
        point whose set changed is specified by."""
        state, origin = self._state, self._state.origin
        weights = self._control.settings.norm.weights(origin.row.x)
        apart = np.abs(state.x - origin.row.x) / weights
        at, points = state.problem.variable_ids.index, state.problem.compiled.points
        return tuple(
            (point, float(max(apart[at(v)] for v in points[point].spec_inputs)))
            for (coordinate, point), held in origin.sets.items()
            if coordinate == "phase_set" and state.held[coordinate, point] != held
        )
