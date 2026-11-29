"""`MethodDescription` (ADR 0063 D2): what `describe_method()` returns beside the frozen
`describe()`.

`describe()` keeps the frozen `PropertyCapabilities`; the v2 fields a composed method has and a
legacy provider does not live here: the fluid model (`split` or `single`, Q4.R6), the phase
models with their supports (Q4.R8: the components a phase model covers), the vocabulary version,
the attributes read, the convention with its shifts and bridges, the native convention and the
boundary records.

F4-WO2 composes no convention: a composition's `convention` is its native one, `shifts`,
`bridges` and `boundary_records` are empty (F4-WO3 fills them, ADR 0063 D4; DECISION F4-WO2-3).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

__all__ = ["FluidModel", "MethodDescription", "PhaseModel"]

type FluidModel = Literal["split", "single"]


@dataclass(frozen=True, slots=True)
class PhaseModel:
    """One phase model of a composed method: its phase family and its support (Q4.R8)."""

    phase: str
    #: The substream's components the model covers, in substream order.
    support: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class MethodDescription:
    """ADR 0063 D2's `describe_method()` result."""

    fluid_model: FluidModel
    phase_models: tuple[PhaseModel, ...]
    vocabulary_version: str
    attributes_read: tuple[str, ...]
    convention: str
    #: Δ_{m,c} by component (Q2.R3), constants of the composition.
    shifts: Mapping[str, float]
    bridges: tuple[str, ...]
    native_convention: str
    boundary_records: tuple[str, ...]
