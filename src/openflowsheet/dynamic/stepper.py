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
`time_step_refused`, `outlet_flow_reversal`, `dae_index_unsupported`,
`balance_source_unexplained` or `construct_unavailable`. What was accepted before it is kept.

Every accepted state is handed out (`on_row`): `record.Recorder` makes the scenario's record of
them.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Final

import numpy as np

from openflowsheet.dynamic.checkpoint import CheckpointError, decoded
from openflowsheet.dynamic.corrector import Corrector, CorrectorSettings, Solved
from openflowsheet.dynamic.formula import BDF_FIXED1, HistoryRow, Integrator
from openflowsheet.dynamic.inputs import breakpoints
from openflowsheet.dynamic.ledger import Balance, Ledger
from openflowsheet.dynamic.reader import Key, Volume, WatchReader
from openflowsheet.dynamic.regroup import GroupRecord, Regroup
from openflowsheet.dynamic.resume import Checkpoints, restored, write_checkpoint
from openflowsheet.dynamic.run_rows import first_row, read_history
from openflowsheet.dynamic.run_state import RunEndError, RunState
from openflowsheet.dynamic.search import StepSearch
from openflowsheet.registry.tokens import Coded

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.dynamic.opening import Opening
    from openflowsheet.dynamic.search import Found
    from openflowsheet.dynamic.spec import DynamicSpec
    from openflowsheet.dynamic.trials import Trial
    from openflowsheet.orchestrator.dynamic_policy import DynamicPolicy

__all__ = ["RunProblem", "RunResult", "StepSettings", "Underflow", "resume", "run"]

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
    #: Of a resumed run: its first row (`run_rows.first_row`), and the groups and the notices before
    #: the checkpoint.
    start: HistoryRow | None = None
    groups_before: int = 0
    notices_before: list[tuple[float, Coded]] = field(default_factory=list)
    #: `dae_index_near_singular` of the opening; that of a re-initialisation is in its group.
    opened_near_singular: Coded | None = None

    @property
    def first(self) -> HistoryRow:
        return self.rows[0] if self.start is None else self.start

    @property
    def limitations(self) -> list[tuple[float, Coded]]:
        """The notices of the run with their times, those before a resumed run's checkpoint
        included."""
        opened = self.opened_near_singular
        start = [] if opened is None else [(self.first.t, opened)]
        start = [*self.notices_before, *start]
        return start + [(g.t, g.limitation) for g in self.groups if g.limitation is not None]

    def ledger_document(self) -> dict[str, Any]:
        return self.ledger.document(self.first, self.rows[-1])


def run(
    given: RunProblem,
    opening: Opening,
    settings: StepSettings,
    on_row: Callable[[RunState], None] | None = None,
    checkpoints: Checkpoints | None = None,
) -> RunResult:
    """The run from `opening` (`opening.open_run`) to the horizon or its typed
    end. `on_row` sees the state at each accepted row, its `history[0]`."""
    first = HistoryRow(given.spec.horizon.t0, 0, opening.x, np.zeros((2, len(given.balances))))
    loop = _Loop(given, first, opening.record.signature, settings, on_row, checkpoints)
    if opening.record.algebraic is not None:
        loop.result.opened_near_singular = opening.record.algebraic.notice
    loop.on_row(loop.state)
    return loop.run(loop.regroup.at_start)


def resume(
    given: RunProblem,
    body: Mapping[str, Any],
    settings: StepSettings,
    on_row: Callable[[RunState], None] | None = None,
    checkpoints: Checkpoints | None = None,
) -> RunResult:
    """The rest of the run whose checkpoint has the transient `body`, bit for bit. `on_row` sees
    the states after the checkpoint; `result.rows` begins with the checkpoint's. Raises
    `CheckpointError`."""
    named, used = body["integrator"], settings.integrator
    if (named["id"], named["version"], named["order"], named["h_next"]) != (
        used.id, used.version, used.order, settings.h,
    ):  # fmt: skip
        raise CheckpointError("integrator")
    loop = _Loop(given, read_history(body)[0], (), settings, on_row, checkpoints)
    restored(loop.state, body)
    if checkpoints is not None:
        checkpoints.follow(loop.state.steps)
    result, partial = loop.result, body["ledger"]
    result.ledger.throughput[:] = decoded(partial["throughput"])
    result.start = first_row(partial["t0"], decoded(partial["start"]), result.ledger)
    result.groups_before = body["events"]["groups"]
    result.notices_before = [
        (float(t), Coded(code, params)) for t, code, params in body["events"]["notices"]
    ]
    result.steps = body["counters"]["accepted_steps"]
    result.solves = body["counters"]["corrector_solves"]
    return loop.run()


class _Loop:
    def __init__(
        self,
        given: RunProblem,
        first: HistoryRow,
        entries: Sequence[tuple[str, str, str]],
        settings: StepSettings,
        on_row: Callable[[RunState], None] | None,
        checkpoints: Checkpoints | None,
    ) -> None:
        problem, spec = given.problem, given.spec
        self._settings, self._horizon = settings, spec.horizon
        self.on_row = on_row or (lambda state: None)
        self._checkpoints = checkpoints
        self._stops = breakpoints(spec.time_inputs)
        tolerance = settings.corrector.tolerance
        reader = WatchReader(
            problem, spec, given.policy, given.volumes, tolerance, (first.x, first.t)
        )
        rows = [pair.row for pair in spec.differential_map]
        ledger = Ledger(given.balances, problem.variable_ids, rows)
        self.state = RunState(given, reader, first, entries)
        self.result = RunResult([first], [], ledger)
        lengths = settings.h, settings.h * settings.smallest
        self.regroup = Regroup(
            self.state, given.policy, self._restarted, self.result.groups, lengths
        )
        corrector = Corrector(problem, spec.differential_map, settings.corrector)
        self.search = StepSearch(self.state, corrector, settings.integrator, given.policy.locator)

    def run(self, begin: Callable[[], None] = lambda: None) -> RunResult:
        """`begin`, then steps to the horizon or the typed end."""
        try:
            begin()
            while self.state.t < self._horizon.t_end:
                self.advance()
        except RunEndError as error:
            self.result.end = error.coded
        return self.result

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
        if found.turned is not None:
            raise self.state.reversal(found.turned)
        at_break = found.trial.t in self._stops
        if found.hits or at_break:
            self.regroup.at(found.hits, at_break, found.near_threshold)
        elif self._checkpoints is not None and self._may_stop():
            self._checkpoints.stepped(self.state, self._body)

    def _may_stop(self) -> bool:
        unfinished = self.search.approaching or self.state.slides
        return self.state.t < self._horizon.t_end and not unfinished

    def _body(self) -> dict[str, Any]:
        """The checkpoint's body at the accepted state. This integrator has no numbers of its
        own."""
        settings = self._settings
        return write_checkpoint(self.state, self.result, settings.integrator, settings.h)

    def _accept(self, trial: Trial, found: Found) -> None:
        state, solved = self.state, trial.solved
        self._check_direction(solved)
        ledger = self.result.ledger
        q = ledger.booked(trial.formula, state.history, solved.x, solved.rates)
        ledger.passed(trial.h, solved.x, solved.rates)
        column = ledger.unexplained(q)
        if column is not None:
            raise RunEndError(Coded("balance_source_unexplained", {"column": column}))
        row = HistoryRow(trial.t, trial.formula.order, solved.x, q)
        kept = self._settings.integrator.order + 1
        state.history = [row, *state.history][:kept]
        self.result.steps += 1
        self.result.underflows += [Underflow(trial.t, name) for name in solved.underflow]
        self.result.rows.append(row)
        state.flowed(row.x)
        self.on_row(self.state)
        self.regroup.recorded(found.recorded)
        state.stepped(trial.watches, {hit.key for hit in (*found.hits, *found.recorded)})
        self.regroup.stepped()
        self.result.touched += state.touches(trial.t)
        state.anchor()

    def _check_direction(self, solved: Solved) -> None:
        """A flow kept at 0 against its law has a row that does not hold: such a step is not
        accepted and the run ends at the state before it. An outlet's comes here only with an event
        in the same step; else `StepSearch` has gone to the instant of its reversal."""
        back = self.state.turned(solved)
        if not back:
            return
        if back[0] in self.state.outlets:
            raise self.state.reversal(back[0])
        params = {"reason": "below_bound", "time": f"{self.state.t:.9g}"}
        raise RunEndError(Coded("time_step_refused", params))

    def _restarted(self, x: npt.NDArray[np.float64]) -> None:
        """A re-initialised state at the present instant: the history is that one row."""
        if self._checkpoints is not None:
            self._checkpoints.restarted()
        row = HistoryRow(self.state.t, 0, x, self.state.history[0].q)
        self.state.history = [row]
        self.state.flowed(x)
        self.result.rows.append(row)
        self.on_row(self.state)
