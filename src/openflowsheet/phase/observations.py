"""The numbers behind an attempt's cause, as `phase.contract` records them in
`AttemptRecord.observations` (X08 review ruling 1): moved from there (F6-SATB)."""

from __future__ import annotations

from typing import Any

import numpy as np
import numpy.typing as npt

from openflowsheet.phase.indicators import Indicators

__all__ = ["observed_direction", "screen_values"]


def observed_direction(
    blockers: tuple[str, ...], amounts: Any, x: npt.NDArray[np.float64]
) -> dict[str, float]:
    """`_Run.blocked`'s observations: each blocker's `amount:<P>:<L>` at `x`, first
    reading kept (W3 rulings §14.1 (b) v)."""
    observed: dict[str, float] = {}
    for vid in blockers:
        for at, slot, value in amounts(vid, x):
            observed.setdefault(f"amount:{at}:{slot}", value)
    return observed


def screen_values(point: str, indicators: Indicators) -> dict[str, float]:
    """Ruling 1 (Q1): a refused screen's ι per slot and its closure's tm_min, as computed."""
    found = {f"iota:{point}:{phase.render()}": value for phase, value in indicators.iota}
    if indicators.closure is not None and indicators.closure.tm_min is not None:
        found[f"tm_min:{point}"] = indicators.closure.tm_min
    return found
