"""The dynamic branch of the v2 unit compiler (ADR 0066 D2 to D4, Amendment 1 A-3, A-5).

A unit bound in dynamic mode owns its holdups and rate states as variables and pairs each of its
`holdup_balance` and `state_rate` rows with the one it gives the rate of. `lowered_map` lowers
those pairs to compiled row ids, in `equation_ids` order: the map of the metadata and of
the structure document v2. It is `None` for a steady problem, never empty. `contents_inputs`
gives the variables of a state point over a volume's contents. The mass matrix M of the dynamic
residual G = F(x) - M x' is the selection `mass_entries`, built from the map alone. The module
imports no compiler layer: the quantity kinds' dimensions are an argument (`kinds`).

`differential_map_invalid(<reason>)` refuses a contribution that breaks D4, a defect of the unit.
Besides `serialize.differential_map_problem`'s reasons:

- `steady_unit`: a unit bound in steady mode has a pair, a `state_rate` row, a discrete state or an
  event;
- `unpaired_row`: a differential row of a dynamic unit has no pair;
- `holdup_kind`: a pair names an unregistered kind, or its column is of another quantity kind;
- `column_role`: a pair's column has another role than the pair's kind (`holdup`, `rate_state`);
- `dimension`: the row's dimension is not the column's per time;
- `volume_amounts`: the columns of the `amount` pairs, in the order of the rows, are not the
  `amounts` of the control volumes. A volume's `amounts` follow the carried order of its inlet
  (`application.v2_dynamic_units.layout_refusal`), so the rows and their columns do too;
- `discrete_state`: a real-valued state is not a parameter of the unit, or not at its initial value.

Refused `construct_unavailable(<construct>, X26)` (A-5): `transfers:<instance>`,
`zero_holdup_form:<instance>:<cv>`, a pair of a non-material kind, `holdup_kind:<kind>`, and an
integer-valued state, `discrete_state:<id>`: no row of the compiler is selected by one yet
(DECISION F7-WO5-5).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import replace
from types import MappingProxyType
from typing import TYPE_CHECKING, Final

from openflowsheet.units_v2.types import (
    ContributionV2,
    HoldupDecl,
    OwnedVariable,
    RowSpecV2,
    StatePointRequest,
    UnitDeclaration,
)

if TYPE_CHECKING:
    from openflowsheet.compiled import DifferentialPair

__all__ = [
    "DYNAMIC_FOUNDATION",
    "HOLDUP_COLUMN_KINDS",
    "NON_MATERIAL_KINDS",
    "contents",
    "lowered_map",
    "mass_entries",
    "per_time",
    "state_dimension",
    "unavailable",
    "unit_problem",
]

#: The package that builds what A-5 leaves out.
DYNAMIC_FOUNDATION: Final = "X26"
#: The material holdup kinds and the quantity kind of their column; an attribute's is that of the
#: attribute held. The registered descriptors (`registry/builtin/units.json`) say the same.
HOLDUP_COLUMN_KINDS: Final[Mapping[str, str | None]] = MappingProxyType(
    {"amount": "amount", "attribute": None, "internal_energy": "energy"}
)
#: The registered kinds that are not material: walls and rotors, X26's.
NON_MATERIAL_KINDS: Final = frozenset({"wall_energy", "angular_momentum"})
_DIFFERENTIAL: Final = frozenset({"holdup_balance", "state_rate"})
_TIME_INDEX: Final = 2


def per_time(dimension: Sequence[int], power: int) -> tuple[int, ...]:
    """`dimension` with its time exponent (ADR 0001 D1.2's order) lowered by `power`."""
    return tuple(
        exponent - power if index == _TIME_INDEX else exponent
        for index, exponent in enumerate(dimension)
    )


def state_dimension(kind: str, kinds: Mapping[str, tuple[int, ...]]) -> tuple[int, ...] | None:
    """The dimension of a column of `kind`: a quantity kind, or `integral(<kind>)`, the rendered
    kind of a rate state that integrates one over time (A-3b); `None` for any other text."""
    integrated = kind.startswith("integral(") and kind.endswith(")")
    inner = kind[len("integral(") : -1] if integrated else kind
    if inner not in kinds:
        return None
    return per_time(kinds[inner], -1 if integrated else 0)


def unavailable(instance: str, contribution: ContributionV2) -> list[str]:
    """The constructs of `contribution` that A-5 leaves to X26."""
    found = [f"transfers:{instance}"] if contribution.transfers else []
    found += [
        f"zero_holdup_form:{instance}:{volume.cv}"
        for volume in contribution.holdups
        if volume.zero_holdup_form is not None
    ]
    found += [f"discrete_state:{s.id}" for s in contribution.discrete_states if s.values]
    kinds = {pair.holdup_kind for pair in contribution.differential_pairs}
    return found + [f"holdup_kind:{kind}" for kind in sorted(NON_MATERIAL_KINDS) if kind in kinds]


def contents(contribution: ContributionV2, request: StatePointRequest) -> HoldupDecl:
    """The control volume whose contents `request` (amounts `("holdup", <cv>)`) is a point of."""
    for volume in contribution.holdups:
        if request.amounts == ("holdup", volume.cv):
            if volume.side != request.side:
                raise ValueError(f"point {request.id!r} is not on the side of volume {volume.cv!r}")
            return volume
    raise ValueError(f"point {request.id!r} names no declared control volume: {request.amounts}")


def _holds(holdup_kind: str, quantity_kind: str) -> bool:
    """Whether a column of `quantity_kind` can be a holdup of `holdup_kind`."""
    if holdup_kind not in HOLDUP_COLUMN_KINDS:
        return False
    return HOLDUP_COLUMN_KINDS[holdup_kind] in (None, quantity_kind)


def _pair_problem(
    pair: DifferentialPair,
    rows: Mapping[str, RowSpecV2],
    owned: Mapping[str, OwnedVariable],
    kinds: Mapping[str, tuple[int, ...]],
) -> str | None:
    if pair.row not in rows:
        return "unknown_row"
    if pair.column not in owned:
        return "unknown_column"
    variable = owned[pair.column]
    if pair.holdup_kind is not None and not _holds(pair.holdup_kind, variable.quantity_kind):
        return "holdup_kind"
    if variable.role != pair.kind:
        return "column_role"
    column = state_dimension(variable.quantity_kind, kinds)
    if column is None or per_time(column, 1) != tuple(rows[pair.row].dimension):
        return "dimension"
    return None


def _amounts_in_row_order(contribution: ContributionV2, rows: Iterable[str]) -> bool:
    """Whether each volume's `amounts` are its `amount` pairs' columns in the order of `rows`,
    and no such column is outside every volume."""
    column = {p.row: p.column for p in contribution.differential_pairs if p.holdup_kind == "amount"}
    found = [column[row] for row in rows if row in column]
    declared = [volume.amounts for volume in contribution.holdups]
    per_volume = [tuple(vid for vid in found if vid in amounts) for amounts in declared]
    return per_volume == declared and len(found) == sum(map(len, declared))


def unit_problem(
    decl: UnitDeclaration, contribution: ContributionV2, kinds: Mapping[str, tuple[int, ...]]
) -> str | None:
    """The first of the module docstring's reasons that holds for one unit; `kinds` is the
    dimension of each quantity kind."""
    rows = {row.equation.equation_id: row for row in contribution.rows}
    paired = {pair.row for pair in contribution.differential_pairs}
    found = {name: row.equation.accumulation for name, row in rows.items()}
    if decl.mode == "steady":
        # A steady unit's `holdup_balance` row stays algebraic (A-3).
        timed = contribution.discrete_states or contribution.event_functionals
        return "steady_unit" if paired or timed or "state_rate" in found.values() else None
    if {name for name, kind in found.items() if kind in _DIFFERENTIAL} - paired:
        return "unpaired_row"
    parameters = dict(contribution.parameters)
    if any(
        s.values is None and parameters.get(s.id) != s.initial for s in contribution.discrete_states
    ):
        return "discrete_state"
    owned = {variable.vid: variable for variable in contribution.owned_variables}
    problems = (_pair_problem(p, rows, owned, kinds) for p in contribution.differential_pairs)
    reason = next(filter(None, problems), None)
    if reason is None and not _amounts_in_row_order(contribution, rows):
        return "volume_amounts"
    return reason


def lowered_map(
    units: Sequence[tuple[UnitDeclaration, ContributionV2]], equation_ids: Sequence[str]
) -> tuple[DifferentialPair, ...] | None:
    """The pairs of `units`, each valid by `unit_problem`, over compiled row ids in `equation_ids`
    order; `None` for a problem without a differential row."""
    position = {row: index for index, row in enumerate(equation_ids)}
    pairs = [
        replace(pair, row=f"{decl.instance}.{pair.row}")
        for decl, contribution in units
        for pair in contribution.differential_pairs
    ]
    return tuple(sorted(pairs, key=lambda pair: position[pair.row])) or None


def mass_entries(
    pairs: Sequence[DifferentialPair], variable_ids: Sequence[str], equation_ids: Sequence[str]
) -> tuple[tuple[int, int, float], ...]:
    """The stored entries (row index, column index, 1.0) of M (D4): a constant selection, in the
    map's order. Thermodynamics never enters it."""
    row = {name: index for index, name in enumerate(equation_ids)}
    column = {name: index for index, name in enumerate(variable_ids)}
    return tuple((row[pair.row], column[pair.column], 1.0) for pair in pairs)
