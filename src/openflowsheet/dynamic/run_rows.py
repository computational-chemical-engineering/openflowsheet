"""The rows of a run as a trajectory and a checkpoint store them: the one place that knows how the
loop keeps its history. `bdf.fixed1` has the time in every row, no slope row and no own values of
the balance rows; an integrator that counts from its last restart gives `t_r` once, and `s` and
`X` in every row (`schemas/transient-checkpoint.schema.json`).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

import numpy as np

from openflowsheet.dynamic.checkpoint import decoded, encoded
from openflowsheet.dynamic.formula import HistoryRow
from openflowsheet.dynamic.trajectory import TrajectoryRow

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.dynamic.ledger import Ledger
    from openflowsheet.dynamic.run_state import RunState

__all__ = ["first_row", "read_history", "stored_history", "trajectory_row"]


def trajectory_row(state: RunState) -> TrajectoryRow:
    """The newest row of `state`."""
    row = state.history[0]
    return TrajectoryRow(row.t, row.order, row.x)


def stored_history(state: RunState) -> dict[str, Any]:
    """The members `history`, newest first, and `t_r` of a checkpoint's body."""
    rows = [
        {"t": row.t, "order": row.order, "x": encoded(row.x), "q": encoded(row.q)}
        for row in state.history
    ]
    return {"history": rows}


def first_row(t0: float, contents: npt.NDArray[np.float64], ledger: Ledger) -> HistoryRow:
    """The first row of a run as its ledger reads it (`Ledger.document`): a resumed run knows only
    the balances' columns of it, and the integrals start at 0."""
    x = np.full(ledger.width, np.nan)
    x[ledger.columns] = contents
    return HistoryRow(t0, 0, x, ledger.zero())


def read_history(body: Mapping[str, Any]) -> list[HistoryRow]:
    """The loop's rows from `stored_history`."""
    return [
        HistoryRow(row["t"], row["order"], decoded(row["x"]), decoded(row["q"]).reshape(2, -1))
        for row in body["history"]
    ]
