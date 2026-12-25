"""The weighted norm of a step's errors (`docs/design/TX-design.md` 2.2)."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    import numpy.typing as npt

__all__ = ["WeightedNorm", "blocks_of"]


@dataclass(frozen=True, slots=True)
class WeightedNorm:
    """w_q = rtol |x_q| + atol_q at the last accepted x. The norm is the largest over the blocks of
    the root mean square of e_q/w_q in a block, algebraic columns included. `blocks` has a number
    per column (`blocks_of`); without it all columns are one block. So a part of the problem where
    nothing happens does not loosen the test of the rest."""

    rtol: float
    atol: npt.NDArray[np.float64]
    blocks: npt.NDArray[np.int64] | None = None

    def weights(self, last: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
        return np.asarray(self.rtol * np.abs(last) + self.atol, dtype=np.float64)

    def size(self, error: npt.NDArray[np.float64], weights: npt.NDArray[np.float64]) -> float:
        squares = (error / weights) ** 2
        if self.blocks is None:
            return float(np.sqrt(np.mean(squares)))
        means = np.bincount(self.blocks, squares) / np.bincount(self.blocks)
        return float(np.sqrt(np.max(means)))


def blocks_of(
    columns: Sequence[str], owner_of: Callable[[str], str], leaves: Mapping[str, str]
) -> npt.NDArray[np.int64]:
    """The block of each column: a unit instance with its own columns and those of every connection
    that leaves it. `owner_of(column)` is an instance or a connection
    (`units_v2.binding.owner_of`), `leaves` the instance at the outlet end of each connection."""
    owners = [owner_of(column) for column in columns]
    names = [leaves.get(owner, owner) for owner in owners]
    numbers = {name: at for at, name in enumerate(dict.fromkeys(names))}
    return np.array([numbers[name] for name in names], dtype=np.int64)
