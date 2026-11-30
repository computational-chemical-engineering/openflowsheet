"""Legacy adapter of `pr-c1-v1` (ADR 0063 D1): h, Z, v and lnphi_<c> (no s, cp, Psat, Tsat).

`DELEGATE` is `composed.pr-c1-v1`'s factory (D2): the substream is `m01`'s indexed records in
file order, and `PrC1Provider` reads that file, so its data is all in records. Its `ig` anchor is
`pr_c1.h_ig` (ADR 0063 D4, A3-a: the ideal-gas c_p integral its h sums with the departure),
inside the declared box; PR-C1 provides no `s`.
"""

from __future__ import annotations

from typing import Final

from openflowsheet.methods.compose import Delegate
from openflowsheet.methods.convention import T_STD, AnchorValue
from openflowsheet.methods.legacy_adapters import LegacyAdapter, domain_refusal
from openflowsheet.thermo import PropertyProvider
from openflowsheet.thermo.pr_c1 import COMPONENTS, RECORDS_PATH, PrC1Provider, h_ig

__all__ = ["ADAPTER", "DELEGATE"]

ADAPTER: Final = LegacyAdapter("pr-c1-v1", ("h", "v", "Z", "lnphi"))


def _build(components: tuple[str, ...]) -> PrC1Provider:
    return PrC1Provider()


def _ideal_gas(provider: PropertyProvider, component: str) -> AnchorValue | str:
    outside = domain_refusal(provider)
    return outside or AnchorValue(h_ig(T_STD, COMPONENTS.index(component)), None)


DELEGATE: Final = Delegate(
    ADAPTER, "file", RECORDS_PATH, None, own_data=False, build=_build, ideal_gas=_ideal_gas
)
