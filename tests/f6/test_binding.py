"""SL-11 acceptance 4 (LINE07 slice I4, D-S5): `units_v2.binding.admit` refuses every construct
the slice does not build as `construct_unavailable(<construct>, <work order>)`, checks D15's role
and runs D5's per-side admission; `validation_context` adds the registry's v2 units to F2's
context. Each refusal code is catalogued."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import pytest
import yaml
from test_admission_sides import _probe_package

from openflowsheet.application.v2_findings import validation_context
from openflowsheet.messages.catalogue import CATALOGUE
from openflowsheet.registry import Registry, discovery
from openflowsheet.revision_v2 import parse
from openflowsheet.units_v2.binding import admit, v2_units

ROOT = Path(__file__).resolve().parents[2]
LEGACY = ROOT / "tests/fixtures/schemas/v2/process_revision/valid/legacy_only.yaml"


@pytest.fixture(scope="module")
def probed() -> Registry:
    return Registry.build(builtin_tables=discovery.builtin_tables(), packages=[_probe_package()])


def _legacy() -> dict[str, Any]:
    document: dict[str, Any] = yaml.safe_load(LEGACY.read_text(encoding="utf-8"))
    return document


def _probe_revision(**change: Any) -> dict[str, Any]:
    """`legacy_only` with `lfeed` an instance of the v2 `probe.heater` (ports inlet, outlet on
    `nTP-v1`), its method `probe.full`."""
    document = _legacy()
    document["property_methods"]["default"] = change.get("method", "probe.full")
    heater = document["instances"][0]
    heater["model"] = {"id": "probe.heater", "version": "1.0.0", "artifact_ref": None}
    heater["semantic_role"] = change.get("role", "heater")
    return document


def _rendered(found: tuple[Any, ...]) -> list[str]:
    return [f"{c.code}({', '.join(c.params.values())})" for c in found]


def test_a_legacy_unit_is_refused_until_the_adapter(probed: Registry) -> None:
    assert _rendered(admit(parse(_legacy()), probed)) == [
        "construct_unavailable(legacy_unit:syn001.feed_source, design-lane)",
        "construct_unavailable(legacy_unit:syn001.product_sink, design-lane)",
        # the fixture's method is not registered (REL070N D11)
        "construct_unavailable(property_method:syn001-ideal, F4)",
        # `t_legacy`'s v1 target form (ruling R4, ADR 0065 Amendment 6)
        "construct_unavailable(specification_target:legacy, design-lane)",
    ]


def test_a_v2_unit_is_admitted_per_side(probed: Registry) -> None:
    found = _rendered(admit(parse(_probe_revision()), probed))
    assert found == [
        "construct_unavailable(legacy_unit:syn001.product_sink, design-lane)",
        "construct_unavailable(specification_target:legacy, design-lane)",
        # F6WO6-S1 ruling 2.5: `legacy_only` is a `T` document, which no v2 unit runs on.
        "unit_coordinate_unsupported(lfeed, T)",
    ]


def test_the_role_and_the_sides_refuse_typed(probed: Registry) -> None:
    assert "semantic_role_mismatch(lfeed)" in _rendered(
        admit(parse(_probe_revision(role="mixer")), probed)
    )
    refused = _rendered(admit(parse(_probe_revision(method="composed.iapws95-v1")), probed))
    assert refused[0] == "capability_missing(probe.heater, composed.iapws95-v1, conn:nTP-v1)"
    unregistered = _rendered(admit(parse(_probe_revision(method="no-such-method")), probed))
    assert "construct_unavailable(property_method:no-such-method, F4)" in unregistered


def test_the_constructs_not_built_are_refused_typed(probed: Registry) -> None:
    document = _probe_revision()
    document["instances"][1]["template"] = {"revision": "a" * 64, "ports": {}, "parameters": {}}
    energy = copy.deepcopy(document["connections"][0])
    energy.update(id="Q1", kind="energy", definition="heat-v1")
    signal = copy.deepcopy(document["connections"][0])
    signal.update(id="Y1", kind="signal", definition="signal-v1")
    document["connections"] += [energy, signal]
    document["reaction_sets"] = [{"id": "rs", "reactions": [], "kinetics": {"kind": "expression"}}]
    found = _rendered(admit(type("R", (), {"document": document})(), probed))
    for expected in (
        "construct_unavailable(expression:rs, F6-WO3)",
        # `admit` reads the flattened revision; a template left in it had no store (F6-WO8)
        f"template_unavailable({'a' * 64})",
        # a unit signal port end (F6-WO7b's `std.pid`); a probe end compiles (F6-WO7s)
        "construct_unavailable(signal_port:Y1, F6-WO7b)",
    ):
        assert expected in found
    assert found == sorted(set(found), key=lambda s: s.encode())


def test_every_code_admit_and_the_compiler_raise_is_catalogued() -> None:
    for code in (
        "construct_unavailable",
        "inactive_phase_read",
        "semantic_role_mismatch",
        "capability_missing",
    ):
        assert CATALOGUE.entry(code) is not None, code


def test_validation_context_adds_the_v2_units(probed: Registry) -> None:
    context = validation_context(parse(_probe_revision()), probed)
    # SL-18a: the built-in `std.json` registers the `std.*` seed units beside the probes (F6-W5b1:
    # `std.valve`; F6-W5b1b: `std.splitter`; F6-W5b2: `std.mixer`, `std.heater`; F6-W5b3:
    # `std.pump`, `std.compressor`).
    assert set(v2_units(probed)) == {
        ("probe.heater", "1.0.0"),
        ("probe.exchanger", "1.0.0"),
        ("std.feed", "1.0.0"),
        ("std.sink", "1.0.0"),
        ("std.turbine", "1.0.0"),
        ("std.valve", "1.0.0"),
        ("std.splitter", "1.0.0"),
        ("std.mixer", "1.0.0"),
        ("std.heater", "1.0.0"),
        ("std.pump", "1.0.0"),
        ("std.compressor", "1.0.0"),
        ("std.flash", "1.0.0"),
        ("std.decanter", "1.0.0"),  # X08-WO2
        ("std.conversion_reactor", "1.0.0"),  # W3-WO2b
        ("std.component_separator", "1.0.0"),  # W3-WO3b
        ("std.pid", "1.0.0"),  # F6-WO7b1
        ("std.gibbs_reactor", "1.0.0"),  # X13-UNITS
        ("std.equilibrium_reactor", "1.0.0"),  # X13-UNITS
        ("std.cstr", "1.0.0"),  # X13-UNITS
        ("std.pfr", "1.0.0"),  # X13-UNITS
        ("std.flash.dynamic", "1.0.0"),  # TX-WO4
        ("std.pid.dynamic", "1.0.0"),  # TX-WO4
    }
    heater = context.models["probe.heater"]
    assert heater.ports["inlet"].definitions == frozenset({"mat-v1"})
    assert heater.ports["duty"].definitions == frozenset({"heat-v1", "work-v1"})
    assert "syn001.feed_source" in context.models  # F2's context is kept
