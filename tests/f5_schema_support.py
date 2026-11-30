"""F5-S2a (ADR 0064 D3; LINE07-slice SL-04, I8): the decomposition function of F5's surface move.
Not collected.

F5 widens one published schema, additively: `solve-policy.schema.json`'s `phase_contract` gains
the value `F5-phase-contract-v3` at the end of its enum, and its description one sentence
(`F5_SENTENCE`). The policy schema is served wherever a response embeds it: among the R4-G3
snapshots only `get_solve_policy`'s (`solve_policy_view`, X06-WO3) moves (`F5_MOVED_OPERATIONS`).
F5 adds no operation, no tool and no description text of an operation.

`without_f5(node)` takes those additions out of a (resolved) schema or a served MCP tool list:
from every enum that is exactly the three contract values the third, and from its sibling
description the sentence. Any other node is returned as it is, copied. What remains must equal
the surface as the previous link left it (`SNAPSHOT_X06`'s `get_solve_policy`). `without_f5`
composes with the other `without_*` functions: it touches no member they remove.
"""

from __future__ import annotations

from typing import Any, Final

#: ADR 0064 D3: the third rule set, appended to `phase_contract`'s enum.
F5_CONTRACT: Final = "F5-phase-contract-v3"
#: The rule sets before F5 (ADR 0005 D1, ADR 0012 D4), in their order.
PRE_F5_CONTRACTS: Final = ("T03-phase-contract-v1", "T05b-phase-contract-v2")
#: The sentence F5 appended to `phase_contract`'s description.
F5_SENTENCE: Final = (
    " ADR 0064 D3 (F5) adds the third: a run that compiles through the v1 path runs T05b's"
    " controller unchanged under it (v2's rules), and a v2-compiled run takes the generalised"
    " controller and is refused under any other value."
)
#: The operations whose resolved response F5 moved (`SNAPSHOT_F5`).
F5_MOVED_OPERATIONS: Final = frozenset({"get_solve_policy"})


def is_f5_contract_enum(node: Any) -> bool:
    """`phase_contract`'s schema with F5's value at its end."""
    return isinstance(node, dict) and node.get("enum") == [*PRE_F5_CONTRACTS, F5_CONTRACT]


def without_f5(node: Any) -> Any:
    """`node` with every F5 addition taken out (see the module docstring)."""
    if isinstance(node, list):
        return [without_f5(item) for item in node]
    if not isinstance(node, dict):
        return node
    out = {key: without_f5(value) for key, value in node.items()}
    if is_f5_contract_enum(node):
        out["enum"] = list(PRE_F5_CONTRACTS)
        description = out.get("description")
        if isinstance(description, str) and description.endswith(F5_SENTENCE):
            out["description"] = description.removesuffix(F5_SENTENCE)
    return out
