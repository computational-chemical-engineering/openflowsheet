"""A square block in scales of its own (F7 rulings R4, section 1.1), in which only a block that is
singular, exactly or up to rounding, has a small reciprocal condition number.

In the fixed scales of a problem the rows and columns of a stream that hardly flows are as small as
the flow, and a sound block looks singular there. Here the entries c_ij = -log2|B_ij| are weights
for a perfect matching of the smallest sum, that is of the largest product. The duals u, v of that
matching satisfy u_i + v_j <= c_ij, with equality on it. So every entry times 2^(u_i + v_j) is at
most 1 in modulus and every matched one is 1. With the exponents rounded to integers these are 2
and 1/2, and no digit of an entry changes: a singular block stays singular.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import maximum_bipartite_matching, min_weight_full_bipartite_matching

if TYPE_CHECKING:
    import numpy.typing as npt

__all__ = ["own_scales"]

#: The weights are multiples of 1 / this. With unrounded ones scipy 1.15.3's matching does not
#: return for some blocks; on the grid its sums, and those of the duals, are exact.
_GRID: Final = 2.0**20
#: A dual that falls by no more than this has settled (R4 1.1; on the grid it then does not fall).
_SETTLED: Final = 1e-9


def own_scales(block: sp.csc_matrix) -> tuple[sp.csc_matrix, npt.NDArray[np.intp]] | None:
    """`block`, whose entries are finite, in its own scales, and the row matched to each column;
    `None` where no perfect matching of its nonzero entries exists: it is singular."""
    entries = sp.csr_matrix(block, copy=True)
    entries.eliminate_zeros()
    size = entries.shape[0]
    if np.any(maximum_bipartite_matching(entries, perm_type="column") < 0):
        return None
    weights = np.rint(-np.log2(np.abs(entries.data)) * _GRID) / _GRID
    pattern = entries.indices, entries.indptr
    # A weight of 0 is no entry to scipy, hence the 1.
    positive = sp.csr_matrix((weights - weights.min() + 1.0, *pattern), shape=entries.shape)
    rows, columns = min_weight_full_bipartite_matching(positive)
    matched = np.empty(size, dtype=np.intp)
    matched[columns] = rows
    of_match = np.empty(size)
    of_row = np.repeat(np.arange(size), np.diff(entries.indptr))
    on_it = matched[entries.indices] == of_row
    of_match[entries.indices[on_it]] = weights[on_it]

    slack = weights - of_match[entries.indices]
    u = np.zeros(size)
    for _ in range(size):
        reached = np.minimum.reduceat(u[matched[entries.indices]] + slack, entries.indptr[:-1])
        fell = u - np.minimum(u, reached)
        u -= fell
        if fell.max() <= _SETTLED:
            break
    else:
        raise ArithmeticError("the matching is not one of the smallest sum")
    v = of_match - u[matched]
    exponents = np.rint(u)[of_row] + np.rint(v)[entries.indices]
    scaled = np.ldexp(entries.data, exponents.astype(np.intc))
    return sp.csc_matrix(sp.csr_matrix((scaled, *pattern), shape=entries.shape)), matched
