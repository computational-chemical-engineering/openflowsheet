"""The sheet method of `docs/derivations/F6-std-seed.md` §2 (`test.syn001-elemental`), test-only
(F6-W5b1, DECISION F6-W5b1-1), and its closed forms.

ADR 0063 composes no SYN-001 method (finding A4-a of the rulings), so the method is built as
`routed_support.mg_ll` builds MG-LL: X08's SYN-001 face (`tests/f5/x08_methods.syn001()`: MG's
form with A = 0, SYN-001's constants, ideal-gas datum h = s = 0 at (T°, P°), T° the double
nearest 298.15 K) as a `NativeProvider` over X08's three-component lock, its records' molar
masses replaced by M = 0.1 kg/mol (records A, B, C; no formation data, anchor `ig`). The lock's
component ids W, H, HO stand for SYN-001's A, B, C (in that order). No registry entry, no served
digest. The face states §2's potentials with §2's shifts already applied (h_c^V = c_p (T − T°),
h_c^L = c_p (T − T°) − L_c + v (P − P_r)), which in exact arithmetic is SYN-001's native potential
plus the shift Δ_c = −(c_p (T° − T_r) + L_c); the rounding is the face's, within class (R).

Closed forms (exact arithmetic, `decimal` at 50 digits), per mole; ĥ = Ḣ / ṁ with ṁ = M Σ n:

    h_c^V = c_p (T − T°)                          s_c^V = c_p ln(T/T°) − R ln(P/P°) − R ln y_c
    h_c^L = c_p (T − T°) − L_c + v (P − P_r)      s_c^L = c_p ln(T/T°) − L_c/T_b,c − R ln x_c
    K_c   = (P_r/P) exp[(L_c/R)(1/T_b,c − 1/T) + v (P − P_r)/(R T)]

and a two-phase state's split by Rachford-Rice on those K (bisection in `decimal`).
"""

from __future__ import annotations

import dataclasses
import sys
from collections.abc import Sequence
from decimal import Decimal, getcontext
from pathlib import Path
from typing import Final

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests" / "f4"), str(ROOT / "tests"), str(ROOT / "tests" / "f5")]

from compose_support import SUBSTREAM, method  # type: ignore[import-not-found]  # noqa: E402
from material_support import ELEMENTAL, POLICY  # type: ignore[import-not-found]  # noqa: E402
from test_x08_lock import x08_lock  # type: ignore[import-not-found]  # noqa: E402
from x08_methods import syn001  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.material.layout import (  # noqa: E402
    ComponentFacts,
    ConnectionInput,
    ConnectionLayout,
    MaterialFacts,
    draft_connection,
)
from openflowsheet.material.model import Composition, MaterialModel  # noqa: E402
from openflowsheet.material.scales import energy_scales  # noqa: E402
from openflowsheet.methods.description import PhaseModel  # noqa: E402
from openflowsheet.methods.native import NativeProvider, compose_method  # noqa: E402

getcontext().prec = 50

#: The lock's ids standing for SYN-001's A, B, C; M = 0.1 kg/mol each (sheet §2).
COMPONENTS: Final = ("W", "H", "HO")
M: Final = 0.1
DEFINITION_SHA: Final = "e" * 64
FACTS: Final = MaterialFacts(COMPONENTS, {c: ComponentFacts("mol", M) for c in COMPONENTS}, {})

#: SYN-001's constants (sheet §2) as exact decimals; T° the double nearest 298.15 K.
CP: Final = Decimal(100)
LATENT: Final = (Decimal(25000), Decimal(30000), Decimal(35000))
BOILING: Final = (Decimal(320), Decimal(360), Decimal(400))
V: Final = Decimal("1e-4")
R: Final = Decimal("8.31446261815324")  # the decimal string, as the generator
T_STD: Final = Decimal(298.15)
P_STD: Final = Decimal(100000)
P_R: Final = Decimal(100000)
M_D: Final = Decimal(M)  # the double, as the sheet's generator divides


class _SheetModel(MaterialModel):
    """The material model with M = 0.1 kg/mol for every component (sheet §2's records)."""

    def _masses(self, composition: Composition) -> tuple[float, ...]:
        return (M,) * len(COMPONENTS)


def fresh() -> tuple[MaterialModel, NativeProvider]:
    """A fresh composition of the sheet method and a material model over it (the verifier's
    `fresh_material`)."""
    lock = x08_lock(COMPONENTS)
    descriptor = method("cubic.pr-v1")
    pr = compose_method(descriptor, lock, SUBSTREAM, convention=ELEMENTAL)
    assert isinstance(pr, NativeProvider)
    face = syn001()
    ids = pr.describe().components
    assert ids == COMPONENTS, ids
    description = dataclasses.replace(
        pr.describe_method(),
        fluid_model=face.fluid_model,
        phase_models=tuple(PhaseModel(phase, ids) for phase in face.phase_models),
    )
    provider = NativeProvider(face, pr.describe(), description)
    composition = Composition(SUBSTREAM, descriptor.id, descriptor.version, provider)
    return _SheetModel(lock, [composition], energy_scales(POLICY)), provider


def material() -> MaterialModel:
    return fresh()[0]


def connection(name: str) -> ConnectionLayout:
    """A `mat-v1` `h_mass` connection of one fluid substream `mixed` holding A, B, C."""
    instance = {
        "template": "mat-v1",
        "thermal_coordinate": "h_mass",
        "substreams": [
            {
                "id": SUBSTREAM,
                "kind": "fluid",
                "components": list(COMPONENTS),
                "conserved_basis": {"preset": "true"},
                "grids": [],
                "attributes": [],
            }
        ],
    }
    return draft_connection(ConnectionInput(name, "sheet", instance, DEFINITION_SHA), FACTS)


# -- closed forms -------------------------------------------------------------------------------


def _d(value: float) -> Decimal:
    return Decimal(value)


def h_component(phase: str, c: int, t: Decimal, p: Decimal) -> Decimal:
    """h_c^phase (J/mol)."""
    h = CP * (t - T_STD)
    if phase == "LIQUID":
        h = h - LATENT[c] + V * (p - P_R)
    return h


def s_component(phase: str, c: int, t: Decimal, p: Decimal, fraction: Decimal) -> Decimal:
    """s_c^phase at mole fraction `fraction` (J/(mol K))."""
    s = CP * (t / T_STD).ln() - R * fraction.ln()
    if phase == "VAPOR":
        return s - R * (p / P_STD).ln()
    return s - LATENT[c] / BOILING[c]


def k_value(c: int, t: Decimal, p: Decimal) -> Decimal:
    exponent = (LATENT[c] / R) * (1 / BOILING[c] - 1 / t) + V * (p - P_R) / (R * t)
    return (P_R / p) * exponent.exp()


@dataclasses.dataclass(frozen=True)
class ClosedState:
    """A closed-form state: per-phase amounts (mol/s) and the mixture's ĥ (J/kg), ŝ (J/(kg K)),
    β (the vapour's share of the amount)."""

    amounts: dict[str, tuple[Decimal, ...]]
    h: Decimal
    s: Decimal
    beta: Decimal


def split(n: Sequence[float], t: float, p: float) -> dict[str, tuple[Decimal, ...]]:
    """The phase amounts at (n, T, P): Rachford-Rice on the closed-form K (a one-phase state
    when the root lies outside [0, 1])."""
    td, pd = _d(t), _d(p)
    z = [_d(v) for v in n]
    total = sum(z)
    k = [k_value(c, td, pd) for c in range(len(z))]

    def rr(beta: Decimal) -> Decimal:
        terms = zip(z, k, strict=True)
        return sum((zc / total) * (kc - 1) / (1 + beta * (kc - 1)) for zc, kc in terms)

    if rr(Decimal(0)) <= 0:
        return {"LIQUID": tuple(z)}
    if rr(Decimal(1)) >= 0:
        return {"VAPOR": tuple(z)}
    lo, hi = Decimal(0), Decimal(1)
    for _ in range(200):
        mid = (lo + hi) / 2
        if rr(mid) > 0:
            lo = mid
        else:
            hi = mid
    beta = (lo + hi) / 2
    liquid = tuple(zc / (1 + beta * (kc - 1)) * (1 - beta) for zc, kc in zip(z, k, strict=True))
    vapour = tuple(zc - lc for zc, lc in zip(z, liquid, strict=True))
    return {"VAPOR": vapour, "LIQUID": liquid}


def closed_state(n: Sequence[float], t: float, p: float) -> ClosedState:
    """ĥ, ŝ and β of (n, T, P) by the closed forms."""
    td, pd = _d(t), _d(p)
    phases = split(n, t, p)
    enthalpy, entropy = Decimal(0), Decimal(0)
    for phase, amounts in phases.items():
        held = sum(amounts)
        for c, amount in enumerate(amounts):
            if amount == 0:
                continue
            enthalpy += amount * h_component(phase, c, td, pd)
            entropy += amount * s_component(phase, c, td, pd, amount / held)
    total = sum(_d(v) for v in n)
    mass = M_D * total
    beta = sum(phases.get("VAPOR", (Decimal(0),))) / total
    return ClosedState(phases, enthalpy / mass, entropy / mass, beta)
