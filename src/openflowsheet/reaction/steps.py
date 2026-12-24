"""The directions of X13-spec section 2.4: the substitution step and the second-order (RAND) step.

Both keep the balances through Π (`conserved.ConservedAmounts.project`). The Newton direction solves
(2.2) for λ − λ₀ and s, λ₀ the potentials of the basis species in the largest slot: the same step,
without the rounding of B M̂⁻¹ B' λ₀ against B M̂⁻¹ μ̄. The matrix is scaled symmetrically by the
basis amounts and the slots' totals, so its condition is section 2.2's bound for an ideal phase.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from openflowsheet.methods.phase_model import Array
from openflowsheet.reaction.conserved import ConservedAmounts, log_total
from openflowsheet.reaction.state import SlotState


@dataclass(frozen=True, slots=True)
class Direction:
    """A step Δn/n = `relative` (slots, species), a slot's own part `own` (s_p), and the fall of
    G/RT per unit step length, Σ_p Δn_p · (B'λ − μ̄_p)."""

    relative: Array
    own: Array
    fall: float

    @property
    def largest(self) -> float:
        """M = max|Δn/n|."""
        return float(np.abs(self.relative).max())

    @property
    def composition(self) -> float:
        """max |Δn_ip/n_ip − s_p|."""
        return float(np.abs(self.relative - self.own[:, None]).max())

    @property
    def reach(self) -> float:
        """What limits the step: a slot's shrinking and every change of composition, not growth."""
        return max(float(-self.own.min()), self.composition)


def curvature(state: SlotState, share: float = 1.0) -> Array:
    """K_p = I + q αΦ_p q of every slot, q = √n, positive definite or not."""
    q = np.sqrt(state.n)
    k: Array = np.eye(q.shape[1]) + share * q[:, :, None] * state.slope * q[:, None, :]
    return k


def stiffness(state: SlotState, share: float = 1.0) -> Array | None:
    """`curvature`; None when some K_p has no Cholesky factor."""
    k = curvature(state, share)
    try:
        np.linalg.cholesky(k)
    except np.linalg.LinAlgError:
        return None
    return k


def weighted(state: SlotState, k: Array, share: float, r: Array) -> Array:
    """(M̂_p⁻¹ r)_i/n_i = r_i − Σ_j αΦ_ij (M̂⁻¹ r)_j for the columns of `r` (slots, species, any)."""
    q = np.sqrt(state.n)[:, :, None]
    inner = q * np.linalg.solve(k, q * r)
    out: Array = r - share * (state.slope @ inner)
    return out


def newton(
    amounts: ConservedAmounts, state: SlotState, k: Array, share: float = 1.0
) -> Direction | None:
    """The step of (2.2) with αΦ (`share`) and `k` = `stiffness(state, share)`; None if singular."""
    basis = amounts.at(log_total(state.ln))
    b, rank, slots = basis.matrix, len(basis.pivots), state.slots
    gap = state.mu - state.mu[state.largest, basis.pivots] @ b  # μ̄ − B'λ₀
    known = np.concatenate([np.broadcast_to(b.T, (slots, *b.T.shape)), gap[:, :, None]], axis=2)
    columns = weighted(state, k, share, known)
    block = b @ (state.n[:, :, None] * columns)  # (slots, E, E + 1)
    border = state.n @ b.T  # (B n_p)', (slots, E)
    system = np.zeros((rank + slots, rank + slots))
    system[:rank, :rank] = block[:, :, :rank].sum(axis=0)
    system[rank:, :rank] = border
    system[:rank, rank:] = border.T
    right = np.concatenate(
        [basis.amounts - border.sum(axis=0) + block[:, :, rank].sum(axis=0),
         (state.n * gap).sum(axis=1)]
    )  # fmt: skip
    scale = 1.0 / np.sqrt(np.concatenate([state.n.sum(axis=0)[basis.pivots], state.total]))
    try:
        found = scale * np.linalg.solve(scale[:, None] * system * scale, scale * right)
    except np.linalg.LinAlgError:
        return None
    shift, own = found[:rank], found[rank:]
    relative = own[:, None] + columns[:, :, :rank] @ shift - columns[:, :, rank]
    if not np.isfinite(relative).all():
        return None
    fall = float((state.n * relative * (shift @ b - gap)).sum())
    return Direction(relative, own, fall)


def moved(state: SlotState, step: Direction, length: float) -> Array:
    """ln n after `length` of a Newton step, before Π: a slot's own part acts on its amount as the
    factor 1 + w s_p when it grows and exp(w s_p) when it shrinks; the rest changes ln n."""
    own = length * step.own
    factor = np.where(own > 0, np.log1p(np.maximum(own, 0.0)), own)
    out: Array = state.ln + factor[:, None] + length * (step.relative - step.own[:, None])
    return out


def substitution(amounts: ConservedAmounts, state: SlotState) -> tuple[Array, float]:
    """(ln n̄, D(n)) of (2.1): the minimiser of the convex model at `state`, and its decrease. The
    inner solve starts where the basis species keep their amounts."""
    basis = amounts.at(log_total(state.ln))
    level = state.mu[state.largest, basis.pivots] @ basis.matrix
    ln = amounts.project(state.ln - state.mu + level)
    gain = float((state.n * (state.ln - ln) - state.n + np.exp(ln)).sum())
    return ln, gain


def affinity(amounts: ConservedAmounts, state: SlotState) -> float:
    """max |μ̄_ip − (B'λ)_i|, λ read from the basis species of the largest slot (stop (ii))."""
    basis = amounts.at(log_total(state.ln))
    return float(np.abs(state.mu - state.mu[state.largest, basis.pivots] @ basis.matrix).max())
