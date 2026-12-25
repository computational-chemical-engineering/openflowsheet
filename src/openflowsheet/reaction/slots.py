"""Slots that appear, leave and are tested (X13-spec 2.4 steps 4 to 6, 2.6).

The stability test is F5's trial set (Wilson's K both ways on every slot, the near-pure starts once)
at the equilibrium composition. All trials run together: one property call per round answers, for
every trial, the successive substitution and a Newton point of the tangent-plane distance.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import combinations
from typing import Final

import numpy as np
from numpy.typing import NDArray

from openflowsheet.methods.phase_model import Array
from openflowsheet.phase.trials import k_values
from openflowsheet.reaction.conserved import ConservedAmounts, log_total
from openflowsheet.reaction.controls import (
    WITNESS_TM,
    Controls,
    ReactionEquilibriumNotConvergedError,
)
from openflowsheet.reaction.state import FluidValues, GibbsPoint, SlotState

#: The other species of a near-pure start (F5's trial set).
_NEAR_PURE: Final = 1e-10
#: Rounds of plain substitution before Newton points compete, and the limit of all rounds.
_PLAIN: Final = 4
_ROUNDS: Final = 200
#: A trial ends at this √W-weighted gradient; its error in tm is of second order.
_GRADIENT: Final = 1e-9
#: A trial within this of its slot, in every mole fraction and in relative volume, is the slot.
_TRIVIAL: Final = 1e-5
#: A trial within this of a witness left unopened, in every mole fraction, is that witness.
_SAME_WITNESS: Final = 1e-3
#: The largest change of ln W of a Newton point.
_TRIAL_REACH: Final = 1.0


@dataclass(slots=True)
class _Trials:
    """The running trials: ln W, the slot each is tested against (`plane`: its d_i), the values."""

    ln_w: Array
    plane: Array
    owner: NDArray[np.intp]
    fluid: FluidValues

    def gap(self) -> Array:
        """g_i = ln W_i + ln φ_i(W) − d_i, zero at a stationary point."""
        gap: Array = self.ln_w + self.fluid.ln_phi - self.plane
        return gap


@dataclass(frozen=True, slots=True)
class Witness:
    """The composition W of least tm* below the witness threshold."""

    composition: Array
    tm: float


def _opening_trials(point: GibbsPoint, state: SlotState) -> tuple[Array, NDArray[np.intp]]:
    """(ln W, owner slot) of F5's starts."""
    x = state.ln - np.log(state.total)[:, None]
    starts, owners = [], []
    assert point.evaluator is not None
    for slot in range(state.slots):
        full = point.widened(np.exp(x[slot])[None])[0]
        k, _ = k_values(point.evaluator, point.temperature, point.pressure, full)
        if k is not None:
            ln_k = np.log(k[point.species])
            starts += [x[slot] + ln_k, x[slot] - ln_k]
            owners += [slot, slot]
    m = x.shape[1]
    pure = np.full((m, m), np.log(_NEAR_PURE))
    np.fill_diagonal(pure, 0.0)
    return np.array([*starts, *pure]), np.array([*owners, *(0 for _ in range(m))], dtype=np.intp)


def _newton_points(trials: _Trials, gap: Array) -> Array:
    """ln W after one Newton step in α = 2√W per trial; the substitution point where the Hessian is
    not positive definite or the step is long."""
    root = np.exp(trials.ln_w / 2.0)
    hessian = root[:, :, None] * trials.fluid.slope * root[:, None, :]
    diagonal = np.arange(root.shape[1])
    hessian[:, diagonal, diagonal] += 1.0 + gap / 2.0
    plain: Array = trials.ln_w - gap
    values, vectors = np.linalg.eigh(hessian)
    safe = values[:, 0] > 1e-10
    projected = (vectors * (root * gap)[:, :, None]).sum(axis=1)
    delta = -(vectors @ (projected / np.where(safe[:, None], values, 1.0))[:, :, None])[:, :, 0]
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        relative = delta / (2.0 * root)  # Δ√W/√W
        usable = safe & (np.abs(relative) < _TRIAL_REACH / 2.0).all(axis=1)
        stepped = trials.ln_w + 2.0 * np.log1p(np.where(usable[:, None], relative, 0.0))
    out: Array = np.where(usable[:, None], stepped, plain)
    return out


def _distance(ln_w: Array, fluid: FluidValues, plane: Array) -> Array:
    """tm*(W) = 1 + Σ W_i (ln W_i + ln φ_i − d_i − 1)."""
    out: Array = 1.0 + (np.exp(ln_w) * (ln_w + fluid.ln_phi - plane - 1.0)).sum(axis=1)
    return out


def _take(fluid: FluidValues, index: NDArray[np.intp]) -> FluidValues:
    return FluidValues(fluid.ln_phi[index], fluid.slope[index], fluid.volume[index])


def _advance(point: GibbsPoint, trials: _Trials, gap: Array, plain: bool) -> _Trials:
    """One round: every trial at its substitution point or, where lower, at its Newton point."""
    count, substituted = len(gap), trials.ln_w - gap
    if plain:
        fluid = point.fluid(np.exp(substituted))
        return _Trials(substituted, trials.plane, trials.owner, fluid)
    both = np.concatenate([substituted, _newton_points(trials, gap)])
    fluid = point.fluid(np.exp(both))
    distance = _distance(both, fluid, np.concatenate([trials.plane, trials.plane]))
    size = np.abs(both + fluid.ln_phi - np.concatenate([trials.plane, trials.plane])).max(axis=1)
    lower = distance[count:] < distance[:count] - 1e-13
    level = np.abs(distance[count:] - distance[:count]) <= 1e-13
    pick = np.arange(count) + count * (lower | (level & (size[count:] < size[:count])))
    return _Trials(both[pick], trials.plane, trials.owner, _take(fluid, pick))


@dataclass(slots=True)
class _Lowest:
    """The lowest witness so far among the trials against `state`. A trial at a composition of
    `unopened` is none: that phase is below τ_β."""

    state: SlotState
    unopened: Sequence[Array]
    best: Witness | None = None

    def take(self, trials: _Trials, gap: Array, ended: Array) -> None:
        """The trials that `ended`."""
        for k in np.flatnonzero(ended):
            w = np.exp(trials.ln_w[k])
            w = w / w.sum()
            ln_scale = np.log(np.exp(trials.ln_w[k]).sum())
            tm = -float(np.expm1(-(w * (gap[k] - ln_scale)).sum()))
            lower = tm < (WITNESS_TM if self.best is None else self.best.tm)
            if lower and not self._known(w, trials.owner[k], trials.fluid.volume[k]):
                self.best = Witness(w, tm)

    def _known(self, w: Array, slot: int, volume: float) -> bool:
        """The trial is its own slot, or a phase left unopened."""
        state = self.state
        shift = np.abs(w - state.n[slot] / state.total[slot]).max()
        if abs(volume / state.volume[slot] - 1.0) <= _TRIVIAL and shift <= _TRIVIAL:
            return True
        return any(np.abs(w - other).max() < _SAME_WITNESS for other in self.unopened)


def find_witness(
    point: GibbsPoint, state: SlotState, unopened: Sequence[Array] = ()
) -> Witness | None:
    """The non-trivial W of least tm* over the trials when that is below −1e-9 (step 5). tm* is
    taken from its definition at the last composition, converged or not. `unopened`: the witnesses
    that do not count (`_Lowest`)."""
    ln_w, owner = _opening_trials(point, state)
    # the plane of slot p: d_i = ln x_i + ln φ_i(x), μ̄_i less the pure part
    plane = (state.mu - point.pure)[owner]
    trials = _Trials(ln_w, plane, owner, point.fluid(np.exp(ln_w)))
    lowest = _Lowest(state, unopened)
    for rounds in range(_ROUNDS + 1):
        gap = trials.gap()
        ended = (np.exp(trials.ln_w / 2.0) * np.abs(gap)).max(axis=1) <= _GRADIENT
        if rounds == _ROUNDS:
            ended[:] = True
        lowest.take(trials, gap, ended)
        if ended.all():
            break
        going = np.flatnonzero(~ended)
        trials = _Trials(
            trials.ln_w[going], trials.plane[going], trials.owner[going], _take(trials.fluid, going)
        )
        trials = _advance(point, trials, gap[going], rounds < _PLAIN)
    return lowest.best


def merged(
    state: SlotState, controls: Controls, spared: int | None = None
) -> tuple[Array, list[int | None]] | None:
    """Step 4 (a): ln n without the slots below τ_β n_tot, or with two slots of one composition
    and volume added into one, and the former place of every slot, None for the sum; None when
    nothing changes. The slot `spared` does not leave for being small."""
    keep = state.total > controls.tau_beta * state.total.sum()
    if spared is not None:
        keep[spared] = True
    if not keep.all():
        return state.ln[keep], [k for k in range(state.slots) if keep[k]]
    x = state.n / state.total[:, None]
    for i, j in combinations(range(state.slots), 2):
        near = np.abs(x[i] - x[j]).max() < controls.same_slot
        if near and abs(state.volume[i] / state.volume[j] - 1.0) < controls.same_slot:
            rest = [k for k in range(state.slots) if k not in (i, j)]
            one = log_total(state.ln[[i, j]])[None]
            return np.concatenate([one, state.ln[rest]]), [None, *rest]
    return None


def opened(point: GibbsPoint, state: SlotState, w: Array, controls: Controls) -> Array:
    """Step 6, below the limit: ln n with e W taken from the slot with the most room among those
    whose own plane W lies below, e halved until dG/de ≤ 0 and G has not risen."""
    with np.errstate(divide="ignore"):
        ln_w = np.log(w)
    present = w > 0.0
    mu = point.look(np.where(present, ln_w, -745.0)[None]).mu[0]
    below = ((mu - state.mu) * w).sum(axis=1) < 0.0
    room = np.where(below, (state.n[:, present] / w[present]).min(axis=1), 0.0)
    slot = int(np.argmax(room))
    if room[slot] <= 0.0:
        raise ReactionEquilibriumNotConvergedError("split")
    rest = np.delete(state.ln, slot, axis=0)
    amount = room[slot] / 2.0
    batch = 8  # halvings answered by one property call
    for _ in range(0, controls.halvings, batch):
        sizes = [amount * 0.5**k for k in range(batch)]
        tries = [
            np.concatenate([np.log(state.n[slot] - e * w)[None], (np.log(e) + ln_w)[None], rest])
            for e in sizes
        ]
        for split in point.looks([_finite(t) for t in tries]):
            falls = ((split.mu[1] - split.mu[0]) * w).sum() <= 0.0
            if falls and split.gibbs <= state.gibbs + state.floor:
                return split.ln
        amount = sizes[-1] / 2.0
    raise ReactionEquilibriumNotConvergedError("split")


def _finite(ln: Array) -> Array:
    """ln n with an amount that underflowed to 0 at the least double's logarithm instead of −∞."""
    out: Array = np.maximum(ln, -745.0)
    return out


def replaced(amounts: ConservedAmounts, state: SlotState, w: Array) -> Array:
    """Step 6, at the limit π = E: W enters with the amount e and the slots become (1 + e c_p) n_p,
    [B n_1 … B n_π] c = −B W, e where the first slot is empty; that slot leaves."""
    basis = amounts.at(log_total(state.ln))
    row_scale = 1.0 / state.n.sum(axis=0)[basis.pivots]
    slots = row_scale[:, None] * (basis.matrix @ state.n.T)
    try:
        c = np.linalg.solve(slots, -row_scale * (basis.matrix @ w))
    except np.linalg.LinAlgError:
        raise ReactionEquilibriumNotConvergedError("split") from None
    leaving = int(np.argmin(c))
    e = -1.0 / c[leaving]
    factor = 1.0 + e * c
    keep = (np.arange(state.slots) != leaving) & (factor > 0.0)
    with np.errstate(divide="ignore"):
        entering = _finite(np.log(e * w))
    return np.concatenate([entering[None], state.ln[keep] + np.log(factor[keep])[:, None]])
