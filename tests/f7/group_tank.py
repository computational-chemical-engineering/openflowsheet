"""The probe tank on the groups MEA, CO2 and H2O in time (F7-WO10, E-F7-1): a rigid vessel of 1 m3
of the gas of `group_method`, which a constant feed richer in CO2 enters, with a duty that rises
linearly. The outlet is closed, so that the amounts and the energy held have closed forms, or takes
as many moles of groups as the feed brings. Not collected."""

from __future__ import annotations

import dataclasses
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, Final, NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

import group_reference as reference  # type: ignore[import-not-found]  # noqa: E402
from group_method import GroupGas, medium_of  # type: ignore[import-not-found]  # noqa: E402
from method_runs import MethodRun, state_at  # type: ignore[import-not-found]  # noqa: E402
from tank_support import (  # type: ignore[import-not-found]  # noqa: E402,E501
    POINT,
    VOLUME,
    TankCase,
)

#: Of CO2, H2O, MEA: the contents' proportions, and the feed, mol/s.
CONTENTS: Final = (0.4, 3.0, 1.0)
FEED: Final = (0.8, 0.4, 0.4)
START: Final = (400.0, 3e5)
FEED_AT: Final = (350.0, 3e5)
#: W, at the start and at the end.
DUTY: Final = (0.0, 2.5e4)
T_END: Final = 100.0
TIMES: Final = (20.0, 40.0, 60.0, 80.0, 100.0)


class Seen(NamedTuple):
    """`xi` is what P V = N R T of the true species leaves of the groups' amount."""

    held: tuple[float, ...]
    energy: float
    t: float
    p: float
    xi: float


class Errors(NamedTuple):
    held: float
    energy: float
    t: float
    p: float
    xi: float


@dataclasses.dataclass
class Posed:
    """A run to be made and the same vessel outside the library."""

    case: TankCase
    given: Any
    opening: Any
    tank: reference.Tank

    def seen(self, x: Any) -> Seen:
        """The state `x` of the compiled problem, T as its own point gives it."""
        state, case = self.case.state(x), self.case
        held = tuple(state[v] for v in case.amounts)
        p = state[case.p]
        found = case.model.evaluate(POINT, (*held, state[case.h], p))
        t = found.temperature
        moles = p * VOLUME / (reference.GAS.R * t)
        return Seen(held, state[case.energy], t, p, sum(held) - moles)

    def errors(self, at: Callable[[float], Any], times: Sequence[float] = TIMES) -> Errors:
        """The run against `tank` at `times`, `at(t)` its state: the largest differences over the
        largest expected value."""
        energies = self.tank.energies(times)
        states = self.tank.states(times, energies)
        found = [self.seen(at(t)) for t in times]
        amounts = [self.tank.amounts(t) for t in times]
        return Errors(
            max(
                worst([f.held[k] for f in found], [n[k] for n in amounts])
                for k in range(len(CONTENTS))
            ),
            worst([f.energy for f in found], energies),
            worst([f.t for f in found], [s.t for s in states]),
            worst([f.p for f in found], [s.p for s in states]),
            worst([f.xi for f in found], [s.xi for s in states]),
        )


def worst(found: Sequence[float], expected: Sequence[float]) -> float:
    """The largest difference over the largest of `expected`; the difference where that is 0."""
    size = max(abs(e) for e in expected) or 1.0
    return max(abs(f - e) for f, e in zip(found, expected, strict=True)) / size


def posed(*, closed: bool, reacts: bool = True) -> Posed:
    """Without the reaction the vessel holds the same N, U and V at the start and has the same feed
    and duty; its T and P are its own."""
    medium = medium_of(GroupGas)
    flow = 0.0 if closed else sum(FEED)
    vessel = MethodRun(medium, CONTENTS, *START, flow=flow)
    feed_h, feed_p, _ = state_at(medium, FEED, *FEED_AT)
    if not reacts:
        held, energy = vessel.held, vessel.energy
        at = reference.contents(held, energy, VOLUME, reacts=False)
        vessel = MethodRun(medium_of(lambda: GroupGas(reacts=False)), held, at.t, at.p, flow=flow)
        vessel.held, vessel.energy = held, energy
    vessel.feed, vessel.feed_h, vessel.feed_p = list(FEED), feed_h, feed_p
    vessel.duty_kind = "piecewise_linear"
    case, given, opening = vessel.given(((0.0, T_END), DUTY), T_END)
    mass = sum(m * n for m, n in zip(medium.masses, FEED, strict=True))
    tank = reference.Tank(
        VOLUME, FEED, mass * feed_h, DUTY[0], (DUTY[1] - DUTY[0]) / T_END, flow,
        tuple(vessel.held), vessel.energy, reacts,
    )  # fmt: skip
    return Posed(case, given, opening, tank)
