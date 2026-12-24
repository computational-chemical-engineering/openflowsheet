"""F6-SATB (ADR 0064 Amendment 11; commit 68d087c8f): the decomposition function of the surface
move of `cycle_rule`'s second value. Not collected.

F6-SATB turns `solve-policy.schema.json`'s `cycle_rule` from the constant `no_repeated_signature`
into an enum of that value and `no_repeated_signature_without_progress`. The served MCP tool list
carries the property twice: in `register_solve_policy`'s input schema and in `get_solve_policy`'s
output schema. Of the resolved responses only `get_solve_policy`'s embeds it. Nothing else of the
F6 packages reaches the served surface: no tool, no description text, no other schema member.

`without_f6_cycle(node)` puts the constant back wherever a (resolved) schema or a served tool list
holds exactly that enum. Any other node is returned as it is, copied. What remains must equal the
surface as the previous link (X17's, c_20) left it.
"""

from __future__ import annotations

from typing import Any, Final

#: `cycle_rule` before F6-SATB, and as it is served since.
F6_CYCLE_BEFORE: Final = {"const": "no_repeated_signature"}
F6_CYCLE_RULES: Final = {
    "enum": ["no_repeated_signature", "no_repeated_signature_without_progress"]
}
#: The tools whose served schema moved, each with the member of the tool that holds it.
F6_CYCLE_MOVED_TOOLS: Final = {
    "get_solve_policy": "outputSchema",
    "register_solve_policy": "inputSchema",
}
#: The operations whose resolved response moved (`SNAPSHOT_F6_CYCLE`).
F6_CYCLE_MOVED_OPERATIONS: Final = frozenset({"get_solve_policy"})


def without_f6_cycle(node: Any) -> Any:
    """`node` with `cycle_rule`'s second value taken out (see the module docstring)."""
    if isinstance(node, list):
        return [without_f6_cycle(item) for item in node]
    if not isinstance(node, dict):
        return node
    if node == F6_CYCLE_RULES:
        return dict(F6_CYCLE_BEFORE)
    return {key: without_f6_cycle(value) for key, value in node.items()}
