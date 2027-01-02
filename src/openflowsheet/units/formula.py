"""The chemical formula of a component record (ADR 0061 D3, D7) and of an external model's
description (ADR 0084), read as counts of atoms."""

from __future__ import annotations

import json
import re
from functools import cache

from openflowsheet.resources import packaged

#: D7: a formula read as element symbols with optional counts (`CH3OH`), in any order; whole-string
#: (`fullmatch`), so a trailing newline never passes.
_FORMULA: re.Pattern[str] = re.compile(r"(?:[A-Z][a-z]?[0-9]*)+")
_FORMULA_TERM: re.Pattern[str] = re.compile(r"([A-Z][a-z]?)([0-9]*)")


@cache
def element_symbols() -> frozenset[str]:
    """D3: the 118 element symbols, the record schema's `$defs/elements/propertyNames/enum`."""
    schema = json.loads(packaged("schemas/record-v2.schema.json").read_text(encoding="utf-8"))
    return frozenset(schema["$defs"]["elements"]["propertyNames"]["enum"])


def formula_counts(formula: str) -> dict[str, int] | None:
    """The element counts a formula states (`CH3OH`: C 1, H 4, O 1); `None` when it is not a
    sequence of element symbols with optional counts."""
    if _FORMULA.fullmatch(formula) is None:
        return None
    counts: dict[str, int] = {}
    symbols = element_symbols()
    for symbol, count in _FORMULA_TERM.findall(formula):
        if symbol not in symbols:
            return None
        counts[symbol] = counts.get(symbol, 0) + (int(count) if count else 1)
    return counts
