"""The start and the end of a solve with external units (X27-WO5b; design note, section 5.3): the
opening rule, the flow order and the closed ring, the closing rule, and a stream that starts to flow
again. The gates with many runs are in `external_gates.py`."""

from __future__ import annotations

import math
import sys
from collections.abc import Callable, Mapping
from dataclasses import replace
from itertools import permutations
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "x27"))

import external_flow as flow  # type: ignore[import-not-found]  # noqa: E402
import external_gates as gates  # type: ignore[import-not-found]  # noqa: E402
from test_external_route import (  # type: ignore[import-not-found]  # noqa: E402
    Opened,
    Plant,
    compiled,
    opened,
    plant,
    status,
)

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.application import v2_external  # noqa: E402
from openflowsheet.messages.render import render_code  # noqa: E402
from openflowsheet.units_v2 import reactivation  # noqa: E402
from openflowsheet.units_v2.external_order import closed_rings, flow_order  # noqa: E402

__all__ = ["opened", "plant"]  # the fixtures

x13 = flow.x13
NOTHING: Final = [0.0] * len(flow.GASES)
SWEEP: Final = [0.0, 0.0, 0.0, 0.0, 0.5, 0.0]
CHAIN: Final = {"E1": (["a"], ["b", "p"]), "E2": (["b"], ["c"]), "E3": (["c"], ["d"])}


class Starts:
    """What each solve of a run starts from and ends at, as the contract gets and gives it. `move`
    changes the result of the solves whose numbers are in `at`."""

    def __init__(self, patch: pytest.MonkeyPatch) -> None:
        self.began: list[Any] = []
        self.move: Callable[[Any, Any], Any] = lambda problem, result: result
        real = route.solve

        def solve(problem: Any, x: Any, policy: Any, **more: Any) -> Any:
            self.began.append(np.array(x))
            return self.move(problem, real(problem, x, policy, **more))

        patch.setattr(route, "solve", solve)


@pytest.fixture
def starts(monkeypatch: pytest.MonkeyPatch) -> Starts:
    return Starts(monkeypatch)


def good(run: Any) -> None:
    assert (run.result.outcome, x13.failing(run)) == ("CONVERGED", [])
    assert status(run) == "VERIFIED"
    assert v2_external.open_balance(run.problem, run.result.x) <= 1e-12


def flows(run: Any, *streams: str) -> list[float]:
    return [run.state()[flow.amount(s, c)] for s in streams for c in flow.GASES]


# -- the order, and the ring that has none --------------------------------------------------------


def test_the_flow_order_does_not_depend_on_the_plan() -> None:
    for plan in permutations(CHAIN):
        assert flow_order({name: CHAIN[name] for name in plan}) == ("E1", "E2", "E3")
    apart = {"E2": (["x"], ["y"]), "E1": (["a"], ["b"])}
    assert flow_order(apart) == ("E2", "E1")  # the order given, where nothing decides
    assert flow_order({}) == ()


def test_a_closed_ring_has_its_units_and_connections_only() -> None:
    assert closed_rings(CHAIN) == []
    fed = {**CHAIN, "E1": (["a", "d"], ["b", "p"])}
    hanging = {"E0": ([], ["a"]), **fed, "E4": (["p"], ["q"])}
    assert closed_rings(hanging) == [("E1", ("b", "c", "d"))]
    two = {"A": (["r"], ["s"]), "S": (["t"], ["t"]), "B": (["s"], ["r", "t2"])}
    assert closed_rings(two) == [("A", ("s", "r")), ("S", ("t",))]
    with pytest.raises(ValueError, match="closed ring"):
        flow_order(hanging)


def test_g18_a_ring_without_a_mixer_is_refused_and_says_what_to_do(
    plant: Plant, opened: Opened
) -> None:
    plant.add("swept", sweep=True)
    document = flow.ring("example.swept", mixers=0)
    params = {"unit": "E0", "connections": "PER0, PER1"}
    assert x13.refusals(document) == [("external_ring", params)]
    alone = flow.ring("example.swept", mixers=0, count=1)
    assert x13.refusals(alone) == [("external_ring", {"unit": "E0", "connections": "PER0"})]
    assert opened == []
    said = str(render_code("external_ring", params))
    assert "Put a mixer on one of these connections." in said and "PER0, PER1" in said


@pytest.mark.parametrize("share", [0.04, 0.0])
def test_g18_the_ring_runs_with_a_mixer(plant: Plant, share: float) -> None:
    plant.add("swept", sweep=True)
    run = x13.run(flow.ring("example.swept", mixers=1, share=share))
    good(run)
    assert run.state()["E1~x[t_in_sweep]"] > 300.0
    assert all(n > 0.0 for n in flows(run, "W0")[2:4])


# -- the opening rule -----------------------------------------------------------------------------


@pytest.mark.parametrize("change", [1e-7, 1e-6, 5e-6, 0.3])
@pytest.mark.parametrize("plan", [(0, 1), (1, 0)])
def test_g18_a_stored_state_is_opened_in_flow_order(
    plant: Plant, starts: Starts, plan: tuple[int, int], change: float
) -> None:
    """The feed of the stored state is the new one, its outlets are not. The start is closed for
    both units, also where the second one stands first in the revision."""
    plant.add()
    units, model = ("E1", "E2"), "example.shift"
    base = x13.run(flow.chain(units, plan, model))
    x = gates.fed_more(base, {"F": "F"}, change)
    assert v2_external.open_balance(base.problem, x) > change
    document = flow.chain(units, plan, model, [n * (1 + change) for n in flow.FEED])
    del starts.began[:]
    run = gates.run_from(document, x)
    good(run)
    assert v2_external.open_balance(base.problem, starts.began[0]) <= 1e-12
    at = dict(zip(run.problem.variable_ids, starts.began[0], strict=True))
    for name in ("E1~x[t_out_retentate]", "E2~x[t_in_feed]", "E2~x[t_out_permeate]"):
        assert at[name] == pytest.approx(run.state()[name], abs=1e-4)


def test_a_torn_outlet_takes_the_answer_and_not_its_hint(plant: Plant, starts: Starts) -> None:
    """Design note 5.3: an exception to W3-cycle-start W4-D1, for these units only."""
    plant.add()
    document = flow.chain(("E1", "E2"), (0, 1), "example.shift", back=True)
    for connection in document["connections"]:
        seed = connection.pop("initialization_hint", None)
        if seed is not None:
            rest = flow.hinted("RET0", [0.5 * n for n in flow.FEED], flow.P_IN)
    torn = next(c for c in document["connections"] if c["id"] == "RET0")
    torn["initialization_hint"] = rest
    run = x13.run(document)
    good(run)
    at = dict(zip(run.problem.variable_ids, starts.began[0], strict=True))
    assert at[flow.amount("RET0", "CO")] != pytest.approx(0.5 * flow.FEED[0], rel=1e-3)
    assert all(v2_external.open_balance(run.problem, x) <= 1e-12 for x in starts.began)


def test_every_later_start_is_opened_and_the_last_one_as_the_first(
    plant: Plant, starts: Starts
) -> None:
    """The last start takes the first start's state, before its opening; the rule then gives the
    same state again, bit for bit, from the answers that the run has. G21's first case needs it."""
    plant.add("steep", rate=3.0, hot=0.02)
    document = flow.alone(flow.reactor("example.steep"))
    x = gates.fed_more(x13.run(document), {"F": "F"}, 1e-3)
    del starts.began[:]
    run = gates.run_from(gates.warmed(document, 30.0), x)
    good(run)
    assert "last_start_used" in {n.code for n in run.notices}
    first, last = starts.began[0], starts.began[-1]
    assert len(starts.began) == 2 and first.tobytes() == last.tobytes()
    assert np.array(x).tobytes() != first.tobytes()
    assert v2_external.open_balance(run.problem, first) <= 1e-12


def test_a_stored_state_of_the_mode_duty_keeps_its_shift(plant: Plant, starts: Starts) -> None:
    """T of an outlet is the model's with the shift, so a solution is opened as itself."""
    plant.add(thermal="duty")
    fixed = x13.specification("q", {"variable": f"{flow.UNIT}~Q[duty]"}, "heat_rate", "W", 0.0)
    document = flow.alone(flow.reactor("example.shift"), specifications=[fixed])
    base = x13.run(document)
    assert abs(base.state()[f"{flow.UNIT}~x[shift]"]) > 1.0
    del starts.began[:]
    good(gates.run_from(document, base.result.x))
    assert starts.began[0] == pytest.approx(np.array(base.result.x), rel=1e-7, abs=1e-7)


def test_a_state_that_the_model_refuses_ends_with_its_own_words(plant: Plant) -> None:
    """The rule leaves such a unit as it is, and the first residual says why."""
    unit = plant.add()
    document = flow.alone(unit)
    x = gates.fed_more(x13.run(document), {"F": "F"}, 1e4)
    run = gates.run_from(document, x)
    assert run.result.outcome != "CONVERGED"
    assert "outside the call range" in run.result.message


def test_a_flowsheet_without_an_external_unit_is_not_touched(starts: Starts) -> None:
    gas = [flow.sink("k1")]
    joined = [flow.joined("F", ("f", "outlet"), ("k1", "inlet"))]
    made = compiled(flow.sheet(gas, joined, {"f": (flow.FEED, flow.T_FEED)}))
    x = np.ones(len(made.problem.variable_ids))
    assert v2_external.opened_units(made.problem, x) is x
    assert v2_external.open_balance(made.problem, x) == 0.0


# -- the closing rule -----------------------------------------------------------------------------


def nudged(problem: Any, result: Any) -> Any:
    """`result` with the reactor's inlet moved, as a restart moves it that sets a small stream to 0:
    every flow 3e-8 mol/s lower, which the rows of the units before it take."""
    x = np.array(result.x)
    for c in flow.GASES[:4]:
        x[problem.variable_ids.index(flow.amount("S", c))] -= 3e-8
    return replace(result, x=tuple(x))


def test_an_open_end_state_is_opened_once_more_and_solved(plant: Plant, starts: Starts) -> None:
    """The closing rule. Its attempts follow those of the first solve, and it is no later start."""
    unit = plant.add()
    document = flow.recycle(unit, 0.5)
    plain = x13.run(document)
    assert len(starts.began) == 1  # a closed end is not solved again
    del starts.began[:]
    starts.move = lambda problem, result: (
        nudged(problem, result) if len(starts.began) == 1 else result
    )
    run = x13.run(document)
    good(run)
    assert len(starts.began) == 2
    first, second = (len(plain.result.attempts), len(run.result.attempts))
    assert second > first
    assert [a.attempt for a in run.result.attempts] == list(range(second))
    assert run.start_source == plain.start_source == "initializer"
    assert run.result.counters.residual_calls > plain.result.counters.residual_calls
    assert flows(run, "RET", "PER") == pytest.approx(flows(plain, "RET", "PER"), rel=1e-7)


def test_a_second_miss_stays_a_miss(plant: Plant, starts: Starts) -> None:
    unit = plant.add()
    starts.move = nudged
    run = x13.run(flow.recycle(unit, 0.5))
    assert len(starts.began) == 2
    assert run.result.outcome == "CONVERGED" and status(run) != "VERIFIED"
    assert v2_external.open_balance(run.problem, run.result.x) > 3.1e-8
    assert any(name.startswith("material_balance.R.") for name, _ in x13.failing(run))


def test_a_closing_solve_that_fails_leaves_the_first_result(plant: Plant, starts: Starts) -> None:
    unit = plant.add()
    starts.move = lambda problem, result: (
        nudged(problem, result)
        if len(starts.began) == 1
        else replace(result, outcome="STAGNATION", x=tuple(0.5 * np.array(result.x)))
    )
    run = x13.run(flow.recycle(unit, 0.5))
    assert len(starts.began) == 2
    assert run.result.outcome == "CONVERGED" and status(run) != "VERIFIED"
    assert v2_external.open_balance(run.problem, run.result.x) < 1e-6


# -- a stream that flows again (G5) ---------------------------------------------------------------


@pytest.fixture
def rested(plant: Plant) -> tuple[dict[str, Any], Any]:
    """The reactor with a sweep, and its solution without any feed."""
    unit = plant.add(sweep=True)
    run = x13.run(flow.alone(unit, feed=NOTHING, sweep=NOTHING))
    good(run)
    assert set(flows(run, "RET", "PER")) == {0.0}
    return unit, run


@pytest.mark.parametrize("sweep", [NOTHING, SWEEP], ids=["no sweep", "sweep"])
def test_g5_the_feed_comes_back(rested: tuple[dict[str, Any], Any], sweep: list[float]) -> None:
    """From the state without flow, where every temperature is a label of 0."""
    unit, base = rested
    document = flow.alone(unit, sweep=sweep)
    run = gates.run_from(document, base.result.x)
    good(run)
    cold = x13.run(document)
    assert run.result.attempts[-1].opening_source == "phase_rejected_trial"
    assert flows(run, "RET", "PER") == pytest.approx(flows(cold, "RET", "PER"), rel=1e-7, abs=1e-12)
    for t in ("t_in_feed", "t_out_retentate", "t_out_permeate"):
        name = f"{flow.UNIT}~x[{t}]"
        assert run.state()[name] == pytest.approx(cold.state()[name], abs=1e-5)


def test_what_the_opening_wakes_is_a_label_no_more(
    plant: Plant, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The start has the feed and no outlet: the rule gives the outlets their flows, and the values
    that belonged to an outlet at rest are then written over at no later opening."""
    document = flow.alone(plant.add(sweep=True), sweep=NOTHING)
    at = x13.run(document).state()
    at |= {flow.amount(s, c): 0.0 for s in ("RET", "PER") for c in flow.GASES}
    labels: list[frozenset[str]] = []
    real = route.solve

    def solve(problem: Any, start: Any, *more: Any, **named: Any) -> Any:
        labels.append(frozenset(problem.labelled))
        return real(problem, start, *more, **named)

    monkeypatch.setattr(route, "solve", solve)
    good(gates.run_from(document, list(at.values())))
    assert f"{flow.UNIT}~x[t_in_sweep]" in labels[0]
    assert not {v for v in labels[0] if v.startswith(("RET", "PER"))}


def test_g5_an_inlet_comes_back_alone(plant: Plant) -> None:
    """The sweep starts while every other stream flows already: no outlet is released with it."""
    unit = plant.add(sweep=True)
    base = x13.run(flow.alone(unit, sweep=NOTHING))
    assert base.state()[f"{flow.UNIT}~x[t_in_sweep]"] == 0.0
    run = gates.run_from(flow.alone(unit, sweep=SWEEP), base.result.x)
    good(run)
    assert run.state()[f"{flow.UNIT}~x[t_in_sweep]"] == pytest.approx(flow.T_FEED, abs=1e-5)


def _labels(problem: Any, x: Any) -> frozenset[str]:
    return reactivation.labelled_at(problem, x)


def _rows(problem: Any, x: Any) -> Mapping[str, float]:
    return dict(zip(problem.row_ids, problem.residual(x), strict=True))


def test_the_reopened_values_hold_their_rows(rested: tuple[dict[str, Any], Any]) -> None:
    """T of the inlet is its stream's, T of the outlets the model's, and h of the one that flows is
    the method's: three rows that the next attempt finds closed."""
    unit, base = rested
    made = compiled(flow.alone(unit, sweep=NOTHING))
    problem, at = made.problem, {v: i for i, v in enumerate(base.problem.variable_ids)}
    asleep = np.array(base.result.x)
    awake = asleep.copy()
    for c, n in zip(flow.GASES, flow.FEED, strict=True):
        awake[at[flow.amount("F", c)]] = awake[at[flow.amount("RET", c)]] = n
    with route._sessions(made.topology.units):  # noqa: SLF001
        seeded: list[reactivation.Seeded] = []
        found = problem.reactivate(awake, _labels(problem, asleep), seeded)
        x = {v: found[i] for v, i in at.items()}
        into = {v: x[f"{flow.UNIT}~x[{v}]"] for v in ("t_in_feed", "t_in_sweep")}
        assert into["t_in_feed"] == pytest.approx(flow.T_FEED, abs=1e-6)
        assert into["t_in_sweep"] == 0.0  # it rests still, with its label
        law = flow.law(flow.T_FEED, flow.P_IN, flow.FEED)
        for j in ("retentate", "permeate"):
            t = x[f"{flow.UNIT}~x[t_out_{j}]"]
            assert t == pytest.approx(law[f"{j}.T"], abs=1e-5)
        assert {s.connection for s in seeded} == {"F", "RET"}
        assert f"{flow.UNIT}~x[t_in_feed]" not in problem.labelled
        assert f"{flow.UNIT}~x[t_in_sweep]" in problem.labelled
        flow_out = gates.enthalpy_flow(flow.FEED, x[f"{flow.UNIT}~x[t_out_retentate]"], flow.P_IN)
        mass = sum(
            m * n
            for m, n in zip(
                made.topology.units[0].model.stream_masses(made.topology.layouts["RET"])
                if hasattr(made.topology.units[0].model, "stream_masses")
                else problem.layouts["RET"].substreams[0].molar_masses,
                flow.FEED,
                strict=True,
            )
        )
        (h,) = (v for v in at if v.startswith("RET") and v.endswith("~h"))
        assert math.isclose(x[h] * mass, flow_out, rel_tol=1e-9)


# -- the gates, a few runs of each -----------------------------------------------------------------


@pytest.mark.parametrize("rate", [30.0, 48.0, 1e5, None])
def test_g17_a_reactant_that_is_used_up(plant: Plant, rate: float | None) -> None:
    plant.add("rate", eps=1e-6, rate=rate or 3.0)
    feed = list(flow.FEED) if rate else [0.0, *flow.FEED[1:]]
    unit = flow.reactor("example.rate", seed=1)
    run = x13.run(flow.recycle(unit, 0.05, feed, [0.3 * n for n in feed]))
    good(run)
    left = [run.state()[flow.amount(s, "CO")] for s in ("RET", "PER")]
    assert (left == [0.0, 0.0]) is (rate != 30.0)


def test_g18_components_that_enter_in_the_first_step(plant: Plant) -> None:
    """With each entry of the model's derivative wrong by up to 10 %."""
    plant.add("wrong", eps=1e-6, jerr=0.1)
    unit = flow.reactor("example.wrong", seed=3)
    base = x13.run(flow.alone(unit, [*flow.FEED[:2], 0.0, 0.0, 0.0, 0.0]))
    with gates.balances() as seen:
        good(gates.run_from(flow.alone(unit), base.result.x))
    assert len(seen) > 2 and max(seen) <= 1e-12


@pytest.mark.parametrize(("rate", "rise"), gates.G21)
def test_g21_a_reactant_that_vanishes_steeply(plant: Plant, rate: float, rise: float) -> None:
    """Open point F9, and no gate of this work order: the first solve is blocked, and the last start
    of X28F, which holds the blocked flow, converges. A failure here is a failure of that start."""
    plant.add("steep", rate=rate, hot=0.02)
    document = flow.alone(flow.reactor("example.steep"))
    x = x13.run(document).result.x
    run = gates.run_from(gates.warmed(document, rise), x)
    good(run)
    assert run.result.attempts[0].core_outcome == "BOUND_BLOCKED"
