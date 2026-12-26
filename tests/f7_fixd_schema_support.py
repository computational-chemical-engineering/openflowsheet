"""F7-FIX-D (docs/reviews/LINE08-F7-review-C.md): the decomposition functions of its surface moves.
Not collected.

- c_26 (C-2): the description of `submit_run` is the reviewed text. `without_f7_text(node)` restores
  the text F7-WO7b served, from its copy under `tests/fixtures/f7/pre_fixd_descriptions/`.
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
