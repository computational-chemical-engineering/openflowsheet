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
from collections.abc import Callable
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
    "slot removed", "slot merged", "slot restored",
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


def contracted(size: float, last: float | None) -> bool:
    """Whether a full step of size M below ε_G contracts after one of size `last` (module text)."""
    if last is None or size <= last / 2.0:
        return True
    return 0.5 < last < 1.0 and 1.0 - size >= _SHARE_FOUND * (1.0 - last) * math.exp(last)


@dataclass(slots=True)
class Descent:
    """One descent. `hold`: the iterates before a change of slots may be asked for (4 (b), (c));
    None never asks (the ideal stage)."""

    point: GibbsPoint
    amounts: ConservedAmounts
    controls: Controls
    log: list[Entry]
    stop: float
    hold: int | None = None
    _since: int = field(init=False, default=0)
    _last: float | None = field(init=False, default=None)
    _misses: int = field(init=False, default=0)
    _barred: int = field(init=False, default=0)

    def run(self, ln: Array) -> Landing:
        """Descend from the amounts exp(ln) (made feasible by Π)."""
        state = self.point.look(self.amounts.project(ln))
        self._since = self.controls.newton_run
        convex = True
        for step in range(self.controls.steps):
            state = self._merge(state)
            self._since += 1
            may_ask = self.hold is not None and step >= self.hold
            turn = self._since <= self.controls.newton_run
            tried = False
            if turn:
                k = stiffness(state)
                convex = k is not None
                if k is not None:
                    tried = True
                    got = self._newton(state, newton(self.amounts, state, k), may_ask)
                    if isinstance(got, Landing):
                        return got
                    if got is not None:
                        state = got
                        continue
            self._barred = 0 if convex else self._barred + 1
            if may_ask and self._barred >= self.controls.barred_run:
                return Landing(state, "test", stable=False)
            if not convex and turn and (damped := self._damped(state)) is not None:
                state = damped
                continue
            state, size = self._substitute(state, stretch=tried or not convex)
            if not convex and size <= self.controls.barred_stop:
                return Landing(state, stable=False, accuracy=size)
        raise ReactionEquilibriumNotConvergedError("steps")

    def _merge(self, state: SlotState) -> SlotState:
        while state.slots > 1 and (kept := merged(state, self.controls)) is not None:
            self.log.append(Entry("slot merged", state.gibbs, state.floor))
            state = self.point.look(self.amounts.project(kept))
            self._since, self._last = self.controls.newton_run, None
        return state

    # -- Newton ------------------------------------------------------------------------------

    def _newton(
        self, state: SlotState, step: Direction | None, may_ask: bool
    ) -> Landing | SlotState | None:
        """The Newton step from `state`: a landing, the accepted iterate, or None (refused)."""
        if step is None:
            self.log.append(Entry("newton refused", state.gibbs, state.floor, math.inf))
            return None
        if may_ask and state.slots > 1 and step.own.min() <= -1.0:
            return Landing(state, "leave", int(np.argmin(step.own)))
        if not step.reach < self.controls.refused_reach:
            self.log.append(Entry("newton refused", state.gibbs, state.floor, step.largest))
            return None
        trial, length, good = self._cut(state, step)
        self.log.append(Entry("newton", trial.gibbs, trial.floor, step.largest, length))
        if step.largest <= self.stop:
            return Landing(trial, accuracy=step.largest)
        if length < 1.0:
            self._last = None
        elif not step.fall > state.floor:
            landing = self._unresolved(state, trial, step)
            if landing is not None:
                return landing
            good = contracted(step.largest, self._last)
            self._last = step.largest
            self._misses += not good
            if self._misses > self.controls.misses:
                return self._stalled(state)
        if good:
            return trial
        self.log[-1] = Entry("newton refused", state.gibbs, state.floor, step.largest)
        return None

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

    def _unresolved(self, state: SlotState, trial: SlotState, step: Direction) -> Landing | None:
        """Stop (ii), the floor of the split: the step no longer contracts, it is small where it
        matters (a slot's own part counts by its share of the matter) and the conditions hold."""
        last, controls = self._last, self.controls
        if last is None or contracted(step.largest, last):
            return None
        share = np.abs(step.own) * state.total / state.total.sum()
        accuracy = max(float(share.max()), step.composition)
        small = accuracy <= controls.split_accuracy and last <= controls.split_reach
        if not small or np.abs(step.own).max() > controls.split_reach:
            return None
        if affinity(self.amounts, state) > controls.affinity:
            return None
        return Landing(trial, accuracy=accuracy)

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
        if step is None or not step.reach < self.controls.refused_reach:
            return None
        length = 1.0 / max(1.0, step.reach)
        for _ in range(self.controls.cuts):
            asked = length * step.fall
            if not asked > state.floor:
                return None
            trial = self._at(state, step, length)
            if trial.gibbs <= state.gibbs - self.controls.armijo * asked:
                size = length * step.reach
                self.log.append(Entry("damped", trial.gibbs, trial.floor, size, length))
                return trial
            length /= 4.0
        return None

    # -- substitution ------------------------------------------------------------------------

    def _substitute(self, state: SlotState, stretch: bool) -> tuple[SlotState, float]:
        """(iterate, max|ln n̄/n|): the substitution step, halved until G falls, stretched where
        Newton did not serve."""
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
        self.log.append(Entry("substitution", trial.gibbs, trial.floor, size, length))
        self._since = 0
        return trial, size

    def _stretch(
        self, state: SlotState, trial: SlotState, change: Array, size: float
    ) -> tuple[SlotState, float]:
        """Π(n (n̄/n)^m), m = 2, 4, 8, ..., the last that lowers G by more than ε_G below the one
        before; four at a time, as one property call answers them all."""
        best, length, power = trial, 1.0, 2.0
        along: Callable[[float], Array] = lambda m: self.amounts.project(state.ln + m * change)
        while power * size <= self.controls.stretch:
            powers = [power * 2.0**k for k in range(4)]
            powers = [m for m in powers if m * size <= self.controls.stretch]
            for m, far in zip(powers, self.point.looks([along(m) for m in powers]), strict=True):
                if not far.gibbs < best.gibbs - state.floor:
                    return best, length
                best, length = far, m
            power = 2.0 * powers[-1]
        return best, length
