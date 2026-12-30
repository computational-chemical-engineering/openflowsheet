"""A component enters phases that do not hold it (Q-AB-4): its points are opened again, by the flash
with the amount that comes in."""

from __future__ import annotations

from collections.abc import Collection
from typing import TYPE_CHECKING, Any, Final

from openflowsheet.compile.spec import DomainError
from openflowsheet.dynamic.slope import rates_at
from openflowsheet.material.model import StatePointRefusedError
from openflowsheet.phase.types import FlashError

if TYPE_CHECKING:
    import numpy as np
    import numpy.typing as npt

    from openflowsheet.dynamic.run_state import RunState

__all__ = ["entered", "kernel_set", "reopened_by"]

#: From one length at which the kernel is asked for what enters to the next.
_LONGER: Final = 10.0


def kernel_set(problem: Any, point: str, inputs: tuple[float, ...]) -> Any:
    """The phase set that the kernel names for `point` at `inputs`; `None` for a refusal."""
    try:
        return problem.model.discover(point, inputs).signature
    except (DomainError, FlashError, StatePointRefusedError):
        return None


def entered(
    state: RunState, rates: npt.NDArray[np.float64], h: float
) -> tuple[npt.NDArray[np.float64], set[str]]:
    """The state with what enters within `h` in the amounts that are 0, and those columns."""
    x, names = state.x.copy(), set()
    at = state.problem.variable_ids.index
    for pair, rate in zip(state.spec.differential_map, rates, strict=True):
        column = at(pair.column)
        if pair.holdup_kind == "amount" and x[column] == 0.0 and rate > 0.0:
            x[column] = h * rate
            names.add(pair.column)
    return x, names


def reopened_by(
    state: RunState, h: float, longest: float
) -> tuple[dict[str, tuple[float, ...]], tuple[float, ...]] | None:
    """The points over held amounts that a component absent from them enters, where the flash with
    that amount answers another set than the held one, with their inputs; and the whole state there.
    What enters within `h` may be below the flash's reach: the kernel is then asked further on too,
    up to `longest`."""
    rates = rates_at(state.problem, state.spec.differential_map, state.x)
    if rates is None:  # a set that opened at this instant need not evaluate at its state
        return None
    while True:
        ahead, names = entered(state, rates, h)
        points = _other_sets(state, names, ahead)
        if points:
            return points, tuple(map(float, ahead))
        if not names or h >= longest:
            return None
        h = min(_LONGER * h, longest)


def _other_sets(
    state: RunState, names: Collection[str], ahead: npt.NDArray[np.float64]
) -> dict[str, tuple[float, ...]]:
    points = {}
    for (coordinate, subject), held in state.held.items():
        if coordinate != "phase_set":
            continue
        if set(names).isdisjoint(state.problem.compiled.points[subject].amounts):
            continue
        inputs = state.problem.point_inputs(subject, ahead)
        if kernel_set(state.problem, subject, inputs) not in (None, held):
            points[subject] = inputs
    return points
