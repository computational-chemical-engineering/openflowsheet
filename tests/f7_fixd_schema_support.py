"""F7-FIX-D (docs/reviews/LINE08-F7-review-C.md): the decomposition functions of its surface moves.
Not collected.

- c_26 (C-2): the description of `submit_run` is the reviewed text. `without_f7_text(node)` restores
  the text F7-WO7b served, from its copy under `tests/fixtures/f7/pre_fixd_descriptions/`.
- c_27 (C-10; ADR 0066 Amendment 2, B-5): a run's document is no longer named by `{sha256}`.
  `with_document_sha256(node)` puts that branch back, in a (resolved) schema or a served list.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Final

#: The description files, by operation, that c_26 changed.
FIXD_DESCRIPTIONS: Final = frozenset({"submit_run"})
_TEXTS: Final = Path(__file__).resolve().parent / "fixtures" / "f7" / "pre_fixd_descriptions"


def pre_fixd_text(name: str) -> str:
    """The description file of `name` as F7-WO7b served it."""
    return (_TEXTS / f"{name}.md").read_text("utf-8")


def without_f7_text(tools: list[Any]) -> list[Any]:
    """The served MCP tool list `tools` with F7-WO7b's text of `submit_run`."""
    return [
        {**tool, "description": pre_fixd_text(tool["name"])}
        if tool["name"] in FIXD_DESCRIPTIONS
        else tool
        for tool in tools
    ]


_BY_SHA256: Final = {
    "type": "object",
    "additionalProperties": False,
    "required": ["sha256"],
    "properties": {"sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"}},
}


def with_document_sha256(node: Any) -> Any:
    """`node` with the branch `{sha256}` beside `{revision_id}` and `{artifact_id}`."""
    if isinstance(node, list):
        return [with_document_sha256(item) for item in node]
    if not isinstance(node, dict):
        return node
    out = {key: with_document_sha256(value) for key, value in node.items()}
    named = [branch.get("required") for branch in _dicts(node.get("oneOf"))]
    if named == [["revision_id"], ["artifact_id"]]:
        out["oneOf"] = [*out["oneOf"], _BY_SHA256]
    return out


def _dicts(value: Any) -> list[dict[str, Any]]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []
