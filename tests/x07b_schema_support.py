"""X07b (design section 4.4, "Schema"; R-1349): the decomposition function of the surface move of
the report's optional member `environment_record`. Not collected.

X07B-3a adds `environment_record` to `solver.environment` in `optimization-report.schema.json`. A
job's result embeds that report, so the served MCP tool list carries the member in
`get_job_result`'s output schema; of the resolved responses the seven that embed a job hold it.
Nothing else of X07b reaches the served surface: no tool, no description text.

`without_x07b(node)` leaves the member out wherever a (resolved) schema or a served tool list
declares it. What remains must equal the surface as the previous link (F7-FIX-D's, c_28) left it.
"""

from __future__ import annotations

from typing import Any, Final

X07B_MEMBER: Final = "environment_record"
#: The one tool whose served schema (its output schema) moved.
X07B_MOVED_TOOL: Final = "get_job_result"
#: The operations whose resolved response moved (`SNAPSHOT_X07B`).
X07B_MOVED_OPERATIONS: Final = frozenset(
    {
        "submit_job",
        "submit_run",
        "get_job",
        "list_jobs",
        "wait_job",
        "cancel_job",
        "get_job_result",
    }
)


def without_x07b(node: Any) -> Any:
    """`node` without the member `environment_record` (see the module docstring)."""
    if isinstance(node, list):
        return [without_x07b(item) for item in node]
    if not isinstance(node, dict):
        return node
    return {key: without_x07b(value) for key, value in node.items() if key != X07B_MEMBER}
