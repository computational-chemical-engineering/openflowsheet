"""TX-WO17 (ADR 0066 Amendment 5, E-2): the decomposition function of its surface move. Not
collected.

- c_32 (R-1458): the tool `get_trajectory` is added, after `get_stream_table`.
  `without_tx_read(tools)` takes it out of a served list. No other tool changes.
"""

from __future__ import annotations

from typing import Any, Final

#: The operation, and MCP tool, this link adds.
TX_READ_OPERATIONS: Final = frozenset({"get_trajectory"})


def without_tx_read(tools: list[Any]) -> list[Any]:
    """The served MCP tool list `tools` without `get_trajectory`."""
    return [tool for tool in tools if tool["name"] not in TX_READ_OPERATIONS]
