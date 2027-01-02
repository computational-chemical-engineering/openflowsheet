"""The released set of K03 §5.3 (R-064, R-786): the components on their bounds whose exact Newton
step is zero. Read by the Newton core (`newton._release_step`) and by the step corrector of the
dynamic route (`dynamic.corrector`)."""

from __future__ import annotations

from collections import deque
from collections.abc import Sequence

import numpy as np
import numpy.typing as npt
import scipy.sparse as sp
from scipy.sparse.csgraph import maximum_bipartite_matching

__all__ = ["released_set"]


def released_set(
    x: npt.NDArray[np.float64],
    opening: npt.NDArray[np.float64],
    lower: npt.NDArray[np.float64],
    residual: Sequence[float],
    jacobian: sp.csc_matrix,
) -> tuple[int, ...]:
    """§5.3 as amended (T05b ruling Q-S11 (b), R-064): the largest released set `Z*`, as indices.

    `Z₀` are the components exactly on a finite lower bound at the attempt's `opening` and at `x`.
    A set `Z ⊆ Z₀` is released when the rows closed on it — `F_r(x) == 0.0` exactly and every
    nonzero `J_{r,c}(x)` in a column of `Z` — number exactly `|Z|`; with `J` nonsingular the exact
    step on `Z` is then zero. The union of released sets is released, so `Z*` is unique. Found by
    a maximum matching of the closed rows into `Z₀`: a column is outside `Z*` exactly when an
    unmatched column is reachable from it through its matched row's support (the Dulmage–Mendelsohn
    over-determined part). The count is re-checked on the answer; a set that fails it (a singular
    `J`, which the factorization has just excluded) releases nothing.

    The matching is SciPy's iterative Hopcroft–Karp and the reachable set a worklist (R-786,
    replacing R-064's recursive augmenting search): no recursion at any `|Z₀|`, and the identical
    result, since the reachable set is the columns some maximum matching leaves uncovered
    (Gallai–Edmonds), whichever maximum matching is found."""
    on_bound = np.isfinite(lower) & (x == lower) & (opening == lower)
    if not on_bound.any():
        return ()
    rows = sp.csr_matrix(jacobian)
    m = rows.shape[0]
    kept = rows.data != 0.0
    row_of = np.repeat(np.arange(m), np.diff(rows.indptr))
    n_kept = np.bincount(row_of[kept], minlength=m)
    n_in = np.bincount(row_of[kept & on_bound[rows.indices]], minlength=m)
    closed = (np.asarray(residual, dtype=np.float64) == 0.0) & (n_kept > 0) & (n_in == n_kept)
    if not closed.any():
        return ()
    z0 = np.flatnonzero(on_bound)
    local = np.full(on_bound.shape[0], -1, dtype=np.int64)
    local[z0] = np.arange(z0.size)
    crow = np.full(m, -1, dtype=np.int64)
    closed_rows = np.flatnonzero(closed)
    crow[closed_rows] = np.arange(closed_rows.size)
    entries = kept & closed[row_of]
    incidence = sp.csr_matrix(
        (
            np.ones(int(entries.sum())),
            (crow[row_of[entries]], local[rows.indices[entries]]),
        ),
        shape=(closed_rows.size, z0.size),
    )
    incidence.sum_duplicates()  # data 1.0: duplicates add, never cancel
    match = maximum_bipartite_matching(incidence, perm_type="column")  # row -> column, or -1
    row_of_col = np.full(z0.size, -1, dtype=np.int64)
    row_of_col[match[match >= 0]] = np.flatnonzero(match >= 0)
    outside = row_of_col < 0
    by_column = incidence.tocsc()
    worklist = deque(int(column) for column in np.flatnonzero(outside))
    while worklist:
        column = worklist.popleft()
        for row in by_column.indices[by_column.indptr[column] : by_column.indptr[column + 1]]:
            other = int(match[row])
            if other >= 0 and not outside[other]:
                outside[other] = True
                worklist.append(other)
    released = ~outside
    if not released.any():
        return ()
    entry_rows = np.repeat(np.arange(incidence.shape[0]), np.diff(incidence.indptr))
    touches_outside = np.bincount(
        entry_rows[outside[incidence.indices]], minlength=incidence.shape[0]
    )
    count = int(np.count_nonzero(touches_outside == 0))
    if count != int(released.sum()):
        return ()
    return tuple(int(index) for index in z0[released])
