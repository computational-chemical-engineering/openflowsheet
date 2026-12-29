"""Which rows of a stored trajectory a short answer keeps (ADR 0066 Amendment 5, E-2).

A table is `TrajectoryReader.table`'s: `t`, `order`, `s` and the values asked for. No row is made:
the answer has stored rows, or it leaves them out and says which kind it had to leave out.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np

if TYPE_CHECKING:
    import numpy.typing as npt

    Table = npt.NDArray[np.float64]

__all__ = ["HEAD", "Kept", "summary", "thinned"]

#: The columns of a table before the values.
HEAD: Final = 3
_T, _ORDER, _S = range(HEAD)


@dataclass(frozen=True, slots=True)
class Kept:
    """The rows of a table that an answer has, and how many restarts and extremes it lacks."""

    rows: list[int]
    restarts_left_out: int = 0
    extremes_left_out: int = 0


def thinned(table: Table, room: int) -> Kept:
    """At most `room` rows (at least 1) of `table`, in order: the first and the last, the rows of
    `_extremes`, both rows at each restart, then others at even distances in number."""
    count = len(table)
    if count <= room:
        return Kept(list(range(count)))
    kept = set([0, count - 1][:room])
    extremes = _extremes(table)
    kept |= set([row for row in dict.fromkeys(extremes) if row not in kept][: room - len(kept)])
    restarts = [pair for pair in _restarts(table) if not kept.issuperset(pair)]
    lost = len(restarts)
    for pair in _evenly(restarts, (room - len(kept)) // 2):
        kept.update(pair)
        lost -= 1
    others = [row for row in range(count) if row not in kept]
    kept.update(_evenly(others, room - len(kept)))
    return Kept(sorted(kept), lost, sum(row not in kept for row in set(extremes)))


def summary(table: Table, column: int) -> dict[str, dict[str, float]]:
    """The first, last, least and greatest value in `column`, each with its time; of equal values
    the earliest."""
    values = table[:, column]
    at = {
        "first": 0,
        "last": len(values) - 1,
        "least": int(np.argmin(values)),
        "greatest": int(np.argmax(values)),
    }
    return {name: {"t": float(table[k, _T]), "value": float(values[k])} for name, k in at.items()}


def _extremes(table: Table) -> list[int]:
    """The rows with the least and the greatest value of each column of values."""
    values = table[:, HEAD:]
    return [int(k) for pair in zip(values.argmin(0), values.argmax(0), strict=True) for k in pair]


def _restarts(table: Table) -> Iterable[tuple[int, ...]]:
    """The two rows at each restart. The state after it has order 0 and, unlike a start step, s = 0
    where the integrator has s."""
    after = np.flatnonzero((table[:, _ORDER] == 0) & ~(table[:, _S] > 0))
    return [(int(k) - 1, int(k)) for k in after if k > 0]


def _evenly(items: list[Any], count: int) -> list[Any]:
    """`count` of `items`, or all of them, at even distances."""
    if count >= len(items):
        return items
    return [items[int(k)] for k in (np.arange(count) + 0.5) * len(items) / max(count, 1)]
