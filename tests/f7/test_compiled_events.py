"""Events of every implied coordinate on compiled problems, and a seeded phase that is taken back
(design note F7-refresh 3.2; `docs/derivations/F7-rulings.md` R1, R2)."""

from __future__ import annotations

import dataclasses
import functools
from typing import Any

import pytest
from drum_runs import AMOUNT, ENERGY, INTEGRAL, drum, drum_run, feed
from loop_support import output
from method_runs import state_at
from routed_runs import warmed
from tank_support import composed
from vessel_runs import VesselRun

from openflowsheet.dynamic.corrector import Corrector, StepRefusedError
from openflowsheet.dynamic.events import Event
from openflowsheet.dynamic.stepper import RunResult, StepSettings, run
from openflowsheet.units_v2.types import DiscreteState, EventAction

# -- a controller's regime: the level loop, its feed doubled and then cut to 40 % ------------------


def _unclamped(problem: Any, x: Any) -> float:
    """R1's u of the documents' controller: direct, gain 2, tau_i 200 s, bias and setpoint 0.5."""
    level, r = (float(x[problem.variable_ids.index(v)]) for v in ("drum~x[level]", INTEGRAL))
    return 0.5 - 2.0 * ((0.5 - level) + r / 200.0)


def test_a_controller_reaches_its_limits_and_leaves_one() -> None:
    found = drum(0.2, [feed([5.0, 60.0], [100.0, 200.0, 40.0])], 180.0)
    problem, result = drum_run(found, StepSettings(2.0))
    assert result.end is None
    changes = [(r.t, r.changes, r.solves) for r in result.groups if r.changes]
    regimes = [(change[2], change[3]) for _, (change,), _ in changes]
    assert regimes == [
        ("tracking", "saturated_high"),
        ("saturated_high", "tracking"),
        ("tracking", "saturated_low"),
    ]
    assert all(solves <= 12 for *_, ((_, solves),) in changes)
    out = problem.variable_ids.index("LV~s")
    high, back, low = (t for t, *_ in changes)
    for row in result.rows:
        u = _unclamped(problem, row.x)
        assert row.x[out] == pytest.approx(min(max(u, 0.0), 1.0), abs=1e-7)
        if row.t in (high, back):
            assert u == pytest.approx(1.0, abs=1e-7)
        elif row.t == low:
            assert u == pytest.approx(0.0, abs=1e-7)
        elif high < row.t < back:
            assert u > 1.0
    amount, energy = result.ledger_document()["balances"]
    assert (amount["column"], energy["column"]) == (AMOUNT, ENERGY)
    assert abs(amount["sources"]) <= 1e-13 * amount["throughput"]


# -- a routing: two liquids whose densities cross --------------------------------------------------


def test_the_outlets_are_exchanged_where_the_densities_cross() -> None:
    """X08's PR-INV: the densities tie at 327.68689559106283 K (registered). T = 300 K + 2 K/s t is
    solved exactly at order 1."""
    case, result = warmed(300.0, 2.0, 20.0, StepSettings(1.5))
    assert result.end is None
    (crossed,) = result.groups
    before, after = "vapor=-;light=FLUID;heavy=FLUID.2", "vapor=-;light=FLUID.2;heavy=FLUID"
    assert crossed.changes == (("phase_routing", "DR", before, after),)
    exact = (327.68689559106283 - 300.0) / 2.0
    assert 0.0 <= crossed.t - exact <= 1e-10 * (12.0 + 1.5) + 1e-12
    # the light outlet carries the oil (HO) before and the water after
    share = []
    for row in (result.rows[0], result.rows[-1]):
        x = dict(zip(case.problem.variable_ids, row.x, strict=True))
        water, oil = (x[case.outlets["light"][name]] for name in ("n0", "n1"))
        share.append(water / (water + oil))
    assert share[0] < 0.1 and share[1] > 0.9


# -- a zero-flow form: the feed of the drum --------------------------------------------------------


def _forms(result: RunResult) -> list[tuple[float, str, str]]:
    return [(r.t, c[2], c[3]) for r in result.groups for c in r.changes if c[0] == "zero_flow_form"]


def test_a_feed_that_stops_and_comes_back() -> None:
    found = drum(0.2, [feed([5.0, 10.0], [100.0, 0.0, 100.0])], 20.0)
    problem, result = drum_run(found, StepSettings(1.0))
    assert result.end is None
    assert _forms(result) == [(5.0, "absent", "present"), (10.0, "present", "absent")]
    at = problem.variable_ids.index("I@mixed~n[H2O]")
    for before, row in zip(result.rows, result.rows[1:], strict=False):
        if row.order:  # a step has the feed of its own segment
            assert row.x[at] == (0.0 if 5.0 <= before.t < 10.0 else 100.0)


def test_a_feed_that_grows_from_nothing() -> None:
    """A superheated feed from 0 at t = 1 s: the form ends just after it, found by bisection."""
    ramp = feed([1.0, 5.0], [0.0, 50.0], "piecewise_linear")
    problem, result = drum_run(drum(0.2, [ramp], 8.0, (500.0, 2.0e6)), StepSettings(1.0))
    assert result.end is None
    ((t, *change),) = _forms(result)
    assert change == ["present", "absent"]
    assert 1.0 < t <= 1.0 + 1e-10 * 2.0
    assert result.rows[-1].x[problem.variable_ids.index("I@mixed~n[H2O]")] == 50.0
    # with the form gone the feed has its own enthalpy again, not the label's 0
    steam = state_at(composed("composed.iapws95-v1"), [1.0], 500.0, 2.0e6)[0]
    enthalpy = [row.x[problem.variable_ids.index("I~h")] for row in result.rows]
    assert enthalpy[0] == 0.0
    assert all(h == pytest.approx(steam, rel=1e-9) for h in enthalpy[-7:])


@pytest.mark.parametrize(
    ("ramp", "t", "reason"),
    [
        (([1.0, 5.0, 10.0], [100.0, 0.0, 0.0]), 5.0, "singular"),
        (([1.0, 5.0], [0.0, 50.0]), 1.0, "domain"),
    ],
)
def test_a_ramp_to_or_from_no_flow_ends_typed(ramp: Any, t: float, reason: str) -> None:
    """FINDING F7-WO6c-A. A step that ends at a flow of exactly 0 has no regular row for the
    enthalpy in the form of its start; one that starts there has the set of a point without
    material. The run says so and stops. The feed that the ramp leaves is 6.5e-27 mol/s; whether the
    factorization still takes one step at it hangs on its rounding (F7-WO6b: 5 s or 5.5 s)."""
    found = drum(0.2, [feed(*ramp, "piecewise_linear")], 12.0)
    result = drum_run(found, StepSettings(1.0))[1]
    assert result.end is not None and result.end.code == "time_step_refused"
    assert result.end.params["reason"] == reason
    assert -1e-8 <= result.rows[-1].t - t < 1.0


# -- a phase that is seeded and taken back ---------------------------------------------------------


def _flipped(at: float, heated: float = 1.0) -> RunResult:
    """The C = 5 vessel, cooled, with an event at time `at` that heats it instead for `heated` s."""
    vessel = VesselRun("C5", 1)
    step = abs(vessel.duty)
    _, given, opening = vessel.given(((), (vessel.duty - step,)), 1.0)
    duty = given.problem.timed[0]
    heat, cool = (EventAction("assign", duty, vessel.duty + s) for s in (step, -step))
    spec = dataclasses.replace(
        given.spec,
        discrete_states=(DiscreteState(duty, "probe", None, vessel.duty - step),),
        events=(
            Event("heat", "first", "rising", 0, (heat,)),
            Event("cool", "second", "rising", 0, (cool,)),
        ),
        functionals=(
            output("first", lambda x, p: p["t"] - at),
            output("second", lambda x, p: p["t"] - (at + heated)),
        ),
    )
    return run(dataclasses.replace(given, spec=spec), opening, StepSettings(0.1))


ONE, TWO = "FLUID", "FLUID+FLUID.2"


@functools.cache
def _born() -> float:
    (born, *_) = _flipped(0.3).groups
    assert born.changes == (("phase_set", "V1#cv", ONE, TWO),)
    return float(born.t)


def test_a_phase_that_goes_at_once_is_taken_back() -> None:
    """The duty changes at the instant at which the liquid appears. The vessel is heated from there
    on, so the step refuses the seed and the vapour stays alone."""
    result = _flipped(_born())
    assert result.end is None and result.rows[-1].t == 1.0
    both, back = result.groups
    assert [name for name, _ in both.events] == ["heat"]
    assert both.changes == (("phase_set", "V1#cv", ONE, TWO),)
    assert back.changes == (("phase_set", "V1#cv", TWO, ONE),)
    assert both.t == back.t == _born()


def test_a_phase_that_was_taken_back_appears_from_the_band() -> None:
    """W21 in the loop: refused, the function counts as in its band. Cooled again after 2e-8 s,
    before it is above the band, it fires where it leaves the band; the re-initialisation finds the
    two phases there itself, and no third one is seeded."""
    result = _flipped(_born(), 2e-8)
    assert result.end is None and result.rows[-1].t == 1.0
    changes = [r.changes[0][2:] for r in result.groups if r.changes]
    assert changes == [(ONE, TWO), (TWO, ONE), (ONE, TWO)]
    again = result.groups[-1]
    assert 0.0 < again.t - _born() - 2e-8 < 1e-6


def test_a_phase_that_no_step_holds_ends_typed(monkeypatch: pytest.MonkeyPatch) -> None:
    """A slot that is gone at the end of every step is a slide (F7-WO6b-5): its function fires until
    the guard ends the run."""
    solve = Corrector.solve

    def refusing(self: Corrector, *given: Any) -> Any:
        if len(self.problem.model.signature("V1#cv") or ()) > 1:
            raise StepRefusedError("domain", "held nowhere", ("FLUID.2",))
        return solve(self, *given)

    monkeypatch.setattr(Corrector, "solve", refusing)
    result = _flipped(0.9)
    assert result.end is not None and result.end.code == "event_chattering"
    changes = [r.changes[0][2:] for r in result.groups if r.changes]
    assert changes == [(ONE, TWO), (TWO, ONE)] * 4
    assert result.groups[0].t < result.groups[2].t < result.groups[0].t + 1e-6
