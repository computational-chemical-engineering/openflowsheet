"""Legacy adapter of `coolprop-heos-v1` (ADR 0063 D1): h, s, v, Z, cp, lnphi_<c>, Psat, Tsat.

`DELEGATE` is `composed.coolprop-heos-v1`'s factory (D2): one `s07` record, the provider built with
its legacy id; CoolProp's fluid table is the provider's own data. Its `ig` anchor is α° alone
(Q2.R9 (b)) at (T°, ρ° = P°/(R T°)) with the fluid's own R and T_red, from the provider's private
`_jet` on the state its guard builds (ADR 0063 F4-WO3, Amendment 3): the guard runs first and its
refusal is the anchor's cause, then the declared box.
"""

from __future__ import annotations

from typing import Final

from openflowsheet.methods.compose import Delegate
from openflowsheet.methods.convention import P_STD, T_STD, AnchorValue
from openflowsheet.methods.legacy_adapters import LegacyAdapter, domain_refusal
from openflowsheet.thermo import PropertyProvider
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


def _ideal_gas(provider: PropertyProvider, component: str) -> AnchorValue | str:
    assert isinstance(provider, CoolPropHeosProvider)
    refusal = provider._guard() or domain_refusal(provider)
    if refusal is not None:
        return refusal
    fluid = provider._fluid
    tau = fluid.t_red / T_STD
    try:
        ideal, _ = provider._jet(T_STD, P_STD / (fluid.r * T_STD))
    except RuntimeError as error:  # the kernel's `_EvaluationError`
        return str(error)
    return AnchorValue(
        fluid.r * T_STD * (1.0 + tau * ideal.t), fluid.r * (tau * ideal.t - ideal.phi)
    )


DELEGATE: Final = Delegate(
    ADAPTER, "record", RECORDS_PATH, None, own_data=True, build=_build, ideal_gas=_ideal_gas
)
