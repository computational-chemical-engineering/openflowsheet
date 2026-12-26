"""F7-WO8 (ADR 0066 D12, D14, Amendment 1 A-9): the decomposition function of the surface move of
checkpoints and resumption. Not collected.

The `kind` of an artifact reference gains the seven kinds of D12, and the `optimize` body gains
`resume_from`. The move adds no operation and no tool and changes no description file.

`without_f7_checkpoint(node)` takes those additions out of a (resolved) schema or a served MCP tool
list. It is the newest link's strip, so it applies before
`f7_submit_schema_support.without_f7_submit`.
"""

from __future__ import annotations

from typing import Any, Final

_KINDS: Final = [
    "run_result",
    "dynamic_scenario",
    "trajectory_manifest",
    "trajectory_chunk",
    "run_checkpoint",
    "conservation_ledger",
    "incumbent",
]
_OPTIMIZE_BODY: Final = {"revision_id", "request", "resume_from"}


def without_f7_checkpoint(node: Any) -> Any:
    """`node` with every F7-WO8 addition taken out (see the module docstring)."""
    if isinstance(node, list):
        return [without_f7_checkpoint(item) for item in node]
    if not isinstance(node, dict):
        return node
    out = {key: without_f7_checkpoint(value) for key, value in node.items()}
    enum = node.get("enum")
    if isinstance(enum, list) and enum[-len(_KINDS) :] == _KINDS:
        out["enum"] = enum[: -len(_KINDS)]
    properties = out.get("properties")
    if isinstance(properties, dict) and properties.keys() >= _OPTIMIZE_BODY:
        out["properties"] = {k: v for k, v in properties.items() if k != "resume_from"}
    return out
