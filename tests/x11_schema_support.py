"""X11-WO2 (X11 registration 1.5, ADR 0061 Amendment 1 item 3, ADR 0019 Amendment 19): the
decomposition function of X11's surface move. Not collected.

X11 adds one operation to the protocol `Records`, `fit_record`, with a new request schema and the
existing response `$def` (`record_registration_result`): no existing `$def` moves, and no other
operation's resolved response does. The one MCP-visible change is its tool in the served list; no
existing description text changes.

X11-WO3 (registration 1.4) adds one more thing to the same link: the member `origins` of each
`search_records` item (`record_page`, `schemas/record-results.schema.json`), optional nowhere (it is
in `required`), so it moves that one resolved response and the served list's `search_records`
output schema, and no other `$def` or operation.

`without_x11(node)` takes that tool out of a served MCP tool list and `origins` out of every
`record_page` item schema, its property and its entry in `required` (any other node is returned as
it is, copied). With both removed the served list is the one before X11: F8-SL-18d's
(`F8_ROUTE_SERVED_SHA256`, link c_17).
"""

from __future__ import annotations

from typing import Any, Final

#: The operations X11 added (registration 1.5): their rows, and their MCP tools, are new.
X11_OPERATIONS: Final = frozenset({"fit_record"})
#: The operation whose existing response X11 moved (WO3: `origins` on each `RecordPage` item).
X11_MOVED_OPERATIONS: Final = frozenset({"search_records"})
#: The members that identify a `record_page` item schema among the nodes of a response.
_ITEM_MEMBERS: Final = frozenset({"origins", "record_sha256", "source_ids"})


def _is_x11_tool(node: Any) -> bool:
    """A served MCP tool (`{name, description, inputSchema, …}`) of an X11 operation."""
    return isinstance(node, dict) and "inputSchema" in node and node.get("name") in X11_OPERATIONS


def without_x11(node: Any) -> Any:
    """`node` with every X11 addition taken out (see the module docstring)."""
    if isinstance(node, list):
        return [without_x11(item) for item in node if not _is_x11_tool(item)]
    if not isinstance(node, dict):
        return node
    out = {key: without_x11(value) for key, value in node.items()}
    properties = out.get("properties")
    if isinstance(properties, dict) and _ITEM_MEMBERS <= set(properties):
        out["properties"] = {key: value for key, value in properties.items() if key != "origins"}
        out["required"] = [member for member in out["required"] if member != "origins"]
    return out


def fit_request(record_sha256: str) -> dict[str, Any]:
    """One succeeding `fit_record` request on the stored component `record_sha256`: five
    distinct temperatures of a smooth c_p, origin [measured], rounded to 6 decimals."""
    points = [[300, 29.1], [400, 29.4], [500, 29.9], [600, 30.5], [700, 31.2], [800, 31.9]]
    return {
        "record_sha256": record_sha256,
        "property": "ideal_gas_cp",
        "form": "cp_ig_poly4_theta",
        "table": {
            "table_format": "openflowsheet-fit-table-v1",
            "variable": {"name": "T", "kind": "temperature", "unit": "K"},
            "result": {"kind": "molar_heat_capacity", "unit": "J/(mol K)"},
            "points": points,
        },
        "origin": ["measured"],
        "source": {"id": "user.fit", "version": "1", "citation": "the lab fit"},
        "rounding": {"decimals": 6},
    }
