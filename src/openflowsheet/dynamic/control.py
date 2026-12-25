"""Who chooses the length and the order of the next step (`docs/design/TX-design.md` 2.6).

The loop asks its control before every step and tells it of every accepted one. A stop nearer than
the length, or an event, still ends the step earlier.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from openflowsheet.dynamic.trials import Trial

__all__ = ["FixedControl", "ImposedControl", "Proposal", "StepControl"]


@dataclass(frozen=True, slots=True)
class Proposal:
    """The step to try. A refused one is halved down to `smallest`, s."""

    h: float
    order: int
    smallest: float


class StepControl(Protocol):
    """It belongs to one run."""

    def ahead(self) -> Proposal:
        """The next step; the same one until a step is accepted."""

    def accepted(self, trial: Trial) -> None:
        """`trial` is the step that was made."""


class FixedControl:
    """F7's harness: one length and one order, without error control."""

    def __init__(self, h: float, order: int, smallest: float) -> None:
        self._step = Proposal(h, order, smallest * h)

    def ahead(self) -> Proposal:
        return self._step

    def accepted(self, trial: Trial) -> None:
        pass


class ImposedControl:
    """The (length, order) of every step is given. A step that is refused is not made shorter: the
    run ends there."""

    def __init__(self, steps: Sequence[tuple[float, int]]) -> None:
        self._steps, self._made = tuple(steps), 0

    def ahead(self) -> Proposal:
        if self._made == len(self._steps):
            raise ValueError(f"the {self._made} imposed steps end before the horizon")
        h, order = self._steps[self._made]
        return Proposal(h, order, h)

    def accepted(self, trial: Trial) -> None:
        self._made += 1
