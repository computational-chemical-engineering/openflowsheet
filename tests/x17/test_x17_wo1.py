"""X17-WO1: vocab-v2, the four kinds, the `x17-transport-v1` parameter set and the premise of the
registration (Q1, Q4, and the inputs assertion A1 binds to), `docs/derivations/X17-registration.md`
§1 decisions 2 and 3, §10, §13 row 1."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
import yaml
from conftest import REPO_ROOT

from openflowsheet.methods import vocabulary
from openflowsheet.records import identify, rights
from openflowsheet.records.importers import legacy
from openflowsheet.registry.tokens import normalise_token, token_problem
from openflowsheet.units import KIND_SI_UNITS, KINDS

#: Registration §1.2 (a): kind, dimension (L, M, T, Theta, N, I, J) and SI unit.
NEW_KINDS = {
    "dynamic_viscosity": ((-1, 1, -1, 0, 0, 0, 0), "Pa s"),
    "thermal_conductivity": ((1, 1, -3, -1, 0, 0, 0), "W/(m K)"),
    "diffusivity": ((2, 0, -1, 0, 0, 0, 0), "m2/s"),
    "electric_dipole_moment": ((1, 0, 1, 0, 0, 1, 0), "C m"),
}
#: Registration §1.2 (b): item, index, kind.
NEW_ITEMS = {
    "mu": ("none", "dynamic_viscosity"),
    "lambda": ("none", "thermal_conductivity"),
    "D_ms": ("component_pair", "diffusivity"),
}
V1_ITEMS = {"h", "s", "g", "v", "Z", "cp", "lnphi", "Psat", "Tsat", "h_ig", "s_ig"}
#: 1 D = 1e-21/c C m exactly (registration §3); c the speed of light, m/s.
DEBYE = 1e-21 / 299792458.0
R = 8.31446261815324
#: Registration §10 Q1: NSRDS-NBS 10 values (Debye) of the polar components.
NSRDS_DIPOLES = {"NH3": 1.47, "H2O": 1.85, "C3H8": 0.084}
COMPONENTS = ("Ar", "C2H6", "C3H8", "CH4", "CO2", "H2", "H2O", "N2", "NH3", "O2")


def _entries(record: dict[str, Any], prop: str) -> dict[str, dict[str, Any]]:
    return {e["indices"][0]: e for e in record["entries"] if e["property"] == prop}


def _record_file(reference: dict[str, Any], component: str) -> dict[str, Any]:
    path = Path(REPO_ROOT, reference["components"][component]["record"])
    document: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8"))
    return next(c for c in document["components"] if c["id"] == component)


# -- kinds and vocab-v2 ---------------------------------------------------------------------------


@pytest.mark.parametrize("kind", NEW_KINDS)
def test_the_new_kinds_are_registered(kind: str) -> None:
    dimension, unit = NEW_KINDS[kind]
    assert KINDS[kind] == dimension
    assert KIND_SI_UNITS[kind] == unit
    table = json.loads((REPO_ROOT / "schemas" / "units.json").read_text(encoding="utf-8"))
    assert (tuple(table["kinds"][kind]["dimension"]), table["kinds"][kind]["si_unit"]) == (
        dimension,
        unit,
    )
    schema = json.loads((REPO_ROOT / "schemas" / "quantity.schema.json").read_text("utf-8"))
    assert kind in json.dumps(schema)


def test_vocab_v2_is_v1_plus_the_three_transport_items() -> None:
    assert vocabulary.VERSION == "vocab-v2"
    assert set(vocabulary.ITEMS) == V1_ITEMS | set(NEW_ITEMS)
    for name, (index, kind) in NEW_ITEMS.items():
        item = vocabulary.ITEMS[name]
        assert item.index == index
        assert set(item.kind_by_basis.values()) == {kind}
        assert set(item.kind_by_basis) == {"mol", "segment_mol", "kg"}
        assert item.phase_specific is True
        assert item.reference_dependent is False
        assert dict(item.derivatives) == {"T": 0, "P": 0, "n": 0}


# -- Q4: the premise ------------------------------------------------------------------------------


@pytest.mark.parametrize("name", sorted(NEW_ITEMS))
def test_q4_the_new_tokens_validate_at_level_zero(name: str) -> None:
    for text in (f"vocab:{name}", f"vocab:{name}:0"):
        assert token_problem(text, providing=True, builtin=True, namespace=None) is None
        assert normalise_token(text) == f"vocab:{name}"


def test_q4_an_unknown_name_still_refuses() -> None:
    problem = token_problem("vocab:eta", providing=True, builtin=True, namespace=None)
    assert problem is not None
    assert problem.code == "capability_unknown"


# -- the record SHA of every m01 and l01 component is unchanged -----------------------------------


@pytest.mark.parametrize("profile", ["l01", "m01"])
def test_the_component_record_shas_are_those_of_the_committed_index(profile: str) -> None:
    chosen = legacy.profile_named(profile)
    imported = legacy.import_file(chosen, (REPO_ROOT / chosen.file).read_bytes())
    (entry,) = [e for e in legacy.committed_index()["files"] if e["path"] == chosen.file]
    committed = {r["id"]: r["sha256"] for r in entry["records"] if r["record_type"] == "component"}
    shas = {
        o.record["id"]: o.record_sha256 for o in imported.records if o.record["id"] in committed
    }
    assert shas == committed
    assert len(committed) > 0


# -- the parameter set ----------------------------------------------------------------------------


def test_the_parameter_set_is_a_valid_record_with_permitted_sources(
    x17_parameter_set: dict[str, Any],
) -> None:
    outcome = identify(x17_parameter_set)
    assert outcome.errors == ()
    assert outcome.record_sha256 is not None
    assert outcome.record["record_type"] == "parameter_set"
    assert outcome.record["id"] == "x17-transport-v1"
    assessed = rights.record_rights(outcome.record, outcome.record_sha256)
    assert rights.embeddable(assessed)


def test_the_parameter_set_has_the_namespaced_ids_and_kinds(
    x17_parameter_set: dict[str, Any],
) -> None:
    kinds = {
        "x17.critical_volume": ("molar_volume", "m3/mol", COMPONENTS),
        "x17.dipole_moment": ("electric_dipole_moment", "C m", COMPONENTS),
        "x17.lucas_quantum_parameter": ("dimensionless", "1", ("H2",)),
    }
    assert {e["property"] for e in x17_parameter_set["entries"]} == set(kinds)
    for prop, (kind, unit, owners) in kinds.items():
        found = _entries(x17_parameter_set, prop)
        assert set(found) == set(owners)
        assert {(e["kind"], e["unit"], e["form"]) for e in found.values()} == {
            (kind, unit, "constant")
        }
    keys = {c["key"] for c in x17_parameter_set["components"]}
    assert keys == set(COMPONENTS)
    assert all(set(c["match"]) == {"inchikey"} for c in x17_parameter_set["components"])


def test_the_inchikeys_are_those_of_the_component_records(
    x17_parameter_set: dict[str, Any], x17_reference: dict[str, Any]
) -> None:
    for item in x17_parameter_set["components"]:
        record = _record_file(x17_reference, item["key"])
        assert item["match"]["inchikey"] == record["identifiers"]["inchikey"]


def test_the_provenance_origins_follow_the_registration(x17_parameter_set: dict[str, Any]) -> None:
    for entry in _entries(x17_parameter_set, "x17.critical_volume").values():
        assert entry["provenance"]["origin"] == ["measured"]
        assert entry["provenance"]["derivation"] == "direct"
    for name, entry in _entries(x17_parameter_set, "x17.dipole_moment").items():
        expected = ["measured"] if name in NSRDS_DIPOLES else ["computed"]
        assert entry["provenance"]["origin"] == expected
    (q,) = _entries(x17_parameter_set, "x17.lucas_quantum_parameter").values()
    assert q["provenance"]["origin"] == ["estimated"]


# -- Q1 and A1's inputs ---------------------------------------------------------------------------


def test_the_record_values_are_the_reference_values_bitwise(
    x17_parameter_set: dict[str, Any], x17_reference: dict[str, Any]
) -> None:
    volumes = _entries(x17_parameter_set, "x17.critical_volume")
    dipoles = _entries(x17_parameter_set, "x17.dipole_moment")
    for name in COMPONENTS:
        reference = x17_reference["components"][name]
        assert volumes[name]["value"] == float(reference["critical_volume_m3_mol"])
        assert dipoles[name]["value"] == float(reference["dipole_moment_C_m"])
    (q,) = _entries(x17_parameter_set, "x17.lucas_quantum_parameter").values()
    assert q["value"] == float(x17_reference["components"]["H2"]["lucas_quantum_parameter"]) == 0.76


def test_q1_the_dipoles_are_the_registered_debye_values(
    x17_parameter_set: dict[str, Any], x17_reference: dict[str, Any]
) -> None:
    dipoles = _entries(x17_parameter_set, "x17.dipole_moment")
    for name in COMPONENTS:
        debye = float(x17_reference["components"][name]["dipole_moment_D"])
        assert debye == NSRDS_DIPOLES.get(name, 0.0)
        assert dipoles[name]["value"] == pytest.approx(debye * DEBYE, rel=1e-15, abs=0.0)


@pytest.mark.parametrize("name", COMPONENTS)
def test_a1_the_inputs_bind_to_the_component_records(
    name: str,
    x17_parameter_set: dict[str, Any],
    x17_reference: dict[str, Any],
    x17_oracle_inputs: dict[str, Any],
) -> None:
    """T_c, P_c, omega, M and the CAS the oracle and the reference ran at are those of the m01 or
    l01 record, and Z_c = P_c V_c / (R T_c) closes with the record's V_c (registration §3)."""
    oracle = x17_oracle_inputs["components"][name]
    parameters = _record_file(x17_reference, name)["parameters"]
    record = _record_file(x17_reference, name)
    t_c = parameters["critical_temperature"]["value"]
    p_c = parameters["critical_pressure"]["value"]
    assert (oracle["Tc_K"], oracle["Pc_Pa"]) == (t_c, p_c)
    assert oracle["omega"] == parameters["acentric_factor"]["value"]
    assert oracle["M_g_mol"] * 1e-3 == pytest.approx(record["molecular_weight"]["value"], rel=1e-12)
    assert oracle["cas"] == record["identifiers"]["cas"]
    assert x17_reference["components"][name]["coolprop_fluid"]
    v_c = _entries(x17_parameter_set, "x17.critical_volume")[name]["value"]
    z_c = float(x17_reference["components"][name]["Zc"])
    assert p_c * v_c / (R * t_c) == pytest.approx(z_c, rel=1e-12)
    assert oracle["Zc"] == pytest.approx(z_c, rel=1e-12)
