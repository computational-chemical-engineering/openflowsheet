"""The phase service (ADR 0064 D1; LINE07-slice D-S3, F5-S1): one component, specs TP, PH, PS.

This layer was introduced by package F5 (ADR 0064).

`flash` discovers a point's active phase set by D1's bracketed search over the method's TP flash
and solves the equilibrium at it (`fixed_set`: π = 1 through `material/point_solve.py`, the one
π = 1 solver; π = 2 by D1's C = 1 reduction); `stability` is the scalar test, claim `exact`;
`order` and `labels` give Q4.R3's canonical order and the phase ids. More than one component with
z > 0 is refused `construct_unavailable(flash:multicomponent, F5-WO2)`.

This package imports `material` (below it); `material.model` imports it to open its
`candidates: "method"` points.
"""

from __future__ import annotations

from openflowsheet.phase.flash import flash
from openflowsheet.phase.stability import stability
from openflowsheet.phase.types import (
    EquilibriumResult,
    FlashBasis,
    FlashError,
    FlashRefusedError,
    PhaseOutlet,
    StabilityReport,
)

__all__ = [
    "EquilibriumResult",
    "FlashBasis",
    "FlashError",
    "FlashRefusedError",
    "PhaseOutlet",
    "StabilityReport",
    "flash",
    "stability",
]
