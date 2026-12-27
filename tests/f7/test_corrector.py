"""The corrector's bounds (`docs/derivations/F7-absent.md` section 3, rule 4; FINDING F7-WO5-C) in
runs whose states have closed forms."""

from __future__ import annotations

import dataclasses
from typing import Any

import pytest
from loop_support import SpecProblem, loop_problem, opened

from openflowsheet.dynamic.stepper import RunResult, StepSettings, run

H, SMALL, RATE, WASH = 0.5, 1e-14, 3.0, 0.25


def test_a_component_made_by_another_leaves_its_bound() -> None:
    """Rule 4. y' = SMALL and N' = RATE y^2 - out, out = WASH N, from nothing: the first iteration
    moves y by less than the corrector's tolerance, and at y = 0 the row of N is 0. So N is at its
    bound with a row that is not 0, after an update that every other test takes for the last."""
    problem = SpecProblem(
        ["y", "N", "out"],
        [
            ("y_hold", lambda x, p: p["make"] + 0.0 * x["y"], "y"),
            ("n_hold", lambda x, p: RATE * x["y"] ** 2 - x["out"], "N"),
            ("outlet", lambda x, p: x["out"] - WASH * x["N"], None),
        ],
        {"make": SMALL},
        lower={"y": 0.0, "N": 0.0},
    )
    result = run(loop_problem(problem, H), opened(problem, {"y": 0, "N": 0, "out": 0}),
                 StepSettings(H))  # fmt: skip
    made, held, out = result.rows[-1].x
    assert made == pytest.approx(H * SMALL, rel=1e-14, abs=0.0)
    assert held == pytest.approx(H * RATE * made**2 / (1.0 + H * WASH), rel=1e-12, abs=0.0)
    assert out == pytest.approx(WASH * held, rel=1e-12, abs=0.0)


def _drained(kinds: dict[str, str]) -> RunResult:
    """N' = -1 from 2 mol, P = 3 (N - 1): the pressure is 0 at t = 1 s, with half the contents."""
    problem = SpecProblem(
        ["N", "P"],
        [
            ("n_hold", lambda x, p: p["feed"] + 0.0 * x["N"], "N"),
            ("state", lambda x, p: x["P"] - 3.0 * (x["N"] - 1.0), None),
        ],
        {"feed": -1.0},
        lower={"N": 0.0},
    )
    topology = dataclasses.make_dataclass("Topology", ["kinds"])(kinds)
    changed: Any = problem
    changed.topology = topology
    return run(loop_problem(problem, 1.5), opened(problem, {"N": 2.0, "P": 3.0}), StepSettings(0.4))


def test_a_pressure_does_not_go_below_zero() -> None:
    result = _drained({"P": "pressure"})
    assert result.end is not None and result.end.code == "time_step_refused"
    assert result.end.params["reason"] == "domain"
    assert all(row.x[1] > 0.0 for row in result.rows)
    assert result.rows[-1].t == pytest.approx(1.0, abs=1e-8)
    # any other column may
    assert _drained({}).rows[-1].x[1] == pytest.approx(-1.5, rel=1e-14, abs=0.0)
