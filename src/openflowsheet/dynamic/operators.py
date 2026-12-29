"""The held and the step operator over one compiled problem (ADR 0066 Amendment 1, A-2).

F at an opening is the residual of `phase.compiled_problem.CompiledProblem`. Three square systems
have its rows, columns and column scales:

- *steady*: the problem itself;
- *held* (`held_operator`): each differential row r is `x_c - x*_c`, c the column paired with r and
  `x*_c` given. The (re-)initialisation solves it with the attempt contract;
- *step* (`step_operator`): each differential row is `F_r(x) - (a x_c + psi_r)`, where
  `x'_c = a x_c + psi_r` is the integrator's difference formula. `a > 0` is a scalar of the step and
  `psi_r` does not depend on x, so it is in the residual only.

An operator is a `CompiledProblem`. It changes the differential rows of `residual`, `jacobian` and
`pattern` and passes everything else to the problem, so forms, routings and regimes are opened on
the problem and seen by all three. Row ids stay the problem's.

**Scales.** A step row is F_r with a difference added, and keeps F_r's nominal and tolerance. A held
row is in the units of its column: its nominal is the column's, and its tolerance the declared
row's relative to that row's nominal. No tolerance is introduced.

**Held columns keep their bits.** From `held_start` every held row is exactly 0.0 and has one
Jacobian entry; its column is named in `exact_columns`, so the Newton direction there is `+0.0`
whatever the factorization rounds (K03 section 5.3 (e)). From another start the columns come back
within the tolerance only.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Any, NamedTuple, cast

import numpy as np
import scipy.sparse as sp

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.compiled import DifferentialPair
    from openflowsheet.numerics.scaling import Scaling
    from openflowsheet.phase.compiled_problem import CompiledProblem

__all__ = ["held_operator", "held_start", "step_operator"]


class _Places(NamedTuple):
    """The map's row and column indices at one tuple of row ids, in the map's order."""

    row_ids: tuple[str, ...]
    rows: npt.NDArray[np.int64]
    columns: npt.NDArray[np.int64]


class _Operator:
    """What both operators share: the problem, the map's places, and delegation."""

    def __init__(self, problem: CompiledProblem, pairs: Sequence[DifferentialPair]) -> None:
        if not pairs:
            raise ValueError("an operator in time needs a differential map; this problem has none")
        self._problem = problem
        self._pairs = tuple(pairs)
        self._found = self._locate(problem.row_ids)

    def __getattr__(self, name: str) -> Any:
        # Only for what the operator does not define. An optional member of the protocol that the
        # problem lacks is lacking here too. The guard keeps a half-built copy from recursing.
        if name == "_problem":
            raise AttributeError(name)
        return getattr(self._problem, name)

    def _locate(self, row_ids: tuple[str, ...]) -> _Places:
        row = {name: at for at, name in enumerate(row_ids)}
        column = {name: at for at, name in enumerate(self._problem.variable_ids)}
        gone = [pair.row for pair in self._pairs if pair.row not in row]
        if gone:
            raise ValueError(f"differential rows not in the problem at this opening: {gone}")
        return _Places(
            row_ids,
            np.array([row[pair.row] for pair in self._pairs], dtype=np.int64),
            np.array([column[pair.column] for pair in self._pairs], dtype=np.int64),
        )

    def _places(self) -> _Places:
        """The places at the problem's current rows: an opening may exchange other rows."""
        row_ids = self._problem.row_ids
        if row_ids is not self._found.row_ids:
            self._found = self._locate(row_ids)
        return self._found


class _Held(_Operator):
    def __init__(
        self,
        problem: CompiledProblem,
        pairs: Sequence[DifferentialPair],
        values: Mapping[str, float],
        lower: Mapping[str, float],
    ) -> None:
        super().__init__(problem, pairs)
        self._lower = lower
        self._values = _of_the_map(values, [pair.column for pair in self._pairs], "column")

    @property
    def lower_bounds(self) -> Mapping[str, float]:
        return {**self._problem.lower_bounds, **self._lower}

    @property
    def exact_columns(self) -> frozenset[str]:
        given: frozenset[str] = getattr(self._problem, "exact_columns", frozenset())
        return given | {pair.column for pair in self._pairs}

    @property
    def scaling(self) -> Scaling:
        declared = self._problem.scaling
        held = {pair.row: declared.column[pair.column] for pair in self._pairs}
        return replace(declared, row={**declared.row, **held})

    @property
    def row_tolerance(self) -> Mapping[str, float]:
        scaling, declared = self._problem.scaling, self._problem.row_tolerance
        held = {
            pair.row: declared[pair.row] / scaling.row[pair.row] * scaling.column[pair.column]
            for pair in self._pairs
        }
        return {**declared, **held}

    def residual(self, x: npt.NDArray[np.float64]) -> tuple[float, ...]:
        places = self._places()
        found = np.array(self._problem.residual(x), dtype=np.float64)
        found[places.rows] = np.asarray(x, dtype=np.float64)[places.columns] - self._values
        return tuple(float(value) for value in found)

    def jacobian(self, x: npt.NDArray[np.float64]) -> sp.csc_matrix:
        places = self._places()
        declared = sp.coo_matrix(self._problem.jacobian(x))
        kept = ~np.isin(declared.row, places.rows)
        return _with_entries(declared, kept, places, 1.0)

    def pattern(self) -> tuple[tuple[str, str], ...]:
        replaced = {pair.row for pair in self._pairs}
        kept = (entry for entry in self._problem.pattern() if entry[0] not in replaced)
        return (*kept, *((pair.row, pair.column) for pair in self._pairs))


class _Step(_Operator):
    def __init__(
        self,
        problem: CompiledProblem,
        pairs: Sequence[DifferentialPair],
        a: float,
        psi: Mapping[str, float],
    ) -> None:
        super().__init__(problem, pairs)
        if not (math.isfinite(a) and a > 0.0):
            raise ValueError(f"the leading coefficient of a step is finite and positive, not {a!r}")
        self._a = float(a)
        self._psi = _of_the_map(psi, [pair.row for pair in self._pairs], "row")

    def residual(self, x: npt.NDArray[np.float64]) -> tuple[float, ...]:
        places = self._places()
        found = np.array(self._problem.residual(x), dtype=np.float64)
        held = np.asarray(x, dtype=np.float64)[places.columns]
        found[places.rows] -= self._a * held + self._psi
        return tuple(float(value) for value in found)

    def jacobian(self, x: npt.NDArray[np.float64]) -> sp.csc_matrix:
        declared = sp.coo_matrix(self._problem.jacobian(x))
        kept = np.ones(declared.nnz, dtype=bool)
        return _with_entries(declared, kept, self._places(), -self._a)

    def pattern(self) -> tuple[tuple[str, str], ...]:
        added = ((pair.row, pair.column) for pair in self._pairs)
        return tuple(dict.fromkeys((*self._problem.pattern(), *added)))


def _of_the_map(
    given: Mapping[str, float], names: Sequence[str], what: str
) -> npt.NDArray[np.float64]:
    """`given` in the map's order; it names each `what` of the map once and nothing else."""
    if given.keys() != set(names):
        odd = sorted(given.keys() ^ set(names))
        raise ValueError(f"one value per differential {what} is needed; wrong or missing: {odd}")
    return np.array([given[name] for name in names], dtype=np.float64)


def _with_entries(
    declared: sp.coo_matrix, kept: npt.NDArray[np.bool_], places: _Places, value: float
) -> sp.csc_matrix:
    """The `kept` entries of `declared` and `value` at each (row, column) of the map, summed."""
    rows = np.concatenate([declared.row[kept], places.rows])
    columns = np.concatenate([declared.col[kept], places.columns])
    data = np.concatenate([declared.data[kept], np.full(len(places.rows), value)])
    return sp.csc_matrix((data, (rows, columns)), shape=declared.shape)


def held_operator(
    problem: CompiledProblem,
    pairs: Sequence[DifferentialPair],
    values: Mapping[str, float],
    lower: Mapping[str, float] | None = None,
) -> CompiledProblem:
    """`problem` with the differential columns of `pairs` held at `values` (by column id), and the
    lower bounds `lower` in place of its own. Start its solve at `held_start`."""
    return cast("CompiledProblem", _Held(problem, pairs, values, lower or {}))


def step_operator(
    problem: CompiledProblem,
    pairs: Sequence[DifferentialPair],
    a: float,
    psi: Mapping[str, float],
) -> CompiledProblem:
    """`problem` with `F_r(x) - (a x_c + psi_r)` in each differential row (`psi` by row id)."""
    return cast("CompiledProblem", _Step(problem, pairs, a, psi))


def held_start(
    problem: CompiledProblem, x: npt.NDArray[np.float64], values: Mapping[str, float]
) -> npt.NDArray[np.float64]:
    """A copy of `x` with the columns of `values` at those values, bit for bit."""
    position = {name: at for at, name in enumerate(problem.variable_ids)}
    start = np.array(x, dtype=np.float64)
    for name, value in values.items():
        start[position[name]] = value
    return start
