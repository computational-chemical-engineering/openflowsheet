"""The descent at a fixed number of slots (X13-spec section 2.4, steps 3 and 4).

Every iterate satisfies the balances and G/RT is the merit function. An iterate takes the Newton
step where every K_p has a Cholesky factor and G accepts it, the damped step where Newton is barred,
and the substitution step otherwise and at least at every eleventh step.

**One rule differs from the oracle's text** (`docs/X13_DECISIONS.md`, X13-WO2-SHRINK). Below ε_G a
full step must halve M. A slot that shall shrink to the share 1 − M of itself is moved by e^{−M}, so
the next step finds the share (1 − M) e^M, and its M is above half the last one for M > 0.64. On a
bubble point the steps fall below ε_G while M is still there: the halving test then refuses a
sequence that converges quadratically (set S7). A step that finds this share also contracts.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Final, Literal

import numpy as np

from openflowsheet.methods.phase_model import Array
from openflowsheet.reaction.conserved import ConservedAmounts
from openflowsheet.reaction.controls import Controls, ReactionEquilibriumNotConvergedError
from openflowsheet.reaction.slots import merged
from openflowsheet.reaction.state import GibbsPoint, SlotState
from openflowsheet.reaction.steps import (
    Direction,
    affinity,
    moved,
    newton,
    stiffness,
    substitution,
)

type Kind = Literal[
    "substitution", "newton", "newton refused", "damped", "stage", "slot opened", "slot replaced",
    "slot removed", "slot merged", "slot restored", "joint",
]  # fmt: skip

#: How much of a shrinking slot's expected share a step must find: the compositions move with it.
_SHARE_FOUND: Final = 0.9


@dataclass(frozen=True, slots=True)
class Entry:
    """One line of a solve's log: what was done, G/RT and ε_G after it, M and the step length."""

    kind: Kind
    gibbs: float
    floor: float
    size: float = 0.0
    length: float = 0.0

    @property
    def is_step(self) -> bool:
        return not self.kind.startswith(("slot", "stage"))


@dataclass(frozen=True, slots=True)
class Landing:
    """Where a descent ended. `ask`: "none" converged; "leave" Newton empties the slot `slot`;
    "stalled" the steps no longer contract at several slots, `slot` the least of them; "test" some
    K_p stayed indefinite. `stable`: every K_p had a Cholesky factor."""

    state: SlotState
    ask: Literal["none", "leave", "stalled", "test"] = "none"
    slot: int = -1
    stable: bool = True
    accuracy: float = math.nan


@dataclass(slots=True)
class Newcomer:
    """The slot opened last: the witness W and G/RT at its opening, where it is, and the steps
    since. Its first amount is a guess, so it does not leave for being small in the first ones."""

    composition: Array
    gibbs: float
    place: int
    age: int = 0


@dataclass(slots=True)
class Course:
    """What the descents of one solve share. `reach`: the m from which a Newton or damped step is
    refused. `faded`: the newcomers that left below τ_β, a phase too small to be one."""

    reach: float
    log: list[Entry] = field(default_factory=list)
    newcomer: Newcomer | None = None
    faded: tuple[Newcomer, ...] = ()

    @property
    def taken(self) -> int:
        """The steps so far; a refused Newton step and the one taken in its place are one."""
        return sum(entry.is_step and entry.kind != "newton refused" for entry in self.log)

    def unopened(self, state: SlotState) -> list[Array]:
        """The witnesses that stay unopened at `state`: G/RT is still that of their opening."""
        near = (one for one in self.faded if abs(state.gibbs - one.gibbs) <= state.floor)
        return [one.composition for one in near]

    def spared(self, controls: Controls) -> int | None:
        """The place of the slot that may be small."""
        new = self.newcomer
        return new.place if new is not None and new.age < controls.spared_steps else None

    def moved(self, places: list[int | None], small: bool) -> None:
        """The slots are now those that were at `places`. `small`: what left was below τ_β."""
        new = self.newcomer
        if new is None:
            return
        if new.place in places:
            new.place = places.index(new.place)
            return
        self.newcomer = None
        if small:
            self.faded = (*self.faded, new)


def contracted(size: float, last: float) -> bool:
    """Whether a full step of size M below ε_G contracts after one of size `last` (module text)."""
    if size <= last / 2.0:
        return True
    return 0.5 < last < 1.0 and 1.0 - size >= _SHARE_FOUND * (1.0 - last) * math.exp(last)


@dataclass(slots=True)
class Descent:
    """One descent. `hold`: the iterates before a change of slots may be asked for (4 (b), (c));
    None never asks (the ideal stage)."""

    point: GibbsPoint
    amounts: ConservedAmounts
    controls: Controls
    course: Course
    stop: float
    hold: int | None = None
    _since: int = field(init=False, default=0)
    _last: float | None = field(init=False, default=None)
    _misses: int = field(init=False, default=0)
    _barred: int = field(init=False, default=0)
    #: Every K_p had a Cholesky factor where that was last asked.
    _convex: bool = field(init=False, default=True)

    def run(self, ln: Array) -> Landing:
        """Descend from the amounts exp(ln) (made feasible by Π)."""
        state = self.point.look(self.amounts.project(ln))
        self._since = self.controls.newton_run
        for step in range(self.controls.steps - self.course.taken):
            got = self._iterate(self._merge(state), self.hold is not None and step >= self.hold)
            if isinstance(got, Landing):
                return got
            state = got
            if self.course.newcomer is not None:
                self.course.newcomer.age += 1
        raise ReactionEquilibriumNotConvergedError("steps")

    def _iterate(self, state: SlotState, may_ask: bool) -> Landing | SlotState:
        """One iterate: Newton, else the damped step where Newton is barred, else substitution.
        `may_ask`: a change of slots may be asked for."""
        self._since += 1
        turn = self._since <= self.controls.newton_run
        k = stiffness(state) if turn else None
        if turn:
            self._convex = k is not None
        if k is not None:
            got = self._newton(state, newton(self.amounts, state, k), may_ask)
            if got is not None:
                return got
        self._barred = 0 if self._convex else self._barred + 1
        if may_ask and self._barred >= self.controls.barred_run:
            return Landing(state, "test", stable=False)
        if turn and not self._convex and (damped := self._damped(state)) is not None:
            return damped
        return self._substitute(state, stretch=turn or not self._convex)

    def _merge(self, state: SlotState) -> SlotState:
        """Step 4 (a). Nothing of an earlier iterate holds for the slots that stay: not the last M,
        not whether every K_p has a Cholesky factor, not the reach of a restored state."""
        course = self.course
        while state.slots > 1:
            kept = merged(state, self.controls, course.spared(self.controls))
            if kept is None:
                break
            ln, places = kept
            self._log(Entry("slot merged", state.gibbs, state.floor))
            course.moved(places, small=None not in places)
            course.reach = self.controls.refused_reach
            state = self.point.look(self.amounts.project(ln))
            self._since, self._last, self._convex = self.controls.newton_run, None, True
        return state

    def _log(self, entry: Entry) -> None:
        self.course.log.append(entry)

    # -- Newton ------------------------------------------------------------------------------

    def _newton(
        self, state: SlotState, step: Direction | None, may_ask: bool
    ) -> Landing | SlotState | None:
        """The Newton step from `state`: a landing, the accepted iterate, or None (refused)."""
        if step is None:
            self._refused(state, math.inf)
            return None
        if may_ask and state.slots > 1 and step.own.min() <= -1.0:
            return Landing(state, "leave", int(np.argmin(step.own)))
        if not step.reach < self.course.reach:
            self._refused(state, step.largest)
            return None
        trial, length, good = self._cut(state, step)
        if step.largest <= self.stop:
            self._accepted(trial, step, length)
            return Landing(trial, accuracy=step.largest)
        if length < 1.0:
            self._last = None
        elif not step.fall > state.floor:
            return self._unresolved(state, trial, step)
        if good:
            return self._accepted(trial, step, length)
        self._refused(state, step.largest)
        return None

    def _accepted(self, trial: SlotState, step: Direction, length: float) -> SlotState:
        self._log(Entry("newton", trial.gibbs, trial.floor, step.largest, length))
        return trial

    def _refused(self, state: SlotState, size: float) -> None:
        self._log(Entry("newton refused", state.gibbs, state.floor, size))

    def _unresolved(
        self, state: SlotState, trial: SlotState, step: Direction
    ) -> Landing | SlotState | None:
        """A full step below ε_G is judged by its size: it contracts, or the state is at the floor
        of the split (stop (ii)), or it is a miss."""
        last, self._last = self._last, step.largest
        if last is None or contracted(step.largest, last):
            return self._accepted(trial, step, 1.0)
        accuracy = self._floor_of_split(state, step, last)
        if accuracy is not None:
            self._accepted(trial, step, 1.0)
            return Landing(trial, accuracy=accuracy)
        self._refused(state, step.largest)
        self._misses += 1
        return self._stalled(state) if self._misses > self.controls.misses else None

    def _cut(self, state: SlotState, step: Direction) -> tuple[SlotState, float, bool]:
        """(iterate, step length, whether G accepts it): cut to a reach of 1, then by 4."""

        def accepts(trial: SlotState, length: float) -> bool:
            asked = length * step.fall
            least = self.controls.armijo * asked if asked > state.floor else 0.0
            return trial.gibbs <= state.gibbs - least + state.floor

        length = 1.0 / max(1.0, step.reach)
        for cut in range(self.controls.cuts):
            trial = self._at(state, step, length)
            good = accepts(trial, length)
            if good or not step.fall > state.floor or cut == self.controls.cuts - 1:
                break
            length /= 4.0
        return trial, length, good

    def _at(self, state: SlotState, step: Direction, length: float) -> SlotState:
        return self.point.look(self.amounts.project(moved(state, step, length)))

    def _floor_of_split(self, state: SlotState, step: Direction, last: float) -> float | None:
        """Stop (ii): σ when the step is small where it matters (a slot's own part counts by its
        share of the matter) and the conditions hold at `state`; else None."""
        controls = self.controls
        share = np.abs(step.own) * state.total / state.total.sum()
        accuracy = max(float(share.max()), step.composition)
        small = accuracy <= controls.split_accuracy and last <= controls.split_reach
        if not small or np.abs(step.own).max() > controls.split_reach:
            return None
        return accuracy if affinity(self.amounts, state) <= controls.affinity else None

    def _stalled(self, state: SlotState) -> Landing:
        if state.slots == 1 or self.hold is None:
            raise ReactionEquilibriumNotConvergedError("newton")
        return Landing(state, "stalled", int(np.argmin(state.total)))

    def _damped(self, state: SlotState) -> SlotState | None:
        """The step where Newton is barred: (2.2) with αΦ, α the first share at which every K_p has
        a Cholesky factor; None when it is refused."""
        for share in self.controls.damped_shares:
            if (k := stiffness(state, share)) is not None:
                step = newton(self.amounts, state, k, share)
                break
        else:
            return None
        if step is None or not step.reach < self.course.reach:
            return None
        length = 1.0 / max(1.0, step.reach)
        for _ in range(self.controls.cuts):
            asked = length * step.fall
            if not asked > state.floor:
                return None
            trial = self._at(state, step, length)
            if trial.gibbs <= state.gibbs - self.controls.armijo * asked:
                size = length * step.reach
                self._log(Entry("damped", trial.gibbs, trial.floor, size, length))
                return trial
            length /= 4.0
        return None

    # -- substitution ------------------------------------------------------------------------

    def _substitute(self, state: SlotState, stretch: bool) -> Landing | SlotState:
        """The substitution step, halved until G falls, stretched where Newton did not serve; a
        landing where Newton is barred and the step is at rest (stop (iii))."""
        ln, gain = substitution(self.amounts, state)
        change = ln - state.ln
        size, length = float(np.abs(change).max()), 1.0
        trial = self.point.look(ln)
        while trial.gibbs > state.gibbs - self.controls.armijo * length * gain + state.floor:
            length /= 2.0
            if length < self.controls.shortest:
                raise ReactionEquilibriumNotConvergedError("substitution")
            part = np.logaddexp(math.log1p(-length) + state.ln, math.log(length) + ln)
            trial = self.point.look(part)
        if length == 1.0 and stretch and 0.0 < size <= self.controls.stretch / 2.0:
            trial, length = self._stretch(state, trial, change, size)
        self._log(Entry("substitution", trial.gibbs, trial.floor, size, length))
        self._since = 0
        if not self._convex and size <= self.controls.barred_stop:
            return Landing(trial, stable=False, accuracy=size)
        return trial

    def _stretch(
        self, state: SlotState, trial: SlotState, change: Array, size: float
    ) -> tuple[SlotState, float]:
        """Π(n (n̄/n)^m), m = 2, 4, 8, ..., the last that lowers G by more than ε_G below the one
        before; four at a time, as one property call answers them all."""
        best, length, power = trial, 1.0, 2.0
        while power * size <= self.controls.stretch:
            powers = [power * 2.0**k for k in range(4)]
            powers = [m for m in powers if m * size <= self.controls.stretch]
            along = [self.amounts.project(state.ln + m * change) for m in powers]
            for m, far in zip(powers, self.point.looks(along), strict=True):
                if not far.gibbs < best.gibbs - state.floor:
                    return best, length
                best, length = far, m
            power = 2.0 * powers[-1]
        return best, length
