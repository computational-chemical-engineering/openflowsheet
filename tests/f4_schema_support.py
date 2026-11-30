"""F4-WO4a (ADR 0063 D6; R-1078): the decomposition function of F4's surface move. Not collected.

F4 widens one published schema, additively: `solve-policy.schema.json` gains the optional member
`energy_check` (`{capacity_ref, delta_T_ref}`) and names `scales`' kind `specific_enthalpy` in a
`properties` entry (the map stays open, so the entry changes no accepted document). The policy
schema is served wherever a response embeds it: among the R4-G3 snapshots only
`get_solve_policy`'s (`solve_policy_view`, X06-WO3) moves (`F4_MOVED_OPERATIONS`), and on the served
tool list `register_solve_policy`'s input and `get_solve_policy`'s output. F4 adds no operation, no
tool and no description text of an operation.

`without_f4(node)` takes those two members out of a (resolved) schema or a served MCP tool list:
from every object schema whose properties hold `energy_check` that property, and from every
`scales` schema (recognised by its `specific_enthalpy` property) that property, and the then empty
`properties`. Any other node is returned as it is, copied. What remains must equal the surface as
the previous link left it (F5's, c_14). `without_f4` composes with the other `without_*`
functions: it touches no member they remove.
"""

from __future__ import annotations

from typing import Any, Final

#: ADR 0063 D6: the two members, in the order the schema lists them.
F4_SCALE_KIND: Final = "specific_enthalpy"
F4_ENERGY_CHECK: Final = "energy_check"
#: The operations whose resolved response F4 moved (`SNAPSHOT_F4`).
F4_MOVED_OPERATIONS: Final = frozenset({"get_solve_policy"})


def without_f4(node: Any) -> Any:
    """`node` with every F4 addition taken out (see the module docstring)."""
    if isinstance(node, list):
        return [without_f4(item) for item in node]
    if not isinstance(node, dict):
        return node
    out = {key: without_f4(value) for key, value in node.items()}
    properties = out.get("properties")
    if isinstance(properties, dict):
        if F4_ENERGY_CHECK in properties and "policy_id" in properties:
            out["properties"] = {k: v for k, v in properties.items() if k != F4_ENERGY_CHECK}
        elif F4_SCALE_KIND in properties and out.get("additionalProperties") == {
            "type": "number",
            "exclusiveMinimum": 0,
        }:
            rest = {k: v for k, v in properties.items() if k != F4_SCALE_KIND}
            if rest:
                out["properties"] = rest
            else:
                del out["properties"]
    return out
