"""F6 ruling S3-3: `SolvePolicy.energy_check` (ADR 0063 D6) is an optional member.

A policy without it writes the same document as before the member existed (no `energy_check`
key), so every v1 `policy_sha256` is unchanged (F0 proves the registered ones); a policy with it
round-trips through `as_document`/`from_document`, validates against `solve-policy.schema.json`,
and feeds `material.scales.energy_scales`. Non-positive constants are refused."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Final

import pytest
from jsonschema import Draft202012Validator

from openflowsheet.material.scales import energy_scales
from openflowsheet.numerics.solve_record import EnergyCheckPolicy, SolvePolicy

ROOT: Final = Path(__file__).resolve().parents[2]
VALIDATOR: Final = Draft202012Validator(
    json.loads((ROOT / "schemas/solve-policy.schema.json").read_text(encoding="utf-8"))
)
V1_FIXTURE: Final = ROOT / "tests/fixtures/schemas/solve_policy/valid/syn001_k03.json"


def test_a_v1_document_has_no_energy_check_and_round_trips_byte_identically() -> None:
    document = json.loads(V1_FIXTURE.read_text(encoding="utf-8"))
    policy = SolvePolicy.from_document(document)
    assert policy.energy_check is None
    assert "energy_check" not in policy.as_document()
    assert policy.as_document() == document


def test_a_v2_policy_round_trips_validates_and_feeds_the_energy_scales() -> None:
    policy = SolvePolicy(
        policy_id="F6-v2",
        residual_tolerances={},
        scales={"temperature": 100.0, "specific_enthalpy": 2.0e5},
        energy_check=EnergyCheckPolicy(capacity_ref=2.0e3, delta_T_ref=100.0),
    )
    document = policy.as_document()
    assert document["energy_check"] == {"capacity_ref": 2.0e3, "delta_T_ref": 100.0}
    assert SolvePolicy.from_document(document) == policy
    assert SolvePolicy.from_document(document).as_document() == document
    assert not list(VALIDATOR.iter_errors(document))
    scales = energy_scales(document)
    assert (scales.capacity_ref, scales.delta_t_ref) == (2.0e3, 100.0)


@pytest.mark.parametrize("constants", [(0.0, 100.0), (2.0e3, -1.0)])
def test_non_positive_constants_are_refused(constants: tuple[float, float]) -> None:
    with pytest.raises(ValueError, match="positive"):
        EnergyCheckPolicy(*constants)


def test_an_unknown_member_of_energy_check_is_refused() -> None:
    with pytest.raises(ValueError, match="unknown members"):
        EnergyCheckPolicy.from_document({"capacity_ref": 1.0, "delta_T_ref": 1.0, "x": 1})
