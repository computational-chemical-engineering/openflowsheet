"""The verifier's witness recheck at C > 1 (ADR 0064 D7; Q5.A3; F5-W1, DECISION F5-W1-5).

An independent implementation: it imports nothing of `openflowsheet.phase` (pinned by
`tests/f5/test_stability_cgt1.py`). Given a **fresh** phase-model evaluator (the face,
`methods.phase_model`), the reference phase (model, composition, root) and a witness
(W, model, root, claimed tm*), it re-evaluates Q5.R1's

    tm*(W) = 1 + Σ_i W_i (ln W_i + ln φ_i(W) − d_i − 1),   d_i = ln x_i + ln φ_i(x),

over the components with x_i > 0 and W_i > 0 (a zero W_i contributes its limit 0; a pure solid's
W = e_k gives tm_S = ln φ_k^S − d_k). A root of `None` is the minimum-Gibbs root at that
composition (the least Σ n_i ln φ_i over the present roots). The recheck passes iff the value is
within `TAU_RECHECK` = 1e-12 of the claim and below −τ_tm = −1e-8. Wiring it into
`verify/phase_check.py` for a C > 1 `phase_report` is F5-WO4's W4 part.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

import numpy as np
from numpy.typing import NDArray

from openflowsheet.methods.phase_model import PhaseModelEvaluator

__all__ = ["TAU_RECHECK", "WitnessRecheck", "recheck_witness"]

type Array = NDArray[np.float64]

#: Q5.A3: the verifier reproduces tm*(W) within this, absolute.
TAU_RECHECK: Final = 1e-12
_TAU_TM: Final = 1e-8


@dataclass(frozen=True, slots=True)
class WitnessRecheck:
    """The recomputed tm*(W), its distance from the claim, and the verdict."""

    tm: float
    error: float
    passed: bool


def _ln_phi(
    evaluator: PhaseModelEvaluator,
    model: str,
    temperature: float,
    pressure: float,
    n: Array,
    root: int | None,
) -> Array:
    values = evaluator.evaluate(model, np.array([temperature]), np.array([pressure]), n[None, :])
    by_root = values.ln_phi.value[:, 0, :]
    if root is None:
        gibbs = [
            float(np.sum(n[n > 0.0] * by_root[r][n > 0.0])) if values.present[r, 0] else np.inf
            for r in range(by_root.shape[0])
        ]
        root = int(np.argmin(gibbs))
    out: Array = by_root[root]
    return out


def recheck_witness(
    evaluator: PhaseModelEvaluator,
    temperature: float,
    pressure: float,
    reference: tuple[str, tuple[float, ...], int | None],
    witness: tuple[tuple[float, ...], str, int | None],
    claimed_tm: float,
) -> WitnessRecheck:
    """Recompute tm*(W) of `witness` = (W, model, root) against `reference` = (model, x, root)
    and judge it against `claimed_tm` (module docstring)."""
    ref_model, ref_x, ref_root = reference
    x = np.asarray(ref_x, dtype=float)
    x = x / x.sum()
    w_amounts, model, root = witness
    w = np.asarray(w_amounts, dtype=float)
    ln_phi_ref = _ln_phi(evaluator, ref_model, temperature, pressure, x, ref_root)
    ln_phi_w = _ln_phi(evaluator, model, temperature, pressure, w, root)
    total = 1.0
    for i in range(x.size):
        if x[i] > 0.0 and w[i] > 0.0:
            d = np.log(x[i]) + ln_phi_ref[i]
            total += w[i] * (np.log(w[i]) + ln_phi_w[i] - d - 1.0)
    tm = float(total)
    error = abs(tm - claimed_tm)
    return WitnessRecheck(tm, error, error <= TAU_RECHECK and tm < -_TAU_TM)
