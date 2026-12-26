"""X13 at a phase boundary: set S8 of `docs/derivations/X13-spec.md` section 6.6 on the kernel."""

from __future__ import annotations

import importlib
import json
from collections.abc import Callable
from dataclasses import replace
from functools import partial
from typing import Any

import numpy as np
import pytest
from x13_support import (
    SCRIPTS,
    at_enthalpy,
    boundary_solver,
    datum,
    face,
    gibbs_system,
    oracle,
    standard,
)

from openflowsheet.methods.cubic_pr import R
from openflowsheet.reaction import (
    EquilibriumState,
    ReactionEquilibriumNotConvergedError,
    derivatives,
    enthalpy,
    equilibrium,
)
from openflowsheet.reaction.conserved import ConservedAmounts
from openflowsheet.reaction.controls import CONTROLS, Controls
from openflowsheet.reaction.response import evaluated, point_at
from openflowsheet.reaction.slots import find_witness

ROWS: dict[str, dict[str, Any]] = {
    row["id"]: row for row in json.loads((SCRIPTS / "x13_boundary.json").read_text())["states"]
}
STARTS = (205.0, 480.0, 990.0)


def problems(name: str, solve: Callable[..., Any] = boundary_solver) -> list[str]:
    """The failed assertions B1 to B5 on a row, from every start."""
    oracle()  # puts the scripts on the path
    return list(importlib.import_module("x13_boundary").problems(ROWS[name], solve))


@pytest.mark.parametrize("name", ROWS)
def test_s8(name: str) -> None:
    assert problems(name) == []


#: The reference kernel fails these two; the kernel reaches the state from all three starts by a
#: way that does not need the rule. A change of the way shows here.
NOT_HERE = pytest.mark.xfail(strict=True, reason="the rule is not on the way to this state")


@pytest.mark.parametrize(
    ("name", "control", "value", "want"),
    [
        ("J2", "joint_reach", 0.0, "typed reaction_equilibrium_not_converged(enthalpy)"),
        ("J6", "bracket_slack", 0.0, "typed reaction_equilibrium_not_converged(enthalpy)"),
        pytest.param(
            *("N3", "bracket_slack", 1e-9, "typed reaction_equilibrium_not_converged(enthalpy)"),
            marks=NOT_HERE,
        ),
        pytest.param("N1", "enthalpy_closure", 1.0, "B4", marks=NOT_HERE),
        ("Q8-1e-09", "spared_steps", 0, "B3"),
        ("M1", "reopenings", 0, "typed reaction_equilibrium_not_converged(newton)"),
        ("C1", "restored_reach", 100.0, "typed reaction_equilibrium_not_converged(steps)"),
    ],
)
def test_s8_controls(name: str, control: str, value: float, want: str) -> None:
    """Each rule taken out: the row that it is there for fails."""
    without = partial(boundary_solver, controls=replace(CONTROLS, **{control: value}))  # type: ignore[arg-type]
    assert any(want in why for why in problems(name, without))


def test_s8_control_of_the_stop_at_rest(monkeypatch: pytest.MonkeyPatch) -> None:
    """J2 without the rule `joint_reach`: only the first stop is left, M at `enthalpy_stop`. M
    wanders by rounding and can come there by itself (X13-rulings 15, X13-J2-BY-LUCK): a
    start reaches the state if it does, and ends typed if not. With the rule none needs luck."""
    sizes: list[float] = []
    reached = enthalpy._Rest.reached

    def told(rest: Any, size: Any) -> bool:
        sizes.append(size.largest)
        return bool(reached(rest, size))

    monkeypatch.setattr(enthalpy._Rest, "reached", told)
    without = replace(CONTROLS, joint_reach=-1.0)
    row = ROWS["J2"]
    names = tuple(row["species"])
    for start in STARTS:
        sizes.clear()
        typed = False
        try:
            at_enthalpy(names, row["feed"], row["H"], row["P"], start, without)
        except ReactionEquilibriumNotConvergedError as why:
            assert type(why) is ReactionEquilibriumNotConvergedError and why.stage == "enthalpy"
            typed = True
        assert sizes
        assert typed == (min(sizes) > CONTROLS.enthalpy_stop)


def state_at(name: str, warmer: float = 0.0, more: float = 0.0) -> EquilibriumState:
    """The state of a row at (T, P), with T and P changed by these shares."""
    row = ROWS[name]
    names, t, p = tuple(row["species"]), row["T"] * (1 + warmer), row["P"] * (1 + more)
    return equilibrium(gibbs_system(names), [row["feed"]], t, p, standard(names, t), face(names))


def test_no_bound_on_the_tangent_plane_distance_replaces_the_share() -> None:
    """D1's phase left unopened holds 2.2e-13 of all matter at tm* = -7.2e-7."""
    state = state_at("D1")
    assert state.near_threshold
    row = ROWS["D1"]
    names = tuple(row["species"])
    amounts = ConservedAmounts(gibbs_system(names), [row["feed"]], CONTROLS)
    point = point_at(amounts, datum(names), face(names), row["T"], row["P"], CONTROLS)
    slots = np.array([phase.ln_amounts for phase in state.phases])
    witness = find_witness(point, point.look(slots))
    assert witness is not None
    assert -7.3e-7 < witness.tm < -7.1e-7
    assert find_witness(point, point.look(slots), [witness.composition]) is None


def test_the_derivatives_are_those_of_the_state_without_the_unopened_phase() -> None:
    """At Q8 the second phase holds 8.3e-13 and is left unopened. The columns of T and P are the
    one-sided differences on the side where no phase is asked for."""
    state = state_at("Q8+0e+00")
    assert state.near_threshold
    row = ROWS["Q8+0e+00"]
    names = tuple(row["species"])
    got = derivatives(gibbs_system(names), [row["feed"]], state, datum(names), face(names))
    assert got.level.shape == (1, 4)
    step = 1e-5

    def difference(near: EquilibriumState, far: EquilibriumState) -> Any:
        first, second, third = (np.array(one.amounts) for one in (state, near, far))
        assert len(near.phases) == len(far.phases) == 1
        return (4.0 * second - 3.0 * first - third) / (2.0 * step)

    by_t = difference(state_at(row["id"], step), state_at(row["id"], 2 * step)) / row["T"]
    by_p = difference(state_at(row["id"], 0.0, step), state_at(row["id"], 0.0, 2 * step))
    assert got.level[0] == pytest.approx(by_t, rel=1e-6)
    assert got.pressure[0] == pytest.approx(by_p / row["P"], rel=1e-6)


def residual(name: str, start: float, controls: Controls = CONTROLS) -> float:
    """|H_dot - H| over RT n_tot, formed here from the returned amounts."""
    row = ROWS[name]
    names, feed, p = tuple(row["species"]), row["feed"], row["P"]
    state = at_enthalpy(names, feed, row["H"], p, start, controls).state
    amounts = ConservedAmounts(gibbs_system(names), [feed], CONTROLS)
    point = point_at(amounts, datum(names), face(names), state.temperature, p, CONTROLS)
    rt = R * state.temperature
    heat = evaluated(point, datum(names), state)
    return float(abs(rt * heat.flow - row["H"]) / (rt * sum(state.amounts)))


@pytest.mark.parametrize("start", STARTS)
@pytest.mark.parametrize("name", ["J1", "J2", "J3", "J4", "J5", "J6", "N1", "N2", "N3"])
def test_the_enthalpy_flow_is_the_one_asked_for(name: str, start: float) -> None:
    """Section 2.5. The judge of the sweeps allows 1e-3 W, which a T that Newton no longer moves can
    miss. The bound is the same for J5, whose second phase is left unopened."""
    assert residual(name, start) <= 1e-9


def test_a_start_at_the_state_does_not_end_on_t_alone() -> None:
    """At N1 T does not fix the split. The reference's control (no closure of the enthalpy flow,
    starts 205, 480 and 990 K) finds no path to that end here; a start at the state is one."""
    start = ROWS["N1"]["T_exact"]
    assert residual("N1", start) <= 1e-9
    assert residual("N1", start, replace(CONTROLS, enthalpy_closure=1.0)) > 1e-8
