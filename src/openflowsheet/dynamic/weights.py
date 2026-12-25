"""The weighted norm of a step's errors (`docs/design/TX-design.md` 2.2)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    import numpy.typing as npt

__all__ = ["WeightedNorm"]


@dataclass(frozen=True, slots=True)
class WeightedNorm:
    """w_q = rtol |x_q| + atol_q at the last accepted x; the norm is the root mean square of e_q/w_q
    over all columns, algebraic ones included."""

    rtol: float
    atol: npt.NDArray[np.float64]

    def weights(self, last: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
        return np.asarray(self.rtol * np.abs(last) + self.atol, dtype=np.float64)

    def size(self, error: npt.NDArray[np.float64], weights: npt.NDArray[np.float64]) -> float:
        return float(np.sqrt(np.mean((error / weights) ** 2)))
