"""F7-WO5 group 1: the policy document `F7-dynamic-v1` (note F7-refresh 3.2, 3.5; ADR 0066 D5)."""

from __future__ import annotations

import pytest

from openflowsheet.canonical import canonical_json
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.orchestrator.dynamic_policy import F7_DYNAMIC_V1, EventFloorError
from openflowsheet.run.manifest import policy_sha256

THETA = 100.0


def test_every_entry_of_the_steady_policy_is_in_it_byte_for_byte() -> None:
    steady = F6_COMPILED_V1.as_document()
    solve = F7_DYNAMIC_V1.as_document()["solve_policy"]
    assert steady.keys() == solve.keys()
    for member, value in steady.items():
        if member in ("scales", "residual_tolerances"):
            assert value.keys() < solve[member].keys()
            held = {kind: solve[member][kind] for kind in value}
            assert canonical_json(held) == canonical_json(value)
        elif member != "policy_id":
            assert canonical_json(solve[member]) == canonical_json(value), member


def test_the_steady_policy_did_not_move() -> None:
    expected = "1cbd22c101e8ac035427bf82a626034e4afa257d6c3dc28bf21e6f49abe6bb3b"
    assert policy_sha256(F6_COMPILED_V1) == expected


def test_the_nominals_of_what_is_held() -> None:
    scales = F7_DYNAMIC_V1.solve.scales
    assert F7_DYNAMIC_V1.theta == THETA
    assert scales["amount"] == 3.0 * THETA
    assert scales["energy"] == 1.0e5 * THETA
    assert (scales["volume"], scales["time"]) == (1.0, THETA)
    rates = [*F6_COMPILED_V1.scales, "number_flow"]
    assert {k: scales[f"integral({k})"] for k in rates} == {k: scales[k] * THETA for k in rates}
    tolerances = F7_DYNAMIC_V1.solve.residual_tolerances
    for kind in scales.keys() - F6_COMPILED_V1.scales.keys():
        assert tolerances[kind] == {
            "absolute": 1e-10 * scales[kind],
            "relative": 0.0,
            "scale": scales[kind],
        }


def test_an_event_function_of_a_kind_without_a_floor_is_refused() -> None:
    assert F7_DYNAMIC_V1.event_floors.keys() == F7_DYNAMIC_V1.solve.scales.keys()
    assert F7_DYNAMIC_V1.event_floor("pressure") == 1e-6
    assert F7_DYNAMIC_V1.stability_floor <= 1e-9
    with pytest.raises(EventFloorError) as refused:
        F7_DYNAMIC_V1.event_floor("diffusivity")
    assert refused.value.coded.code == "event_floor_unregistered"
    assert refused.value.coded.params == {"quantity_kind": "diffusivity"}


def test_the_locator_numbers_are_in_the_document() -> None:
    assert F7_DYNAMIC_V1.as_document()["locator"] == {
        "c_loc_differential": 1e-14,
        "c_loc_algebraic": 1e-10,
        "group_factor": 10.0,
        "end_margin": 0.25,
        "trials_before_bisection": 12,
        "max_solves": 60,
        "one_sided_margin": 0.01,
        "leaving_fraction": 1e-10,
        "seed_fraction": 1e-9,
        "slide_firings": 5,
        "slide_steps": 3,
        "slide_factor": 10.0,
    }
