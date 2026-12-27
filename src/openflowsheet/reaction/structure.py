"""Exact structure of a reacting point: conserved rows and reachable species S+ (X13-spec 2.2, 2.3).

Everything here is rational arithmetic (`fractions.Fraction`) on integers, declared coefficients and
the zero pattern of the feed; nothing depends on T or P.

S+ is found without enumerating reactions. In the reduced row echelon form of the conserved rows
with the pivots taken on the fed species first, a row whose pivot is an absent species has zeros at
every fed one, so ν ∈ span R with ν_j ≥ 0 off the support exists iff the absent part satisfies
those rows alone (the fed pivots then take whatever value balances). Each absent species is one
feasibility problem {ν ≥ 0, D ν = 0, ν_i = 1}, decided by a phase-one simplex under Bland's rule.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache

type Row = tuple[Fraction, ...]
type Rows = tuple[Row, ...]


def exact_rows(rows: Iterable[Iterable[float | Fraction]]) -> Rows:
    """`rows` as rationals (every double is one)."""
    return tuple(tuple(Fraction(x) for x in row) for row in rows)


def _cleared(row: list[Fraction], lead: list[Fraction], column: int) -> list[Fraction]:
    """`row` less the multiple of `lead` (1 at `column`) that clears its entry there."""
    factor = row[column]
    if not factor:
        return row
    return [a - factor * b if b else a for a, b in zip(row, lead, strict=True)]


def echelon(rows: Rows, order: Iterable[int]) -> tuple[Rows, tuple[int, ...]]:
    """(rows, pivots): the reduced row echelon form of `rows`, pivot columns taken in `order`."""
    left = [list(row) for row in rows]
    done: list[list[Fraction]] = []
    pivots: list[int] = []
    for column in order:
        found = next((k for k, row in enumerate(left) if row[column]), None)
        if found is None:
            continue
        first = left.pop(found)
        lead = [x / first[column] for x in first]
        left = [_cleared(row, lead, column) for row in left]
        done = [_cleared(row, lead, column) for row in done]
        done.append(lead)
        pivots.append(column)
    return tuple(tuple(row) for row in done), tuple(pivots)


def null_space(rows: Rows, width: int) -> Rows:
    """A basis of {ν : rows ν = 0} in `width` columns."""
    reduced, pivots = echelon(rows, range(width))
    basis = []
    for free in (c for c in range(width) if c not in pivots):
        vector = [Fraction(0)] * width
        vector[free] = Fraction(1)
        for row, pivot in zip(reduced, pivots, strict=True):
            vector[pivot] = -row[free]
        basis.append(tuple(vector))
    return tuple(basis)


class _PhaseOne:
    """The phase-one simplex on Σ_j x_j columns_j = target, x ≥ 0, under Bland's rule. The
    artificial variables are the opening basis and never enter again."""

    def __init__(self, columns: list[list[Fraction]], target: list[Fraction]) -> None:
        self._count = len(columns)
        table = [[column[i] for column in columns] + [b] for i, b in enumerate(target)]
        self._table = [[-x for x in row] if row[-1] < 0 else row for row in table]
        self._basis = [self._count + i for i in range(len(target))]

    def _infeasibility(self) -> list[Fraction]:
        """The sum of the rows whose basis variable is artificial: the gain of each column, and the
        infeasibility itself last."""
        rows = [r for r, b in zip(self._table, self._basis, strict=True) if b >= self._count]
        return [sum((row[j] for row in rows), Fraction(0)) for j in range(self._count + 1)]

    def _pivot(self, enter: int) -> None:
        """Exchange `enter` for the basis variable that reaches zero first, ties by index."""
        limits = [
            (row[-1] / row[enter], self._basis[i], i)
            for i, row in enumerate(self._table)
            if row[enter] > 0
        ]
        leave = min(limits)[2]
        lead = [x / self._table[leave][enter] for x in self._table[leave]]
        self._table = [_cleared(row, lead, enter) for row in self._table]
        self._table[leave], self._basis[leave] = lead, enter

    def feasible(self) -> bool:
        while (gains := self._infeasibility())[-1]:
            enter = next((j for j in range(self._count) if gains[j] > 0), None)
            if enter is None:
                return False
            self._pivot(enter)
        return True


@lru_cache(maxsize=1024)
def reachable(conserved: Rows, support: frozenset[int], width: int) -> tuple[int, ...]:
    """S+ of section 2.3: the support and every species some ν ∈ span R makes from it."""
    absent = [i for i in range(width) if i not in support]
    reduced, pivots = echelon(conserved, (*sorted(support), *absent))
    rows = [row for row, pivot in zip(reduced, pivots, strict=True) if pivot not in support]
    columns = [[row[j] for row in rows] for j in absent]
    made = [
        i
        for k, i in enumerate(absent)
        if _PhaseOne(columns[:k] + columns[k + 1 :], [-x for x in columns[k]]).feasible()
    ]
    return tuple(sorted((*support, *made)))


def conservative(conserved: Rows, width: int) -> bool:
    """Condition C1 (section 2.3): by Stiemke's lemma, S+ of the empty support is empty."""
    return not reachable(conserved, frozenset(), width)


@dataclass(frozen=True, slots=True)
class ReactingSystem:
    """The conserved rows over the species (their null space is span R) and w > 0 of condition C1,
    the number of atoms per molecule."""

    conserved: Rows
    weights: tuple[float, ...]

    @property
    def width(self) -> int:
        return len(self.weights)

    @staticmethod
    def of_elements(elements: Sequence[Sequence[float]]) -> ReactingSystem:
        """The Gibbs reactor: every reaction the element matrix (one row per element) allows."""
        rows = exact_rows(elements)
        return ReactingSystem(rows, _atoms(rows))

    @staticmethod
    def of_reactions(
        reactions: Sequence[Sequence[float | Fraction]], elements: Sequence[Sequence[float]]
    ) -> ReactingSystem:
        """The equilibrium reactor: the declared `reactions` only (one row ν per reaction)."""
        atoms = _atoms(exact_rows(elements))
        return ReactingSystem(null_space(exact_rows(reactions), len(atoms)), atoms)


def _atoms(rows: Rows) -> tuple[float, ...]:
    return tuple(float(sum(column)) for column in zip(*rows, strict=True))
