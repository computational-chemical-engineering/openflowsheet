"""Events and what a group of them does (ADR 0066 D5, A-4; Q1.R10 as amended).

`group` puts the events located within tau_ev of the earliest in ascending (priority, id) order, ids
by code point, so the order of the scenario's list never matters. `applied` gives every action's
value on the state before the group, then writes them in that order. Two actions of a group that
write one target with different values are refused
`simultaneous_event_conflict(<target>, <event>, <event>)`;
equal values are one write. The sequence of (event id, writes) is an R0 fact of the run.

The search for the instant of an event, the re-initialisation after a group and the re-arming of the
functions are the step loop's.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from openflowsheet.registry.tokens import Coded
from openflowsheet.units_v2.types import DiscreteState, EventAction

__all__ = ["Assigned", "Event", "EventConflictError", "GroupResult", "applied", "group"]


@dataclass(frozen=True, slots=True)
class Event:
    """`function` is the functional output that crosses zero; no actions: recorded only."""

    id: str
    function: str
    direction: Literal["rising", "falling", "either"]
    priority: int
    actions: tuple[EventAction, ...] = ()


class EventConflictError(Exception):
    """`simultaneous_event_conflict`, or an assignment its state's owner does not allow
    (`discrete_state_not_adjacent`)."""

    def __init__(self, coded: Coded) -> None:
        super().__init__(f"{coded.code}({', '.join(coded.params.values())})")
        self.coded = coded


@dataclass(frozen=True, slots=True)
class Assigned:
    """What only events change: the integer states, and the parameters that they may write (a
    real-valued state is one). `DynamicSpec.assigned` has them at the start of a run."""

    states: Mapping[str, int]
    parameters: Mapping[str, float]

    @property
    def values(self) -> dict[str, float]:
        """Both by id."""
        return {**self.states, **self.parameters}


@dataclass(frozen=True, slots=True)
class GroupResult:
    after: Assigned
    #: (event id, its writes (target, value)) in the order applied.
    sequence: tuple[tuple[str, tuple[tuple[str, float], ...]], ...]


def group(located: Sequence[tuple[float, Event]], width: float) -> tuple[Event, ...]:
    """The first group of the events `located` at their instants: those at most `width` (tau_ev)
    after the earliest, in the order they apply."""
    if not located:
        return ()
    first = min(t for t, _ in located)
    found = (event for t, event in located if t <= first + width)
    return tuple(sorted(found, key=lambda event: (event.priority, event.id)))


def applied(
    events: Sequence[Event],
    before: Assigned,
    outputs: Mapping[str, float],
    states: Sequence[DiscreteState],
) -> GroupResult:
    """`events`, in `group`'s order, applied to `before`. `outputs` are the functional outputs on
    the state before the group. Raises `EventConflictError`; `empty` is the caller's (X26)."""
    declared = {state.id: state for state in states}
    written: dict[str, tuple[float, str]] = {}
    sequence = []
    for event in events:
        writes = []
        for action in event.actions:
            value = _value(action, outputs, declared.get(action.target))
            held, by = written.setdefault(action.target, (value, event.id))
            if held != value:
                params = {"target": action.target, "first": by, "second": event.id}
                raise EventConflictError(Coded("simultaneous_event_conflict", params))
            writes.append((action.target, value))
        sequence.append((event.id, tuple(writes)))
    integers, parameters = dict(before.states), dict(before.parameters)
    for target, (value, _) in written.items():
        state = declared.get(target)
        if state is None or state.values is None:
            parameters[target] = value
            continue
        _check_adjacent(state, integers[target], int(value))
        integers[target] = int(value)
    return GroupResult(Assigned(integers, parameters), tuple(sequence))


def _value(action: EventAction, outputs: Mapping[str, float], state: DiscreteState | None) -> float:
    if action.value is None:
        raise ValueError(f"`empty` of {action.target!r} is not a write")
    value = outputs[action.value] if isinstance(action.value, str) else float(action.value)
    if state is not None and state.values is not None and value not in state.values:
        raise _not_adjacent(state, value)
    return value


def _check_adjacent(state: DiscreteState, held: int, value: int) -> None:
    if state.adjacent is not None and held != value and (held, value) not in state.adjacent:
        raise _not_adjacent(state, value)


def _not_adjacent(state: DiscreteState, value: float) -> EventConflictError:
    params = {"state": state.id, "value": f"{value:g}"}
    return EventConflictError(Coded("discrete_state_not_adjacent", params))
