"""`numerics.transversal.structural_rank` (LINE07 F6-WO8c, ADR 0004 D3.3): the size of a maximum
matching over the stored pattern, by brute force, by construction and against scipy's, whose time is
exponential on E-F6-15's column (FINDING F6-WO8b-F1)."""

from __future__ import annotations

import math
import sys
from collections.abc import Iterable
from itertools import permutations, product
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest
import scipy.sparse as sp
from scipy.sparse import csgraph

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts")]

import f6_scaling as scaling  # noqa: E402

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.numerics import linear, transversal  # noqa: E402
from openflowsheet.numerics.linear import StructurallySingularError, factorize  # noqa: E402
from openflowsheet.numerics.transversal import structural_rank  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402


def _csc(columns: list[list[int]], rows: int, value: float = 1.0) -> sp.csc_matrix:
    """The pattern of `columns`' row lists, every stored entry `value`."""
    indices = [row for column in columns for row in column]
    starts = np.cumsum([0, *map(len, columns)])
    return sp.csc_matrix((np.full(len(indices), value), indices, starts), (rows, len(columns)))


def _chains(lengths: Iterable[int]) -> sp.csc_matrix:
    """Independent cycles: the greedy pass leaves the last column of each without a row, and its
    one augmenting path passes every column of the cycle. Structurally nonsingular."""
    columns: list[list[int]] = []
    for length in lengths:
        first = len(columns)
        columns += [[first + k, first + k + 1] for k in range(length - 1)] + [[first]]
    return _csc(columns, len(columns))


def test_every_three_by_three_pattern_by_brute_force() -> None:
    for bits in product((False, True), repeat=9):
        stored = np.array(bits).reshape(3, 3)
        best = max(sum(stored[p[j], j] for j in range(3)) for p in permutations(range(3)))
        assert structural_rank(sp.csc_matrix(stored.astype(float))) == best, bits


def test_the_rank_is_scipys_on_random_patterns() -> None:
    generator = np.random.default_rng(65)
    deficient = 0
    for seed in range(1500):
        size = int(generator.integers(1, 41))
        density = min(1.0, float(generator.uniform(0.0, 6.0)) / size)
        matrix = sp.random(size, size, density, format="csc", random_state=seed)
        matrix.data[::3] = 0.0  # stored zeros
        rank = structural_rank(matrix)
        assert rank == csgraph.structural_rank(matrix), seed
        deficient += rank < size
    assert 300 < deficient < 1200


@pytest.mark.parametrize(
    ("columns", "rows", "rank"),
    [
        ([], 0, 0),
        ([[]], 1, 0),
        ([[0]], 1, 1),
        ([[0, 1], [], [1, 2]], 3, 2),  # an empty column
        ([[0, 2], [0], [2]], 3, 2),  # an empty row
        ([[0, 0], [0]], 2, 1),  # a duplicate entry is one entry
        ([[0, 1, 2]] * 3 + [[3]] * 3, 6, 4),  # a full block and three columns on one row
        ([[0], [0, 1]], 5, 2),  # more rows than columns
        ([[0], [0], [0, 1]], 2, 2),  # more columns than rows
    ],
)
def test_the_rank_of_a_known_pattern(columns: list[list[int]], rows: int, rank: int) -> None:
    assert structural_rank(_csc(columns, rows)) == rank


def test_a_stored_zero_is_an_entry_as_it_is_to_scipy() -> None:
    zeros = _csc([[0], [1]], 2, value=0.0)
    assert zeros.nnz == 2
    assert structural_rank(zeros) == csgraph.structural_rank(zeros) == 2
    with pytest.raises(RuntimeError, match="exactly singular") as refused:
        factorize(zeros)  # past the structural check: SuperLU's own refusal
    assert not isinstance(refused.value, StructurallySingularError)


def test_superlu_never_sees_a_deficient_pattern(monkeypatch: pytest.MonkeyPatch) -> None:
    def reached(*_: Any, **__: Any) -> Any:
        raise AssertionError("SuperLU saw a structurally singular pattern")

    monkeypatch.setattr(linear, "splu", reached)
    with pytest.raises(StructurallySingularError, match=r"^structurally singular: rank 2 of 3$"):
        factorize(_csc([[0, 1, 2], [0], [0]], 3))


def test_the_greedy_pass_alone_is_caught(monkeypatch: pytest.MonkeyPatch) -> None:
    chains = _chains([2, 3, 50])
    assert structural_rank(chains) == 55
    monkeypatch.setattr(transversal, "_levels", lambda *_: None)
    assert structural_rank(chains) == 52


@pytest.mark.parametrize("lengths", [[10_000], range(1, 141)], ids=["one-chain", "many-lengths"])
def test_long_chains_stay_within_the_bound_on_phases(
    lengths: Iterable[int], monkeypatch: pytest.MonkeyPatch
) -> None:
    """1e4 columns: one path through all of them, and a different shortest path in every phase."""
    chains = _chains(lengths)
    phases = 0
    levels = transversal._levels

    def counted(*args: Any) -> Any:
        nonlocal phases
        phases += 1
        return levels(*args)

    monkeypatch.setattr(transversal, "_levels", counted)
    assert structural_rank(chains) == chains.shape[0]
    assert 1 <= phases <= 2 * math.sqrt(chains.shape[0]) + 2


class _Reached(Exception):  # noqa: N818 - not an error: the run is stopped at its first Jacobian
    pass


@pytest.mark.parametrize("stages", [5, 10])
def test_the_columns_first_jacobian(stages: int, monkeypatch: pytest.MonkeyPatch) -> None:
    def reached(csc: sp.csc_matrix) -> Any:
        raise _Reached(csc)

    monkeypatch.setattr(linear, "factorize", reached)
    document, library = scaling.column(stages)
    with pytest.raises(_Reached) as found:
        route.run_v2_compiled(document, scaling.stack(library), F6_COMPILED_V1)
    jacobian = found.value.args[0]
    assert structural_rank(jacobian) == csgraph.structural_rank(jacobian) == jacobian.shape[0]
