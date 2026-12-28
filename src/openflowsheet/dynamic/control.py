"""Who chooses the length and the order of the next step (`docs/design/TX-design.md` 2.4, 2.6).

The loop asks its control before every attempt, shows it every step that was solved to its full
length, and tells it of every accepted one. A stop nearer than the length, or an event, still ends
the step earlier.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from functools import cached_property
from typing import TYPE_CHECKING, Final, Protocol

from openflowsheet.dynamic.formula import combined, extrapolation

if TYPE_CHECKING:
    import numpy as np
    import numpy.typing as npt

    from openflowsheet.dynamic.corrector import StepRefusedError
    from openflowsheet.dynamic.decisions import DecisionLog
    from openflowsheet.dynamic.formula import HistoryRow
    from openflowsheet.dynamic.slope import Slope
    from openflowsheet.dynamic.trials import Trial
    from openflowsheet.dynamic.weights import WeightedNorm
    from openflowsheet.orchestrator.dynamic_policy import StepNumbers

__all__ = [
    "ControlSettings",
    "ErrorControl",
    "Estimates",
    "FixedControl",
    "Imposed",
    "ImposedControl",
    "NoStepError",
    "Proposal",
    "StepControl",
]


#: The refusals of a balance row that does not close, in a checkpoint: this and the row.
_OPEN_ROW: Final = "balance_row_not_closed:"
#: The other names of `ErrorControl.memory`.
_INTS: Final = {
    "order",
    "steps_at_this_order_and_h",
    "starting",
    "accepted",
    "rejected",
    "unsolved",
    "steps_since_doubling",
}
_FLOATS: Final = {"h_next", "h_last", "shortest_part"}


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

    #: Whether it chooses the lengths by the error: the first ones are then short beside what a user
    #: would call a step.
    by_error: bool

    def ahead(self, s: float, left: float) -> Proposal:
        """The next attempt from `s`, `left` before the next stop. Raises `NoStepError`."""

    def too_short(self, s: float) -> float:
        """No length below this one is attempted from `s`: a run that asks for one ends
        `step_too_short` (TX-design 2.4)."""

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

    by_error = False

    def too_short(self, s: float) -> float:
        return 0.0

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


@dataclass(frozen=True, slots=True)
class Imposed:
    """A recorded attempt that gave a step or another opening: its length and the least part of it,
    and the length of the start step before it."""

    h: float
    order: int
    smallest: float
    start: float | None = None


class ImposedControl(_Unjudged):
    """Every step is given. Of (length, order) one that is refused is not made shorter: the run ends
    there. `Imposed` attempts of a run with error control, with the `settings` of that one, repeat
    it: its start steps are made at their lengths, and nothing is tested."""

    def __init__(
        self,
        steps: Sequence[tuple[float, int] | Imposed],
        settings: ControlSettings | None = None,
        log: DecisionLog | None = None,
    ) -> None:
        self._steps = [
            step if isinstance(step, Imposed) else Imposed(*step, smallest=step[0])
            for step in steps
        ]
        self._made, self.settings, self.log = 0, settings, log
        self.by_error = settings is not None

    @property
    def next(self) -> Imposed:
        if self._made < len(self._steps):
            return self._steps[self._made]
        if self.settings is not None:
            raise NoStepError("recorded_steps_end")
        raise ValueError(f"the {self._made} imposed steps end before the horizon")

    def ahead(self, s: float, left: float) -> Proposal:
        step = self.next
        return Proposal(step.h, step.order, step.smallest)

    def accepted(self, trial: Trial, past: Sequence[HistoryRow]) -> None:
        self._made += 1

    def reopened(self) -> None:
        """The present attempt gave another opening and no step."""
        self._made += 1


# -- the error control of `bdf.variable` -----------------------------------------------------------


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
    """`numbers` are the policy's, the others options of the run (`dynamic.options`). `h_initial`:
    the first length after every restart, else the control's own."""

    norm: WeightedNorm
    numbers: StepNumbers
    max_order: int
    max_steps: int
    h_max: float = math.inf
    h_initial: float | None = None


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
    undoubled: float = math.inf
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
    #: Gets what the run decides, where one is given.
    log: DecisionLog | None = field(default=None, repr=False)
    #: Why the last attempt that was refused gave no step.
    why: str = ""

    by_error = True

    def restarted(self, first: HistoryRow, slope: Slope, left: float, least: float = 0.0) -> float:
        """The run starts at `first`, `left` before its next stop. Gives the first length, which is
        at least `least`."""
        norm, numbers = self.settings.norm, self.settings.numbers
        size = norm.size(slope.x, norm.weights(first.x))
        own = numbers.first_part * left
        if size * own > numbers.first_error:
            own = numbers.first_error / size
        self.h = max(min(self.settings.h_initial or own, self.settings.h_max), least)
        self.order, self.starting = 1, True
        self.equal, self._last, self.undoubled = 0, (0, 0.0), math.inf
        self.failures, self._first = 0, None
        return self.h

    def ahead(self, s: float, left: float) -> Proposal:
        """A stop within the length is met; one within twice the length is met in two steps."""
        numbers = self.settings.numbers
        if self.steps >= self.settings.max_steps:
            raise NoStepError("step_limit")
        h = min(self.h, left)
        if h < left < 2.0 * h:
            h = 0.5 * left
        if h < self.too_short(s):
            raise NoStepError("step_too_short")
        if s > 0.0:
            self.shortest = min(self.shortest, h / s)
        if self._first is None:
            self._first = h
        self.h = h
        return Proposal(h, self.order, numbers.refused_part * self._first)

    def too_short(self, s: float) -> float:
        """16 to 32 ulp of `s`: s + h is another row than s and holds h to 3 %."""
        return max(self.settings.numbers.smallest_part * s, self.settings.numbers.smallest)

    def judge(self, trial: Trial, past: Sequence[HistoryRow]) -> bool:
        found = Estimates(trial, past, self.settings.norm)
        if found.error <= 1.0:
            self._judged = (trial, found)
            return True
        numbers = self.settings.numbers
        self.rejected += 1
        self.failures += 1
        self.why = "error_test"
        self.starting = False
        if self.failures >= numbers.failures:
            self.order, self.h = 1, numbers.shortening * trial.h
            return False
        k = found.order
        self.order = k - 1 if found.lower else k
        part = 0.9 * found.growth(self.order) if self.failures == 1 else numbers.shortening
        self.h = trial.h * min(max(part, numbers.shortening), 0.9)
        return False

    def refused(self, why: StepRefusedError) -> bool:
        """A step whose corrector does not end is tried at a shorter length, at its order. A refused
        evaluation is the search's: it may hold an event."""
        assert self._first is not None
        numbers = self.settings.numbers
        if why.reason == "balance_row_not_closed":
            self.open_rows[why.message] += 1
            count = self.open_rows[why.message]
            if count >= numbers.open_refusals and count > numbers.open_part * self.steps:
                raise NoStepError(why.reason, why.message)
        shorter = numbers.shortening * self.h
        if why.reason in ("domain", "below_bound") or shorter < numbers.refused_part * self._first:
            return False
        self.unsolved += 1
        self.why = why.reason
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

    def memory(self) -> tuple[dict[str, int], dict[str, float]]:
        """What the next step reads of the ones before, after an accepted one, and the counts of
        the run, by the names of a checkpoint's `ints` and `floats`."""
        ints = {
            "order": self.order,
            "steps_at_this_order_and_h": self.equal,
            "starting": int(self.starting),
            "accepted": self.steps,
            "rejected": self.rejected,
            "unsolved": self.unsolved,
            **{_OPEN_ROW + row: count for row, count in sorted(self.open_rows.items())},
        }
        if math.isfinite(self.undoubled):
            ints["steps_since_doubling"] = int(self.undoubled)
        floats = {"h_next": self.h, "h_last": self._last[1]}
        if math.isfinite(self.shortest):
            floats["shortest_part"] = self.shortest
        return ints, floats

    def recall(self, last_order: int, ints: Mapping[str, int], floats: Mapping[str, float]) -> None:
        """Back to `memory`, at a row of the order `last_order`. Raises `KeyError` for a member that
        is not there, and for one that is not `memory`'s."""
        rows = {name: n for name, n in ints.items() if name.startswith(_OPEN_ROW)}
        for name in (ints.keys() - rows.keys() - _INTS) | (floats.keys() - _FLOATS):
            raise KeyError(name)
        self.order, self.starting = ints["order"], bool(ints["starting"])
        self.equal, self.steps = ints["steps_at_this_order_and_h"], ints["accepted"]
        self.rejected, self.unsolved = ints["rejected"], ints["unsolved"]
        self.undoubled = ints.get("steps_since_doubling", math.inf)
        self.open_rows = Counter({name.removeprefix(_OPEN_ROW): n for name, n in rows.items()})
        self.h, self._last = floats["h_next"], (last_order, floats["h_last"])
        self.shortest = floats.get("shortest_part", math.inf)
        self.failures, self._first, self._judged = 0, None, None

    def _change(self, growth: float) -> float:
        """The factor on the length for a permitted `growth`: 2, 1, or 0.5 to 0.9."""
        if growth >= 2.0:  # noqa: PLR2004 - a length is kept or doubled, nothing between
            if self.order >= self.settings.numbers.waiting_order and self.undoubled <= self.order:
                return 1.0
            self.undoubled = 0
            return 2.0
        return 1.0 if growth > 1.0 else min(max(growth, 0.5), 0.9)
