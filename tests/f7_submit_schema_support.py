"""F7-WO7b (ADR 0066 D11, D12; ADR 0019 Amendment 11): the decomposition function of the surface
move of `submit_run` and the run in time. Not collected.

The tool `submit_run` is added; the job's `progress` gains `time_s`, `time_end_s` and `segment`; the
`run` body's description no longer says that no build runs the operation. No other tool's
description file changes.

`without_f7_submit(node)` takes those additions out of a (resolved) schema or a served MCP tool
list. It is the newest link's strip, so it applies before `f7_runs_schema_support.without_f7_runs`.
"""

from __future__ import annotations

from typing import Any, Final

from f7_runs_schema_support import _RUN_BODY

#: The operation, and MCP tool, this link adds.
F7_SUBMIT_OPERATIONS: Final = frozenset({"submit_run"})
_PROGRESS: Final = {"completed", "total", "stage"}
_IN_TIME: Final = ("time_s", "time_end_s", "segment")
#: The sentence WO7a's schema ended `run_body`'s description with.
_NOT_YET: Final = " No build runs this operation yet."


def without_f7_submit(node: Any) -> Any:
    """`node` with every F7-WO7b addition taken out (see the module docstring)."""
    if isinstance(node, list):
        return [
            without_f7_submit(item)
            for item in node
            if not (isinstance(item, dict) and item.get("name") in F7_SUBMIT_OPERATIONS)
        ]
    if not isinstance(node, dict):
        return node
    out = {key: without_f7_submit(value) for key, value in node.items()}
    properties = out.get("properties")
    if isinstance(properties, dict) and properties.keys() >= _PROGRESS:
        out["properties"] = {k: v for k, v in properties.items() if k not in _IN_TIME}
    if str(out.get("description", "")).startswith(_RUN_BODY):
        out["description"] += _NOT_YET
    return out
