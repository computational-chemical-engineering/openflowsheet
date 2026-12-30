"""The dynamic branch of the v2 unit compiler (ADR 0066 D2 to D4, Amendment 1 A-3, A-5).

A unit bound in dynamic mode owns its holdups and rate states as variables and pairs each of its
`holdup_balance` and `state_rate` rows with the one it gives the rate of. `lowered_map` lowers
those pairs to compiled row ids, in `equation_ids` order: the map of the metadata and of
the structure document v2. It is `None` for a steady problem, never empty. `contents_inputs`
gives the variables of a state point over a volume's contents. The mass matrix M of the dynamic
residual G = F(x) - M x' is the selection `mass_entries`, built from the map alone. The module
imports no compiler layer: the quantity kinds' dimensions are an argument (`kinds`).

`differential_map_invalid(<reason>, <instance>, <row>)` refuses a contribution that breaks D4, a
defect of the unit's code. Besides `serialize.differential_map_problem`'s reasons:

- `steady_unit`: a unit bound in steady mode has a pair, a `state_rate` row, a discrete state or an
  event;
- `unpaired_row`: a differential row of a dynamic unit has no pair;
- `holdup_kind`: a pair names an unregistered kind, or its column is of another quantity kind;
- `column_role`: a pair's column has another role than the pair's kind (`holdup`, `rate_state`);
- `column_index`: a holdup's column has another index than its row: the text in the brackets of
  `a_hold[<k>]` is that of `~A[<k>]`. A row without brackets has a column without an index, or is
  the only one of its kind of holdup: a unit names a single component's row without it. Two
  attributes exchanged differ in nothing else, and the run would close its ledger. The volume is
  not compared: no unit has two (X13 or X26 adds it);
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

import re
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import replace
from types import MappingProxyType
from typing import TYPE_CHECKING, Final

from openflowsheet.registry.tokens import Coded
from openflowsheet.serialize import PAIR_ACCUMULATION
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
    "carried",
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


type _Found = tuple[str, str | None]
"""A reason of the module docstring and the row it holds for, where it is one row's."""


def _index(name: str) -> tuple[str, ...]:
    """The index of a row id or a rendered `VariableId`, whose other parts have no bracket. Of
    several parts a `VariableId` has `[k][c]`; a row id may have `[k,c]` too."""
    inside = name.partition("[")[2].removesuffix("]")
    return tuple(re.split(r"\]\[|,", inside)) if inside else ()


def carried(volume: HoldupDecl) -> tuple[str, ...]:
    """The ids that `volume`'s amounts carry, in order: the last index of each column."""
    return tuple(_index(amount)[-1] for amount in volume.amounts)


def _misindexed(pairs: Sequence[DifferentialPair]) -> Iterator[_Found]:
    """The holdup rows whose column has another index."""
    alone = {kind for kind, n in Counter(pair.holdup_kind for pair in pairs).items() if n == 1}
    for pair in pairs:
        row, column = _index(pair.row), _index(pair.column)
        unnamed = not row and pair.holdup_kind in alone
        if pair.kind == "holdup" and row != column and not unnamed:
            yield "column_index", pair.row


def _pair_problem(
    pair: DifferentialPair,
    row: RowSpecV2,
    variable: OwnedVariable,
    kinds: Mapping[str, tuple[int, ...]],
) -> str | None:
    if pair.holdup_kind is not None and not _holds(pair.holdup_kind, variable.quantity_kind):
        return "holdup_kind"
    column = state_dimension(variable.quantity_kind, kinds)
    if column is None or per_time(column, 1) != tuple(row.dimension):
        return "dimension"
    if row.equation.accumulation != PAIR_ACCUMULATION[pair.kind]:
        return "accumulation"
    return "column_role" if variable.role != pair.kind else None


def _pair_problems(
    contribution: ContributionV2,
    rows: Mapping[str, RowSpecV2],
    kinds: Mapping[str, tuple[int, ...]],
) -> Iterator[_Found]:
    owned = {variable.vid: variable for variable in contribution.owned_variables}
    named: set[str] = set()
    for pair in contribution.differential_pairs:
        if pair.row not in rows:
            yield "unknown_row", pair.row
        elif pair.column not in owned:
            yield "unknown_column", pair.row
        elif pair.row in named:
            yield "repeated_row", pair.row
        elif pair.column in named:
            yield "repeated_column", pair.row
        elif reason := _pair_problem(pair, rows[pair.row], owned[pair.column], kinds):
            yield reason, pair.row
        named |= {pair.row, pair.column}


def _misplaced_amounts(contribution: ContributionV2, rows: Iterable[str]) -> Iterator[_Found]:
    """The columns of the `amount` pairs, in the order of `rows`, against the volumes' `amounts`."""
    column = {p.row: p.column for p in contribution.differential_pairs if p.holdup_kind == "amount"}
    left = [list(volume.amounts) for volume in contribution.holdups]
    for row in rows:
        if row not in column:
            continue
        of_volume = next((amounts for amounts in left if amounts[:1] == [column[row]]), None)
        if of_volume is None:
            yield "volume_amounts", row
        else:
            del of_volume[0]
    if any(left):
        yield "volume_amounts", None


def _dynamic_problems(
    contribution: ContributionV2, kinds: Mapping[str, tuple[int, ...]]
) -> Iterator[_Found]:
    rows = {row.equation.equation_id: row for row in contribution.rows}
    paired = {pair.row for pair in contribution.differential_pairs}
    for name, row in rows.items():
        if row.equation.accumulation in _DIFFERENTIAL and name not in paired:
            yield "unpaired_row", name
    parameters = dict(contribution.parameters)
    for state in contribution.discrete_states:
        if state.values is None and parameters.get(state.id) != state.initial:
            yield "discrete_state", None
    yield from _pair_problems(contribution, rows, kinds)
    yield from _misindexed(contribution.differential_pairs)
    yield from _misplaced_amounts(contribution, rows)


def _steady_problems(contribution: ContributionV2) -> Iterator[_Found]:
    """A steady unit's `holdup_balance` row stays algebraic (A-3)."""
    for pair in contribution.differential_pairs:
        yield "steady_unit", pair.row
    for row in contribution.rows:
        if row.equation.accumulation == "state_rate":
            yield "steady_unit", row.equation.equation_id
    if contribution.discrete_states or contribution.event_functionals:
        yield "steady_unit", None


def unit_problem(
    decl: UnitDeclaration, contribution: ContributionV2, kinds: Mapping[str, tuple[int, ...]]
) -> Coded | None:
    """`differential_map_invalid` with the first of the module docstring's reasons that holds for
    one unit, its instance and its row; `kinds` is the dimension of each quantity kind."""
    steady = decl.mode == "steady"
    problems = _steady_problems(contribution) if steady else _dynamic_problems(contribution, kinds)
    found = next(problems, None)
    if found is None:
        return None
    reason, row = found
    named = {} if row is None else {"row": row}
    return Coded("differential_map_invalid", {"reason": reason, "instance": decl.instance, **named})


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
