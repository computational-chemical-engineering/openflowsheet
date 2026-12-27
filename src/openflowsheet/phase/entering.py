"""The columns of the components at zero amount in `multiphase.implicit_rows` (F7-WO2c;
`docs/derivations/F7-absent.md` sections 1 and 2).

At N_c = +0.0 the one-sided derivative exists at fixed (T, P), (P, H) and (T, V). An entering
amount is shared over the slots that hold c as s_p = W_p / sum_q W_q, W_p = n_p / phi_{p,c}, and
its column g_c of the implicit system has

    equilibrium of j, slots p and r:  (d ln phi_{p,j}/d n_c - 1/n_p) s_p - (the same of r)
    specification sum_p n_p y_p = Y:  sum_p (y_p + n_p d y_p/d n_c) s_p - dY/dN_c

and 0 in the balances. At (P, S) dT/dN_c is not finite: there c is shared and nothing else moves.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from openflowsheet.methods.phase_model import Field
from openflowsheet.phase.labels import adsorbed

__all__ = ["EnteringSlots", "entering_columns"]

type Array = NDArray[np.float64]


@dataclass(frozen=True, slots=True)
class EnteringSlots:
    """The slots of a converged set, per slot: the phase models, the components each holds as
    (slot, component), the amounts, and ln phi and the specification's property at its state."""

    models: Sequence[str]
    held: NDArray[np.bool_]
    amounts: Sequence[Array]
    fields: Sequence[tuple[Field, Field]]


def _shares(held: NDArray[np.bool_], ln_phi: Array, totals: Array) -> Array:
    """s_p by (slot, component); +0.0 in a slot that does not hold the component, and in every slot
    when none does."""
    ln_w = np.where(held, np.log(totals)[:, None] - np.where(held, ln_phi, 0.0), -np.inf)
    top = ln_w.max(axis=0)
    weights = np.exp(ln_w - np.where(np.isfinite(top), top, 0.0))
    total = weights.sum(axis=0)
    out: Array = weights / np.where(total == 0.0, 1.0, total)
    return out


def _per_slot(partials: Array, shares: Array) -> Array:
    """`partials` (slot, ..., component) times the slot's share; +0.0 where the share is, as the
    partials of a component outside a slot's support may be NaN."""
    share = shares.reshape(len(shares), *(1,) * (partials.ndim - 2), -1)
    return np.where(share == 0.0, 0.0, np.where(share == 0.0, 0.0, partials) * share)


def _columns(
    form: str, at: EnteringSlots, on: NDArray[np.bool_], shares: Array, totals: Array,
    pairs: Sequence[tuple[int, int, np.intp, int, int]], rows: int,
) -> Array:  # fmt: skip
    """g_c of every component as (row, component), but for the target's own partial."""
    column = np.zeros((rows, on.size))
    d_ln_phi = np.array([ln_phi.d_n[0, 0][on] for ln_phi, _ in at.fields])
    d_ln_f = _per_slot(d_ln_phi - 1.0 / totals[:, None, None], shares)
    for row, (p, r, j, _, _) in enumerate(pairs):
        column[row] = d_ln_f[p, j] - d_ln_f[r, j]
    if form != "TP":
        slopes = [
            y.value[0, 0] + total * y.d_n[0, 0]
            for (_, y), total in zip(at.fields, totals, strict=True)
        ]
        column[-1] = _per_slot(np.array(slopes), shares).sum(axis=0)
    return column


def entering_columns(
    form: str,
    at: EnteringSlots,
    z: Array,
    pairs: Sequence[tuple[int, int, np.intp, int, int]],
    j_theta: Array,
) -> tuple[Array, tuple[int, ...]]:
    """Write the columns of the components without amount into `j_theta`, whose rows are the
    equilibrium `pairs`, the balances and the specification's. Returns d n_{p,c}/d z_c as (slot,
    component), and the components whose column is not the derivative. Those are: all at a beta form
    or beside an adsorbed slot, and one that no slot holds or whose entries the face does not answer
    (column +0.0); and all at PS."""
    shares: Array = np.zeros((len(at.models), z.size))
    column: Array = np.zeros((len(j_theta), z.size))
    on = z > 0.0
    if form in ("TP", "PH", "PS", "TV") and all(adsorbed(m) is None for m in at.models):
        totals = np.array([n[on].sum() for n in at.amounts])
        shares = _shares(at.held, np.array([f.value[0, 0] for f, _ in at.fields]), totals)
        if form != "PS":
            column = _columns(form, at, on, shares, totals, pairs, len(j_theta))
            column += j_theta[:, : z.size]
    known = np.isfinite(column).all(axis=0) & np.isfinite(shares).all(axis=0)
    entered = known & shares.any(axis=0) & (z == 0.0)
    j_theta[:, np.flatnonzero(~on)] = np.where(entered, column, 0.0)[:, ~on]
    missed = np.flatnonzero(~on & (~entered | (form == "PS")))
    return np.where(entered, shares, 0.0), tuple(int(c) for c in missed)
