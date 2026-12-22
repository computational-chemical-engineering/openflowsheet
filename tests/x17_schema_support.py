"""X17-WO1 (R-1101; ruling LINE07-X17-WO1-R4): the decomposition function of X17's surface move.
Not collected.

X17-WO1 appends R-1101's four quantity kinds to the kind enum of `quantity.schema.json` and one
sentence to that enum's description (DECISION X17-WO1-8). As for F2's 14 kinds
(`tests/f2_schema_support.py`), the enum is served wherever a schema reaches a quantity's `kind`:
in the resolved responses that is `list_models`' alone (`model_registry_view`, its pins' and its
choice options' `specifications`), and on the served MCP tool list that tool's `outputSchema`, at
the same two places. The three `vocab-v2` items (`mu`, `lambda`, `D_ms`) and the version name
reach no served schema and no resolved response (DECISION X17-WO1-7), so there is nothing of
theirs to take out; `X17_VOCAB_ITEMS` names them for the tests that assert it. X17 adds no
operation, no tool and no description file. X17-WO4 (R-1103, ADR 0068 Amendment X17-A3) adds
`get_stream_table`'s optional input property `transport` (`{"type": "boolean"}`), served in that
tool's `inputSchema`; its description text is unchanged.

`without_x17(node)` takes those additions out of a (resolved) schema or a served MCP tool list:
from every kind enum that ends in the four kinds, the four values and the description's sentence;
from every object schema whose properties hold `display_units` and X17-WO4's `transport` (the
`get_stream_table` request, and nothing else), that property. Any other node is returned as it
is, copied. What remains must equal the surface as the previous
link left it: the served list is F8-SL-18d's `46ab5311…` (`F8_ROUTE_SERVED_SHA256`), and
`list_models`' R4-G3 snapshot is its `SNAPSHOT_F2` value `854fab33…`; no other snapshot moves.
"""

from __future__ import annotations

from typing import Any, Final

#: R-1101's four kinds, in the order X17-WO1 appended them to the enum.
X17_KINDS: Final = (
    "dynamic_viscosity",
    "thermal_conductivity",
    "diffusivity",
    "electric_dipole_moment",
)
#: The sentence X17-WO1 appended to the kind enum's description.
X17_KIND_NOTE: Final = " The 4 after them are R-1101's (X17-WO1)."
#: The operations whose resolved response X17 moved (`SNAPSHOT_X17`).
X17_MOVED_OPERATIONS: Final = frozenset({"list_models"})
#: The `vocab-v2` items X17 added (no served schema carries them; DECISION X17-WO1-7).
X17_VOCAB_ITEMS: Final = ("mu", "lambda", "D_ms")
#: X17-WO4: `get_stream_table`'s input property, as served.
X17_TRANSPORT_MEMBER: Final = ("transport", {"type": "boolean"})


def is_x17_transport_request(node: Any) -> bool:
    """The `get_stream_table` request schema with X17-WO4's `transport` property."""
    properties = node.get("properties") if isinstance(node, dict) else None
    if not isinstance(properties, dict) or "display_units" not in properties:
        return False
    name, schema = X17_TRANSPORT_MEMBER
    return properties.get(name) == schema


def is_x17_kind_enum(node: Any) -> bool:
    """A kind enum with X17's four kinds at its end."""
    if not isinstance(node, dict):
        return False
    enum = node.get("enum")
    return isinstance(enum, list) and tuple(enum[-len(X17_KINDS) :]) == X17_KINDS


def without_x17(node: Any) -> Any:
    """`node` with every X17 addition taken out (see the module docstring)."""
    if isinstance(node, list):
        return [without_x17(item) for item in node]
    if not isinstance(node, dict):
        return node
    out = {key: without_x17(value) for key, value in node.items()}
    if is_x17_kind_enum(node):
        out["enum"] = node["enum"][: -len(X17_KINDS)]
        description = node.get("description")
        if isinstance(description, str):
            out["description"] = description.removesuffix(X17_KIND_NOTE)
    if is_x17_transport_request(node):
        out["properties"] = {
            key: value for key, value in out["properties"].items() if key != X17_TRANSPORT_MEMBER[0]
        }
    return out
