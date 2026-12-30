"""What a search over one step gives the loop: the step, its events, or an opening to make again."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from openflowsheet.dynamic.reader import Key
    from openflowsheet.dynamic.trials import Trial

__all__ = ["Found", "Hit", "Reopen", "Unlocated"]


@dataclass(frozen=True, slots=True)
class Hit:
    """A located event: its function, the step length and time of its instant, the location's
    tolerance and solves (the full step counted), and for a phase set that only the kernel can name
    the point's inputs just past the boundary. `beyond` is the whole state there, for a set that
    does not evaluate at the event itself: the next step starts its iteration from it."""

    key: Key
    length: float
    t: float
    tau: float
    solves: int
    past: tuple[float, ...] | None = None
    beyond: tuple[float, ...] | None = None
    #: Not where its own search ended above a length that has no solution: it may have been anywhere
    #: before.
    located: bool = True


@dataclass(frozen=True, slots=True)
class Unlocated:
    """An event of which only this is known: it is between two times, the last solved state before
    it and the first past it. Directly after a restart the shortest steps may have no solution."""

    key: Key
    after: float
    until: float


@dataclass(frozen=True, slots=True)
class Reopen:
    """The opening at the start of the step is not the step's. `kernel`: a stability test at the end
    of the first step in a prescribed set has a witness, or a component enters: each point opens by
    its flash at the given inputs. `rejected`: a seeded slot is gone at the step's end; its point
    goes back to the set before. `beyond`: the state that a component's entry gives, from which the
    step's iteration starts, since the new set does not evaluate without that component."""

    why: Literal["kernel", "rejected"]
    points: Mapping[str, tuple[float, ...]]
    beyond: tuple[float, ...] | None = None


@dataclass(frozen=True)
class Found:
    #: `None` when no step was made: the point is opened again (`reopen`), or without one the
    #: control has another attempt.
    trial: Trial | None
    solves: int
    hits: tuple[Hit, ...] = ()
    #: Located events without an action: recorded, and the step stands.
    recorded: tuple[Hit, ...] = ()
    #: Events without an instant that are past at the end of the step: those without an action, and
    #: those with one, which end the run.
    unlocated: tuple[Unlocated, ...] = ()
    failed: tuple[Unlocated, ...] = ()
    near_threshold: bool = False
    reopen: Reopen | None = None
    #: The outlet amount whose flow turns round at the end of `trial`.
    turned: str | None = None
