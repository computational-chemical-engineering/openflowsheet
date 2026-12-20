"""Michelsen's multiphase Rachford-Rice of `phase.multiphase` (moved verbatim, CH07-M1): the
phase fractions of a fixed set of slots, its stop test and its pass directions. The method is
multiphase's docstring section "Equilibrium at a fixed set" (successive substitution) and
`_rachford_rice`'s own docstring; multiphase imports `_rachford_rice` (`_substitution`) and
`_RRNotConvergedError` (`solve_set`'s steps) from here."""

from __future__ import annotations

import math

import numpy as np
from numpy.typing import NDArray

from openflowsheet.methods.phase_model import Array


def _rachford_rice(ln_phi: Array, z: Array) -> Array:
    """Michelsen's multiphase phase fractions: β ≥ 0 minimising F = Σβ_p − Σ_i z_i ln E_i,
    E_i = Σ_p β_p / φ_{p,i} (`ln_phi` (π, S), `z` (S,), S the components with z_i > 0). F is
    convex, and strictly so for π ≤ S distinct slots: the minimiser is unique. Its KKT
    conditions are on g_p = 1 − r_p, r_p = Σ_i x_{p,i} the slot's composition sum: g_p = 0 where
    β_p > 0, g_p ≥ 0 where β_p = 0.

    **Converged** (codex RR-1 Q1) is the scaled projected KKT test `_rr_kkt`, at finite β with
    E > 0: v_p = |g_p| where β_p > 0, max(0, −g_p) where β_p = 0, every v_p ≤ τ r_p, τ =
    2(π+S)ε; nothing below τ is resolved by binary64 (X08 design round 4). It is the only way
    out with a β: every exit (the gradient stop, no direction, an exhausted line search, a
    repeated iterate, the pass cap) applies it, and an exit that fails it raises
    `_RRNotConvergedError`, never a β (the gradient stop takes another pass instead). The gate
    3(π+S)εr of the tests is empirical, not implied by the algorithm (X08-WO2c2: max 2.26 in
    units of (π+S)εr, 0 exceptions in 62412 calls).

    Each pass takes `_rr_direction`'s step, (N), (Fl) or (C), on the free fractions F (β_p > 0,
    or β_p = 0 with g_p < 0). A flat step (Fl) is cut at the first slot to reach zero. A trial is
    backtracked until feasible and F(trial) ≤ F(β), or its directional derivative along the
    step is ≤ 0 (F's rounding is ε|F|, its slope's is ε|s|r), at most 60 halvings; at most 500
    passes. For π > S the Hessian is singular (rank ≤ S) and F is linear along its null space;
    the controller reaches that case (F5: three FLUID slots on a two-component support, RR1-Q1),
    and there the flat pass goes first where lstsq truncated (codex RR1-Q a, `_rr_direction`)."""
    pi, components = ln_phi.shape
    tau = 2.0 * (pi + components) * float(np.finfo(float).eps)
    a = np.exp(-ln_phi - np.max(-ln_phi, axis=0))  # (π, S), 1/φ scaled per component
    beta: Array = np.full(pi, float(z.sum()) / pi)
    value = _rr_objective(beta, a, z)
    seen = {beta.tobytes()}
    for _ in range(500):
        e = beta @ a
        r = a @ (z / e)
        g = 1.0 - r
        free = np.flatnonzero((beta > 0.0) | (g < 0.0))
        if free.size == 0 or float(np.max(np.abs(g[free]))) <= 1e-15:
            if _rr_kkt(beta, a, z, tau)[0]:
                return beta
        h = (a * (z / e**2)) @ a.T
        direction = _rr_direction(beta, g, r, h, free, tau, flat_first=pi > components)
        if direction is None:
            return _rr_final(beta, a, z, tau, "no direction")
        step, flat = direction
        limit, blocking = _rr_limit(beta, step, free, flat)
        trial = _rr_search(beta, step, limit, blocking, a, z, value)
        if trial is None:
            return _rr_final(beta, a, z, tau, "line search exhausted")
        beta, value = trial, _rr_objective(trial, a, z)
        if beta.tobytes() in seen:  # the passes are a function of β: a repeat is a cycle
            return _rr_final(beta, a, z, tau, "repeated iterate")
        seen.add(beta.tobytes())
    return _rr_final(beta, a, z, tau, "500 passes")


def _rr_objective(beta: Array, a: Array, z: Array) -> float:
    """`_rachford_rice`'s F at β (`a` the scaled 1/φ)."""
    return float(beta.sum() - z @ np.log(beta @ a))


def _rr_refused(reason: str, beta: Array, a: Array, z: Array, tau: float) -> _RRNotConvergedError:
    """The refusal of an exit without the stop test, with the worst KKT residual at β."""
    return _RRNotConvergedError(reason, _rr_kkt(beta, a, z, tau)[1])


def _rr_final(beta: Array, a: Array, z: Array, tau: float, reason: str) -> Array:
    """An exit of `_rachford_rice` (`reason`): β where the stop test `_rr_kkt` holds, else
    `_RRNotConvergedError`."""
    if _rr_kkt(beta, a, z, tau)[0]:
        return beta
    raise _rr_refused(reason, beta, a, z, tau)


def _rr_limit(beta: Array, step: Array, free: NDArray[np.intp], flat: bool) -> tuple[float, int]:
    """The pass's step limit and the slot it brings to zero (−1 for none): a flat step is cut at
    the first slot to reach zero (1 where none does), a Newton step at the first free slot it
    would take to or below zero."""
    if flat:
        limit, blocking = math.inf, -1
        for k in np.flatnonzero(step < 0.0):
            if -beta[k] / step[k] < limit:
                limit, blocking = -beta[k] / step[k], int(k)
        if limit == math.inf:
            limit = 1.0
        return limit, blocking
    limit, blocking = 1.0, -1
    for k in free:
        if step[k] < 0.0 and beta[k] + step[k] <= 0.0:
            if -beta[k] / step[k] < limit:
                limit, blocking = -beta[k] / step[k], int(k)
    return limit, blocking


def _rr_search(
    beta: Array, step: Array, limit: float, blocking: int, a: Array, z: Array, value: float
) -> Array | None:
    """The pass's backtracking line search from `limit`: the accepted trial, or None after 60
    halvings."""
    lam = limit
    for _ in range(60):
        trial: Array = np.maximum(beta + lam * step, 0.0)
        if lam == limit and blocking >= 0:
            trial[blocking] = 0.0
        e_trial = trial @ a
        if np.all(e_trial > 0.0) and (
            _rr_objective(trial, a, z) <= value or float((1.0 - a @ (z / e_trial)) @ step) <= 0.0
        ):
            return trial
        lam *= 0.5
    return None


def _rr_kkt(beta: Array, a: Array, z: Array, tau: float) -> tuple[bool, float]:
    """`_rachford_rice`'s stop test (codex RR-1 Q1) at β: whether every v_p ≤ τ r_p, and the
    worst v_p / r_p. Not met, worst inf, where β is not finite and ≥ 0 or E or r is not finite
    with E > 0 (codex RR-REV-1: z/E can overflow); v_p = r_p = 0 is no violation."""
    if not (np.all(np.isfinite(beta)) and np.all(beta >= 0.0)):
        return False, math.inf
    e = beta @ a
    if not (np.all(np.isfinite(e)) and np.all(e > 0.0)):
        return False, math.inf
    with np.errstate(over="ignore"):
        r = a @ (z / e)
    if not np.all(np.isfinite(r)):
        return False, math.inf
    g = 1.0 - r
    v = np.where(beta > 0.0, np.abs(g), np.maximum(-g, 0.0))
    with np.errstate(divide="ignore", invalid="ignore"):
        worst = float(np.max(np.where(v == 0.0, 0.0, v / r)))
    return bool(np.all(v <= tau * r)), worst


class _RRNotConvergedError(Exception):
    """`_rachford_rice` exited without its stop test (`reason`); `residual` is the worst
    v_p / r_p at the last β. The callers route it as a failed substitution (codex RR1-Q b): a
    FlashError, never a β and never a removal."""

    def __init__(self, reason: str, residual: float) -> None:
        super().__init__(f"{reason}, KKT residual {residual!r}")
        self.reason = reason
        self.residual = residual


def _rr_direction(
    beta: Array,
    g: Array,
    r: Array,
    h: Array,
    free: NDArray[np.intp],
    tau: float,
    *,
    flat_first: bool = False,
) -> tuple[Array, bool] | None:
    """One pass's direction of `_rachford_rice` at β (gradient g = 1 − r, Hessian h, free slots
    `free`, τ = 2(π+S)ε): `(step, flat)`, or None where none of (N), (Fl), (C) applies (no
    direction; the caller applies the KKT test `_rr_kkt`, X08-CID ruling 1, codex RR-1 Q1).

    The least-squares Newton step on the free fractions F (β_p > 0, or β_p = 0 with g_p < 0),
    Jacobi-scaled (D = diag(h)^-1/2, so rcond sees collinearity and not the slots' scale
    spread). **Hold:** a slot at zero whose Newton component points out is dropped from F and the
    step re-solved without it. With q = h_FF s_F and ρ = g_F + q the pass is (N) a Newton pass
    where q exceeds τ r (the gradient when the step is no descent), (Fl) a flat pass along the
    directions lstsq truncated, where ρ exceeds τ r and F is linear to rounding (unbounded step,
    `flat` true), or (C) a coordinate step into the held slot of most negative g_p/r_p beyond
    τ r_p; none applies: no direction. **π > S** (`flat_first`, codex RR1-Q a narrowed by
    RR-REV-1): where the final (post-hold) lstsq truncated (its rank below |F|) and ρ exceeds
    τ r, the flat pass −ρ/d goes first only if no component points out at a zero β (clipping
    would take it out of h's null space) and it is a nonzero descent (g·s < 0); otherwise the
    order above. For π ≤ S the order above is unchanged."""
    pi = beta.size
    diagonal = np.diag(h)
    d = np.where(diagonal > 0.0, diagonal, 1.0)
    on = free
    step, rank = _rr_newton(h, d, g, on)
    out = (beta[on] == 0.0) & (step[on] < 0.0)
    while out.any():  # hold: at most π re-solves
        on = on[~out]
        step, rank = _rr_newton(h, d, g, on)
        out = (beta[on] == 0.0) & (step[on] < 0.0)
    q = h[np.ix_(on, on)] @ step[on]
    rho = g[on] + q
    bound = tau * r[on]
    if flat_first and rank < on.size and np.any(np.abs(rho) > bound):
        first = np.zeros(pi)
        first[on] = -rho / d[on]
        if not np.any((beta == 0.0) & (first < 0.0)) and (
            np.any(first != 0.0) and float(g @ first) < 0.0
        ):
            return first, True
    flat = False
    if np.any(np.abs(q) > bound):  # (N)
        if float(g @ step) >= 0.0:
            step = np.zeros(pi)
            step[free] = -g[free]
    else:
        step = np.zeros(pi)
        if np.any(np.abs(rho) > bound):  # (Fl)
            step[on] = -rho / d[on]
            step[(beta == 0.0) & (step < 0.0)] = 0.0
            flat = bool(np.any(step != 0.0))
        if not flat:  # (C)
            held = np.setdiff1d(free, on)
            held = held[(beta[held] == 0.0) & (g[held] < -tau * r[held])]
            if held.size == 0:
                return None  # no direction: the caller applies the KKT test
            k = int(held[np.argmin(g[held] / r[held])])
            step[k] = -g[k] / h[k, k]
    return step, flat


def _rr_newton(h: Array, d: Array, g: Array, on: NDArray[np.intp]) -> tuple[Array, int]:
    """The Jacobi-scaled least-squares Newton step of `_rachford_rice` on the slots `on`, 0
    elsewhere (D_pp = d_p^-1/2, d_p = h_pp or 1 where h_pp ≤ 0; rcond 1e-14), and the rank
    lstsq used (0 where `on` is empty)."""
    step = np.zeros(g.size)
    if not on.size:
        return step, 0
    scale = 1.0 / np.sqrt(d[on])
    scaled = h[np.ix_(on, on)] * np.outer(scale, scale)
    solution, _, rank, _ = np.linalg.lstsq(scaled, -g[on] * scale, rcond=1e-14)
    step[on] = scale * solution
    return step, int(rank)
