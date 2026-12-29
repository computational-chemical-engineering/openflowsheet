"""What the stability test may find in the set before a phase that appears, at the instant at which
the run located it (`docs/design/TX-design.md` 2.5 and section 7; R-1456).

The state at the instant is the end of a step that was solved in the set before. Where the event
is located by the stability test's answer, it lies on the far side of the test's threshold: the
test names the new phase at a sound state. That does not say that the set before was held too long.
It was not if the test names nothing there the time earlier to which an event is known, and
nothing but the phase that the group opens at the instant itself.

What can hide behind this: a set that is held for that time past the threshold of the test, by the
phase that is open from then on. Another phase that the test would name as well, but less deep,
passed its own threshold within the same time.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

from openflowsheet.phase.labels import label

if TYPE_CHECKING:
    import numpy as np
    import numpy.typing as npt

    from openflowsheet.dynamic.trajectory import TrajectoryRow

__all__ = ["Appearing"]

#: ADR 0083 D5 (TX-A3): an event is within 10 tau_loc, tau_loc = 1e-10 (|t| + |h|).
_KNOWN_TO: Final = 10.0 * 1e-10


@dataclass(frozen=True, slots=True)
class Appearing:
    """The families of the phases that a group adds at a point, and the state `earlier`, before the
    group by the time to which its instant is known."""

    families: frozenset[str]
    earlier: npt.NDArray[np.float64]

    @classmethod
    def at(cls, row: TrajectoryRow, before: TrajectoryRow, old: str, new: str) -> Appearing:
        """Of the rendered set `new` in place of `old` at `row`; `before` is a row before it, and
        the state between them is on the line."""
        names = (Counter(label(n).family for n in s.split("+") if n) for s in (old, new))
        gone, come = names
        h = row.t - before.t
        part = min(1.0, _KNOWN_TO * (abs(row.t) + h) / h)
        return cls(frozenset((come - gone).keys()), row.x - part * (row.x - before.x))
