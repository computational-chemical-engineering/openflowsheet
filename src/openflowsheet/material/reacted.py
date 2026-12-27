"""Amounts of a state point formed from inlets and reaction extents (ADR 0082 D3):

    n_c = Σ_k n_k,c + Σ_r ν_cr ξ_r

The map is linear with constant coefficients. `formed` applies it to a point's inputs and `widened`
to the derivatives of its evaluation, so residual and Jacobian describe one function. A negative
n_c is not clipped: the method refuses it, and the state is an invalid trial.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from openflowsheet.material.model import PointEvaluation

__all__ = ["Extent", "formed", "negative", "widened"]


@dataclass(frozen=True, slots=True)
class Extent:
    """The variable of one reaction's extent and its ν: (component position, p, q) for p/q."""

    vid: str
    stoichiometry: tuple[tuple[int, int, int], ...]


def formed(
    inputs: Sequence[float], width: int, inlets: int, extents: Sequence[Extent]
) -> Sequence[float]:
    """The `width` amounts and the two spec values from `inputs` (every inlet's amounts, the
    extents, the spec values); inputs that are formed already, and those of a point without
    extents, as they are."""
    if not extents or len(inputs) == width + 2:
        return inputs
    fed = width * inlets
    amounts = [sum(inputs[c:fed:width]) for c in range(width)]
    for extent, xi in zip(extents, inputs[fed:-2], strict=True):
        for c, p, q in extent.stoichiometry:
            amounts[c] += p / q * xi
    return (*amounts, *inputs[-2:])


def negative(inputs: Sequence[float]) -> bool:
    """Whether a formed amount is below 0."""
    return any(n < 0.0 for n in inputs[:-2])


def widened(
    found: PointEvaluation, width: int, inlets: int, extents: Sequence[Extent]
) -> PointEvaluation:
    """`found`, whose rows are over the formed inputs, with its rows over the point's own."""
    if not extents:
        return found

    def wide(row: Sequence[float]) -> tuple[float, ...]:
        along = (sum(p / q * row[c] for c, p, q in e.stoichiometry) for e in extents)
        return (*(tuple(row[:width]) * inlets), *along, *row[width:])

    def rows(given: Sequence[Sequence[float]]) -> tuple[tuple[float, ...], ...]:
        return tuple(wide(row) for row in given)

    missing = set(found.no_derivative)
    reached = [any(c in missing for c, _, _ in e.stoichiometry) for e in extents]
    without = [k * width + c for k in range(inlets) for c in sorted(missing)]
    without += [inlets * width + j for j, hit in enumerate(reached) if hit]
    return replace(
        found,
        jacobian=rows(found.jacobian),
        phase_amount_rows=tuple(rows(slot) for slot in found.phase_amount_rows),
        phase_enthalpy_rows=rows(found.phase_enthalpy_rows),
        phase_volume_rows=rows(found.phase_volume_rows),
        no_derivative=tuple(without),
    )
