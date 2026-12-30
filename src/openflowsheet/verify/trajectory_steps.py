"""The stored steps of a run in time, read again: where each restart is and which sets hold after
it, and the balance rows of a step from the stored rows alone (`docs/design/TX-design.md`
section 7, item 4).

A step of order k satisfies `a x + psi = F(x)` in every balance row. Both come from p, the
polynomial through the newest k + 1 rows before the step: `a = (1 + 1/2 + .. + 1/k) / h` and
`psi = p'(s) - a p(s)`; at order 1 `psi = -x(s_0) / h`. p is built here by divided differences.
Nothing is taken from the integrator's own formula, so a fault there does not pass.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Protocol

import numpy as np

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.dynamic.trajectory import TrajectoryRow

__all__ = [
    "Group",
    "Segment",
    "StepFormula",
    "past_rows",
    "polynomial",
    "segments",
    "starts_again",
    "step_error",
    "step_formula",
]

type Array = npt.NDArray[np.float64]


def polynomial(nodes: Sequence[float], values: Array, at: float) -> tuple[Array, Array]:
    """The value and the slope at `at` of the polynomial through `values`, one row per node."""
    table: list[Any] = [np.array(row, dtype=np.float64) for row in values]
    count = len(table)
    for width in range(1, count):
        for j in range(count - 1, width - 1, -1):
            table[j] = (table[j] - table[j - 1]) / (nodes[j] - nodes[j - width])
    value, slope = table[-1], np.zeros_like(table[-1])
    for j in range(count - 2, -1, -1):
        slope = slope * (at - nodes[j]) + value
        value = value * (at - nodes[j]) + table[j]
    return value, slope


@dataclass(frozen=True, slots=True)
class StepFormula:
    """`a x + psi` is the time derivative of the differential columns at the step's end."""

    a: float
    psi: Array


def step_formula(order: int, nodes: Sequence[float], values: Array, at: float) -> StepFormula:
    """Of a step of `order` that ends at `at`. `nodes` and `values` are the rows before it, the
    newest first; a step of order k > 1 reads k + 1 of them."""
    h = at - nodes[0]
    a = sum(1.0 / j for j in range(1, order + 1)) / h
    if order == 1:
        return StepFormula(a, -values[0] / h)
    value, slope = polynomial(nodes[: order + 1], values[: order + 1], at)
    return StepFormula(a, slope - a * value)


def step_error(order: int, nodes: Sequence[float], values: Array, at: float, found: Array) -> Array:
    """The local error, by column, of a step of `order` that ends in `found` at `at`: M times its
    distance from the polynomial through the newest k + 1 rows, M the larger of a and abs(a + the
    sum of a_i - gamma_k), with a_i = h / (at - nodes[i]), i = 0 .. k, a the last of them, the sum
    over the others and gamma_k = 1 + 1/2 + .. + 1/k."""
    h = at - nodes[0]
    *others, last = [h / (at - node) for node in nodes[: order + 1]]
    gamma = sum(1.0 / j for j in range(1, order + 1))
    expected, _ = polynomial(nodes[: order + 1], values[: order + 1], at)
    large = max(last, abs(last + sum(others) - gamma))
    return np.asarray(large * np.abs(found - expected))


class Group(Protocol):
    """What is read of a group of events: a `dynamic.regroup.GroupRecord` of the run itself, or the
    `dynamic.decisions.RecordedGroup` of its decision record."""

    @property
    def t(self) -> float: ...
    @property
    def events(self) -> Sequence[tuple[str, tuple[tuple[str, float], ...]]]: ...
    @property
    def changes(self) -> Sequence[tuple[str, str, str, str]]: ...
    @property
    def breakpoint(self) -> bool: ...
    @property
    def located(self) -> bool: ...
    @property
    def recorded(self) -> bool: ...
    @property
    def exchanged(self) -> bool: ...


def starts_again(group: Group) -> bool:
    """Whether the integrator starts again after `group`: not where its events had no action, nor
    where the set changed at the same history."""
    return not group.recorded and any((group.breakpoint, group.located, group.exchanged))


@dataclass
class Segment:
    """What follows a restart: the group that made it (`None` at t0), later groups of the same
    history, the row at s = 0, the start step's row if one is stored, and the other rows."""

    group: Group | None
    first: TrajectoryRow
    start: TrajectoryRow | None = None
    rows: list[TrajectoryRow] = field(default_factory=list)
    further: list[Group] = field(default_factory=list)


def segments(rows: Sequence[TrajectoryRow], groups: Sequence[Group]) -> list[Segment] | None:
    """`None` where the rows and the groups are not of one run: another number of restarts, or a
    row out of place. A run that ended in a group may have it without its row, or its row without
    the group; the latter is a segment without a group that is not the first."""
    if not rows or rows[0].order or rows[0].s:
        return None
    found = _split(rows)
    return None if found is None else _matched(found, groups)


def _split(rows: Sequence[TrajectoryRow]) -> list[Segment] | None:
    """The rows by restart, without their groups; `None` where a row is out of place."""
    found: list[Segment] = []
    for row in rows:
        if row.order:
            found[-1].rows.append(row)
        elif not row.s:
            found.append(Segment(None, row))
        elif found[-1].start or found[-1].rows:
            return None
        else:
            found[-1].start = row
    return found


def _matched(found: list[Segment], groups: Sequence[Group]) -> list[Segment] | None:
    """`found` with each of the `groups` at its restart, or `None` where they do not fit."""
    at = 0
    for group in groups:
        if group.recorded:
            continue
        if not starts_again(group):  # another set at the same history
            found[at].further.append(group)
            continue
        at += 1
        if at == len(found):
            return found if group is groups[-1] else None
        if found[at].first.t != group.t:
            return None
        found[at].group = group
    return found if at >= len(found) - 2 else None


def past_rows(accepted: Sequence[Array], restart: Array, slope: Array | None) -> Array:
    """The differential columns of the rows before a step, the newest first, with +0.0 in every
    column that a later accepted row has at 0: an amount that fell below the smallest number counts
    as 0 from there on back."""
    rows = [*accepted, restart, *([] if slope is None else [slope])]
    found = np.array(rows, dtype=np.float64)
    gone = np.zeros(found.shape[1], dtype=bool)
    for k in range(len(found)):
        found[k, gone] = 0.0
        if k < len(accepted):
            gone |= found[k] == 0.0
    return found
