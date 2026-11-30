"""Energy scales of a v2-compiled run (ADR 0063 D6, S7), F4-WO4a.

`ĥ`'s scale is the kind nominal `SolvePolicy.scales["specific_enthalpy"]`, which D6 fixes as
c_ref·s_T (s_T = `scales["temperature"]`); its step bound is c_ref times the T step bound; the
energy check is τ_E = 1e-5 W + 1e-8 E with
E = Σ|Q| + Σ|W| + Σ_S ṁ_S c_ref ΔT_ref + Σ_r |ξ_r Δr h_r|. c_ref and ΔT_ref are the policy's
`energy_check: {capacity_ref, delta_T_ref}` (registered values 2.0e3 J/(kg K) and 100 K).

**Code supplies no default.** A policy without `scales["specific_enthalpy"]`,
`scales["temperature"]` or `energy_check` is refused (`PolicyScalesError`), so every constant
is in `policy_sha256`; a v1 policy carries none of them and is never read here. **No scale,
bound or tolerance reads |ĥ|, |Ḣ| or a shift** (S7): every function below takes the policy's
constants and flows only, so a shift of Δf h° moves none of them (E-F4-5).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any, Final

__all__ = [
    "ENERGY_ABSOLUTE",
    "ENERGY_RELATIVE",
    "EnergyScales",
    "PolicyScalesError",
    "energy_scales",
    "energy_tolerance",
    "enthalpy_step_bound",
]

#: D6: τ_E = ENERGY_ABSOLUTE + ENERGY_RELATIVE·E, in W.
ENERGY_ABSOLUTE: Final = 1e-5
ENERGY_RELATIVE: Final = 1e-8
#: The kind whose nominal is ĥ's scale.
ENTHALPY_KIND: Final = "specific_enthalpy"


class PolicyScalesError(ValueError):
    """A policy that does not carry D6's constants, or carries inconsistent ones."""


@dataclass(frozen=True, slots=True)
class EnergyScales:
    """D6's constants, read from one policy."""

    #: `scales["specific_enthalpy"]`, J/kg: ĥ's nominal (= c_ref·s_T).
    enthalpy: float
    #: `scales["temperature"]`, K.
    temperature: float
    #: `energy_check.capacity_ref`, J/(kg K).
    capacity_ref: float
    #: `energy_check.delta_T_ref`, K.
    delta_t_ref: float


def energy_scales(policy: Mapping[str, Any]) -> EnergyScales:
    """D6's constants of `policy` (a `SolvePolicy` document). Raises `PolicyScalesError` when one
    is absent or not positive, or when `scales["specific_enthalpy"]` is not c_ref·s_T exactly."""
    scales = policy.get("scales", {})
    check = policy.get("energy_check")
    missing = [name for name in (ENTHALPY_KIND, "temperature") if name not in scales]
    if missing or not isinstance(check, Mapping):
        absent = [f"scales[{name!r}]" for name in missing] + (
            [] if isinstance(check, Mapping) else ["energy_check"]
        )
        raise PolicyScalesError(f"policy carries no {', '.join(absent)} (ADR 0063 D6)")
    found = EnergyScales(
        enthalpy=float(scales[ENTHALPY_KIND]),
        temperature=float(scales["temperature"]),
        capacity_ref=float(check["capacity_ref"]),
        delta_t_ref=float(check["delta_T_ref"]),
    )
    if not min(found.enthalpy, found.temperature, found.capacity_ref, found.delta_t_ref) > 0.0:
        raise PolicyScalesError(f"D6's constants must be positive: {found}")
    if found.enthalpy != found.capacity_ref * found.temperature:
        raise PolicyScalesError(
            f"scales['specific_enthalpy'] = {found.enthalpy!r} is not capacity_ref·s_T = "
            f"{found.capacity_ref!r}·{found.temperature!r} (ADR 0063 D6)"
        )
    return found


def enthalpy_step_bound(scales: EnergyScales, temperature_step: float) -> float:
    """D6: the step bound on ĥ (J/kg) for the T step bound `temperature_step` (K)."""
    return scales.capacity_ref * temperature_step


def energy_tolerance(
    scales: EnergyScales,
    duties: Iterable[float] = (),
    works: Iterable[float] = (),
    mass_flows: Iterable[float] = (),
    reaction_terms: Iterable[float] = (),
) -> float:
    """D6: τ_E (W) of one balance, with E summed in the order given: |Q| per duty, |W| per work,
    ṁ c_ref ΔT_ref per stream, |ξ Δr h| per reaction term."""
    total = 0.0
    for duty in duties:
        total += abs(duty)
    for work in works:
        total += abs(work)
    for flow in mass_flows:
        total += flow * scales.capacity_ref * scales.delta_t_ref
    for term in reaction_terms:
        total += abs(term)
    return ENERGY_ABSOLUTE + ENERGY_RELATIVE * total
