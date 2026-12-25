"""X13: the quantity kind of a reaction rate and the kinetics kind `power_law` (E-X13-8, E-X13-9;
ADR 0082 D5, D6; X13-spec 3.1 and section 5)."""

from __future__ import annotations

import json
from fractions import Fraction
from pathlib import Path

import pytest

from openflowsheet.units import KIND_SI_UNITS, KINDS, UnitConversionError, convert_input_value
from openflowsheet.units.display import DISPLAY_KINDS, DISPLAY_ROWS

ROOT = Path(__file__).resolve().parents[2]
RATE = "volumetric_reaction_rate"


def _converted(value: float, unit: str) -> float:
    return convert_input_value("k", value, unit, RATE, RATE, "", None, {})[0]


def test_e_x13_8_the_kind_agrees_in_its_three_tables() -> None:
    schema = json.loads((ROOT / "schemas" / "units.json").read_text("utf-8"))["kinds"][RATE]
    shown = DISPLAY_KINDS[RATE]
    assert schema["si_unit"] == KIND_SI_UNITS[RATE] == shown.si_unit == "mol/(m3 s)"
    assert tuple(schema["dimension"]) == KINDS[RATE] == shown.dimension == (-3, 0, -1, 0, 1, 0, 0)
    assert DISPLAY_ROWS[(RATE, "kmol/(m3 h)")].a == Fraction(5, 18)


def test_e_x13_8_eighteen_kmol_per_m3_h_are_five_mol_per_m3_s() -> None:
    assert _converted(18.0, "kmol/(m3 h)").hex() == (5.0).hex()
    assert _converted(5.0, "mol/(m3 s)").hex() == (5.0).hex()
    with pytest.raises(UnitConversionError):
        _converted(1.0, "mol/(L s)")
