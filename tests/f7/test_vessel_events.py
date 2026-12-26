"""A phase that appears and leaves in the step loop, on `cubic.pr-v1` (design note F7-refresh 3.2):
the vessel of `vessel_runs.VesselRun`, cooled for 2 s, then heated."""

from __future__ import annotations

import functools
from dataclasses import replace
from typing import Any

import pytest
from loop_support import bdf, over_limit
from vessel_runs import VesselRun

from openflowsheet.dynamic.corrector import CorrectorSettings
from openflowsheet.dynamic.ledger import Ledger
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
    # a phase that appears alone keeps the state at the end of the step: no held solve (R-1265)
    assert (born.attempts, gone.attempts) == (0, 1)
    for entry in result.ledger_document()["balances"]:
        assert abs(entry["closure"]) <= 1e-12 * max(entry["throughput"], 1e-300)


@pytest.mark.parametrize("sign", [1, 0], ids=["as an inlet", "left out"])
def test_an_outlet_booked_wrongly_ends_the_run(sign: int, monkeypatch: pytest.MonkeyPatch) -> None:
    """F7-REVIEW-B, B8: the closure stays 0 with either fault; the sources of an amount do not."""
    made = Ledger.__init__

    def faulty(ledger: Ledger, balances: Any, *others: Any) -> None:
        assert all(balance.closed == (balance.kind == "amount") for balance in balances)
        wrong = [
            replace(
                b, terms=tuple(replace(t, sign=t.sign if t.sign > 0 else sign) for t in b.terms)
            )
            for b in balances
        ]
        made(ledger, wrong, *others)

    monkeypatch.setattr(Ledger, "__init__", faulty)
    result = cooled_then_heated.__wrapped__(0.1, 1)
    assert result.end is not None and result.end.code == "balance_source_unexplained"
    assert result.end.params["column"] in {b.column for b in result.ledger.balances}
    assert result.steps == 0


@pytest.mark.parametrize("order", [1, 2, 3])
def test_the_connections_are_all_that_changes_the_amounts(order: int) -> None:
    """The closure is an identity: `sources` is the rest of the row. Without a reaction nothing is
    left of an amount's, and of the energy's only the duty, at every order."""
    result = cooled_then_heated(0.1, order)
    duty = VesselRun("C5", 1).duty
    *amounts, energy = result.ledger_document()["balances"]
    assert [entry["holdup_kind"] for entry in amounts] == ["amount"] * 5
    assert sum(entry["throughput"] > 0.0 for entry in amounts) >= 2
    assert energy["holdup_kind"] == "internal_energy"
    for entry in amounts:
        assert (entry["net_inflow"] != 0.0) == (entry["throughput"] != 0.0)
        assert abs(entry["sources"]) <= 1e-14 * entry["throughput"]
    step = abs(duty)
    added = 2.0 * (duty - step) + 2.0 * (duty + step)
    assert energy["sources"] == pytest.approx(added, abs=1e-13 * energy["throughput"])
    assert abs(energy["net_inflow"]) >= 1e-3 * energy["throughput"]


def test_the_instants_converge_at_first_order() -> None:
    reference = [r.t for r in phase_changes(cooled_then_heated(0.05, 2))]
    coarse, fine = ([r.t for r in phase_changes(cooled_then_heated(h))] for h in (0.1, 0.05))
    for a, b, exact in zip(coarse, fine, reference, strict=True):
        assert 1.5 <= (a - exact) / (b - exact) <= 3.0


def test_a_vapour_leaves_a_vessel_full_of_liquid() -> None:
    """FINDING F7-WO4-3: the bubble of a C = 3 vessel that fills up. With the amount fraction alone
    it goes at 2.4e-10 of the volume and the re-initialisation goes back to two phases."""
    vessel = VesselRun("C3", 2, flow=True)
    vessel.constant *= 0.5
    case, result = vessel.run(((), (vessel.duty,)), 50.0, StepSettings(2.0))
    assert result.end is None
    (gone,) = phase_changes(result)
    assert gone.changes == (("phase_set", "V1#cv", "FLUID+FLUID.2", "FLUID"),)
    assert gone.attempts == 1
    # 20 over the three steps that bring the point's opening to the boundary, 8 at most in one
    assert gone.solves[0][1] <= 24 and over_limit(result, 2.0) == []
    assert result.rows[-1].x[case.problem.variable_ids.index(case.p)] > 5e6  # liquid is stiff


def test_one_component_is_located_by_bisection_on_the_stability_test() -> None:
    """C = 1 on `cubic.pr-v1` keeps no trial phase (FINDING F7-WO4-1)."""
    vessel = VesselRun("C1", 1)
    result = vessel.run(((), (2.0 * vessel.duty,)), 30.0, StepSettings(2.0))[1]
    assert result.end is None
    (born,) = phase_changes(result)
    assert born.changes == (("phase_set", "V1#cv", "FLUID", "FLUID+FLUID.2"),)
    assert born.solves[0][1] > 12 and over_limit(result, 2.0) == []


def test_a_pressure_below_zero_ends_typed() -> None:
    """FINDING F7-WO5-C: a one-component flash at P < 0 ended in an untyped `ValueError`. Contents
    held at a constant outlet flow with no feed worth the name are drawn down to nothing."""
    vessel = VesselRun("C1", 1, flow=True)
    vessel.constant *= 100.0
    result = vessel.run(((), (vessel.duty,)), 20.0, StepSettings(0.5))[1]
    assert result.end is not None
    assert result.end.code in {"time_step_refused", "holdup_dormancy_unsupported"}
