"""F4-WO4a test support: a v2 policy's D6 constants, a material model over one composition, and
the point request shapes the tests use."""

from __future__ import annotations

from typing import Any, Final

from compose_support import SUBSTREAM, legacy_lock, method

from openflowsheet.material.model import (
    Composition,
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    StateInputs,
)
from openflowsheet.material.scales import energy_scales
from openflowsheet.methods.compose import compose
from openflowsheet.methods.lock_view import DataLock

ELEMENTAL: Final = "ELEMENTAL-ref-v1"
#: D6's registered constants: c_ref = 2.0e3 J/(kg K), ΔT_ref = 100 K; s_T = 100 K.
POLICY: Final[dict[str, Any]] = {
    "scales": {"specific_enthalpy": 2.0e5, "temperature": 100.0},
    "energy_check": {"capacity_ref": 2.0e3, "delta_T_ref": 100.0},
}
TP: Final = (("T", "temperature"), ("P", "pressure"))
PH: Final = (("h", "specific_enthalpy"), ("P", "pressure"))
PS: Final = (("s", "specific_entropy"), ("P", "pressure"))
OUTPUTS: Final = OutputRequest(per_phase=("h", "v"), mixture=("T", "enthalpy_flow"))


def model_of(
    identifier: str, convention: str | None = ELEMENTAL, lock: DataLock | None = None
) -> MaterialModel:
    """A material model over one fresh composition of `identifier` on `lock` (default: its
    legacy lock, `compose_support.METHODS`)."""
    descriptor = method(identifier)
    data = lock or legacy_lock(identifier)
    provider = compose(descriptor, data, SUBSTREAM, convention=convention)
    composition = Composition(SUBSTREAM, descriptor.id, descriptor.version, provider)
    return MaterialModel(data, [composition], energy_scales(POLICY))


def point(
    model: MaterialModel,
    point_id: str,
    spec: tuple[tuple[str, str], tuple[str, str]],
    phase: str,
    components: int,
    outputs: OutputRequest = OUTPUTS,
) -> None:
    names = tuple(f"{point_id}_n{i}" for i in range(components))
    values = (f"{point_id}_{spec[0][0]}", f"{point_id}_{spec[1][0]}")
    model.state_point(
        point_id, StateInputs((names,), values), spec, SUBSTREAM, PhasePolicy((phase,)), outputs
    )
