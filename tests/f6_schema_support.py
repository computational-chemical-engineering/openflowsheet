"""F6-A10 (ADR 0065 D5, ADR 0019 Amendment 10; R-1079): the decomposition function of F6's surface
move. Not collected.

F6 widens one served request schema, additively: `check_admission`'s request gains the third
member `sides` (`{unit, sides: {<side>: {method, definition}}}`) of its "exactly one of" set (the
request stays `minProperties` 1, `maxProperties` 1). On the served tool list only
`check_admission`'s input schema moves; its output schema (`admission_report`) and every R4-G3
snapshot are unchanged. The request schema carries no description text, so there is no "exactly
one of" text to restore, and F6 changes no tool's description.

`without_f6(node)` takes the member out of a (resolved) schema or a served MCP tool list: from
every object schema whose properties are exactly `pair`, `revision` and `sides`, the property
`sides`. Any other node is returned as it is, copied. What remains must equal the surface as the
previous link left it (F4's, c_15). `without_f6` composes with the other `without_*` functions:
it touches no member they remove.
"""

from __future__ import annotations

from typing import Any, Final

#: ADR 0065 D5: the request member F6 adds, beside ADR 0060 D11's two.
F6_MEMBER: Final = "sides"
F6_FORMS: Final = frozenset({"pair", "revision", F6_MEMBER})
#: The tool whose input schema F6 moved.
F6_MOVED_TOOLS: Final = ("check_admission",)


def without_f6(node: Any) -> Any:
    """`node` with F6's addition taken out (see the module docstring)."""
    if isinstance(node, list):
        return [without_f6(item) for item in node]
    if not isinstance(node, dict):
        return node
    out = {key: without_f6(value) for key, value in node.items()}
    properties = out.get("properties")
    if isinstance(properties, dict) and set(properties) == F6_FORMS:
        out["properties"] = {k: v for k, v in properties.items() if k != F6_MEMBER}
    return out
