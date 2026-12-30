"""TX-WO9 (card `ofs-08-scenario-request`, A): the decomposition function of its surface move. Not
collected.

- c_31 (R-1450): the description of `submit_run` is the signed text,
  `docs/design/TX-WO9-submit_run.md`. `without_tx_text(tools)` restores the text F7-FIX-D served,
  from its copy under `tests/fixtures/tx/pre_wo9_descriptions/`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Final

#: The description files, by operation, that c_31 changed.
TX_TEXT_DESCRIPTIONS: Final = frozenset({"submit_run"})
_TEXTS: Final = Path(__file__).resolve().parent / "fixtures" / "tx" / "pre_wo9_descriptions"


def pre_wo9_text(name: str) -> str:
    """The description file of `name` as F7-FIX-D served it."""
    return (_TEXTS / f"{name}.md").read_text("utf-8")


def without_tx_text(tools: list[Any]) -> list[Any]:
    """The served MCP tool list `tools` with F7-FIX-D's text of `submit_run`."""
    return [
        {**tool, "description": pre_wo9_text(tool["name"])}
        if tool["name"] in TX_TEXT_DESCRIPTIONS
        else tool
        for tool in tools
    ]
