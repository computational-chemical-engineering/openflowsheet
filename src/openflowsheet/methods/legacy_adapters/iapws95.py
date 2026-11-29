"""Legacy adapter of `iapws95-v1` (ADR 0063 D1): h, s, v, Z, cp, lnphi_H2O, Psat, Tsat.

`DELEGATE` is `composed.iapws95-v1`'s factory (D2): one record with water's InChIKey, of which the
method reads only identity and `formation`; the coefficient file is the provider's own data.
"""

from __future__ import annotations

from typing import Final

from openflowsheet.methods.compose import Delegate
from openflowsheet.methods.legacy_adapters import LegacyAdapter
from openflowsheet.thermo.iapws95 import Iapws95Provider

__all__ = ["ADAPTER", "DELEGATE", "WATER_INCHIKEY"]

ADAPTER: Final = LegacyAdapter("iapws95-v1", ("h", "s", "v", "Z", "cp", "lnphi", "Psat", "Tsat"))
WATER_INCHIKEY: Final = "XLYOFNOQVPJJNP-UHFFFAOYSA-N"


def _build(components: tuple[str, ...]) -> Iapws95Provider:
    return Iapws95Provider()


DELEGATE: Final = Delegate(ADAPTER, "inchikey", None, WATER_INCHIKEY, own_data=True, build=_build)
