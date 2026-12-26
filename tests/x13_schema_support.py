"""X13 (ADR 0082 D5): the decomposition function of the surface move of the quantity kind
`volumetric_reaction_rate`. Not collected.

The kind is appended to the kind enum of `quantity.schema.json` and one sentence to that enum's
description. The enum is served in `list_models`' resolved response and in that tool's
`outputSchema`. No operation, no tool and no description file changes.

`without_x13(node)` takes both out of a (resolved) schema or a served MCP tool list, as
`f7_schema_support.without_f7` does its own. It is the newest link's strip, so it applies first.
"""

from __future__ import annotations

from typing import Any, Final

X13_KIND: Final = "volumetric_reaction_rate"
#: The enum's description before X13 and with it.
_BEFORE: Final = " The last 4 are ADR 0066 Amendment 1's (F7-WO1)."
X13_KIND_NOTE: Final = (
    " The 4 after them are ADR 0066 Amendment 1's (F7-WO1). The last is ADR 0082 D5's (X13)."
)


def without_x13(node: Any) -> Any:
    """`node` without the kind and its sentence (see the module docstring)."""
    if isinstance(node, list):
        return [without_x13(item) for item in node]
    if not isinstance(node, dict):
        return node
    out = {key: without_x13(value) for key, value in node.items()}
    enum = node.get("enum")
    if isinstance(enum, list) and enum[-1:] == [X13_KIND]:
        out["enum"] = enum[:-1]
        description = node.get("description")
        if isinstance(description, str) and description.endswith(X13_KIND_NOTE):
            out["description"] = description.removesuffix(X13_KIND_NOTE) + _BEFORE
    return out
