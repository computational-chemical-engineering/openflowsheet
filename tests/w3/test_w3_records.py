"""W3-WO1: the Seider VCM component records of `benchmarks/w3/components.yaml` (registration W3
section 3): VCM.A15 (the file equals `reference.json` `inputs`, float equality, every parameter
flagged `derived`), the v1 record schema, `cubic.pr-v1` composed from the records through a lock
(no k_ij set: k_ij = 0 for every pair), and the elemental composition against the molar mass."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from openflowsheet.methods.native import NativeProvider, compose_method
from openflowsheet.records.importers import legacy
from openflowsheet.records.lock import build_lock, method_entry
from openflowsheet.records.stack import LegacyStore, StoreStack
from openflowsheet.records.store import RecordStore
from openflowsheet.registry import default_registry

ROOT = Path(__file__).resolve().parents[2]
FILE = "benchmarks/w3/components.yaml"
DOCUMENT: dict[str, Any] = yaml.safe_load((ROOT / FILE).read_text(encoding="utf-8"))
INPUTS: dict[str, Any] = json.loads((ROOT / "benchmarks/w3/reference.json").read_text())["inputs"]
IDS = ("C2H4", "Cl2", "EDC", "VC", "HCl")
BY_ID = {record["id"]: record for record in DOCUMENT["components"]}
CP = [f"ideal_gas_cp_b{k}" for k in range(5)]
CUBIC = "cubic.pr-v1"
SUBSTREAM = "mixed"

#: The IUPAC standard atomic weights as intervals, g/mol (Meija et al., Pure Appl. Chem. 88 (2016)
#: 265; W3 panel §7 (b), R5.A18). An equation of state's molar mass uses its own atomic weights, so
#: the formula is verified by the molar mass lying in the summed intervals, not by a tolerance.
WEIGHTS = {"H": (1.00784, 1.00811), "C": (12.0096, 12.0116), "Cl": (35.446, 35.457)}


def test_the_records_are_the_five_components_in_order() -> None:
    assert [record["id"] for record in DOCUMENT["components"]] == list(IDS)
    assert list(INPUTS["components"]) == list(IDS)
    assert DOCUMENT["data_set"] == "W3-vcm-pr-v1"
    assert DOCUMENT["synthetic"] is False
    assert "pr_kij" not in DOCUMENT


@pytest.mark.parametrize("ident", IDS)
def test_a15_the_values_equal_the_reference_inputs_and_are_flagged_derived(ident: str) -> None:
    """VCM.A15: M, T_c, P_c, omega and b_0..b_4 equal `reference.json` `inputs` by float
    equality; the c_p range is the fit range; every parameter's provenance opens `derived`."""
    record, registered = BY_ID[ident], INPUTS["registered"][ident]
    parameters = record["parameters"]
    assert record["molecular_weight"]["value"] == float(registered["M"])
    assert parameters["critical_temperature"]["value"] == float(registered["Tc"])
    assert parameters["critical_pressure"]["value"] == float(registered["Pc"])
    assert parameters["acentric_factor"]["value"] == float(registered["w"])
    assert [parameters[name]["value"] for name in CP] == [
        float(b) for b in INPUTS["cp_b0_b4"][ident]
    ]
    assert parameters["ideal_gas_cp_lower_temperature"]["value"] == 240.0
    assert parameters["ideal_gas_cp_upper_temperature"]["value"] == 800.0
    assert set(parameters) == {
        "critical_temperature",
        "critical_pressure",
        "acentric_factor",
        *CP,
        "ideal_gas_cp_lower_temperature",
        "ideal_gas_cp_upper_temperature",
    }
    for name, parameter in parameters.items():
        assert parameter["provenance"].startswith("derived"), name
    assert "formation" not in " ".join(parameters)


def _validator() -> Draft202012Validator:
    schemas = {}
    for path in (ROOT / "schemas").glob("*.schema.json"):
        schema = json.loads(path.read_text(encoding="utf-8"))
        schemas[schema["$id"]] = Resource.from_contents(schema)
    registry = Registry().with_resources(schemas.items())
    record = json.loads((ROOT / "schemas/component-record.schema.json").read_text())
    return Draft202012Validator(record, registry=registry)


@pytest.mark.parametrize("ident", IDS)
def test_the_records_validate_against_the_record_schema(ident: str) -> None:
    errors = list(_validator().iter_errors(BY_ID[ident]))
    assert errors == [], [error.message for error in errors]


def _lock_of_the_file() -> Any:
    """The file imported as the `x08` profile imports its own (`pr` mapping), under profile `w3`,
    with an empty `pr_kij` set added to the bytes (the importer reads one from a `pr` file; the
    set is not placed in the lock: no k_ij set), the components in a project store, and a lock
    with `cubic.pr-v1` bound on one substream of the five (as `test_x08_lock.x08_lock`)."""
    from openflowsheet.methods.lock_view import DataLock

    document = {**DOCUMENT, "pr_kij": []}
    profile = replace(
        legacy.profile_named("x08"),
        profile="w3",
        file=FILE,
        source="legacy.w3",
        citation="CoolProp 8.0.0 (MIT License, Copyright (c) Ian H. Bell and the CoolProp "
        "contributors); the equation of state of each fluid is named in its record's rights",
        provenance={
            field: {"origin": ["computed"], "derivation": "direct"}
            for field in legacy.profile_named("x08").provenance
        },
        dropped_identifiers={},
    )
    imported = legacy.import_file(profile, yaml.safe_dump(document).encode("utf-8"))
    project = RecordStore.in_memory()
    store = StoreStack(project, LegacyStore(lambda: []))
    components = []
    for outcome in imported.records:
        sha, _ = project.add(outcome.record)
        assert sha == outcome.record_sha256
        if outcome.record["record_type"] == "component":
            components.append((outcome.record["id"], sha))
    descriptor = default_registry().resolve("property_method", CUBIC)
    rows = [method_entry(SUBSTREAM, descriptor)]
    lock = build_lock(components, (), rows, {}, store)
    return descriptor, DataLock.resolved(lock, store.record, {SUBSTREAM: list(IDS)})


def test_cubic_composes_from_the_records_without_a_kij_set() -> None:
    descriptor, lock = _lock_of_the_file()
    provider = compose_method(descriptor, lock, SUBSTREAM, convention="ELEMENTAL-ref-v1")
    assert isinstance(provider, NativeProvider)
    assert provider.describe().domain["T"] == (240.0, 800.0)
    p = provider.face._p
    assert p.kij == tuple((0.0,) * 5 for _ in IDS)
    assert p.components == IDS
    assert list(p.critical_temperature) == [float(INPUTS["registered"][i]["Tc"]) for i in IDS]
    assert list(p.critical_pressure) == [float(INPUTS["registered"][i]["Pc"]) for i in IDS]
    assert list(p.acentric_factor) == [float(INPUTS["registered"][i]["w"]) for i in IDS]
    assert list(p.molar_mass) == [float(INPUTS["registered"][i]["M"]) for i in IDS]
    assert [list(row) for row in p.cp_coefficients] == [
        [float(b) for b in INPUTS["cp_b0_b4"][i]] for i in IDS
    ]
    description = provider.describe_method()
    assert description.shifts == dict.fromkeys(IDS, 0.0)
    assert description.entropy_shifts == dict.fromkeys(IDS, 0.0)


@pytest.mark.parametrize("ident", IDS)
def test_the_elemental_composition_matches_the_molar_mass(ident: str) -> None:
    record = BY_ID[ident]
    elements = record["elemental_composition"]
    assert record["elemental_verification"] == "VERIFIED"
    low = sum(WEIGHTS[e][0] * n for e, n in elements.items()) / 1000
    high = sum(WEIGHTS[e][1] * n for e, n in elements.items()) / 1000
    assert low <= record["molecular_weight"]["value"] <= high
