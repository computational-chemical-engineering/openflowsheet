"""Legacy adapter of `iapws95-v1` (ADR 0063 D1): h, s, v, Z, cp, lnphi_H2O, Psat, Tsat."""

from __future__ import annotations

from typing import Final

from openflowsheet.methods.legacy_adapters import LegacyAdapter

__all__ = ["ADAPTER"]

ADAPTER: Final = LegacyAdapter("iapws95-v1", ("h", "s", "v", "Z", "cp", "lnphi", "Psat", "Tsat"))
