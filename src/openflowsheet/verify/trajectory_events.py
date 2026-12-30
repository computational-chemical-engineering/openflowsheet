"""The declared events of a run in time against the documents (`docs/design/TX-design.md`
section 7, items 7 and 8).

**What an event wrote** is what its action declares: its number, or the output of its program at the
state before the group.

**Whether it happened.** The function g of every event with an action is read at the accepted states
and at the restarts. G is g falling and -g rising, so an event is where G falls through 0. A
function was seen above its band, or within it, or it is spent: below, or already counted, until it
is above the band again (ADR 0083 D4 and D5 with Amendment 1; `docs/derivations/F7-rulings.md` R2).
A state at which one that is not spent is below its band has the event's group. And at the row of a
group abs(G) is at most the band and what G changes in 100 tau_loc before it: D5's 10, and as much
again for the events that one group may hold.

Only the program of g is shared with the run, not the band, the memory or the location.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np

from openflowsheet.verify.trajectory_worst import Worst

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.dynamic.events import Event
    from openflowsheet.dynamic.stepper import RunProblem
    from openflowsheet.dynamic.trajectory import TrajectoryRow
    from openflowsheet.verify.trajectory_state import StoredStates
    from openflowsheet.verify.trajectory_steps import Group

__all__ = ["DeclaredEvents"]

type Array = npt.NDArray[np.float64]

#: How far a written value may be from the program's, relative: both are one evaluation.
_SAME: Final = 1e-12
#: A band is ten floors, and an event in it is this much past it before it counts as missed.
_FLOORS: Final = 10.0
_PAST: Final = 1.0 + 1e-6
#: Of tau_loc: how long before its row an event may have been.
_LATE: Final = 100.0


@dataclass(frozen=True)
class _Band:
    """Within what abs(g) counts as 0. `slopes`: d g/d x by algebraic column where each one is a
    constant, with the usual size of the column; else `scale` is that of the kind of g."""

    floor: float
    noise: float
    scale: float
    slopes: Sequence[tuple[int, float, float]] = ()

    def at(self, x: Array) -> float:
        size = sum(abs(c) * (abs(float(x[k])) + usual) for k, c, usual in self.slopes)
        return _FLOORS * max(self.floor, self.noise * max(self.scale, size))


@dataclass
class _Side:
    """One direction of an event: what was seen of G. `spent` until G is above the band by more
    than `counted`."""

    event: str
    sign: float
    above: bool = False
    spent: bool = False
    counted: float = 0.0

    def began(self, g: float, band: float) -> None:
        self.above, self.spent = g > band, g < -band

    def due(self, g: float, band: float, named: bool) -> bool:
        """Whether the event is past; where a group has it, to the bit of the band."""
        return not self.spent and g < -band * (1.0 if named else _PAST)

    def passed(self, g: float, band: float) -> None:
        """A state without the event."""
        if g > band + self.counted:
            self.above, self.spent, self.counted = True, False, 0.0
        else:
            self.above = False

    def happened(self, g: float) -> None:
        self.above, self.spent, self.counted = False, True, max(0.0, g)


class DeclaredEvents:
    """`rtol`: that of the run, on which the band of an algebraic function depends."""

    def __init__(self, given: RunProblem, states: StoredStates, rtol: float) -> None:
        self._states, self._stored = states, given.spec.horizon.interval is None
        self._declared: Mapping[str, Event] = {event.id: event for event in given.spec.events}
        self._sides = [
            _Side(event.id, sign) for event in given.spec.events for sign in _signs(event)
        ]
        self._given, self._rtol = given, rtol
        self._bands: Mapping[str, _Band] = {}
        self._tau: float = given.policy.locator.c_loc_algebraic
        self.found = {"event_values": Worst(0.0), "declared_events": Worst(0.0)}
        #: The events whose values could not be read again.
        self.left_out: set[str] = set()

    # -- what an event wrote ----------------------------------------------------------------------

    def written(self, group: Group, before: TrajectoryRow | None) -> None:
        """Reads what `group` wrote; `before` is the state that it began from."""
        if group.exchanged:  # the child's numbers: `trajectory_exchanges`
            return
        for name, writes in group.events:
            event = self._declared.get(name)
            wrong = event is None or not self._as_declared(event, dict(writes), before)
            self.found["event_values"].see(float(wrong), name, group.t)

    def _as_declared(
        self, event: Event, writes: Mapping[str, float], before: TrajectoryRow | None
    ) -> bool:
        if writes.keys() != {action.target for action in event.actions}:
            return False
        read = any(isinstance(action.value, str) for action in event.actions)
        outputs: Mapping[str, float] = {}
        if read and self._stored and before is not None:
            outputs = self._states.outputs(before.x, before.t)
        elif read:
            self.left_out.add(event.id)
        for action in event.actions:
            value = outputs.get(action.value) if isinstance(action.value, str) else action.value
            if value is not None and not _same(writes[action.target], float(value)):
                return False
        return True

    # -- whether it happened, and when ------------------------------------------------------------

    def begins(self, row: TrajectoryRow) -> None:
        """The state at t0."""
        if self._sides:
            self._bands = _bands(self._given, self._states, self._rtol, row)
        for side, g, band in self._read(row):
            side.began(g, band)

    def restarted(self, row: TrajectoryRow, after: Group | None) -> None:
        """The state after a group. `after`: the next group, if it is at the same instant. It has
        the events that the group before took past their bands, and no other."""
        fired: dict[str, bool] = {}
        for side, g, band in self._read(row):
            fires = side.due(g, band, _names(after, side.event))
            fired[side.event] = fires or fired.get(side.event, False)
            if fires:
                side.happened(g)
            else:
                side.passed(g, band)
        for name, fires in fired.items():
            self._see(fires != _names(after, name), name, row.t)

    def stepped(
        self, row: TrajectoryRow, before: TrajectoryRow, after: Group | None, stop: float
    ) -> None:
        """An accepted step from the state `before`. `after`: the group at its end, if there is
        one; `stop`: the next time at which a step has to end, the most that the attempt reached
        for."""
        read = self._read(row)
        for name in {side.event for side, _, _ in read if _names(after, side.event)}:
            own = [one for one in read if one[0].event == name]
            self._at_its_group(own, row, before, stop)
        for side, g, band in read:
            if not _names(after, side.event):
                self._see(side.due(g, band, False), side.event, row.t)
                side.passed(g, band)

    def _at_its_group(
        self,
        read: Sequence[tuple[_Side, float, float]],
        row: TrajectoryRow,
        before: TrajectoryRow,
        stop: float,
    ) -> None:
        """An event of the group at `row`, by its one or two sides: the one that is not spent and
        lower is what happened."""
        ready = [one for one in read if not one[0].spent]
        side, g, band = min(ready or read, key=lambda one: one[1])
        h = row.t - before.t
        late = _LATE * self._tau * (abs(row.t) + max(stop - before.t, h))
        part = min(1.0, late / h) if h > 0.0 else 1.0
        x = row.x - part * (row.x - before.x)
        old, first = (
            side.sign * self._states.outputs(at, t)[self._declared[side.event].function]
            for at, t in ((x, row.t - part * h), (before.x, before.t))
        )
        near = band * _PAST + abs(g - old) + part * max(abs(g), abs(first))
        self._see(not ready or not abs(g) <= near, side.event, row.t)
        for one, value, width in read:
            if one is side:
                one.happened(value)
            else:
                one.passed(value, width)

    def _read(self, row: TrajectoryRow) -> list[tuple[_Side, float, float]]:
        """(side, G, band) of every side at `row`."""
        if not self._sides:
            return []
        outputs = self._states.outputs(row.x, row.t)
        return [
            (
                side,
                side.sign * outputs[self._declared[side.event].function],
                self._bands[side.event].at(row.x),
            )
            for side in self._sides
        ]

    def _see(self, wrong: bool, event: str, t: float) -> None:
        self.found["declared_events"].see(float(wrong), event, t)


def _signs(event: Event) -> Sequence[float]:
    """The sides of an event with an action; one that is only recorded has none."""
    if not event.actions:
        return ()
    return {"falling": (1.0,), "rising": (-1.0,), "either": (-1.0, 1.0)}[event.direction]


def _names(group: Group | None, event: str) -> bool:
    if group is None or group.exchanged:
        return False
    return any(name == event for name, _ in group.events)


def _bands(
    given: RunProblem, states: StoredStates, rtol: float, first: TrajectoryRow
) -> dict[str, _Band]:
    """By event. A function that reads no algebraic column has the floor of its kind; one that is
    linear in them has their sizes at the state, any other the scale of its kind alone."""
    policy: Any = given.policy
    noise = getattr(policy, "event_noise", None)
    known = 0.0 if noise is None else noise.at(rtol)
    usual = [float(given.problem.scaling.column[v]) for v in given.problem.variable_ids]
    slopes = states.functional.slopes(first.x, first.t, given.problem.parameters)
    held, found = set(states.columns), {}
    for event in given.spec.events:
        kind = states.functional.kinds[event.function]
        read = {k: c for k, c in slopes[event.function].items() if k not in held}
        scale = policy.solve.scales.get(kind, 0.0) if read else 0.0
        found[event.id] = _Band(policy.event_floor(kind), known, scale, _parts(read, usual))
    return found


def _parts(
    read: Mapping[int, float | None], usual: Sequence[float]
) -> list[tuple[int, float, float]]:
    """(column, constant, usual size) of a function that is linear in the columns `read`."""
    linear = all(c is not None and math.isfinite(c) for c in read.values())
    return [(k, float(c or 0.0), usual[k]) for k, c in read.items()] if linear else []


def _same(written: float, declared: float) -> bool:
    return abs(written - declared) <= _SAME * abs(declared)
