"""A phase that appears and leaves in the step loop, on `cubic.pr-v1` (design note F7-refresh 3.2):
the vessel of `vessel_runs.VesselRun`, cooled for 2 s, then heated."""

from __future__ import annotations

import functools
from typing import Any

import pytest
from loop_support import bdf
from vessel_runs import VesselRun

from openflowsheet.dynamic.corrector import CorrectorSettings
from openflowsheet.dynamic.stepper import RunResult, StepSettings


@functools.cache
def cooled_then_heated(h: float, order: int = 1, tolerance: float = 1e-13) -> RunResult:
    vessel = VesselRun("C5", 1)
    settings = StepSettings(
        h, integrator=bdf(order), corrector=CorrectorSettings(tolerance=tolerance)
    )
    step = abs(vessel.duty)
    return vessel.run(((2.0,), (vessel.duty - step, vessel.duty + step)), 4.0, settings)[1]


def phase_changes(result: RunResult) -> list[Any]:
    return [r for r in result.groups if any(c[0] == "phase_set" for c in r.changes)]


@pytest.mark.parametrize(
    ("h", "order", "tolerance"), [(0.1, 1, 1e-13), (0.1, 2, 1e-13), (0.1, 3, 1e-13), (0.1, 2, 1e-6)]
)
def test_a_phase_appears_and_leaves(h: float, order: int, tolerance: float) -> None:
    result = cooled_then_heated(h, order, tolerance)
    assert result.end is None and result.rows[-1].t == 4.0
    born, gone = phase_changes(result)
    assert born.changes == (("phase_set", "V1#cv", "FLUID", "FLUID+FLUID.2"),)
    assert gone.changes == (("phase_set", "V1#cv", "FLUID+FLUID.2", "FLUID"),)
    assert [solves for r in (born, gone) for _, solves in r.solves if solves > 12] == []
    assert born.attempts == gone.attempts == 1
    for entry in result.ledger_document()["balances"]:
        assert abs(entry["closure"]) <= 1e-12 * max(entry["throughput"], 1e-300)


def test_the_instants_converge_at_first_order() -> None:
    reference = [r.t for r in phase_changes(cooled_then_heated(0.05, 2))]
    coarse, fine = ([r.t for r in phase_changes(cooled_then_heated(h))] for h in (0.1, 0.05))
    for a, b, exact in zip(coarse, fine, reference, strict=True):
        assert 1.5 <= (a - exact) / (b - exact) <= 3.0
