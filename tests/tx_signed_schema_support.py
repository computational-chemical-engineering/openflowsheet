"""TX (card `ofs-08-read-a-run`, A): the decomposition function of its surface move. Not collected.

- c_33 (R-1461): the descriptions of `submit_run` and `get_artifact` are the signed texts,
  `docs/design/TX-WO17-submit_run.md` and `docs/design/TX-WO17-get_artifact.md`.
  `without_tx_signed(tools)` restores the texts served before, from their copies under
  `tests/fixtures/tx/pre_wo17_descriptions/`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Final

#: The description files, by operation, that c_33 changed.
TX_SIGNED_DESCRIPTIONS: Final = frozenset({"get_artifact", "submit_run"})
_TEXTS: Final = Path(__file__).resolve().parent / "fixtures" / "tx" / "pre_wo17_descriptions"


def pre_wo17_text(name: str) -> str:
    """The description file of `name` as it was before the card."""
    return (_TEXTS / f"{name}.md").read_text("utf-8")


def without_tx_signed(tools: list[Any]) -> list[Any]:
    """The served MCP tool list `tools` with the two texts as they were before the card."""
    return [
        {**tool, "description": pre_wo17_text(tool["name"])}
        if tool["name"] in TX_SIGNED_DESCRIPTIONS
        else tool
        for tool in tools
    ]
