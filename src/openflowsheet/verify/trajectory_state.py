"""The rows of a flowsheet at a stored state of a run in time.

`StoredStates` has the problem of a new binding. It opens every phase point by its flash at the
stored state and takes the recorded set from there, applies the recorded regimes and forms, and
evaluates the rows with the scenario's inputs at the state's time. No solve and no matrix.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import numpy as np

from openflowsheet.compile.spec import DomainError
from openflowsheet.dynamic.functional import FunctionalProblem
from openflowsheet.dynamic.inputs import input_values, segments_at
from openflowsheet.dynamic.reopening import open_rows, rendered
from openflowsheet.material.model import StatePointRefusedError
from openflowsheet.phase.labels import label
from openflowsheet.phase.types import FlashError

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.dynamic.ledger import ConnectionTerm
    from openflowsheet.dynamic.stepper import RunProblem
    from openflowsheet.verify.trajectory_appearance import Appearing
    from openflowsheet.verify.trajectory_steps import Group

__all__ = ["Evaluated", "Others", "StoredStates", "UnreadableStateError"]

type Array = npt.NDArray[np.float64]
type Signature = dict[tuple[str, str], str]

_REFUSALS = (DomainError, FlashError, StatePointRefusedError)


class UnreadableStateError(Exception):
    """The rows have no value at a stored state in the recorded signature; `subject` is the point,
    the unit or the first row."""

    def __init__(self, subject: str) -> None:
        super().__init__(subject)
        self.subject = subject


@dataclass(frozen=True, slots=True)
class Evaluated:
    """`rates` of the balance rows in the differential map's order, and the worst algebraic row,
    its defect over its tolerance."""

    rates: Array
    worst: float
    row: str


@dataclass(frozen=True, slots=True)
class Others:
    """The other stored states from which a point may be opened at one: `near`, of its signature,
    the nearest first, the nearest `skip` of which are not followed; `origin`, that at the restart
    before it, where the run opened a phase that appeared."""

    near: Sequence[Array] = ()
    skip: int = 0
    origin: Array | None = None

    @property
    def seeds(self) -> list[Array]:
        """Where a slot is claimed, in this order."""
        return [*([] if self.origin is None else [self.origin]), *self.near]


class StoredStates:
    def __init__(self, given: RunProblem) -> None:
        self.problem, self.spec = given.problem, given.spec
        problem: Any = given.problem
        names = {name: k for k, name in enumerate(problem.variable_ids)}
        self._names = names
        rows = {name: k for k, name in enumerate(problem.row_ids)}
        pairs = given.spec.differential_map
        self.columns = [names[pair.column] for pair in pairs]
        self._rates = [rows[pair.row] for pair in pairs]
        self._algebraic = [k for k in range(len(rows)) if k not in set(self._rates)]
        tolerance = problem.row_tolerance
        self._tolerance = np.array([tolerance[problem.row_ids[k]] for k in self._algebraic])
        terms = {balance.column: balance.terms for balance in given.balances}
        self._terms: list[Sequence[ConnectionTerm]] = [terms.get(p.column, ()) for p in pairs]
        self._segments = segments_at(given.spec.time_inputs, given.spec.horizon.t0)
        #: What an opening by the flash leaves at a point, by its exact inputs (`_flashed`).
        self._flashes: dict[tuple[str, bytes], Any] = {}
        #: What events may write, at its first values: the problem may have been run before.
        self._assigned = given.spec.assigned
        self.functional = FunctionalProblem(given.spec.problem, given.spec.functionals)
        self._write(self._assigned.parameters)

    # -- the inputs and what events wrote ---------------------------------------------------------

    def after(self, group: Group) -> None:
        """The inputs' segments and the parameters after `group`. Raises `UnreadableStateError` for
        a write that no event of the run can make."""
        if group.breakpoint:
            self._segments = segments_at(self.spec.time_inputs, group.t)
        written = {k: v for _, writes in group.events for k, v in writes}
        unknown = written.keys() - self._assigned.values.keys()
        if unknown:
            raise UnreadableStateError(min(unknown))
        self._write({k: v for k, v in written.items() if k not in self._assigned.states})

    def _write(self, parameters: Mapping[str, float]) -> None:
        if parameters:
            self.problem.set_values(parameters)

    def _inputs(self, t: float) -> None:
        values = input_values(self.spec.time_inputs, self._segments, t)
        if values:
            self.problem.set_values(values)

    def outputs(self, x: Array, t: float) -> dict[str, float]:
        """The outputs of the scenario's programs at `x`, by id."""
        self._inputs(t)
        return self.functional.values(x, t, self.problem.parameters)

    # -- the signature ----------------------------------------------------------------------------

    def open(self, held: Mapping[tuple[str, str], str], x: Array, t: float, others: Others) -> None:
        """Opens the problem at `x` in the rendered signature `held`; a point that is opened at one
        of the states near `x` follows the others to it. Raises `UnreadableStateError`."""
        problem: Any = self.problem
        self._inputs(t)
        subject, found = "", dict[tuple[str, str], Any](held)
        try:
            for (coordinate, subject), value in held.items():
                if coordinate == "phase_set":
                    found[coordinate, subject] = self._opened(subject, value, x, others)
            for (coordinate, subject), value in held.items():
                if coordinate != "phase_routing":
                    continue
                assigned = problem.phase_routing(subject, x).assignment
                if rendered(coordinate, assigned) != value:
                    raise UnreadableStateError(subject)
                found[coordinate, subject] = assigned
        except _REFUSALS as error:
            raise UnreadableStateError(subject) from error
        if getattr(problem, "labelled", None):
            problem.mark_labelled(frozenset())
        open_rows(problem, found)

    def _opened(self, point: str, held: str, x: Array, others: Others) -> Any:
        """`point` open at the recorded set. Near a boundary the flash may name another one; the
        point is then opened where the flash names the recorded one, and followed from there. Where
        it names a slot less at every state, the slot is claimed at one of the seeds."""
        model, inputs = self.problem.model, self.problem.point_inputs(point, x)
        self._flashed(point, inputs)
        wanted = tuple(label(name) for name in held.split("+")) if held else ()
        now = tuple(label(name) for name in model.signature(point) or ())
        if model.opened_dormant(point) or now == wanted:
            return now
        if self._named(point, wanted, others):
            return wanted
        if len(wanted) > len(now):
            return self._seeded(point, wanted, inputs, others.seeds)
        self._flashed(point, inputs)
        return model.open_at(point, inputs, wanted)

    def _named(self, point: str, wanted: Any, others: Others) -> bool:
        """Whether the flash names `wanted` at a state near by; `point` is then followed from it."""
        near = others.near
        for k in _places(len(near)):
            try:
                self._flashed(point, self.problem.point_inputs(point, near[k]))
            except _REFUSALS:
                continue
            named = self.problem.model.signature(point) or ()
            if tuple(label(name) for name in named) == wanted:
                self._followed(point, near[others.skip : k][::-1])
                return True
        return False

    def _seeded(
        self, point: str, wanted: Any, inputs: Sequence[float], seeds: Sequence[Array]
    ) -> Any:
        """`point` open at `wanted`, which has a slot more than its flash names, as the run opens a
        phase that appears (TX-design 2.5): claimed at another state than the one that is read. An
        evaluation at the claim's own inputs solves nothing and gives the claimed amount back, 1e-9
        of the total, whatever the solution has."""
        model: Any = self.problem.model
        for x in seeds:
            other = self.problem.point_inputs(point, x)
            if tuple(other) == tuple(inputs):
                continue
            try:
                self._flashed(point, other)
                if model.open_at(point, other, wanted) == wanted:
                    return wanted
            except _REFUSALS:
                continue
        raise UnreadableStateError(point)

    def _flashed(self, point: str, inputs: Sequence[float]) -> None:
        """`point` opened by its flash at `inputs`. The flash is a function of its inputs alone, so
        one that was made here before is not made again; the run's own are not known here."""
        model: Any = self.problem.model
        key = point, np.array(inputs, dtype=np.float64).tobytes()
        if key in self._flashes:
            model.restore_openings(self._flashes[key])
        else:
            model.open(point, inputs)
            self._flashes[key] = model.openings([point])

    def _followed(self, point: str, states: Sequence[Array]) -> None:
        """The opening of `point` taken along `states`; one where the set has no solution is left
        out."""
        for x in states:
            try:
                self.problem.model.anchor(point, self.problem.point_inputs(point, x))
            except _REFUSALS:
                continue

    def unstable(
        self,
        held: Mapping[tuple[str, str], str],
        x: Array,
        born: Mapping[str, Appearing] | None = None,
    ) -> str | None:
        """The first point whose open set the stability test refuses at `x`, but for a phase
        that appears there (`born`) and that it does not name a moment earlier."""
        model: Any = self.problem.model if held else None
        try:
            for coordinate, subject in held:
                if coordinate != "phase_set":
                    continue
                witness = model.stability(subject, self.problem.point_inputs(subject, x)).witness
                new = None if born is None else born.get(subject)
                if witness is not None and new is not None and witness.family in new.families:
                    earlier = self.problem.point_inputs(subject, new.earlier)
                    witness = model.stability(subject, earlier).witness
                if witness is not None:
                    return subject
        except _REFUSALS:
            return subject
        return None

    # -- the rows ---------------------------------------------------------------------------------

    def rows(self, x: Array, t: float) -> Evaluated:
        """The rows at `x` in the open signature. Raises `UnreadableStateError`."""
        self._inputs(t)
        try:
            found = np.asarray(self.problem.residual(x), dtype=np.float64)
        except _REFUSALS as error:
            raise UnreadableStateError(str(self.problem.row_ids[0])) from error
        over = np.abs(found[self._algebraic]) / self._tolerance
        k = int(np.argmax(over)) if len(over) else -1
        worst, row = (
            (float(over[k]), self.problem.row_ids[self._algebraic[k]]) if len(over) else (0.0, "")
        )
        return Evaluated(found[self._rates], worst, row)

    def follow(self, held: Mapping[tuple[str, str], str], x: Array) -> None:
        """The openings follow the accepted state `x`."""
        for coordinate, subject in held:
            if coordinate == "phase_set":
                self.problem.model.anchor(subject, self.problem.point_inputs(subject, x))

    def passing(self, x: Array, rates: Array) -> Array:
        """What passes in each balance row: the sizes of the connections' terms and of the rest."""
        found = np.zeros(len(rates))
        for k, terms in enumerate(self._terms):
            carried = [self._carried(term, x) for term in terms]
            found[k] = sum(map(abs, carried)) + abs(float(rates[k]) - sum(carried))
        return found

    def _carried(self, term: ConnectionTerm, x: Array) -> float:
        amounts = (float(x[self._names[name]]) for name in term.amounts)
        total = sum(w * n for w, n in zip(term.weights, amounts, strict=True))
        return (
            term.sign * total * (1.0 if term.factor is None else float(x[self._names[term.factor]]))
        )


def _places(count: int) -> list[int]:
    """Where among `count` states the flash is asked, the middle first: a slot is small at either
    end of its segment."""
    asked = [count // 2, count // 4, 3 * count // 4, 0, count - 1]
    return list(dict.fromkeys(asked)) if count else []
