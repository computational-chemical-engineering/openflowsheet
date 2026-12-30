"""Where in a step an event is, and what a watch function remembers (design note F7-refresh 3.2;
`docs/derivations/F7-rulings.md` R2).

The locations work on a function of the trial length c in (0, h): each value is read from a step
solved again at that length, and `None` is a step the corrector refused. They know neither the
problem nor the step.

- `two_sided`: Illinois, after `trials_before_bisection` trials bisection, until the bracket is at
  most tau_loc; the event is at the end past the level. A refused trial counts as not past it, and
  the next one is the middle of the bracket. A yes/no function is bisected from the start. Where the
  other end is a refused trial the event may have been anywhere before: it has no instant.
- `one_sided`: for a quantity whose far side has no solution. Two valid trials extrapolate the
  length at which it is gone; the next trial is short of it by a margin, until so little is left
  that it counts as gone.

`Memory` is a function's state between steps: `armed`, `in_band` or `below`, with what a firing
adds to the level above which it is armed again.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, Literal

if TYPE_CHECKING:
    from openflowsheet.orchestrator.dynamic_policy import Locator

__all__ = ["Gone", "LocationFailedError", "Memory", "one_sided", "two_sided"]

type State = Literal["armed", "in_band", "below"]


class LocationFailedError(Exception):
    """More solves than the policy's `max_solves`, the full step counted."""


@dataclass(frozen=True, slots=True)
class Memory:
    """`counted` is the value at the last firing if that was positive: the function is not armed
    again until it is above its band by more. The band is that of the state at which a value was
    read, and comes with the value."""

    state: State
    counted: float = 0.0

    @classmethod
    def first(cls, value: float, band: float) -> Memory:
        """The state of a function at its first value."""
        return cls("armed" if value > band else "in_band" if value >= -band else "below")

    def past(self, value: float, band: float) -> bool:
        """Rule 2: the step that ends at `value` holds an event of this function."""
        return self.state != "below" and value < -band

    def level(self, band: float) -> float:
        """The event is where the function falls below minus this: 0 from `armed`; from the band,
        where it leaves the band (rule 3)."""
        return 0.0 if self.state == "armed" else band

    def stepped(self, value: float, band: float) -> Memory:
        """The state at the end of a step without an event of this function."""
        if value > band + self.counted:
            return Memory("armed")
        return self if self.state == "below" else Memory("in_band", self.counted)

    def fired(self, value: float) -> Memory:
        """The state after it fired at `value`: `below` until it is above the band again, counted
        from `value` when that is positive."""
        return Memory("below", max(0.0, value))

    def grouped(self, value: float, band: float) -> tuple[Memory, bool]:
        """Rule 1: the state after a group, and whether the function fires as a further one."""
        after = self.stepped(value, band)
        return after, after.state == "in_band" and value < -band


def _between(
    low: tuple[float, float | None], high: tuple[float, float], keep: float | None
) -> float:
    """The next trial between two (length, value): the zero of the line through them, at least
    `keep` from either; the middle without `keep` or without a value at `low`."""
    if keep is None or low[1] is None:
        return 0.5 * (low[0] + high[0])
    c = high[0] - high[1] * (high[0] - low[0]) / (high[1] - low[1])
    return min(max(c, low[0] + keep), high[0] - keep)


def two_sided(
    g: Callable[[float], float | None],
    ends: tuple[float, float],
    h: float,
    tau: float,
    numbers: Locator,
    secants: bool = True,
) -> tuple[float, int, bool]:
    """(event, trials, whether the other end of the bracket is solved) of a function >= 0 at 0 and
    < 0 at `h`, `ends` its values there; 0 is solved. Raises `LocationFailedError`."""
    low, high, side, trials = 0.0, h, 0, 0
    at_low: float | None = max(ends[0], 0.0)
    at_high = ends[1]
    while high - low > tau:
        if trials + 1 >= numbers.max_solves:
            raise LocationFailedError
        line = secants and trials < numbers.trials_before_bisection
        keep = numbers.end_margin * tau if line else None
        c = _between((low, at_low), (high, at_high), keep)
        trials += 1
        value = g(c)
        if value is None or value >= 0.0:
            low, at_low = c, value
            at_high, side = 0.5 * at_high if side == 1 else at_high, 1
        else:
            high, at_high = c, value
            if side == -1 and at_low is not None:
                at_low = 0.5 * at_low
            side = -1
    return high, trials, at_low is not None


@dataclass(frozen=True, slots=True)
class Gone:
    """`length` is the longest valid trial; `event` whether the quantity counts as gone there. If
    not, `ahead` is how much further a straight line takes it to nothing, when the location stopped
    because trials short of that are refused; `None` when the step holds no event."""

    length: float
    event: bool
    trials: int
    ahead: float | None = None


#: After a refused one-sided trial: this many times its margin.
_RETRY: Final = 10.0


def zero_ahead(before: tuple[float, float], last: tuple[float, float]) -> float | None:
    """The length at which the line through two (length, value) reaches zero; `None` when it does
    not fall."""
    fall = before[1] - last[1]
    return last[0] + last[1] * (last[0] - before[0]) / fall if fall > 0.0 else None


def one_sided(
    g: Callable[[float], float | None],
    opening: float,
    first: tuple[float, float],
    h: float,
    numbers: Locator,
) -> Gone:
    """The fraction `g`, `opening` at 0 and valid at `first`, the longest valid (length, value) so
    far, brought to at most `leaving_fraction`. Not an event when it does not reach zero by `h`.
    A refused trial is replaced once by one with `_RETRY` times the margin, so that each pair of
    solves still leaves a tenth (a midpoint leaves half). If that is refused too, the point's
    opening is too far from here for its solve, and the longest valid step is worth accepting: the
    opening moves there (`Gone.ahead`). Raises `LocationFailedError`."""
    before, last, trials = (0.0, opening), first, 0
    while last[1] > numbers.leaving_fraction:
        ahead = zero_ahead(before, last)
        if ahead is None or ahead > h * (1.0 + numbers.c_loc_algebraic):
            return Gone(last[0], False, trials)
        far = ahead - numbers.one_sided_margin * (ahead - last[0])
        for c in (far, ahead - _RETRY * numbers.one_sided_margin * (ahead - last[0])):
            if trials + 1 >= numbers.max_solves:
                raise LocationFailedError
            trials += 1
            value = g(c)
            if value is not None:
                before, last = last, (c, value)
                break
        else:
            return Gone(last[0], False, trials, ahead - last[0])
    return Gone(last[0], True, trials)
