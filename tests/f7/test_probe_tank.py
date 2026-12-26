"""ADR 0066 E-F7-2 on `probes.ProbeTank`: the dynamic residual at x' = +0.0 at the steady variant's
solution, the re-initialisation, the Jacobian and M, and the closures from an independent
calculation. `cubic.pr-v1`, one and three components present, one and two phases (the streams of
`edge_states`). Run with `-s` for the numbers."""

from __future__ import annotations

import functools
import struct
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from edge_states import POINT as FRESH  # type: ignore[import-not-found]  # noqa: E402
from edge_states import edge, mass, model, w3  # noqa: E402
from probes import ProbeSteadyTank, ProbeTank  # type: ignore[import-not-found]  # noqa: E402
from tank_support import (  # type: ignore[import-not-found]  # noqa: E402
    POINT,
    VOLUME,
    TankCase,
    connection,
    probe_units,
)

from openflowsheet.compiled import DifferentialPair  # noqa: E402
from openflowsheet.phase import multiphase as mp  # noqa: E402
from openflowsheet.units import KINDS  # noqa: E402
from openflowsheet.units_v2.holdups import unit_problem  # noqa: E402
from openflowsheet.units_v2.types import ContributionV2  # noqa: E402

#: `C5` has three components present, `C3` two (FINDING F7-WO3-1), `C1` one.
CASES: Final = [(name, phases) for name in ("C5", "C3", "C1") for phases in (1, 2)]
cases = pytest.mark.parametrize(("name", "phases"), CASES)
#: The feed is colder than the contents by this much, J/kg; the duty makes it up.
COLDER: Final = 1.0e4


def _tank(change: Any = lambda c: c) -> ProbeTank:
    return ProbeTank(VOLUME, substream=w3.SUBSTREAM, change=change)


@dataclass(frozen=True)
class Rest:
    """The steady variant's solution and the dynamic variant's state made of it: its columns
    bitwise, the contents those that fill V at the outlet's state, the flow the outlet's."""

    steady: TankCase
    x: np.ndarray
    dynamic: TankCase
    state: Mapping[str, float]
    feed: tuple[Sequence[float], float, float]
    pins: Mapping[str, float]


@functools.cache
def _rest(name: str, phases: int) -> Rest:
    *n, h, p = edge(name).at(-1e-2 if phases == 1 else 1e-1)
    feed, duty = (n, h - COLDER, p), COLDER * mass(n)
    steady = TankCase(ProbeSteadyTank(), feed, {"duty": duty, "pressure": p})
    solved = steady.solve(dict.fromkeys(steady.problem.variable_ids, 1.0))
    assert solved.outcome == "CONVERGED", solved.message
    pins = {"duty": duty, "flow": sum(n)}
    dynamic = TankCase(_tank(), feed, pins)
    state = steady.state(solved.x)
    out = [state[v] for v in dynamic.out.amounts]
    fresh = model()
    fresh.open(FRESH, (*out, state[steady.h], state[steady.p]))
    found = fresh.evaluate(FRESH, (*out, state[steady.h], state[steady.p]))
    fill = VOLUME / sum(
        sum(a) * v for a, v in zip(found.phase_amounts, found.phase_volumes, strict=False)
    )
    held = [a * fill for a in out]
    state[dynamic.flow] = sum(out)
    state |= dict(zip(dynamic.amounts, held, strict=True))
    state[dynamic.energy] = mass(held) * state[steady.h] - state[steady.p] * VOLUME
    return Rest(steady, solved.x, dynamic, state, feed, pins)


def _opened(case: TankCase, state: Mapping[str, float]) -> np.ndarray:
    x = case.vector(state)
    case.model.open(POINT, case.problem.point_inputs(POINT, x))
    return x


def _bits(value: float) -> bytes:
    return struct.pack("<d", value)


def _differing(rest: Rest, case: TankCase, state: Mapping[str, float], rate: float) -> list[str]:
    """The shared rows whose bits differ between `case` at x' = `rate` and the steady variant."""
    at = np.array([state[v] for v in rest.steady.problem.variable_ids])
    steady = dict(zip(rest.steady.problem.row_ids, rest.steady.problem.residual(at), strict=True))
    x = _opened(case, state)
    dynamic = case.dynamic_residual(x, np.full(len(x), rate))
    shared = [row for row in steady if row in dynamic]
    count = len(case.amounts)
    assert [r for r in shared if "#" not in r] == list(rest.steady.problem.row_ids)[: count + 3]
    assert len(shared) == 2 * count + 6  # and the pins of the feed and the duty
    return [row for row in shared if _bits(steady[row]) != _bits(dynamic[row])]


def _moved(rest: Rest) -> dict[str, float]:
    """The state with every column off the solution by up to 1e-3 of itself, so that no shared row
    is zero but those of absent components."""
    random = np.random.default_rng(7)
    return {v: a * (1.0 + 1e-3 * random.uniform(-1.0, 1.0)) for v, a in rest.state.items()}


# -- E-F7-2 -----------------------------------------------------------------------------------


@cases
def test_the_shared_rows_are_the_steady_variants_bit_for_bit(name: str, phases: int) -> None:
    rest = _rest(name, phases)
    assert _differing(rest, rest.dynamic, rest.state, 0.0) == []
    assert len(rest.dynamic.model.signature(POINT) or ()) == phases
    # the state is at rest: the other rows hold as well
    problem = rest.dynamic.problem
    residual = dict(
        zip(problem.row_ids, problem.residual(rest.dynamic.vector(rest.state)), strict=False)
    )
    worst = max(abs(r) / problem.row_tolerance[row] for row, r in residual.items())
    print(f"\n{name}, {phases} phase(s): 0 bits, worst row {worst:.2e} of its tolerance")
    assert worst <= 1.0
    assert _differing(rest, rest.dynamic, _moved(rest), 0.0) == []


@cases
def test_the_comparison_sees_a_bit(name: str, phases: int) -> None:
    """Controls: an accumulation of 1e-300, and a volume added and subtracted in another order."""
    rest = _rest(name, phases)
    balances = [f"V1.n_hold[{c}]" for c in w3.cubic().describe().components]
    assert set(balances) <= set(_differing(rest, rest.dynamic, rest.state, 1e-300))
    case = TankCase(_tank(_reordered), ([0.0] * 5, 0.0, 1.0), {"duty": 0.0, "flow": 0.0})
    moved = _moved(rest)
    present = {b for b, v in zip(balances, case.into.amounts, strict=True) if moved[v] != 0.0}
    found = [r for r in _differing(rest, case, moved, 0.0) if r in balances]
    assert found and set(found) <= present


def _reordered(contribution: Any) -> Any:
    """The contribution with each balance n_in - n_out as ((n_in + V/3) - n_out) - V/3. CasADi
    cancels a term added and taken off at once, so (r + V/3) - V/3 would be r itself."""

    def shifted(row: Any) -> Any:
        name = row.equation.equation_id
        if not name.startswith("n_hold["):
            return row
        into, out = (f"S{k}@{w3.SUBSTREAM}~n{name.removeprefix('n_hold')}" for k in (1, 2))

        def build(x: Any, o: Any, p: Any, a: Any) -> Any:
            third = p["V1~p[volume]"] / 3.0
            return ((x[into] + third) - x[out]) - third

        return replace(row, equation=replace(row.equation, build=build))

    return replace(contribution, rows=tuple(map(shifted, contribution.rows)))


@cases
def test_the_re_initialisation_returns_the_state(name: str, phases: int) -> None:
    """The holdups given and the rest solved: from the state itself, and from one with every other
    column moved."""
    rest = _rest(name, phases)
    case = TankCase(
        _tank(),
        (
            [rest.state[v] for v in rest.dynamic.into.amounts],
            rest.state[rest.dynamic.into.h],
            rest.state[rest.dynamic.into.pressure],
        ),
        {"duty": rest.state[rest.dynamic.duty], "flow": rest.state[rest.dynamic.flow]},
    )
    case.hold(rest.state)
    nominal = np.array([case.problem.column_nominal[v] for v in case.problem.variable_ids])
    expected = case.vector(rest.state)
    scale = np.maximum(nominal, np.abs(expected))
    for start in (rest.state, _moved(rest)):
        result = case.solve(start)
        assert result.outcome == "CONVERGED", result.message
        worst = float(np.max(np.abs(result.x - expected) / scale))
        iterations = result.counters.factorizations
        print(f"\n{name}, {phases} phase(s): {iterations} iterations, back within {worst:.2e}")
        assert worst <= 1e-9
        assert len(case.model.signature(POINT) or ()) == phases


# -- The Jacobian, M and the closures ------------------------------------------------------------


def _jacobians(case: TankCase, state: Mapping[str, float]) -> tuple[np.ndarray, np.ndarray]:
    """The Jacobian at `state` and by Richardson differences (one-sided for the amount held of an
    absent component), each row in units of its largest entry, the columns scaled by nominals."""
    x = _opened(case, state)
    problem = case.problem
    exact = problem.jacobian(x).toarray()
    differences = np.zeros_like(exact)
    scale = np.array([problem.column_nominal[v] for v in problem.variable_ids])

    def f(at: int, step: float) -> np.ndarray:
        moved = x.copy()
        moved[at] += step
        return np.array(problem.residual(moved))

    def quotient(at: int, step: float) -> np.ndarray:
        if problem.variable_ids[at] in case.amounts and x[at] == 0.0:
            found = (4.0 * f(at, step) - f(at, 2.0 * step) - 3.0 * f(at, 0.0)) / (2.0 * step)
        else:
            found = (f(at, step) - f(at, -step)) / (2.0 * step)
        return found

    for at, size in enumerate(np.maximum(np.abs(x), 1e-3 * scale)):
        step = 1e-4 * float(size)
        differences[:, at] = (4.0 * quotient(at, step / 2) - quotient(at, step)) / 3.0
    size = np.max(np.abs(exact) * scale, axis=1)[:, None]
    return exact * scale / size, differences * scale / size


def _worst(case: TankCase, state: Mapping[str, float], skipped: Sequence[str] = ()) -> float:
    exact, differences = _jacobians(case, state)
    kept = [at for at, v in enumerate(case.problem.variable_ids) if v not in skipped]
    return float(np.max(np.abs(exact - differences)[:, kept]))


@cases
def test_the_jacobian_against_differences(name: str, phases: int) -> None:
    """At the components present, and at contents with 1 % of each of the others as well."""
    rest = _rest(name, phases)
    case, state = rest.dynamic, _moved(rest)
    absent = [v for v in case.amounts if state[v] == 0.0]
    total = sum(state[v] for v in case.amounts)
    present = _worst(case, state, absent)
    every = _worst(case, state | dict.fromkeys(absent, 0.01 * total))
    print(f"\n{name}, {phases} phase(s): present {present:.2e}, every component {every:.2e}")
    assert max(present, every) <= 1e-6


@cases
def test_the_column_of_an_absent_component(name: str, phases: int) -> None:
    """F7.AB2: every column at contents without some components, those of the absent ones against
    one-sided differences. The control: with `MaterialModel.entering` off `volume_state` is wrong
    there (FINDING F7-WO2b-1)."""
    rest = _rest(name, phases)
    case, state = rest.dynamic, _moved(rest)
    worst = _worst(case, state)
    columns = [case.problem.variable_ids.index(v) for v in case.amounts if state[v] == 0.0]
    other = TankCase(_tank(), rest.feed, rest.pins)
    other.model.entering = False
    exact, differences = _jacobians(other, state)
    today = float(np.max(np.abs(exact - differences)[:, columns], initial=0.0))
    print(f"\n{name}, {phases} phase(s): every column {worst:.2e}, switch off {today:.2e}")
    assert worst <= 1e-5
    assert today > 1e-2


@cases
def test_m_is_one_on_the_map(name: str, phases: int) -> None:
    case = _rest(name, phases).dynamic
    spec = case.compiled.spec
    expected = np.zeros((len(spec.equation_ids), len(spec.variable_ids)))
    components = w3.cubic().describe().components
    for component, column in zip(components, case.amounts, strict=True):
        row = spec.equation_ids.index(f"V1.n_hold[{component}]")
        expected[row, spec.variable_ids.index(column)] = 1.0
    expected[spec.equation_ids.index("V1.u_hold"), spec.variable_ids.index("V1#cv~U")] = 1.0
    assert np.array_equal(case.mass_matrix(), expected)
    assert expected.sum() == len(components) + 1


@cases
def test_the_closures_from_a_fresh_flash(name: str, phases: int) -> None:
    """V and U = H - P V of the re-initialised contents: a new model's flash at their (N, h, P),
    then v and h of each phase from the equation of state at that phase's (T, P, n, root)."""
    rest = _rest(name, phases)
    case = rest.dynamic
    n = tuple(rest.state[v] for v in case.amounts)
    h, p = rest.state[case.h], rest.state[case.p]
    fresh = model()
    fresh.open(FRESH, (*n, h, p))
    found = fresh.evaluate(FRESH, (*n, h, p))
    assert len(found.roots) == phases
    face, t = w3.cubic().face, found.temperature
    volume = enthalpy = 0.0
    for amounts, root in zip(found.phase_amounts, found.roots, strict=True):
        volume += sum(amounts) * mp._at(face, "FLUID", t, p, np.array(amounts), root).v
        enthalpy += sum(amounts) * w3.bulk_h(t, p, amounts, root)
    closures = (
        abs(volume / VOLUME - 1.0),
        abs((enthalpy - p * VOLUME) / rest.state[case.energy] - 1.0),
    )
    print(f"\n{name}, {phases} phase(s): V {closures[0]:.1e}, U {closures[1]:.1e}")
    assert max(closures) <= 1e-10


# -- the pairs of the map (F7-REVIEW-A, A3) --------------------------------------------------------


def _columns(change: Callable[[tuple[str, ...]], tuple[str, ...]]) -> Any:
    """The tank with the columns of its `amount` pairs changed by `change`, rows as they are."""

    def changed(c: ContributionV2) -> ContributionV2:
        *amounts, energy = c.differential_pairs
        columns = change(tuple(p.column for p in amounts))
        found = [replace(p, column=vid) for p, vid in zip(amounts, columns, strict=True)]
        return replace(c, differential_pairs=(*found, energy))

    return changed


def _exchanged(vids: tuple[str, ...]) -> tuple[str, ...]:
    first, second, *others = vids
    return (second, first, *others)


def _volume(change: Callable[[tuple[str, ...]], tuple[str, ...]]) -> Any:
    def changed(c: ContributionV2) -> ContributionV2:
        (volume,) = c.holdups
        return replace(c, holdups=(replace(volume, amounts=change(volume.amounts)),))

    return changed


def _all_attributes(c: ContributionV2) -> ContributionV2:
    pairs = tuple(replace(p, holdup_kind="attribute") for p in c.differential_pairs)
    return replace(c, differential_pairs=pairs)


def _rate_of_a_pressure(c: ContributionV2) -> ContributionV2:
    """One more row, a `state_rate` in Pa/s paired with the algebraic `V1~x[p]`."""
    (pressure,) = (v.vid for v in c.owned_variables if v.quantity_kind == "pressure")
    row = replace(
        c.rows[0],
        equation=replace(c.rows[0].equation, equation_id="p_rate", accumulation="state_rate"),
        dimension=(-1, 1, -3, 0, 0, 0, 0),
    )
    pair = DifferentialPair("p_rate", pressure, "rate_state", None)
    return replace(c, rows=(*c.rows, row), differential_pairs=(*c.differential_pairs, pair))


@pytest.mark.parametrize(
    ("change", "reason", "row"),
    [
        (_columns(_exchanged), "volume_amounts", 0),
        (_volume(_exchanged), "volume_amounts", 0),
        (_all_attributes, "volume_amounts", None),
        (_rate_of_a_pressure, "column_role", "p_rate"),
        (_volume(lambda amounts: amounts[:-1]), "volume_amounts", 4),
    ],
    ids=["pairs exchanged", "amounts exchanged", "all attributes", "algebraic", "one not held"],
)
def test_a_pair_with_the_wrong_column_is_refused(
    change: Any, reason: str, row: int | str | None
) -> None:
    """Each of these has the right dimensions, so nothing else in the compiler sees it. `row` is a
    row, or the place of an amount's."""
    layouts = [connection("S1"), connection("S2")]
    unit = _tank()
    decl = unit.declare(replace(probe_units.binding("V1", *layouts), parameters={}, mode="dynamic"))
    contribution = unit.contribute(decl, probe_units.wiring(*layouts), None, "dynamic")
    assert unit_problem(decl, contribution, KINDS) is None
    named = contribution.differential_pairs[row].row if isinstance(row, int) else row
    found = unit_problem(decl, change(contribution), KINDS)
    assert found is not None and found.code == "differential_map_invalid"
    params = {"reason": reason, "instance": "V1", "row": named}
    assert dict(found.params) == {k: v for k, v in params.items() if v is not None}
