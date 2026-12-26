"""The watch functions of a whole problem at one state (design note F7-refresh 3.2).

`WatchReader.read` evaluates every function of `watch.py` that the problem has at an accepted or a
trial state: of each opened point, routing and controller, of each control volume, and of the
declared events. It holds the bands and the location tolerances, which do not change during a run.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, replace
from itertools import pairwise
from types import MappingProxyType
from typing import TYPE_CHECKING, Any, Final

from openflowsheet.compile.spec import DomainError
from openflowsheet.dynamic import watch
from openflowsheet.dynamic.functional import FunctionalProblem
from openflowsheet.phase.types import FlashError
from openflowsheet.units_v2.controller import COORDINATE, Reading

if TYPE_CHECKING:
    import numpy as np
    import numpy.typing as npt

    from openflowsheet.dynamic.events import Event
    from openflowsheet.dynamic.spec import DynamicSpec
    from openflowsheet.orchestrator.dynamic_policy import DynamicPolicy

__all__ = ["Key", "Volume", "WatchReader"]

#: A function's coordinate, subject and name.
type Key = tuple[str, str, str]
_NONE: Final[Mapping[str, Reading]] = MappingProxyType({})


@dataclass(frozen=True, slots=True)
class Volume:
    """A control volume's amounts (variable ids) and their molar masses. `unit` is its instance."""

    id: str
    unit: str
    amounts: tuple[str, ...]
    masses: tuple[float, ...]


class WatchReader:
    def __init__(
        self,
        problem: Any,
        spec: DynamicSpec,
        policy: DynamicPolicy,
        volumes: Sequence[Volume],
        event_noise: float,
        start: tuple[npt.NDArray[np.float64], float],
    ) -> None:
        """`event_noise`: what an event that reads algebraic columns is known to, over its scale.
        `start`: a state and its time, at which the functions' derivatives have a value."""
        self._problem, self._policy, self.volumes = problem, policy, tuple(volumes)
        self._at = {name: k for k, name in enumerate(problem.variable_ids)}
        self._event_noise = event_noise
        self.functional = FunctionalProblem(spec.problem, spec.functionals)
        self.events = {event.id: event for event in spec.events}
        held = {self._at[pair.column] for pair in spec.differential_map}
        algebraic = self._algebraic_readers(held, *start)
        self._event_algebraic = {e.id: e.function in algebraic for e in spec.events}
        self._event_bands = {event.id: self._event_band(event) for event in spec.events}

    def _algebraic_readers(
        self, differential: set[int], x: npt.NDArray[np.float64], t: float
    ) -> set[str]:
        """The functional outputs that read an algebraic column."""
        found = self.functional.gradients(x, t, self._problem.parameters)
        if found is None:
            return set()
        matrix = found[0]
        read = (
            row
            for column, (first, last) in enumerate(pairwise(matrix.indptr))
            if column not in differential
            for row in matrix.indices[first:last]
        )
        return {self.functional.outputs[row].id for row in read}

    def _event_band(self, event: Event) -> float:
        kind = self.functional.kinds[event.function]
        floor = self._policy.event_floor(kind)
        if not self._event_algebraic[event.id]:
            return watch.band(floor)
        scale = self._policy.solve.scales.get(kind, 0.0)
        return watch.band(floor, scale, (self._event_noise,))

    def location_tolerance(self, key: Key, t: float, h: float) -> float:
        """tau_loc of a function in a step from `t` of length `h`."""
        numbers = self._policy.locator
        exact = key[0] == "event" and not self._event_algebraic[key[1]]
        part = numbers.c_loc_differential if exact else numbers.c_loc_algebraic
        return part * (abs(t) + abs(h))

    def outputs(self, x: npt.NDArray[np.float64], t: float) -> dict[str, float]:
        """Every functional output."""
        if not self.functional.outputs:
            return {}
        return self.functional.values(x, t, self._problem.parameters)

    def read(
        self,
        x: npt.NDArray[np.float64],
        t: float,
        held: Mapping[tuple[str, str], Any],
        past: Collection[str] = (),
        readings: Mapping[str, Reading] = _NONE,
    ) -> dict[Key, watch.Watch]:
        """Every function at (x, t), `held` the step's signature by (coordinate, subject). A point
        of `past` is open at a set that begins just past this state: where that set refuses the
        state, its functions have no value yet, as those of a seeded slot. A controller reads no
        point, but its reading comes with every row: `readings` are those from before `past`."""
        found: list[watch.Watch] = []
        for (coordinate, subject), value in held.items():
            try:
                found += self._implied(coordinate, subject, value, x, readings.get(subject))
            except (DomainError, FlashError):
                if self._point_of(coordinate, subject) not in past:
                    raise
        for volume in self.volumes:
            amounts = [float(x[self._at[name]]) for name in volume.amounts]
            found.append(watch.empty_watch(volume.id, amounts, volume.masses))
        values = self.outputs(x, t)
        for event in self.events.values():
            direction: watch.Direction = "both" if event.direction == "either" else event.direction
            delta = self._event_bands[event.id]
            found += watch.event_watches(event.id, values[event.function], direction, delta)
        return {(w.coordinate, w.subject, w.name): w for w in found}

    def _point_of(self, coordinate: str, subject: str) -> str | None:
        """The point that a coordinate's functions read, `None` for one that reads none."""
        if coordinate == "phase_routing":
            return str(self._problem.compiled.routed[subject].point)
        return subject if coordinate == "phase_set" else None

    def mass(self, volume: Volume, x: npt.NDArray[np.float64]) -> float:
        amounts = (float(x[self._at[name]]) for name in volume.amounts)
        return sum(m * n for m, n in zip(volume.masses, amounts, strict=True))

    def readings(self, x: npt.NDArray[np.float64]) -> dict[str, Reading]:
        """Every controller's reading at `x`, which the present openings must bear."""
        problem = self._problem
        names = [subject for coordinate, subject in problem.coordinates if coordinate == COORDINATE]
        return {name: problem.controller_reading(name, x) for name in names}

    def _implied(
        self,
        coordinate: str,
        subject: str,
        value: Any,
        x: npt.NDArray[np.float64],
        reading: Reading | None,
    ) -> Sequence[watch.Watch]:
        problem = self._problem
        if coordinate == "phase_set":
            inputs = problem.point_inputs(subject, x)
            delta = watch.band(self._policy.stability_floor)
            return watch.phase_watches(problem.model, subject, inputs, delta)
        if coordinate == "phase_routing":
            found = problem.phase_routing(subject, x).assignment
            return (watch.routing_watch(subject, found, value),)
        if coordinate == COORDINATE:
            reading = reading or problem.controller_reading(subject, x)
            return watch.regime_watches(subject, value, reading, watch.band(reading.tau_out))
        same = problem.zero_flow_form(subject, x) == value
        return (watch.Watch(coordinate, subject, "=", "bisection", holds=same),)

    @staticmethod
    def with_totals(
        read: Mapping[Key, watch.Watch], opening: Mapping[Key, watch.Watch]
    ) -> dict[Key, watch.Watch]:
        """`read` with each volume's mass small against that at the step's `opening`."""
        return {
            key: replace(w, total=opening[key].value) if key[0] == "empty" else w
            for key, w in read.items()
        }
