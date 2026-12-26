"""What happens at the instant of an event (design note F7-refresh 3.2, "At the event"; Q1.R10 as
amended by `docs/derivations/F7-rulings.md` R2).

The step that ends there is accepted before. A group is every event of the step at one instant: the
declared ones in ascending (priority, id) order with their writes, the implied coordinates that
change, and a breakpoint of an input. Then one re-initialisation: the held operator is solved by the
attempt contract, every implied coordinate prescribed at its held or its new value, so that no
flash is made but where only the kernel can name the set. Then every watch function is read again
and what fires is a further group at the same instant.

**A slot that appears** has amount 0 at the instant itself, so the re-initialisation holds the set
before, and the new one opens after it, with the slot at the policy's seed. `Reopen` takes back or
replaces such an opening when the first step does not bear it out. A group that holds only phases
that appear, each located, changes nothing at the instant itself: the end of the step satisfies
every row in the set before, and its state is kept without a held solve (R-1265). In a rigid volume
full of liquid that solve may have no answer: past the band the stability test refuses the old set,
and the vapour of the new one is less than the least phase fraction.

**Guards.** A declared event fires once at an instant, an implied coordinate at most twice, and
`slide_firings` firings in a row, each within `slide_steps` accepted steps of the last, are too
many: `event_chattering(<event>)`.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np

from openflowsheet.compile.spec import DomainError
from openflowsheet.dynamic import watch
from openflowsheet.dynamic.corrector import StepRefusedError, newton_step
from openflowsheet.dynamic.events import Assigned, EventConflictError, GroupResult, applied, group
from openflowsheet.dynamic.inputs import advanced, input_values
from openflowsheet.dynamic.location import Memory
from openflowsheet.dynamic.operators import held_operator, held_start
from openflowsheet.dynamic.run_state import RunEndError, RunState
from openflowsheet.dynamic.search import Hit, Reopen
from openflowsheet.material.phase_id import PhaseId, phase_set, render_phase_set
from openflowsheet.numerics.linear import LinearSolveFailedError
from openflowsheet.numerics.solve_record import Trace
from openflowsheet.phase.contract import ZERO_FLOW_FORM, solve
from openflowsheet.phase.labels import label
from openflowsheet.phase.types import FlashError
from openflowsheet.registry.tokens import Coded
from openflowsheet.units_v2 import controller

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.dynamic.reader import Key
    from openflowsheet.orchestrator.dynamic_policy import DynamicPolicy
    from openflowsheet.phase.compiled_problem import CompiledProblem
    from openflowsheet.phase.contract import ContractResult

__all__ = ["GroupRecord", "Regroup"]

#: Firings of an implied coordinate at one instant: its event and one correction by the kernel.
_AT_ONE_INSTANT: Final = 2
#: `reinitialisation_failed`'s outcome where a point does not open: the solve's own for a refusal.
_REFUSED: Final = "EVALUATION_ERROR"
#: Off a bound, in column scales.
_OFF: Final = 1e-9
#: How far past a boundary the kernel is asked, in the distance of `Hit.beyond` (1e-3 of the step).
_DISTANCES: Final = (1.0, 10.0, 100.0, 1000.0)


@dataclass(frozen=True, slots=True)
class GroupRecord:
    """An R0 fact of the run. `events`: (event id, its writes) in the order applied. `changes`:
    (coordinate, subject, from, to), rendered; a point without material has no phase set (R-1260).
    `attempts`: of the held solve, 0 without one. `solves`: of each location, by the event's or the
    coordinate's name. `recorded`: the events had no action and nothing was re-initialised."""

    t: float
    events: tuple[tuple[str, tuple[tuple[str, float], ...]], ...]
    changes: tuple[tuple[str, str, str, str], ...] = ()
    breakpoint: bool = False
    near_threshold: bool = False
    solves: tuple[tuple[str, int], ...] = ()
    recorded: bool = False
    attempts: int = 0


class Regroup:
    def __init__(
        self,
        state: RunState,
        policy: DynamicPolicy,
        restarted: Callable[[npt.NDArray[np.float64]], None],
        records: list[GroupRecord],
    ) -> None:
        self._state, self._policy = state, policy
        self._restarted, self._records = restarted, records
        #: The controllers at the last re-initialised state.
        self._readings: dict[str, controller.Reading] = {}

    def at_start(self) -> None:
        """The functions at t0; a condition past its band there makes a group (R2, rule 1)."""
        self._further(self._remembered(()))

    def at(self, hits: Sequence[Hit], at_break: bool, near: bool) -> None:
        """The group at the accepted state."""
        self._further(self._group(hits, at_break, near))

    def recorded(self, hits: Sequence[Hit]) -> None:
        """Located events without an action."""
        for hit in sorted(hits, key=lambda hit: (hit.t, hit.key)):
            events, solves = ((hit.key[1], ()),), ((hit.key[1], hit.solves),)
            self._records.append(GroupRecord(hit.t, events, solves=solves, recorded=True))

    def reopened(self, change: Reopen) -> None:
        """A further group at the present instant: the step's first set was not right."""
        state, changes = self._state, []
        before = dict(state.held)
        if change.why == "rejected":
            for point in change.points:
                name, held = state.newborn.pop(point), state.held["phase_set", point]
                self._open(point, _without(held, name))
                changes.append(self._change("phase_set", point, held))
                key = ("phase_set", point, f"+{name}")
                band = watch.band(self._policy.stability_floor)
                state.memory[key] = Memory("in_band", band, band)
                state.unproven.discard(point)
            changes += self._rerouted(before)
            self._records.append(GroupRecord(state.t, (), tuple(changes)))
            return
        for point, inputs in change.points.items():
            self._count("phase_set", point)
            held = state.held["phase_set", point]
            self._opened(point, inputs)
            changes.append(self._change("phase_set", point, held))
            state.newborn.pop(point, None)
            if change.beyond is not None:
                state.past[point], state.beyond = inputs, np.array(change.beyond)
        changes += self._rerouted(before)
        self._records.append(GroupRecord(state.t, (), tuple(changes)))

    # -- one group ---------------------------------------------------------------------------------

    def _further(self, hits: Sequence[Hit]) -> None:
        while hits:
            hits = self._group(hits, False, False)

    def _group(self, hits: Sequence[Hit], at_break: bool, near: bool) -> Sequence[Hit]:
        """Applies one group and gives the functions that fire after it."""
        state = self._state
        for subject in dict.fromkeys(hit.key[:2] for hit in hits):
            self._count(*subject)
        names = {hit.key[1] for hit in hits if hit.key[0] == "event"}
        result = self._written(names)
        solves = tuple(sorted((hit.key[1], hit.solves) for hit in hits))
        emptied = [hit.key[1] for hit in hits if hit.key[0] == "empty"]
        if emptied:
            self._records.append(GroupRecord(state.t, result.sequence, solves=solves))
            raise self._empty(emptied[0])
        self._assign(result.after, at_break)
        before = dict(state.held)
        if not at_break and all(_appears(hit) for hit in hits):
            attempts = 0
            further = self._kept(hits)
        else:
            attempts = self._reinitialised([hit for hit in hits if hit.key[0] != "event"], at_break)
            further = self._remembered(hits)
        self._seeded(hits, before)
        changes = self._changes(before)
        self._records.append(
            GroupRecord(
                state.t, result.sequence, changes, at_break, near, solves, attempts=attempts
            )
        )
        return further

    def _changes(
        self, before: Mapping[tuple[str, str], Any]
    ) -> tuple[tuple[str, str, str, str], ...]:
        """The coordinates that are not held at their value of `before`, as a record names them."""
        return tuple(
            self._change(subject[0], subject[1], value)
            for subject, value in before.items()
            if self._state.held[subject] != value and not self._without_material(*subject)
        )

    def _rerouted(self, before: Mapping[tuple[str, str], Any]) -> list[tuple[str, str, str, str]]:
        """The assignments that a point's opening changed."""
        return [change for change in self._changes(before) if change[0] == "phase_routing"]

    def _empty(self, volume: str) -> RunEndError:
        units = {v.id: v.unit for v in self._state.reader.volumes}
        return RunEndError(Coded("holdup_dormancy_unsupported", {"unit": units[volume]}))

    def _without_material(self, coordinate: str, subject: str) -> bool:
        """Whether `subject` is a point that opened dormant: the set it is held at is a label."""
        model = self._state.problem.model
        return coordinate == "phase_set" and bool(model.opened_dormant(subject))

    def _assign(self, after: Assigned, at_break: bool) -> None:
        """The parameters that the events wrote and the inputs on their segments after the group."""
        state = self._state
        state.assigned = after
        real = {s.id for s in state.spec.discrete_states if s.values is None}
        written = {k: v for k, v in after.parameters.items() if k in real}
        if written:
            state.problem.set_values(written)
        if at_break:
            state.segments = advanced(state.spec.time_inputs, state.segments, state.t)
        state.write_inputs(state.t)

    def _count(self, coordinate: str, subject: str) -> None:
        """Counts a firing; raises `event_chattering`."""
        state, numbers, key = self._state, self._policy.locator, (coordinate, subject)
        state.fired[key] = state.fired.get(key, 0) + 1
        allowed = 1 if coordinate == "event" else _AT_ONE_INSTANT
        firings, last = state.slides.get(key, (0, state.steps))
        firings = firings + 1 if state.steps - last <= numbers.slide_steps else 1
        state.slides[key] = (firings, state.steps)
        if state.fired[key] > allowed or firings >= numbers.slide_firings:
            name = subject if coordinate == "event" else f"{coordinate}:{subject}"
            raise RunEndError(Coded("event_chattering", {"event": name}))

    def _written(self, names: set[str]) -> GroupResult:
        """The writes of the declared events `names`, their values read before the group."""
        state = self._state
        events = group([(state.t, state.reader.events[name]) for name in names], 0.0)
        outputs = state.reader.outputs(state.x, state.t) if events else {}
        try:
            return applied(events, state.assigned, outputs, state.spec.discrete_states)
        except EventConflictError as error:
            raise RunEndError(error.coded) from error

    def _reinitialised(self, hits: Sequence[Hit], at_break: bool) -> int:
        """The held solve at the present instant; the number of attempts it took."""
        state = self._state
        before = dict(state.held)
        opening: dict[tuple[str, str], Any] = dict(before)
        for hit in hits:
            value = self._prescribed(hit)
            if hit.key[0] == "phase_set":  # another set has another assignment
                for unit in self._units_at(hit.key[1]):
                    opening.pop(("phase_routing", unit))
            if value is None:
                opening.pop(hit.key[:2], None)
            else:
                opening[hit.key[:2]] = value
        start = self._with_the_inputs(opening) if at_break else state.x
        result = self._held_solve(opening, start)
        state.held = state.signature(result.x, result.signature)
        self._restarted(result.x)
        self._readings = state.reader.readings(result.x)
        for hit in hits:
            if hit.key[0] != "phase_set":
                continue
            point = hit.key[1]
            state.unproven.add(point)
            if state.held["phase_set", point] == before["phase_set", point]:
                self._opened_past(hit)
        for point in state.past.keys() - {hit.key[1] for hit in hits}:  # a further group
            self._opened(point, state.past[point])
        return len(result.attempts)

    def _with_the_inputs(self, opening: dict[tuple[str, str], Any]) -> npt.NDArray[np.float64]:
        """The present state, with the flows that the inputs take to or from 0 at their values on
        the new segment, and `opening` with the zero-flow forms of that state. A line to 0 ends at
        1e-10 of its other end (R-1260). For a small feed that is within the tolerance of its
        specification: the solve would leave it, and the form with it (DECISION LINE08-F7-ZERO).
        Where the solve sees every such change, state and forms are left to it."""
        state, problem = self._state, self._state.problem
        crossing, hidden = {}, False
        given = input_values(state.spec.time_inputs, state.segments, state.t)
        for column, (value, tolerance) in problem.specified(given).items():
            now = float(state.x[problem.variable_ids.index(column)])
            if (now == 0.0) != (value == 0.0):
                crossing[column] = value
                hidden = hidden or abs(now - value) <= tolerance
        if not hidden:
            return state.x
        x = held_start(problem, state.x, crossing)
        keys = [key for key in opening if key[0] == ZERO_FLOW_FORM]
        forms = {key: problem.zero_flow_form(key[1], x) for key in keys}
        if all(opening[key] == form for key, form in forms.items()):
            return state.x
        opening.update(forms)
        return x

    def _held_solve(
        self, opening: Mapping[tuple[str, str], Any], x: npt.NDArray[np.float64]
    ) -> ContractResult:
        """The state `x` solved with its differential columns held, from `opening`; raises the end
        of the run where that has no answer."""
        state, problem = self._state, self._state.problem
        self._as_declared()
        pairs = state.spec.differential_map
        at = problem.variable_ids.index
        held = {pair.column: float(x[at(pair.column)]) for pair in pairs}
        operator = held_operator(problem, pairs, held)
        start = held_start(problem, x, held)
        result = solve(operator, start, self._policy.solve, trace=Trace(), opening=opening)
        if result.outcome == "BOUND_BLOCKED":
            self._as_declared()
            start = _off_bounds(problem, start, set(held))
            result = solve(operator, start, self._policy.solve, trace=Trace(), opening=opening)
        if not result.converged:
            turned = (
                self._outward(operator, result.x) if result.outcome == "BOUND_BLOCKED" else None
            )
            raise state.reversal(turned) if turned else _not_opened(state.t, result.outcome)
        return result

    def _outward(self, operator: CompiledProblem, x: npt.NDArray[np.float64]) -> str | None:
        """The outlet amount on its bound at `x` that Newton's direction takes past it, or `None`:
        after a jump of a back pressure the flow would be negative at once (R-1264)."""
        problem, scaling = self._state.problem, operator.scaling
        rows = np.array([scaling.row[r] for r in operator.row_ids])
        columns = np.array([scaling.column[v] for v in problem.variable_ids])
        try:
            _, step = newton_step(operator, x, rows, columns)
        except (DomainError, FlashError, LinearSolveFailedError, StepRefusedError):
            return None
        for k, name in enumerate(problem.variable_ids):
            if name in self._state.outlets and x[k] <= problem.lower_bounds[name] and step[k] < 0.0:
                return str(name)
        return None

    def _kept(self, hits: Sequence[Hit]) -> Sequence[Hit]:
        """The group of `hits` that are all phases that appear: the state is that of the step's end,
        and a point opens past it as after a held solve. Gives the other functions that fire; one
        of `hits` that fired from its band is still past it."""
        state = self._state
        self._restarted(state.x)
        self._readings = state.reader.readings(state.x)
        for hit in hits:
            state.unproven.add(hit.key[1])
            self._opened_past(hit)
        fired = {hit.key for hit in hits}
        return [hit for hit in self._remembered(hits) if hit.key not in fired]

    def _as_declared(self) -> None:
        """The declared rows in every place. The contract tells a problem only of the regimes and
        forms that differ from these, where a solve starts; here one problem has all the solves of
        a run, and the rows of a regime or a form that was left would stay."""
        problem = self._state.problem
        if any(coordinate == ZERO_FLOW_FORM for coordinate, _ in problem.coordinates):
            problem.open_forms(frozenset())
        for coordinate, subject in problem.coordinates:
            if coordinate == controller.COORDINATE:
                problem.open_regime(subject, controller.TRACKING)

    def _opened_past(self, hit: Hit) -> None:
        """The boundary itself is still in the old set, which was solved there: the point opens at
        the kernel's answer just past it. A method that answers stable states only refuses the set
        without a slot that has 1e-10 of the volume left; a set that appeared is seeded instead."""
        state, point = self._state, hit.key[1]
        beyond = None if hit.beyond is None else self._far_enough(hit, np.array(hit.beyond))
        past = hit.past
        if past is None and beyond is not None:
            past = state.problem.point_inputs(point, beyond)
        if past is None:
            return
        self._opened(point, past)
        if beyond is not None:
            state.past[point], state.beyond = past, beyond

    def _far_enough(self, hit: Hit, beyond: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
        """`beyond`, or further on the line from the event through it, up to a step's length, where
        the kernel first answers the set without the slot that left: in a large volume 1e-3 of a
        step moves the contents by less than the error of the line there (R-1263). `beyond` itself
        where no such state is found."""
        state, point, wanted = self._state, hit.key[1], self._prescribed(hit)
        if wanted is None:
            return beyond
        for times in _DISTANCES:
            ahead = state.x + times * (beyond - state.x)
            inputs = state.problem.point_inputs(point, ahead)
            try:
                if state.problem.model.discover(point, inputs).signature == wanted:
                    return ahead
            except (DomainError, FlashError):
                continue
        return beyond

    def _opened(self, point: str, inputs: tuple[float, ...]) -> None:
        """Opens `point` by its flash at `inputs`."""
        try:
            self._state.problem.model.open(point, inputs)
        except (DomainError, FlashError) as error:
            raise _not_opened(self._state.t, _REFUSED) from error
        self._now(point, inputs)

    def _prescribed(self, hit: Hit) -> Any:
        """The value a hit's coordinate opens at, `None` where its own test or the kernel says."""
        coordinate, subject, name = hit.key
        held = self._state.held[coordinate, subject]
        if coordinate == "phase_set":
            if hit.past is not None:
                return None
            return _without(held, name[1:]) if name.startswith("-") else held
        if coordinate == controller.COORDINATE:
            if held != controller.TRACKING:
                return controller.TRACKING
            limits = {"out_max": controller.SATURATED_HIGH, "out_min": controller.SATURATED_LOW}
            return limits[name]
        return None

    # -- after it ----------------------------------------------------------------------------------

    def _remembered(self, hits: Sequence[Hit]) -> Sequence[Hit]:
        """Every function read at the re-initialised state, its memory (R2, rule 1), and those that
        fire there. The functions of a coordinate that fired are new."""
        state = self._state
        fired = {hit.key for hit in hits}
        changed = {key[:2] for key in fired if key[0] != "event"}
        state.watches = {}
        watches = state.reader.read(state.x, state.t, state.held, state.past, self._readings)
        state.watches = watches  # each volume's mass is small against that of this state
        state.watches = state.reader.with_totals(watches, watches)
        further = []
        memory: dict[Key, Memory] = {}
        for key, w in state.watches.items():
            if w.band is None or w.value is None:
                if w.location == "bisection" and not w.holds:
                    further.append(self._again(key))
                continue
            old = None if key[:2] in changed else state.memory.get(key)
            memory[key], fires = _recalled(old, w.value, w.band, w.crossing)
            if fires:
                further.append(self._again(key))
        state.memory = memory
        return further

    def _again(self, key: Key) -> Hit:
        """A function that fires at an opening: the kernel gives a phase set there."""
        state = self._state
        past = state.problem.point_inputs(key[1], state.x) if key[0] == "phase_set" else None
        return Hit(key, 0.0, state.t, 0.0, 0, past)

    def _seeded(self, hits: Sequence[Hit], before: Mapping[tuple[str, str], Any]) -> None:
        """Opens the slots that appeared, for the next step. Not where a held solve found
        the new set itself: an event from the band is past the band, and there the closure's
        stability test already refuses the set `before` (a group with other events, R-1213)."""
        state = self._state
        for hit in hits:
            coordinate, point, name = hit.key
            if coordinate != "phase_set" or hit.past is not None or not name.startswith("+"):
                continue
            held = state.held[coordinate, point]
            if held != before[coordinate, point]:
                continue
            born, count = name[1:], 1
            while label(born) in held:
                count += 1
                born = f"{name[1:].partition('.')[0]}.{count}"
            self._open(point, phase_set((*held, label(born))))
            state.newborn[point] = born
            state.memory.pop(hit.key, None)

    def _open(self, point: str, phases: Any) -> None:
        state = self._state
        inputs = state.problem.point_inputs(point, state.x)
        try:
            state.problem.model.open_at(point, inputs, phases)
        except (DomainError, FlashError) as error:
            raise _not_opened(state.t, _REFUSED) from error
        self._now(point, inputs)

    def _now(self, point: str, inputs: tuple[float, ...]) -> None:
        """The held set of `point` is the one it is open at, since `inputs`, and the outlets that
        its phases leave by are assigned again."""
        state, problem = self._state, self._state.problem
        rendered = problem.model.signature(point) or ()
        state.held["phase_set", point] = tuple(label(name) for name in rendered)
        units = self._units_at(point)
        if not units:
            return
        bound, x = problem.compiled.points[point], state.x.copy()
        columns = [problem.variable_ids.index(v) for v in (*bound.amounts, *bound.spec_inputs)]
        x[columns] = inputs
        for unit in units:
            try:
                found = problem.phase_routing(unit, x).assignment
            except (DomainError, FlashError) as error:
                raise _not_opened(state.t, _REFUSED) from error
            problem.open_routing(unit, found)
            state.held["phase_routing", unit] = found

    def _units_at(self, point: str) -> list[str]:
        """The units whose outlets the phases of `point` are assigned to."""
        routed = self._state.problem.compiled.routed
        return [
            subject
            for coordinate, subject in self._state.held
            if coordinate == "phase_routing" and routed[subject].point == point
        ]

    def _change(self, coordinate: str, subject: str, before: Any) -> tuple[str, str, str, str]:
        after = self._state.held[coordinate, subject]
        return coordinate, subject, _rendered(coordinate, before), _rendered(coordinate, after)


def _appears(hit: Hit) -> bool:
    """A phase set's event that a step located, other than a slot that leaves."""
    coordinate, _, name = hit.key
    return coordinate == "phase_set" and not name.startswith("-") and hit.solves > 0


def _off_bounds(
    problem: Any, start: npt.NDArray[np.float64], held: Collection[str]
) -> npt.NDArray[np.float64]:
    """`start` with the free columns that are on their lower bound a little above it. A valve that
    closes at the event has its flow on the bound, and its opening a rounding past its limit: the
    first direction is then nothing but rounding, and one that points outward ends the solve."""
    moved = start.copy()
    for k, name in enumerate(problem.variable_ids):
        bound = problem.lower_bounds.get(name)
        if bound is not None and name not in held and moved[k] <= bound:
            moved[k] = bound + _OFF * problem.scaling.column[name]
    return moved


def _recalled(old: Memory | None, value: float, band: float, crossing: bool) -> tuple[Memory, bool]:
    """R2, rule 1: a function's memory after a group, `old` before it (`None`: it is new), and
    whether it fires there."""
    if old is None:
        first = Memory.first(value, band)
        return first, not crossing and first.state == "below"
    after, fires = old.grouped(value)
    return (old.fired(value) if fires and crossing else after), fires


def _rendered(coordinate: str, value: Any) -> str:
    if coordinate == "phase_set":
        return render_phase_set(value) if value else ""
    return str(value.render()) if coordinate == "phase_routing" else str(value)


def _without(held: tuple[PhaseId, ...], gone: str) -> tuple[PhaseId, ...]:
    """The set `held` less one slot. The slots of a family are numbered by position, so the last
    name of the family of `gone` goes; `open_at` finds the slot that has nothing left."""
    family = label(gone).family
    last = max(k for k, phase in enumerate(held) if phase.family == family)
    return held[:last] + held[last + 1 :]


def _not_opened(t: float, outcome: str) -> RunEndError:
    return RunEndError(Coded("reinitialisation_failed", {"outcome": outcome, "time": f"{t:.9g}"}))
