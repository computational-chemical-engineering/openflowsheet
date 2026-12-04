"""The energy check of a v2-compiled run (LINE07-slice D-S6 (4); ADR 0063 D6).

Per balanced unit (one with material inlets and outlets) and overall, the residual
Σ_out Ḣ − Σ_in Ḣ − ΣQ − ΣW (W) is judged against τ_E = 1e-5 W + 1e-8 E, with
E = Σ|Q| + Σ|W| + Σ_S ṁ_S c_ref ΔT_ref + Σ_r |ξ_r Δr h_r| (`material.scales.energy_tolerance`,
whose constants are the policy's `energy_check`; no tolerance reads |Ḣ| or a shift, so a shift
of Δf h° moves none of them, E-F4-5). Q and W are the heat and work into the fluid. Each Ḣ is the
caller's, evaluated on the verifier's fresh composition (ADR 0063 D8).

The residual is an exactly rounded sum (`math.fsum`), so its value does not depend on the order
the terms are given in. Overall, the boundary is the set of balanced units: a connection that is
an outlet of one balanced unit and an inlet of another cancels and does not enter E; every other
connection, every Q and every W does. Check ids: `energy_balance.<unit>`, `energy_balance.overall`.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from openflowsheet.material.scales import EnergyScales, energy_tolerance
from openflowsheet.verify import CheckResult, evaluated

__all__ = ["StreamEnergy", "UnitEnergy", "energy_checks"]

CATEGORY: Final = "energy_balance"


@dataclass(frozen=True, slots=True)
class StreamEnergy:
    """One material port's connection: its id, mass flow (kg/s) and enthalpy flow (W)."""

    connection: str
    mass_flow: float
    enthalpy_flow: float


@dataclass(frozen=True, slots=True)
class UnitEnergy:
    """One balanced unit's terms: inlet and outlet streams, heat and work into the fluid (W),
    and its reaction terms ξ_r Δr h_r (W)."""

    unit: str
    inlets: tuple[StreamEnergy, ...]
    outlets: tuple[StreamEnergy, ...]
    duties: tuple[float, ...] = ()
    works: tuple[float, ...] = ()
    reaction_terms: tuple[float, ...] = ()


def _residual(
    inlets: Sequence[StreamEnergy],
    outlets: Sequence[StreamEnergy],
    duties: Sequence[float],
    works: Sequence[float],
) -> float:
    return math.fsum(
        [
            *(s.enthalpy_flow for s in outlets),
            *(-s.enthalpy_flow for s in inlets),
            *(-q for q in duties),
            *(-w for w in works),
        ]
    )


def _check(
    subject: str,
    scales: EnergyScales,
    inlets: Sequence[StreamEnergy],
    outlets: Sequence[StreamEnergy],
    duties: Sequence[float],
    works: Sequence[float],
    reaction_terms: Sequence[float],
) -> CheckResult:
    tolerance = energy_tolerance(
        scales,
        duties,
        works,
        [s.mass_flow for s in (*inlets, *outlets)],
        reaction_terms,
    )
    return evaluated(
        id=f"{CATEGORY}.{subject}",
        category=CATEGORY,
        subject=subject,
        value=_residual(inlets, outlets, duties, works),
        tolerance=tolerance,
    )


def energy_checks(scales: EnergyScales, units: Sequence[UnitEnergy]) -> tuple[CheckResult, ...]:
    """D-S6 (4): one check per unit in the order given, then the overall one (none when no unit
    is balanced)."""
    if not units:
        return ()
    found = [
        _check(u.unit, scales, u.inlets, u.outlets, u.duties, u.works, u.reaction_terms)
        for u in units
    ]
    inner = Counter(s.connection for u in units for s in u.outlets) & Counter(
        s.connection for u in units for s in u.inlets
    )
    inlets = [s for u in units for s in u.inlets if s.connection not in inner]
    outlets = [s for u in units for s in u.outlets if s.connection not in inner]
    found.append(
        _check(
            "overall",
            scales,
            inlets,
            outlets,
            [q for u in units for q in u.duties],
            [w for u in units for w in u.works],
            [t for u in units for t in u.reaction_terms],
        )
    )
    return tuple(found)
