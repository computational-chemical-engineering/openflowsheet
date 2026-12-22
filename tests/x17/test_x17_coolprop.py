"""X17-WO3: S-CP, `transport.coolprop-v1`, and the per-(item, family) routing of ADR 0063
Amendment X17-A2 (registration `docs/derivations/X17-registration.md` §1 decisions 1-2, §6 (a),
§7, §8 A6, R2, R4, R5).

Expectations are `benchmarks/x17/reference.json`'s `coolprop_states` (CoolProp 8.0.0, registered
by `x17_reference.py --check`); the inputs are the l01 and m01 component records as the legacy
importer makes them."""

from __future__ import annotations

import copy
import struct
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from conftest import REPO_ROOT

from openflowsheet.messages.catalogue import CATALOGUE
from openflowsheet.methods.compose import (
    BUILT_SOURCES,
    CompositionRefusedError,
    as_coded,
    compose,
    route_items,
)
from openflowsheet.methods.transport import coolprop, kinetic_gas
from openflowsheet.methods.transport.coolprop import CoolPropTransport
from openflowsheet.methods.transport.kinetic_gas import KineticGas
from openflowsheet.methods.transport.results import Refusal, Served
from openflowsheet.records.importers import legacy
from openflowsheet.registry import Registry, default_registry, discovery
from openflowsheet.registry.descriptor import Registered
from openflowsheet.registry.tokens import Coded

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))

from compose_support import SUBSTREAM, legacy_lock  # noqa: E402

pytest.importorskip("CoolProp")
pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")

#: §6 (a): S-CP against the JSON.
TOL_A6 = 1e-9
SCP = coolprop.SOURCE_ID
SKG = kinetic_gas.SOURCE_ID
#: A split method (VAPOR and LIQUID phase models) for the routing assertions.
SPLIT = "composed.pr-c1-v1"
MX1 = ("N2", "O2", "Ar", "CO2")

Record = dict[str, Any]


@pytest.fixture(scope="module")
def records() -> dict[str, Record]:
    """The v2 component records of l01 (nine) and m01 (NH3)."""
    found: dict[str, Record] = {}
    for profile in ("l01", "m01"):
        chosen = legacy.profile_named(profile)
        imported = legacy.import_file(chosen, (REPO_ROOT / chosen.file).read_bytes())
        for outcome in imported.records:
            if outcome.record["record_type"] == "component":
                found.setdefault(outcome.record["id"], dict(outcome.record))
    return found


@pytest.fixture(scope="module")
def build(records: dict[str, Record]) -> Callable[..., CoolPropTransport]:
    def make(names: tuple[str, ...]) -> CoolPropTransport:
        return CoolPropTransport([(name, records[name]) for name in names])

    return make


def _one(source: Any, phase: str, t: float, p: float, y: list[float]) -> dict[str, Served]:
    served: dict[str, Served] = source.evaluate(phase, np.array([t]), np.array([p]), np.array([y]))
    return served


def _bits(values: Any) -> list[str]:
    return [struct.pack("<d", float(value)).hex() for value in np.ravel(values)]


def _registered(kind: str, identifier: str) -> Registered:
    return default_registry().resolve(kind, identifier)


def _sources(*identifiers: str) -> list[Registered]:
    return [_registered("property_source", identifier) for identifier in identifiers]


# -- the descriptor ----------------------------------------------------------------------------


def test_the_descriptor_is_the_modules() -> None:
    descriptor = _registered("property_source", SCP)
    assert descriptor.document["provides"] == ["vocab:lambda", "vocab:mu"]  # level-0 spelling
    assert descriptor.payload["phases"] == ["VAPOR", "LIQUID", "FLUID"]
    assert descriptor.payload["requires"] == []
    assert descriptor.document["pip_extra"] == "coolprop"
    assert descriptor.document["implementation"]["factory"] == {
        "module": "openflowsheet.methods.transport.coolprop",
        "attribute": "CoolPropTransport",
        "key": None,
    }
    assert descriptor.document["implementation"]["modules"] == [
        "openflowsheet/methods/transport/coolprop.py",
        "openflowsheet/methods/transport/results.py",
    ]
    assert set(BUILT_SOURCES) == {SCP, SKG}


@pytest.mark.parametrize("code", coolprop.REFUSAL_CODES)
def test_s_cp_codes_are_catalogued(code: str) -> None:
    entry = CATALOGUE.entry(code)
    assert entry is not None and entry.complete


# -- X17.A6: CP1-CP7 -----------------------------------------------------------------------------


def test_a6_s_cp_at_cp1_to_cp7(
    x17_reference: dict[str, Any], build: Callable[..., CoolPropTransport]
) -> None:
    worst = 0.0
    for key, state in x17_reference["coolprop_states"].items():
        source = build((state["component"],))
        served = _one(source, state["phase"], state["T_K"], state["P_Pa"], [1.0])
        for item, column in (("mu", "mu_Pa_s"), ("lambda", "lambda_W_mK")):
            assert served[item].refusals == (None,), (key, item)
            error = abs(float(served[item].values[0]) / float(state[column]) - 1.0)
            assert error <= TOL_A6, (key, item, error)
            worst = max(worst, error)
    print(f"A6: worst relative {worst:.1e} over 7 states x 2 items")


def test_a6_the_branch_is_the_phases_cp3_cp4(
    x17_reference: dict[str, Any], build: Callable[..., CoolPropTransport]
) -> None:
    states = x17_reference["coolprop_states"]
    source = build(("NH3",))
    mu = {
        key: float(_one(source, states[key]["phase"], 239.0, 101325.0, [1.0])["mu"].values[0])
        for key in ("CP3", "CP4")
    }
    assert round(mu["CP3"] / mu["CP4"], 2) == float(x17_reference["CP3_over_CP4_mu"]) == 32.09


def test_a6_a_value_does_not_depend_on_the_batch(
    x17_reference: dict[str, Any], build: Callable[..., CoolPropTransport]
) -> None:
    """DECISION X17-WO3-2: a fresh `AbstractState` per state, so a batch (in either order) gives
    each state's value bitwise as alone."""
    states = [s for s in x17_reference["coolprop_states"].values() if s["component"] == "N2"]
    source = build(("N2",))
    for phase in ("VAPOR", "FLUID"):
        t = np.array([s["T_K"] for s in states] + [80.0, 500.0])
        p = np.array([s["P_Pa"] for s in states] + [1e5, 1e5])
        y = np.ones((t.size, 1))
        batch = source.evaluate(phase, t, p, y)
        backward = source.evaluate(phase, t[::-1], p[::-1], y)
        for n in range(t.size):
            alone = _one(source, phase, float(t[n]), float(p[n]), [1.0])
            for item in coolprop.ITEMS:
                assert _bits(batch[item].values[n]) == _bits(alone[item].values[0])
                assert _bits(backward[item].values[t.size - 1 - n]) == _bits(alone[item].values[0])


def test_a6_a_pure_phase_in_a_wider_component_list_is_served_as_alone(
    x17_reference: dict[str, Any], build: Callable[..., CoolPropTransport]
) -> None:
    """DECISION X17-WO3-3: a phase is one-component where one fraction is nonzero."""
    state = x17_reference["coolprop_states"]["CP6"]
    alone = _one(build(("CO2",)), "LIQUID", state["T_K"], state["P_Pa"], [1.0])
    wide = _one(build(MX1), "LIQUID", state["T_K"], state["P_Pa"], [0.0, 0.0, 0.0, 1.0])
    for item in coolprop.ITEMS:
        assert _bits(wide[item].values) == _bits(alone[item].values)


# -- X17.R2 --------------------------------------------------------------------------------------


def test_r2_mx1_at_s_cp_is_a_mixture(
    x17_reference: dict[str, Any], build: Callable[..., CoolPropTransport]
) -> None:
    mixture = x17_reference["mixtures"]["MX1"]
    y = [float(mixture["y"][name]) for name in MX1]
    served = _one(build(MX1), "VAPOR", mixture["T_K"], mixture["P_Pa"], y)
    for item in coolprop.ITEMS:
        assert served[item].refusals == (
            Refusal("transport_mixture_unsupported", {"source": SCP, "family": "VAPOR"}),
        )
        assert np.isnan(served[item].values).all()


def test_r2_mx1_as_liquid_at_s_kg(
    x17_reference: dict[str, Any], records: dict[str, Record], x17_parameter_set: dict[str, Any]
) -> None:
    mixture = x17_reference["mixtures"]["MX1"]
    y = [float(mixture["y"][name]) for name in MX1]
    parameters = kinetic_gas.parameters_from_records(
        [(name, records[name]) for name in MX1], [x17_parameter_set]
    )
    served = _one(KineticGas(parameters), "LIQUID", mixture["T_K"], mixture["P_Pa"], y)
    for item in kinetic_gas.ITEMS:
        assert served[item].refusals == (
            Refusal("transport_phase_unsupported", {"source": SKG, "family": "LIQUID"}),
        )


def test_s_cp_refuses_a_solid_phase(build: Callable[..., CoolPropTransport]) -> None:
    served = _one(build(("H2O",)), "SOLID", 260.0, 101325.0, [1.0])
    for item in coolprop.ITEMS:
        assert served[item].refusals == (
            Refusal("transport_phase_unsupported", {"source": SCP, "family": "SOLID"}),
        )


def test_s_cp_refuses_a_component_with_no_coolprop_fluid(records: dict[str, Record]) -> None:
    record = copy.deepcopy(records["N2"])
    record["identifiers"]["cas"] = "0-00-0"
    served = _one(CoolPropTransport([("X", record)]), "VAPOR", 300.0, 1e5, [1.0])
    for item in coolprop.ITEMS:
        assert served[item].refusals == (
            Refusal("transport_component_unsupported", {"source": SCP, "component": "X"}),
        )
        assert np.isnan(served[item].values).all()


def test_s_cp_refuses_a_phase_coolprop_has_no_state_of(
    build: Callable[..., CoolPropTransport],
) -> None:
    """DECISION X17-WO3-4: water imposed as a vapour at 298.15 K and 1 atm has no gas root."""
    served = _one(build(("H2O",)), "VAPOR", 298.15, 101325.0, [1.0])
    for item in coolprop.ITEMS:
        assert served[item].refusals == (
            Refusal(
                "transport_out_of_domain",
                {
                    "source": SCP,
                    "variable": "state",
                    "value": "(298.15 K, 101325.0 Pa)",
                    "bound": "the VAPOR branch of CoolProp Water",
                },
            ),
        )
        assert np.isnan(served[item].values).all()


def test_a_source_refusal_maps_to_the_catalogued_coded(
    build: Callable[..., CoolPropTransport],
) -> None:
    refusals = [
        _one(build(MX1), "VAPOR", 300.0, 1e5, [0.5, 0.5, 0.0, 0.0])["mu"].refusals[0],
        _one(build(("H2O",)), "VAPOR", 298.15, 101325.0, [1.0])["mu"].refusals[0],
    ]
    for refusal in refusals:
        assert refusal is not None
        coded = as_coded(refusal)
        assert coded == Coded(refusal.code, dict(refusal.params))
        entry = CATALOGUE.entry(coded.code)
        assert entry is not None and set(entry.args) == set(coded.params)


# -- X17.R4: routing per (item, family) ----------------------------------------------------------


def test_r4_both_sources_without_assign_conflict_at_mu_vapor() -> None:
    with pytest.raises(CompositionRefusedError) as raised:
        route_items(_registered("property_method", SPLIT), _sources(SCP, SKG), {})
    assert raised.value.coded == Coded("source_conflict", {"item": "mu@VAPOR", "a": SCP, "b": SKG})


def test_r4_vapor_assigned_to_s_kg_routes_liquid_to_s_cp() -> None:
    method = _registered("property_method", SPLIT)
    assign = {"mu@VAPOR": SKG, "lambda@VAPOR": SKG}
    routed = route_items(method, _sources(SCP, SKG), assign)
    assert {key: routed[key] for key in ("mu@VAPOR", "lambda@VAPOR", "D_ms@VAPOR")} == {
        "mu@VAPOR": SKG,
        "lambda@VAPOR": SKG,
        "D_ms@VAPOR": SKG,
    }
    assert routed["mu@LIQUID"] == SCP
    assert routed["lambda@LIQUID"] == SCP
    assert routed["D_ms@LIQUID"] == Coded(
        "property_not_provided", {"provider": SPLIT, "property": "D_ms@LIQUID"}
    )
    assert routed["h@VAPOR"] == routed["h@LIQUID"] == SPLIT


def test_r4_a_liquid_phase_with_only_s_kg_is_property_not_provided() -> None:
    routed = route_items(_registered("property_method", SPLIT), _sources(SKG), {})
    expected = {
        f"{item}@LIQUID": Coded(
            "property_not_provided", {"provider": SPLIT, "property": f"{item}@LIQUID"}
        )
        for item in kinetic_gas.ITEMS
    }
    assert {key: routed[key] for key in expected} == expected
    assert routed["mu@VAPOR"] == SKG
    entry = CATALOGUE.entry("property_not_provided")
    assert entry is not None and set(entry.args) == {"provider", "property"}


def test_r4_a_bare_key_applies_where_its_source_serves() -> None:
    """DECISION X17-WO3-6: `{mu: S-KG}` routes mu@VAPOR to S-KG; at LIQUID, where S-KG serves
    nothing, mu routes as unassigned (to S-CP)."""
    routed = route_items(
        _registered("property_method", SPLIT), _sources(SCP, SKG), {"mu": SKG, "lambda": SCP}
    )
    assert (routed["mu@VAPOR"], routed["mu@LIQUID"]) == (SKG, SCP)
    assert (routed["lambda@VAPOR"], routed["lambda@LIQUID"]) == (SCP, SCP)


def test_r4_the_specific_key_wins_over_the_bare_one() -> None:
    routed = route_items(
        _registered("property_method", SPLIT),
        _sources(SCP, SKG),
        {"mu": SCP, "mu@VAPOR": SKG, "lambda": SKG},
    )
    assert (routed["mu@VAPOR"], routed["mu@LIQUID"]) == (SKG, SCP)


@pytest.mark.parametrize(
    "assign",
    [
        {"mu@LIQUID": SKG},  # S-KG serves no liquid
        {"mu@FLUID": SCP},  # the split method has no FLUID phase
        {"Psat@VAPOR": SCP},  # no source provides Psat
        {"D_ms": SCP},  # S-CP provides no D_ms at any family
    ],
)
def test_r4_an_assign_entry_no_source_can_serve_is_a_caller_error(assign: dict[str, str]) -> None:
    with pytest.raises(ValueError):
        route_items(_registered("property_method", SPLIT), _sources(SCP, SKG), assign)


def test_r4_a_fluid_method_routes_its_one_family() -> None:
    routed = route_items(_registered("property_method", "cubic.pr-v1"), _sources(SCP), {})
    assert routed["mu@FLUID"] == routed["lambda@FLUID"] == SCP
    assert not [key for key in routed if key.endswith(("@VAPOR", "@LIQUID"))]


def test_r4_the_two_sources_leave_the_composition_unchanged() -> None:
    """The lift: listing the two sources no longer refuses the composition, and the composed
    method describes itself exactly as without them (transport items are output-only)."""
    lock = legacy_lock(SPLIT)
    method = _registered("property_method", SPLIT)
    alone = compose(method, lock, SUBSTREAM)
    listed = compose(
        method, lock, SUBSTREAM, _sources(SCP, SKG), {"mu@VAPOR": SKG, "lambda@VAPOR": SKG}
    )
    assert listed.describe() == alone.describe()
    assert listed.describe_method() == alone.describe_method()


# -- X17.R5 --------------------------------------------------------------------------------------


def _unregistered(identifier: str) -> Registered:
    source: dict[str, Any] = {
        "descriptor_format": "openflowsheet-extension-v1",
        "kind": "property_source",
        "id": identifier,
        "version": "1.0.0",
        "title": "Test-only transport source",
        "status": "declared",
        "requires": [],
        "provides": ["vocab:mu:0"],
        "limitations": [],
        "platforms": ["any"],
        "pip_extra": None,
        "data_rights": None,
        "implementation": {"modules": [], "factory": None},
        "payload": {"phases": ["VAPOR"], "requires": [], "options": {}},
    }
    registry = Registry.build(builtin_tables={**discovery.builtin_tables(), "zz-test": [source]})
    return registry.resolve("property_source", identifier)


@pytest.mark.parametrize(
    ("listed", "assign"),
    [
        ((), {}),
        ((SKG,), {"mu@VAPOR": "test.viscosity-source"}),
        ((SCP,), {"mu": "test.viscosity-source"}),
    ],
)
def test_r5_an_unregistered_source_is_still_construct_unavailable(
    listed: tuple[str, ...], assign: Mapping[str, str]
) -> None:
    sources = [*_sources(*listed), _unregistered("test.viscosity-source")]
    with pytest.raises(CompositionRefusedError) as raised:
        route_items(_registered("property_method", SPLIT), sources, assign)
    assert raised.value.coded == Coded(
        "construct_unavailable",
        {"construct": "property_source:test.viscosity-source", "foundation": "X17"},
    )
