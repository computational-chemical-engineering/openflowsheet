"""The outlets' rows that the route writes per opening (`application.v2_separation`;
`docs/design/F7-rulings-R3.md` section 2): their values, derivatives and pattern at every kind of
opening, and the runs that no outlet row of a unit could make."""

from __future__ import annotations

from typing import Any, Final

import numpy as np
import pytest
from cubic_drum import (
    COMPONENTS,
    DRUM,
    P0,
    P_OUT,
    RATE,
    SHARES,
    documents,
    duty,
    filled,
    molar_volume,
    opened,
    outlet_pressures,
)
from document_support import open_points
from drum_runs import at_rest, drum, example
from loop_support import bdf, over_limit

from openflowsheet.compile.spec import DomainError
from openflowsheet.dynamic.stepper import StepSettings, run
from openflowsheet.phase.contract import ZERO_FLOW_FORM

POINT: Final = "drum#contents"
VOID: Final = (f"{DRUM}/vapor_outlet", "valve_void")
VOLUME: Final = (f"{DRUM}/volume/value", 100.0 * molar_volume())


def _water(h: float) -> tuple[Any, Any]:
    """The level loop's drum at 10 bar with the contents' enthalpy moved by `h`, J/kg, off rest."""
    found = drum(0.2, [], 10.0)
    problem, state = found.problem, at_rest(found)
    x = np.array([state[v] for v in problem.variable_ids])
    x *= 1.0 + 1e-3 * np.sin(np.arange(len(x)))
    x[problem.variable_ids.index("drum~x[h]")] += h
    return problem, x


def _cubic(h: float, *changes: Any, p: float = P0) -> tuple[Any, Any]:
    """The five components' drum, the contents' enthalpy moved by `h`, J/kg, from the start's, at
    `p`, Pa."""
    found = filled(outlet_pressures(documents([VOLUME, *changes]), P_OUT), [], 1.0)
    problem = found.problem
    start = {v: 0.3 for v in problem.variable_ids}
    start |= dict(found.spec.initial_condition.values) | dict(found.guess)
    start |= {"V~P": P_OUT, "L~P": P_OUT, "drum~x[flow_liquid]": 1.3, "drum~x[flow_vapor]": 0.7}
    start |= {f"I@mixed~n[{c}]": RATE * s for c, s in zip(COMPONENTS, SHARES, strict=True)}
    start |= {"I~h": start["drum~x[h]"], "I~P": P0}
    start["drum~x[h]"] += h
    start["drum~x[p]"] = p
    return problem, np.array([start[v] for v in problem.variable_ids])


#: By name: the state, the controller's regime, and how many phases leave by (`vapor`, `liquid`).
STATES: Final = {
    "water, both phases": (lambda: _water(0.0), "tracking", (1, 1)),
    "water, liquid valve shut": (lambda: _water(0.0), "saturated_low", (1, 1)),
    "water, valve at its upper limit": (lambda: _water(0.0), "saturated_high", (1, 1)),
    "water, liquid alone": (lambda: _water(-1.0e5), "tracking", (0, 1)),
    "water, vapour alone": (lambda: _water(2.5e6), "tracking", (1, 0)),
    "cubic, both phases": (
        lambda: _cubic(-5e4, VOID, (f"{DRUM}/liquid_opening/value", 0.4)), None, (1, 1)
    ),
    "cubic, valve_void on the liquid, a pump on the vapour": (
        lambda: _cubic(
            -5e4,
            (f"{DRUM}/vapor_outlet", "pump"),
            (f"{DRUM}/liquid_outlet", "valve_void"),
            (f"{DRUM}/liquid_opening/value", 0.4),
        ),
        None,
        (1, 1),
    ),
    "cubic, liquid valve shut": (lambda: _cubic(-5e4), None, (1, 1)),
    "cubic, vapour alone": (lambda: _cubic(0.0, VOID), None, (1, 0)),
    "cubic, liquid alone": (
        lambda: _cubic(-4e5, (f"{DRUM}/liquid_opening/value", 0.4), p=2.0e7), None, (0, 1)
    ),
}  # fmt: skip


def _opened(name: str) -> tuple[Any, Any]:
    build, regime, sent = STATES[name]
    problem, x = build()
    open_points(problem, x)
    if regime is not None:
        problem.open_regime("lic", regime)
    ports = dict(problem.assignment("drum").ports)
    assert tuple(len(ports[port]) for port in ("vapor", "liquid")) == sent
    return problem, x


@pytest.mark.parametrize("name", STATES)
def test_the_rows_are_the_table_of_the_ruling(name: str) -> None:
    """Every value against the table, from the point's evaluation."""
    problem, x = _opened(name)
    at = dict(zip(problem.variable_ids, x, strict=True))
    found = problem.model.evaluate(POINT, problem.point_inputs(POINT, x))
    slots = {slot: k for k, slot in enumerate(problem.model.signature(POINT))}
    masses = np.array(problem.layouts["I"].substreams[0].molar_masses)
    values = dict(zip(problem.compiled.spec.equation_ids, problem.residual(x), strict=True))
    parameters = problem.parameters | {"drum~p[liquid_opening]": at.get("LV~s")}
    if at.get("LV~s") is None:
        parameters = problem.parameters
    laws = {unit.binding.instance: unit.model for unit in problem.units}["drum"].parameters
    volume = parameters["drum~p[volume]"]
    level = 0.0
    for port, stream in (("vapor", "V"), ("liquid", "L")):
        amounts = [at[v] for v in problem.variable_ids if v.startswith(f"{stream}@mixed~n[")]
        flow = at[f"drum~x[flow_{port}]"]
        routes = [values[f"drum.route_{port}_{k}"] for k in range(len(amounts))]
        phases = [slots[p] for p in problem.assignment("drum").port(port)]
        shut = "shut" in name and port == "liquid"
        if not phases:
            assert values[f"drum.h_{port}"] == at[f"{stream}~h"] - at["I~h"]
        if shut or not phases:
            assert values[f"drum.flow_{port}"] == flow and routes == amounts
        if not phases:
            continue
        (k,) = phases
        n = np.array(found.phase_amounts[k])
        h = found.phase_enthalpies[k] * n.sum() / (masses @ n)
        assert values[f"drum.h_{port}"] == pytest.approx(at[f"{stream}~h"] - h, rel=1e-12)
        if port == "liquid":
            level = n.sum() * found.phase_volumes[k] / volume
        if shut:
            continue
        f = {"pump": 1.0}.get(
            laws[f"{port}_outlet"],
            (at["drum~x[p]"] - at[f"{stream}~P"]) / parameters["drum~p[dp_nominal]"],
        )
        if laws[f"{port}_outlet"] == "valve_void":
            f *= n.sum() * found.phase_volumes[k] / volume
        asked = parameters[f"drum~p[{port}_opening]"] * parameters[f"drum~p[{port}_capacity]"] * f
        assert values[f"drum.flow_{port}"] == pytest.approx(flow - asked, abs=1e-12 * abs(asked))
        assert routes == pytest.approx(np.array(amounts) - flow * n / n.sum(), abs=1e-14 * flow)
    assert values["drum.level_state"] == pytest.approx(at["drum~x[level]"] - level, abs=1e-15)


@pytest.mark.parametrize("name", STATES)
def test_the_rows_derivatives_and_pattern(name: str) -> None:
    """Every entry of the drum's rows against central differences, relative to the row's largest
    term; every entry is in the pattern, and a row of one entry has one."""
    problem, x = _opened(name)
    ids = problem.compiled.spec.equation_ids
    rows = [k for k, row in enumerate(ids) if row.startswith("drum.")]
    jacobian = problem.jacobian(x).toarray()
    entries = set(problem.pattern())
    for k in rows:
        cells = {problem.variable_ids[j] for j in np.nonzero(jacobian[k])[0]}
        assert cells <= {v for row, v in entries if row == problem.row_ids[k]}
        largest = np.abs(jacobian[k] * x).max()
        alone = "shut" in name and ids[k].startswith(("drum.flow_liquid", "drum.route_liquid"))
        assert not alone or [v for row, v in entries if row == ids[k]] == list(cells)
        assert largest > 0.0
    for j in range(len(x)):
        step = 1e-5 * abs(x[j])
        if step == 0.0:
            continue
        up, down = x.copy(), x.copy()
        up[j], down[j] = x[j] + step, x[j] - step
        slope = (np.array(problem.residual(up)) - problem.residual(down)) / (up[j] - down[j])
        for k in rows:
            largest = np.abs(jacobian[k] * x).max() / abs(x[j])
            assert jacobian[k, j] == pytest.approx(slope[k], abs=1e-6 * largest)


def test_rows_of_another_set_are_refused() -> None:
    """The assignment is held: a point that opened at another set needs one of its own."""
    problem, x = _opened("cubic, both phases")
    warmer = x.copy()
    warmer[problem.variable_ids.index("drum~x[h]")] += 5e4
    problem.model.open(POINT, problem.point_inputs(POINT, warmer))
    with pytest.raises(DomainError, match="not of the opened set"):
        problem.residual(warmer)
    problem.open_routing("drum", problem.phase_routing("drum", warmer).assignment)
    assert np.all(np.isfinite(problem.residual(warmer)))


# -- runs ------------------------------------------------------------------------------------------


def _line(target: str, times: Any, values: Any) -> dict[str, Any]:
    trajectory = {"kind": "piecewise_linear", "times": list(times), "values": list(values)}
    return {"target": {"specification": target}, "trajectory": trajectory}


def _cubic_run(inputs: Any, t_end: float, h: float) -> tuple[Any, Any]:
    """The prototype's vessel with the liquid valve shut, no duty but what `inputs` give."""
    revision = outlet_pressures(documents([VOLUME]), P_OUT)
    given, opening = opened(filled(revision, inputs, t_end))
    return given.problem, run(given, opening, StepSettings(h))


def _closes(result: Any) -> bool:
    entries = result.ledger_document()["balances"]
    return all(abs(e["closure"]) <= 1e-13 * e["throughput"] for e in entries)


def test_a_reversal_with_five_components() -> None:
    """The pressure behind the vapour's valve rises past the vessel's: every component's outlet
    amount is one of the run's outlets, and the run ends where the flow is 0."""
    inputs = [duty([1.0], [0.0, 0.0]), _line("p_vap", (5.0, 25.0), (P_OUT, 5.0e6))]
    ends = []
    for h in (4.0, 2.0, 1.0):
        problem, result = _cubic_run(inputs, 60.0, h)
        assert dict(result.end.params) == {"unit": "drum", "port": "vapor"}
        assert result.end.code == "outlet_flow_reversal" and _closes(result)
        last = dict(zip(problem.variable_ids, result.rows[-1].x, strict=True))
        assert abs(last["drum~x[flow_vapor]"]) <= 1e-9 * RATE
        assert last["drum~x[p]"] == pytest.approx(last["V~P"], rel=1e-9)
        ends.append(result.rows[-1].t)
    assert ends == pytest.approx([14.955421, 14.698701, 14.543220], abs=1e-5)


def _stopped(result: Any) -> list[tuple[float, str, str]]:
    return [(r.t, c[2], c[3]) for r in result.groups for c in r.changes if c[0] == ZERO_FLOW_FORM]


def test_a_small_feed_that_ramps_to_nothing() -> None:
    """FINDING F7-WO6e-B, repaired (DECISION LINE08-F7-ZERO): at the breakpoint 1e-10 of a feed of
    0.5 mol/s per component is within its specification's tolerance. The feed stops there as a step
    does."""
    names = list(zip(COMPONENTS, SHARES, strict=True))
    cooling = duty([5.0], [0.0, -1.0e4])
    ramp = [_line(f"n_{c}", (5.0, 10.0), (RATE * s, 0.0)) for c, s in names]
    problem, result = _cubic_run([*ramp, cooling], 20.0, 1.0)
    assert result.end is None and result.rows[-1].t == 20.0 and _closes(result)
    assert _stopped(result) == [(10.0, "absent", "present")]
    flows = [problem.variable_ids.index(v) for v in problem.specified(problem.values) if "~n" in v]
    assert len(flows) == len(COMPONENTS)
    assert all(row.x[flows].tolist() == [0.0] * 5 for row in result.rows if row.t > 10.0)
    step = [
        duty([5.0], [RATE * s, 0.0]) | {"target": {"specification": f"n_{c}"}} for c, s in names
    ]
    _, result = _cubic_run([*step, cooling], 20.0, 2.0)
    assert result.end is None and result.rows[-1].t == 20.0 and _closes(result)
    assert _stopped(result) == [(5.0, "absent", "present")]


def test_a_feed_of_which_the_solve_sees_a_part() -> None:
    """One component's last flow is above the tolerance and the others' are below it. The flows are
    set together, since one form holds for the five; a full step of the solve alone would do too."""
    tops = dict.fromkeys(COMPONENTS, 1.0) | {COMPONENTS[0]: 100.0}
    ramps = [
        _line(f"n_{c}", (5.0, 5.1, 5.2), (RATE * s, tops[c], 0.0))
        for c, s in zip(COMPONENTS, SHARES, strict=True)
    ]
    problem, result = _cubic_run([duty([5.0], [0.0, 0.0]), *ramps], 8.0, 1.0)
    tolerances = {tolerance for _, tolerance in problem.specified(problem.values).values()}
    assert any(1e-10 <= tolerance < 1e-8 for tolerance in tolerances)
    assert result.end is None and result.rows[-1].t == 8.0
    assert _stopped(result) == [(5.2, "absent", "present")]


def test_a_step_that_floods_the_drum_at_second_order() -> None:
    """The level loop from its documents, 200 mol/s from 60 s on: the orchestrator's own solution
    has the valve at its limit at 250.6946 s and the drum full at 776.2649 s."""
    _, _, result = example({60.0: 200.0}, 800.0, StepSettings(5.0, integrator=bdf(2)))
    assert result.end is None and over_limit(result, 5.0) == []
    limit, full = [r for r in result.groups if r.changes]
    assert limit.t == pytest.approx(250.6946, abs=1e-4)
    assert limit.changes[0][2:] == ("tracking", "saturated_high")
    assert full.t == pytest.approx(776.2649, abs=1e-4)
    assert full.changes[1][2:] == ("vapor=VAPOR;liquid=LIQUID", "vapor=-;liquid=LIQUID")
