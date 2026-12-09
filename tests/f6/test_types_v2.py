"""F6-WO1: ADR 0065 D1's types and D3's declaration document.

`UnitDeclaration.as_document()` is a `unit-declaration.schema.json` document and
`declaration_sha256` is its `document_sha256`, moved by a structural change and by nothing a
declaration leaves out (numeric parameter values live in the binding, not the declaration). A unit
evaluation that is not `ok` carries nothing else; the binding's mappings are read-only.
"""

from __future__ import annotations

import dataclasses

import pytest

from openflowsheet.canonical import document_sha256
from openflowsheet.schema_check import schema_errors
from openflowsheet.units_v2.types import (
    BoundConnection,
    UnitBinding,
    UnitDeclaration,
    UnitEvaluationV2,
)

SHA = "a" * 64

DECLARATION = UnitDeclaration(
    instance="T1/U-HEAT",
    model=("std.heater", "1.0.0", SHA, SHA),
    mode="steady",
    ports=(("inlet", ("S1",), SHA), ("outlet", ("S2",), SHA), ("duty", (), None)),
    sides=(("main", SHA),),
    structural_parameters={},
    state_points=(("out", (("h", "specific"), ("P", "molar")), "LIQUID+VAPOR", "main"),),
    control_volumes=(),
    rows=("n_balance", "h_balance", "p_drop"),
    owned_variables=("T1/U-HEAT~Q[duty]",),
    parameters=("T1/U-HEAT~p[dp]",),
    forms=("inlet_dormant",),
    routing=(),
)


def test_d3_the_declaration_document_validates_and_hashes() -> None:
    document = DECLARATION.as_document()
    assert schema_errors("unit-declaration.schema.json", document) == []
    assert DECLARATION.declaration_sha256 == document_sha256(document)
    moved = dataclasses.replace(DECLARATION, rows=("n_balance", "h_balance"))
    assert moved.declaration_sha256 != DECLARATION.declaration_sha256
    assert DECLARATION.declaration_sha256 == dataclasses.replace(DECLARATION).declaration_sha256


def test_d1_an_evaluation_that_is_not_ok_carries_nothing_else() -> None:
    assert UnitEvaluationV2("ok", energy={"duty": 1.0}).energy["duty"] == 1.0
    with pytest.raises(ValueError):
        UnitEvaluationV2("not_converged", energy={"duty": 0.0})
    assert not UnitEvaluationV2("out_of_domain").outlets


def test_d1_the_binding_is_read_only() -> None:
    binding = UnitBinding(
        instance="U1",
        parameters={"dp": 1.0e4},
        ports={"inlet": (BoundConnection("S1", SHA, ()),)},
        method_sets={"main": SHA},
        mode="steady",
    )
    with pytest.raises(TypeError):
        binding.parameters["dp"] = 0.0  # type: ignore[index]
    with pytest.raises(dataclasses.FrozenInstanceError):
        binding.mode = "dynamic"  # type: ignore[misc]
