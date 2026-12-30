"""The rows and pairs of a unit that holds something (ADR 0066 D2 to D4).

`balance` and `rate` give a differential row, of a held amount or energy and of a rate state, and
`closure` an algebraic row beside them; `held_pair` and `rate_pair` give the pair that names the
row's column. A unit module takes them from here, since ADR 0065 D16's import rule keeps the
compiler's modules out of `std.*`, as `units_v2.types.algebraic_row` does for a steady unit.
`manifest_row` is a row's entry in the manifest.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from openflowsheet.units import dimension_of
from openflowsheet.units_v2.types import RowSpecV2, algebraic_row

if TYPE_CHECKING:
    from openflowsheet.compiled import DifferentialPair, RowAccumulation

__all__ = ["balance", "closure", "held_pair", "manifest_row", "rate", "rate_pair"]


def _differential(row: str, build: Any, kind: str, accumulation: RowAccumulation) -> RowSpecV2:
    from openflowsheet.compile.spec import EquationSpec

    return RowSpecV2(EquationSpec(row, build, accumulation), kind, dimension_of(kind))


def balance(row: str, build: Any, kind: str) -> RowSpecV2:
    """The balance of a control volume: `build` is what enters less what leaves, of `kind`."""
    return _differential(row, build, kind, "holdup_balance")


def rate(row: str, build: Any, kind: str) -> RowSpecV2:
    """The rate `build`, of `kind`, of a state that no ledger holds."""
    return _differential(row, build, kind, "state_rate")


def closure(row: str, build: Any, kind: str) -> RowSpecV2:
    """An algebraic row of `kind`, with that kind's dimension."""
    return algebraic_row(row, build, kind, dimension_of(kind))


def held_pair(row: str, column: str, holdup_kind: str) -> DifferentialPair:
    """The `balance` row `row` gives the rate of `column`, of a registered holdup kind."""
    from openflowsheet.compiled import DifferentialPair

    return DifferentialPair(row, column, "holdup", holdup_kind)


def rate_pair(row: str, column: str) -> DifferentialPair:
    """The `rate` row `row` gives the rate of the state `column`."""
    from openflowsheet.compiled import DifferentialPair

    return DifferentialPair(row, column, "rate_state", None)


def manifest_row(
    row: str,
    kind: str,
    statement: str,
    accumulation: Mapping[str, Any] | None = None,
    index: str | None = None,
) -> dict[str, Any]:
    """The manifest's entry of `row`; `accumulation` says what a differential one is of."""
    entry: dict[str, Any] = {
        "id": row,
        "accumulation": dict(accumulation or {"kind": "algebraic"}),
        "quantity_kind": kind,
        "dimension": list(dimension_of(kind)),
        "statement": statement,
    }
    return entry if index is None else {**entry, "index": index}
