"""Legacy adapter of `iapws95-v1` (ADR 0063 D1): h, s, v, Z, cp, lnphi_H2O, Psat, Tsat.

`DELEGATE` is `composed.iapws95-v1`'s factory (D2, ADR 0063 Amendment SL-09): one record
identified as water (its InChIKey, else its CAS number) whose `molar_mass` is the kernel's M
exactly, of which the method reads identity, `molar_mass` and `formation`; the coefficient file is
the provider's own data.
Its `ig` anchor is φ° alone (Q2.R9 (b)): h_ig = R T° (1 + τ φ°_τ), s_ig = R (τ φ°_τ − φ°(τ, δ°)),
τ = T_c/T°, δ° = P°/(R_s T° ρ_c), from the kernel's `phi_jet`, inside the declared box.
"""

from __future__ import annotations

from typing import Final

from openflowsheet.methods.compose import Delegate
from openflowsheet.methods.convention import P_STD, T_STD, AnchorValue
from openflowsheet.methods.legacy_adapters import LegacyAdapter, domain_refusal
from openflowsheet.thermo import PropertyProvider
from openflowsheet.thermo.iapws95 import R_S, RHO_C, T_C, Iapws95Provider, M, R, phi_jet

__all__ = ["ADAPTER", "DELEGATE", "WATER_CAS", "WATER_INCHIKEY"]

ADAPTER: Final = LegacyAdapter("iapws95-v1", ("h", "s", "v", "Z", "cp", "lnphi", "Psat", "Tsat"))
WATER_INCHIKEY: Final = "XLYOFNOQVPJJNP-UHFFFAOYSA-N"
WATER_CAS: Final = "7732-18-5"


def _build(components: tuple[str, ...]) -> Iapws95Provider:
    return Iapws95Provider()


def _ideal_gas(provider: PropertyProvider, component: str) -> AnchorValue | str:
    outside = domain_refusal(provider)
    if outside is not None:
        return outside
    tau = T_C / T_STD
    ideal, _ = phi_jet(tau, P_STD / (R_S * T_STD * RHO_C))
    return AnchorValue(R * T_STD * (1.0 + tau * ideal.t), R * (tau * ideal.t - ideal.phi))


DELEGATE: Final = Delegate(
    ADAPTER,
    "identity",
    None,
    WATER_INCHIKEY,
    own_data=True,
    build=_build,
    ideal_gas=_ideal_gas,
    cas=WATER_CAS,
    molar_mass=M,
)
