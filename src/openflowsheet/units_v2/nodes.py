"""The index `node` of a v2 manifest (ADR 0082 D3): variables, rows and points along a reactor.

`nodes: {parameter, per}` gives the index its length K = `per` times the value of the structural
integer `parameter`; k runs from 1 to K. An index is `"node"` or the pair `["reaction", "node"]`,
rendered `[<k>]` and `[<r>][<k>]` with k fastest; a point `<point>` with the index is the K points
`<point>.<k>`. `nodes_problem` holds D3's registration rules, `node_ids` renders the members.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from itertools import chain
from typing import Any, Final

__all__ = ["index_parts", "node_ids", "nodes_problem", "point_node"]

#: The indices an internal variable of each field may take with `node` in them.
_FIELDS: Final = {"x": (("node",),), "xi": (("reaction", "node"),)}


def index_parts(entry: Mapping[str, Any]) -> tuple[str, ...]:
    """The index of a variable, a row or a point as its parts; `()` without one."""
    index = entry.get("index")
    if index is None:
        return ()
    return (index,) if isinstance(index, str) else tuple(index)


def node_ids(name: str, count: int, reactions: Sequence[str] | None = None) -> tuple[str, ...]:
    """`<name>[<k>]` for k = 1 to `count`, or `<name>[<r>][<k>]`, k fastest."""
    prefixes = [name] if reactions is None else [f"{name}[{r}]" for r in reactions]
    return tuple(f"{prefix}[{k}]" for prefix in prefixes for k in range(1, count + 1))


def point_node(point: str, node: int) -> str:
    """The id of member `node` of the indexed point `point`; no declared id holds a dot."""
    return f"{point}.{node}"


def _parameter_problem(manifest: Mapping[str, Any]) -> bool:
    """Whether the `parameter` of `nodes` is not a structural integer with `min` >= 1."""
    named = manifest["nodes"]["parameter"]
    found = next((p for p in manifest["parameters"] if p["name"] == named), None)
    if found is None:
        return True
    domain = found["domain"]
    return not (found["structural"] and domain["integer"] and domain.get("min", 0) >= 1)


def _indexed(manifest: Mapping[str, Any]) -> list[tuple[str, Mapping[str, Any]]]:
    """Each entry with `node` in its index, with its pointer."""
    return [
        (f"/{member}/{i}", entry)
        for member in ("internal_variables", "rows", "state_points")
        for i, entry in enumerate(manifest[member])
        if "node" in index_parts(entry)
    ]


def _variable_problems(manifest: Mapping[str, Any]) -> Iterator[str]:
    """The pointers of the variables whose index with `node` is not one of `_FIELDS`."""
    for i, variable in enumerate(manifest["internal_variables"]):
        parts = index_parts(variable)
        if "node" in parts and parts not in _FIELDS.get(variable["field"], ()):
            yield f"/internal_variables/{i}/index"


def _point_problems(manifest: Mapping[str, Any]) -> Iterator[str]:
    """The pointers of the `reacted` amounts that name no inlet port or no extent of the point's
    index."""
    variables = {v["name"]: v for v in manifest["internal_variables"]}
    inlets = {
        p["name"]
        for p in manifest["ports"]
        if p["kind"] == "material" and p["direction"] == "inlet"
    }
    for i, point in enumerate(manifest["state_points"]):
        reacted = point["amounts"].get("reacted")
        if reacted is None:
            continue
        where = f"/state_points/{i}/amounts/reacted"
        extent = variables.get(reacted["extent"], {})
        if reacted["port"] not in inlets:
            yield f"{where}/port"
        wanted = ("reaction", *index_parts(point))
        if extent.get("field") != "xi" or index_parts(extent) != wanted:
            yield f"{where}/extent"


def nodes_problem(manifest: Mapping[str, Any]) -> str | None:
    """The pointer of the first member that breaks a rule of the module docstring."""
    indexed = _indexed(manifest)
    if "nodes" in manifest:
        if _parameter_problem(manifest):
            return "/nodes/parameter"
        if not indexed:
            return "/nodes"
    elif indexed:
        return f"{indexed[0][0]}/index"
    return next(chain(_variable_problems(manifest), _point_problems(manifest)), None)
