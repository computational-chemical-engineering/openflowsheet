"""The rows of a run as a trajectory and a checkpoint store them: the one place that knows how the
loop keeps its history. A checkpoint has `t_r`, the time of the last restart, once, and `s` and the
balance rows' own values `X` in every row (`schemas/transient-checkpoint.schema.json`): t_r + s is
rounded, and an omitted X changes a digit. A trajectory has the times, and `s` where its integrator
stores it (`trajectory.py`).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

import numpy as np

from openflowsheet.dynamic import formula
from openflowsheet.dynamic.checkpoint import decoded, encoded
from openflowsheet.dynamic.formula import HistoryRow
from openflowsheet.dynamic.trajectory import TrajectoryRow

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.dynamic.ledger import Ledger
    from openflowsheet.dynamic.run_state import RunState

__all__ = ["first_row", "read_history", "stored_history", "trajectory_row"]


def trajectory_row(state: RunState, timed: bool = False) -> TrajectoryRow:
    """The newest row of `state`, with its `s` when `timed`."""
    row = state.history[0]
    return TrajectoryRow(state.t, row.order, row.x, row.s if timed else None)


def stored_history(state: RunState, count: int) -> dict[str, Any]:
    """The members `history`, the newest `count` rows, newest first, and `t_r` of a checkpoint's
    body."""
    rows = [
        {
            "s": row.s,
            "order": row.order,
            "x": encoded(row.x),
            "X": encoded(row.own),
            "q": encoded(row.q),
        }
        for row in state.history[:count]
    ]
    return {"t_r": state.t_r, "history": rows}


def first_row(
    t0: float, contents: npt.NDArray[np.float64], ledger: Ledger
) -> formula.TrajectoryRow:
    """The first row of a run as its ledger reads it (`Ledger.document`): a resumed run knows only
    the balances' columns of it, and the integrals start at 0."""
    x = np.full(ledger.width, np.nan)
    x[ledger.columns] = contents
    return formula.TrajectoryRow(t0, 0.0, 0, x, ledger.zero())


def read_history(body: Mapping[str, Any]) -> list[HistoryRow]:
    """The loop's rows from `stored_history`."""
    return [
        HistoryRow(
            row["s"],
            row["order"],
            decoded(row["x"]),
            decoded(row["X"]),
            decoded(row["q"]).reshape(2, -1),
        )
        for row in body["history"]
    ]
