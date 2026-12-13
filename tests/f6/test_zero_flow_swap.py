"""F6-W4b1 acceptance C1, C2 (ADR 0065 D7; sheet C5; ADR 0064 D3's closure of `zero_flow_form`)
on the probes of `probe_forms.py`, solved through the v2 route's problem (`V2Problem`) and the
generalised contract."""

from __future__ import annotations

import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from probe_forms import (  # noqa: E402
    ProbeSource,
    compiled_of,
    connection,
    ids,
    mixer_flowsheet,
    pin,
    problem_of,
    run,
    unit,
)


def _bits(value: float) -> bytes:
    return struct.pack("<d", 0.0 if value == 0.0 else value)


def test_c1_a_dormant_inlet_port_runs_with_the_form_present() -> None:
    units, connections, specs = mixer_flowsheet(0.0, 0.0)
    problem = problem_of(units, connections, specs)
    a, s = ids(connections[0]), ids(connections[2])
    result = run(problem, {a["h"]: 2.9e6, s["h"]: 1.0e6, s["P"]: 1.0e5})
    assert result.outcome == "CONVERGED", result.message
    assert ("zero_flow_form", "M1:inlet_dormant", "present") in result.signature
    assert "M1.energy" not in problem.row_ids and "M1.h_label" in problem.row_ids
    x = dict(zip(problem.variable_ids, result.x, strict=True))
    assert _bits(x[s["h"]]) == _bits(x[a["h"]]) == _bits(2.9e6)
    assert _bits(x[s["n"]]) == _bits(0.0)


def test_c1_the_compiled_set_swaps_and_identity_does_not_move() -> None:
    units, connections, specs = mixer_flowsheet(0.0, 0.0)
    a = ids(connections[0])
    b = ids(connections[1])
    dormant = compiled_of(units, connections, specs, {a["n"]: 0.0, b["n"]: -0.0})
    flowing = compiled_of(units, connections, specs, {a["n"]: 1.0, b["n"]: 0.0})
    assert dict(dormant.forms) == {("M1", "inlet_dormant"): "present"}
    assert dict(flowing.forms) == {("M1", "inlet_dormant"): "absent"}
    assert "M1.energy" not in dormant.row_ids and "M1.h_label" in dormant.row_ids
    assert "M1.energy" in flowing.row_ids and "M1.h_label" not in flowing.row_ids
    assert dormant.declarations[0].declaration_sha256 == flowing.declarations[0].declaration_sha256
    assert dormant.model_version == flowing.model_version
    assert dormant.spec.equation_ids == flowing.spec.equation_ids
    assert dict(dormant.structure) == dict(flowing.structure)


def test_c1_a_zero_label_is_plus_zero() -> None:
    s = connection("S")
    source = unit(ProbeSource(), "F1", {"outlet": [s]}, [], ["S"])
    specs = [pin(ids(s)["n"], "molar_flow", 0.0)]
    problem = problem_of([source], [s], specs)
    result = run(problem, {ids(s)["h"]: 1.5e6, ids(s)["P"]: 1.0e5})
    assert result.outcome == "CONVERGED", result.message
    assert ("zero_flow_form", "F1:outlet_dormant", "present") in result.signature
    x = dict(zip(problem.variable_ids, result.x, strict=True))
    assert _bits(x[ids(s)["h"]]) == _bits(0.0)


def test_c2_a_specification_on_the_dormant_point_leaves_not_applicable() -> None:
    """Sheet C5: a specification pinning the label's target is the row that leaves (reported
    `not_applicable`, `zero_flow`; never tested); the unit's energy row stays and fixes q."""
    units, connections, specs = mixer_flowsheet(0.0, 0.0, (("h", "specific_enthalpy", 5.0e5),))
    problem = problem_of(units, connections, specs)
    (label,) = problem.compiled.labels[("M1", "inlet_dormant")]
    assert (label.swapped, label.tested, "{}({})".format(*label.report)) == (
        specs[-1].id + "#spec",
        False,
        "not_applicable(zero_flow)",
    )
    a, s = ids(connections[0]), ids(connections[2])
    result = run(problem, {a["h"]: 2.9e6, s["h"]: 1.0e6})
    assert result.outcome == "CONVERGED", result.message
    assert "M1.energy" in problem.row_ids and specs[-1].id + "#spec" not in problem.row_ids
    x = dict(zip(problem.variable_ids, result.x, strict=True))
    assert _bits(x[s["h"]]) == _bits(2.9e6)
    assert _bits(x["M1~x[q]"]) == _bits(0.0)


def test_c2_a_swap_row_that_cannot_hold_closes_zero_flow_conflict() -> None:
    """ADR 0012 D4 (c): q pinned at 1 kW with both inlets dormant; the swapped energy row reads
    -q at the converged state and the solve closes `SPECIFICATION_CONFLICT`."""
    units, connections, specs = mixer_flowsheet(0.0, 0.0, (("q", "heat_rate", 1.0e3),))
    problem = problem_of(units, connections, specs)
    (label,) = problem.compiled.labels[("M1", "inlet_dormant")]
    assert (label.swapped, label.tested, label.report) == (
        "M1.energy",
        True,
        ("tested", "zero_flow_conflict"),
    )
    result = run(problem, {ids(connections[0])["h"]: 2.9e6})
    assert (result.outcome, result.message) == (
        "SPECIFICATION_CONFLICT",
        "zero_flow_conflict(M1.energy)",
    )
    assert len(result.attempts) == 1


def test_c2_a_closure_difference_opens_the_adjacent_signature_both_ways() -> None:
    """ADR 0064 D3: the coordinate agrees per trial (the screen, F6-W4b2 task 5) and at the
    converged state. Opened `present` (both inlets at +0.0 at the start) with A pinned at 1 mol/s:
    the first trial finds the port flowing, the screen rejects it and the wall restarts `absent`.
    Opened `absent` (A at 1 mol/s at the start) with both pinned at +0.0: the reverse. Before the
    screen the closure made the same restarts (`kernel_disagrees`); with it the trial does
    (DECISION F6-W4b2-7)."""
    for start_n, pinned_n, order in (
        (0.0, 1.0, ("present", "absent")),
        (1.0, 0.0, ("absent", "present")),
    ):
        units, connections, specs = mixer_flowsheet(pinned_n, 0.0)
        problem = problem_of(units, connections, specs)
        a, s = ids(connections[0]), ids(connections[2])
        result = run(problem, {a["n"]: start_n, a["h"]: 2.9e6, s["n"]: start_n, s["h"]: 1.0e6})
        assert result.outcome == "CONVERGED", result.message
        seen = tuple(
            dict((p, v) for c, p, v in attempt.signature if c == "zero_flow_form")[
                "M1:inlet_dormant"
            ]
            for attempt in result.attempts
        )
        assert seen == order
        assert result.attempts[0].cause.startswith("phase_wall(")
        assert "zero_flow_form:M1:inlet_dormant:" in result.attempts[0].cause
        assert result.flags["zero_flow_form"] >= 1
        x = dict(zip(problem.variable_ids, result.x, strict=True))
        assert _bits(x[s["h"]]) == _bits(2.9e6)
