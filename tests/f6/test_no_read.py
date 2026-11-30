"""SL-11 acceptance 3: E-F6-8 = Q5.A8 (inactive-phase invariance) with its mutation control
(ADR 0065 D6; foundation rulings Q5.A8, Q5.R7).

A probe point with candidates (VAPOR, LIQUID) at an opening with LIQUID inactive: setting the
inactive labels to 1.0 (the seam, `units_v2.points.INACTIVE_LABEL`) leaves every residual and
Jacobian entry bitwise unchanged after signed-zero normalisation, all finite. Mutation control: a
probe row reading LIQUID's `h` raw changes under the seam and, with no declared form, is refused
`inactive_phase_read(<row>, LIQUID)`. Not here: the reported outputs (null, `phase_inactive`),
which are the run's report (SL-17)."""

from __future__ import annotations

import math
import struct
from typing import Any

import numpy as np
import pytest
from probe_units import ProbeHeater, binding, connection, material, wiring

from openflowsheet.compile.casadi_backend import compile_problem
from openflowsheet.compiled import EvaluationContext
from openflowsheet.units_v2 import compile as compiler
from openflowsheet.units_v2 import points
from openflowsheet.units_v2.compile import CompileRefusedError, PointOpening, UnitToCompile
from openflowsheet.units_v2.types import RawRead

SPLIT = PointOpening(("VAPOR", "LIQUID"), frozenset({"VAPOR"}))
STATES = [
    (n, h_in, 3.0e6, h_out, p_out, q)
    for n in (1.0, 7.0, 100.0)
    for h_in, h_out, p_out in ((568081.8366748163, 560000.0, 2.5e6), (600000.0, 590000.0, 1.0e6))
    for q in (0.0, -2.5e3)
]


def _compile(unit: ProbeHeater) -> Any:
    s1, s2 = connection("S1"), connection("S2")
    return compiler.compile_units(
        [UnitToCompile(unit, binding("U1", s1, s2), wiring(s1, s2))],
        [s1, s2],
        material(),
        {"U1#inlet": SPLIT, "U1#outlet": SPLIT},
        configuration_sha256="c" * 64,
        data_lock_sha256="a" * 64,
    )


def _bits(values: Any) -> bytes:
    floats = [0.0 if v == 0.0 else float(v) for v in values]
    return struct.pack(f"<{len(floats)}d", *floats)


def _evaluated(unit: ProbeHeater, label: float, monkeypatch: pytest.MonkeyPatch) -> list[Any]:
    monkeypatch.setattr(points, "INACTIVE_LABEL", label)
    problem = compile_problem(_compile(unit).spec)
    context = EvaluationContext(problem.metadata.model_version, problem.metadata.constants_sha256)
    found = []
    for n, h_in, p_in, h_out, p_out, q in STATES:
        x = np.array([n, h_in, p_in, n, h_out, p_out, q])
        residual, jacobian = problem.residual(x, context), problem.jacobian(x, context)
        assert residual.status == jacobian.status == "ok", residual.message
        found.append((residual, jacobian))
    return found


def test_q5_a8_inactive_labels_leave_rows_and_jacobian_bitwise_unchanged(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    unit = ProbeHeater(slots=("VAPOR", "LIQUID"))
    zero = _evaluated(unit, 0.0, monkeypatch)
    one = _evaluated(unit, 1.0, monkeypatch)
    entries = 0
    for (r0, j0), (r1, j1) in zip(zero, one, strict=True):
        assert all(math.isfinite(v) for v in (*r1.values, *j1.data))
        assert _bits(r0.values) == _bits(r1.values)
        assert (j0.indptr, j0.indices) == (j1.indptr, j1.indices)
        assert _bits(j0.data) == _bits(j1.data)
        entries += len(r1.values) + len(j1.data)
    print(f"Q5.A8: {len(STATES)} states, {entries} entries bitwise unchanged under label 1.0")
    assert entries > 0


def test_q5_a8_mutation_control_a_raw_inactive_read_moves_and_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    unit = ProbeHeater(slots=("VAPOR", "LIQUID"), raw_row="LIQUID")
    with pytest.raises(CompileRefusedError) as raised:
        _compile(unit)
    assert [c.as_document() for c in raised.value.refusals] == [
        {"code": "inactive_phase_read", "params": {"row": "U1.raw_read", "phase": "LIQUID"}}
    ]
    # With the rule switched off, the same row is not invariant: the seam detects the read.
    monkeypatch.setattr(compiler, "opening_refusals", lambda *_: ())
    row = list(_compile(unit).spec.equation_ids).index("U1.raw_read")
    zero = _evaluated(unit, 0.0, monkeypatch)
    one = _evaluated(unit, 1.0, monkeypatch)
    moved = [r0.values[row] != r1.values[row] for (r0, _), (r1, _) in zip(zero, one, strict=True)]
    assert all(moved)


def test_raw_reads_are_recorded_per_row_and_an_active_raw_read_compiles() -> None:
    compiled = _compile(ProbeHeater(slots=("VAPOR", "LIQUID"), raw_row="VAPOR"))
    reads = {row: set(spec.raw_reads) for row, spec in compiled.rows.items()}
    assert reads == {
        "U1.mole": set(),
        "U1.energy": set(),
        "U1.pressure": set(),
        "U1.raw_read": {RawRead("inlet", "VAPOR", "h")},
    }


def test_the_rule_spares_a_row_an_active_form_swaps() -> None:
    reads = frozenset({RawRead("inlet", "LIQUID", "h")})
    inactive = frozenset({("inlet", "LIQUID")})
    assert (
        points.opening_refusals([("U1.raw_read", reads)], inactive, frozenset({"U1.raw_read"}))
        == ()
    )
    refused = points.opening_refusals([("U1.raw_read", reads)], inactive)
    assert [c.code for c in refused] == ["inactive_phase_read"]
