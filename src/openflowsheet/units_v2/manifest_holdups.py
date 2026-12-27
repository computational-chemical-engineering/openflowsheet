"""The differential rows of a `ModelManifest` v2 and their columns (ADR 0066 D2 to D4, A-3).

`differential_problem` returns the pointer, relative to the manifest, of the first problem. A
manifest without the mode `dynamic` owns no holdup: its `holdup_balance` rows stay algebraic (they
place the entries of PTC's mass matrix) and are not judged here. It has no `state_rate` row.

In a manifest with the mode `dynamic` every differential row gives the rate of one column of its
own, and every column has its row:

- a `state_rate` row names, by its `state.symbol`, an `r` variable of the state's quantity kind,
  which no other row names; `state.dimension` is that kind's;
- a `holdup_balance` row holds what its control volume declares: a non-material kind the volume
  lists, an internal energy only where `energy` is true, and each (volume, kind, index) once;
- its column is an internal variable of the kind's field (`N` for `amount`, `A` for `attribute`,
  `U` for `internal_energy`, else `K`), of the kind's quantity kind and with the row's index. Two
  rows need two variables; one `K` variable with `index: holdup_kind` serves a whole volume;
- the row's `dimension` is the column's with the time exponent lowered by one (D3).

The schema's own shapes and the rules that a control volume exists and a holdup kind is registered
are checked before (`units_v2.manifest`).
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from types import MappingProxyType
from typing import Any, Final

from openflowsheet.units import KINDS
from openflowsheet.units_v2.holdups import HOLDUP_COLUMN_KINDS, per_time, state_dimension

__all__ = ["HOLDUP_FIELDS", "NON_MATERIAL_COLUMNS", "differential_problem"]

#: ADR 0066 D2: the internal-variable field of a holdup kind's columns; `K` for any other kind.
HOLDUP_FIELDS: Final[Mapping[str, str]] = MappingProxyType(
    {"amount": "N", "attribute": "A", "internal_energy": "U"}
)
#: The quantity kind, where one fits, and the dimension of a non-material holdup, as in the
#: registered descriptors (`registry/builtin/units.json`). A kind that is not here is not judged.
NON_MATERIAL_COLUMNS: Final[Mapping[str, tuple[str | None, tuple[int, ...]]]] = MappingProxyType(
    {"wall_energy": ("energy", KINDS["energy"]), "angular_momentum": (None, (2, 1, -1, 0, 0, 0, 0))}
)

_Row = tuple[int, Mapping[str, Any]]


def differential_problem(manifest: Mapping[str, Any]) -> str | None:
    """The first problem of the module docstring's rules, or `None`."""
    if "dynamic" not in manifest["modes"]:
        return next(
            (f"/rows/{i}/accumulation/kind" for i, _ in _rows(manifest, "state_rate")), None
        )
    problems = (*_state_rows(manifest), *_holdup_rows(manifest), *_columns(manifest))
    return next(iter(problems), None)


def _rows(manifest: Mapping[str, Any], accumulation: str) -> list[_Row]:
    return [
        (index, row)
        for index, row in enumerate(manifest["rows"])
        if row["accumulation"]["kind"] == accumulation
    ]


def _variables(manifest: Mapping[str, Any], fields: str) -> list[_Row]:
    return [
        (index, variable)
        for index, variable in enumerate(manifest["internal_variables"])
        if variable["field"] in fields
    ]


# -- rate states -----------------------------------------------------------------------------------


def _state_rows(manifest: Mapping[str, Any]) -> Iterator[str]:
    kinds = {v["name"]: v["quantity_kind"] for _, v in _variables(manifest, "r")}
    named: set[str] = set()
    for index, row in _rows(manifest, "state_rate"):
        state, where = row["accumulation"]["state"], f"/rows/{index}/accumulation/state"
        symbol = state["symbol"]
        dimension = state_dimension(state["quantity_kind"], KINDS)
        if kinds.get(symbol) != state["quantity_kind"] or symbol in named:
            yield f"{where}/symbol"
        elif dimension is None:
            yield f"{where}/quantity_kind"
        elif tuple(state["dimension"]) != dimension:
            yield f"{where}/dimension"
        elif tuple(row["dimension"]) != per_time(dimension, 1):
            yield f"/rows/{index}/dimension"
        named.add(symbol)
    for index, variable in _variables(manifest, "r"):
        if variable["name"] not in named:
            yield f"/internal_variables/{index}"


# -- holdups ---------------------------------------------------------------------------------------


def _field(holdup: Mapping[str, Any]) -> str:
    return HOLDUP_FIELDS.get(holdup["kind"], "K")


def _index(variable: Mapping[str, Any]) -> str | None:
    """The index of a column among those of its volume and holdup kind."""
    index: str | None = variable.get("index")
    return None if index == "holdup_kind" else index


def _undeclared(holdup: Mapping[str, Any], volume: Mapping[str, Any] | None) -> bool:
    """Whether the volume does not hold this kind. A volume that is not there is another rule's."""
    if volume is None:
        return False
    if holdup["kind"] == "internal_energy":
        return not volume["energy"]
    listed = {entry["kind"] for entry in volume["non_material"]}
    return _field(holdup) == "K" and holdup["kind"] not in listed


def _rates(holdup: Mapping[str, Any], columns: Sequence[_Row]) -> set[tuple[int, ...]] | None:
    """The dimensions a row of `holdup` can have; `None` for a kind this module does not know."""
    kind = holdup["kind"]
    if kind in NON_MATERIAL_COLUMNS:
        return {per_time(NON_MATERIAL_COLUMNS[kind][1], 1)}
    if kind not in HOLDUP_COLUMN_KINDS:
        return None
    named = HOLDUP_COLUMN_KINDS[kind]
    kinds = {v["quantity_kind"] for _, v in columns} if named is None else {named}
    found = (state_dimension(kind, KINDS) for kind in kinds)
    return {per_time(dimension, 1) for dimension in found if dimension is not None}


def _holdup_rows(manifest: Mapping[str, Any]) -> Iterator[str]:
    volumes = {volume["id"]: volume for volume in manifest["control_volumes"]}
    seen: set[tuple[str, str, str | None]] = set()
    for index, row in _rows(manifest, "holdup_balance"):
        holdup, where = row["accumulation"]["holdup"], f"/rows/{index}/accumulation/holdup"
        of_field = _variables(manifest, _field(holdup))
        columns = [entry for entry in of_field if _index(entry[1]) == holdup["index"]]
        rates = _rates(holdup, columns)
        key = holdup["cv"], holdup["kind"], holdup["index"]
        if not of_field or _undeclared(holdup, volumes.get(holdup["cv"])):
            yield f"{where}/kind"
        elif key in seen:
            yield where
        elif not columns or row.get("index") != holdup["index"]:
            yield f"{where}/index"
        elif rates is not None and tuple(row["dimension"]) not in rates:
            yield f"/rows/{index}/dimension"
        seen.add(key)


def _quantity_kinds(holdups: Sequence[Mapping[str, Any]]) -> set[str | None]:
    """The quantity kinds a column of these rows may have; with `None` in it, any."""
    known = {**HOLDUP_COLUMN_KINDS, **{k: named for k, (named, _) in NON_MATERIAL_COLUMNS.items()}}
    return {known.get(holdup["kind"]) for holdup in holdups}


def _columns(manifest: Mapping[str, Any]) -> Iterator[str]:
    """The columns against their rows: of one field and index, as many as there are rows."""
    rows: dict[tuple[str, str | None], list[_Row]] = {}
    for index, row in _rows(manifest, "holdup_balance"):
        holdup = row["accumulation"]["holdup"]
        rows.setdefault((_field(holdup), holdup["index"]), []).append((index, holdup))
    free = dict(rows)
    for index, variable in _variables(manifest, "NAUK"):
        group = variable["field"], _index(variable)
        kinds = _quantity_kinds([holdup for _, holdup in rows.get(group, ())])
        if not free.get(group):
            yield f"/internal_variables/{index}"
        elif None not in kinds and variable["quantity_kind"] not in kinds:
            yield f"/internal_variables/{index}/quantity_kind"
        else:
            free[group] = _left(free[group], variable)
    for index, _ in sorted(entry for left in free.values() for entry in left):
        yield f"/rows/{index}/accumulation/holdup/cv"


def _left(rows: Sequence[_Row], variable: Mapping[str, Any]) -> list[_Row]:
    """The rows of `variable`'s group that it does not serve: it serves the first, and with
    `index: holdup_kind` every one of the first's volume."""
    first, *others = rows
    if variable.get("index") != "holdup_kind":
        return others
    return [entry for entry in others if entry[1]["cv"] != first[1]["cv"]]
