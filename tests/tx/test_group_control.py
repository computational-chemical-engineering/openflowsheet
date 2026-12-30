"""The probe tank on the groups MEA, CO2 and H2O (`tests/f7/group_tank.py`, F7-WO10) under
`bdf.variable`: its error at three tolerances, and the certificate of its run in time. Run with `-s`
for the numbers."""

from __future__ import annotations

import dataclasses
import functools
from typing import Any

import numpy as np
import pytest
import stored_runs  # type: ignore[import-not-found]
from flow_cases import controlled  # type: ignore[import-not-found]
from group_tank import T_END, posed  # type: ignore[import-not-found]

from openflowsheet.dynamic.weights import WeightedNorm
from openflowsheet.orchestrator.dynamic_policy import TX_DYNAMIC_V1
from openflowsheet.verify.trajectory import certify_trajectory

RTOL = (1e-4, 1e-6, 1e-8)


@pytest.mark.parametrize("closed", [True, False])
def test_the_error_follows_the_tolerance(closed: bool) -> None:
    found = []
    for rtol in RTOL:
        given = posed(closed=closed)
        run = controlled(given.given, given.opening, rtol)
        assert run.result.end is None
        found.append(given.errors(run.at))
        shown = ", ".join(f"{k} {v:.2e}" for k, v in found[-1]._asdict().items())
        print(f"\nclosed {closed}, rtol {rtol:.0e}, steps by order {run.orders}: {shown}")
    for rtol, errors in zip(RTOL, found, strict=True):
        assert max(errors) < 10.0 * rtol
    assert max(found[-1]) < 1e-2 * max(found[0])


# the certificate ----------------------------------------------------------------------------------


def _problem(reacts: bool = True) -> Any:
    given = posed(closed=False, reacts=reacts)
    return dataclasses.replace(given.given, policy=TX_DYNAMIC_V1), given.opening


@functools.cache
def stored() -> Any:
    given, opening = _problem()
    names = given.problem.variable_ids
    atol = 1e-6 * np.array([given.problem.scaling.column[name] for name in names])
    norm = WeightedNorm(1e-6, atol)
    return stored_runs.made(stored_runs.Posed(given, opening, norm), lambda: _problem()[0])


def test_the_run_is_verified() -> None:
    made = stored()
    assert made.result.end is None and made.stored.rows[-1].t == T_END
    found = certify_trajectory(made.stored)
    print(f"\n{found.status}: " + ", ".join(f"{i.id} {i.outcome} {i.value}" for i in found.items))
    assert found.status == "VERIFIED" and found.clean


def test_the_same_run_judged_without_the_reaction_fails() -> None:
    """The control: the rows that fail are the closures of the contents."""
    other = dataclasses.replace(stored().stored, bind=lambda: _problem(reacts=False)[0])
    found = certify_trajectory(other)
    failed = {item.id: item.subject for item in found.items if item.outcome == "fail"}
    print(f"\n{failed}")
    assert found.status == "FAILED"
    assert failed["algebraic_rows"] in ("V1.energy_state", "V1.volume_state")
