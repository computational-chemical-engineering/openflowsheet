"""The held and the step operator (ADR 0066 A-2) on `probes.ProbeTank`: the held columns' bits, the
Jacobians against central differences, and one step from rest. Run with `-s` for the numbers."""

from __future__ import annotations

import struct
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest
import scipy.sparse as sp

sys.path.insert(0, str(Path(__file__).resolve().parent))

from edge_states import mass  # type: ignore[import-not-found]  # noqa: E402
from tank_support import POINT, THETA, TankCase  # type: ignore[import-not-found]  # noqa: E402
from test_probe_tank import (  # type: ignore[import-not-found]  # noqa: E402
    _moved,
    _opened,
    _rest,
    _tank,
    cases,
)

from openflowsheet.compiled import DifferentialPair  # noqa: E402
from openflowsheet.dynamic.operators import (  # noqa: E402
    held_operator,
    held_start,
    step_operator,
)
from openflowsheet.numerics.linear import factorize  # noqa: E402
from openflowsheet.phase.compiled_problem import CompiledProblem  # noqa: E402

#: Order -> (a h, the weights of the values at t - h, t - 2h, .. times h): BDF, constant step.
BDF: Final = {1: (1.0, (-1.0,)), 3: (11.0 / 6.0, (-3.0, 1.5, -1.0 / 3.0))}


def _pairs(case: TankCase) -> tuple[DifferentialPair, ...]:
    found = case.compiled.spec.differential_map
    assert found
    return tuple(found)


def _formula(
    case: TankCase, state: Mapping[str, float], order: int, h: float
) -> tuple[float, dict[str, float]]:
    """a and psi of BDF`order`; the k-th value back is the state's times 1 - 0.01 k."""
    lead, weights = BDF[order]
    psi = {
        pair.row: sum(w * state[pair.column] * (1.0 - 0.01 * k) for k, w in enumerate(weights)) / h
        for pair in _pairs(case)
    }
    return lead / h, psi


def _every_component(case: TankCase, state: Mapping[str, float]) -> dict[str, float]:
    """`state` with 1 % of the contents of each absent component (FINDING F7-WO2b-1: the column of
    an absent one is wrong)."""
    total = sum(state[v] for v in case.amounts)
    absent = [v for v in case.amounts if state[v] == 0.0]
    return dict(state) | dict.fromkeys(absent, 0.01 * total)


# -- held -------------------------------------------------------------------------------------


def _bits(values: Any) -> bytes:
    return struct.pack(f"<{len(values)}d", *values)


@cases
def test_the_held_columns_keep_their_bits(name: str, phases: int) -> None:
    """From a start with every column moved, to contents that are 1 % larger and 0.5 % richer in
    energy than those at rest, so that the solve has to move."""
    rest = _rest(name, phases)
    case, moved = rest.dynamic, _moved(rest)
    values = {v: rest.state[v] * 1.01 for v in case.amounts}
    values[case.energy] = rest.state[case.energy] * (1.01 * 1.005)
    fresh = TankCase(
        _tank(),
        (
            [rest.state[v] for v in case.into.amounts],
            rest.state[case.into.h],
            rest.state[case.into.pressure],
        ),
        {"duty": rest.state[case.duty], "flow": rest.state[case.flow]},
    )
    fresh.hold({**rest.state, **values})
    result = fresh.solve(moved)
    assert result.outcome == "CONVERGED", result.message
    found = fresh.state(result.x)
    assert result.counters.factorizations >= 1
    columns = list(values)
    assert _bits([found[v] for v in columns]) == _bits([values[v] for v in columns])
    assert found[fresh.h] != moved[fresh.h]
    print(f"\n{name}, {phases} phase(s): {result.counters.factorizations} factorizations, 0 bits")


@cases
def test_the_held_rows_and_nothing_else(name: str, phases: int) -> None:
    """Every other row of residual, Jacobian and pattern is the problem's, bit for bit; the ids,
    the columns and their scales too."""
    rest = _rest(name, phases)
    case = rest.dynamic
    x = _opened(case, _moved(rest))
    problem, pairs = case.problem, _pairs(case)
    values = {pair.column: rest.state[pair.column] for pair in pairs}
    held = held_operator(problem, pairs, values)
    assert held.row_ids == problem.row_ids and held.variable_ids == problem.variable_ids
    assert held.scaling.column == problem.scaling.column
    # K03 section 5.3 (e) discards the factorization's rounding at these; none was seen here
    assert held.exact_columns == problem.exact_columns | values.keys()  # type: ignore[attr-defined]
    differential = np.isin(problem.row_ids, [pair.row for pair in pairs])
    declared, found = np.array(problem.residual(x)), np.array(held.residual(x))
    assert _bits(declared[~differential]) == _bits(found[~differential])
    a, b = problem.jacobian(x).toarray(), sp.csc_matrix(held.jacobian(x)).toarray()
    assert np.array_equal(a[~differential], b[~differential])
    column = {v: at for at, v in enumerate(problem.variable_ids)}
    for pair in pairs:
        at = problem.row_ids.index(pair.row)
        assert found[at] == x[column[pair.column]] - values[pair.column]
        assert np.flatnonzero(b[at]).tolist() == [column[pair.column]]
        assert b[at, column[pair.column]] == 1.0
        assert held.scaling.row[pair.row] == problem.scaling.column[pair.column]
    # a held row is in mol or J: its tolerance is that of the balance, in mol/s or W, times theta
    # (F7-REVIEW-A, A8); every other row keeps its own
    replaced = {pair.row for pair in pairs}
    first, *_, energy = pairs
    tolerance, balance = held.row_tolerance, problem.row_tolerance
    assert (first.holdup_kind, energy.holdup_kind) == ("amount", "internal_energy")
    for pair in (first, energy):
        assert tolerance[pair.row] == pytest.approx(THETA * balance[pair.row], rel=1e-12)
    assert {r: t for r, t in tolerance.items() if r not in replaced} == {
        r: t for r, t in balance.items() if r not in replaced
    }
    assert set(held.pattern()) == {e for e in problem.pattern() if e[0] not in replaced} | {
        (pair.row, pair.column) for pair in pairs
    }


# -- step -------------------------------------------------------------------------------------


def _differences(problem: CompiledProblem, x: np.ndarray, relative: float) -> np.ndarray:
    """Central differences of `problem.residual`, each step `relative` times the column's size."""
    scale = problem.scaling.column_vector(problem.variable_ids)
    found = np.zeros((len(x), len(x)))
    for at, size in enumerate(np.maximum(np.abs(x), 1e-3 * scale)):
        up, down = x.copy(), x.copy()
        up[at] += relative * float(size)
        down[at] -= relative * float(size)
        found[:, at] = np.array(problem.residual(up)) - np.array(problem.residual(down))
        found[:, at] /= up[at] - down[at]
    return found


def _by_row(problem: CompiledProblem, matrix: np.ndarray, size: np.ndarray) -> np.ndarray:
    return matrix * problem.scaling.column_vector(problem.variable_ids) / size


type Fault = Callable[[np.ndarray, int, int, float, float], None]


@cases
@pytest.mark.parametrize("order", [1, 3])
def test_the_step_jacobian_against_central_differences(name: str, phases: int, order: int) -> None:
    """In units of each row's largest entry. The floor is the differences' own: at the step used
    against half of it. The two controls put a known fault into the Jacobian."""
    rest = _rest(name, phases)
    case = rest.dynamic
    state = _every_component(case, _moved(rest))
    x = _opened(case, state)
    a, psi = _formula(case, state, order, 1.0)
    step = step_operator(case.problem, _pairs(case), a, psi)
    exact = sp.csc_matrix(step.jacobian(x)).toarray()
    size = np.max(np.abs(_by_row(step, exact, np.ones((len(x), 1)))), axis=1)[:, None]
    differences = _by_row(step, _differences(step, x, 3e-6), size)
    halved = _by_row(step, _differences(step, x, 1.5e-6), size)
    floor = float(np.max(np.abs(differences - halved)))
    worst = float(np.max(np.abs(_by_row(step, exact, size) - differences)))
    faults: dict[str, float] = {}
    for fault, value in (("a dropped", lambda row: a), ("psi in J", lambda row: psi[row])):
        wrong = exact.copy()
        for pair in _pairs(case):
            at = step.row_ids.index(pair.row), step.variable_ids.index(pair.column)
            wrong[at] += value(pair.row)
        faults[fault] = float(np.max(np.abs(_by_row(step, wrong, size) - differences)))
    print(
        f"\n{name}, {phases} phase(s), order {order}: floor {floor:.1e}, worst {worst:.1e}; "
        f"{faults}"
    )
    assert floor <= 1e-6
    assert worst <= 1e-6
    assert min(faults.values()) >= 1e-3
    assert set(step.pattern()) == set(case.problem.pattern()) | {
        (pair.row, pair.column) for pair in _pairs(case)
    }


def _corrected(problem: CompiledProblem, x: np.ndarray) -> tuple[np.ndarray, int]:
    """Newton at the held opening with note 3.6's settings: a fresh Jacobian, SuperLU, stop at
    max|dx/s| <= 1e-13 (1 + max|x/s|), or when dx no longer falls below a residual of 1e-12."""
    columns = problem.scaling.column_vector(problem.variable_ids)
    rows = problem.scaling.row_vector(problem.row_ids)
    last = np.inf
    for iteration in range(1, 11):
        residual = np.array(problem.residual(x))
        entries = sp.coo_matrix(problem.jacobian(x))
        data = entries.data * columns[entries.col] / rows[entries.row]
        scaled = sp.csc_matrix((data, (entries.row, entries.col)), shape=entries.shape)
        dx = factorize(scaled).solve(-residual / rows)
        x = x + dx * columns
        size = float(np.max(np.abs(dx)))
        if size <= 1e-13 * (1.0 + float(np.max(np.abs(x / columns)))):
            return x, iteration
        if size >= last and float(np.max(np.abs(residual / rows))) <= 1e-12:
            return x, iteration
        last = size
    raise AssertionError(f"no convergence in 10 iterations, last step {last:.1e}")


@cases
def test_a_step_from_rest_stays_at_rest(name: str, phases: int) -> None:
    """1 s at order 1 from the steady state, started 1e-6 away from it."""
    rest = _rest(name, phases)
    case = rest.dynamic
    x0 = _opened(case, rest.state)
    psi = {pair.row: -rest.state[pair.column] for pair in _pairs(case)}
    step = step_operator(case.problem, _pairs(case), 1.0, psi)
    x, iterations = _corrected(step, x0 * (1.0 + 1e-6))
    scale = np.maximum(step.scaling.column_vector(step.variable_ids), np.abs(x0))
    worst = float(np.max(np.abs(x - x0) / scale))
    print(f"\n{name}, {phases} phase(s): {iterations} iterations, off by {worst:.1e}")
    assert worst <= 1e-9


@cases
def test_a_step_with_another_duty_closes(name: str, phases: int) -> None:
    """The duty is 1 % more than at rest: over 1 s the
    contents change by what crossed the boundary, to 1e-12 of the throughput."""
    rest = _rest(name, phases)
    at_rest = rest.dynamic
    feed = (
        [rest.state[v] for v in at_rest.into.amounts],
        rest.state[at_rest.into.h],
        rest.state[at_rest.into.pressure],
    )
    pins = {"duty": 1.01 * rest.state[at_rest.duty], "flow": rest.state[at_rest.flow]}
    case = TankCase(_tank(), feed, pins)
    x0 = _opened(case, rest.state)
    psi = {pair.row: -rest.state[pair.column] for pair in _pairs(case)}
    x, iterations = _corrected(step_operator(case.problem, _pairs(case), 1.0, psi), x0)
    after = case.state(x)
    inflow = sum(feed[0])
    amounts = max(
        abs((after[held] - rest.state[held]) - (after[into] - after[out])) / inflow
        for held, into, out in zip(case.amounts, case.into.amounts, case.out.amounts, strict=True)
    )
    m_in = mass([after[v] for v in case.into.amounts])
    m_out = mass([after[v] for v in case.out.amounts])
    crossed = (m_in * after[case.into.h], -m_out * after[case.out.h], after[case.duty])
    gained = after[case.energy] - rest.state[case.energy]
    energy = abs(gained - sum(crossed)) / sum(map(abs, crossed))
    print(f"\n{name}, {phases} phase(s): {iterations} iterations, N {amounts:.1e}, U {energy:.1e}")
    assert gained != 0.0
    assert max(amounts, energy) <= 1e-12
    assert len(case.model.signature(POINT) or ()) == phases


# -- what an operator refuses, and what it passes on ---------------------------------------------


def test_an_operator_needs_the_whole_map_and_a_positive_coefficient() -> None:
    case = _rest("C1", 1).dynamic
    problem, pairs = case.problem, _pairs(case)
    values = {pair.column: 1.0 for pair in pairs}
    psi = {pair.row: 0.0 for pair in pairs}
    with pytest.raises(ValueError, match="no|none"):
        held_operator(problem, (), {})
    with pytest.raises(ValueError, match="V1#cv~U"):
        held_operator(problem, pairs, {k: v for k, v in values.items() if k != "V1#cv~U"})
    with pytest.raises(ValueError, match="other"):
        step_operator(problem, pairs, 1.0, {**psi, "other": 0.0})
    for a in (0.0, -1.0, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="positive"):
            step_operator(problem, pairs, a, psi)
    gone = (DifferentialPair("V1.gone", pairs[0].column, "holdup", "amount"),)
    with pytest.raises(ValueError, match=r"V1\.gone"):
        held_operator(problem, gone, {pairs[0].column: 1.0})


def test_the_problem_s_optional_members_stay_optional() -> None:
    case = _rest("C1", 1).dynamic
    held = held_operator(case.problem, _pairs(case), {pair.column: 1.0 for pair in _pairs(case)})
    assert held.model is case.model
    assert held.trial_map is case.problem.trial_map
    assert getattr(held, "no_such_member", None) is None
    x = np.zeros(len(held.variable_ids))
    start = held_start(held, x, {case.energy: 3.0})
    assert start[held.variable_ids.index(case.energy)] == 3.0 and not x.any()
