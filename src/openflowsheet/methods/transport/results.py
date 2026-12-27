"""What a transport `property_source` returns (X17 registration §7): per item, a value at each state
or the typed refusal of that state. Shared by S-KG and S-CP; this module imports nothing above
`numpy` (repo-layers: `methods` sits below `registry`, so the router maps `Refusal` to `Coded`)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

__all__ = ["Refusal", "Served"]


@dataclass(frozen=True, slots=True)
class Refusal:
    """A typed refusal: a catalogued code and its params. The caller maps it to the registry's
    `Coded`."""

    code: str
    params: Mapping[str, str]


@dataclass(frozen=True, slots=True)
class Served:
    """One item over N states: `values` (N,) for `mu` and `lambda`, (N, pairs) for `D_ms`, NaN
    at a refused state; `refusals` the typed refusal of each state, None where served."""

    values: NDArray[np.float64]
    refusals: tuple[Refusal | None, ...]
