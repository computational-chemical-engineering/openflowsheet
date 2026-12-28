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
`time_step_refused`, `outlet_flow_reversal`, `dae_index_unsupported`,
`balance_source_unexplained` or `construct_unavailable`, or the refusal of a point or a unit for
the set that opened (`run_state.refusal_of`). What was accepted before it is kept.

Every accepted state is handed out (`on_row`): `record.Recorder` makes the scenario's record of
them.
"""

from __future__ import annotations

import functools
import hashlib
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any, Final, cast

import numpy as np

from openflowsheet.dynamic.checkpoint import CheckpointError, decoded
from openflowsheet.dynamic.control import (
    ErrorControl,
    FixedControl,
    ImposedControl,
    NoStepError,
    Proposal,
    StepControl,
)
from openflowsheet.dynamic.corrector import CorrectorSettings, Solved
from openflowsheet.dynamic.exchange import Exchange, Exchanged, Exchanger, not_exported
from openflowsheet.dynamic.formula import (
    BDF_FIXED1,
    HistoryRow,
    Integrator,
    TrajectoryRow,
)
from openflowsheet.dynamic.held_state import refined
from openflowsheet.dynamic.ledger import Balance, Interface, Ledger
from openflowsheet.dynamic.reader import Key, Volume, WatchReader
from openflowsheet.dynamic.regroup import GroupRecord, Regroup
from openflowsheet.dynamic.resume import (
    Checkpoints,
    interface_sums,
    restored,
    write_checkpoint,
)
from openflowsheet.dynamic.row_corrector import RowCorrectorSettings, corrector_for
from openflowsheet.dynamic.run_rows import first_row, read_history
from openflowsheet.dynamic.run_state import RunEndError, RunState, refusal_of
from openflowsheet.dynamic.search import StepSearch, location_failed
from openflowsheet.dynamic.slope import rates_at
from openflowsheet.dynamic.start import ImposedRestart, Restart, StartRow, StartSettings
from openflowsheet.material.model import StatePointRefusedError
from openflowsheet.registry.tokens import Coded

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.dynamic.found import Found, Unlocated
    from openflowsheet.dynamic.opening import Opening
    from openflowsheet.dynamic.spec import DynamicSpec
    from openflowsheet.dynamic.trials import Trial
    from openflowsheet.orchestrator.dynamic_policy import DynamicPolicy

__all__ = ["Along", "RunProblem", "RunResult", "StepSettings", "Underflow", "resume", "run"]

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
    #: The exchange with a co-simulated unit; `exchange.joined` gives it.
    exchange: Exchange | None = None

    @property
    def interfaces(self) -> tuple[Interface, ...]:
        return () if self.exchange is None else self.exchange.interfaces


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
class Along:
    """What goes along with a run. `on_row` sees the state at each accepted row, its `history[0]`;
    after a checkpoint, the states after it. `checkpoints` are written as the run goes. `control`
    chooses the steps; without one each has the length `settings.h` and the integrator's order.
    `on_exchange` sees each exchange with a co-simulated unit. `child_state` is what that unit had
    exported for the checkpoint that `resume` goes on from."""

    on_row: Callable[[RunState], None] | None = None
    checkpoints: Checkpoints | None = None
    control: StepControl | None = None
    on_exchange: Callable[[Exchanged], None] | None = None
    child_state: bytes | None = None


#: `Along()`: a run with nothing beside it.
_ALONE: Final = Along()


@dataclass(frozen=True, slots=True)
class Underflow:
    """`amount_underflow`: the amount `column` fell below the smallest normal double."""

    t: float
    column: str


@dataclass(frozen=True, slots=True)
class Counts:
    """Solves that located events, evaluations of the problem's matrix (0 where it does not count
    them) and accepted steps by order."""

    location_solves: int = 0
    jacobians: int = 0
    orders: Mapping[int, int] = field(default_factory=dict)

    @classmethod
    def read(cls, counters: Mapping[str, Any]) -> Counts:
        orders = {int(order): count for order, count in counters["orders"].items()}
        return cls(counters["location_solves"], counters["jacobians"], orders)

    def as_document(self) -> dict[str, Any]:
        return {
            "location_solves": self.location_solves,
            "jacobians": self.jacobians,
            "orders": {str(order): self.orders[order] for order in sorted(self.orders)},
        }


@dataclass
class RunResult:
    rows: list[TrajectoryRow]
    groups: list[GroupRecord]
    ledger: Ledger
    end: Coded | None = None
    #: The largest closure of each balance at any accepted step (`Ledger.closures`); `None` where
    #: the columns have no usual size to judge it on.
    closure: npt.NDArray[np.float64] | None = None
    underflows: list[Underflow] = field(default_factory=list)
    #: Functions that touched zero from above without an event, with the time (R2, "Touch").
    touched: list[tuple[float, Key]] = field(default_factory=list)
    #: Start steps, each with its place in `rows`.
    starts: list[StartRow] = field(default_factory=list)
    #: Events whose instant is not known: those without an action, and the one that ended the run.
    unlocated: list[Unlocated] = field(default_factory=list)
    #: What the run could not decide: `event_in_band` for an event whose function ends in its band.
    notices: list[Coded] = field(default_factory=list)
    steps: int = 0
    solves: int = 0
    #: The exchanges with a co-simulated unit. It is at the `until` of the last one, ahead of a run
    #: that ended before that.
    exchanges: list[Exchanged] = field(default_factory=list)
    #: `cosimulation_state_not_exported`, when a checkpoint was due and the unit gave no state.
    unsaved: tuple[float, Coded] | None = None
    #: Of a resumed run: its first row (`run_rows.first_row`), and the groups and the notices before
    #: the checkpoint.
    start: TrajectoryRow | None = None
    groups_before: int = 0
    notices_before: list[tuple[float, Coded]] = field(default_factory=list)
    counts_before: Counts = Counts()
    jacobians: int = 0
    #: `dae_index_near_singular` of the opening; that of a re-initialisation is in its group.
    opened_near_singular: Coded | None = None

    @property
    def first(self) -> TrajectoryRow:
        return self.rows[0] if self.start is None else self.start

    @property
    def limitations(self) -> list[tuple[float, Coded]]:
        """The notices of the run with their times, those before a resumed run's checkpoint
        included."""
        opened = self.opened_near_singular
        start = [] if opened is None else [(self.first.t, opened)]
        start = [*self.notices_before, *start, *([] if self.unsaved is None else [self.unsaved])]
        return start + [(g.t, g.limitation) for g in self.groups if g.limitation is not None]

    @property
    def counts(self) -> Counts:
        """Of the whole run, that before a checkpoint included; `rows` begins with a row that is
        counted."""
        before = self.counts_before
        located = sum(count for group in self.groups for _, count in group.solves)
        orders = Counter(row.order for row in self.rows[1:] if row.order)
        return Counts(
            before.location_solves + located,
            before.jacobians + self.jacobians,
            orders + Counter(before.orders),
        )

    def ledger_document(self) -> dict[str, Any]:
        return self.ledger.document(self.first, self.rows[-1], self.closure)


def run(
    given: RunProblem,
    opening: Opening,
    settings: StepSettings,
    along: Along = _ALONE,
) -> RunResult:
    """The run from `opening` (`opening.open_run`) to the horizon or its typed
    end, with what goes `along` (`Along`). A checkpoint holds what an `ErrorControl` remembers, no
    other control's memory: with one, `checkpoints` raises `CheckpointError("integrator")`. Of a
    run with a co-simulated unit they need a `put_child`, else `CheckpointError("child_state")`."""
    checkpoints, control = along.checkpoints, along.control
    _keeps_the_child(given, checkpoints)
    if checkpoints is not None and not isinstance(control, ErrorControl | None):
        raise CheckpointError("integrator")
    loop = _Loop(given, Beginning.at(given, opening), settings, along)
    if opening.record.algebraic is not None:
        loop.result.opened_near_singular = opening.record.algebraic.notice
    loop.on_row(loop.state)
    loop._again = True  # the first segment

    def begin() -> None:
        if loop.state.x is not opening.x:  # `refined`: the opening's notice is not of this state
            loop.result.opened_near_singular = loop.regroup.judged()
        loop.regroup.at_start()
        if loop.exchanger is not None:
            loop.exchanger.start()

    return loop.run(begin)


def resume(
    given: RunProblem,
    body: Mapping[str, Any],
    settings: StepSettings,
    along: Along = _ALONE,
) -> RunResult:
    """The rest of the run whose checkpoint has the transient `body`, bit for bit. `along.on_row`
    sees the states after the checkpoint; `result.rows` begins with the checkpoint's.
    `along.control` is an `ErrorControl`, a new one with the settings of the run's; the start is
    not refined again (`held_state`). A co-simulated unit is restored from `along.child_state` and
    the exchange at the checkpoint comes first. Raises `CheckpointError`."""
    checkpoints, control = along.checkpoints, cast("ErrorControl | None", along.control)
    _keeps_the_child(given, checkpoints)
    child, sha256 = _child_of(given, body, along.child_state)
    named, used = body["integrator"], settings.integrator
    own = (used.order, settings.h) if control is None else (named["order"], named["h_next"])
    if (named["id"], named["version"], named["order"], named["h_next"]) != (
        used.id, used.version, *own,
    ):  # fmt: skip
        raise CheckpointError("integrator")
    beginning = Beginning(read_history(body)[0], (), body["t_r"], sums=interface_sums(given, body))
    if control is not None:
        try:
            control.recall(beginning.first.order, named["ints"], named["floats"])
        except KeyError:
            raise CheckpointError("integrator") from None
    loop = _Loop(given, beginning, settings, along)
    restored(loop.state, body)
    if checkpoints is not None:
        checkpoints.follow(loop.state.steps)
    result, partial = loop.result, body["ledger"]
    result.ledger.throughput[:] = decoded(partial["throughput"])
    result.start = first_row(partial["t0"], decoded(partial["start"]), result.ledger)
    loop.state.opened, loop.state.closure = result.start.x, decoded(partial["closure"])
    result.groups_before = body["events"]["groups"]
    result.notices_before = [
        (float(t), Coded(code, params)) for t, code, params in body["events"]["notices"]
    ]
    result.steps = body["counters"]["accepted_steps"]
    result.solves = body["counters"]["corrector_solves"]
    result.counts_before = Counts.read(body["counters"])
    if isinstance(settings.corrector, RowCorrectorSettings):
        result.closure = loop.state.closure
    if given.exchange is None or loop.exchanger is None:
        return loop.run()
    if loop.state.t not in given.exchange.times[:-1]:
        raise CheckpointError("body")
    return loop.run(functools.partial(loop.exchanger.resume, child, sha256))


def _keeps_the_child(given: RunProblem, checkpoints: Checkpoints | None) -> None:
    """A checkpoint without the state of the co-simulated unit could not be resumed."""
    if given.exchange is not None and checkpoints is not None and checkpoints.put_child is None:
        raise CheckpointError("child_state")


def _child_of(
    given: RunProblem, body: Mapping[str, Any], exported: bytes | None
) -> tuple[bytes, str]:
    """`exported` with its SHA-256, which is that of `body`; both empty of a run without a
    co-simulated unit, whose body has none."""
    if given.exchange is None and "child_state" not in body:
        return b"", ""
    sha256 = hashlib.sha256(exported or b"").hexdigest()
    if given.exchange is None or exported is None or sha256 != body.get("child_state"):
        raise CheckpointError("child_state")
    return exported, sha256


@dataclass(frozen=True, slots=True)
class Beginning:
    """Where a loop begins: the row, `first.s` after the restart at `t_r`, and the rendered
    signature of the solve that opened it, none where a checkpoint has it. `solved`: the row is that
    of an opening's solve, which the loop refines (`held_state`); a checkpoint's stays. `sums`:
    the ledger's `given` and `received` in a checkpoint."""

    first: HistoryRow
    entries: Sequence[tuple[str, str, str]]
    t_r: float
    solved: bool = False
    sums: tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]] | None = None

    @classmethod
    def at(cls, given: RunProblem, opening: Opening) -> Beginning:
        """The start of a run at `opening`."""
        x, names = opening.x, given.problem.variable_ids
        own = x[[names.index(pair.column) for pair in given.spec.differential_map]]
        booked = len(given.balances) + len(given.interfaces)
        first = HistoryRow(0.0, 0, x, own, np.zeros((2, booked)))
        return cls(first, opening.record.signature, given.spec.horizon.t0, solved=True)


class _Loop:
    def __init__(
        self,
        given: RunProblem,
        beginning: Beginning,
        settings: StepSettings,
        along: Along,
    ) -> None:
        problem, spec, first = given.problem, given.spec, beginning.first
        control = along.control
        self._evaluated = getattr(problem, "jacobians", 0)
        if beginning.solved:
            x = refined(problem, spec.differential_map, first.x, settings.corrector)
            first = replace(first, x=x)
        fixed = FixedControl(settings.h, settings.integrator.order, settings.smallest)
        self._settings, self._horizon, self._control = settings, spec.horizon, control or fixed
        self.on_row = along.on_row or (lambda state: None)
        self._checkpoints, self._on_exchange = along.checkpoints, along.on_exchange
        noise, at = settings.corrector.event_noise, (first.x, beginning.t_r)
        reader = WatchReader(problem, spec, given.policy, given.volumes, noise, at)
        if isinstance(settings.corrector, RowCorrectorSettings):
            reader.follow(problem.scaling.column)
        pairs, read = spec.differential_map, reader.reads_algebraic
        rows = [pair.row for pair in pairs]
        sizes = settings.corrector.usual_sizes
        ledger = Ledger(given.balances, problem.variable_ids, rows, sizes, given.interfaces)
        if beginning.sums is not None:
            ledger.given, ledger.received = beginning.sums
        corrector = corrector_for(problem, pairs, settings.corrector, read)
        self._columns = corrector.columns
        self.state = RunState(given, reader, first, beginning.entries, beginning.t_r)
        begun = TrajectoryRow.of(self.state.t, first, ledger.whole(first.q))
        self.result = RunResult([begun], [], ledger)
        self.regroup = Regroup(
            self.state, given.policy, self._restarted, self.result.groups, settings.corrector
        )
        self.exchanger: Exchanger | None = None
        if given.exchange is not None:
            own = given.exchange
            self.exchanger = Exchanger(own, self.state, self.regroup, ledger, self._exchanged)
        self.search = StepSearch(
            self.state, corrector, settings.integrator, given.policy.locator, self._control
        )
        #: The attempt at the present step, as the control proposed it.
        self._proposed = Proposal(settings.h, settings.integrator.order, 0.0)
        self._restart: Restart | None = None
        self._log = getattr(control, "log", None)
        #: The groups that the log has, and whether the integrator started again since.
        self._logged, self._again = 0, False
        trials = self.search.trials
        if isinstance(control, ErrorControl):
            self._restart = Restart(self.state, ledger, control, trials, settings.start)
        elif isinstance(control, ImposedControl) and control.settings is not None:
            self._restart = ImposedRestart(self.state, ledger, control, trials, settings.start)
        if self._restart is not None and beginning.solved:
            self._rated()

    def run(self, begin: Callable[[], None] = lambda: None) -> RunResult:
        """`begin`, then steps to the horizon or the typed end."""
        try:
            begin()
            self._decided()
            while self.state.t < self._horizon.t_end:
                self.advance()
        except RunEndError as error:
            self.result.end = error.coded
        except (StatePointRefusedError, ValueError) as error:
            coded = refusal_of(error)
            if coded is None:
                raise
            self.result.end = coded
        self._decided()
        self.result.notices += self.state.in_band()
        self._count()
        return self.result

    def _decided(self) -> None:
        """Gives the log the groups since the last call, and the restart after them."""
        if self._log is None:
            return
        for group in self.result.groups[self._logged :]:
            self._log.group(group)
        self._logged = len(self.result.groups)
        if self._again:
            self._log.began(self.state.t, self.state.rendered())
            self._again = False

    def advance(self) -> None:
        """One attempt at a step, and what happens at its end when it is accepted."""
        self._advanced()
        self._decided()

    def _advanced(self) -> None:
        found = self._attempted()
        self.result.solves += found.solves
        if found.trial is None:
            self._without_step(found)
            return
        if found.failed:
            self.result.unlocated += found.failed
            raise location_failed(found.failed[0].key)
        self._accept(found.trial, found)
        self._decided()
        if found.turned is not None:
            raise self.state.reversal(found.turned)
        state, t = self.state, found.trial.t
        at_break, exchanger = state.at_break(t), self.exchanger if state.at_exchange(t) else None
        if found.hits or at_break:
            self.regroup.at(found.hits, at_break, found.near_threshold)
        elif self.exchanger is None:
            self._stored()
        if exchanger is not None:
            self._decided()
            self._stored()
            exchanger.exchange()

    def _exchanged(self, made: Exchanged) -> None:
        self.result.exchanges.append(made)
        if self._on_exchange is not None:
            self._on_exchange(made)

    def _without_step(self, found: Found) -> None:
        """The attempt gave no step: the next one is another, or begins in another set."""
        if self._log is not None:
            why = getattr(self._control, "why", "")
            reason = why if found.reopen is None else found.reopen.why
            start = None if self.state.start is None else self.state.start.delta
            self._log.rejected(self.state.t, self._proposed, reason, start)
        if found.reopen is not None:  # the opening at t was not the step's: a further group
            if isinstance(self._control, ImposedControl):
                self._control.reopened()
            self.state.drop_slope()
            self.regroup.reopened(found.reopen)

    def _stored(self) -> None:
        """The place of a checkpoint: an accepted step that ends in no group. Of a run with a
        co-simulated unit, whose state is known at an exchange only, it is the exchange, after the
        other groups of the instant and before the child advances."""
        if self._checkpoints is None or not self._may_stop():
            return
        if self.exchanger is None:
            self._checkpoints.stepped(self.state, self._body)
        elif self.result.unsaved is None:
            found = self._checkpoints.stepped(self.state, self._body, self._exported)
            self.exchanger.snapshot = found

    def _exported(self) -> bytes | None:
        """The state of the co-simulated unit. One that gives none is not asked again."""
        assert self.exchanger is not None
        found = self.exchanger.exported()
        if found is None:
            self.result.unsaved = (self.state.t, not_exported(self.exchanger.instance))
        return found

    def _may_stop(self) -> bool:
        """Not at a state that waits for something a body does not hold; `opened`, what a group
        leaves to the first step after it, is empty at an accepted step."""
        state = self.state
        opened = state.newborn or state.past or state.unproven
        unfinished = self.search.approaching or state.slides or opened
        return state.t < self._horizon.t_end and not unfinished

    def _count(self) -> None:
        self.result.jacobians = getattr(self.state.problem, "jacobians", 0) - self._evaluated

    def _body(self) -> dict[str, Any]:
        """The checkpoint's body at the accepted state. A run without a control of its own has no
        numbers but its rows."""
        settings, control = self._settings, self._control
        assert self._checkpoints is not None
        self._count()
        own = control.memory() if isinstance(control, ErrorControl) else None
        notices = self._checkpoints.notices(self.result)
        return write_checkpoint(
            self.state, self.result, settings.integrator, settings.h, own, notices
        )

    def _attempted(self) -> Found:
        stop = self.state.s_stop
        left = stop - self.state.history[0].s
        try:
            ahead = self._proposed = self._ahead(left)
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
        ledger = self.result.ledger
        q = ledger.booked(trial.formula, state.history, solved.x, solved.rates)
        ledger.passed(trial.formula.h, solved.x, solved.rates)
        column = ledger.unexplained(q)
        if column is not None:
            raise RunEndError(Coded("balance_source_unexplained", {"column": column}))
        if self._log is not None:
            start = state.start
            self._log.step(trial, self._proposed, None if start is None else start.delta)
        began = self._started(trial)
        row = HistoryRow(trial.s, trial.formula.order, solved.x, solved.own, q)
        self._control.accepted(trial, state.history)
        state.accept(row, solved.underflow)
        state.began = began
        state.closure = np.maximum(state.closure, ledger.closures(state.opened, state.history[0]))
        if isinstance(self._settings.corrector, RowCorrectorSettings):
            self.result.closure = state.closure
        self.result.steps += 1
        self.result.underflows += [Underflow(trial.t, name) for name in solved.underflow]
        state.flowed(row.x)
        self._recorded(row)
        self.regroup.recorded(found.recorded)
        self.result.unlocated += found.unlocated
        fired = {hit.key for hit in (*found.hits, *found.recorded)}
        state.stepped(trial.watches, fired | {event.key for event in found.unlocated})
        self.regroup.stepped(self._proposed.h, self._proposed.smallest)
        self.result.touched += state.touches(trial.t)
        state.anchor()

    def _started(self, trial: Trial) -> StartRow | None:
        """The first step from a start step's state is accepted: the group before it gets the jump,
        and the start step, which it gives, its row, where it is shorter than the step."""
        state = self.state
        if self._restart is None or state.start is None:
            return None
        self.regroup.jumped(self._restart.jumps())
        first, slope = state.history[:2]
        s = first.s + state.start.delta
        at, length = len(self.result.rows), first.s - slope.s
        row = StartRow(at, state.time(s), s, state.start.x, length)
        if trial.s > s:
            self.result.starts.append(row)
        return row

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
        if self._checkpoints is not None and not (self.exchanger and self.exchanger.exchanging):
            self._checkpoints.restarted()
        self._again = True
        q = self.result.ledger.restarted(self.state.history[0].q)
        row = HistoryRow(0.0, 0, x, x[self._columns], q)
        self.state.restart(row)
        self.state.flowed(x)
        if self._restart is not None:
            self._rated()
        self._recorded(row)

    def _rated(self) -> None:
        """The balance rows' rates at a restart, kept from the set in which it was solved."""
        state = self.state
        rates = rates_at(state.problem, state.spec.differential_map, state.x)
        state.origin = replace(state.origin, rates=rates)

    def _recorded(self, row: HistoryRow) -> None:
        """The newest row of the state, in the result and to `on_row`."""
        whole = self.result.ledger.whole(row.q)
        self.result.rows.append(TrajectoryRow.of(self.state.t, row, whole))
        self.on_row(self.state)
