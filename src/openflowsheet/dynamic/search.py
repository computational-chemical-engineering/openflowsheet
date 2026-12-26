"""One step from an accepted state: the normal length, or where the first event is (design note
F7-refresh 3.2; `docs/derivations/F7-rulings.md` R2, "Two events in one step").

`StepSearch.step` solves the full step and reads the watch functions at its end. Each one that is
past its band is located on its own; the step to the earliest is solved and checked like any step,
and what is at most tau_ev later belongs to the same group. A refused step is one of:

- an amount below zero: at order above 1 repeated at order 1 (`docs/derivations/F7-absent.md`,
  section 3, rule 2);
- the end of something: halved until a step is valid, then the one-sided location of the slot or of
  the volume's contents that a straight line takes to nothing within the step;
- a boundary that no function sees (a method that refuses past it): bisection on "the step can be
  solved", and the kernel names the set just past it;
- a component that enters phases that do not hold it: the point is opened again first (Q-AB-4);
- else a step that is too long, and the longest halving that is valid stands. Below the smallest
  length the run ends `time_step_refused`.

The control judges the full step before its functions are read. Behind a refused one there is no
complete step, so it judges the longest valid trial that is made of it. A step that ends at an event
inside a step that has passed is not judged again: it is shorter, at the same order and history.

A solved step without an event whose end holds an outlet's flow on 0 against its law is taken to
where that flow turns round (R-1264); the run ends there.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Final, Literal

from openflowsheet.compile.spec import DomainError
from openflowsheet.dynamic.corrector import Corrector, Solved, StepRefusedError
from openflowsheet.dynamic.location import (
    LocationFailedError,
    Memory,
    one_sided,
    two_sided,
    zero_ahead,
)
from openflowsheet.dynamic.run_state import RunEndError, RunState
from openflowsheet.dynamic.slope import rates_at
from openflowsheet.dynamic.start import entered
from openflowsheet.dynamic.trials import Trial, Trials
from openflowsheet.phase.types import FlashError
from openflowsheet.registry.tokens import Coded
from openflowsheet.units_v2 import controller

if TYPE_CHECKING:
    import numpy as np
    import numpy.typing as npt

    from openflowsheet.dynamic.control import StepControl
    from openflowsheet.dynamic.formula import Integrator
    from openflowsheet.dynamic.reader import Key
    from openflowsheet.dynamic.watch import Watch
    from openflowsheet.orchestrator.dynamic_policy import Locator

__all__ = ["Found", "Hit", "Reopen", "StepSearch", "Unlocated"]


#: "Just past" a boundary: this part of the step further on.
_FURTHER: Final = 1e-3
#: From one length at which the kernel is asked for what enters to the next.
_LONGER: Final = 10.0
#: The functions whose zero is an event by itself; an implied set ends where a solve is refused
#: (FINDING F7-WO6d-A).
_DECLARED: Final = ("event", controller.COORDINATE)


@dataclass(frozen=True, slots=True)
class Hit:
    """A located event: its function, the step length and time of its instant, the location's
    tolerance and solves (the full step counted), and for a phase set that only the kernel can name
    the point's inputs just past the boundary. `beyond` is the whole state there, for a set that
    does not evaluate at the event itself: the next step starts its iteration from it."""

    key: Key
    length: float
    t: float
    tau: float
    solves: int
    past: tuple[float, ...] | None = None
    beyond: tuple[float, ...] | None = None
    #: Not where the steps just short of it have no solution: it may have been anywhere before.
    located: bool = True


@dataclass(frozen=True, slots=True)
class Unlocated:
    """An event of which only this is known: it is between two times, the last solved state before
    it and the first past it. Directly after a restart the shortest steps may have no solution."""

    key: Key
    after: float
    until: float


@dataclass(frozen=True, slots=True)
class Reopen:
    """The opening at the start of the step is not the step's. `kernel`: a stability test at the end
    of the first step in a prescribed set has a witness, or a component enters: each point opens by
    its flash at the given inputs. `rejected`: a seeded slot is gone at the step's end; its point
    goes back to the set before. `beyond`: the state that a component's entry gives, from which the
    step's iteration starts, since the new set does not evaluate without that component."""

    why: Literal["kernel", "rejected"]
    points: Mapping[str, tuple[float, ...]]
    beyond: tuple[float, ...] | None = None


@dataclass(frozen=True)
class Found:
    #: `None` when no step was made: the point is opened again (`reopen`), or without one the
    #: control has another attempt.
    trial: Trial | None
    solves: int
    hits: tuple[Hit, ...] = ()
    #: Located events without an action: recorded, and the step stands.
    recorded: tuple[Hit, ...] = ()
    #: Those of them that have no instant.
    unlocated: tuple[Unlocated, ...] = ()
    near_threshold: bool = False
    reopen: Reopen | None = None
    #: The outlet amount whose flow turns round at the end of `trial`.
    turned: str | None = None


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
            try:
                full = trials.solve(h, end)
                if self._control.judge(full, trials.history):
                    found = self._with_events(trials, full, ())
                else:
                    found = Found(None, trials.solves)
                break
            except StepRefusedError as refused:
                if refused.reason == "below_bound" and trials.order_made > 1:
                    order, solves = 1, solves + trials.solves
                    continue
                found = self._refused(trials, h, refused, smallest)
                break
        found = self._turned(trials, self._proven(found))
        return replace(found, solves=solves + trials.solves)

    def _turned(self, trials: Trials, found: Found) -> Found:
        """`found`, or the step to the first reversal of an outlet's flow in it. The corrector gives
        that flow with its sign: the amount less what its row still asks for on the bound."""
        trial, name = found.trial, None
        if trial is None or found.hits:
            return found
        for column in self._state.outlets:  # each location leaves only what turns round earlier
            if column in trial.solved.reversed:
                trial, name = self._reversal(trials, trial, column), column
        if name is None:
            return found
        recorded = tuple(hit for hit in found.recorded if hit.length <= trial.h)
        return replace(found, trial=trial, recorded=recorded, turned=name)

    def _reversal(self, trials: Trials, trial: Trial, name: str) -> Trial:
        """The step to the instant at which the flow of the outlet amount `name` is 0."""
        problem, t = self._state.problem, self._state.t
        at, scale = problem.variable_ids.index(name), problem.scaling.column[name]

        def signed(solved: Solved) -> float:
            return float(solved.x[at] / scale - dict(solved.held_back).get(name, 0.0))

        def g(c: float) -> float | None:
            tried = trials.tried(c)
            return None if tried is None else signed(tried.solved)

        tau = self._numbers.c_loc_algebraic * (abs(t) + trial.h)
        ends = (float(self._state.x[at]) / scale, signed(trial.solved))
        try:
            length, _ = two_sided(g, ends, trial.h, tau, self._numbers)
        except LocationFailedError:
            raise _failed(("outlet_flow_reversal", *self._state.outlets[name])) from None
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
        )

    # -- events at the end of a step that is solved ------------------------------------------------

    def _with_events(self, trials: Trials, trial: Trial, known: Sequence[Hit]) -> Found:
        """The step to the earliest of the events up to the end of `trial`, `known` among them."""
        hits = [*known, *(self._locate(trials, key, trial) for key in self._past(trial, known))]
        while True:
            acting = [hit for hit in hits if self._acts(hit.key) and hit.located]
            at, group = self._earliest(trials, trial, acting)
            self._all_located(hits, at)
            taken = [*group, *(hit for hit in hits if not self._acts(hit.key))]
            missed = [key for key in self._past(at, taken)]
            if not missed or not group:
                break
            hits += [self._locate(trials, key, at) for key in missed]
        near = bool(group) and self._near(acting, min(group, key=_length))
        noted = [h for h in hits if not self._acts(h.key) and h.length <= at.h]
        recorded = tuple(h for h in noted if h.located)
        unlocated = tuple(self._between(trials, h.key) for h in noted if not h.located)
        return Found(at, trials.solves, tuple(group), recorded, unlocated, near)

    def _all_located(self, hits: Sequence[Hit], at: Trial) -> None:
        """Ends the run where an event that acts is past at the end of the step `at` and has no
        instant."""
        for hit in hits:
            if self._acts(hit.key) and not hit.located and self._is_past(at, hit.key):
                raise _failed(hit.key)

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
        return self._memory(key, w).past(w.value)

    def _memory(self, key: Key, w: Watch) -> Memory:
        """A function without a value at the opening counts as in its band there."""
        assert w.band is not None
        return self._state.memory.get(key) or Memory.first(0.0, w.band)

    def _locate(self, trials: Trials, key: Key, trial: Trial) -> Hit:
        """The event of `key`, past its level at the end of `trial`."""
        w = trial.watches[key]
        t = self._state.t
        tau = self._state.reader.location_tolerance(key, t, trial.h)
        banded = w.band is not None and w.value is not None
        level = self._memory(key, w).level if banded else 0.0

        def value(at: Watch) -> float:
            return at.value + level if at.value is not None and banded else float(at.holds) - 0.5

        def g(c: float) -> float | None:
            found = trials.tried(c)
            return None if found is None or key not in found.watches else value(found.watches[key])

        opening = self._state.watches.get(key)
        ends = (value(opening) if opening is not None else level, value(w))
        try:
            length, solves = two_sided(g, ends, trial.h, tau, self._numbers, secants=banded)
        except LocationFailedError:
            raise _failed(key) from None
        at = trials.solve(length)
        past = None
        if key[0] == "phase_set" and not banded:
            past = self._state.problem.point_inputs(key[1], at.solved.x)
        located = key[0] not in _DECLARED or not trials.refused_below(length)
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
            at = trials.tried(c)
        self._relaid(trials, c)
        if not self._control.judge(at, trials.history):
            return Found(None, trials.solves)
        end, known = self._held_event(trials, h, at, c, refused)
        if end is not at:
            self._relaid(trials, end.h)
            if not self._control.judge(end, trials.history):
                self._next = None
                return Found(None, trials.solves)
        return self._with_events(trials, end, known)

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
            raise _failed(key) from None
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
            if self._kernel(subject, inputs) not in (None, held):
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

    def _kernel(self, point: str, inputs: tuple[float, ...]) -> Any:
        try:
            return self._state.problem.model.discover(point, inputs).signature
        except (DomainError, FlashError):
            return None

    # -- an opening that is not the step's ---------------------------------------------------------

    def _entering(self, h: float) -> Reopen | None:
        """Q-AB-4: the points over held amounts that a component absent from them enters, where the
        flash with that amount answers another set than the held one. A step under error control
        may be so short that what enters is below the flash's reach: the kernel is then asked
        further on too, up to the next stop."""
        state = self._state
        if state.fired.get(("phase_set", "entering")):
            return None
        pairs = state.spec.differential_map
        rates = rates_at(state.problem, pairs, state.x)
        if rates is None:  # a set that opened at this instant need not evaluate at its state
            return None
        longest = state.s_stop - state.history[0].s if self._control.looks_ahead else h
        while True:
            ahead, names = entered(state, rates, h)
            points = self._other_sets(names, ahead)
            if points:
                state.fired["phase_set", "entering"] = 1
                return Reopen("kernel", points, tuple(map(float, ahead)))
            if not names or h >= longest:
                return None
            h = min(_LONGER * h, longest)

    def _other_sets(
        self, names: Collection[str], ahead: npt.NDArray[np.float64]
    ) -> dict[str, tuple[float, ...]]:
        """The points over one of the amounts `names` whose flash at `ahead` answers another set
        than the held one, with their inputs there."""
        state, points = self._state, {}
        for (coordinate, subject), held in state.held.items():
            if coordinate != "phase_set":
                continue
            if set(names).isdisjoint(state.problem.compiled.points[subject].amounts):
                continue
            inputs = state.problem.point_inputs(subject, ahead)
            if self._kernel(subject, inputs) not in (None, held):
                points[subject] = inputs
        return points

    def _rejected(self, refused: StepRefusedError) -> Reopen | None:
        born = self._state.newborn
        gone = {p: () for p, name in born.items() if name in refused.removed}
        return Reopen("rejected", gone) if gone else None

    def _proven(self, found: Found) -> Found:
        """The stability test at the end of the first step in a set that a group prescribed."""
        if found.trial is None:
            return found
        witnessed = {}
        for point in sorted(self._state.unproven):
            inputs = self._state.problem.point_inputs(point, found.trial.solved.x)
            if self._state.problem.model.stability(point, inputs).witness is not None:
                witnessed[point] = inputs
        if not witnessed:
            return found
        return replace(found, trial=None, reopen=Reopen("kernel", witnessed))


def _length(hit: Hit) -> float:
    return hit.length


def _failed(key: Key) -> RunEndError:
    name = key[1] if key[0] == "event" else f"{key[0]}:{key[1]}"
    return RunEndError(Coded("event_location_failed", {"event": name}))
