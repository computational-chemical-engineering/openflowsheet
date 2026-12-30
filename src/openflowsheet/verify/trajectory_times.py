"""When a run in time stood where: its stored rows and groups against the times that the documents
name (`docs/design/TX-design.md` section 7, items 5 and 6).

A run stops at every breakpoint of an input after t0, at every exchange with a co-simulated unit and
at the horizon. At a breakpoint the inputs go to their next segment, which is a group of the record.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator, Sequence
from typing import TYPE_CHECKING

from openflowsheet.verify.trajectory_worst import Worst

if TYPE_CHECKING:
    from openflowsheet.dynamic.stepper import RunProblem
    from openflowsheet.dynamic.trajectory import TrajectoryRow
    from openflowsheet.verify.trajectory_steps import Group

__all__ = ["stops_of", "times_found"]


def _breakpoints(given: RunProblem) -> list[float]:
    """Those that a run to its horizon meets. One at t0 or before it is of the start."""
    horizon = given.spec.horizon
    every = {t for one in given.spec.time_inputs for t in one.times}
    return sorted(t for t in every if horizon.t0 < t <= horizon.t_end)


def stops_of(given: RunProblem) -> list[float]:
    """The times at which a step has to end, ascending."""
    exchanges = () if given.exchange is None else given.exchange.times
    return sorted({*_breakpoints(given), *exchanges, given.spec.horizon.t_end})


def times_found(
    given: RunProblem, rows: Sequence[TrajectoryRow], groups: Sequence[Group], ended: bool
) -> dict[str, Worst]:
    """The items `instants` and `breakpoints`. `ended`: the run has a typed end, which may come
    before the horizon, and at a breakpoint before its group is recorded."""
    instants, met = Worst(0.0), Worst(0.0)
    for wrong, subject, t in _instants(given, rows, ended):
        instants.see(float(wrong), subject, t)
    for wrong, subject, t in _breaks(given, rows[-1].t, groups, ended):
        met.see(float(wrong), subject, t)
    return {"instants": instants, "breakpoints": met}


def _instants(
    given: RunProblem, rows: Sequence[TrajectoryRow], ended: bool
) -> Iterator[tuple[bool, str, float]]:
    """(wrong, what, when): the run begins at t0 and ends at the horizon, and the time of every row
    is that of its restart and its s."""
    horizon, first, last = given.spec.horizon, rows[0], rows[-1]
    yield first.t != horizon.t0, "t0", first.t
    yield last.t > horizon.t_end or not (ended or last.t == horizon.t_end), "t_end", last.t
    stops, restart = stops_of(given), first.t
    for row in rows:
        if not row.order and not row.s:
            restart = row.t
        elif row.s is not None:
            yield not _timed(row.t, row.s, restart, stops), "t", row.t


def _timed(t: float, s: float, restart: float, stops: Sequence[float]) -> bool:
    """Whether a row at `t` is `s` after `restart`. A stop has its own time, and its s is the
    difference; so has a time of a record at intervals. An instant just before a stop does not round
    past it."""
    if restart + s == t or t - restart == s:
        return True
    return t in stops and t < restart + s and s < t - restart


def _breaks(
    given: RunProblem, last: float, groups: Sequence[Group], ended: bool
) -> Iterator[tuple[bool, str, float]]:
    """Every breakpoint up to `last` has its group once, and no other group is one."""
    due = Counter(t for t in _breakpoints(given) if t <= last)
    met = Counter(group.t for group in groups if group.breakpoint)
    for t in sorted({*due, *met}):
        unrecorded = ended and t == last and not met[t]
        yield met[t] != due[t] and not unrecorded, "breakpoint", t
