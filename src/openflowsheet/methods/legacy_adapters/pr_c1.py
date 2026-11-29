"""Legacy adapter of `pr-c1-v1` (ADR 0063 D1): h, Z, v and lnphi_<c> (no s, cp, Psat, Tsat)."""

from __future__ import annotations

from typing import Final

from openflowsheet.methods.legacy_adapters import LegacyAdapter

__all__ = ["ADAPTER"]

ADAPTER: Final = LegacyAdapter("pr-c1-v1", ("h", "v", "Z", "lnphi"))
