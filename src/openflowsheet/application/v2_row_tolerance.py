"""A row's own residual tolerance (`RowSpecV2.tolerance`) against its kind's in the policy (ADR 0084
D6; `docs/design/X27-external-models.md` section 5.3; review X27-R1, M1)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from openflowsheet.registry import default_registry
from openflowsheet.registry.tokens import Coded
from openflowsheet.units_v2.compile import CompiledUnitsV2, UnitToCompile, row_id

__all__ = ["tolerance_refusals"]


def _external(unit: UnitToCompile) -> bool:
    """Whether the unit's registered manifest, not its code, says `external_process`."""
    model = unit.model
    entry = default_registry().resolve("unit_model", model.model_id, model.version)
    return bool(entry.document["payload"]["execution"]["class"] == "external_process")


def tolerance_refusals(
    compiled: CompiledUnitsV2, units: Sequence[UnitToCompile], kind_tolerance: Mapping[str, float]
) -> list[Coded]:
    """`row_tolerance_unsupported(<row>, <tolerance>, <kind's>)` of each row above `kind_tolerance`
    (by row id) whose unit is not an external model: such a unit would loosen its own check."""
    found: list[Coded] = []
    for unit, declared in zip(units, compiled.declarations, strict=True):
        rows = [row_id(declared.instance, row) for row in declared.rows]
        own = {row: compiled.rows[row].tolerance for row in rows}
        above = {r: t for r, t in own.items() if t is not None and t > kind_tolerance[r]}
        if above and not _external(unit):
            found += [
                Coded(
                    "row_tolerance_unsupported",
                    {"row": row, "tolerance": repr(t), "kind_tolerance": repr(kind_tolerance[row])},
                )
                for row, t in above.items()
            ]
    return found
