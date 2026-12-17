"""The vocabulary registry `vocab-v2` (ADR 0063 D1; X17 registration decision 2b): the static
`vocab` capability space.

An item names one thermodynamic quantity a property method can provide, with the quantity kind it
has on each amount basis. Standard library only: `registry.tokens` imports `VOCABULARY` from here.

ADR 0063 D1 names the fields and the eleven items and tabulates the kinds; where it is silent
(`index` of `Psat` and `Tsat`, `phase_specific`, `derivatives`) the values below are the reading
that changes no byte, logged as DECISION F4-WO1-1 in `docs/F4_DECISIONS.md`. `vocab-v2` is
`vocab-v1`'s eleven items unchanged plus the transport items `mu`, `lambda` and `D_ms` (X17).
"""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Final, Literal

__all__ = ["ITEMS", "NAMES", "VERSION", "Item"]

VERSION: Final = "vocab-v2"

type Index = Literal["none", "component", "component_pair", "species", "phase"]
type Basis = Literal["mol", "segment_mol", "kg"]


@dataclass(frozen=True, slots=True)
class Item:
    """One vocabulary item (ADR 0063 D1)."""

    name: str
    index: Index
    kind_by_basis: MappingProxyType[Basis, str]
    phase_specific: bool
    reference_dependent: bool
    #: Maximum derivative order provided, per input: `T`, `P`, `n`.
    derivatives: MappingProxyType[str, int]


def _kinds(mol: str, segment_mol: str, kg: str) -> MappingProxyType[Basis, str]:
    return MappingProxyType({"mol": mol, "segment_mol": segment_mol, "kg": kg})


_ENTHALPY = _kinds("molar_enthalpy", "segment_molar_enthalpy", "specific_enthalpy")
_ENTROPY = _kinds("molar_entropy", "segment_molar_entropy", "specific_entropy")
_CP = _kinds("molar_heat_capacity", "segment_molar_heat_capacity", "specific_heat_capacity")
_VOLUME = _kinds("molar_volume", "segment_molar_volume", "specific_volume")
_DIMENSIONLESS = _kinds("dimensionless", "dimensionless", "dimensionless")
_PRESSURE = _kinds("pressure", "pressure", "pressure")
_TEMPERATURE = _kinds("temperature", "temperature", "temperature")
_VISCOSITY = _kinds("dynamic_viscosity", "dynamic_viscosity", "dynamic_viscosity")
_CONDUCTIVITY = _kinds("thermal_conductivity", "thermal_conductivity", "thermal_conductivity")
_DIFFUSIVITY = _kinds("diffusivity", "diffusivity", "diffusivity")


def _d(t: int, p: int, n: int) -> MappingProxyType[str, int]:
    return MappingProxyType({"T": t, "P": p, "n": n})


def _item(
    name: str,
    index: Index,
    kinds: MappingProxyType[Basis, str],
    *,
    phase_specific: bool,
    reference_dependent: bool,
    derivatives: MappingProxyType[str, int],
) -> Item:
    return Item(name, index, kinds, phase_specific, reference_dependent, derivatives)


ITEMS: Final[MappingProxyType[str, Item]] = MappingProxyType(
    {
        item.name: item
        for item in (
            _item(
                "h",
                "none",
                _ENTHALPY,
                phase_specific=True,
                reference_dependent=True,
                derivatives=_d(1, 1, 1),
            ),
            _item(
                "s",
                "none",
                _ENTROPY,
                phase_specific=True,
                reference_dependent=True,
                derivatives=_d(1, 1, 1),
            ),
            _item(
                "g",
                "none",
                _ENTHALPY,
                phase_specific=True,
                reference_dependent=True,
                derivatives=_d(1, 1, 1),
            ),
            _item(
                "v",
                "none",
                _VOLUME,
                phase_specific=True,
                reference_dependent=False,
                derivatives=_d(1, 1, 1),
            ),
            _item(
                "Z",
                "none",
                _DIMENSIONLESS,
                phase_specific=True,
                reference_dependent=False,
                derivatives=_d(1, 1, 1),
            ),
            _item(
                "cp",
                "none",
                _CP,
                phase_specific=True,
                reference_dependent=False,
                derivatives=_d(1, 1, 1),
            ),
            _item(
                "lnphi",
                "component",
                _DIMENSIONLESS,
                phase_specific=True,
                reference_dependent=False,
                derivatives=_d(1, 1, 1),
            ),
            _item(
                "Psat",
                "none",
                _PRESSURE,
                phase_specific=False,
                reference_dependent=False,
                derivatives=_d(1, 0, 0),
            ),
            _item(
                "Tsat",
                "none",
                _TEMPERATURE,
                phase_specific=False,
                reference_dependent=False,
                derivatives=_d(0, 1, 0),
            ),
            _item(
                "h_ig",
                "none",
                _ENTHALPY,
                phase_specific=False,
                reference_dependent=True,
                derivatives=_d(1, 0, 1),
            ),
            _item(
                "s_ig",
                "none",
                _ENTROPY,
                phase_specific=False,
                reference_dependent=True,
                derivatives=_d(1, 1, 1),
            ),
            # vocab-v2 (X17 registration decision 2b): output-only transport items, no derivatives.
            _item(
                "mu",
                "none",
                _VISCOSITY,
                phase_specific=True,
                reference_dependent=False,
                derivatives=_d(0, 0, 0),
            ),
            _item(
                "lambda",
                "none",
                _CONDUCTIVITY,
                phase_specific=True,
                reference_dependent=False,
                derivatives=_d(0, 0, 0),
            ),
            _item(
                "D_ms",
                "component_pair",
                _DIFFUSIVITY,
                phase_specific=True,
                reference_dependent=False,
                derivatives=_d(0, 0, 0),
            ),
        )
    }
)

#: The `vocab` space names (`vocab:lnphi` is `lnphi[c]`: the token grammar has no brackets).
NAMES: Final = frozenset(ITEMS)
