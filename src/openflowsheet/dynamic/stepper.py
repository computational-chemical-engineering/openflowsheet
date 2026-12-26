"""The step loop of a run in time (ADR 0066 Amendment 1, A-10; design note F7-refresh 3.2, 3.6).

One loop for order 1 to 5. `bdf.variable` runs in it with `ErrorControl`, which chooses order and
length by the estimated error (`docs/design/TX-design.md` section 2); an attempt that fails the
error test leaves no row. F7 runs it with `bdf.fixed1`: order 1 at a fixed length, no error control.

A step is solved at one held signature. Its end is a breakpoint of an input, the horizon, an event,
or the normal length. `StepSearch` gives the step and the events that end it, `Regroup` what happens
at that instant; this module accepts steps, keeps the history (one row, order 1, after a restart),
the memory of the watch functions and the ledger, and ends the run.

**Every end is typed.** `RunResult.end` is `None` at the horizon, else one of
`event_location_failed`, `event_chattering`, `simultaneous_event_conflict`,
`discrete_state_not_adjacent`, `holdup_dormancy_unsupported`, `reinitialisation_failed`,
`time_step_refused`, `outlet_flow_reversal`
or `construct_unavailable`. What was accepted before it is kept.

A row per accepted state is handed out; a scenario's record interval is the trajectory's (F7-WO8).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any, Final

import numpy as np

from openflowsheet.dynamic.control import (
    ErrorControl,
    FixedControl,
    NoStepError,
    Proposal,
    StepControl,
)
from openflowsheet.dynamic.corrector import CorrectorSettings, Solved
from openflowsheet.dynamic.formula import (
    BDF_FIXED1,
    HistoryRow,
    Integrator,
    TrajectoryRow,
)
from openflowsheet.dynamic.ledger import Balance, Ledger
from openflowsheet.dynamic.reader import Key, Volume, WatchReader
from openflowsheet.dynamic.regroup import GroupRecord, Regroup
from openflowsheet.dynamic.row_corrector import RowCorrectorSettings, corrector_for
from openflowsheet.dynamic.run_state import RunEndError, RunState
from openflowsheet.dynamic.search import StepSearch
from openflowsheet.dynamic.slope import rates_at
from openflowsheet.dynamic.start import Restart, StartRow, StartSettings
from openflowsheet.registry.tokens import Coded

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.dynamic.found import Found, Unlocated
    from openflowsheet.dynamic.opening import Opening
    from openflowsheet.dynamic.spec import DynamicSpec
    from openflowsheet.dynamic.trials import Trial
    from openflowsheet.orchestrator.dynamic_policy import DynamicPolicy

__all__ = ["RunProblem", "RunResult", "StepSettings", "Underflow", "run"]

#: A step that would leave less than this part of itself before a stop goes to the stop.
_JOIN: Final = 1e-9


@dataclass(frozen=True)
class RunProblem:
    """A bound dynamic problem as the loop reads it. `problem` is a `CompiledProblem` with
    `set_values` and `parameters` (`TimedProblem`)."""

    problem: Any
    spec: DynamicSpec
    policy: DynamicPolicy
    volumes: tuple[Volume, ...] = ()
    balances: tuple[Balance, ...] = ()
    #: The (unit, port) that each outlet amount leaves by.
    outlets: Mapping[str, tuple[str, str]] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class StepSettings:
    """`h` is the normal length, s, of a run without a control of its own. A refused step is halved
    down to `smallest` of it."""

    h: float
    smallest: float = 2.0**-30
    corrector: CorrectorSettings | RowCorrectorSettings = CorrectorSettings()
    integrator: Integrator = BDF_FIXED1
    #: Only a run with error control has start steps.
    start: StartSettings = StartSettings()


@dataclass(frozen=True, slots=True)
class Underflow:
    """`amount_underflow`: the amount `column` fell below the smallest normal double."""

    t: float
    column: str


@dataclass
class RunResult:
    rows: list[TrajectoryRow]
    groups: list[GroupRecord]
    ledger: Ledger
    end: Coded | None = None
    underflows: list[Underflow] = field(default_factory=list)
    #: Functions that touched zero from above without an event, with the time (R2, "Touch").
    touched: list[tuple[float, Key]] = field(default_factory=list)
    #: Start steps, each with its place in `rows`.
    starts: list[StartRow] = field(default_factory=list)
    #: Events without an action whose instant is not known.
    unlocated: list[Unlocated] = field(default_factory=list)
    #: What the run could not decide: `event_in_band` for an event whose function ends in its band.
    notices: list[Coded] = field(default_factory=list)
    steps: int = 0
    solves: int = 0

    def ledger_document(self) -> dict[str, Any]:
        return self.ledger.document(self.rows[0], self.rows[-1])


def run(
    given: RunProblem,
    opening: Opening,
    settings: StepSettings,
    on_row: Callable[[TrajectoryRow], None] | None = None,
    control: StepControl | None = None,
) -> RunResult:
    """The run from `opening` (`opening.open_run`) to the horizon or its typed
    end. `on_row` sees each row when it is accepted. `control` chooses the steps; without one each
    has the length `settings.h` and the integrator's order."""
    control = control or FixedControl(settings.h, settings.integrator.order, settings.smallest)
    loop = _Loop(given, opening, settings, on_row or (lambda row: None), control)
    try:
        loop.regroup.at_start()
        while loop.state.t < given.spec.horizon.t_end:
            loop.advance()
    except RunEndError as error:
        loop.result.end = error.coded
    loop.result.notices += loop.state.in_band()
    return loop.result


class _Loop:
    def __init__(
        self,
        given: RunProblem,
        opening: Opening,
        settings: StepSettings,
        on_row: Callable[[TrajectoryRow], None],
        control: StepControl,
    ) -> None:
        problem, spec, start = given.problem, given.spec, opening.x
        self._control, self._on_row = control, on_row
        t0 = spec.horizon.t0
        noise = settings.corrector.event_noise
        reader = WatchReader(problem, spec, given.policy, given.volumes, noise, (start, t0))
        if isinstance(settings.corrector, RowCorrectorSettings):
            reader.follow(problem.scaling.column)
        rows = [pair.row for pair in spec.differential_map]
        ledger = Ledger(given.balances, problem.variable_ids, rows, settings.corrector.usual_sizes)
        pairs, read = spec.differential_map, reader.reads_algebraic
        corrector = corrector_for(problem, pairs, settings.corrector, read)
        self._columns = corrector.columns
        first = HistoryRow(0.0, 0, start, start[self._columns], ledger.zero())
        entries = opening.record.signature
        self.state = RunState(given, reader, first, entries)
        self.result = RunResult([], [], ledger)
        self._recorded(first)
        self.regroup = Regroup(self.state, given.policy, self._restarted, self.result.groups)
        self.search = StepSearch(
            self.state, corrector, settings.integrator, given.policy.locator, control
        )
        self._restart: Restart | None = None
        if isinstance(control, ErrorControl):
            self._restart = Restart(self.state, ledger, control, self.search.trials, settings.start)
            self._rated()

    def advance(self) -> None:
        """One attempt at a step, and what happens at its end when it is accepted."""
        found = self._attempted()
        self.result.solves += found.solves
        if found.trial is None:
            if found.reopen is not None:  # the opening at t was not the step's: a further group
                self.state.drop_slope()
                self.regroup.reopened(found.reopen)
            return
        self._accept(found.trial, found)
        if found.turned is not None:
            raise self.state.reversal(found.turned)
        at_break = self.state.at_break(found.trial.t)
        if found.hits or at_break:
            self.regroup.at(found.hits, at_break, found.near_threshold)

    def _attempted(self) -> Found:
        stop = self.state.s_stop
        left = stop - self.state.history[0].s
        try:
            ahead = self._ahead(left)
            h, end = ahead.h, None
            if left <= h * (1.0 + _JOIN):
                h, end = left, stop
            self.state.lay_slope(h)
            return self.search.step(h, end, ahead.order, ahead.smallest)
        except NoStepError as error:
            params = {"reason": error.reason, "time": f"{self.state.t:.9g}"}
            if error.row is not None:
                params["row"] = error.row
            raise RunEndError(Coded("time_step_refused", params)) from None

    def _ahead(self, left: float) -> Proposal:
        """The control's next attempt, `left` before the next stop."""
        if self._restart is None:
            return self._control.ahead(self.state.history[0].s, left)
        before = self._restart.solves
        try:
            return self._restart.ahead(left)
        finally:
            self.result.solves += self._restart.solves - before

    def _accept(self, trial: Trial, found: Found) -> None:
        state, solved = self.state, trial.solved
        self._check_direction(solved)
        self._started(trial)
        ledger = self.result.ledger
        q = ledger.booked(trial.formula, state.history, solved.x, solved.rates)
        ledger.passed(trial.formula.h, solved.x, solved.rates)
        row = HistoryRow(trial.s, trial.formula.order, solved.x, solved.own, q)
        self._control.accepted(trial, state.history)
        state.accept(row, solved.underflow)
        state.closure = np.maximum(state.closure, ledger.closures(state.opened, state.history[0]))
        self.result.steps += 1
        self.result.underflows += [Underflow(trial.t, name) for name in solved.underflow]
        self._recorded(row)
        self.regroup.recorded(found.recorded)
        self.result.unlocated += found.unlocated
        fired = {hit.key for hit in (*found.hits, *found.recorded)}
        state.stepped(trial.watches, fired | {event.key for event in found.unlocated})
        self.result.touched += state.touches(trial.t)
        state.anchor()

    def _started(self, trial: Trial) -> None:
        """The first step from a start step's state is accepted: the group before it gets the jump,
        and the start step its row, where it is shorter than the step."""
        state = self.state
        if self._restart is None or state.start is None:
            return
        self.regroup.jumped(self._restart.jumps())
        first, slope = state.history[:2]
        s = first.s + state.start.delta
        if trial.s > s:
            at, length = len(self.result.rows), first.s - slope.s
            row = StartRow(at, state.time(s), s, state.start.x, length)
            self.result.starts.append(row)

    def _check_direction(self, solved: Solved) -> None:
        """A flow kept at 0 against its law has a row that does not hold: such a step is not
        accepted and the run ends at the state before it. An outlet's comes here only with an event
        in the same step; else `StepSearch` has gone to the instant of its reversal."""
        back = solved.reversed
        if not back:
            return
        if back[0] in self.state.outlets:
            raise self.state.reversal(back[0])
        params = {"reason": "below_bound", "time": f"{self.state.t:.9g}"}
        raise RunEndError(Coded("time_step_refused", params))

    def _restarted(self, x: npt.NDArray[np.float64]) -> None:
        """A re-initialised state at the present instant: the history is that one row."""
        row = HistoryRow(0.0, 0, x, x[self._columns], self.state.history[0].q)
        self.state.restart(row)
        if self._restart is not None:
            self._rated()
        self._recorded(row)

    def _rated(self) -> None:
        """The balance rows' rates at a restart, kept from the set in which it was solved."""
        state = self.state
        rates = rates_at(state.problem, state.spec.differential_map, state.x)
        state.origin = replace(state.origin, rates=rates)

    def _recorded(self, row: HistoryRow) -> None:
        """The newest row of the state, in the trajectory."""
        found = TrajectoryRow.of(self.state.t, row)
        self.result.rows.append(found)
        self._on_row(found)
