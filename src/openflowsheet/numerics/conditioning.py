"""How well conditioned a square matrix is: the estimate of `rcond_1` that the verifier's regularity
screen and the index check of a run in time both read (K04 plan section 6.3, TX-design 14.3)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import LinearOperator, onenormest

from openflowsheet.numerics.linear import factorize

#: §7.2. Six orders above the Jacobian's own entry error (~n eps, measured 5.3e-15 against
#: closed forms), so nonsingularity is decided rather than guessed; and `kappa <= 1e8` keeps a
#: sensitivity computed from this Jacobian within 1e-6 relative of exact.
TAU_ILL: Final = 1e-8
#: §7.2. Above this the dense SVD is not attempted and the status is `INCONCLUSIVE`, retained.
SVD_DIMENSION_CAP: Final = 2000
#: T06 spec §8.1 (ADR 0014 D4; register R-069): numpy's legacy global generator is seeded with
#: this around each `onenormest` call, so the estimate is a function of the matrix alone.
ONENORMEST_SEED: Final = 20260925


def inverse_one_norm_estimate(operator: LinearOperator) -> float:
    """Plan §6.3's `onenormest` (`t = 2`) of `operator`, with numpy's legacy global generator
    saved, seeded with `ONENORMEST_SEED` and restored (T06 spec §8.1).

    scipy draws the estimator's random starting columns from `np.random` with no generator
    argument, so unguarded the estimate — and `rcond₁` and `b` with it — depended on whatever the
    caller had drawn before (M5: C2's `b` took two values over 20 global seeds, C3's three), and
    the call moved the caller's stream. The recipe, the method string, the thresholds and the
    statuses are unchanged; only which of the estimator's answers is returned is now fixed."""
    saved = np.random.get_state()
    try:
        np.random.seed(ONENORMEST_SEED)
        return float(onenormest(operator))
    finally:
        np.random.set_state(saved)


def one_norm(matrix: sp.csc_matrix) -> float:
    return float(abs(matrix).sum(axis=0).max()) if matrix.nnz else 0.0


@dataclass(frozen=True, slots=True)
class Conditioning:
    inverse_one_norm: float
    rcond_1: float | None
    #: The smallest over the largest diagonal entry of U; `None` when all are 0.
    u_diagonal_ratio: float | None


def conditioning(matrix: sp.csc_matrix) -> Conditioning | None:
    """`None` when the factorization finds the square `matrix` exactly singular."""
    try:
        factorization = factorize(matrix)
    except RuntimeError:
        return None

    diagonal = np.abs(factorization.U.diagonal())
    smallest = float(np.min(diagonal)) if diagonal.size else 0.0
    largest = float(np.max(diagonal)) if diagonal.size else 0.0
    ratio = (smallest / largest) if largest > 0.0 else None

    operator = LinearOperator(
        matrix.shape,
        matvec=lambda b: factorization.solve(b),
        rmatvec=lambda b: factorization.solve(b, trans="T"),
        dtype=np.float64,
    )
    estimate = inverse_one_norm_estimate(operator)
    known = np.isfinite(estimate) and estimate != 0.0
    rcond = 1.0 / (one_norm(matrix) * estimate) if known else None
    return Conditioning(estimate, rcond, ratio)
