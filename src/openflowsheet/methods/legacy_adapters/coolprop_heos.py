"""Legacy adapter of `coolprop-heos-v1` (ADR 0063 D1): h, s, v, Z, cp, lnphi_<c>, Psat, Tsat."""

from __future__ import annotations

from typing import Final

from openflowsheet.methods.legacy_adapters import LegacyAdapter

__all__ = ["ADAPTER"]

ADAPTER: Final = LegacyAdapter(
    "coolprop-heos-v1", ("h", "s", "v", "Z", "cp", "lnphi", "Psat", "Tsat")
)
