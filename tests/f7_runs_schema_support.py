"""F7-WO7a (ADR 0066 D11, ADR 0019 Amendment 11's schema half): the decomposition function of the
surface move of the `run` job operation and the four validation tasks. Not collected.

`validate`'s `task` and the report's `task` and `status` enums gain D11's members; the job request
gains the operation `run` and its branch `run_body`; the job result gains `run_kind`, `result`,
`verification_status` and a branch that requires them for a `run`. The move adds no operation and
no tool and changes no description file.

`without_f7_runs(node)` takes those additions out of a (resolved) schema or a served MCP tool list,
as `f7_schema_support.without_f7` does. It is the newest link's strip, so it applies first.
"""

from __future__ import annotations

from typing import Any, Final

_TASKS: Final = ["simulation", "optimization", "transient", "synthesis", "batch", "analysis"]
_STATUSES: Final = [
    "READY_FOR_TRANSIENT",
    "READY_FOR_SYNTHESIS",
    "READY_FOR_BATCH",
    "READY_FOR_ANALYSIS",
]
_RESULT_MEMBERS: Final = ("run_kind", "result", "verification_status")


#: How `run_body`'s description begins; the served `submit_job` inlines it among the bodies.
_RUN_BODY: Final = "ADR 0066 D11 (ADR 0019 Amendment 11; F7-WO7a): the `run` job's body"


def _is_run_branch(node: Any) -> bool:
    if not isinstance(node, dict):
        return False
    if str(node.get("description", "")).startswith(_RUN_BODY):
        return True
    properties = node.get("properties")
    if not isinstance(properties, dict):
        return False
    operation = properties.get("operation")
    return isinstance(operation, dict) and operation.get("const") == "run"


def without_f7_runs(node: Any) -> Any:
    """`node` with every F7-WO7a addition taken out (see the module docstring)."""
    if isinstance(node, list):
        return [without_f7_runs(item) for item in node if not _is_run_branch(item)]
    if not isinstance(node, dict):
        return node
    out = {key: without_f7_runs(value) for key, value in node.items() if key != "run_body"}
    enum = node.get("enum")
    if enum == _TASKS:
        out["enum"] = _TASKS[:2]
    elif isinstance(enum, list) and enum[-len(_STATUSES) :] == _STATUSES:
        out["enum"] = enum[: -len(_STATUSES)]
    elif isinstance(enum, list) and enum[-2:] == ["optimize", "run"]:
        out["enum"] = enum[:-1]
    properties = out.get("properties")
    if isinstance(properties, dict) and {"operation", "optimization"} <= properties.keys():
        out["properties"] = {k: v for k, v in properties.items() if k not in _RESULT_MEMBERS}
    return out
