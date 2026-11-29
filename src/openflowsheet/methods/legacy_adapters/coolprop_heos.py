"""Legacy adapter of `coolprop-heos-v1` (ADR 0063 D1): h, s, v, Z, cp, lnphi_<c>, Psat, Tsat.

`DELEGATE` is `composed.coolprop-heos-v1`'s factory (D2): one `s07` record, the provider built with
its legacy id; CoolProp's fluid table is the provider's own data.
"""

from __future__ import annotations

from typing import Final

from openflowsheet.methods.compose import Delegate
from openflowsheet.methods.legacy_adapters import LegacyAdapter
from openflowsheet.thermo.coolprop_heos import CoolPropHeosProvider

__all__ = ["ADAPTER", "DELEGATE", "RECORDS_PATH"]

ADAPTER: Final = LegacyAdapter(
    "coolprop-heos-v1", ("h", "s", "v", "Z", "cp", "lnphi", "Psat", "Tsat")
)
#: The legacy file whose records name the fluids (the S07 basis' `record_source`).
RECORDS_PATH: Final = "benchmarks/s07/components.yaml"


def _build(components: tuple[str, ...]) -> CoolPropHeosProvider:
    (component,) = components
    return CoolPropHeosProvider(component)


DELEGATE: Final = Delegate(ADAPTER, "record", RECORDS_PATH, None, own_data=True, build=_build)
