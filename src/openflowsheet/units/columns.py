"""The SI unit of a column of a flowsheet's problem, by its kind.

A column's kind is a quantity kind (`KIND_SI_UNITS`), `entropy_flow`, which a manifest alone may
use, or `integral(<kind>)`, a quantity integrated over time (ADR 0066 Amendment 1, A-3b).
"""

from __future__ import annotations

from typing import Final

from openflowsheet.units import KIND_SI_UNITS

__all__ = ["column_unit"]

_ENTROPY_FLOW: Final = {"entropy_flow": "W/K"}
_INTEGRAL: Final = "integral("
#: What a rate or a plain number is after an integration over seconds.
_INTEGRATED: Final = {
    "1": "s",
    "1/s": "1",
    "K": "K s",
    "Pa": "Pa s",
    "W": "J",
    "W/K": "J/K",
    "kg/s": "kg",
    "mol/s": "mol",
}


def column_unit(kind: str) -> str | None:
    """`None` for a kind that no table names."""
    if kind.startswith(_INTEGRAL) and kind.endswith(")"):
        inner = column_unit(kind[len(_INTEGRAL) : -1])
        return None if inner is None else _INTEGRATED.get(inner, f"({inner}) s")
    return KIND_SI_UNITS.get(kind) or _ENTROPY_FLOW.get(kind)
