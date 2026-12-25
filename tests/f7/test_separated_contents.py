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
    filled,
    molar_volume,
    outlet_pressures,
)
from document_support import open_points
from drum_runs import at_rest, drum

from openflowsheet.compile.spec import DomainError

POINT: Final = "drum#contents"
VOID: Final = (f"{DRUM}/vapor_outlet", "valve_void")
VOLUME: Final = (f"{DRUM}/volume/value", 100.0 * molar_volume())


def _water(h: float) -> tuple[Any, np.ndarray]:
    """The level loop's drum at 10 bar with the contents' enthalpy moved by `h`, J/kg, off rest."""
    found = drum(0.2, [], 10.0)
    problem, state = found.problem, at_rest(found)
    x = np.array([state[v] for v in problem.variable_ids])
    x *= 1.0 + 1e-3 * np.sin(np.arange(len(x)))
    x[problem.variable_ids.index("drum~x[h]")] += h
    return problem, x


def _cubic(h: float, *changes: Any, p: float = P0) -> tuple[Any, np.ndarray]:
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


def _opened(name: str) -> tuple[Any, np.ndarray]:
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
