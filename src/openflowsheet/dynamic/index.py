"""The index of a dynamic problem and the rank of its algebraic block (ADR 0066 D7, Q5.R11, A-6).

With the map's rows and columns removed, A is the algebraic rows and Z the algebraic columns.

- **Structure** (`IndexGuard.check_structure`): a perfect matching of (A, Z) on the opening's
  pattern means a structural index of at most 1. Otherwise `dae_index_unsupported(<rows>)`, the rows
  that some maximum matching leaves out (Dulmage-Mendelsohn's over-determined part, which does not
  depend on the matching found).
- **Rank** (`check_algebraic`): K04's reciprocal condition estimate of `S_g^-1 (dg/dz) S_z` at a
  consistent state. Below K04's 1e-8 the run carries `dae_index_near_singular` and goes on. A block
  that is singular there has no estimate, or one that is only rounding (`SINGULAR`), and is refused
  `dae_index_unsupported(<rows>)`: the pattern of a state point is full whatever its values are, so
  the matching cannot see it (DECISION LINE08-F7-A5). The rows are those that depend on each other.
- **A steady start** (`check_steady_start`): F itself, all rows and columns, must have a perfect
  matching and an estimate of at least 1e-8. Otherwise `initial_state_undetermined(<columns>)`:
  no value of those columns is the steady one, and none is chosen.

**Which columns are undetermined.** Without a perfect matching: those that some maximum matching
leaves out. With one: those that move along the free directions. The free directions are the right
singular vectors of the scaled Jacobian of the smallest singular value and of every other at or
below 1e-8 of the largest. A column's movement is the norm of its row in them, which does not depend
on the basis chosen; it moves when that is above 1e-8 of the largest movement. In both cases the
differential columns among them are named, and all of them only when no differential one is: a held
amount is what a start can give. Above K04's dimension cap for the dense decomposition none is. The
rows of a singular algebraic block are found in the same way, from its left singular vectors.

**Signatures.** A matching is found once per signature and kept, refusals included. The caller gives
the signature at which the problem is open; the pattern is read only for a new one.
"""

from __future__ import annotations

from collections.abc import Hashable, Iterable, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

import numpy as np
import scipy.sparse as sp

from openflowsheet.graph.matching import DulmageMendelsohn, dulmage_mendelsohn
from openflowsheet.registry.tokens import Coded
from openflowsheet.verify.regularity import SVD_DIMENSION_CAP, TAU_ILL, screen

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.compiled import DifferentialPair
    from openflowsheet.phase.compiled_problem import CompiledProblem

__all__ = ["BlockCondition", "IndexGuard", "IndexRefusedError"]

#: ADR 0007 D2.4: within a factor of ten of the threshold, on either side.
_NEAR: Final = 10.0
#: An estimate below this is that of a singular block after rounding (TX design, section 7, R3). In
#: 1200 blocks of 4 to 37 rows with one row replaced by a rounded combination of others the largest
#: estimate was 3.1e-17; it grows with the number of rows. The smallest of a sound start is 1.0e-10,
#: in the registered vessels. The step's solves use the same scaling, so another one would not help.
SINGULAR: Final = 1e-15


class IndexRefusedError(Exception):
    """`dae_index_unsupported` or `initial_state_undetermined`. `from_rank`: the finding is of the
    Jacobian's values at one state, not of the pattern."""

    def __init__(self, coded: Coded, *, from_rank: bool = False) -> None:
        super().__init__(f"{coded.code}({', '.join(coded.params.values())})")
        self.coded, self.from_rank = coded, from_rank


@dataclass(frozen=True, slots=True)
class BlockCondition:
    """K04's estimate of a scaled block; `rcond_1` is `None` when the block is exactly singular."""

    rcond_1: float | None

    @property
    def singular(self) -> bool:
        """Singular in exact arithmetic, as far as the estimate can tell."""
        return self.rcond_1 is None or self.rcond_1 < SINGULAR

    @property
    def near_singular(self) -> bool:
        return self.rcond_1 is None or self.rcond_1 < TAU_ILL

    @property
    def near_threshold(self) -> bool:
        return self.rcond_1 is not None and TAU_ILL / _NEAR <= self.rcond_1 <= TAU_ILL * _NEAR

    @property
    def limitation(self) -> Coded | None:
        """What the trajectory certificate carries, beside the time, for an algebraic block. A
        singular one is refused instead (`IndexGuard.check_algebraic`)."""
        return None if self.singular else self.notice

    @property
    def notice(self) -> Coded | None:
        """The same with an estimate of any size."""
        if self.rcond_1 is None or not self.near_singular:
            return None
        return Coded("dae_index_near_singular", {"rcond": f"{self.rcond_1:.3e}"})


class IndexGuard:
    """The checks above for one compiled problem and its differential map."""

    def __init__(self, problem: CompiledProblem, pairs: Sequence[DifferentialPair]) -> None:
        if len(problem.row_ids) != len(problem.variable_ids):
            raise ValueError("the index is defined for as many rows as columns")
        self._problem = problem
        self._differential_rows = frozenset(pair.row for pair in pairs)
        self._differential_columns = frozenset(pair.column for pair in pairs)
        self._algebraic: dict[Hashable, DulmageMendelsohn] = {}
        self._steady: dict[Hashable, DulmageMendelsohn] = {}

    # -- structure ---------------------------------------------------------------------------------

    def check_structure(self, signature: Hashable) -> None:
        """D7 at the opening `signature`. Raises `IndexRefusedError`."""
        if signature not in self._algebraic:
            self._algebraic[signature] = self._partition(
                self._differential_rows, self._differential_columns
            )
        rows = self._algebraic[signature].over_rows
        if rows:
            raise IndexRefusedError(Coded("dae_index_unsupported", {"rows": ", ".join(rows)}))

    def _partition(
        self, without_rows: frozenset[str], without: frozenset[str]
    ) -> DulmageMendelsohn:
        rows = [row for row in self._problem.row_ids if row not in without_rows]
        columns = [column for column in self._problem.variable_ids if column not in without]
        incidence: dict[str, set[str]] = {row: set() for row in rows}
        for row, column in self._problem.pattern():
            if row in incidence and column not in without:
                incidence[row].add(column)
        return dulmage_mendelsohn(rows, columns, {r: frozenset(c) for r, c in incidence.items()})

    # -- rank --------------------------------------------------------------------------------------

    def algebraic_condition(self, x: npt.NDArray[np.float64]) -> BlockCondition:
        """Q5.R11's estimate at `x`, without a verdict."""
        return _condition(self._block(x)[0])

    def check_algebraic(self, x: npt.NDArray[np.float64]) -> BlockCondition:
        """Q5.R11 at the consistent state `x`. Raises `IndexRefusedError`."""
        block, rows = self._block(x)
        condition = _condition(block)
        if condition.singular:
            found = ", ".join(rows[at] for at in _free_columns(block.T.tocsc()))
            coded = Coded("dae_index_unsupported", {"rows": found} if found else {})
            raise IndexRefusedError(coded, from_rank=True)
        return condition

    def check_restart(self, x: npt.NDArray[np.float64]) -> Coded | None:
        """The same where a held solve converged at `x`, with the notice: only an exactly singular
        block is refused. A feed that begins to flow has 1e-12 mol/s there, and the rows and columns
        of its stream are that small in the fixed scales: the estimate is below `SINGULAR` and the
        block is sound."""
        condition = self.algebraic_condition(x)
        if condition.rcond_1 is None:
            self.check_algebraic(x)
        return condition.notice

    def _block(self, x: npt.NDArray[np.float64]) -> tuple[sp.csc_matrix, list[str]]:
        """The scaled algebraic block at `x` and its rows."""
        ids = self._problem.row_ids
        rows = [k for k, r in enumerate(ids) if r not in self._differential_rows]
        columns = [c not in self._differential_columns for c in self._problem.variable_ids]
        block = self._scaled(x).tocsr()[rows].tocsc()[:, np.flatnonzero(columns)]
        return block, [ids[k] for k in rows]

    def _scaled(self, x: npt.NDArray[np.float64]) -> sp.csc_matrix:
        problem = self._problem
        entries = sp.coo_matrix(problem.jacobian(x))
        data = problem.scaling.scale_jacobian_entries(
            entries.data, entries.row, entries.col, problem.row_ids, problem.variable_ids
        )
        return sp.csc_matrix((data, (entries.row, entries.col)), shape=entries.shape)

    # -- a steady start ----------------------------------------------------------------------------

    def check_steady_start(self, signature: Hashable, x: npt.NDArray[np.float64]) -> BlockCondition:
        """A-6 for F at `x`, open in `signature`. Raises `IndexRefusedError`."""
        if signature not in self._steady:
            self._steady[signature] = self._partition(frozenset(), frozenset())
        free = self._steady[signature].under_cols
        if free:
            raise self._undetermined(free)
        matrix = self._scaled(x)
        condition = _condition(matrix)
        if condition.near_singular:
            names = self._problem.variable_ids
            found = [names[at] for at in _free_columns(matrix)]
            raise self._undetermined(found, from_rank=True)
        return condition

    def _undetermined(
        self, columns: Iterable[str], *, from_rank: bool = False
    ) -> IndexRefusedError:
        found = list(columns)
        held = [column for column in found if column in self._differential_columns]
        params = {"columns": ", ".join(held or found)} if found else {}
        coded = Coded("initial_state_undetermined", params)
        return IndexRefusedError(coded, from_rank=from_rank)


def _condition(block: sp.csc_matrix) -> BlockCondition:
    if block.shape[0] == 0:
        return BlockCondition(1.0)  # nothing to solve for
    return BlockCondition(screen(block, scales_provenance="CompiledProblem.scaling").rcond_1)


def _free_columns(matrix: sp.csc_matrix) -> list[int]:
    """The columns that move along the free directions of `matrix` (module docstring), ascending;
    of a transposed matrix, the rows that depend on each other."""
    if matrix.shape[0] > SVD_DIMENSION_CAP:
        return []
    _, sizes, directions = np.linalg.svd(matrix.toarray())
    free = sizes <= TAU_ILL * sizes[0]
    free[-1] = True
    movement = np.linalg.norm(directions[free], axis=0)
    return [int(at) for at in np.flatnonzero(movement > TAU_ILL * np.max(movement))]
