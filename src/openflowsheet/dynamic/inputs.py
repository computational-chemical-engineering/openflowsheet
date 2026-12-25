"""Time inputs: parameters that are given functions of time (ADR 0066 D5, A-4).

A trajectory of n breakpoints has n + 1 segments, 0 before the first. `piecewise_constant` has one
value per segment. `piecewise_linear` has one value per breakpoint: straight lines between them,
constant before the first and after the last. At a breakpoint both segments are defined there, so
the value is asked by (segment, t): the step that ends at a breakpoint reads the old segment, the
next one the new. The step loop keeps the segments, and a checkpoint holds them.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

__all__ = ["TimeInput", "advanced", "breakpoints", "input_values", "segments_at"]


@dataclass(frozen=True, slots=True)
class TimeInput:
    """The trajectory of the parameter `target`. The binder has checked it (`problem`)."""

    target: str
    kind: Literal["piecewise_constant", "piecewise_linear"]
    times: tuple[float, ...]
    values: tuple[float, ...]

    def problem(self) -> str | None:
        """The member that breaks a rule of the module docstring, or `None`."""
        if any(late <= early for early, late in zip(self.times, self.times[1:], strict=False)):
            return "times"
        if self.kind == "piecewise_constant":
            return None if len(self.values) == len(self.times) + 1 else "values"
        if len(self.times) < 2:  # noqa: PLR2004 - a line has two ends
            return "times"
        return None if len(self.values) == len(self.times) else "values"

    def value(self, segment: int, t: float) -> float:
        if not 0 <= segment <= len(self.times):
            raise ValueError(f"{self.target}: no segment {segment}")
        if self.kind == "piecewise_constant":
            return self.values[segment]
        if segment == 0 or segment == len(self.times):
            return self.values[max(segment - 1, 0)]
        start, end = self.times[segment - 1], self.times[segment]
        low, high = self.values[segment - 1], self.values[segment]
        return high if t == end else low + (high - low) * ((t - start) / (end - start))


def breakpoints(inputs: Sequence[TimeInput]) -> tuple[float, ...]:
    """The instants of the generated time events, ascending, each once."""
    return tuple(sorted({t for given in inputs for t in given.times}))


def segments_at(inputs: Sequence[TimeInput], t: float) -> dict[str, int]:
    """The segment of each input just after `t`."""
    return {given.target: sum(1 for at in given.times if at <= t) for given in inputs}


def advanced(inputs: Sequence[TimeInput], segments: Mapping[str, int], t: float) -> dict[str, int]:
    """`segments` after the time event at the breakpoint `t`."""
    return {g.target: segments[g.target] + (t in g.times) for g in inputs}


def input_values(
    inputs: Sequence[TimeInput], segments: Mapping[str, int], t: float
) -> dict[str, float]:
    """Each input's parameter value at `t` on its segment."""
    return {given.target: given.value(segments[given.target], t) for given in inputs}
