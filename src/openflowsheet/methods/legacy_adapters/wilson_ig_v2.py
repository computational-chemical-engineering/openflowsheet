"""Legacy adapter of `wilson-ig-v2` (ADR 0063 D1): h, s and lnphi_<c> (v2 adds `s` to v1).

`DELEGATE` is `composed.wilson-ig-v2`'s factory (D2): the substream and its parameter set are
`s10`'s indexed records, and the provider is built on the packaged copy of that file as the
binder builds it (`application.revision_binding.basis_provider`), so its data is all in records.
Its vapour is an ideal gas, so its `ig` anchor is its VAPOR of pure c at (T°, P°) (ADR 0063 D4).
"""

from __future__ import annotations

from typing import Final

from openflowsheet import resources
from openflowsheet.compiled import EvaluationContext
from openflowsheet.methods.compose import Delegate
from openflowsheet.methods.convention import AnchorValue
from openflowsheet.methods.legacy_adapters import LegacyAdapter, pure_phase
from openflowsheet.thermo import PropertyProvider
from openflowsheet.thermo.wilson_ig import RECORDS_PATH
from openflowsheet.thermo.wilson_ig_v2 import WilsonIdealGasProviderV2

__all__ = ["ADAPTER", "DELEGATE"]

ADAPTER: Final = LegacyAdapter("wilson-ig-v2", ("h", "s", "lnphi"))


def _build(components: tuple[str, ...]) -> WilsonIdealGasProviderV2:
    return WilsonIdealGasProviderV2(resources.packaged_path(RECORDS_PATH))


def _ideal_gas(provider: PropertyProvider, component: str) -> AnchorValue | str:
    context = EvaluationContext(ADAPTER.provider_id, provider.describe().data_sha256)
    return pure_phase(provider, component, "VAPOR", True, context)


DELEGATE: Final = Delegate(
    ADAPTER, "file", RECORDS_PATH, None, own_data=False, build=_build, ideal_gas=_ideal_gas
)
