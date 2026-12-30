"""The walk of a trajectory's certificate over the stored rows, restart by restart: the items 1, 2,
4 and 9 of `docs/design/TX-design.md` section 7, and between them the declared events
(`trajectory_events`).

At a restart whose event opened a phase the stored state was solved in the set before it, and the
new set is judged at the first state that was solved in it: the start step's, or the first accepted
step's.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from contextlib import suppress
from dataclasses import dataclass, field
from itertools import pairwise, zip_longest
from typing import TYPE_CHECKING, Final, Literal

import numpy as np

from openflowsheet.verify.trajectory_appearance import Appearing
from openflowsheet.verify.trajectory_events import DeclaredEvents
from openflowsheet.verify.trajectory_state import (
    Evaluated,
    Others,
    StoredStates,
    UnreadableStateError,
)
from openflowsheet.verify.trajectory_steps import (
    Segment,
    past_rows,
    segments,
    step_error,
    step_formula,
)
from openflowsheet.verify.trajectory_times import stops_of
from openflowsheet.verify.trajectory_worst import Worst, finite

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.dynamic.stepper import RunProblem
    from openflowsheet.dynamic.trajectory import TrajectoryRow
    from openflowsheet.dynamic.weights import WeightedNorm
    from openflowsheet.registry.tokens import Coded
    from openflowsheet.verify.trajectory_state import Signature
    from openflowsheet.verify.trajectory_steps import Group

__all__ = ["ERROR", "Checks", "Outcome"]

type Outcome = Literal["pass", "fail", "unsupported"]
type Array = npt.NDArray[np.float64]

_SETS = ("phase_set", "phase_routing")
#: How many of the nearest states an opening leaves out on its way to one (`_read`).
_SKIPS = (0, 1, 3, 7, 15)
#: A start step is at most this part of the step that is stored after it.
_START_PART = 0.5
#: The local error of a step in one balance column, over its tolerance. The integrator's norm is
#: the root of a unit's mean square, so one column of n may have sqrt(n); 20 sound runs at rtol 1e-3
#: to 1e-8 have at most 2.3 (R-1454).
ERROR: Final = 100.0
#: The typed ends that an event gives, whose step it ended.
_AT_AN_EVENT: Final = frozenset(
    {
        "outlet_flow_reversal",
        "event_chattering",
        "simultaneous_event_conflict",
        "discrete_state_not_adjacent",
        "holdup_dormancy_unsupported",
        "reinitialisation_failed",
        "dae_index_unsupported",
    }
)


@dataclass
class _History:
    """The rows since a restart that the steps read: at s = 0, of its slope, and the accepted ones,
    the newest first."""

    restart: Array
    slope: tuple[float, Array] | None = None
    accepted: list[Array] = field(default_factory=list)
    nodes: list[float] = field(default_factory=list)

    def before(self) -> tuple[list[float], Array]:
        slope = None if self.slope is None else self.slope[1]
        nodes = [*self.nodes, 0.0, *([] if self.slope is None else [self.slope[0]])]
        return nodes, past_rows(self.accepted, self.restart, slope)

    def add(self, s: float, held: Array) -> None:
        self.nodes.insert(0, s)
        self.accepted.insert(0, held)
        del self.nodes[8:], self.accepted[8:]


def _cut(part: Segment, parts: Sequence[Segment], groups: Sequence[Group], by_event: bool) -> bool:
    """Whether an event ended the one step of `part`: it was located, and the restart at the step's
    end is its group's. A breakpoint alone is known before the step, and the control keeps the start
    step short beside what is left. A run that ended there has no such restart, at most the
    group."""
    if len(part.rows) != 1:
        return False
    after = next((new.group for old, new in pairwise(parts) if old is part), None)
    if part is parts[-1]:
        if by_event:
            return True
        last = groups[-1] if groups else None
        after = None if last is part.group or (last is not None and last.recorded) else last
    return after is not None and after.located and after.t == part.rows[0].t


def _apply(held: dict[tuple[str, str], str], group: Group) -> None:
    """`held` becomes the set after `group`."""
    held |= {(c, s): value for c, s, _, value in group.changes}


class Checks:
    """`norm`: the tolerances of every column; atol over rtol is its usual size, the floor of a
    balance row's bracket. `balance_row` is the limit of item 4. `left_out`: (subject,
    reason) of what could not be checked."""

    def __init__(self, given: RunProblem, norm: WeightedNorm, balance_row: float) -> None:
        self._states, sizes = StoredStates(given), norm.atol / norm.rtol
        self._stored = given.spec.horizon.interval is None
        self._events = DeclaredEvents(given, self._states, norm.rtol)
        self._stops = stops_of(given)
        self._pairs = [pair.column for pair in given.spec.differential_map]
        self._sizes = sizes[self._states.columns]
        self._atol, self._rtol = norm.atol[self._states.columns], norm.rtol
        self.found = {
            "algebraic_rows": Worst(1.0),
            "phase_sets": Worst(0.0),
            "start_steps": Worst(_START_PART),
            "balance_rows": Worst(balance_row),
            "step_errors": Worst(ERROR),
            **self._events.found,
        }
        self._defects = np.zeros(len(self._pairs))
        self.left_out: list[tuple[str, str]] = []
        #: The rows before the present restart, and those of its segment.
        self._before: Sequence[TrajectoryRow] = ()
        self._after: Sequence[TrajectoryRow] = ()
        #: The newest state that was read.
        self._last: TrajectoryRow | None = None
        #: The state at the present restart.
        self._origin: Array | None = None

    @property
    def defects(self) -> dict[str, float | None]:
        return {name: finite(float(v)) for name, v in zip(self._pairs, self._defects, strict=True)}

    def run(
        self,
        rows: Sequence[TrajectoryRow],
        groups: Sequence[Group],
        signature: Sequence[tuple[str, str, str]],
        end: Coded | None = None,
    ) -> None:
        """`end`: the typed end of a run that did not reach the horizon; the event that gave it need
        not be in the record as a group."""
        parts = segments(rows, groups)
        if parts is None:
            self.found["phase_sets"].see(1.0, "events", rows[0].t if rows else 0.0)
            return
        held = self._walked(parts, groups, {(c, s): value for c, s, value in signature}, end)
        if held is None:
            return
        last = parts[-1].rows[-1] if parts[-1].rows else None
        if last is not None:
            self._solved(held, last)
        self.left_out += [(name, "steps_not_stored") for name in sorted(self._events.left_out)]

    def _walked(
        self, parts: Sequence[Segment], groups: Sequence[Group], held: Signature, end: Coded | None
    ) -> Signature | None:
        """The set at the end; none where a restart is not in the record."""
        by_event = end is not None and end.code in _AT_AN_EVENT
        for part, after in zip_longest(parts, parts[1:]):
            if part.group is None and part is not parts[0]:
                self._unrecorded(part, end)
                return None
            held = self._part(part, held)
            if self._stored:
                following = None if after is None else after.group
                self._happened(part, following, end is not None and following is None)
            if part.start is not None and not _cut(part, parts, groups, by_event):
                self._start_length(part.start, part.rows)
        return held

    def _part(self, part: Segment, held: Signature) -> Signature:
        """The set after the restart of `part` and its steps; `held` is the one before."""
        self._before, self._after, self._origin = self._after, part.rows, part.first.x
        if part.group is not None:
            self._events.written(part.group, self._last)
        self._last = [part.first, *part.rows][-1]
        return self._segment(part, held)

    def _happened(self, part: Segment, after: Group | None, ended: bool) -> None:
        """The declared events at the states of `part`; the group `after` follows its last one.
        `ended`: the run has its typed end there, and an event may have given it."""
        if part.group is None:
            self._events.begins(part.first)
        elif part.rows or not ended:
            self._events.restarted(part.first, None if part.rows else after)
        before = part.start or part.first
        for row in part.rows[: -1 if ended else None]:
            stop = next((t for t in self._stops if t > before.t), row.t)
            self._events.stepped(row, before, after if row is part.rows[-1] else None, stop)
            before = row

    def _unrecorded(self, part: Segment, end: Coded | None) -> None:
        """A restart whose event is not in the record: as a run that ended there leaves it, else a
        fault."""
        if end is not None:
            self.left_out.append(("last_row", "event_not_recorded"))
        else:
            self.found["phase_sets"].see(1.0, "events", part.first.t)

    # -- a restart and what follows it ------------------------------------------------------------

    def _segment(self, part: Segment, before: Signature) -> Signature:
        states, first = self._states, part.first
        held, rates, changed, pending = self._after_restart(part, before)
        if not self._stored:
            for group in pending:
                _apply(held, group)
            return held
        history = _History(first.x[states.columns])
        if part.start is not None:
            solved = self._start_step(held, part, history)
            rates, changed = None if solved is None else solved.rates, False
        length = (part.start or first).slope_length
        if length and rates is not None:
            history.slope = (-length, history.restart - length * rates)
        self._steps(held, part, history, pending, changed)
        return held

    def _after_restart(
        self, part: Segment, before: Signature
    ) -> tuple[dict[tuple[str, str], str], Array | None, bool, list[Group]]:
        """The set and the balance rows' rates after the restart, whether the phase set changed,
        and the groups that come later."""
        first = part.first
        held = dict(before)
        if part.group is not None:
            self._written(part.group)
            _apply(held, part.group)
        rates = self._restarted(before, held, first)
        changed = any(held[key] != before.get(key) for key in held if key[0] == "phase_set")
        pending = list(part.further)
        while pending and pending[0].t <= first.t:
            _apply(held, pending.pop(0))
            changed = True
        return held, rates, changed, pending

    def _steps(
        self,
        held: dict[tuple[str, str], str],
        part: Segment,
        history: _History,
        pending: list[Group],
        changed: bool,
    ) -> None:
        """The steps of `part`, with each of `pending` applied where it happens."""
        opened = part.start is not None
        for row in part.rows:
            while pending and pending[0].t < row.t:
                _apply(held, pending.pop(0))
                opened, changed = False, True
            opened = self._step(held, row, history, part.first.t, opened)
            if changed:
                self._stable(held, row)
                changed = False

    def _written(self, group: Group) -> None:
        """What `group` wrote is in the problem; a write that no event can make is a fault."""
        try:
            self._states.after(group)
        except UnreadableStateError as error:
            self.found["phase_sets"].see(1.0, error.subject, group.t)

    def _restarted(self, before: Signature, held: Signature, row: TrajectoryRow) -> Array | None:
        """The state after a group in the set in which it was solved: that before the group where a
        phase appears, else the recorded one; the other one where the state does not hold in it.
        Where the stability test refuses both, that before the group is read once more, with the
        phase that the group opens allowed as far as its instant is known (R-1456).
        Gives the balance rows' rates there."""
        old = held | {key: value for key, value in before.items() if key[0] in _SETS}
        candidates = [held] if old == held else [old, held] if _appears(old, held) else [held, old]
        tried = []
        for signature in candidates:
            around = self._after if signature is held else self._before[::-1]
            found, unstable = self._read(signature, row, around)
            if found is not None and unstable is None and found.worst <= 1.0:
                self._see(found, None, row.t)
                return found.rates
            tried.append((found, unstable))
        if candidates[0] is old and tried[0][1] is not None:
            tried[0] = self._read(old, row, self._before[::-1], self._appearing(old, held, row))
        self._see(*tried[0], row.t)
        found, unstable = tried[0]
        return found.rates if found and unstable is None and found.worst <= 1.0 else None

    def _appearing(
        self, old: Signature, held: Signature, row: TrajectoryRow
    ) -> dict[str, Appearing]:
        """What the group at `row` adds to `old`, by point."""
        before = next((other for other in reversed(self._before) if other.t < row.t), None)
        if before is None:
            return {}
        return {
            point: Appearing.at(row, before, old[c, point], now)
            for (c, point), now in held.items()
            if c == "phase_set" and now != old.get((c, point), now)
        }

    def _read(
        self,
        held: Signature,
        row: TrajectoryRow,
        around: Sequence[TrajectoryRow],
        born: Mapping[str, Appearing] | None = None,
    ) -> tuple[Evaluated | None, str | None]:
        """The rows at `row` in `held`, and the point that does not open or is not stable there.
        `around`: other rows of that signature, the nearest first. A slot of about 1e-12 of the
        point is there or not by the way the kernel came to it, so the state holds when it does
        from one of the openings; the last is the run's own, from the restart. Else the first one's
        answer is given. `born`: what appears there."""
        near = [other.x for other in around]
        ways = [Others(near, skip, self._origin) for skip in _SKIPS] if near else []
        found: tuple[Evaluated | None, str | None]
        first: tuple[Evaluated | None, str | None] = None, None
        for others in [*ways, Others(origin=self._origin)]:
            try:
                self._states.open(held, row.x, row.t, others)
                rows = self._states.rows(row.x, row.t)
                found = rows, self._states.unstable(held, row.x, born)
            except UnreadableStateError as error:
                found = None, error.subject
            if found[0] is not None and found[0].worst <= 1.0 and found[1] is None:
                return found
            if first[0] is None:
                first = found
        return first

    def _see(self, found: Evaluated | None, unstable: str | None, t: float) -> None:
        self.found["phase_sets"].see(0.0 if unstable is None else 1.0, unstable, t)
        if found is not None:
            self.found["algebraic_rows"].see(found.worst, found.row, t)

    def _solved(self, held: Signature, row: TrajectoryRow) -> Evaluated | None:
        around = self._after if not row.order else self._after[-2::-1]
        found, unstable = self._read(held, row, around)
        self._see(found, unstable, row.t)
        return found

    def _stable(self, held: Signature, row: TrajectoryRow) -> None:
        unstable = self._states.unstable(held, row.x)
        self.found["phase_sets"].see(0.0 if unstable is None else 1.0, unstable, row.t)

    # -- the steps --------------------------------------------------------------------------------

    def _start_step(self, held: Signature, part: Segment, history: _History) -> Evaluated | None:
        """The start step's row: a solved state of the new set, one step of order 1 from s = 0."""
        row = part.start
        assert row is not None and row.s is not None
        found = self._solved(held, row)
        if found is not None:
            self._balanced(row, found, 1, row.s, history)
        return found

    def _start_length(self, row: TrajectoryRow, rows: Sequence[TrajectoryRow]) -> None:
        """The start step `row` is short beside the step that follows it, the first of `rows`,
        unless an event ended that one."""
        if row.s is not None and rows and rows[0].s:
            self.found["start_steps"].see(row.s / rows[0].s, "s", row.t)

    def _step(
        self, held: Signature, row: TrajectoryRow, history: _History, t_r: float, opened: bool
    ) -> bool:
        """Item 4 at an accepted step. The points stay open from step to step, and are opened again
        where the state has left the opening."""
        states = self._states
        s = row.t - t_r if row.s is None else row.s
        found, subject = None, None
        if opened:
            with suppress(UnreadableStateError):
                found = states.rows(row.x, row.t)
        if found is None:
            around = [other for other in self._after if other is not row]
            found, subject = self._read(held, row, around)
        if found is None:
            self.found["phase_sets"].see(1.0, subject, row.t)
        else:
            self.found["algebraic_rows"].see(found.worst, found.row, row.t)
            self._balanced(row, found, row.order, s, history)
            states.follow(held, row.x)
        self._accurate(row, s, history)
        history.add(s, row.x[states.columns])
        return found is not None

    def _accurate(self, row: TrajectoryRow, s: float, history: _History) -> None:
        """The local error of the step in the balance columns, over their tolerances. The first step
        after a restart whose slope is not known has none."""
        nodes, values = history.before()
        if s <= nodes[0] or len(nodes) <= row.order:  # `_balanced` has the fault
            return
        x = row.x[self._states.columns]
        error = step_error(row.order, nodes, values, s, x)
        over = error / (self._rtol * np.abs(values[0]) + self._atol)
        k = int(np.argmax(over))
        self.found["step_errors"].see(float(over[k]), self._pairs[k], row.t)

    def _balanced(
        self, row: TrajectoryRow, found: Evaluated, order: int, s: float, history: _History
    ) -> None:
        nodes, values = history.before()
        worst = self.found["balance_rows"]
        if s <= nodes[0] or (order > 1 and len(nodes) <= order):
            worst.see(float("inf"), "s", row.t)
            return
        x, formula = row.x[self._states.columns], step_formula(order, nodes, values, s)
        defect = formula.a * x + formula.psi - found.rates
        passing = self._states.passing(row.x, found.rates)
        bracket = formula.a * np.abs(x) + np.abs(formula.psi) + passing
        over = np.abs(defect) / np.maximum(bracket, formula.a * self._sizes)
        k = int(np.argmax(over))
        worst.see(float(over[k]), self._pairs[k], row.t)
        if row.order:
            self._defects += defect / formula.a


def _appears(old: Signature, held: Signature) -> bool:
    """Whether a point has more phases in `held` than in `old`."""
    return any(
        len(value.split("+")) > len(old.get(key, "").split("+"))
        for key, value in held.items()
        if key[0] == "phase_set" and value != old.get(key)
    )
