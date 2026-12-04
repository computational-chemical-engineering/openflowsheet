"""F8-SL-18d (LINE07-SL-18-R ruling 1; ADR 0065 Amendment 10 part 2; R-1081): the decomposition
function of the v2-compiled route's surface move. Not collected.

SL-18d widens one published schema, additively: `run-result.schema.json`'s `solve_path` gains the
value `v2_compiled` at the end of its enum, and its description one sentence
(`F8_ROUTE_SENTENCE`). It also offers one more registered policy, `F6-compiled-v1`, which reaches
the responses that list the offered policies (`get_project`'s `solve_policies`, the `offered` and
`registered` lists of a policy refusal); no served schema or tool description lists them. Among
the R4-G3 snapshots every response that embeds a run result moves (`F8_ROUTE_MOVED_OPERATIONS`);
on the served MCP tool list only `get_job_result`'s `outputSchema`. SL-18d adds no operation, no
tool and no description text of an operation.

`without_f8_route(node)` takes those additions out of a (resolved) schema, a served MCP tool list
or a response document: from every enum that is exactly the four route values the fourth, and from
its sibling description the sentence; from every list of strings the value `F6-compiled-v1`; and
from every list of objects the one whose `policy_id` is `F6-compiled-v1`. Any other node is
returned as it is, copied. What remains must equal the surface as the previous link left it (F6's
c_16, `F6_SERVED_SHA256`). `without_f8_route` composes with the other `without_*` functions: it
touches no member they remove.
"""

from __future__ import annotations

from typing import Any, Final

#: LINE07-SL-18-R ruling 1: the route value, appended to `solve_path`'s enum.
F8_ROUTE: Final = "v2_compiled"
#: The routes before SL-18d (ruling round 1 R2.1, ADR 0034 D2), in their order.
PRE_F8_ROUTES: Final = ("revision_eo", "legacy_eo", "revision_coupled")
#: The sentence SL-18d appended to `solve_path`'s description.
F8_ROUTE_SENTENCE: Final = (
    " `v2_compiled` is the route of a revision the v2 compiler admits, chosen by"
    " `select_solve_route` (ADR 0065 Amendment 10 part 2); its bundle has no `solve-path.json`,"
    " and its `bundle_format` is its route."
)
#: The route's registered policy, offered by name.
F8_ROUTE_POLICY: Final = "F6-compiled-v1"
#: The operations whose resolved response SL-18d moved (`SNAPSHOT_F8_ROUTE`): every response that
#: embeds a run result.
F8_ROUTE_MOVED_OPERATIONS: Final = frozenset(
    {"solve", "submit_job", "get_job", "list_jobs", "wait_job", "cancel_job", "get_job_result"}
)


def is_f8_route_enum(node: Any) -> bool:
    """`solve_path`'s schema with SL-18d's value at its end."""
    return isinstance(node, dict) and node.get("enum") == [*PRE_F8_ROUTES, F8_ROUTE]


def _is_route_policy(item: Any) -> bool:
    return item == F8_ROUTE_POLICY or (
        isinstance(item, dict) and item.get("policy_id") == F8_ROUTE_POLICY
    )


def without_f8_route(node: Any) -> Any:
    """`node` with every SL-18d addition taken out (see the module docstring)."""
    if isinstance(node, list):
        return [without_f8_route(item) for item in node if not _is_route_policy(item)]
    if not isinstance(node, dict):
        return node
    out = {key: without_f8_route(value) for key, value in node.items()}
    if is_f8_route_enum(node):
        out["enum"] = list(PRE_F8_ROUTES)
        description = out.get("description")
        if isinstance(description, str) and description.endswith(F8_ROUTE_SENTENCE):
            out["description"] = description.removesuffix(F8_ROUTE_SENTENCE)
    return out
