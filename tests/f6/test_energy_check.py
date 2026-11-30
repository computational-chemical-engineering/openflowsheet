"""D-S6 (4) (`verify/energy_check.py`) on FB-04's registered numbers
(`benchmarks/f5/fb04/reference.json`): E and τ_E equal the reference's `E_turbine` and
`tau_E_turbine` (E = |W| + ṁ c_ref ΔT_ref per stream, two streams), the turbine balance at the
reference state passes, a shift of every Ḣ (Δf h°, E-F4-5) moves neither E nor τ_E nor the
verdict, and W off by 2 τ_E fails it. Run with `-s` for the numbers."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Any, Final

from openflowsheet.material.scales import energy_scales
from openflowsheet.verify.energy_check import StreamEnergy, UnitEnergy, energy_checks

ROOT: Final = Path(__file__).resolve().parents[2]
REF: Final[dict[str, Any]] = json.loads(
    (ROOT / "benchmarks/f5/fb04/reference.json").read_text(encoding="utf-8")
)
SCALES: Final = energy_scales(
    {
        "scales": {"specific_enthalpy": 2.0e5, "temperature": 100.0},
        "energy_check": {"capacity_ref": 2.0e3, "delta_T_ref": 100.0},
    }
)
MDOT: Final = float(REF["mdot"])


def _turbine(shift: float = 0.0, dw: float = 0.0) -> UnitEnergy:
    h_i = float(Decimal(REF["inlet"]["h_mass_elemental"]) * Decimal(REF["mdot"])) + shift
    h_o = float(Decimal(REF["outlet"]["h_mass_elemental"]) * Decimal(REF["mdot"])) + shift
    return UnitEnergy(
        "turbine",
        (StreamEnergy("S1", MDOT, h_i),),
        (StreamEnergy("S2", MDOT, h_o),),
        works=(float(REF["W"]) + dw,),
    )


def test_fb04_energy_balance_and_its_tolerance() -> None:
    unit, overall = energy_checks(SCALES, [_turbine()])
    tau = float(REF["tau_E_turbine"])
    print(f"\nturbine residual {unit.value!r} W, tau_E {unit.tolerance!r} W (reference {tau!r})")
    assert unit.result == "pass" and overall.result == "pass"
    assert abs(unit.tolerance - tau) <= 1e-15 * tau  # type: ignore[operator]
    assert overall.value == unit.value and overall.tolerance == unit.tolerance


def test_e_f4_5_a_shift_moves_no_tolerance_and_no_verdict() -> None:
    base, _ = energy_checks(SCALES, [_turbine()])
    shifted, _ = energy_checks(SCALES, [_turbine(shift=1.0e6 / 0.018015268 * MDOT)])
    print(f"\nshifted residual {shifted.value!r} W, tau_E {shifted.tolerance!r} W")
    assert shifted.tolerance == base.tolerance
    assert shifted.result == base.result == "pass"


def test_w_off_by_two_tau_fails() -> None:
    tau = float(REF["tau_E_turbine"])
    unit, overall = energy_checks(SCALES, [_turbine(dw=2.0 * tau)])
    assert unit.result == "fail" and overall.result == "fail"


def test_an_inner_stream_cancels_overall() -> None:
    a = UnitEnergy(
        "a", (StreamEnergy("S1", 1.0, 10.0),), (StreamEnergy("S2", 1.0, 7.0),), (), (-3.0,)
    )
    b = UnitEnergy("b", (StreamEnergy("S2", 1.0, 7.0),), (StreamEnergy("S3", 1.0, 9.0),), (2.0,))
    *_, overall = energy_checks(SCALES, [a, b])
    assert overall.value == 0.0
    assert overall.tolerance == 1e-5 + 1e-8 * (2.0 + 3.0 + 2 * 2.0e3 * 100.0)
