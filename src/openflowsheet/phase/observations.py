"""The numbers behind an attempt's cause, as `phase.contract` records them in
`AttemptRecord.observations` (X08 review ruling 1): moved from there (F6-SATB); and what its screen
read of a point."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import numpy.typing as npt

from openflowsheet.phase.indicators import Indicators
from openflowsheet.phase.trials import TAU_TM

__all__ = ["Screened", "observed_direction", "screen_values"]


@dataclass(frozen=True, slots=True)
class Screened:
    """One `phase_set` point of a trial as the screen read it: its place in the signature, its
    inputs, its flag (`indicator`, `amount`, `refused` or `None`), the refusal's text, the slots a
    `SetChangedError` removed, and the indicators."""

    index: int
    inputs: tuple[float, ...]
    flag: str | None
    failure: str | None
    removed: tuple[tuple[str, float], ...]
    indicators: Indicators | None

    @property
    def refuted(self) -> bool:
        """An indicator below -tau_tm, or a witness of the search in place of an untracked slot
        (below -tau_tm by its definition, `phase.stability`): the closure refuses the set here (ADR
        0064 Amendment 13)."""
        found = self.indicators
        if found is None:
            return False
        if any(value < -TAU_TM for _, value in found.iota):
            return True
        return found.closure is not None and found.closure.witness is not None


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
