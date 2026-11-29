"""Legacy adapter of `wilson-ig-v2` (ADR 0063 D1): h, s and lnphi_<c> (v2 adds `s` to v1)."""

from __future__ import annotations

from typing import Final

from openflowsheet.methods.legacy_adapters import LegacyAdapter

__all__ = ["ADAPTER"]

ADAPTER: Final = LegacyAdapter("wilson-ig-v2", ("h", "s", "lnphi"))
