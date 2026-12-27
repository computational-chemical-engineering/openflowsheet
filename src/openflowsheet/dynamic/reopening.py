"""The openings of a run in time made again from the accepted state alone (design note F7-refresh
3.4, option B).

At a checkpoint the running job opens every point by its flash, cold, at the accepted state, and
applies the held rows again. A resumed job does the same in a new process. What either evaluates
next is then a function of the checkpoint: no solver state is stored.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from openflowsheet.compile.spec import DomainError
from openflowsheet.material.model import StatePointRefusedError
from openflowsheet.material.phase_id import render_phase_set
from openflowsheet.phase.contract import ZERO_FLOW_FORM
from openflowsheet.phase.labels import label
from openflowsheet.phase.types import FlashError
from openflowsheet.units_v2 import controller

__all__ = ["as_declared", "open_rows", "rendered", "reopened"]

type Signature = Mapping[tuple[str, str], Any]


def rendered(coordinate: str, value: Any) -> str:
    """A held value as records and checkpoints name it."""
    if coordinate == "phase_set":
        return render_phase_set(value) if value else ""
    return str(value.render()) if coordinate == "phase_routing" else str(value)


def as_declared(problem: Any) -> None:
    """The declared rows in every place. The contract tells a problem only of the regimes and
    forms that differ from these, where a solve starts; here one problem has all the solves of a
    run, and the rows of a regime or a form that was left would stay."""
    if any(coordinate == ZERO_FLOW_FORM for coordinate, _ in problem.coordinates):
        problem.open_forms(frozenset())
    for coordinate, subject in problem.coordinates:
        if coordinate == controller.COORDINATE:
            problem.open_regime(subject, controller.TRACKING)


def open_rows(problem: Any, held: Signature) -> None:
    """The rows of the signature `held`: its forms, its routings and its regimes."""
    as_declared(problem)
    present = {s for (c, s), value in held.items() if c == ZERO_FLOW_FORM and value == "present"}
    if present:
        problem.open_forms(frozenset(present))
    for (coordinate, subject), value in held.items():
        if coordinate == "phase_routing":
            problem.open_routing(subject, value)
        elif coordinate == controller.COORDINATE and value != controller.TRACKING:
            problem.open_regime(subject, value)


def reopened[R](
    problem: Any,
    x: Any,
    signature: Mapping[tuple[str, str], str],
    read: Callable[[dict[tuple[str, str], Any]], R],
) -> tuple[dict[tuple[str, str], Any], R] | None:
    """Opens the problem at `x` and gives the held values and what `read` finds with them. `None`,
    with the points as they were, where a point or a routing is not at its value of the rendered
    `signature`, or where the method refuses: the state is near a boundary."""
    points = [subject for coordinate, subject in signature if coordinate == "phase_set"]
    saved = problem.model.openings(points) if points else None
    try:
        for point in points:  # before the routings, which read the opened points
            problem.model.open(point, problem.point_inputs(point, x))
        found = {key: _value(problem, x, key, held) for key, held in signature.items()}
        if {key: rendered(key[0], value) for key, value in found.items()} == dict(signature):
            if getattr(problem, "labelled", None):
                problem.mark_labelled(frozenset())  # `open_forms` marks those of `found`
            open_rows(problem, found)
            return found, read(found)
    except (DomainError, FlashError, StatePointRefusedError):
        pass
    if saved is not None:
        problem.model.restore_openings(saved)
    return None


def _value(problem: Any, x: Any, key: tuple[str, str], held: str) -> Any:
    """The value of a coordinate at `x`, the points open there; a form and a regime stay `held`."""
    coordinate, subject = key
    if coordinate == "phase_set":
        return tuple(label(name) for name in problem.model.signature(subject) or ())
    if coordinate == "phase_routing":
        return problem.phase_routing(subject, x).assignment
    return held
