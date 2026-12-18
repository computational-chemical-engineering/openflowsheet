"""PRISMA-WO3 (registration section 14, assertions A19, A24, A25, A26): the sorbent record, the
isotherm parameter set and the three quantity kinds. Records only: composition is WO2's."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any, Final

import pytest

from openflowsheet.records import identify
from openflowsheet.units import KIND_LOWER_BOUNDS_EXCLUSIVE, KIND_SI_UNITS, KINDS

ROOT: Final = Path(__file__).resolve().parents[2]
PROVENANCE: Final = {"origin": ["synthetic"], "derivation": "direct", "source": "s"}
SET_ID: Final = "NE"
MATCH: Final = {
    "S1": {"record": "ab" * 32},
    "CO2": {"inchikey": "CURLTUHFADOLOJ-UHFFFAOYSA-N"},
    "N2": {"inchikey": "IJGRMHOSHXDMSA-UHFFFAOYSA-N"},
}


def _entry(
    name: str, value: float, kind: str, unit: str, indices: list[str] | None, phase: Any = None
) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "property": name,
        "form": "constant",
        "value": value,
        "unit": unit,
        "kind": kind,
        "provenance": PROVENANCE,
    }
    if indices is not None:
        entry["indices"] = indices
    if phase is not None:
        entry["phase"] = phase
    return entry


def _sorbent() -> dict[str, Any]:
    """S1 of registration A24: `solid_cp` and `solid_density` on `s:crystal`."""
    return {
        "record_format": "openflowsheet-record-v2",
        "record_type": "component",
        "type_version": "1.0.0",
        "id": "S1",
        "name": "sorbent S1",
        "sources": {"s": {"version": "1"}},
        "synthetic": True,
        "amount_basis": "mol",
        "charge": 0,
        "elements": None,
        "elemental_verification": "NOT_APPLICABLE",
        "molar_mass": {
            "value": 0.125,
            "unit": "kg/mol",
            "kind": "molar_mass",
            "provenance": PROVENANCE,
        },
        "entries": [
            _entry("solid_cp", 112.5, "molar_heat_capacity", "J/(mol K)", None, "s:crystal"),
            _entry("solid_density", 1500.0, "mass_density", "kg/m3", None, "s:crystal"),
        ],
    }


def _adsorbate(key: str) -> list[dict[str, Any]]:
    return [
        _entry("isotherm_q_sat", 2.0, "specific_amount", "mol/kg", ["S1", key]),
        _entry("isotherm_b_ref", 1e-5, "reciprocal_pressure", "1/Pa", ["S1", key]),
        _entry("isotherm_q", -2.5e4, "molar_enthalpy", "J/mol", ["S1", key]),
    ]


def _set(entries: list[dict[str, Any]] | None = None, **members: Any) -> dict[str, Any]:
    """Set NE over S1, CO2 and N2 (A24), valid unless `entries` or `members` break it."""
    keys = ("S1", "CO2", "N2")
    document: dict[str, Any] = {
        "record_format": "openflowsheet-record-v2",
        "record_type": "parameter_set",
        "type_version": "1.0.0",
        "id": SET_ID,
        "name": "isotherm set NE",
        "sources": {"s": {"version": "1"}},
        "components": [{"key": key, "match": MATCH[key]} for key in keys],
        "entries": [
            _entry("isotherm_t_ref", 298.15, "temperature", "K", ["S1"]),
            *_adsorbate("CO2"),
            *_adsorbate("N2"),
        ]
        if entries is None
        else entries,
        "validity": {"T": [273.15, 473.15]},
        "synthetic": True,
    }
    return {**document, **members}


def _codes(document: dict[str, Any]) -> list[tuple[str, dict[str, str]]]:
    return [(c.code, dict(c.params)) for c in identify(document).errors]


def _replace(name: str, **changes: Any) -> list[dict[str, Any]]:
    """Set NE's entries with every entry of property `name` (CO2's, for an adsorbate's) changed."""
    out: list[dict[str, Any]] = copy.deepcopy(_set()["entries"])
    for entry in out:
        if entry["property"] == name and entry.get("indices", ["", ""])[-1] in ("S1", "CO2"):
            entry.update(changes)
    return out


def _invalid(key: str, name: str) -> list[tuple[str, dict[str, str]]]:
    return [("isotherm_parameter_invalid", {"set": SET_ID, "key": key, "property": name})]


def test_a24_the_sorbent_registers_with_anchor_s_crystal() -> None:
    outcome = identify(_sorbent())
    assert outcome.errors == ()
    assert outcome.record["anchor_phase"] == "s:crystal"
    assert not [f for f in outcome.findings if f.code == "anchor_defaulted"]


def test_a24_set_ne_registers() -> None:
    assert identify(_set()).errors == ()


@pytest.mark.parametrize("phase", ["ig", None])
def test_a24_solid_cp_needs_a_solid_phase(phase: str | None) -> None:
    document = _sorbent()
    document["entries"][0].pop("phase")
    if phase is not None:
        document["entries"][0]["phase"] = phase
    found = identify(document).errors
    assert [c.code for c in found] == ["record_schema_invalid"]
    assert str(found[0].params["pointer"]).endswith("/phase")


@pytest.mark.parametrize("phase", ["s:crystal", "SOLID(model=x)"])
def test_a24_isotherm_entries_carry_phase_null(phase: str) -> None:
    document = _set()
    document["entries"][1]["phase"] = phase
    found = identify(document).errors
    assert [c.code for c in found] == ["record_schema_invalid"]
    assert str(found[0].params["pointer"]).endswith("/phase")


def test_a24_q_sat_kind_and_unit() -> None:
    by_kind = _set(_replace("isotherm_q_sat", kind="dimensionless", unit="1"))
    by_unit = _set(_replace("isotherm_q_sat", unit="mol/g"))
    for document in (by_kind, by_unit):
        found = identify(document).errors
        assert [c.code for c in found] == ["record_unit_invalid"]


# -- A19, A25: the set structure, one case per rule ------------------------------------------------


def _without(name: str, key: str) -> list[dict[str, Any]]:
    return [
        e
        for e in _set()["entries"]
        if not (e["property"] == name and e.get("indices", [""])[-1] == key)
    ]


def test_a25_a_valid_set_passes() -> None:
    assert _codes(_set()) == []


@pytest.mark.parametrize(
    ("entries", "key", "name"),
    [
        (_replace("isotherm_q_sat", value=0.0), "CO2", "isotherm_q_sat"),
        (_replace("isotherm_b_ref", value=-1e-5), "CO2", "isotherm_b_ref"),
        (_replace("isotherm_t_ref", value=0.0), "S1", "isotherm_t_ref"),
    ],
)
def test_a19_a25_iv_values(entries: list[dict[str, Any]], key: str, name: str) -> None:
    assert _codes(_set(entries)) == _invalid(key, name)


def test_a19_a_sorbent_indexed_as_adsorbate() -> None:
    entries = _set()["entries"] + [
        _entry("isotherm_q_sat", 1.0, "specific_amount", "mol/kg", ["S1"])
    ]
    assert _codes(_set(entries)) == _invalid("S1", "isotherm_q_sat")
    entries = _set()["entries"] + [
        _entry("isotherm_b_ref", 1.0, "reciprocal_pressure", "1/Pa", ["S1", "S1"])
    ]
    assert _codes(_set(entries)) == _invalid("S1", "isotherm_b_ref")


def test_a25_i_t_ref() -> None:
    assert _codes(_set(_without("isotherm_t_ref", "S1"))) == _invalid("S1", "isotherm_t_ref")
    second = _set()["entries"] + [_entry("isotherm_t_ref", 300.0, "temperature", "K", ["X1"])]
    extra = [*_set()["components"], {"key": "X1", "match": {"record": "cd" * 32}}]
    assert _codes(_set(second, components=extra)) == _invalid("X1", "isotherm_t_ref")


@pytest.mark.parametrize("name", ["isotherm_q_sat", "isotherm_b_ref", "isotherm_q"])
def test_a25_iii_the_first_missing_entry_is_named(name: str) -> None:
    assert _codes(_set(_without(name, "N2"))) == _invalid("N2", name)
    both = [
        e
        for e in _without("isotherm_q_sat", "N2")
        if e["property"] != "isotherm_b_ref" or e["indices"][1] != "N2"
    ]
    assert _codes(_set(both)) == _invalid("N2", "isotherm_q_sat")


def test_a25_v_an_entry_carries_no_validity() -> None:
    entries = copy.deepcopy(_set()["entries"])
    entries[1]["validity"] = {"T": [280.0, 300.0]}
    assert _codes(_set(entries)) == _invalid("CO2", "isotherm_q_sat")


def test_a25_vi_the_sets_validity_names_t_only() -> None:
    found = _codes(_set(validity={"T": [273.15, 473.15], "P": [1e4, 1e6]}))
    assert found == [("validity_range_invalid", {"entry": "/validity", "variable": "P"})]


# -- A26: the kinds -------------------------------------------------------------------------------

ROWS: Final = {
    "specific_amount": ((0, -1, 0, 0, 1, 0, 0), "mol/kg", None),
    "reciprocal_pressure": ((1, -1, 2, 0, 0, 0, 0), "1/Pa", None),
    "mass_density": ((-3, 1, 0, 0, 0, 0, 0), "kg/m3", 0.0),
}


@pytest.mark.parametrize("kind", sorted(ROWS))
def test_a26_the_kind_rows(kind: str) -> None:
    dimension, unit, bound = ROWS[kind]
    assert (KINDS[kind], KIND_SI_UNITS[kind], KIND_LOWER_BOUNDS_EXCLUSIVE[kind]) == (
        dimension,
        unit,
        bound,
    )
    table = json.loads((ROOT / "schemas" / "units.json").read_text("utf-8"))["kinds"][kind]
    assert (tuple(table["dimension"]), table["si_unit"], table["lower_bound_exclusive"]) == (
        dimension,
        unit,
        bound,
    )
