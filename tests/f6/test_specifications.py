"""SL-15a, R4 of `docs/derivations/F6-S1-rulings.md` (ADR 0065 D4, Amendment 6): specification
values and rows, gates G4 and G1.

On a minimal probe revision (SL-15 builds FB-04's units; until then `legacy_only` with its
specifications replaced by `{variable}` specifications on the probe heater's connections): a
`fixed` specification with a `value` gives the parameter `<S>~p`, its value in SI by ADR 0016 D5's
reader, and the row `<S>#spec`: target - `<S>~p`, after every unit row and parameter. Four
specifications make the probe heater square; Newton solves it and the pinned amount equals its
value. The value moves `constants_sha256` and not `model_version`; tolerance and a unit
re-expressed to the same SI double move neither, nor `configuration_sha256` (G1). Every refusal
code of R4 has a test and is catalogued."""

from __future__ import annotations

import copy
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
import pytest
import yaml
from probe_units import ProbeHeater, binding, connection, material, wiring
from test_binding import _probe_revision

from openflowsheet.compile.casadi_backend import compile_problem
from openflowsheet.compile.structure_v2 import configuration_sha256
from openflowsheet.compiled import EvaluationContext
from openflowsheet.messages.catalogue import CATALOGUE
from openflowsheet.registry.tokens import Coded
from openflowsheet.revision_v2 import parse
from openflowsheet.units import convert_input_value
from openflowsheet.units_v2.binding import admit, specification_rows
from openflowsheet.units_v2.compile import (
    CompileRefusedError,
    PointOpening,
    UnitToCompile,
    compile_units,
)
from openflowsheet.units_v2.types import SpecificationRow

ROOT = Path(__file__).resolve().parents[2]
LEGACY = ROOT / "tests/fixtures/schemas/v2/process_revision/valid/legacy_only.yaml"
VAPOR = PointOpening(("VAPOR",), frozenset({"VAPOR"}))
H_IN = 568081.8366748163  # J/kg, superheated steam near FB-04's inlet (as `test_compile`)


def _spec(sid: str, vid: str, kind: str, unit: str, value: float) -> dict[str, Any]:
    return {
        "id": sid,
        "target": {"variable": vid},
        "kind": kind,
        "unit": unit,
        "value": value,
        "tolerance": {"absolute": 1.0e-9},
        "role": "fixed",
        "provenance": "probe",
    }


def _revision() -> dict[str, Any]:
    document: dict[str, Any] = yaml.safe_load(LEGACY.read_text(encoding="utf-8"))
    document["instances"][0]["parameters"] = {
        "dp": {
            "kind": "pressure",
            "unit": "kPa",
            "value": 10.0,
            "dimension": [-1, 1, -2, 0, 0, 0, 0],
            "meaning": "probe pressure drop",
            "role": "fixed",
        }
    }
    document["specifications"] = [
        _spec("n_feed", "S1@mixed~n[H2O]", "molar_flow", "mol/s", 100),
        _spec("h_feed", "S1~h", "specific_enthalpy", "J/kg", H_IN),
        _spec("p_feed", "S1~P", "pressure", "kPa", 3000.0),
        _spec("duty", "U1~x[q]", "heat_rate", "W", -2.5e3),
    ]
    return document


def _compiled(document: dict[str, Any]) -> Any:
    rows, refusals = specification_rows(parse(document))
    assert refusals == ()
    s1, s2 = connection("S1"), connection("S2")
    return compile_units(
        [UnitToCompile(ProbeHeater(), binding("U1", s1, s2), wiring(s1, s2))],
        [s1, s2],
        material(),
        {"U1#inlet": VAPOR, "U1#outlet": VAPOR},
        configuration_sha256=configuration_sha256(document),
        data_lock_sha256="a" * 64,
        specifications=rows,
    )


def _identity(document: dict[str, Any]) -> tuple[str, str, str]:
    compiled = _compiled(document)
    constants = compile_problem(compiled.spec).metadata.constants_sha256
    return configuration_sha256(document), compiled.model_version, constants


def _solve(spec: Any) -> Any:
    problem = compile_problem(spec)
    context = EvaluationContext(problem.metadata.model_version, problem.metadata.constants_sha256)
    x = np.array([90.0, H_IN, 2.9e6, 90.0, H_IN, 2.9e6, 0.0])
    for _ in range(20):
        r = np.asarray(problem.residual(x, context).values, dtype=float)
        if np.max(np.abs(r)) <= 1.0e-9:
            break
        found = problem.jacobian(x, context)
        jac = np.zeros((len(found.row_ids), len(found.col_ids)))
        for col in range(len(found.col_ids)):
            for at in range(found.indptr[col], found.indptr[col + 1]):
                jac[found.indices[at], col] = found.data[at]
        x = x - np.linalg.solve(jac, r)
    return x


def test_g4_a_fixed_variable_specification_is_a_parameter_and_a_row() -> None:
    compiled = _compiled(_revision())
    spec = compiled.spec
    assert spec.equation_ids == (
        "U1.mole",
        "U1.energy",
        "U1.pressure",
        "n_feed#spec",
        "h_feed#spec",
        "p_feed#spec",
        "duty#spec",
    )
    assert spec.parameter_ids == ("U1~p[dp]", "n_feed~p", "h_feed~p", "p_feed~p", "duty~p")
    assert spec.parameters["n_feed~p"] == 100.0
    assert spec.parameters["p_feed~p"] == 3.0e6  # 3000 kPa by unit-conversion-v2
    row = compiled.rows["n_feed#spec"]
    assert (row.quantity_kind, row.dimension, row.raw_reads) == (
        "molar_flow",
        (0, 0, -1, 0, 1, 0, 0),
        frozenset(),
    )
    assert row.equation.origin == "specification#variable"
    assert spec.row_accumulation["n_feed#spec"] == "algebraic"
    x = _solve(spec)
    n_in, n_out = x[0], x[3]
    print(f"G4: solved n = {n_in!r} (outlet {n_out!r}), |n - 100| = {abs(n_in - 100.0):.3e}")
    assert abs(n_in - 100.0) <= 1.0e-12 * 100.0
    assert abs(n_out - 100.0) <= 1.0e-12 * 100.0
    assert x[2] == 3.0e6 and x[5] == 3.0e6 - ProbeHeater.dp


def test_g4_the_value_moves_constants_not_the_model_version() -> None:
    base = _identity(_revision())
    moved = _revision()
    moved["specifications"][0]["value"] = 120
    changed = _identity(moved)
    assert changed[0] == base[0] and changed[1] == base[1]
    assert changed[2] != base[2]
    print(f"G4: model_version {base[1]} unchanged; constants {base[2][:12]} -> {changed[2][:12]}")


def test_g1_configuration_ignores_tolerance_and_re_expressed_units() -> None:
    base = _identity(_revision())
    # (i) the tolerance
    tolerance = _revision()
    tolerance["specifications"][0]["tolerance"] = {
        "absolute": 1.0e-6,
        "relative": 1.0e-8,
        "scale": 50,
    }
    assert _identity(tolerance) == base
    # (ii) the specification's unit and value re-expressed to the same SI double
    pascal = _revision()
    pascal["specifications"][2].update(unit="Pa", value=3.0e6)
    assert [r.value for r in specification_rows(parse(pascal))[0]][2] == 3.0e6
    assert [r.value for r in specification_rows(parse(_revision()))[0]][2] == 3.0e6
    assert _identity(pascal) == base
    # (iii) an instance parameter's unit re-expressed likewise
    si = convert_input_value("lfeed.dp", 10.0, "kPa", "pressure", "pressure", "", None, {})
    assert si[0] == 1.0e4
    parameter = _revision()
    parameter["instances"][0]["parameters"]["dp"].update(unit="Pa", value=1.0e4)
    assert configuration_sha256(parameter) == base[0]
    # (iv) kind and target, (v) role, (vi) id move it
    for change in (
        {"kind": "pressure", "target": {"variable": "S2~P"}},
        {"role": "free"},
        {"id": "n_feed2"},
    ):
        moved = _revision()
        moved["specifications"][0].update(change)
        assert configuration_sha256(moved) != base[0], change


def _refused(*specs: dict[str, Any]) -> list[str]:
    document = _revision()
    document["specifications"] = list(specs)
    found = specification_rows(parse(document))[1]
    return [f"{c.code}({', '.join(c.params.values())})" for c in found]


def test_r4_forms_not_lowered_yet_are_refused_at_admission() -> None:
    base = _spec("s", "S1~P", "pressure", "Pa", 1.0e5)
    assert _refused({**base, "role": "free"}) == ["specification_role_unsupported(s)"]
    # bounds replace the value (the schema) and come with a `decision` role: both are refused
    bounded = {k: v for k, v in base.items() if k != "value"}
    assert _refused({**bounded, "role": "decision", "bounds": {"lower": 0.0}}) == [
        "specification_role_unsupported(s)",
        "construct_unavailable(specification_bounds:s, F7)",
    ]
    # sheet C3 lowers `{derived: T | vapor_fraction}` (F6-W5b2b): a kind other than X's is a
    # mismatch; ŝ, v and a component- or phase-qualified target stay refused
    derived = {"derived": "vapor_fraction", "version": "1.0.0", "stream": "S2"}
    assert _refused({**base, "target": derived}) == ["quantity_kind_mismatch(s)"]
    for other in ({**derived, "derived": "s_mass"}, {**derived, "derived": "v"}):
        assert _refused({**base, "target": other}) == [
            f"construct_unavailable(derived:{other['derived']}, F6-WO5)"
        ]
    for qualified in ({**derived, "component": "H2O"}, {**derived, "phase": "VAPOR"}):
        assert _refused({**base, "target": qualified, "kind": "dimensionless", "unit": "1"}) == [
            "construct_unavailable(derived:vapor_fraction, F6-WO5)"
        ]
    # ADR 0065 D10 (F6-WO7c): an `{energy}` target lowers to the connection's own variable
    assert _refused({**base, "target": {"energy": "E1"}}) == []
    # ADR 0065 D10 (F6-WO7s): a `{signal}` target lowers to the signal's `<c>~s`
    assert _refused({**base, "target": {"signal": "C1"}}) == []
    (row,) = specification_rows(
        parse({**_revision(), "specifications": [{**base, "target": {"signal": "C1"}}]})
    )[0]
    assert row.target == "C1~s"
    legacy = {"object_type": "connection", "object_id": "S2", "path": "P"}
    assert _refused({**base, "target": legacy}) == [
        "construct_unavailable(specification_target:legacy, design-lane)"
    ]
    # a mass unit on an amount needs a molecular weight; a `{variable}` target names no component
    assert _refused(_spec("m", "S1@mixed~n[H2O]", "molar_flow", "kg/s", 1.0)) == [
        "specification_unit_unsupported(m)"
    ]
    assert _refused(_spec("big", "S1~P", "pressure", "kPa", 1.0e306)) == [  # overflows binary64
        "specification_value_unsupported(big)"
    ]
    assert _refused({**bounded, "bounds": {"upper": 1.0e6}}) == [  # fixed, bounds, no value
        "construct_unavailable(specification_bounds:s, F7)"
    ]


def test_c3_derived_t_and_vapour_fraction_are_lowered() -> None:
    """Sheet C3 (F6-W5b2b): `{derived: X, stream: S}` becomes a row on the X input `<S>~x[X]`,
    `derived` (X, S), the value in SI."""
    document = _revision()
    t = {"derived": "T", "version": "1.0.0", "stream": "S2"}
    beta = {**t, "derived": "vapor_fraction"}
    document["specifications"] = [
        {**_spec("t_out", "S2~P", "temperature", "degC", 76.85), "target": t},
        {**_spec("q_out", "S2~P", "dimensionless", "1", 0.25), "target": beta},
    ]
    rows, refused = specification_rows(parse(document))
    assert refused == ()
    temperature, quality = rows
    assert (temperature.target, temperature.kind, temperature.derived) == (
        "t_out~x[T]",
        "temperature",
        ("T", "S2"),
    )
    assert abs(temperature.value - 350.0) <= 1e-9
    assert (quality.target, quality.kind, quality.value, quality.derived) == (
        "q_out~x[vapor_fraction]",
        "dimensionless",
        0.25,
        ("vapor_fraction", "S2"),
    )


def test_r4_admit_carries_the_specification_refusals() -> None:
    document = _probe_revision()
    document["specifications"] = [{**_spec("s", "S2~P", "pressure", "Pa", 1.0e5), "role": "free"}]
    found = admit(parse(document))
    assert Coded("specification_role_unsupported", {"specification": "s"}) in found


def _compile(*rows: SpecificationRow) -> Any:
    s1, s2 = connection("S1"), connection("S2")
    return compile_units(
        [UnitToCompile(ProbeHeater(), binding("U1", s1, s2), wiring(s1, s2))],
        [s1, s2],
        material(),
        {"U1#inlet": VAPOR, "U1#outlet": VAPOR},
        configuration_sha256="c" * 64,
        data_lock_sha256="a" * 64,
        specifications=rows,
    )


def _compile_refusals(*rows: SpecificationRow) -> list[str]:
    with pytest.raises(CompileRefusedError) as raised:
        _compile(*rows)
    return [f"{c.code}({', '.join(c.params.values())})" for c in raised.value.refusals]


def test_r4_the_compiler_checks_each_target() -> None:
    pressure = (-1, 1, -2, 0, 0, 0, 0)
    assert _compile_refusals(SpecificationRow("s", "S9~P", "pressure", 1.0e5, pressure)) == [
        "specification_target_unknown(s)"
    ]
    assert _compile_refusals(SpecificationRow("s", "S1~h", "pressure", 1.0e5, pressure)) == [
        "quantity_kind_mismatch(s)"
    ]
    owned = SpecificationRow("s", "U1~x[q]", "pressure", 1.0e5, pressure)
    assert _compile_refusals(owned) == ["quantity_kind_mismatch(s)"]  # an owned variable's kind
    first = SpecificationRow("a", "S1~P", "pressure", 1.0e5, pressure)
    second = SpecificationRow("b", "S1~P", "pressure", 2.0e5, pressure)
    assert _compile_refusals(first, second) == ["specification_conflict(b, a)"]


def test_c3_the_compiler_refuses_what_c3_does_not_build() -> None:
    """A derived target on an unknown stream, an X input an instance owns (F6-W5b2b). Its
    `vapor_fraction` line moved (F6GAP rulings §2.7 G1.12): the probe material
    `composed.iapws95-v1` is a delegating pure fluid, so its XP point now registers
    (`saturated_beta`) and the β target compiles; the mixture refusal is W3S1.A10's."""
    temperature = (0, 0, 0, 1, 0, 0, 0)
    t = SpecificationRow("t", "t~x[T]", "temperature", 350.0, temperature, ("T", "S9"))
    assert _compile_refusals(t) == ["specification_target_unknown(t)"]
    beta = SpecificationRow("b", "b~x[vapor_fraction]", "dimensionless", 0.25, (0,) * 7)
    assert _compile(replace(beta, derived=("vapor_fraction", "S2"))) is not None
    owned = SpecificationRow("U1", "U1~x[q]", "pressure", 1.0, temperature, ("T", "S2"))
    assert _compile_refusals(owned) == ["construct_unavailable(derived_input:U1~x[q], F6-WO5)"]


def test_r4_refusal_codes_are_catalogued() -> None:
    for code in (
        "specification_target_unknown",
        "quantity_kind_mismatch",
        "specification_conflict",
        "specification_role_unsupported",
        "specification_unit_unsupported",
        "specification_value_unsupported",
        "construct_unavailable",
    ):
        assert CATALOGUE.entry(code) is not None, code


def test_r4_a_specification_and_an_instance_may_share_an_id() -> None:
    """Revision ids are unique per kind only: `U1~p` and `U1#spec` beside `U1~p[dp]`, `U1.*`."""
    s1, s2 = connection("S1"), connection("S2")
    pressure = (-1, 1, -2, 0, 0, 0, 0)
    compiled = compile_units(
        [UnitToCompile(ProbeHeater(), binding("U1", s1, s2), wiring(s1, s2))],
        [s1, s2],
        material(),
        {"U1#inlet": VAPOR, "U1#outlet": VAPOR},
        configuration_sha256="c" * 64,
        data_lock_sha256="a" * 64,
        specifications=(SpecificationRow("U1", "S1~P", "pressure", 3.0e6, pressure),),
    )
    assert compiled.spec.parameter_ids == ("U1~p[dp]", "U1~p")
    assert compiled.spec.equation_ids[-1] == "U1#spec"
    assert copy.copy(compiled.spec.parameters)["U1~p"] == 3.0e6
