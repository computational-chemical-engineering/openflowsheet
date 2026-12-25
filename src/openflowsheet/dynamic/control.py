"""Who chooses the length and the order of the next step (`docs/design/TX-design.md` 2.4, 2.6).

The loop asks its control before every attempt, shows it every step that was solved to its full
length, and tells it of every accepted one. A stop nearer than the length, or an event, still ends
the step earlier.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import cached_property
from typing import TYPE_CHECKING, Final, Protocol

from openflowsheet.dynamic.formula import combined, extrapolation

if TYPE_CHECKING:
    import numpy as np
    import numpy.typing as npt

    from openflowsheet.dynamic.corrector import StepRefusedError
    from openflowsheet.dynamic.formula import HistoryRow
    from openflowsheet.dynamic.slope import Slope
    from openflowsheet.dynamic.trials import Trial
    from openflowsheet.dynamic.weights import WeightedNorm

__all__ = [
    "ControlSettings",
    "ErrorControl",
    "Estimates",
    "FixedControl",
    "ImposedControl",
    "NoStepError",
    "Proposal",
    "StepControl",
]


class NoStepError(Exception):
    """The control has no further step: `step_too_short`, `step_limit`, or `balance_row_not_closed`
    with the `row`."""

    def __init__(self, reason: str, row: str | None = None) -> None:
        super().__init__(reason)
        self.reason, self.row = reason, row


@dataclass(frozen=True, slots=True)
class Proposal:
    """The step to try. A refused one is halved down to `smallest`, s."""

    h: float
    order: int
    smallest: float


class StepControl(Protocol):
    """It belongs to one run."""

    #: Whether the history after a restart starts with a slope row (2.5).
    sloped: bool

    def restarted(self, first: HistoryRow, slope: Slope, left: float) -> None:
        """Only of a `sloped` control: the run starts at `first`, `left` before its next stop."""

    def ahead(self, s: float, left: float) -> Proposal:
        """The next attempt from `s`, `left` before the next stop. Raises `NoStepError`."""

    def judge(self, trial: Trial, past: Sequence[HistoryRow]) -> bool:
        """Whether the full step `trial` over the rows `past` is accurate enough. If not, the next
        attempt is another one."""

    def refused(self, why: StepRefusedError) -> bool:
        """Whether the control has another attempt for a step that has no solution. Raises
        `NoStepError`."""

    def accepted(self, trial: Trial, past: Sequence[HistoryRow]) -> None:
        """`trial` is the step that was made over the rows `past`."""


class _Unjudged:
    """A control that takes every step that is solved."""

    sloped = False

    def restarted(self, first: HistoryRow, slope: Slope, left: float) -> None:
        pass

    def judge(self, trial: Trial, past: Sequence[HistoryRow]) -> bool:
        return True

    def refused(self, why: StepRefusedError) -> bool:
        return False


class FixedControl(_Unjudged):
    """F7's harness: one length and one order, without error control."""

    def __init__(self, h: float, order: int, smallest: float) -> None:
        self._step = Proposal(h, order, smallest * h)

    def ahead(self, s: float, left: float) -> Proposal:
        return self._step

    def accepted(self, trial: Trial, past: Sequence[HistoryRow]) -> None:
        pass


class ImposedControl(_Unjudged):
    """The (length, order) of every step is given. A step that is refused is not made shorter: the
    run ends there."""

    def __init__(self, steps: Sequence[tuple[float, int]]) -> None:
        self._steps, self._made = tuple(steps), 0

    def ahead(self, s: float, left: float) -> Proposal:
        if self._made == len(self._steps):
            raise ValueError(f"the {self._made} imposed steps end before the horizon")
        h, order = self._steps[self._made]
        return Proposal(h, order, h)

    def accepted(self, trial: Trial, past: Sequence[HistoryRow]) -> None:
        self._made += 1


# -- the error control of `bdf.variable` -----------------------------------------------------------

#: The highest order of `bdf.variable`.
_HIGHEST: Final = 5
#: The first step: this part of the way to the next stop, or an error of this size.
_FIRST_PART: Final = 1e-3
_FIRST_ERROR: Final = 0.5
#: A length below this part of s, or below the smallest one, is not attempted.
_ULPS: Final = 2.0**-48
_SMALLEST: Final = 1e-300
#: Refusals shorten a step down to this part of its first attempt.
_REFUSED: Final = 2.0**-30
_QUARTER: Final = 0.25
#: Test failures of one step from which on the order is 1.
_FAILURES: Final = 3
#: A balance row that did not close this often, and in more than this part of the accepted steps,
#: ends the run: noise in the row does not go away with shorter steps.
_OPEN: Final = 10
_OPEN_PART: Final = 1.0 / 20.0
#: From this order on a doubling waits for order + 1 steps after the last one (section 3,
#: "Rounding").
_WAITS: Final = 3


class Estimates:
    """The error estimates of the solved step `trial` over the rows `past`, newest first. With
    D_m = x_new less the polynomial through the newest m past rows at s_new,

        error = M |D_{k+1}|,  M = max(alpha_{k+1}, |alpha_{k+1} + sum_{i<=k} alpha_i - gamma_k|)
        term(j) = (j+1) sigma_{j+1} |D_{j+1}|,  sigma_{j+1} = j! prod_{i<=j+1} alpha_i,  j <= k
        term(k+1) = |D_{k+2}|

    alpha_i = h / (s_new - s_{i-1}), k the order of the trial."""

    def __init__(self, trial: Trial, past: Sequence[HistoryRow], norm: WeightedNorm) -> None:
        self._trial, self._past, self._norm = trial, past, norm
        self.order = trial.formula.order
        self._h = trial.formula.h
        self._ages = [past[0].s - row.s for row in past]
        self._alpha = [self._h / (self._h + age) for age in self._ages]
        self._weights = norm.weights(past[0].x)
        self._sizes: dict[int, float] = {}

    def difference(self, m: int) -> npt.NDArray[np.float64]:
        """D_m."""
        line = combined(extrapolation(self._h, self._ages[:m]), [row.x for row in self._past])
        return self._trial.solved.x - line

    def size(self, m: int) -> float:
        """|D_m|."""
        if m not in self._sizes:
            self._sizes[m] = self._norm.size(self.difference(m), self._weights)
        return self._sizes[m]

    @property
    def factor(self) -> float:
        """M."""
        k, alpha = self.order, self._alpha
        leading = sum(1.0 / j for j in range(1, k + 1))
        return max(alpha[k], abs(alpha[k] + sum(alpha[:k]) - leading))

    @cached_property
    def error(self) -> float:
        return self.factor * self.size(self.order + 1)

    def term(self, j: int) -> float:
        if j > self.order:
            return self.size(j + 1)
        sigma = math.factorial(j) * math.prod(self._alpha[: j + 1])
        return (j + 1) * sigma * self.size(j + 1)

    @cached_property
    def lower(self) -> bool:
        """Whether the order below is indicated, whatever the test says."""
        k = self.order
        if k == 1:
            return False
        if k == 2:  # noqa: PLR2004 - the order at which only one lower one can be compared
            return self.term(1) <= 0.5 * self.term(2)
        return max(self.term(k - 1), self.term(k - 2)) <= self.term(k)

    def growth(self, order: int) -> float:
        """The factor by which the length may grow at `order`, with its margin of 2 in the error."""
        error = self.term(order) / (order + 1)
        return float((2.0 * error + 1e-4) ** (-1.0 / (order + 1)))

    def next_order(self, raising: bool) -> int:
        """The order after this accepted step; a higher one only when `raising` allows it."""
        k = self.order
        if self.lower:
            return k - 1
        if not raising or len(self._past) < k + 2:
            return k
        here, above = self.term(k), self.term(k + 1)
        if k == 1:
            return 2 if above < 0.5 * here else 1
        if self.term(k - 1) <= min(here, above):
            return k - 1
        return k + 1 if above < here else k


@dataclass(frozen=True, slots=True)
class ControlSettings:
    """`h_initial`: the first length after every restart, else the control's own."""

    norm: WeightedNorm
    max_order: int = _HIGHEST
    h_max: float = math.inf
    h_initial: float | None = None
    max_steps: int = 100_000


@dataclass
class ErrorControl:
    """Order and length by the estimated error (2.4). What a run carries from step to step is here;
    `restarted` sets it back.

    The starting phase raises the order and doubles the length at every step until the first test
    failure, the first lowering or the highest order. A step that has no solution does not end it.
    """

    settings: ControlSettings
    h: float = 0.0
    order: int = 1
    starting: bool = True
    #: Steps in a row with one order and length, and which.
    equal: int = 0
    _last: tuple[int, float] = (0, 0.0)
    #: Steps since the last doubling after the restart; without one there is nothing to wait for.
    undoubled: int = _HIGHEST
    #: Failed tests of the present step, and the length of its first attempt.
    failures: int = 0
    _first: float | None = None
    steps: int = 0
    rejected: int = 0
    unsolved: int = 0
    #: Refusals `balance_row_not_closed` by row.
    open_rows: Counter[str] = field(default_factory=Counter)
    #: The smallest h/s of any attempt with s > 0.
    shortest: float = math.inf
    _judged: tuple[Trial, Estimates] | None = field(default=None, repr=False)

    sloped = True

    def restarted(self, first: HistoryRow, slope: Slope, left: float) -> None:
        norm = self.settings.norm
        size = norm.size(slope.x, norm.weights(first.x))
        own = _FIRST_PART * left
        if size * own > _FIRST_ERROR:
            own = _FIRST_ERROR / size
        self.h = min(self.settings.h_initial or own, self.settings.h_max)
        self.order, self.starting = 1, True
        self.equal, self._last, self.undoubled = 0, (0, 0.0), _HIGHEST
        self.failures, self._first = 0, None

    def ahead(self, s: float, left: float) -> Proposal:
        """A stop within the length is met; one within twice the length is met in two steps."""
        if self.steps >= self.settings.max_steps:
            raise NoStepError("step_limit")
        h = min(self.h, left)
        if h < left < 2.0 * h:
            h = 0.5 * left
        if h < max(_ULPS * s, _SMALLEST):
            raise NoStepError("step_too_short")
        if s > 0.0:
            self.shortest = min(self.shortest, h / s)
        if self._first is None:
            self._first = h
        self.h = h
        return Proposal(h, self.order, _REFUSED * self._first)

    def judge(self, trial: Trial, past: Sequence[HistoryRow]) -> bool:
        found = Estimates(trial, past, self.settings.norm)
        if found.error <= 1.0:
            self._judged = (trial, found)
            return True
        self.rejected += 1
        self.failures += 1
        self.starting = False
        if self.failures >= _FAILURES:
            self.order, self.h = 1, _QUARTER * trial.h
            return False
        k = found.order
        self.order = k - 1 if found.lower else k
        part = 0.9 * found.growth(self.order) if self.failures == 1 else _QUARTER
        self.h = trial.h * min(max(part, _QUARTER), 0.9)
        return False

    def refused(self, why: StepRefusedError) -> bool:
        """A step whose corrector does not end is tried at a quarter of its length, at its order. A
        refused evaluation is the search's: it may hold an event."""
        assert self._first is not None
        if why.reason == "balance_row_not_closed":
            self.open_rows[why.message] += 1
            count = self.open_rows[why.message]
            if count >= _OPEN and count > _OPEN_PART * self.steps:
                raise NoStepError(why.reason, why.message)
        shorter = _QUARTER * self.h
        if why.reason in ("domain", "below_bound") or shorter < _REFUSED * self._first:
            return False
        self.unsolved += 1
        self.h = shorter
        return True

    def accepted(self, trial: Trial, past: Sequence[HistoryRow]) -> None:
        known, self._judged = self._judged, None
        if known is not None and known[0] is trial:
            found = known[1]
        else:  # it ends at an event, or a longer one had no solution
            found = Estimates(trial, past, self.settings.norm)
        k = found.order
        self.steps += 1
        self.undoubled += 1
        self.equal = self.equal + 1 if self._last == (k, trial.h) else 1
        self._last = (k, trial.h)
        self.failures, self._first = 0, None
        self.starting = self.starting and not found.lower and k < self.settings.max_order
        if self.starting:
            self.order, self.h, self.undoubled = k + 1, 2.0 * trial.h, 0
        else:
            raising = k < self.settings.max_order and self.equal >= k + 1
            self.order = found.next_order(raising)
            self.h = trial.h * self._change(found.growth(self.order))
        self.h = min(self.h, self.settings.h_max)

    def _change(self, growth: float) -> float:
        """The factor on the length for a permitted `growth`: 2, 1, or 0.5 to 0.9."""
        if growth >= 2.0:  # noqa: PLR2004 - a length is kept or doubled, nothing between
            if self.order >= _WAITS and self.undoubled <= self.order:
                return 1.0
            self.undoubled = 0
            return 2.0
        return 1.0 if growth > 1.0 else min(max(growth, 0.5), 0.9)
