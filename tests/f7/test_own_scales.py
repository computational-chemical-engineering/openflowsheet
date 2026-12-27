"""A block in its own scales (F7 rulings R4, section 1.1; tests R4-4, R4-5 and R4-11)."""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import numpy as np
import pytest
import scipy.sparse as sp

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_index import (  # type: ignore[import-not-found]  # noqa: E402
    _judged,
    dependent_blocks,
    flow_chain,
)

from openflowsheet.dynamic.index import IndexRefusedError  # noqa: E402
from openflowsheet.dynamic.own_scales import own_scales  # noqa: E402

#: Random blocks for which scipy 1.15.3's matching does not return with unrounded weights.
ENDLESS = (18, 177, 240, 348, 396, 437)


def _blocks() -> Iterator[np.ndarray]:
    yield from (flow_chain(e) for e in (1e-6, 1e-9, 1e-12, 1e-14, 1e-200))
    for times in (1.0, 1e-12):
        yield from (block for block, _ in dependent_blocks(times))


def test_every_entry_is_at_most_2_and_every_matched_one_at_least_a_half() -> None:
    """R4-5. No entry is rounded: its ratio to the one given is a power of 2."""
    for block in _blocks():
        found = own_scales(sp.csc_matrix(block))
        assert found is not None
        scaled, matched = found[0].toarray(), found[1]
        assert sorted(matched) == list(range(len(block)))
        assert np.max(np.abs(scaled)) <= 2.0
        assert np.min(np.abs(scaled[matched, np.arange(len(block))])) >= 0.5
        given = block != 0.0
        assert np.array_equal(scaled != 0.0, given)
        digits, _ = np.frexp(scaled[given])
        assert np.array_equal(digits, np.frexp(block[given])[0])


@pytest.mark.parametrize("empty", ["row", "column"])
def test_an_empty_row_or_column_has_no_matching_and_is_refused(empty: str) -> None:
    """Its entries are stored zeros, as in a state point's block. An empty row is named alone;
    without a column, rows 0 to 2 have two columns between them, and any could be left over."""
    block = np.tril(np.random.default_rng(1).uniform(0.5, 1.0, (5, 5)))
    guard = _judged(block)
    at = (2, slice(None)) if empty == "row" else (slice(None), 2)
    block[at] = 0.0
    stored = sp.csc_matrix(np.ones((5, 5)))
    stored.data[:] = block.T.ravel()
    assert stored.nnz == 25 and own_scales(stored) is None
    guard._problem.entries = block
    for check in (guard.check_algebraic, guard.check_restart):
        with pytest.raises(IndexRefusedError) as refused:
            check(np.zeros(5))
        rows = "2" if empty == "row" else "0, 1, 2"
        assert dict(refused.value.coded.params) == {"rows": rows}


@pytest.mark.parametrize("size", [9, 20, 37])
def test_a_row_of_rounding_is_refused_or_has_the_notice(size: int) -> None:
    """R4-4, the known gap: a row of which only rounding is left looks regular in its own scales.
    The fixed scales see it."""
    drawn, seen, passed = np.random.default_rng(size), 0, 0
    while seen < 20:
        block = drawn.normal(size=(size, size))
        a, b, c = block[:3]
        block[-1] = ((a + b) + c) - (a + (b + c))
        if not block[-1].any():
            continue
        seen += 1
        try:
            found = _judged(block).check_algebraic(np.zeros(size))
        except IndexRefusedError:
            continue
        passed += 1
        assert found.notice is not None, found
    print(f"\n{size} rows: {passed} of {seen} not refused, each with the notice")
    assert passed > 0


# -- R4-11: the matching ends ----------------------------------------------------------------------


def _random_block(seed: int) -> np.ndarray:
    """Its last row a rounded combination of two others, its rows and columns times 1 to 1e-12."""
    g = np.random.default_rng(seed)
    n = int(g.integers(4, 38))
    block = g.normal(size=(n, n)) * (g.random((n, n)) < 0.5) + np.diag(g.normal(size=n))
    rows, columns = 10 ** -g.uniform(0, 12, (n, 1)), 10 ** -g.uniform(0, 12, n)
    block[-1] = g.normal() * block[0] + g.normal() * block[1]
    scaled: np.ndarray = block * rows * columns
    return scaled


@pytest.mark.parametrize("seed", ENDLESS)
def test_a_block_on_which_the_matching_ran_without_end_is_refused(seed: int) -> None:
    block = _random_block(seed)
    guard = _judged(block)
    found = guard.algebraic_condition(np.zeros(len(block)))
    print(f"\n{seed}: {len(block)} rows, own {found.own_rcond_1}")
    with pytest.raises(IndexRefusedError):
        guard.check_algebraic(np.zeros(len(block)))


#: The matching alone, with weights as they come. It prints before it starts.
RAW = """
import math, sys
import numpy as np, scipy.sparse as sp
from scipy.sparse.csgraph import min_weight_full_bipartite_matching
sys.path.insert(0, {here!r})
from test_own_scales import _random_block
entries = sp.csr_matrix(_random_block({seed}))
c = np.array([-math.log2(abs(value)) for value in entries.data])
print("ready", flush=True)
weights = (c - c.min() + 1.0, entries.indices, entries.indptr)
min_weight_full_bipartite_matching(sp.csr_matrix(weights, shape=entries.shape))
"""


@pytest.mark.skipif(sys.platform != "linux", reason="it depends on the last bit of log2")
@pytest.mark.parametrize("seed", ENDLESS)
def test_with_unrounded_weights_the_matching_does_not_return(seed: int) -> None:
    """Why the weights are on a grid. If this fails, scipy's matching has changed."""
    code = RAW.format(here=str(Path(__file__).parent), seed=seed)
    with subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE) as process:
        try:
            assert process.stdout is not None and process.stdout.readline().strip() == b"ready"
            with pytest.raises(subprocess.TimeoutExpired):
                process.wait(1.5)  # the matching of such a block takes less than 1 ms
        finally:
            process.kill()
