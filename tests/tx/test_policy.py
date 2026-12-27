"""The policy document `TX-dynamic-v1` (`docs/design/TX-design.md` section 4)."""

from __future__ import annotations

import pytest

from openflowsheet.canonical import canonical_json, document_sha256
from openflowsheet.dynamic.formula import BDF_VARIABLE
from openflowsheet.dynamic.stepper import StepSettings
from openflowsheet.orchestrator.dynamic_policy import F7_DYNAMIC_V1, TX_DYNAMIC_V1

#: Of `F7-dynamic-v1` at 246a392d4, before `TX-dynamic-v1` was put beside it: with `slide_factor`
#: (75e721e05), which it did not have at 0a0444f50 (4be0e68b).
F7_SHA256 = "20e93469b932b6abc22698c373daeb39ada2cf53da2ea3ffced55a39fe261faf"


def test_f7_s_document_did_not_move() -> None:
    assert document_sha256(F7_DYNAMIC_V1.as_document()) == F7_SHA256


def test_it_is_f7_s_document_with_three_more_members() -> None:
    f7, tx = F7_DYNAMIC_V1.as_document(), TX_DYNAMIC_V1.as_document()
    assert tx.keys() - f7.keys() == {"integrator", "event_noise", "certificate"}
    assert tx["policy_id"] == tx["solve_policy"]["policy_id"] == "TX-dynamic-v1"
    named = {"policy_id": "F7-dynamic-v1"}
    shared = {name: tx[name] for name in f7} | named
    shared["solve_policy"] = shared["solve_policy"] | named
    assert canonical_json(shared) == canonical_json(f7)


def test_its_numbers() -> None:
    document = TX_DYNAMIC_V1.as_document()
    assert document["integrator"] == {
        "id": "bdf.variable",
        "version": "1",
        "corrector": {
            "limit": 0.1,
            "first": 1e-5,
            "diverging": 0.9,
            "iterations": 4,
            "jacobians": 2,
            "row_test": 1e-11,
        },
        "steps": {
            "first_part": 1e-3,
            "first_error": 0.5,
            "smallest_part": 2.0**-48,
            "smallest": 1e-300,
            "refused_part": 2.0**-30,
            "shortening": 0.25,
            "failures": 3,
            "open_refusals": 10,
            "open_part": 0.05,
            "waiting_order": 3,
        },
        "start": {"part": 1e-3, "factor": 2.0, "least": 2.0, "jump": 10.0, "jump_root": 2.0},
    }
    assert document["event_noise"] == {"least": 1e-11, "per_rtol_squared": 6e-3}
    assert document["certificate"] == {"balance_row": 1e-9}


def test_the_integrator_it_names_is_the_built_one() -> None:
    named = TX_DYNAMIC_V1.integrator
    assert (named.id, named.version) == (BDF_VARIABLE.id, BDF_VARIABLE.version)


@pytest.mark.parametrize(
    ("rtol", "noise"), [(1e-10, 1e-11), (4e-5, 1e-11), (1e-4, 6e-11), (1e-3, 6e-9)]
)
def test_the_noise_of_an_event(rtol: float, noise: float) -> None:
    assert TX_DYNAMIC_V1.event_noise.at(rtol) == pytest.approx(noise)


def test_the_start_steps_of_a_run_have_the_policy_s_numbers() -> None:
    assert StepSettings(1.0).start == TX_DYNAMIC_V1.integrator.start
