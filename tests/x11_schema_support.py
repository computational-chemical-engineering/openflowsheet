"""X11-WO2 (X11 registration 1.5, ADR 0061 Amendment 1 item 3, ADR 0019 Amendment 19): the
decomposition function of X11's surface move. Not collected.

X11 adds one operation to the protocol `Records`, `fit_record`, with a new request schema and the
existing response `$def` (`record_registration_result`): no existing `$def` moves, and no other
operation's resolved response does. The one MCP-visible change is its tool in the served list; no
existing description text changes.

`without_x11(node)` takes that tool out of a served MCP tool list (any other node is returned as
it is, copied). With it removed the served list is the one before X11: F8-SL-18d's
(`F8_ROUTE_SERVED_SHA256`, link c_17).
"""

from __future__ import annotations

from typing import Any, Final

#: The operations X11 added (registration 1.5): their rows, and their MCP tools, are new.
X11_OPERATIONS: Final = frozenset({"fit_record"})


def _is_x11_tool(node: Any) -> bool:
    """A served MCP tool (`{name, description, inputSchema, …}`) of an X11 operation."""
    return isinstance(node, dict) and "inputSchema" in node and node.get("name") in X11_OPERATIONS


def without_x11(node: Any) -> Any:
    """`node` with every X11 addition taken out (see the module docstring)."""
    if isinstance(node, list):
        return [without_x11(item) for item in node if not _is_x11_tool(item)]
    if not isinstance(node, dict):
        return node
    return {key: without_x11(value) for key, value in node.items()}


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
