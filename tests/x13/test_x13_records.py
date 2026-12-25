"""X13-WO1: the records of profile `x13` (`benchmarks/x13/components.yaml`; ADR 0082 D7, X13-spec
6.1 and 6.2) and its vetting (section 13.5). Expected values are `records` and `published` of
`docs/derivations/scripts/x13_reference.json`; the file is read and imported as the product does."""

from __future__ import annotations

import importlib.util
import json
import math
import subprocess
import sys
from functools import cache, lru_cache
from typing import Any, Final

import numpy as np
import pytest
import yaml
from test_x13_kernel import EQ, ONE, starts_of
from x13_support import REFERENCE, SCRIPTS, datum, gibbs_system, largest_error

from openflowsheet.methods.native import NativeProvider, compose_method
from openflowsheet.reaction import equilibrium, standard_potentials
from openflowsheet.records.importers import legacy
from openflowsheet.records.lock import build_lock, method_entry
from openflowsheet.records.stack import LegacyStore, StoreStack
from openflowsheet.records.store import RecordStore
from openflowsheet.registry import default_registry
from openflowsheet.units_v2.reacting import reacting_system
from openflowsheet.units_v2.types import UnitBinding

ROOT = SCRIPTS.parents[2]
SPECIES: Final = ("H2", "N2", "NH3", "CO", "CO2", "H2O", "CH4", "O2", "Ar")
SUBSTREAM: Final = "main"


@lru_cache(maxsize=1)
def imported() -> legacy.ImportedFile:
    profile = legacy.profile_named("x13")
    return legacy.import_file(profile, (ROOT / profile.file).read_bytes())


def entries(record: dict[str, Any]) -> dict[str, Any]:
    return {entry["property"]: entry for entry in record["entries"]}


@cache
def composed(species: tuple[str, ...]) -> tuple[NativeProvider, tuple[tuple[str, Any], ...]]:
    """`cubic.pr-v1` composed from a lock on the imported records of `species`, and those records
    as the lock holds them (as `test_w3_records`)."""
    from openflowsheet.methods.lock_view import DataLock

    project = RecordStore.in_memory()
    store = StoreStack(project, LegacyStore(lambda: []))
    by_id = {outcome.record["id"]: outcome for outcome in imported().records}
    components = []
    for component in species:
        sha, _ = project.add(by_id[component].record)
        components.append((component, sha))
    descriptor = default_registry().resolve("property_method", "cubic.pr-v1")
    lock = build_lock(components, (), [method_entry(SUBSTREAM, descriptor)], {}, store)
    resolved = DataLock.resolved(lock, store.record, {SUBSTREAM: list(species)})
    provider = compose_method(descriptor, resolved, SUBSTREAM, convention="ELEMENTAL-ref-v1")
    assert isinstance(provider, NativeProvider)
    return provider, tuple((c, resolved.record(sha)) for c, sha in components)


def formation_of(provider: NativeProvider) -> tuple[tuple[float, ...], tuple[float, ...]]:
    """The composition's enthalpy and entropy constants, in component order."""
    description = provider.describe_method()
    species = provider.face.components
    return (
        tuple(description.shifts[c] for c in species),
        tuple(description.entropy_shifts[c] for c in species),
    )


def test_the_file_is_the_nine_records_of_the_reference() -> None:
    records = {outcome.record["id"]: outcome.record for outcome in imported().records}
    assert tuple(records) == SPECIES == tuple(REFERENCE["records"])
    for component, record in records.items():
        want = REFERENCE["records"][component]
        held = entries(record)
        assert record["elements"] == want["elements"]
        assert record["molar_mass"]["value"] == want["molar_mass"]
        for name in ("critical_temperature", "critical_pressure", "acentric_factor"):
            assert held[name]["value"] == want[name], (component, name)
        cp = held["ideal_gas_cp"]
        assert [cp["coefficients"][f"b{k}"] for k in range(5)] == want["cp_b0_b4"]
        assert cp["validity"] == {"T": [200.0, 1000.0]}
        (formation,) = record["formation"]
        assert formation["phase"] == "ig"
        assert formation["h"]["value"] == want["formation_ig_h"]
        assert formation["s"]["value"] == want["formation_ig_s"]
        assert (formation["s"]["unit"], formation["s"]["kind"]) == ("J/(mol K)", "molar_entropy")


@pytest.mark.parametrize("temperature", [298.15, 700.0, 1000.0])
def test_h_s_and_cp_of_the_composition_are_the_tests(temperature: float) -> None:
    provider, _ = composed(SPECIES)
    want = datum(SPECIES)
    at = np.array([temperature])
    shift_h, shift_s = formation_of(provider)
    h, cp, s = provider.face.ideal_gas(at)
    h_want, cp_want, s_want = want.face.ideal_gas(at)
    np.testing.assert_allclose(shift_h + h[0], np.add(want.enthalpy, h_want[0]), 1e-12)
    np.testing.assert_allclose(shift_s + s[0], np.add(want.entropy, s_want[0]), 1e-12)
    np.testing.assert_allclose(cp[0], cp_want[0], 1e-12)


def test_eq2_from_the_records_through_the_public_path() -> None:
    case = EQ["EQ2"]
    species = tuple(case["species"])
    provider, records = composed(species)
    system = reacting_system("elements", UnitBinding("R1", {}, {}, {}, "steady"), records)
    assert not isinstance(system, tuple), system
    assert system == gibbs_system(species)
    g0 = standard_potentials(provider.face, case["T"], *formation_of(provider))
    assert case["face"] == "ideal"
    for starts in starts_of(case, ONE):
        state = equilibrium(system, [case["feed"]], case["T"], case["P"], g0, None, starts=starts)
        assert largest_error(state.amounts, case["n"]) <= 1e-10


@pytest.mark.parametrize("temperature", ["700", "1000"])
@pytest.mark.parametrize("name", ["water_gas_shift", "methane_reforming", "ammonia"])
def test_a15_log10_k_within_0_03_of_janaf(name: str, temperature: str) -> None:
    nu = {
        "water_gas_shift": {"CO": -1, "H2O": -1, "CO2": 1, "H2": 1},
        "methane_reforming": {"CH4": -1, "H2O": -1, "CO": 1, "H2": 3},
        "ammonia": {"N2": -1, "H2": -3, "NH3": 2},
    }[name]
    species = tuple(nu)
    provider, _ = composed(species)
    g = standard_potentials(provider.face, float(temperature), *formation_of(provider))
    ours = -math.fsum(v * g_i for v, g_i in zip(nu.values(), g, strict=True)) / math.log(10.0)
    published = float(REFERENCE["published"]["log10_K"][name][temperature]["janaf"])
    assert abs(ours - published) <= 0.03


def test_standard_entropy_is_refused_outside_x13() -> None:
    profile = legacy.profile_named("m01")
    text = (ROOT / profile.file).read_text(encoding="utf-8")
    head = "      standard_formation_enthalpy:\n"
    added = (
        "      standard_entropy:\n        value: 130.6803\n        unit: J/(mol K)\n"
        "        kind: molar_entropy\n        provenance: a copy for this test\n"
    )
    assert legacy.import_file(profile, text.encode()).records
    edited = text.replace(head, added + head, 1)
    with pytest.raises(legacy.LegacyImportError, match="standard_entropy"):
        legacy.import_file(profile, edited.encode())


def vetting_script() -> Any:
    spec = importlib.util.spec_from_file_location(
        "x13_records_vetting", SCRIPTS / "x13_records_vetting.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_a39_the_vetting_reproduces() -> None:
    """X13.A39: T08.A32's vetting of the record file, from the committed bytes; without Cantera's
    file its literals are not read again, which is exit 2, never 0."""
    pytest.importorskip("CoolProp")
    script = vetting_script()
    run = subprocess.run(
        [sys.executable, str(SCRIPTS / "x13_records_vetting.py"), "--check"],
        capture_output=True,
        text=True,
        check=False,
    )
    path = script.nasa_path(None)
    read = path is not None and not isinstance(script.nasa_literals(path), str)
    assert run.returncode == (0 if read else 2), run.stdout + run.stderr
    assert run.stdout.startswith("14 controls hold" if read else "PARTIAL: records-vetting.json m")


def test_a40_the_equalities_and_their_controls() -> None:
    """X13.A40: every equality holds on every record; each control turns its own equality only; and
    the literals read from Cantera's file are those typed in the reference generator."""
    pytest.importorskip("CoolProp")
    script = vetting_script()
    records = yaml.safe_load((ROOT / script.RECORDS).read_text(encoding="utf-8"))["components"]
    vetting = json.loads(script.OUT.read_text(encoding="utf-8"))
    nasa, held = vetting["nasa7_retrieval"]["species"], script.sources()
    assert [record["id"] for record in records] == list(SPECIES) == list(nasa)
    for record in records:
        flags = script.vet_one(record, nasa[record["id"]], held[record["id"]])
        assert tuple(flags) == script.FLAGS and all(flags.values()), record["id"]
    assert len(script.FLAGS) == 14
    assert script.control_problems(records, nasa, held) == []
    for component, want in REFERENCE["records"].items():
        assert nasa[component]["low_range_a1_a7"] == want["nasa7_low_a1_a7"]
        assert nasa[component]["composition"] == want["elements"]


@pytest.mark.parametrize("name", ["m01", "l01", "s10"])
def test_a41_b_k_are_bitwise_those_of_the_other_record_files(name: str) -> None:
    """X13.A41: one source, one binary64 number. The products of the rounded literal and 1000^k,
    as the reference had them, differ in the last place for six of the nine substances."""
    path = {"s10": "benchmarks/s10/records.yaml"}.get(name, f"benchmarks/{name}/components.yaml")
    others = yaml.safe_load((ROOT / path).read_text(encoding="utf-8"))["components"]
    shared = [r for r in others if r["id"] in REFERENCE["records"]]
    assert len(shared) == {"m01": 5, "l01": 7, "s10": 1}[name]
    for record in shared:
        held = [record["parameters"][f"ideal_gas_cp_b{k}"]["value"] for k in range(5)]
        assert held == REFERENCE["records"][record["id"]]["cp_b0_b4"], record["id"]
    products = {
        c: [float(a) * 1000.0**k for k, a in enumerate(r["nasa7_low_a1_a7"][:5])]
        for c, r in REFERENCE["records"].items()
    }
    off = {c for c, r in REFERENCE["records"].items() if products[c] != r["cp_b0_b4"]}
    assert off == {"H2", "N2", "CO", "CO2", "H2O", "CH4"}
