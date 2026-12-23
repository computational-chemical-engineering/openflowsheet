"""The structural rank of a square or rectangular CSC pattern, in polynomial time. ADR 0004 D3.3.

`scipy.sparse.csgraph.structural_rank` gives the same integer, but the time of scipy 1.15.3's search
grows exponentially on some patterns: about 5.5-fold per stage of a flash-stage column, 17 s at 480
unknowns (`docs/F6_DECISIONS.md`, FINDING F6-WO8b-F1). `graph.matching` holds a matching too, but
`graph` lies above `numerics` in the layer order, and its search recurses once per column of a path.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from itertools import pairwise

import scipy.sparse as sp

#: The rows of each column.
Columns = Sequence[Sequence[int]]


def structural_rank(csc: sp.csc_matrix) -> int:
    """The size of a maximum matching of columns to rows over the **stored** entries of `csc`.

    A stored zero is an entry, as it is to scipy's function and to SuperLU: the rank is that of the
    pattern, whatever the values. A duplicate entry changes nothing.

    A greedy pass, then the phases of Hopcroft and Karp (SIAM J. Comput. 2 (1973) 225): each phase
    augments along a maximal set of disjoint shortest paths, so that the shortest path grows from
    phase to phase and at most `2 sqrt(n) + 2` phases are needed. A phase looks at each entry a
    fixed number of times: `O(sqrt(n) (n + nnz))` in all, for every pattern. No recursion.
    """
    rows = csc.indices.tolist()
    columns = [rows[begin:end] for begin, end in pairwise(csc.indptr.tolist())]
    column_of = [-1] * csc.shape[0]
    free = _greedy(columns, column_of)
    while free and (level := _levels(columns, column_of, free)) is not None:
        untried = [iter(column) for column in columns]
        free = [root for root in free if not _augment(root, untried, level, column_of)]
    return len(columns) - len(free)


def _greedy(columns: Columns, column_of: list[int]) -> list[int]:
    """Give each column its first row still free; the columns that found none."""
    free = []
    for column, rows in enumerate(columns):
        for row in rows:
            if column_of[row] < 0:
                column_of[row] = column
                break
        else:
            free.append(column)
    return free


def _levels(columns: Columns, column_of: Sequence[int], free: Sequence[int]) -> list[int] | None:
    """Each column's distance from the `free` ones along alternating paths, up to the distance at
    which a free row is met (-1 beyond it); `None` when none is met, so the matching is maximum."""
    level = [-1] * len(columns)
    frontier, depth = free, 0
    while frontier:
        for column in frontier:
            level[column] = depth
        reached = {column_of[row] for column in frontier for row in columns[column]}
        if -1 in reached:
            return level
        frontier = [column for column in reached if level[column] < 0]
        depth += 1
    return None


def _step(
    column: int, untried: Sequence[Iterator[int]], level: Sequence[int], column_of: Sequence[int]
) -> int | None:
    """The next untried row of `column` that is free or held by a column of the next level."""
    for row in untried[column]:
        mate = column_of[row]
        if mate < 0 or level[mate] == level[column] + 1:
            return row
    return None


def _augment(
    root: int, untried: Sequence[Iterator[int]], level: Sequence[int], column_of: list[int]
) -> bool:
    """Search a path from `root` to a free row, one level per step, and match along it.

    `untried` is shared by the searches of a phase: an entry that led nowhere is not tried again.
    """
    path, taken = [root], list[int]()
    while path:
        row = _step(path[-1], untried, level, column_of)
        if row is None:
            path.pop()
            del taken[-1:]
            continue
        taken.append(row)
        mate = column_of[row]
        if mate < 0:
            for column, its_row in zip(path, taken, strict=True):
                column_of[its_row] = column
            return True
        path.append(mate)
    return False
