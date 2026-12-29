"""TX-WO6B (ADR 0066 Amendment 3, C-1; TX-design 14.1): the decomposition function of its surface
move. Not collected.

- c_30 (R-1424; c_29 before the merge of `main`, TX-WO15): `submit_run` takes the scenario of a run
  in time as the document itself.
  `without_scenario_document(tools)` takes the member `dynamic_scenario` out of that tool's
  `documents`, in a served list.
"""

from __future__ import annotations

from typing import Any


def without_scenario_document(tools: list[Any]) -> list[Any]:
    """The served MCP tool list `tools` with X07b's `documents`, F7-FIX-D's own, in `submit_run`."""
    return [_without(tool) if tool["name"] == "submit_run" else tool for tool in tools]


def _without(tool: dict[str, Any]) -> dict[str, Any]:
    schema = tool["inputSchema"]
    documents = dict(schema["properties"]["documents"])
    taken = documents.pop("properties")
    assert taken.keys() == {"dynamic_scenario"}
    members = {**schema["properties"], "documents": documents}
    return {**tool, "inputSchema": {**schema, "properties": members}}
