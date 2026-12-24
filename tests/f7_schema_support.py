"""F7-WO1 (ADR 0066 D3 and Amendment 1, A-3b): the decomposition function of the surface move of
the dynamic quantity kinds and the registry kind `holdup_kind`. Not collected.

F7-WO1 appends four quantity kinds (`volume`, `time`, `amount`, `energy`) to the kind enum of
`quantity.schema.json` and one sentence to that enum's description. The enum is served where F2's,
PRISMA's and X17's kinds are: in `list_models`' resolved response and that tool's `outputSchema`.
It also appends `holdup_kind` to the registry's kind enum, which F1's `list_capabilities` (its input
and its output) and a replay report's registry comparison serve; the report is in
`get_job_result`'s response and, inside a job, in every job operation's. The move adds no operation
and no tool and changes no description file.

`without_f7(node)` takes those additions out of a (resolved) schema or a served MCP tool list, as
`prisma_schema_support.without_prisma` does. It is the newest link's strip, so it applies first.
"""

from __future__ import annotations

from typing import Any, Final

#: ADR 0066 Amendment 1's four kinds, in the order F7-WO1 appended them.
F7_KINDS: Final = ("volume", "time", "amount", "energy")
#: The sentence F7-WO1 appended to the kind enum's description.
F7_KIND_NOTE: Final = " The last 4 are ADR 0066 Amendment 1's (F7-WO1)."
#: The registry kind F7-WO1 appended after `message_entries`, ADR 0060 D1's last.
F7_REGISTRY_KIND: Final = "holdup_kind"
#: The tools whose served schemas moved, each with the members that hold a moved enum.
F7_MOVED_TOOLS: Final = {
    "get_job_result": {"outputSchema"},
    "list_capabilities": {"inputSchema", "outputSchema"},
    "list_models": {"outputSchema"},
}
#: The operations whose resolved response moved (`SNAPSHOT_F7`).
F7_MOVED_OPERATIONS: Final = frozenset(
    {
        "cancel_job",
        "get_job",
        "get_job_result",
        "list_capabilities",
        "list_jobs",
        "list_models",
        "reproduce",
        "submit_job",
        "wait_job",
    }
)


def without_f7(node: Any) -> Any:
    """`node` with every F7-WO1 addition taken out (see the module docstring)."""
    if isinstance(node, list):
        return [without_f7(item) for item in node]
    if not isinstance(node, dict):
        return node
    out = {key: without_f7(value) for key, value in node.items()}
    enum = node.get("enum")
    if isinstance(enum, list) and enum[-2:] == ["message_entries", F7_REGISTRY_KIND]:
        out["enum"] = enum[:-1]
    elif isinstance(enum, list) and tuple(enum[-len(F7_KINDS) :]) == F7_KINDS:
        out["enum"] = enum[: -len(F7_KINDS)]
        description = node.get("description")
        if isinstance(description, str):
            out["description"] = description.removesuffix(F7_KIND_NOTE)
    return out
