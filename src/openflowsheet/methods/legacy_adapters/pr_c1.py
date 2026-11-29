"""Legacy adapter of `pr-c1-v1` (ADR 0063 D1): h, Z, v and lnphi_<c> (no s, cp, Psat, Tsat).

`DELEGATE` is `composed.pr-c1-v1`'s factory (D2): the substream is `m01`'s indexed records in
file order, and `PrC1Provider` reads that file, so its data is all in records.
"""

from __future__ import annotations

from typing import Final

from openflowsheet.methods.compose import Delegate
from openflowsheet.methods.legacy_adapters import LegacyAdapter
from openflowsheet.thermo.pr_c1 import RECORDS_PATH, PrC1Provider

__all__ = ["ADAPTER", "DELEGATE"]

ADAPTER: Final = LegacyAdapter("pr-c1-v1", ("h", "v", "Z", "lnphi"))


def _build(components: tuple[str, ...]) -> PrC1Provider:
    return PrC1Provider()


DELEGATE: Final = Delegate(ADAPTER, "file", RECORDS_PATH, None, own_data=False, build=_build)
