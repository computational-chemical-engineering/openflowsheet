"""SL-11 acceptance 1 (LINE07 slice; ADR 0065 D1, D6): rows the v2 compiler lowers from a probe
unit are bitwise equal, value and Jacobian, to the same rows written by hand on the v1 path's
`ProblemSpec`, at the same states, on `composed.iapws95-v1` water; plus the compiler's own checks
and the typed refusals of what SL-11 does not build (I4)."""

from __future__ import annotations

import itertools
import struct
from typing import Any

import numpy as np
import pytest
from probe_units import (
    SUBSTREAM,
    ProbeHeater,
    binding,
    connection,
    ids,
    material,
    owned,
    wiring,
)

from openflowsheet.compile.casadi_backend import compile_problem
from openflowsheet.compile.spec import EquationSpec, ProblemSpec
from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.model import OutputRequest, PhasePolicy, StateInputs
from openflowsheet.units_v2.compile import (
    CompileRefusedError,
    PointOpening,
    UnitToCompile,
    compile_units,
)

CONFIGURATION = "c" * 64
DATA_LOCK = "a" * 64
VAPOR = PointOpening(("VAPOR",), frozenset({"VAPOR"}))
#: (n mol/s, inlet h J/kg, inlet P Pa, outlet h, outlet P, q W): superheated steam about FB-04's
#: inlet (623.15 K, 3 MPa; h = 568 081.8 J/kg on `ELEMENTAL-ref-v1`).
STATES = [
    (n, h_in, 3.0e6, h_out, p_out, q)
    for n, h_in, (h_out, p_out), q in itertools.product(
        (1.0, 7.0, 100.0),
        (568081.8366748163, 600000.0),
        ((560000.0, 2.5e6), (590000.0, 1.0e6)),
        (0.0, -2.5e3),
    )
]


def _compiled(unit: ProbeHeater | None = None) -> Any:
    s1, s2 = connection("S1"), connection("S2")
    probe = unit or ProbeHeater()
    return compile_units(
        [UnitToCompile(probe, binding("U1", s1, s2), wiring(s1, s2))],
        [s1, s2],
        material(),
        {"U1#inlet": VAPOR, "U1#outlet": VAPOR},
        configuration_sha256=CONFIGURATION,
        data_lock_sha256=DATA_LOCK,
    )


def _hand_written() -> ProblemSpec:
    s1, s2 = connection("S1"), connection("S2")
    a, b = ids(s1), ids(s2)
    q, dp = owned("U1", "x", "q"), owned("U1", "p", "dp")
    model = material()
    symbols = {}
    for point, side in (("U1#inlet", a), ("U1#outlet", b)):
        found = model.state_point(
            point,
            StateInputs(((side["n"],),), (side["h"], side["P"])),
            (("h", "specific_enthalpy"), ("P", "pressure")),
            SUBSTREAM,
            PhasePolicy(("VAPOR",)),
            OutputRequest(per_phase=("h",)),
        )
        symbols[point] = found.outputs["VAPOR.h"]
    h_in, h_out = symbols["U1#inlet"], symbols["U1#outlet"]
    return ProblemSpec(
        label="hand",
        variable_ids=(a["n"], a["h"], a["P"], b["n"], b["h"], b["P"], q),
        equations=(
            EquationSpec("U1.mole", lambda x, o, p, al: x[b["n"]] - x[a["n"]], "algebraic"),
            EquationSpec(
                "U1.energy",
                lambda x, o, p, al: x[b["n"]] * o[h_out] - x[a["n"]] * o[h_in] - x[q],
                "algebraic",
            ),
            EquationSpec(
                "U1.pressure", lambda x, o, p, al: x[b["P"]] - x[a["P"]] + p[dp], "algebraic"
            ),
        ),
        parameter_ids=(dp,),
        parameters={dp: ProbeHeater.dp},
        blocks=model.blocks(),
        block_inputs=model.block_inputs(),
    )


def _bits(values: Any) -> bytes:
    floats = [0.0 if v == 0.0 else float(v) for v in values]  # signed-zero normalisation
    return struct.pack(f"<{len(floats)}d", *floats)


def _evaluate(spec: ProblemSpec, state: tuple[float, ...]) -> tuple[Any, Any]:
    problem = compile_problem(spec)
    context = EvaluationContext(problem.metadata.model_version, problem.metadata.constants_sha256)
    n, h_in, p_in, h_out, p_out, q = state
    x = np.array([n, h_in, p_in, n, h_out, p_out, q])
    return problem.residual(x, context), problem.jacobian(x, context)


def test_probe_rows_equal_hand_written_rows_bitwise() -> None:
    compiled = _compiled()
    hand = _hand_written()
    assert compiled.spec.variable_ids == hand.variable_ids
    assert compiled.spec.equation_ids == hand.equation_ids
    assert compiled.spec.parameter_ids == hand.parameter_ids
    assert dict(compiled.spec.parameters) == dict(hand.parameters)
    entries = 0
    for state in STATES:
        (r2, j2), (r1, j1) = _evaluate(compiled.spec, state), _evaluate(hand, state)
        assert r2.status == r1.status == "ok", (state, r2.message)
        assert j2.status == j1.status == "ok"
        assert _bits(r2.values) == _bits(r1.values), state
        assert (j2.row_ids, j2.col_ids) == (j1.row_ids, j1.col_ids)
        assert (j2.indptr, j2.indices) == (j1.indptr, j1.indices)
        assert _bits(j2.data) == _bits(j1.data), state
        entries += len(r2.values) + len(j2.data)
    print(f"SL-11 probe rows: {len(STATES)} states, {entries} entries bitwise equal")
    assert entries == len(STATES) * (3 + 11)  # 3 rows; nnz 2 + 7 + 2


def test_the_compile_records_ids_points_and_identity() -> None:
    compiled = _compiled()
    assert [d.instance for d in compiled.declarations] == ["U1"]
    assert set(compiled.points) == {"U1#inlet", "U1#outlet"}
    assert all(row.raw_reads == frozenset() for row in compiled.rows.values())
    assert compiled.model_version.startswith(f"FSR2-{CONFIGURATION[:12]}@")
    assert compiled.spec.label == f"FSR2-{CONFIGURATION[:12]}"
    roles = [source[0] for source in compiled.spec.structure_sources or ()]
    assert roles == ["compiler", "configuration", "data_lock", "definition", "unit"]
    assert [e.origin for e in compiled.spec.equations] == [
        "test.probe_heater#mole",
        "test.probe_heater#energy",
        "test.probe_heater#pressure",
    ]
    # deterministic: a second compile gives the same identity
    assert _compiled().model_version == compiled.model_version


def _refusal(unit: ProbeHeater | None = None, **change: Any) -> tuple[str, ...]:
    with pytest.raises(CompileRefusedError) as raised:
        s1, s2 = connection("S1"), connection("S2")
        given = binding("U1", s1, s2)
        if "mode" in change:
            given = type(given)(
                given.instance, given.parameters, given.ports, given.method_sets, change["mode"]
            )
        compile_units(
            [UnitToCompile(unit or ProbeHeater(), given, wiring(s1, s2))],
            [s1, s2],
            material(),
            {"U1#inlet": change.get("opening", VAPOR), "U1#outlet": VAPOR},
            configuration_sha256=CONFIGURATION,
            data_lock_sha256=DATA_LOCK,
            state=change.get("state"),
        )
    return tuple(f"{c.code}({', '.join(c.params.values())})" for c in raised.value.refusals)


def test_what_sl11_does_not_build_is_refused_typed() -> None:
    assert _refusal(mode="dynamic") == ("mode_unsupported(dynamic)",)  # E-F6-13 (F6-W5b6b)
    two = PointOpening(("VAPOR", "LIQUID"), frozenset({"VAPOR", "LIQUID"}))
    assert _refusal(opening=two) == ("construct_unavailable(state_point_phases:discovery, F5-WO1)",)
    dormant = {"S1@mixed~n[H2O]": -0.0}
    # F6-W4b1 (DECISION F6-W4b1-7): the swap is built; a selected form whose unit names no
    # material outlet has no label target (was `zero_flow_form:present, F6-WO4`).
    assert _refusal(ProbeHeater(form=True), state=dormant) == (
        "construct_unavailable(zero_flow_label:U1:inlet_dormant, F6-WO5)",
    )


def _formed(unit: ProbeHeater, state: dict[str, float], opening: PointOpening = VAPOR) -> Any:
    s1, s2 = connection("S1"), connection("S2")
    return compile_units(
        [UnitToCompile(unit, binding("U1", s1, s2), wiring(s1, s2), ("S1",), ("S2",))],
        [s1, s2],
        material(),
        {"U1#inlet": opening, "U1#outlet": opening},
        configuration_sha256=CONFIGURATION,
        data_lock_sha256=DATA_LOCK,
        state=state,
    )


def test_a_selected_form_swaps_the_opened_rows_and_moves_no_identity() -> None:
    """F6-W4b1 C1: the label row replaces the swapped row in the opening's row set; the spec,
    the declaration, the structure document and `model_version` are those of the declared rows."""
    dormant = _formed(ProbeHeater(form=True), {"S1@mixed~n[H2O]": -0.0})
    flowing = _formed(ProbeHeater(form=True), {"S1@mixed~n[H2O]": 1.0})
    assert dict(dormant.forms) == {("U1", "inlet_dormant"): "present"}
    assert dormant.row_ids == ("U1.mole", "U1.h_label", "U1.pressure")
    assert flowing.row_ids == ("U1.mole", "U1.energy", "U1.pressure") == flowing.spec.equation_ids
    (label,) = dormant.labels[("U1", "inlet_dormant")]
    assert (label.target, label.source, label.swapped) == ("S2~h", "S1~h", "U1.energy")
    assert dormant.spec.equation_ids == flowing.spec.equation_ids
    assert dormant.declarations == flowing.declarations
    assert dormant.model_version == flowing.model_version


def test_a_phase_inactive_trigger_selects_its_form() -> None:
    """F6-W4b1 task 3: a `phase_inactive` trigger is selected exactly when the opening leaves
    its slot inactive."""
    probe = ProbeHeater(
        ("VAPOR", "LIQUID"), form=True, trigger=("phase_inactive", "inlet", "LIQUID")
    )
    for active, value in (({"VAPOR"}, "present"), ({"LIQUID"}, "absent")):
        opening = PointOpening(("VAPOR", "LIQUID"), frozenset(active))
        compiled = _formed(probe, {}, opening)
        assert dict(compiled.forms) == {("U1", "inlet_dormant"): value}


def test_the_zero_flow_coordinate_is_in_the_signature() -> None:
    s1, s2 = connection("S1"), connection("S2")
    compiled = compile_units(
        [UnitToCompile(ProbeHeater(form=True), binding("U1", s1, s2), wiring(s1, s2))],
        [s1, s2],
        material(),
        {"U1#inlet": VAPOR, "U1#outlet": VAPOR},
        configuration_sha256=CONFIGURATION,
        data_lock_sha256=DATA_LOCK,
        state={"S1@mixed~n[H2O]": 5e-324},
    )
    assert dict(compiled.forms) == {("U1", "inlet_dormant"): "absent"}
    assert compiled.signature == (("zero_flow_form", "U1:inlet_dormant", "absent"),)
