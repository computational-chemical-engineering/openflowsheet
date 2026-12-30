"""`DynamicSpec`: a compiled problem and all that a run in time adds to it (ADR 0066 D4, D5).

The binder of a revision and a scenario makes one (`application/v2_dynamic.py`), and a test may
write one directly. Ids are those of the compiled problem.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

from openflowsheet.dynamic.events import Assigned, Event
from openflowsheet.units_v2.types import DiscreteState, HoldupDecl

if TYPE_CHECKING:
    from openflowsheet.compile.spec import ProblemSpec
    from openflowsheet.compiled import DifferentialPair
    from openflowsheet.dynamic.functional import FunctionalOutput
    from openflowsheet.dynamic.inputs import TimeInput

__all__ = ["DynamicSpec", "Fill", "Horizon", "InitialCondition"]


@dataclass(frozen=True, slots=True)
class Horizon:
    """`interval` is the record's, in s; `None` records every accepted step."""

    t0: float
    t_end: float
    interval: float | None = None


@dataclass(frozen=True, slots=True)
class Fill:
    """The start contents of a control volume: the unrestricted flash of `composition` (mole
    fractions by component) at (T, P), scaled to fill the volume."""

    instance: str
    cv: str
    temperature: float
    pressure: float
    composition: Mapping[str, float]


@dataclass(frozen=True, slots=True)
class InitialCondition:
    """`values` are the held variables' start values by id, a fill's included."""

    kind: Literal["steady_at_t0", "specified"]
    values: Mapping[str, float]
    fills: tuple[Fill, ...] = ()


@dataclass(frozen=True)
class DynamicSpec:
    problem: ProblemSpec
    differential_map: tuple[DifferentialPair, ...]
    discrete_states: tuple[DiscreteState, ...]
    events: tuple[Event, ...]
    #: The outputs that `events` name, for their functions and their actions' values.
    functionals: tuple[FunctionalOutput, ...]
    time_inputs: tuple[TimeInput, ...]
    initial_condition: InitialCondition
    #: The control volumes by instance.
    holdups: Mapping[str, tuple[HoldupDecl, ...]]
    horizon: Horizon

    def __post_init__(self) -> None:
        if not self.differential_map or self.differential_map != self.problem.differential_map:
            raise ValueError("the differential map is not the compiled problem's")
        known = {output.id for output in self.functionals}
        states = {state.id for state in self.discrete_states}
        for event in self.events:
            named = {a.value for a in event.actions if isinstance(a.value, str)}
            targets = {a.target for a in event.actions if a.kind == "assign"}
            if not (named | {event.function}) <= known or not targets <= states:
                raise ValueError(f"event {event.id!r} names an unknown output or state")
        self._given_once()

    def _given_once(self) -> None:
        """Every target of a time input or a `set` is a parameter, and none has both."""
        inputs = {g.target for g in self.time_inputs}
        unknown = (inputs | self._set()) - set(self.problem.parameter_ids)
        if unknown:
            raise ValueError(f"time inputs or events of unknown parameters {sorted(unknown)}")
        twice = inputs & self._set()
        if twice:
            raise ValueError(f"time inputs and events both give {sorted(twice)}")

    def _set(self) -> set[str]:
        """The parameters that an event's `set` writes."""
        return {a.target for event in self.events for a in event.actions if a.kind == "set"}

    @property
    def assigned(self) -> Assigned:
        """All that an event of this run may write, each with its value at the start: the units'
        discrete states at their `initial`, and the targets of the `set` actions at the value the
        problem was bound with. The run, its resumption, its certificate and `run_problem` have no
        other list of these: what is not in it cannot be written."""
        states, given = self.discrete_states, self.problem.parameters
        bound = {name: float(given[name]) for name in sorted(self._set())}
        real = {s.id: float(s.initial) for s in states if s.values is None}
        integers = {s.id: int(s.initial) for s in states if s.values is not None}
        return Assigned(integers, bound | real)
