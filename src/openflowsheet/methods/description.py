"""`MethodDescription` (ADR 0063 D2): what `describe_method()` returns beside the frozen
`describe()`.

`describe()` keeps the frozen `PropertyCapabilities`; the v2 fields a composed method has and a
legacy provider does not live here: the fluid model (`split` or `single`, Q4.R6), the phase
models with their supports (Q4.R8: the components a phase model covers), the vocabulary version,
the attributes read, the convention with its shifts and bridges, the native convention and the
boundary records.

F4-WO3 fills the convention (ADR 0063 D4, `methods/convention.py`): on `ELEMENTAL-ref-v1` the
shifts, the S shifts, the bridges and the `entropy_datum` notices of the composition; on the
native convention all of them are empty. `boundary_records` stays empty until F4-WO4 (D5).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from openflowsheet.methods.convention import AnchorValue
    from openflowsheet.registry.tokens import Coded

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
    #: `anchor_bridged(<m>, <c>, <a>-><φ>)` (Q2.R8), in substream order.
    bridges: tuple[Coded, ...]
    native_convention: str
    boundary_records: tuple[str, ...]
    #: Δˢ_{m,c} by component (Q2.R10 (a)); a component without an S shift is absent.
    entropy_shifts: Mapping[str, float]
    #: `entropy_datum(<c>)` (Q2.R10 (a)), in substream order.
    notices: tuple[Coded, ...]
    #: c -> the refusal of its s and g (`anchor_unavailable`, cause `entropy_bridge_missing`).
    entropy_refused: Mapping[str, Coded]
    #: c -> (the phase evaluated, the native anchor value) (D4 step 2); empty when native.
    anchors: Mapping[str, tuple[str, AnchorValue]]
