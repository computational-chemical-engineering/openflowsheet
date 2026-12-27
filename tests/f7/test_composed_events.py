"""Phase changes in the step loop on methods without a common fluid model: water on
`composed.iapws95-v1`, which answers stable states only, and NH3 on `composed.pr-c1-v1`, whose
liquid holds no other component (design note F7-refresh 3.2; FINDINGs F7-WO4-2 and
LINE08-TRACE-FLASH)."""

from __future__ import annotations

import functools
from typing import Any

import numpy as np
import pytest
from loop_support import over_limit
from method_runs import MethodRun, state_at
from probe_units import SUBSTREAM
from tank_support import composed

from openflowsheet.dynamic import stepper
from openflowsheet.dynamic.corrector import Corrector, StepRefusedError
from openflowsheet.dynamic.formula import HistoryRow
from openflowsheet.dynamic.stepper import RunResult, StepSettings
from openflowsheet.material.model import OutputRequest, PhasePolicy, StateInputs
from openflowsheet.units_v2.compile import material_spec

WATER, AMMONIA = "composed.iapws95-v1", "composed.pr-c1-v1"


def _saturated(p: float) -> dict[str, float]:
    """h (J/kg) of both phases of water at `p`, from a fresh flash between them."""
    medium = composed(WATER)
    model = medium.model()
    model.state_point(
        "s",
        StateInputs((("n",),), ("h", "P")),
        material_spec((("h", "specific"), ("P", "specific"))),
        SUBSTREAM, PhasePolicy("method", "equilibrium"), OutputRequest(per_phase=("h",)),
    )  # fmt: skip
    model.open("s", (1.0, -8.5e5, p))
    at = model.evaluate("s", (1.0, -8.5e5, p))
    signature = model.signature("s")
    (mass,) = medium.masses
    return {name: h / mass for name, h in zip(signature, at.phase_enthalpies, strict=True)}


@functools.cache
def _water(start: tuple[float, float], duty: Any, t_end: float) -> tuple[Any, RunResult]:
    return MethodRun(composed(WATER), [1.0], *start).run(duty, t_end, StepSettings(1.0))


@pytest.mark.parametrize(
    ("start", "duty", "t_end", "alone"),
    [
        ((430.0, 5e5), ((10.0,), (-3e5, 4e5)), 20.0, "VAPOR"),
        ((420.0, 5e5), ((5.0,), (-4e6, 8e6)), 15.0, "LIQUID"),
    ],
    ids=["steam condenses and dries", "liquid boils and collapses"],
)
def test_a_phase_change_where_the_other_set_refuses(
    start: Any, duty: Any, t_end: float, alone: str
) -> None:
    """Both events are at saturation: the contents have the enthalpy of the one phase that is left,
    on IAPWS-95 at the event's pressure. A phase appears early by up to 5.1e-6 of the latent
    heat: near the boundary an iterate of the step passes it, the method refuses that iterate, and
    the bisection takes the trial for one that has no solution (FINDING F7-WO6d-A)."""
    case, result = _water(start, duty, t_end)
    assert result.end is None and result.rows[-1].t == t_end
    assert over_limit(result, 1.0) == []
    born, gone = [r for r in result.groups if r.changes]
    assert born.changes == (("phase_set", "V1#cv", alone, "VAPOR+LIQUID"),)
    assert gone.changes == (("phase_set", "V1#cv", "VAPOR+LIQUID", alone),)
    at = {v: k for k, v in enumerate(case.problem.variable_ids)}
    for event, part in ((born, 1e-5), (gone, 1e-7)):
        row = next(r for r in result.rows if r.t == event.t)
        h, p = row.x[at[case.h]], row.x[at[case.p]]
        found = _saturated(p)
        latent = found["VAPOR"] - found["LIQUID"]
        assert abs(h - found[alone]) <= part * latent
    for entry in result.ledger_document()["balances"]:
        assert abs(entry["closure"]) <= 1e-12 * entry["throughput"]
    amount, energy = result.ledger_document()["balances"]
    assert abs(amount["sources"]) <= 1e-13 * amount["throughput"]
    (t,), (first, second) = duty
    added = first * t + second * (t_end - t)
    assert energy["sources"] == pytest.approx(added, abs=1e-11 * energy["throughput"])


def test_a_set_that_no_step_holds_after_its_event_ends_typed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Between the event and the next step the held set refuses the state itself, so nothing may
    evaluate it there."""
    solve = Corrector.solve

    def refusing(self: Corrector, *given: Any) -> Any:
        if len(self.problem.model.signature("V1#cv") or ()) > 1:
            raise StepRefusedError("domain", "held nowhere")
        return solve(self, *given)

    monkeypatch.setattr(Corrector, "solve", refusing)
    vessel = MethodRun(composed(WATER), [1.0], 430.0, 5e5)
    _, result = vessel.run(((10.0,), (-3e5, 4e5)), 1.0, StepSettings(1.0))
    assert result.end is not None and result.end.code == "time_step_refused"
    (born,) = [r for r in result.groups if r.changes]
    assert born.changes == (("phase_set", "V1#cv", "VAPOR", "VAPOR+LIQUID"),)
    assert result.rows[-1].t == born.t


def _entered(feed: float) -> tuple[Any, RunResult, int]:
    """1 m3 of liquid NH3 at 300 K and 30 bar, 1 mol/s through it, with `feed` mol/s of N2."""
    medium = composed(AMMONIA)
    of = medium.components.index
    amounts = [0.0] * len(medium.components)
    amounts[of("NH3")] = 1.0
    vessel = MethodRun(medium, amounts, 300.0, 3e6)
    vessel.feed[of("N2")] = feed
    case, result = vessel.run(((), (0.0,)), 5.0, StepSettings(1.0))
    return case, result, of("N2")


@pytest.mark.parametrize("feed", [1e-15, 1e-13, 1e-12, 1e-8])
def test_a_gas_too_little_for_a_bubble_ends_typed(feed: float) -> None:
    """Q-AB-4 below the flash's reach (FINDING LINE08-TRACE-FLASH): the liquid holds no N2 and the
    flash of 3.2e4 mol of NH3 with it opens no vapour."""
    _, result, _ = _entered(feed)
    assert result.end is not None and result.end.code == "time_step_refused"
    assert dict(result.end.params) == {"reason": "domain", "time": "0"}


def test_without_a_gas_the_liquid_rests() -> None:
    """One component on a method that answers iota in closed form: a stable set's is positive."""
    case, result, _ = _entered(0.0)
    assert result.end is None and result.groups == []
    assert result.rows[-1].x == pytest.approx(result.rows[0].x, rel=1e-9)


@pytest.mark.parametrize("feed", [1e-7, 1.004e-7, 1.506e-7, 3e-7, 1.003e-6, 1e-4])
def test_a_gas_that_enters_a_liquid_opens_a_bubble(feed: float) -> None:
    """Q-AB-4: the vapour opens before the first step, and holds the N2 that came in less what the
    outlet, of the contents' composition, took. The components that are absent stay at exactly 0
    (F7-absent, rule 4). With the factorization's rounding, 1e-24 mol of Ar, as their step a run
    halved its steps and, by chance, ended `reinitialisation_failed`: 3 of these 6 feeds on one
    machine (LINE08-F7-FIX-F)."""
    case, result, n2 = _entered(feed)
    assert result.end is None and [row.t for row in result.rows] == [0.0, 1.0, 2.0, 3.0, 4.0, 5.0]
    (opened,) = result.groups
    assert opened.t == 0.0
    assert opened.changes == (("phase_set", "V1#cv", "LIQUID", "VAPOR+LIQUID"),)
    column = case.problem.variable_ids.index
    held = result.rows[-1].x[column(case.amounts[n2])]
    residence = state_residence()
    assert held == pytest.approx(5.0 * feed * (1.0 - 2.5 / residence), rel=2e-5)
    present = {"N2", "NH3"}
    absent = [k for k, name in enumerate(composed(AMMONIA).components) if name not in present]
    names = [(case.amounts[k], case.out.amounts[k]) for k in absent]
    zeros = [column(name) for pair in names for name in pair]
    assert len(zeros) == 6 and not any(np.any(row.x[zeros]) for row in result.rows)


def test_a_gas_enters_after_a_step(monkeypatch: pytest.MonkeyPatch) -> None:
    """F7-REVIEW-B, B5: the same start with a row before it, as after a step of a vessel behind
    another one. The extrapolated state is in the set before, which the new one refuses."""
    made = stepper._Loop.__init__

    def with_a_row_before(loop: Any, *args: Any) -> None:
        made(loop, *args)
        first = loop.state.history[0]
        loop.state.history = [first, HistoryRow(first.s - 1.0, 0, first.x, first.own, first.q)]

    alone = _entered(1e-6)[1].rows[-1].x
    monkeypatch.setattr(stepper._Loop, "__init__", with_a_row_before)
    _, result, _ = _entered(1e-6)
    assert result.end is None and len(result.groups) == 1
    assert result.rows[-1].x == pytest.approx(alone, rel=1e-10)


def state_residence() -> float:
    """The contents over the flow, s: 1 m3 of the liquid at 1 mol/s."""
    amounts = [float(name == "NH3") for name in composed(AMMONIA).components]
    return 1.0 / state_at(composed(AMMONIA), amounts, 300.0, 3e6)[2]
