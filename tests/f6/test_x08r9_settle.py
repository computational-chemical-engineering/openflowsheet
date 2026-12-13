"""X08-R9 (LINE07-X08 ruling 11): the settle pass at a converged attempt.

`V2Problem.settle` sets each present label row's target to its source (`+0.0` for `zero`) and
each `copy_inlet` port's `h` to its inlet's, exactly, in plan order; the contract calls it on a
converged attempt's x before closure (`CompiledProblem.settle`, optional). The mutation (the
member removed, so the contract never calls it) leaves the copy and label rows one ulp off from
the far start and names them; the moves are at those targets only, each one ulp.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pytest
from sheet_method import closed_state, ids
from test_std_heater_modes import _dormant
from test_std_splitter import CASES, P_I, T_I, N, run_splitter
from test_v2_certificate_forms import _feed_z

from openflowsheet.application.v2_compiled_run import V2Problem

FAR = 1.0e6  # the probe's cold start (Q1.A9 (a)), where a Newton update alone lands one ulp off


def _splitter(h0: float) -> tuple[Any, Any]:
    n, r = CASES["SPL-0"]
    _, problem, result = run_splitter(n, float(closed_state(N, T_I, P_I).h), r, h0=h0)
    assert result.outcome == "CONVERGED", result.message
    return problem, result


def _heater(h0: float) -> tuple[Any, Any]:
    _, problem, result = _dormant(h0)
    return problem, result


def _off_rows(problem: Any, x: np.ndarray, rows: tuple[str, ...]) -> dict[str, str]:
    """The rows of `rows` whose residual at `x` is not `+0.0`, with their value in hex."""
    found = dict(zip(problem.row_ids, problem.residual(x), strict=True))
    return {r: float(found[r]).hex() for r in rows if np.float64(found[r]).tobytes() != bytes(8)}


SOLVES = {
    "splitter": (_splitter, ("splitter.spl_h[1]", "splitter.spl_h[2]")),
    "heater": (_heater, ("heater.h_label",)),
}


@pytest.mark.parametrize("case", sorted(SOLVES))
def test_settle_holds_the_rows_exactly_from_the_far_start(case: str) -> None:
    run, rows = SOLVES[case]
    problem, result = run(FAR)
    assert _off_rows(problem, result.x, rows) == {}


@pytest.mark.parametrize("case", sorted(SOLVES))
def test_mutation_settle_removed_names_the_row(case: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """Without the member the contract never calls it; the same solve ends one ulp off on the
    copy (`spl_h[j]`) or label (`h_label`) row, and x moves only at those rows' targets, by one
    ulp each."""
    run, rows = SOLVES[case]
    problem, settled = run(FAR)
    monkeypatch.delattr(V2Problem, "settle")
    mutant, result = run(FAR)
    off = _off_rows(mutant, result.x, rows)
    print(f"\n{case}: settle removed, rows off {off}")
    assert set(off) == set(rows)
    moved = {
        v
        for v, a, b in zip(problem.variable_ids, settled.x, result.x, strict=True)
        if np.float64(a).tobytes() != np.float64(b).tobytes()
    }
    targets = {target for target, _ in problem._settles()}
    assert moved and moved <= targets
    for v in moved:
        at = problem.variable_ids.index(v)
        assert np.nextafter(result.x[at], settled.x[at]) == settled.x[at], v


def test_settle_returns_x_itself_when_nothing_changes() -> None:
    problem, result = _splitter(0.0)
    assert problem.settle(result.x) is result.x
    x = np.array(result.x, dtype=np.float64)
    o1 = problem.variable_ids.index(ids(problem.topology.layouts["O1"])["h"])
    x[o1] = np.nextafter(x[o1], np.inf)
    settled = problem.settle(x)
    assert settled is not x and settled.tobytes() == result.x.tobytes()
    assert x[o1] != result.x[o1]  # the caller's array is not written


def test_a_zero_label_settles_to_plus_zero() -> None:
    """A `zero` label row's target (the dormant feed's ĥ) takes `+0.0`, never `-0.0`."""
    _, problem, result = _feed_z()
    (label,) = problem._swap.values()
    assert label.source is None
    at = problem.variable_ids.index(label.target)
    assert np.float64(result.x[at]).tobytes() == bytes(8)
    for off in (-0.0, 5e-324, -3.0e5):
        x = np.array(result.x, dtype=np.float64)
        x[at] = off
        assert np.float64(problem.settle(x)[at]).tobytes() == bytes(8), off
