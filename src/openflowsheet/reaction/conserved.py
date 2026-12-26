"""The conserved amounts of one point, B n = b, and the inner solve Π (X13-spec 2.2, 2.4).

B is the reduced row echelon form of the conserved rows over S+ with the pivots (the basis species)
taken in the order of decreasing current amount; b is computed exactly from the feed's doubles and
rounded once. Species are indexed by their position in S+ throughout; the working variable is
ln n, so a trace never underflows.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

import numpy as np
from numpy.typing import NDArray

from openflowsheet.reaction.controls import Controls, ReactionEquilibriumNotConvergedError
from openflowsheet.reaction.structure import ReactingSystem, Row, Rows, echelon, reachable

type Array = NDArray[np.float64]

#: The largest ln(b_e/N_e) that is formed as it stands (section 2.4, *Underflow*).
_LARGEST_LIFT = 600.0


@dataclass(frozen=True, slots=True)
class Basis:
    """B and b for one choice of basis species (`pivots`), as doubles."""

    matrix: Array
    amounts: Array
    pivots: NDArray[np.intp]
    outside: NDArray[np.bool_]  # B_ei ≠ 0


def log_total(ln: Array) -> Array:
    """ln Σ_p n_ip per species, from ln n of shape (slots, species), without underflow."""
    top: Array = ln.max(axis=0)
    if len(ln) == 1:
        return top
    return np.asarray(top + np.log(np.exp(ln - top).sum(axis=0)), dtype=np.float64)


def _descending(size: Array) -> tuple[int, ...]:
    """The positions by decreasing `size`, ties by position."""
    return tuple(int(i) for i in np.argsort(-size, kind="stable"))


class ConservedAmounts:
    """(B, b) of a feed over S+, re-chosen as the amounts change, and Π.

    `inlets` is one row of amounts per inlet, summed as rationals (ST9: an excess of 1e-20 between
    two inlets of 1 mol/s survives); no matter at all is a `ValueError`.
    `basis` is always the choice the last solve used."""

    def __init__(
        self, system: ReactingSystem, inlets: Sequence[Sequence[float]], controls: Controls
    ) -> None:
        self._controls = controls
        self.feed: Row = tuple(
            sum((Fraction(x) for x in column), Fraction(0)) for column in zip(*inlets, strict=True)
        )
        support = frozenset(i for i, a in enumerate(self.feed) if a > 0)
        if not support:
            raise ValueError("reaction equilibrium: the inlets carry no matter")
        self.species = reachable(system.conserved, support, system.width)
        self._rows: Rows = tuple(tuple(r[i] for i in self.species) for r in system.conserved)
        self._fed: Row = tuple(self.feed[i] for i in self.species)
        self._weights: Array = np.array([system.weights[i] for i in self.species])
        self._known: dict[tuple[int, ...], Basis] = {}
        size = np.array([float(a) for a in self._fed])
        self.basis = self._choose(size)
        self.bound = self._bounds(size)

    @property
    def rank(self) -> int:
        """E, the number of independent conserved rows over S+."""
        return len(self.basis.pivots)

    def untouched(self) -> list[int]:
        """The species no reaction over S+ touches: alone in their row of the echelon form."""
        reduced, pivots = echelon(self._rows, range(len(self.species)))
        return [e for row, e in zip(reduced, pivots, strict=True) if sum(map(bool, row)) == 1]

    def _amount(self, row: Row) -> float:
        return float(sum((x * a for x, a in zip(row, self._fed, strict=True) if x), Fraction(0)))

    def _choose(self, size: Array) -> Basis:
        """The basis of the largest `size` (the amounts or their logarithms), ties by order."""
        order = _descending(size)
        if (known := self._known.get(order)) is None:
            rows, pivots = echelon(self._rows, order)
            matrix = np.array([[float(x) for x in row] for row in rows])
            amounts = np.array([self._amount(row) for row in rows])
            known = Basis(matrix, amounts, np.array(pivots, dtype=np.intp), matrix != 0.0)
            self._known[order] = known
        return known

    def _bounds(self, size: Array) -> Array:
        """u_i: the least b_e/B_ei over the rows without negative entries, else all the feed."""
        reduced, _ = echelon(self._rows, _descending(size))
        bound = [float(sum(self._fed))] * len(self.species)
        for row in (*self._rows, *reduced):
            if min(row) < 0:
                continue
            amount = self._amount(row)
            bound = [min(u, amount / float(x)) if x else u for u, x in zip(bound, row, strict=True)]
        return np.array(bound)

    def at(self, ln: Array) -> Basis:
        """The basis for the current ln Σ_p n_p: chosen again when some species outside it has
        outgrown a basis species of its row by the slack."""
        basis = self.basis
        excess = np.where(basis.outside, ln - ln[basis.pivots][:, None], -np.inf).max()
        if excess > math.log(self._controls.basis_slack):
            self.basis = basis = self._choose(ln)
        return basis

    def project(self, ln: Array) -> Array:
        """ln Π(a) of a = exp(ln): a_ip exp(Σ_e B_ei v_e) with Σ_p B Π(a)_p = b (section 2.4's
        balancing: Newton on ψ with the closed-form step length, in ratios to the basis amounts)."""
        over = float(((ln - np.log(self.bound)) / self._weights).max())
        if over > 0:
            ln = ln - over * self._weights
        for _ in range(self._iterations(ln)):
            step, size, unit = self._balance_step(log_total(ln))
            ln = ln + step
            if size <= self._controls.balance_stop * unit:
                return ln
        raise ReactionEquilibriumNotConvergedError("balance")

    def _iterations(self, ln: Array) -> int:
        total = log_total(ln)
        basis = self.at(total)
        if self._controls.balance_limit is not None:
            return self._controls.balance_limit
        fed = basis.amounts > 0
        far = np.abs(np.log(basis.amounts[fed]) - total[basis.pivots[fed]])
        return 100 + 4 * int(np.ptp(total) + far.max(initial=0.0))

    def _balance_step(self, total: Array) -> tuple[Array, float, float]:
        """(ω t, max|t|, η): one Newton step of ψ, the right-hand side times η where some b_e/N_e
        exceeds e^600."""
        basis = self.at(total)
        level = total[basis.pivots]
        with np.errstate(divide="ignore"):
            lift = np.log(np.abs(basis.amounts)) - level
        much = max(0.0, float(lift.max()) - _LARGEST_LIFT)
        unit = math.exp(-much)
        exponent = np.where(basis.outside, total - level[:, None], -np.inf)
        ratios = basis.matrix * np.exp(exponent)
        have = np.sign(basis.amounts) * np.exp(lift - much)
        try:
            v = np.linalg.solve(ratios @ basis.matrix.T, have - unit * ratios.sum(axis=1))
        except np.linalg.LinAlgError:
            raise ReactionEquilibriumNotConvergedError("balance") from None
        t = v @ basis.matrix
        step = np.asarray(t / max(unit, float(t.max())), dtype=np.float64)
        return step, float(np.abs(t).max()), unit

    def start(self) -> Array:
        """Section 2.4 step 1: every species at its bound over the number of species, ln n."""
        ln: Array = np.log(self.bound / len(self.species))[None]
        return ln
