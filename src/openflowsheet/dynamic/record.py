"""What a run in time records of its states (design note F7-refresh 3.6, "Output rows"; TX-design
section 7).

`every_step`: every accepted state. `interval_s`: the states at t0 + n interval, and always the
start, each state after a group (order 0), that of each checkpoint and the last one. No step is cut
for the record. Between two accepted states the differential columns come from the polynomial
through the new one and the k rows before it, k the order of the step; the algebraic columns come
from the held solve there, at the step's signature. Where that has no answer in the same signature
they are interpolated too, and `Recorder.interpolated` has the time.

An integrator that starts on a slope stores its length in the row at s = 0. It is known when the
first step from there is accepted, so that row is held back until then. A start step's row comes
directly before that step, where `every_step` is recorded and the step is longer; the slope was then
made there, and the row at s = 0 has the length 0.0.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace
from math import floor
from typing import TYPE_CHECKING, Any, Final

import numpy as np

from openflowsheet.compile.spec import DomainError
from openflowsheet.dynamic.operators import held_operator, held_start
from openflowsheet.dynamic.reopening import as_declared, open_rows, rendered
from openflowsheet.dynamic.run_rows import trajectory_row
from openflowsheet.dynamic.trajectory import TrajectoryRow
from openflowsheet.dynamic.zero_passing import settled
from openflowsheet.numerics.solve_record import Trace
from openflowsheet.phase.contract import solve
from openflowsheet.phase.types import FlashError

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.dynamic.run_state import RunState
    from openflowsheet.orchestrator.dynamic_policy import DynamicPolicy

__all__ = ["SLOPED", "Recorder", "interpolated"]

#: `TrajectoryWriter`'s and `Recorder`'s `optional` for `bdf.variable`.
SLOPED: Final = ("s", "slope_length")


def interpolated(
    times: Sequence[float], rows: Sequence[npt.NDArray[np.float64]], at: float
) -> npt.NDArray[np.float64]:
    """The polynomial through `rows` at `times`, evaluated at `at` (Lagrange)."""
    found = np.zeros_like(rows[0])
    for j, (own, row) in enumerate(zip(times, rows, strict=True)):
        others = [time for k, time in enumerate(times) if k != j]
        found += np.prod([(at - other) / (own - other) for other in others]) * row
    return found


class Recorder:
    """The `on_row` of `stepper.run` that gives the scenario's record to `append`. `optional`
    names the fields that the rows have besides, as `TrajectoryWriter`'s."""

    def __init__(
        self,
        append: Callable[[TrajectoryRow], None],
        policy: DynamicPolicy,
        optional: Sequence[str] = (),
    ) -> None:
        self._append, self._policy = append, policy
        self._timed, self._sloped = "s" in optional, "slope_length" in optional
        #: The row at s = 0 whose slope's length is not known yet.
        self._restart: TrajectoryRow | None = None
        #: The recorded times whose algebraic columns are interpolated.
        self.interpolated: list[float] = []
        self._unrecorded: TrajectoryRow | None = None

    def __call__(self, state: RunState) -> None:
        row, interval = trajectory_row(state, self._timed), state.spec.horizon.interval
        self._unrecorded = None
        if row.order == 0 and self._sloped:
            self._released()
            self._restart = row
            return
        self._stepped(state, interval is None)
        if interval is None or row.order == 0:
            self._append(row)
            return
        t0 = state.spec.horizon.t0
        times = [state.time(past.s) for past in state.history[: row.order + 1]]
        for n in range(_last(t0, interval, times[1]) + 1, _last(t0, interval, row.t) + 1):
            at = t0 + n * interval
            if at < row.t:
                self._append(self._between(state, times, at))
        self._unrecorded = row
        if t0 + _last(t0, interval, row.t) * interval == row.t:
            self.flush()

    def flush(self) -> None:
        """Records the last state where the record does not have it: at the end of the run and
        before a checkpoint, whose chunk then ends at its state."""
        self._released()
        if self._unrecorded is not None:
            self._append(self._unrecorded)
            self._unrecorded = None

    def _released(self, slope_length: float = 0.0) -> None:
        if self._restart is not None:
            self._append(replace(self._restart, slope_length=slope_length))
            self._restart = None

    def _stepped(self, state: RunState, every: bool) -> None:
        """Before the row of an accepted step, when it is the first one: the row at s = 0."""
        if self._restart is None:
            return
        began = state.began
        if began is None:
            first, *slope = state.history[1:3]
            self._released(first.s - slope[0].s if slope else 0.0)
            return
        self._released()
        if every and state.history[0].s > began.s:
            self._append(TrajectoryRow(began.t, 0, began.x, began.s, began.slope_length))

    def _between(self, state: RunState, times: Sequence[float], at: float) -> TrajectoryRow:
        rows = [row.x for row in state.history[: len(times)]]
        names, bounds = state.problem.variable_ids, state.problem.lower_bounds
        columns = [names.index(pair.column) for pair in state.spec.differential_map]
        x = interpolated(times, rows, at)
        if any(x[k] < bounds.get(names[k], -np.inf) for k in columns):  # above order 1 only
            x = interpolated(times[:2], rows[:2], at)
        found = self._solved(state, x, at, {names[k]: float(x[k]) for k in columns})
        if found is None:
            self.interpolated.append(at)
        s = at - state.t_r if self._timed else None
        return TrajectoryRow(at, len(times) - 1, x if found is None else found, s)

    def _solved(
        self, state: RunState, x: npt.NDArray[np.float64], at: float, held: dict[str, float]
    ) -> npt.NDArray[np.float64] | None:
        """The state at `held`; the run's openings, rows and inputs are as before after it."""
        problem: Any = state.problem
        points = [subject for coordinate, subject in state.held if coordinate == "phase_set"]
        saved = problem.model.openings(points) if points else None
        state.write_inputs(at)
        as_declared(problem)
        operator = held_operator(problem, state.spec.differential_map, held)
        start = held_start(problem, x, held)
        try:
            result = solve(operator, start, self._policy.solve, trace=Trace(), opening=state.held)
            if result.converged:  # with the inputs and the forms of `at`
                result = replace(result, x=settled(problem, result.x))
        except (DomainError, FlashError):
            return None
        finally:
            if saved is not None:
                problem.model.restore_openings(saved)
            open_rows(problem, state.held)
            state.write_inputs(state.t)
        same = {(c, s): v for c, s, v in result.signature} == {
            key: rendered(key[0], value) for key, value in state.held.items()
        }
        return result.x if result.converged and same else None


def _last(t0: float, interval: float, t: float) -> int:
    """The largest n with t0 + n interval <= t, as those numbers round."""
    n = floor((t - t0) / interval) + 1
    while t0 + n * interval > t:
        n -= 1
    return n
