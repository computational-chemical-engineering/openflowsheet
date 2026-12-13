"""X08-DA: ADR 0065 D5's amendment (card ofs-line07-prc1-liquid-2), admission step 0a.

- std.pump, std.flash and std.decanter (coverage feed `liquid`) on composed.pr-c1-v1 (payload
  `liquid_excludes`) are refused `liquid_components_excluded(<unit>, <method>)`, by `admit` and by
  `admit_sides` alike; the same units on cubic.pr-v1 are admitted.
- A unit without the marker (std.heater, feed `vapour`; std.pump with its feed rewritten to
  `vapour`) is admitted on composed.pr-c1-v1: the coverage feed decides, not the unit id.
- std.compressor and std.turbine keep `capability_missing(..., vocab:s:1)` (F5-WO2b-5).
- The code is catalogued with exactly the params the step emits.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

import pytest

from openflowsheet.messages.catalogue import CATALOGUE
from openflowsheet.registry import default_registry
from openflowsheet.registry.capability import admit
from openflowsheet.registry.descriptor import Registered
from openflowsheet.registry.tokens import Coded
from openflowsheet.units_v2.admission import admit_sides, side_ids

PR_C1: Final = "composed.pr-c1-v1"
LIQUID_UNITS: Final = ("std.pump", "std.flash", "std.decanter")
CODE: Final = "liquid_components_excluded"


def _registered() -> dict[str, Registered]:
    return {descriptor.id: descriptor for descriptor in default_registry().descriptors()}


DESCRIPTORS: Final = _registered()
MAT: Final = DESCRIPTORS["mat-v1"]


@pytest.mark.parametrize("unit", LIQUID_UNITS)
def test_a_liquid_feed_unit_is_refused_on_pr_c1(unit: str) -> None:
    descriptor = DESCRIPTORS[unit]
    assert descriptor.payload["coverage"]["feed"] == "liquid"
    verdict = admit(descriptor, DESCRIPTORS[PR_C1], MAT)
    assert not verdict.admitted
    assert verdict.refusal == Coded(CODE, {"unit": unit, "method": PR_C1})
    bindings = {side: (DESCRIPTORS[PR_C1], MAT) for side in side_ids(descriptor)}
    assert admit_sides(descriptor, bindings) == verdict


@pytest.mark.parametrize("unit", LIQUID_UNITS)
def test_the_same_unit_is_admitted_on_cubic_pr(unit: str) -> None:
    verdict = admit(DESCRIPTORS[unit], DESCRIPTORS["cubic.pr-v1"], MAT)
    assert verdict.admitted, verdict


def test_only_pr_c1_declares_a_liquid_restriction() -> None:
    restricted = {
        descriptor.id: list(descriptor.payload["liquid_excludes"])
        for descriptor in DESCRIPTORS.values()
        if descriptor.kind == "property_method" and "liquid_excludes" in descriptor.payload
    }
    assert restricted == {PR_C1: ["H2", "N2", "Ar", "CH4"]}


def test_a_unit_without_the_marker_is_admitted_on_pr_c1() -> None:
    heater = DESCRIPTORS["std.heater"]
    assert heater.payload["coverage"]["feed"] == "vapour"
    assert admit(heater, DESCRIPTORS[PR_C1], MAT).admitted
    pump = DESCRIPTORS["std.pump"]
    payload = dict(pump.payload)
    payload["coverage"] = {**payload["coverage"], "feed": "vapour"}
    vapour_pump = replace(pump, document={**pump.document, "payload": payload})
    assert admit(vapour_pump, DESCRIPTORS[PR_C1], MAT).admitted


@pytest.mark.parametrize("unit", ["std.compressor", "std.turbine"])
def test_the_machines_keep_their_capability_refusal(unit: str) -> None:
    verdict = admit(DESCRIPTORS[unit], DESCRIPTORS[PR_C1], MAT)
    assert verdict.refusal == Coded(
        "capability_missing", {"unit": unit, "method": PR_C1, "capability": "vocab:s:1"}
    )


def test_the_code_is_catalogued_with_its_params() -> None:
    entry = CATALOGUE.entry(CODE)
    assert entry is not None
    assert set(entry.params) == {"unit", "method"}
