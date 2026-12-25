"""The step loop of a run in time (ADR 0066 Amendment 1, A-10; design note F7-refresh 3.2, 3.6).

One loop for order 1 to 5. F7 runs it with `bdf.fixed1`: order 1 at a fixed length, no error
control. It is a harness and no public route reaches it.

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
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Final

from openflowsheet.dynamic.corrector import Corrector, CorrectorSettings, Solved
from openflowsheet.dynamic.formula import BDF_FIXED1, HistoryRow, Integrator
from openflowsheet.dynamic.inputs import breakpoints
from openflowsheet.dynamic.ledger import Balance, Ledger
from openflowsheet.dynamic.reader import Key, Volume, WatchReader
from openflowsheet.dynamic.regroup import GroupRecord, Regroup
from openflowsheet.dynamic.run_state import RunEndError, RunState
from openflowsheet.dynamic.search import StepSearch
from openflowsheet.registry.tokens import Coded

if TYPE_CHECKING:
    import numpy as np
    import numpy.typing as npt

    from openflowsheet.dynamic.opening import Opening
    from openflowsheet.dynamic.search import Found
    from openflowsheet.dynamic.spec import DynamicSpec
    from openflowsheet.dynamic.trials import Trial
    from openflowsheet.orchestrator.dynamic_policy import DynamicPolicy

__all__ = ["RunProblem", "RunResult", "StepSettings", "Underflow", "run"]

#: A step that would leave less than this part of itself before a stop goes to the stop.
_JOIN: Final = 1e-9
#: A flow held on its bound against its row by more than this, scaled, has turned round. At the
#: event that closes a valve it is what tau_loc leaves.
_REVERSED: Final = 1e-6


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
    """`h` is the normal length, s. A refused step is halved down to `smallest` of it."""

    h: float
    smallest: float = 2.0**-30
    corrector: CorrectorSettings = CorrectorSettings()
    integrator: Integrator = BDF_FIXED1


@dataclass(frozen=True, slots=True)
class Underflow:
    """`amount_underflow`: the amount `column` fell below the smallest normal double."""

    t: float
    column: str


@dataclass
class RunResult:
    rows: list[HistoryRow]
    groups: list[GroupRecord]
    ledger: Ledger
    end: Coded | None = None
    underflows: list[Underflow] = field(default_factory=list)
    #: Functions that touched zero from above without an event, with the time (R2, "Touch").
    touched: list[tuple[float, Key]] = field(default_factory=list)
    steps: int = 0
    solves: int = 0

    def ledger_document(self) -> dict[str, Any]:
        return self.ledger.document(self.rows[0], self.rows[-1])


def run(
    given: RunProblem,
    opening: Opening,
    settings: StepSettings,
    on_row: Callable[[HistoryRow], None] | None = None,
) -> RunResult:
    """The run from `opening` (`opening.open_run`) to the horizon or its typed
    end. `on_row` sees each row when it is accepted."""
    loop = _Loop(given, opening, settings, on_row or (lambda row: None))
    try:
        loop.regroup.at_start()
        while loop.state.t < given.spec.horizon.t_end:
            loop.advance()
    except RunEndError as error:
        loop.result.end = error.coded
    return loop.result


class _Loop:
    def __init__(
        self,
        given: RunProblem,
        opening: Opening,
        settings: StepSettings,
        on_row: Callable[[HistoryRow], None],
    ) -> None:
        problem, spec, start = given.problem, given.spec, opening.x
        self._settings, self._horizon, self._on_row = settings, spec.horizon, on_row
        self._outlets = given.outlets
        self._stops = breakpoints(spec.time_inputs)
        t0 = spec.horizon.t0
        tolerance = settings.corrector.tolerance
        reader = WatchReader(problem, spec, given.policy, given.volumes, tolerance, (start, t0))
        rows = [pair.row for pair in spec.differential_map]
        ledger = Ledger(given.balances, problem.variable_ids, rows)
        first = HistoryRow(t0, 0, start, ledger.zero())
        self.state = RunState(problem, spec, reader, first, opening.record.signature)
        self.result = RunResult([first], [], ledger)
        on_row(first)
        self.regroup = Regroup(self.state, given.policy, self._restarted, self.result.groups)
        corrector = Corrector(problem, spec.differential_map, settings.corrector)
        self.search = StepSearch(self.state, corrector, settings.integrator, given.policy.locator)

    def advance(self) -> None:
        """One accepted step and what happens at its end."""
        t = self.state.t
        stop = min((s for s in self._stops if s > t), default=self._horizon.t_end)
        stop = min(stop, self._horizon.t_end)
        h, end = self._settings.h, None
        if stop - t <= h * (1.0 + _JOIN):
            h, end = stop - t, stop
        found = self.search.step(h, end, self._settings.h, self._settings.smallest)
        self.result.solves += found.solves
        if found.trial is None:  # the opening at t was not the step's: a further group there
            assert found.reopen is not None
            self.regroup.reopened(found.reopen)
            return
        self._accept(found.trial, found)
        at_break = found.trial.t in self._stops
        if found.hits or at_break:
            self.regroup.at(found.hits, at_break, found.near_threshold)

    def _accept(self, trial: Trial, found: Found) -> None:
        state, solved = self.state, trial.solved
        self._check_direction(solved)
        ledger = self.result.ledger
        q = ledger.booked(trial.formula, state.history, solved.x, solved.rates)
        ledger.passed(trial.h, solved.x, solved.rates)
        row = HistoryRow(trial.t, trial.formula.order, solved.x, q)
        kept = self._settings.integrator.order + 1
        state.history = [row, *state.history][:kept]
        self.result.steps += 1
        self.result.underflows += [Underflow(trial.t, name) for name in solved.underflow]
        self.result.rows.append(row)
        self._on_row(row)
        self.regroup.recorded(found.recorded)
        state.stepped(trial.watches, {hit.key for hit in (*found.hits, *found.recorded)})
        self.result.touched += state.touches(trial.t)
        state.anchor()

    def _check_direction(self, solved: Solved) -> None:
        """A flow kept at 0 against its law has a row that does not hold: such a step is not
        accepted and the run ends at the state before it."""
        back = [name for name, size in solved.held_back if size > _REVERSED]
        if not back:
            return
        if back[0] in self._outlets:
            unit, port = self._outlets[back[0]]
            raise RunEndError(Coded("outlet_flow_reversal", {"unit": unit, "port": port}))
        params = {"reason": "below_bound", "time": f"{self.state.t:.9g}"}
        raise RunEndError(Coded("time_step_refused", params))

    def _restarted(self, x: npt.NDArray[np.float64]) -> None:
        """A re-initialised state at the present instant: the history is that one row."""
        row = HistoryRow(self.state.t, 0, x, self.state.history[0].q)
        self.state.history = [row]
        self.result.rows.append(row)
        self._on_row(row)
