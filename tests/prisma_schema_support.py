"""PRISMA-WO3 (registration 14.3, ADR 0062 Amendment PRISMA-A2): the decomposition function of
the isotherm kinds' surface move. Not collected.

PRISMA-WO3 appends three quantity kinds (`specific_amount`, `reciprocal_pressure`,
`mass_density`) to the kind enum of `quantity.schema.json` and one sentence to that enum's
description. The enum is served wherever a schema reaches a quantity's `kind` (F2's move
reaches the same places: in the resolved responses `list_models`' alone, on the served MCP tool
list that tool's `outputSchema`). The move adds no operation and no tool and changes no
description file.

`without_prisma(node)` takes those additions out of a (resolved) schema or a served MCP tool
list: from every kind enum that ends in the three kinds, the three values and the description's
sentence. Any other node is returned as it is, copied. What remains must equal the surface as
the previous link left it. It is the newest link's strip, so it applies first, before
`without_f2` (whose enum test reads the enum's last 14 values).
"""

from __future__ import annotations

from typing import Any, Final

#: ADR 0062 Amendment PRISMA-A2's three kinds, in the order PRISMA-WO3 appended them.
PRISMA_KINDS: Final = ("specific_amount", "reciprocal_pressure", "mass_density")
#: The sentence PRISMA-WO3 appended to the kind enum's description.
PRISMA_KIND_NOTE: Final = " The three after them are ADR 0062 Amendment PRISMA-A2's (PRISMA-WO3)."
#: The operations whose resolved response PRISMA-WO3 moved (the kind enum's, as F2's).
PRISMA_MOVED_OPERATIONS: Final = frozenset({"list_models"})


def is_prisma_kind_enum(node: Any) -> bool:
    """A kind enum with the three isotherm kinds at its end."""
    if not isinstance(node, dict):
        return False
    enum = node.get("enum")
    return isinstance(enum, list) and tuple(enum[-len(PRISMA_KINDS) :]) == PRISMA_KINDS


def without_prisma(node: Any) -> Any:
    """`node` with every PRISMA-WO3 addition taken out (see the module docstring)."""
    if isinstance(node, list):
        return [without_prisma(item) for item in node]
    if not isinstance(node, dict):
        return node
    out = {key: without_prisma(value) for key, value in node.items()}
    if is_prisma_kind_enum(node):
        out["enum"] = node["enum"][: -len(PRISMA_KINDS)]
        description = node.get("description")
        if isinstance(description, str):
            out["description"] = description.removesuffix(PRISMA_KIND_NOTE)
    return out
