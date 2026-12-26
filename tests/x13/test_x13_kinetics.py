"""X13: the quantity kind of a reaction rate and the kinetics kind `power_law` (E-X13-8, E-X13-9;
ADR 0082 D5, D6; X13-spec 3.1 and section 5)."""

from __future__ import annotations

import copy
import json
from collections.abc import Callable
from fractions import Fraction
from pathlib import Path
from typing import Any

import pytest
import unit_support as units

from openflowsheet.registry import default_registry
from openflowsheet.revision_v2 import parse
from openflowsheet.revision_v2.kinetics import body_problem
from openflowsheet.units import KIND_SI_UNITS, KINDS, UnitConversionError, convert_input_value
from openflowsheet.units.display import DISPLAY_KINDS, DISPLAY_ROWS
from openflowsheet.units_v2.binding import admit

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


# -- E-X13-9: the body of `power_law` ---------------------------------------------------------

SHIFT = {"r1": {"CO": -1, "H2O": -1, "CO2": 1, "H2": 1}}
FEED = [({"CO": 1.0, "H2O": 1.0}, 700.0)]
SPECIES = ("CO", "H2O", "CO2", "H2")


def _body(**changed: Any) -> dict[str, Any]:
    return units.power_law({"r1": units.rate(2.0, 700.0, 80000.0, {"CO": 1}, **changed)})


def test_e_x13_9_the_kind_is_registered_and_a_valid_body_has_no_problem() -> None:
    found = default_registry().resolve("kinetics_kind", "power_law", "1.0.0").document
    assert found["payload"] == {"writes": "source_terms", "indices": "any_carried"}
    assert found["provides"] == ["kinetics:power_law"]
    assert body_problem(_body(), ["r1"], SPECIES) is None
    assert body_problem({"kind": "power_law", "version": "2.0.0"}, ["r1"], SPECIES) is None
    assert body_problem(None, ["r1"], SPECIES) is None


def _set(body: dict[str, Any], path: str, value: Any) -> None:
    *parents, last = path.split("/")
    for name in parents:
        body = body[name]
    body[last] = value


@pytest.mark.parametrize(
    ("change", "pointer"),
    [
        (lambda b: _set(b, "rates/r1/order", {}), "/rates/r1"),
        (lambda b: b["rates"]["r1"].pop("reversible"), "/rates/r1"),
        (lambda b: _set(b, "driving", "pressure"), "/driving"),
        (lambda b: _set(b, "rates/r2", copy.deepcopy(b["rates"]["r1"])), "/rates"),
        (lambda b: _set(b, "rates/r1/orders/N2", 1), "/rates/r1/orders/N2"),
        (lambda b: _set(b, "rates/r1/k_ref", b["rates"]["r1"]["T_ref"]), "/rates/r1/k_ref/kind"),
        (lambda b: _set(b, "rates/r1/k_ref/value", -1.0), "/rates/r1/k_ref/value"),
        (lambda b: _set(b, "rates/r1/k_ref/unit", "mol/(L s)"), "/rates/r1/k_ref/unit"),
    ],
)
def test_e_x13_9_a_wrong_body_is_refused_by_its_pointer(
    change: Callable[[dict[str, Any]], None], pointer: str
) -> None:
    body = _body()
    change(body)
    assert body_problem(body, ["r1"], SPECIES) == pointer


def test_e_x13_9_a_misspelled_member_is_refused_by_the_service() -> None:
    body = _body()
    body["rates"]["r1"]["ordres"] = body["rates"]["r1"].pop("orders")
    revision = units.document(
        "std.equilibrium_reactor", SPECIES, FEED, 1e5, reactions=SHIFT, kinetics=body
    )
    pointer = "/reaction_sets/0/kinetics/rates/r1"
    assert ("schema_invalid", {"pointer": pointer}) in units.refusals(revision)


@pytest.mark.parametrize("kind", ["power_law", "probe_unregistered"])
@pytest.mark.parametrize("model", ["std.equilibrium_reactor", "std.conversion_reactor"])
def test_e_x13_9_kinetics_a_unit_does_not_use_are_refused(model: str, kind: str) -> None:
    """Never silently ignored: a unit without rates, or a kind nobody registered."""
    revision = units.document(
        model, SPECIES, FEED, 1e5, reactions=SHIFT, kinetics={**_body(), "kind": kind}
    )
    (refused,) = [c for c in admit(parse(revision)) if c.code == "construct_unavailable"]
    assert refused.params == {"construct": "reaction_set:rs", "foundation": "F6"}
