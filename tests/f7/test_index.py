"""The index and rank checks (ADR 0066 D7 and A-6; Q5.R11): E-F7-4 at Q5.A13's registered values,
the steady start of a tank, the rule for naming free columns, and the cache by signature. Run with
`-s` for the numbers."""

from __future__ import annotations

import sys
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Final, cast

import numpy as np
import pytest
import scipy.sparse as sp

sys.path.insert(0, str(Path(__file__).resolve().parent))

from edge_states import w3  # type: ignore[import-not-found]  # noqa: E402
from probe_units import owned  # type: ignore[import-not-found]  # noqa: E402
from probes import ProbeTank, _row  # type: ignore[import-not-found]  # noqa: E402
from tank_support import VOLUME, TankCase  # type: ignore[import-not-found]  # noqa: E402
from test_probe_tank import (  # type: ignore[import-not-found]  # noqa: E402
    Rest,
    _opened,
    _rest,
    _tank,
    cases,
)

from openflowsheet.compiled import DifferentialPair  # noqa: E402
from openflowsheet.dynamic import index  # noqa: E402
from openflowsheet.dynamic.index import BlockCondition, IndexGuard, IndexRefusedError  # noqa: E402
from openflowsheet.numerics.scaling import Scaling  # noqa: E402
from openflowsheet.phase.compiled_problem import CompiledProblem  # noqa: E402


@dataclass
class Linear:
    """The part of a compiled problem the guard reads, from a Jacobian; the pattern is its nonzero
    entries. `reads` counts the calls of `pattern`."""

    row_ids: tuple[str, ...]
    variable_ids: tuple[str, ...]
    entries: np.ndarray
    scaling: Scaling
    reads: list[int] = field(default_factory=list)

    def jacobian(self, x: Any) -> sp.csc_matrix:
        return sp.csc_matrix(self.entries)

    def pattern(self) -> tuple[tuple[str, str], ...]:
        self.reads.append(1)
        found = zip(*np.nonzero(self.entries), strict=True)
        return tuple((self.row_ids[r], self.variable_ids[c]) for r, c in found)


def _linear(entries: Any, rows: Sequence[str], columns: Sequence[str]) -> Linear:
    unit = Scaling(column=dict.fromkeys(columns, 1.0), row=dict.fromkeys(rows, 1.0))
    return Linear(tuple(rows), tuple(columns), np.array(entries, dtype=np.float64), unit)


def _guard(problem: Linear, pairs: Sequence[DifferentialPair]) -> IndexGuard:
    return IndexGuard(cast(CompiledProblem, problem), pairs)


def _amount(row: str, column: str) -> DifferentialPair:
    return DifferentialPair(row, column, "holdup", "amount")


# -- E-F7-4: Q5.A13, a rigid vessel full of a liquid ----------------------------------------------

N: Final = 1000.0
V0, CP, T0, P0 = 1.8e-5, 75.0, 300.0, 1.0e5
S_T, S_P = 100.0, 1.0e5
VESSEL: Final = (
    _amount("n_hold", "N"),
    DifferentialPair("u_hold", "U", "holdup", "internal_energy"),
)


def _vessel(alpha: float, kappa: float) -> Linear:
    """The Jacobian at (T0, P0) of n_hold, u_hold (nothing crosses the wall), N v - V and
    U - N (h - P v), with v = v0 (1 + alpha (T - T0) - kappa (P - P0)), dh/dT = c_p, dh/dP =
    v - T dv/dT."""
    v_t, v_p = V0 * alpha, -V0 * kappa
    h0 = 0.0
    entries = np.zeros((4, 4))
    entries[2] = [V0, 0.0, N * v_t, N * v_p]
    entries[3] = [-(h0 - P0 * V0), 1.0, -N * (CP - P0 * v_t), -N * (-T0 * v_t - P0 * v_p)]
    scaling = Scaling(
        column={"N": N, "U": N * CP * S_T, "T": S_T, "P": S_P},
        row={"n_hold": 1.0, "u_hold": 1.0, "volume_row": N * V0, "energy_row": N * CP * S_T},
    )
    rows = ("n_hold", "u_hold", "volume_row", "energy_row")
    return Linear(rows, ("N", "U", "T", "P"), entries, scaling)


#: Q5.A13: alpha, kappa, rcond1, the limitation, the flag.
REGISTERED: Final = {
    "a": (0.0, 4.5e-10, 4.4999999514e-5, False, False),
    "b": (0.0, 3e-13, 2.999999999978e-8, False, True),
    "c": (0.0, 3e-14, 3.0e-9, True, True),
    "d": (0.0, 1e-15, 1.0e-10, True, False),
    "e": (2.1e-4, 0.0, 3.109876266e-7, False, False),
}


@pytest.mark.parametrize("case", REGISTERED)
def test_the_registered_vessels(case: str) -> None:
    alpha, kappa, expected, limited, flagged = REGISTERED[case]
    guard = _guard(_vessel(alpha, kappa), VESSEL)
    guard.check_structure(())
    found = guard.algebraic_condition(np.zeros(4))
    assert found.rcond_1 is not None
    error = abs(found.rcond_1 / expected - 1.0)
    print(f"\n({case}) rcond1 {found.rcond_1:.12e}, off by {error:.1e}")
    assert error <= 1e-9
    assert (found.near_singular, found.near_threshold) == (limited, flagged) and not found.singular
    assert (found.notice is not None) == limited
    if found.notice is not None:
        assert found.notice.code == "dae_index_near_singular"
        assert float(found.notice.params["rcond"]) == pytest.approx(expected, rel=1e-3)
    assert guard.check_algebraic(np.zeros(4)) == found  # none is refused
    if alpha == 0.0:  # the closed form
        exact = kappa * S_P / (1.0 + kappa * S_P * P0 * V0 / (CP * S_T))
        assert found.rcond_1 == pytest.approx(exact, rel=1e-9)


def test_a_vessel_of_fixed_density_is_refused() -> None:
    """(f): the volume row has no algebraic column left."""
    guard = _guard(_vessel(0.0, 0.0), VESSEL)
    with pytest.raises(IndexRefusedError) as refused:
        guard.check_structure(())
    assert refused.value.coded.code == "dae_index_unsupported"
    assert dict(refused.value.coded.params) == {"rows": "volume_row"}


def _two_that_read_one_sum(difference: float) -> tuple[Linear, list[DifferentialPair]]:
    """F7-REVIEW-A, A5: N' = -F, and two rows that both read N + T; F is in neither, so its index
    is 2. The pattern is full, as a point's block always is: `F`'s entries are stored zeros."""
    columns = ("N", "F", "T")
    rows = ("n_hold", "first", "second")
    entries = [[0.0, -1.0, 0.0], [1.0, 0.0, 1.0], [1.0, difference, 1.0]]
    problem = _linear(entries, rows, columns)
    full = tuple((row, column) for row in rows for column in columns)
    problem.pattern = lambda: full  # type: ignore[method-assign]
    return problem, [_amount("n_hold", "N")]


def test_an_exactly_singular_block_is_refused() -> None:
    """DECISION LINE08-F7-A5: the matching passes on the full pattern; the values do not."""
    problem, pairs = _two_that_read_one_sum(0.0)
    guard = _guard(problem, pairs)
    guard.check_structure(())
    assert guard.algebraic_condition(np.zeros(3)).rcond_1 is None
    for check in (guard.check_algebraic, guard.check_restart):
        with pytest.raises(IndexRefusedError) as refused:
            check(np.zeros(3))
        assert refused.value.coded.code == "dae_index_unsupported"
        assert dict(refused.value.coded.params) == {"rows": "first, second"}
        assert refused.value.from_rank


def test_a_nearly_singular_block_keeps_the_notice() -> None:
    problem, pairs = _two_that_read_one_sum(1e-9)
    found = _guard(problem, pairs).check_algebraic(np.zeros(3))
    assert found.rcond_1 is not None and 0.0 < found.rcond_1 < 1e-8
    assert found.notice is not None
    assert found.notice.code == "dae_index_near_singular"


def dependent_blocks(times: float = 1.0) -> Iterator[tuple[np.ndarray, set[int]]]:
    """40 random blocks whose last row is a rounded combination of three others, `times` it, and
    the rows that depend on each other."""
    drawn = np.random.default_rng(20261226)
    for size in (4, 9, 20, 37) * 10:
        block = drawn.uniform(-1.0, 1.0, (size, size))
        others = drawn.choice(size - 1, 3, replace=False)
        block[-1] = times * (drawn.uniform(-1.0, 1.0, 3) @ block[others])
        yield block, {size - 1, *(int(k) for k in others)}


def _judged(block: np.ndarray) -> IndexGuard:
    """The guard of a block without differential pairs, its structure checked."""
    names = [str(k) for k in range(len(block))]
    guard = _guard(_linear(block, names, names), ())
    guard.check_structure(())
    return guard


def _refused_rows(check: Callable[[np.ndarray], object], size: int) -> list[int]:
    with pytest.raises(IndexRefusedError) as refused:
        check(np.zeros(size))
    assert refused.value.coded.code == "dae_index_unsupported" and refused.value.from_rank
    return [int(row) for row in refused.value.coded.params["rows"].split(", ")]


@pytest.mark.parametrize("times", [1.0, 1e-12])
def test_a_dependent_row_is_refused_after_rounding(times: float) -> None:
    """FINDING F7-FIX-A-5: a row that is a combination of others is no longer exactly so once it is
    rounded, and most such blocks have an estimate; the smallest pivot is then only rounding. R4-2:
    also where the row is small, at t0 and at a restart."""
    estimates = []
    for block, dependent in dependent_blocks(times):
        guard, size = _judged(block), len(block)
        estimates.append(guard.algebraic_condition(np.zeros(size)).own_rcond_1)
        for check in (guard.check_algebraic, guard.check_restart):
            assert set(_refused_rows(check, size)) == dependent
    seen = [found for found in estimates if found is not None]
    print(f"\n{len(seen)} of {len(estimates)} have an estimate, at most {max(seen):.1e}")
    assert len(seen) > 5 and 0.0 < max(seen) < 1e-16


def flow_chain(e: float) -> np.ndarray:
    """R4-1: four units in a row, columns (n, h, T) of each; n_i - n_(i-1), then
    0.3 n_i + e h_i - e h_(i-1), then h_i - T_i. Lower block triangular with determinant e^4: sound
    for every flow e > 0."""
    block = np.zeros((12, 12))
    for n in range(0, 12, 3):
        block[n, n], block[n + 1, n : n + 2], block[n + 2, n + 1 : n + 3] = 1.0, [0.3, e], [1, -1]
        if n:
            block[n, n - 3], block[n + 1, n - 2] = -1.0, -e
    return block


@pytest.mark.parametrize("e", [1e-6, 1e-9, 1e-12, 1e-14, 1e-200])
def test_a_flow_with_a_temperature_difference_is_sound(e: float) -> None:
    """R4-1. The notice stays: the solves hardly determine the enthalpies."""
    guard = _judged(flow_chain(e))
    found = guard.check_algebraic(np.zeros(12))
    print(f"\n{e:.0e}: fixed {found.rcond_1}, own {found.own_rcond_1:.2e}, {found.notice}")
    assert found.own_rcond_1 is not None and 1e-2 <= found.own_rcond_1 <= 1e-1
    assert guard.check_restart(np.zeros(12)) == found.notice
    assert (found.notice is None) == (e == 1e-6)
    if e == 1e-6:
        assert found.rcond_1 == pytest.approx(5.43e-8, rel=1e-2)


def test_only_the_defect_is_named() -> None:
    """R4-3: the sound chain at a small flow beside a singular block."""
    block = np.zeros((17, 17))
    block[:12, :12] = flow_chain(1e-12)
    beside = np.random.default_rng(20261226).uniform(-1.0, 1.0, (5, 5))
    beside[-1] = 0.3 * beside[0] - 0.7 * beside[1]
    block[12:, 12:] = beside
    assert _refused_rows(_judged(block).check_algebraic, 17) == [12, 13, 16]


def test_the_limit_of_a_singular_block() -> None:
    """The estimate in the block's own scales decides, whatever the other one is."""
    at, below = BlockCondition(1e-20, 1e-15), BlockCondition(1.0, np.nextafter(1e-15, 0.0))
    assert not at.singular and at.notice is not None
    assert below.singular and below.notice is None
    assert BlockCondition(1e-20, None).singular and BlockCondition(1e-20, None).notice is None


def test_a_sound_block_without_an_estimate_in_the_fixed_scales_has_the_notice() -> None:
    notice = BlockCondition(None, 0.5).notice
    assert notice is not None and dict(notice.params) == {"rcond": "0.000e+00"}


def test_the_threshold_and_the_ends_of_its_band() -> None:
    def fixed(rcond: float | None) -> BlockCondition:
        return BlockCondition(rcond, 1.0)

    assert not fixed(1e-8).near_singular
    assert fixed(np.nextafter(1e-8, 0.0)).near_singular
    assert fixed(1.0000001e-9).near_threshold and fixed(0.9999999e-7).near_threshold
    assert not fixed(0.99e-9).near_threshold
    assert not fixed(1.01e-7).near_threshold
    assert fixed(None).near_singular and not fixed(None).near_threshold


# -- the tank ---------------------------------------------------------------------------------


class ValveTank(ProbeTank):  # type: ignore[misc]
    """The tank with its outlet flow by a valve, `flow - k p`: it depends on the contents."""

    model_id = "test.probe_tank.valve"

    def __init__(self, volume: float, k: float) -> None:
        super().__init__(volume, substream=w3.SUBSTREAM)
        self.k = k

    def rows(self, components: Sequence[str]) -> tuple[str, ...]:
        return (*super().rows(components), "valve")

    def contribute(self, decl: Any, wiring: Any, material: Any, mode: str) -> Any:
        found = super().contribute(replace(decl, rows=decl.rows[:-1]), wiring, material, mode)
        flow, pressure = (owned(decl.instance, "x", name) for name in ("flow", "p"))
        valve = _row("valve", lambda x, o, p, a: x[flow] - self.k * x[pressure], "molar_flow")
        return replace(found, rows=(*found.rows, valve))


def _with(rest: Rest, unit: ProbeTank, *pins: str) -> tuple[TankCase, np.ndarray]:
    """`unit` with the feed of `rest` and `pins` at its values, open at its state."""
    state, at = rest.state, rest.dynamic
    feed = ([state[v] for v in at.into.amounts], state[at.into.h], state[at.into.pressure])
    values = {"duty": state[at.duty], "flow": state[at.flow], "pressure": state[at.p]}
    case = TankCase(unit, feed, {name: values[name] for name in pins})
    return case, _opened(case, state)


def _guard_of(case: TankCase) -> IndexGuard:
    return IndexGuard(case.problem, case.compiled.spec.differential_map or ())


@cases
def test_the_tank_has_index_one(name: str, phases: int) -> None:
    case, x = _with(_rest(name, phases), _tank(), "duty", "flow")
    guard = _guard_of(case)
    guard.check_structure(case.model.signature("V1#cv"))
    found = guard.algebraic_condition(x)
    print(f"\n{name}, {phases} phase(s): rcond1 {found.rcond_1:.2e}")
    assert not found.near_singular


@cases
def test_a_tank_with_its_pressure_given_has_a_higher_index(name: str, phases: int) -> None:
    """Its contents' pressure follows from V, N and U; given as well, the flow must see to it."""
    case, _ = _with(_rest(name, phases), _tank(), "duty", "pressure")
    with pytest.raises(IndexRefusedError) as refused:
        _guard_of(case).check_structure(())
    assert refused.value.coded.code == "dae_index_unsupported"
    assert "V1.volume_state" in refused.value.coded.params["rows"].split(", ")


@cases
def test_a_steady_start_with_a_flow_nothing_relates_to_the_contents(name: str, phases: int) -> None:
    """A-6. A constant outlet flow equal to the feed's: any contents are steady, though the matching
    is perfect. Named are the energy held and the amount held of each component present."""
    rest = _rest(name, phases)
    case, x = _with(rest, _tank(), "duty", "flow")
    with pytest.raises(IndexRefusedError) as refused:
        _guard_of(case).check_steady_start((), x)
    assert refused.value.coded.code == "initial_state_undetermined"
    present = [v for v in case.amounts if rest.state[v] != 0.0]
    named = refused.value.coded.params["columns"].split(", ")
    print(f"\n{name}, {phases} phase(s): {named}")
    assert named == [*present, case.energy]


@cases
def test_a_steady_start_with_a_flow_that_follows_the_pressure(name: str, phases: int) -> None:
    """The same tank with a valve, or with its pressure given, has one steady state."""
    rest = _rest(name, phases)
    k = rest.state[rest.dynamic.flow] / rest.state[rest.dynamic.p]
    for unit, pins in ((ValveTank(VOLUME, k), ("duty",)), (_tank(), ("duty", "pressure"))):
        case, x = _with(rest, unit, *pins)
        found = _guard_of(case).check_steady_start((), x)
        print(f"\n{name}, {phases} phase(s), {pins}: rcond1 {found.rcond_1:.2e}")
        assert not found.near_singular
    case, x = _with(rest, ValveTank(VOLUME, k), "duty")
    _guard_of(case).check_structure(())
    assert not _guard_of(case).algebraic_condition(x).near_singular


# -- entries that are only rounding (R4 1.4) -------------------------------------------------------


def _through(entry: float, x: Sequence[float], nominal: float = 1.0) -> BlockCondition:
    """The rows y = N and N + `entry` z = 0 with N held: z is on the only matching through
    `entry`."""
    entries = [[0.0, 1.0, 0.0], [-1.0, 1.0, 0.0], [1.0, 0.0, entry]]
    problem = _linear(entries, ("balance", "same", "seen"), ("N", "y", "z"))
    problem.scaling = Scaling(column={"N": 1.0, "y": 1.0, "z": nominal}, row=problem.scaling.row)
    return _guard(problem, (_amount("balance", "N"),)).check_algebraic(np.array(x))


def test_an_entry_that_is_only_rounding_determines_nothing() -> None:
    """1e-14 of its row's terms, of which the largest is the held column's; one of 1e-12 does."""
    with pytest.raises(IndexRefusedError) as refused:
        _through(1e-14, [1.0, 1.0, 1.0])
    assert refused.value.from_rank and refused.value.coded.code == "dae_index_unsupported"
    assert refused.value.coded.params["rows"] == "seen"
    sound = _through(1e-12, [1.0, 1.0, 1.0])
    assert sound.own_rcond_1 is not None and sound.own_rcond_1 > 1e-2
    assert sound.notice is not None  # in the fixed scales it is as small as it is


def test_an_entry_counts_over_the_whole_size_of_its_column() -> None:
    """The larger of the value and the nominal; and nothing is rounding in a row without terms."""
    for x, nominal in (([1.0, 1.0, 100.0], 1.0), ([1.0, 1.0, 0.0], 100.0), ([0.0] * 3, 1.0)):
        assert not _through(1e-14, x, nominal).singular
    with pytest.raises(IndexRefusedError):
        _through(1e-14, [1.0, 1.0, 0.0])


# -- the names of free columns --------------------------------------------------------------------

ROWS: Final = ("r0", "r1", "r2", "r3", "r4")
COLUMNS: Final = ("N", "z0", "M", "z1", "z2")
#: Two free directions, (N, z0) and (M, z1), and z2 fixed.
TWO_FREE: Final = np.array(
    [
        [1.0, -2.0, 0.0, 0.0, 0.0],
        [2.0, -4.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, 1.0, 1.0, 0.0],
        [0.0, 0.0, 3.0, 3.0, 0.0],
        [0.0, 0.0, 0.0, 1.0, 5.0],
    ]
)


def _named(problem: Linear, pairs: Sequence[DifferentialPair]) -> str | None:
    with pytest.raises(IndexRefusedError) as refused:
        _guard(problem, pairs).check_steady_start((), np.zeros(len(problem.variable_ids)))
    assert refused.value.coded.code == "initial_state_undetermined"
    return refused.value.coded.params.get("columns")


def test_every_free_direction_is_named_once_and_in_order() -> None:
    held = (_amount("r0", "N"), _amount("r2", "M"))
    assert _named(_linear(TWO_FREE, ROWS, COLUMNS), held) == "N, M"
    # rows in another order, and rows scaled: the same names
    for order in ([4, 2, 0, 3, 1], [1, 3, 2, 0, 4]):
        rows = [ROWS[at] for at in order]
        assert _named(_linear(TWO_FREE[order] * 7.0, rows, COLUMNS), held) == "N, M"


def test_a_held_column_that_is_fixed_is_not_named() -> None:
    # z2 = -z1 / 5 moves with M, so as a held column it is named; N alone is free without M's part
    fixed = TWO_FREE.copy()
    fixed[3] = [0.0, 0.0, 3.0, -3.0, 0.0]
    held = (_amount("r0", "N"), _amount("r2", "M"))
    assert _named(_linear(fixed, ROWS, COLUMNS), held) == "N"


def test_without_a_held_column_all_that_move_are_named() -> None:
    fixed = TWO_FREE.copy()
    fixed[3] = [0.0, 0.0, 3.0, -3.0, 0.0]
    assert _named(_linear(fixed, ROWS, COLUMNS), (_amount("r2", "M"),)) == "N, z0"


def test_a_column_without_a_row_is_named_by_the_matching() -> None:
    lost = np.array([[1.0, 0.0, 1.0], [0.0, 0.0, 1.0], [2.0, 0.0, 0.0]])
    problem = _linear(lost, ("r0", "r1", "r2"), ("z0", "N", "z1"))
    assert _named(problem, (_amount("r0", "N"),)) == "N"


def test_above_the_dimension_cap_no_column_is_named(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(index, "SVD_DIMENSION_CAP", 4)
    assert _named(_linear(TWO_FREE, ROWS, COLUMNS), (_amount("r0", "N"),)) is None


# -- once per signature -------------------------------------------------------------------------


def test_the_matching_runs_once_per_signature(monkeypatch: pytest.MonkeyPatch) -> None:
    runs: list[int] = []
    matching = index.dulmage_mendelsohn

    def counted(rows: Any, columns: Any, incidence: Any) -> Any:
        runs.append(len(rows))
        return matching(rows, columns, incidence)

    monkeypatch.setattr(index, "dulmage_mendelsohn", counted)
    problem = _vessel(2.1e-4, 0.0)
    guard = _guard(problem, VESSEL)
    one, two = (("phase_set", "v", "L"),), (("phase_set", "v", "L", "V"),)
    for _ in range(3):
        guard.check_structure(one)
    assert (runs, len(problem.reads)) == ([2], 1)
    # the problem opens in another signature, where the volume row loses its columns
    problem.entries = _vessel(0.0, 0.0).entries
    for _ in range(3):
        with pytest.raises(IndexRefusedError):
            guard.check_structure(two)
    assert (runs, len(problem.reads)) == ([2, 2], 2)
    guard.check_structure(one)
    assert runs == [2, 2]
    # F's own matching is another one, kept beside it
    for _ in range(2):
        with pytest.raises(IndexRefusedError):
            guard.check_steady_start(one, np.zeros(4))
    assert runs == [2, 2, 4]


def test_a_problem_that_is_not_square_has_no_index() -> None:
    with pytest.raises(ValueError, match="as many rows"):
        _guard(_linear([[1.0, 2.0]], ("r",), ("a", "b")), ())
