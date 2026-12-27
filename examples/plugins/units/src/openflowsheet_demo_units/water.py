"""`demo_units.water`: a delegating property method (ADR 0063 D1, D2).

A delegating method hands the core a `Delegate`: which record it admits, how it builds the
provider that computes, and its ideal-gas anchor. This one delegates to the packaged IAPWS-95
provider; a plugin with its own equation of state returns its own `PropertyProvider` from `build`.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

from openflowsheet.methods.legacy_adapters import iapws95
from openflowsheet.thermo import PropertyProvider
from openflowsheet.thermo.iapws95 import Iapws95Provider

__all__ = ["DELEGATE"]


def _build(components: tuple[str, ...]) -> PropertyProvider:
    return Iapws95Provider()


DELEGATE: Final = replace(iapws95.DELEGATE, build=_build)
