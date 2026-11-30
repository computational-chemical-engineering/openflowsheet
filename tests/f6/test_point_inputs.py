"""SL-15a, R3 of `docs/derivations/F6-S1-rulings.md` (ADR 0065 D2 `inputs`, Amendment 6): the v2
compiler resolves each state-point spec entry from its source, a `{port}` slot or a unit-owned
`x[<name>]`, and checks its quantity kind against the spec entry's (gate G3 (g)).

The probe heater of `probe_units` with its points' `inputs` and owned variables varied: omitted
`inputs` and the explicit default compile to the same spec and identity; a `{variable}` source
puts `<instance>~x[<name>]` among the point's block inputs, a `{port}` source another port's slot;
a slot or owned variable of another kind is refused `state_point_spec:<q>/<k>`."""

from __future__ import annotations

from typing import Any

import pytest
from probe_units import PH, ProbeHeater, binding, connection, material, owned, wiring

from openflowsheet.units_v2.compile import (
    CompileRefusedError,
    PointOpening,
    UnitToCompile,
    compile_units,
)
from openflowsheet.units_v2.types import (
    ContributionV2,
    OwnedVariable,
    PointInput,
    StatePointRequest,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
)

VAPOR = PointOpening(("VAPOR",), frozenset({"VAPOR"}))
Inputs = tuple[PointInput, PointInput] | None


class InputsHeater(ProbeHeater):
    """The probe heater with given point `inputs` and spec, and one more owned `x[h_in]` of kind
    `h_in_kind` (no row reads it: the compile, not a solve, is under test)."""

    def __init__(
        self,
        inputs: dict[str, Inputs],
        spec: Any = PH,
        h_in_kind: str | None = None,
    ) -> None:
        super().__init__()
        self.inputs = inputs
        self.spec = spec
        self.h_in_kind = h_in_kind

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        decl = super().declare(binding)
        if self.h_in_kind is None:
            return decl
        extra = (owned(binding.instance, "x", "h_in"),)
        return UnitDeclaration(**{**decl.__dict__, "owned_variables": decl.owned_variables + extra})

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        base = super().contribute(decl, wiring, material, mode)
        points = tuple(
            StatePointRequest(p, "main", ("port", p), self.spec, ("h",), inputs=self.inputs.get(p))
            for p in ("inlet", "outlet")
        )
        variables = base.owned_variables
        if self.h_in_kind is not None:
            vid = owned(decl.instance, "x", "h_in")
            variables = (*variables, OwnedVariable(vid, self.h_in_kind, "point_input"))
        return ContributionV2(
            rows=base.rows,
            owned_variables=variables,
            parameters=base.parameters,
            state_points=points,
        )


def _compile(unit: ProbeHeater) -> Any:
    s1, s2 = connection("S1"), connection("S2")
    return compile_units(
        [UnitToCompile(unit, binding("U1", s1, s2), wiring(s1, s2))],
        [s1, s2],
        material(),
        {"U1#inlet": VAPOR, "U1#outlet": VAPOR},
        configuration_sha256="c" * 64,
        data_lock_sha256="a" * 64,
    )


def _refused(unit: ProbeHeater) -> tuple[str, ...]:
    with pytest.raises(CompileRefusedError) as raised:
        _compile(unit)
    return tuple(f"{c.code}({', '.join(c.params.values())})" for c in raised.value.refusals)


def test_omitted_inputs_and_the_explicit_default_compile_alike() -> None:
    omitted = _compile(ProbeHeater())
    explicit = _compile(InputsHeater({p: (("port", p), ("port", p)) for p in ("inlet", "outlet")}))
    for compiled in (omitted, explicit):
        assert compiled.spec.block_inputs == {
            "statepoints0": ("S1@mixed~n[H2O]", "S1~h", "S1~P", "S2@mixed~n[H2O]", "S2~h", "S2~P")
        }
    assert explicit.spec.variable_ids == omitted.spec.variable_ids
    assert explicit.spec.equation_ids == omitted.spec.equation_ids
    assert explicit.spec.parameter_ids == omitted.spec.parameter_ids
    assert explicit.model_version == omitted.model_version


def test_a_variable_source_and_another_ports_slot_feed_the_point() -> None:
    compiled = _compile(
        InputsHeater(
            {
                "inlet": (("variable", "h_in"), ("port", "inlet")),
                "outlet": (("port", "outlet"), ("port", "inlet")),
            },
            h_in_kind="specific_enthalpy",
        )
    )
    assert compiled.spec.variable_ids[-2:] == ("U1~x[q]", "U1~x[h_in]")
    assert compiled.spec.block_inputs == {
        "statepoints0": ("S1@mixed~n[H2O]", "U1~x[h_in]", "S1~P", "S2@mixed~n[H2O]", "S2~h", "S1~P")
    }


def test_g3_g_a_port_slot_of_another_kind_is_refused() -> None:
    """G3 (g): (h, molar) from an `h_mass` port's `h` slot (`specific_enthalpy`)."""
    molar = (("h", "molar"), ("P", "specific"))
    assert _refused(InputsHeater({"inlet": (("port", "inlet"), ("port", "inlet"))}, molar)) == (
        "construct_unavailable(state_point_spec:h/molar, F6-WO5)",
    )
    # the omitted default takes the same check
    assert _refused(InputsHeater({}, molar)) == (
        "construct_unavailable(state_point_spec:h/molar, F6-WO5)",
    )


def test_an_owned_variable_of_another_kind_is_refused() -> None:
    unit = InputsHeater(
        {"inlet": (("variable", "h_in"), ("port", "inlet"))}, h_in_kind="molar_enthalpy"
    )
    assert _refused(unit) == ("construct_unavailable(state_point_spec:h/specific, F6-WO5)",)


def test_a_variable_source_the_unit_does_not_own_is_a_contract_error() -> None:
    with pytest.raises(ValueError, match=r"U1~x\[h_in\]"):
        _compile(InputsHeater({"inlet": (("variable", "h_in"), ("port", "inlet"))}))
