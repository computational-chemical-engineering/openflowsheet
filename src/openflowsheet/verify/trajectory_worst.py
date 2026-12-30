"""What an item of a trajectory's certificate found: the largest value, and where."""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

__all__ = ["Worst", "finite"]


def finite(value: float) -> float | None:
    """`value`, or `None`: a document has no infinity."""
    return value if isfinite(value) else None


@dataclass
class Worst:
    """The largest value that was seen, and where. A value that is not finite does not hold."""

    limit: float
    value: float = 0.0
    subject: str | None = None
    t: float | None = None
    checked: int = 0

    def see(self, value: float, subject: str | None, t: float) -> None:
        self.checked += 1
        # `float`: numpy's scalar, which a real method gives, is no number of a document
        value = float(value) if isfinite(value) else float("inf")
        if self.subject is None or value > self.value:
            self.value, self.subject, self.t = value, subject, t

    @property
    def holds(self) -> bool:
        return self.value <= self.limit
