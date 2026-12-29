"""One step from an accepted state: the normal length, or where the first event is (design note
F7-refresh 3.2; `docs/derivations/F7-rulings.md` R2, "Two events in one step").

`StepSearch.step` solves the full step and reads the watch functions at its end. Each one that is
past its band is located on its own; the step to the earliest is solved and checked like any step,
and what is at most tau_ev later belongs to the same group. An event without an instant (`location`)
belongs to the step at whose end it is past, whatever ended that step. A refused step is one of:

- an amount below zero: at order above 1 repeated at order 1 (`docs/derivations/F7-absent.md`,
  section 3, rule 2);
- the end of something: halved until a step is valid, then the one-sided location of the slot or of
  the volume's contents that a straight line takes to nothing within the step;
- a boundary that no function sees (a method that refuses past it): bisection on "the step can be
  solved", and the kernel names the set just past it;
- a component that enters phases that do not hold it: the point is opened again first (Q-AB-4);
- else a step that is too long, and the longest halving that is valid stands. Below the smallest
  length, or one that is too short beside s (`StepControl.too_short`), the run ends
  `time_step_refused`; also where the halving that stands does not move the state.

The control judges the full step before its functions are read. Behind a refused one there is no
complete step, so it judges the longest valid trial that is made of it. A step that ends at an event
inside a step that has passed is not judged again: it is shorter, at the same order and history.

A solved step without an event whose end holds an outlet's flow on 0 against its law is taken to
where that flow turns round (R-1264); the run ends there.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Final

import numpy as np

from openflowsheet.dynamic.corrector import Corrector, Solved, StepRefusedError
from openflowsheet.dynamic.entering import kernel_set, reopened_by
from openflowsheet.dynamic.found import Found, Hit, Reopen, Unlocated
from openflowsheet.dynamic.location import (
    LocationFailedError,
    Memory,
    one_sided,
    two_sided,
    zero_ahead,
)
from openflowsheet.dynamic.run_state import RunEndError, RunState
from openflowsheet.dynamic.signed_flow import signed
from openflowsheet.dynamic.trials import Trial, Trials
from openflowsheet.registry.tokens import Coded
from openflowsheet.units_v2 import controller

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.dynamic.control import StepControl
    from openflowsheet.dynamic.formula import HistoryRow, Integrator
    from openflowsheet.dynamic.reader import Key
    from openflowsheet.dynamic.watch import Watch
    from openflowsheet.orchestrator.dynamic_policy import Locator

__all__ = ["StepSearch", "location_failed"]


#: "Just past" a boundary: this part of the step further on.
_FURTHER: Final = 1e-3
#: The functions whose zero is an event by itself; an implied set ends where a solve is refused
#: (FINDING F7-WO6d-A).
_DECLARED: Final = ("event", controller.COORDINATE)


class StepSearch:
    def __init__(
        self,
        state: RunState,
        corrector: Corrector,
        integrator: Integrator,
        numbers: Locator,
        control: StepControl,
    ) -> None:
        self._state, self._corrector, self._control = state, corrector, control
        self._integrator, self._numbers = integrator, numbers
        #: After a one-sided location that stopped short: the length of the next trial, and the
        #: solves the location has taken.
        self._next: tuple[float, int] | None = None
        self._before = 0

    @property
    def approaching(self) -> bool:
        """Whether the last step stopped short of a slot that leaves (`Gone.ahead`)."""
        return self._next is not None

    def step(self, h: float, end: float | None, order: int, smallest: float) -> Found:
        """The step of length at most `h` at `order`; one of exactly `h` ends at `end`, an s, when
        that is given. A refused one is not halved below `smallest`."""
        solves = 0
        ahead, self._next = self._next, None
        if ahead is not None and ahead[0] < h:
            h, end = ahead[0], None
        self._before = ahead[1] if ahead is not None else 0
        while True:
            trials = self.trials(order)
            found = self._attempt(trials, h, end, smallest)
            solves += trials.solves
            if found is not None:
                return replace(found, solves=solves)
            order = 1

    def _attempt(
        self, trials: Trials, h: float, end: float | None, smallest: float
    ) -> Found | None:
        """The step over `trials`, or `None` where one of order 1 is to be made in its place."""
        try:
            full = trials.solve(h, end)
            if self._judge(full, trials.history):
                found = self._with_events(trials, full, ())
            else:
                found = Found(None, trials.solves)
        except StepRefusedError as refused:
            if refused.reason == "below_bound" and trials.order_made > 1:
                return None
            found = self._refused(trials, h, refused, smallest)
        found = self._proven(found)
        if self._overshot(found.trial) and trials.order_made > 1:
            return None
        return self._turned(trials, found)

    def _turned(self, trials: Trials, found: Found) -> Found:
        """`found`, or the step to the first reversal of an outlet's flow in it. The corrector gives
        that flow with its sign: the amount less what its row still asks for on the bound.

        A flow that ends past 0 by less than counts as turned does not end the run. Where the rows
        do not hold there the step goes to its 0, and the next one shows whether it turns or is at
        rest: from 0 a step of order 1 leaves no row open but where it turns."""
        trial, name = found.trial, None
        if trial is None or found.hits:
            return found
        for column in self._state.outlets:  # each location leaves only what turns round earlier
            turned = column in self._state.turned(trial.solved)
            if turned or self._passes(column, trial):
                trial = self._reversal(trials, trial, column)
                name = column if turned or self._state.rests(column) else name
        if trial is found.trial:
            return found
        recorded = tuple(hit for hit in found.recorded if hit.length <= trial.h)
        found = replace(found, trial=trial, recorded=recorded, turned=name)
        return self._with_unlocated(
            found, trials, [u.key for u in (*found.unlocated, *found.failed)]
        )

    def _overshot(self, trial: Trial | None) -> bool:
        """Whether a row does not hold at the end of `trial` for an outlet that was at rest and does
        not count as turned. A formula of higher order goes on with the fall of the contents that
        ended with the flow, and takes the pressure below the back pressure. At order 1 contents
        that nothing changes stay bit for bit."""
        if trial is None:
            return False
        state, turned = self._state, self._state.turned(trial.solved)
        others = (name for name in state.outlets if name not in turned)
        return any(self._passes(name, trial) and state.rests(name) for name in others)

    def _passes(self, column: str, trial: Trial) -> bool:
        """Whether a row does not hold at the end of `trial`, where the flow `column` is past 0 but
        does not count as turned. Steps without error control go on from rest until it does (F7
        rulings R4-7)."""
        state = self._state
        if not state.leaves(column, trial.solved):
            return False
        return (self._control.by_error or not state.rests(column)) and self._opens(trial)

    def _opens(self, trial: Trial) -> bool:
        """Whether a row does not hold at the end of `trial`."""
        solved = trial.solved
        return solved.unclosed is not None or self._state.open_part(solved.x) > 1.0

    def _reversal(self, trials: Trials, trial: Trial, name: str) -> Trial:
        """The step to the instant at which the flow of the outlet amount `name` is 0: at its end
        the rows hold, however fast the flow passes 0."""
        problem, t = self._state.problem, self._state.t
        at, scale = problem.variable_ids.index(name), problem.scaling.column[name]

        def signed(solved: Solved) -> float:
            return float(solved.x[at] / scale - dict(solved.held_back).get(name, 0.0))

        def g(c: float) -> float | None:
            tried = trials.tried(c)
            return None if tried is None else signed(tried.solved)

        trials.locating = True
        tau = self._numbers.c_loc_algebraic * (abs(t) + trial.h)
        ends = (float(self._state.x[at]) / scale, signed(trial.solved))
        try:
            length = two_sided(g, ends, trial.h, tau, self._numbers)[0]
            over = self._state.open_part(trials.solve(length).solved.x)
            if over > 1.0:
                length = two_sided(g, ends, trial.h, 0.5 * tau / over, self._numbers)[0]
        except LocationFailedError:
            raise location_failed(("outlet_flow_reversal", *self._state.outlets[name])) from None
        return trials.solve(length)

    def trials(self, order: int) -> Trials:
        """The steps of `order` from the present history."""
        state = self._state
        return Trials(
            self._corrector,
            self._integrator,
            state.history,
            state.time,
            state.write_inputs,
            state.read,
            order,
            state.beyond,
            None if state.start is None else state.start.x,
            self._control.too_short(state.history[0].s),
            state.crosses,
        )

    def _judge(self, trial: Trial, past: Sequence[HistoryRow]) -> bool:
        """The control's judgement, on the flows with their signs."""
        solved = signed(self._state.problem, trial.solved)
        return self._control.judge(
            trial if solved is trial.solved else replace(trial, solved=solved), past
        )

    # -- events at the end of a step that is solved ------------------------------------------------

    def _with_events(self, trials: Trials, trial: Trial, known: Sequence[Hit]) -> Found:
        """The step to the earliest of the events up to the end of `trial`, `known` among them."""
        hits = [*known, *(self._locate(trials, key, trial) for key in self._past(trial, known))]
        while True:
            acting = [hit for hit in hits if self._acts(hit.key) and hit.located]
            at, group = self._earliest(trials, trial, acting)
            taken = [*group, *(hit for hit in hits if hit not in acting)]
            missed = self._past(at, taken)
            if not missed or not group:
                break
            hits += [self._locate(trials, key, at) for key in missed]
        near = bool(group) and self._near(acting, min(group, key=_length))
        found = Found(at, trials.solves, tuple(group), near_threshold=near)
        noted = [hit for hit in hits if hit.located and not self._acts(hit.key)]
        found = replace(found, recorded=tuple(hit for hit in noted if hit.length <= at.h))
        return self._with_unlocated(found, trials, [hit.key for hit in hits if not hit.located])

    def _with_unlocated(self, found: Found, trials: Trials, keys: Sequence[Key]) -> Found:
        """`found` with the events of `keys`, which have no instant, that are past at its end."""
        at = found.trial
        assert at is not None
        between = [self._between(trials, key) for key in keys if self._is_past(at, key)]
        failed = tuple(event for event in between if self._acts(event.key))
        return replace(found, unlocated=tuple(e for e in between if e not in failed), failed=failed)

    def _between(self, trials: Trials, key: Key) -> Unlocated:
        """Two events with the same shortest solved step past them have the same bracket."""
        state = self._state
        after, until = trials.bracket(lambda trial: self._is_past(trial, key))
        s = state.history[0].s
        return Unlocated(key, state.time(s + after), state.time(s + until))

    def _earliest(
        self, trials: Trials, trial: Trial, hits: Sequence[Hit]
    ) -> tuple[Trial, list[Hit]]:
        """The step to the first of `hits` and the events of its group; without one, `trial`."""
        if not hits:
            return trial, []
        first = min(hits, key=_length)
        return trials.solve(first.length), [h for h in hits if self._apart(h, first) <= 1.0]

    def _near(self, hits: Sequence[Hit], first: Hit) -> bool:
        """Whether an event is so far after `first` that a little less or more would change the
        group."""
        part = 1.0 / self._numbers.group_factor
        return any(part <= self._apart(hit, first) <= 1.0 / part for hit in hits)

    def _apart(self, hit: Hit, first: Hit) -> float:
        """How far `hit` is after `first`, over tau_ev."""
        return (hit.length - first.length) / (self._numbers.group_factor * max(hit.tau, first.tau))

    def _acts(self, key: Key) -> bool:
        return key[0] != "event" or bool(self._state.reader.events[key[1]].actions)

    def _past(self, trial: Trial, hits: Sequence[Hit]) -> list[Key]:
        """The functions past their band at `trial` whose event is not one of `hits`."""
        known = {hit.key for hit in hits}
        return [
            key
            for key, w in trial.watches.items()
            if key not in known and w.location != "one_sided" and self._is_past(trial, key)
        ]

    def _is_past(self, trial: Trial, key: Key) -> bool:
        w = trial.watches[key]
        if w.band is None or w.value is None:
            return not w.holds
        return self._memory(key, w).past(w.value, w.band)

    def _memory(self, key: Key, w: Watch) -> Memory:
        """A function without a value at the opening counts as in its band there."""
        assert w.band is not None
        return self._state.memory.get(key) or Memory.first(0.0, w.band)

    @staticmethod
    def _level(memory: Memory | None, w: Watch) -> float:
        return 0.0 if memory is None or w.band is None else memory.level(w.band)

    def _locate(self, trials: Trials, key: Key, trial: Trial) -> Hit:
        """The event of `key`, past its level at the end of `trial`."""
        w = trial.watches[key]
        t = self._state.t
        tau = self._state.reader.location_tolerance(key, t, trial.h)
        banded = w.band is not None and w.value is not None
        memory = self._memory(key, w) if banded else None

        def value(at: Watch) -> float:
            """What falls through 0 at the event; the value and the band are of the same state."""
            if memory is None or at.value is None or at.band is None:
                return float(at.holds) - 0.5
            return at.value + memory.level(at.band)

        def g(c: float) -> float | None:
            found = trials.tried(c)
            return None if found is None or key not in found.watches else value(found.watches[key])

        opening = self._state.watches.get(key)
        first = value(opening) if opening is not None else self._level(memory, w)
        ends = (first, value(w))
        try:
            length, solves, solved = two_sided(g, ends, trial.h, tau, self._numbers, secants=banded)
        except LocationFailedError:
            raise location_failed(key) from None
        at = trials.solve(length)
        past = None
        if key[0] == "phase_set" and not banded:
            past = self._state.problem.point_inputs(key[1], at.solved.x)
        located = solved or not (self._control.by_error and key[0] in _DECLARED)
        return Hit(key, length, at.t, tau, solves + 1, past, located=located)

    # -- a refused step ----------------------------------------------------------------------------

    def _refused(
        self, trials: Trials, h: float, refused: StepRefusedError, smallest: float
    ) -> Found:
        reopen = self._entering(h) or self._rejected(refused)
        if reopen is not None or self._control.refused(refused):
            return Found(None, trials.solves, reopen=reopen)
        c, at = h, None
        while at is None:
            c = 0.5 * c
            if c < smallest:
                return self._no_step(trials, refused, h)
            if c < trials.shortest:
                return self._no_step(trials, StepRefusedError("step_too_short"), h)
            at = trials.tried(c)
        self._relaid(trials, c)
        if not self._judge(at, trials.history):
            return Found(None, trials.solves)
        end, known = self._held_event(trials, h, at, c, refused)
        if end is not at:
            self._relaid(trials, end.h)
            if not self._judge(end, trials.history):
                self._next = None
                return Found(None, trials.solves)
        found = self._with_events(trials, end, known)
        if self._stands(found, refused):
            return self._no_step(trials, StepRefusedError("step_too_short"), h)
        return found

    def _stands(self, found: Found, refused: StepRefusedError) -> bool:
        """Whether a step made of a refused one leaves x bit for bit as it was. Every longer length
        from there starts from the same state, where the model refuses it again (TX-design 2.4,
        "The state stands"). Not so for the first step after a restart, whose slope row goes."""
        if found.trial is None or found.hits or refused.reason not in ("domain", "below_bound"):
            return False
        old = self._state.history[0]
        return old.s > 0.0 and np.array_equal(found.trial.solved.x, old.x)

    def _relaid(self, trials: Trials, c: float) -> None:
        """A first step that became `c` long has the slope row of that length. Its solution stands:
        the row is on the same line, and no formula of order 1 reads it."""
        self._state.lay_slope(c)
        trials.history = self._state.history

    def _held_event(
        self, trials: Trials, h: float, at: Trial, c: float, refused: StepRefusedError
    ) -> tuple[Trial, tuple[Hit, ...]]:
        """The step to make of a refused one of length `h`, and the event at its end if there is
        one. `at`, of length `c`, is the longest halving that is valid."""
        gone = self._gone(trials, h, at, refused)
        if isinstance(gone, Trial):
            return gone, ()
        if gone is None and refused.reason == "domain" and not refused.removed:
            gone = self._edge(trials, at, 2.0 * c)
        return (at, ()) if gone is None else (trials.solve(gone.length), (gone,))

    def _no_step(self, trials: Trials, refused: StepRefusedError, h: float) -> Found:
        """No length is valid. A slot that is gone at the end of the shortest step is drained faster
        than it forms: it is taken back like a seeded one, and the function that opened it fires
        again, until the slide guard ends the run. Else the run ends."""
        last = trials.refused[min(trials.refused)]
        gone: dict[str, str] = {}
        for coordinate, point in self._state.held:
            names = self._named(point) if coordinate == "phase_set" else ()
            if len(names) > 1:
                gone.update((point, name) for name in names if name in last.removed)
        if gone:
            self._state.newborn |= gone
            return Found(None, trials.solves, reopen=Reopen("rejected", dict.fromkeys(gone, ())))
        self._check_empty(h)
        params = {"reason": refused.reason, "time": f"{self._state.t:.9g}"}
        if refused.reason == "balance_row_not_closed":
            params["row"] = refused.message
        raise RunEndError(Coded("time_step_refused", params))

    def _named(self, point: str) -> tuple[str, ...]:
        return self._state.problem.model.signature(point) or ()

    def _check_empty(self, h: float) -> None:
        """Ends the run where a volume's contents, on the line through the last two rows, are gone
        within tau_loc of the present instant: a method may refuse the last traces of a gas, whose
        pressure falls with them."""
        state, history = self._state, self._state.history
        if len(history) < 2:
            return
        apart = history[0].s - history[1].s
        for volume in state.reader.volumes:
            now, before = (state.reader.mass(volume, row.x) for row in history[:2])
            key = ("empty", volume.id, "")
            tau = state.reader.location_tolerance(key, state.t, h)
            if before > now and now * apart <= tau * (before - now):
                raise RunEndError(Coded("holdup_dormancy_unsupported", {"unit": volume.unit}))

    def _gone(
        self, trials: Trials, h: float, at: Trial, refused: StepRefusedError
    ) -> Hit | Trial | None:
        """The one-sided event that a refused step holds: of the quantities a straight line through
        the opening and the valid step `at` takes to nothing by `h`, the first. A
        trial: no event, but the step to accept on the way to it (`Gone.ahead`)."""
        opening = self._state.watches
        key = self._first_gone(h, at, refused.removed)
        if key is None:
            return None

        def g(c: float) -> float | None:
            found = trials.tried(c)
            return None if found is None else found.watches[key].fraction

        first = (at.h, at.watches[key].fraction)
        try:
            gone = one_sided(g, opening[key].fraction, first, h, self._numbers)
        except LocationFailedError:
            raise location_failed(key) from None
        end = trials.solve(gone.length)
        w = end.watches[key]
        little = w.value is not None and w.value <= self._numbers.leaving_fraction * (w.total or 0)
        solves = self._before + trials.solves
        if not gone.event and not little:
            if gone.ahead is None:
                return None
            self._next = (1.5 * gone.ahead, solves)
            return end
        tau = self._state.reader.location_tolerance(key, self._state.t, h)
        beyond = tuple(map(float, self._beyond(trials, end))) if key[0] == "phase_set" else None
        return Hit(key, gone.length, end.t, tau, solves, beyond=beyond)

    def _first_gone(self, h: float, at: Trial, removed: Sequence[str]) -> Key | None:
        """The quantity, of the slots `removed` if they have names, that a straight line through the
        opening and `at` takes to nothing first, by `h`."""
        opening = self._state.watches
        ahead: list[tuple[float, Key]] = []
        for key, w in at.watches.items():
            named = key[2].removeprefix("-") in removed or not removed
            if w.location != "one_sided" or key not in opening or not named:
                continue
            zero = zero_ahead((0.0, opening[key].fraction), (at.h, w.fraction))
            if zero is not None and zero <= h * (1.0 + self._numbers.c_loc_algebraic):
                ahead.append((zero, key))
        return min(ahead)[1] if ahead else None

    def _edge(self, trials: Trials, at: Trial, refused: float) -> Hit | None:
        """Bisection on "the step can be solved"; the event is the kernel's set just past the last
        valid state, when it is not the held one."""
        numbers, t = self._numbers, self._state.t
        tau = numbers.c_loc_algebraic * (abs(t) + refused)
        low, high = at.h, refused
        while high - low > tau and trials.solves < numbers.max_solves:
            c = 0.5 * (low + high)
            low, high = (c, high) if trials.tried(c) is not None else (low, c)
        last = trials.solve(low)
        points = [(key[1], held) for key, held in self._state.held.items() if key[0] == "phase_set"]
        ahead = self._beyond(trials, last)
        for subject, held in points:
            inputs = self._state.problem.point_inputs(subject, ahead)
            if kernel_set(self._state.problem, subject, inputs) not in (None, held):
                key, state = ("phase_set", subject, "kernel"), tuple(map(float, ahead))
                return Hit(key, low, last.t, tau, trials.solves, inputs, state)
        return None

    def _beyond(self, trials: Trials, last: Trial) -> npt.NDArray[np.float64]:
        """The state a little further than the end of `last`, on the straight line through it and a
        valid trial close before it. A line over the whole step is too far from the path where a
        phase holds little matter: 1e-6 of it is less than the path's curvature."""
        near = trials.before(last, _FURTHER * last.h / 10.0)
        h, x = (0.0, self._state.x) if near is None else (near.h, near.solved.x)
        slope = (last.solved.x - x) / (last.h - h)
        ahead: npt.NDArray[np.float64] = last.solved.x + _FURTHER * last.h * slope
        return ahead

    # -- an opening that is not the step's ---------------------------------------------------------

    def _entering(self, h: float) -> Reopen | None:
        """A component enters (`entering.reopened_by`). A step under error control may be short
        beside what the kernel can see: it looks up to the next stop."""
        state = self._state
        if state.fired.get(("phase_set", "entering")):
            return None
        longest = state.s_stop - state.history[0].s if self._control.by_error else h
        found = reopened_by(state, h, longest)
        if found is None:
            return None
        state.fired["phase_set", "entering"] = 1
        return Reopen("kernel", *found)

    def _rejected(self, refused: StepRefusedError) -> Reopen | None:
        born = self._state.newborn
        gone = {p: () for p, name in born.items() if name in refused.removed}
        return Reopen("rejected", gone) if gone else None

    def _proven(self, found: Found) -> Found:
        """The stability test at the end of the first step in a set that a group prescribed."""
        if found.trial is None:
            return found
        witnessed = self._state.witnessed(found.trial.solved.x)
        if not witnessed:
            return found
        return replace(found, trial=None, reopen=Reopen("kernel", witnessed))


def _length(hit: Hit) -> float:
    return hit.length


def location_failed(key: Key) -> RunEndError:
    """The end of the run where the event of `key`, which acts, has no instant."""
    name = key[1] if key[0] == "event" else f"{key[0]}:{key[1]}"
    return RunEndError(Coded("event_location_failed", {"event": name}))
