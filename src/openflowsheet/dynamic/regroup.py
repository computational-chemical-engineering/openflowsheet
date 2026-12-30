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

**The index** is judged at every held solve as at t0 (ADR 0066 D7, `index`): the structure at the
signature it ended with, the rank of the algebraic block at its state. A deficient block ends the
run `dae_index_unsupported`, also where the solve failed on the singular matrix itself; after
another failure the state is not one to judge the rank at. It does not end the run while a further
group follows at the instant: a feed that has just stopped is still in the form of a flow, whose
energy row is then empty, and the next group opens the other form. `GroupRecord.limitation` has the
notice of a block that is nearly singular.

**Guards.** A declared event fires once at an instant, an implied coordinate at most twice, and
`slide_firings` firings in a row are too many: `event_chattering(<event>)`. In a row: within
`slide_steps` accepted steps of the last one, and at most `slide_steps` times the smallest length or
`slide_factor` tau_ev after it. Steps alone do not say so: at a long step each firing of a right
cycle ends one.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Final

import numpy as np

from openflowsheet.compile.spec import DomainError
from openflowsheet.dynamic.corrector import StepRefusedError, newton_step
from openflowsheet.dynamic.events import Assigned, EventConflictError, GroupResult, applied, group
from openflowsheet.dynamic.found import Hit, Reopen
from openflowsheet.dynamic.held_state import refined
from openflowsheet.dynamic.index import BlockCondition, IndexGuard, IndexRefusedError
from openflowsheet.dynamic.inputs import advanced, input_values
from openflowsheet.dynamic.location import Memory
from openflowsheet.dynamic.operators import held_operator, held_start
from openflowsheet.dynamic.reopening import as_declared, rendered
from openflowsheet.dynamic.run_state import RunEndError, RunState
from openflowsheet.dynamic.zero_crossing import with_the_flows
from openflowsheet.dynamic.zero_passing import settled
from openflowsheet.material.phase_id import PhaseId, phase_set
from openflowsheet.numerics.linear import LinearSolveFailedError
from openflowsheet.numerics.solve_record import Trace
from openflowsheet.phase.contract import solve
from openflowsheet.phase.labels import label
from openflowsheet.phase.types import FlashError
from openflowsheet.registry.tokens import Coded
from openflowsheet.units_v2 import controller

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.dynamic.corrector import CorrectorSettings
    from openflowsheet.dynamic.reader import Key
    from openflowsheet.dynamic.row_corrector import RowCorrectorSettings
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
    """An R0 fact of the run. `events`: (event id, its writes) in the order applied; that of an
    exchange has the child's values. `changes`: (coordinate, subject, from, to), rendered; a point
    without material has no phase set (R-1260). `attempts`: of the held solve, 0 without one.
    `solves`: of each location, by the event's or the coordinate's name. `recorded`: the events had
    no action and nothing was re-initialised. `limitation`: `dae_index_near_singular` where the held
    solve's state has it.
    `algebraic`: the condition of the algebraic block at the state after the group (Q5.R11), in the
    set in which that was solved; `None` where the rows do not evaluate there.
    `jump`: (point, weights) after a start step, of each point whose set changed at the instant: how
    far h and P of the restart state are from the state before (TX-design 2.5).
    `exchanged`: the group of an exchange with a co-simulated unit; `events` is its one event."""

    t: float
    events: tuple[tuple[str, tuple[tuple[str, float], ...]], ...]
    changes: tuple[tuple[str, str, str, str], ...] = ()
    breakpoint: bool = False
    near_threshold: bool = False
    solves: tuple[tuple[str, int], ...] = ()
    recorded: bool = False
    attempts: int = 0
    limitation: Coded | None = None
    algebraic: BlockCondition | None = None
    jump: tuple[tuple[str, float], ...] = ()
    exchanged: bool = False

    @property
    def located(self) -> bool:
        return bool(self.solves)


class Regroup:
    def __init__(
        self,
        state: RunState,
        policy: DynamicPolicy,
        restarted: Callable[[npt.NDArray[np.float64]], None],
        records: list[GroupRecord],
        corrector: CorrectorSettings | RowCorrectorSettings,
    ) -> None:
        self._state, self._policy, self._corrector = state, policy, corrector
        self._restarted, self._records = restarted, records
        #: The controllers at the last re-initialised state.
        self._readings: dict[str, controller.Reading] = {}
        self._index = IndexGuard(state.problem, state.spec.differential_map)
        #: Of the last held solve: the notice, and the end of the run if no group follows.
        self._limitation: Coded | None = None
        self._deficient: RunEndError | None = None

    def judged(self) -> Coded | None:
        """The notice of the index at the present state; raises the end of the run."""
        try:
            return self._index.check_restart(self._state.x)
        except IndexRefusedError as error:
            raise RunEndError(error.coded) from error

    def at_start(self) -> None:
        """The functions at t0; a condition past its band there makes a group (R2, rule 1)."""
        self._further(self._remembered(()))

    def at(self, hits: Sequence[Hit], at_break: bool, near: bool) -> None:
        """The group at the accepted state."""
        self._further(self._group(hits, at_break, near))

    def exchanged(self, event: str, values: Mapping[str, float]) -> None:
        """The group of the generated `event` of an exchange (`exchange`), after every other one of
        the instant: the parameters `values` are written and the state is solved with them."""
        state = self._state
        state.write_inputs(state.t)
        state.problem.set_values(values)
        # a later event writes all that is assigned again
        held = {name: values.get(name, v) for name, v in state.assigned.parameters.items()}
        state.assigned = replace(state.assigned, parameters=held)
        before = dict(state.held)
        attempts = self._reinitialised((), values)
        further = self._remembered(())
        limitation = None if further else self._at_the_end()
        found = GroupRecord(
            state.t,
            ((event, tuple(values.items())),),
            self._changes(before),
            attempts=attempts,
            limitation=limitation,
            algebraic=self._condition(),
            exchanged=True,
        )
        self._records.append(found)
        self._further(further)

    def recorded(self, hits: Sequence[Hit]) -> None:
        """Located events without an action."""
        for hit in sorted(hits, key=lambda hit: (hit.t, hit.key)):
            events, solves = ((hit.key[1], ()),), ((hit.key[1], hit.solves),)
            self._records.append(GroupRecord(hit.t, events, solves=solves, recorded=True))

    def jumped(self, jump: tuple[tuple[str, float], ...]) -> None:
        """The first step from the last group's state is accepted."""
        self._records[-1] = replace(self._records[-1], jump=jump)

    def stepped(self, normal: float, smallest: float) -> None:
        """After an accepted step, of an attempt whose length was `normal` and which might have been
        shortened to `smallest`: the firings that a next one would not follow in a row are
        forgotten."""
        state, numbers = self._state, self._policy.locator
        tau_ev = numbers.group_factor * numbers.c_loc_algebraic * (abs(state.t) + normal)
        soon = max(numbers.slide_steps * smallest, numbers.slide_factor * tau_ev)
        for key, (_, steps) in list(state.slides.items()):
            if state.steps - steps > numbers.slide_steps or state.t - state.slid[key] > soon:
                del state.slides[key], state.slid[key]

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
                state.memory[key] = Memory("in_band")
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
            attempts, self._limitation, self._deficient = 0, None, None
            further = self._kept(hits)
        else:
            given = self._new_values(result, at_break)
            attempts = self._reinitialised([hit for hit in hits if hit.key[0] != "event"], given)
            further = self._remembered(hits)
        limitation = None if further else self._at_the_end()
        condition = self._condition()
        self._seeded(hits, before)
        found = GroupRecord(
            state.t,
            result.sequence,
            self._changes(before),
            at_break,
            near,
            solves,
            attempts=attempts,
            limitation=limitation,
            algebraic=condition,
        )
        self._records.append(found)
        return further

    def _condition(self) -> BlockCondition | None:
        try:
            return self._index.algebraic_condition(self._state.x)
        except (DomainError, FlashError):
            return None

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
        state.write_assigned()
        if at_break:
            state.segments = advanced(state.spec.time_inputs, state.segments, state.t)
        state.write_inputs(state.t)

    def _count(self, coordinate: str, subject: str) -> None:
        """Counts a firing; raises `event_chattering`."""
        state, numbers, key = self._state, self._policy.locator, (coordinate, subject)
        state.fired[key] = state.fired.get(key, 0) + 1
        allowed = 1 if coordinate == "event" else _AT_ONE_INSTANT
        firings = state.slides.get(key, (0, 0))[0] + 1
        state.slides[key], state.slid[key] = (firings, state.steps), state.t
        if state.fired[key] > allowed or firings >= numbers.slide_firings:
            name = subject if coordinate == "event" else f"{coordinate}:{subject}"
            raise RunEndError(Coded("event_chattering", {"event": name}))

    def _written(self, names: set[str]) -> GroupResult:
        """The writes of the declared events `names`, their values read before the group: with the
        inputs at its instant, where the location of a later event has left them elsewhere."""
        state = self._state
        state.write_inputs(state.t)
        events = group([(state.t, state.reader.events[name]) for name in names], 0.0)
        outputs = state.reader.outputs(state.x, state.t) if events else {}
        try:
            return applied(events, state.assigned, outputs, state.spec.discrete_states)
        except EventConflictError as error:
            raise RunEndError(error.coded) from error

    def _new_values(self, result: GroupResult, at_break: bool) -> dict[str, float]:
        """The parameters that the group wrote, and those of the inputs at a breakpoint."""
        state = self._state
        inputs = input_values(state.spec.time_inputs, state.segments, state.t) if at_break else {}
        return {name: value for _, writes in result.sequence for name, value in writes} | inputs

    def _reinitialised(self, hits: Sequence[Hit], given: Mapping[str, float]) -> int:
        """The held solve at the present instant, at which the parameters `given` have new values;
        the number of attempts it took."""
        state = self._state
        before = dict(state.held)
        opening = self._opening(hits)
        start = with_the_flows(state, opening, given)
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

    def _opening(self, hits: Sequence[Hit]) -> dict[tuple[str, str], Any]:
        """The held signature with what `hits` prescribe."""
        opening: dict[tuple[str, str], Any] = dict(self._state.held)
        for hit in hits:
            value = self._prescribed(hit)
            if hit.key[0] == "phase_set":  # another set has another assignment
                for unit in self._units_at(hit.key[1]):
                    opening.pop(("phase_routing", unit))
            if value is None:
                opening.pop(hit.key[:2], None)
            else:
                opening[hit.key[:2]] = value
        return opening

    def _held_solve(
        self, opening: Mapping[tuple[str, str], Any], x: npt.NDArray[np.float64]
    ) -> ContractResult:
        """The state `x` solved with its differential columns held, from `opening`, and `refined`;
        raises the end of the run where that has no answer."""
        state, problem = self._state, self._state.problem
        as_declared(problem)
        pairs = state.spec.differential_map
        at = problem.variable_ids.index
        held = {pair.column: float(x[at(pair.column)]) for pair in pairs}
        operator = held_operator(problem, pairs, held)
        start = held_start(problem, x, held)
        result = self._solved(operator, start, opening)
        if result.outcome == "BOUND_BLOCKED":
            result = self._at_rest(held, start, opening) or result
        if result.outcome == "BOUND_BLOCKED":
            as_declared(problem)
            start = _off_bounds(problem, start, set(held))
            result = self._solved(operator, start, opening)
            result = self._limited(operator, start, opening, result)
        if not result.converged:
            self._judge(result, result.x)
            self._at_the_end()
            turned = (
                self._outward(operator, result.x) if result.outcome == "BOUND_BLOCKED" else None
            )
            raise state.reversal(turned) if turned else _not_opened(state.t, result.outcome)
        x = refined(problem, pairs, settled(problem, result.x), self._corrector)
        self._judge(result, x)
        return replace(result, x=x)

    def _at_rest(
        self,
        held: Mapping[str, float],
        start: npt.NDArray[np.float64],
        opening: Mapping[tuple[str, str], Any],
    ) -> ContractResult | None:
        """The solve for outlets that are at rest: the law of one may ask for a flow back into the
        unit that is less than its row's tolerance, and a solve that starts on the bound is blocked
        there. Here such a flow may go below 0 by about that much, and is then 0. `None` where no
        outlet rests, or where the solve or a row does not hold: a flow may then have turned."""
        state, problem = self._state, self._state.problem
        place = {name: problem.variable_ids.index(name) for name in state.outlets}
        resting = [n for n, at in place.items() if start[at] == 0.0 and state.rests(n)]
        if not resting:
            return None
        lower = {name: -_OFF * problem.scaling.column[name] for name in resting}
        operator = held_operator(problem, state.spec.differential_map, held, lower)
        as_declared(problem)
        result = self._solved(operator, start, opening)
        if not result.converged:
            return None
        x = np.array(result.x)
        for name in resting:
            x[place[name]] = max(0.0, x[place[name]])
        rows = zip(operator.row_ids, operator.residual(x), strict=True)
        if any(abs(value) > operator.row_tolerance[row] for row, value in rows):
            return None
        return replace(result, x=x)

    def _limited(
        self,
        operator: Any,
        start: npt.NDArray[np.float64],
        opening: Mapping[tuple[str, str], Any],
        result: ContractResult,
    ) -> ContractResult:
        """`result`, or where it is blocked the solve in the regimes that admit u (F7-rulings 1.1).

        r is held, so a jump of the setpoint may take u of a loop that tracks past a limit. The
        valve would then draw a negative flow, and the solve is blocked at the bound before a
        regime is judged. Such a loop opens at its limit. One loop may move another: again, with no
        joint regime twice. A flow that is blocked with every loop inside its limits does turn."""
        tried: list[dict[tuple[str, str], str]] = []
        while result.outcome == "BOUND_BLOCKED":
            now = {(c, s): value for c, s, value in result.signature if c == controller.COORDINATE}
            readings = self._state.reader.readings(result.x)
            admitting = now | {
                key: _limit(readings[key[1]]) or value
                for key, value in now.items()
                if value == controller.TRACKING
            }
            if admitting in (now, *tried):
                break
            tried.append(admitting)
            as_declared(self._state.problem)
            result = self._solved(operator, start, {**opening, **admitting})
        return result

    def _solved(
        self, operator: Any, start: npt.NDArray[np.float64], opening: Mapping[tuple[str, str], Any]
    ) -> ContractResult:
        """The contract's solve of `operator`; the kernel is asked once in a line search whose
        restart is settled (ADR 0064 Amendment 13)."""
        return solve(
            operator,
            start,
            self._policy.solve,
            trace=Trace(),
            opening=opening,
            kernel_once=True,
        )

    def _judge(self, result: ContractResult, x: npt.NDArray[np.float64]) -> None:
        """The index at the end `x` of a held solve: its notice, or the end of the run where the
        algebraic block is deficient."""
        self._limitation = self._deficient = None
        singular = result.outcome == "LINEAR_SOLVE_FAILED"
        try:
            if result.signature or result.converged:  # else no point is open
                self._index.check_structure(result.signature)
            if singular:
                self._index.check_algebraic(x)
            if result.converged:
                self._limitation = self._index.check_restart(x)
        except IndexRefusedError as error:
            self._deficient = RunEndError(error.coded)
        except (DomainError, FlashError):  # the end of a failed solve need not evaluate
            if result.converged:
                raise

    def _at_the_end(self) -> Coded | None:
        """The notice of the last held solve; raises the end of the run that it asks for."""
        if self._deficient is not None:
            raise self._deficient
        return self._limitation

    def _outward(self, operator: CompiledProblem, x: npt.NDArray[np.float64]) -> str | None:
        """The outlet amount on its bound at `x` that Newton's direction takes past it, or `None`:
        after a jump of a back pressure the flow would be negative at once (R-1264)."""
        problem, scaling = self._state.problem, operator.scaling
        rows = np.array([scaling.row[r] for r in operator.row_ids])
        columns = np.array([scaling.column[v] for v in problem.variable_ids])
        lower = np.array([problem.lower_bounds.get(v, -np.inf) for v in problem.variable_ids])
        try:
            _, step = newton_step(operator, x, rows, columns, lower)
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
        return coordinate, subject, rendered(coordinate, before), rendered(coordinate, after)


def _appears(hit: Hit) -> bool:
    """A phase set's event that a step located, other than a slot that leaves."""
    coordinate, _, name = hit.key
    return coordinate == "phase_set" and not name.startswith("-") and hit.solves > 0


def _limit(reading: controller.Reading) -> str | None:
    """The regime of the limit that the unlimited output is past, by however little."""
    if reading.limited > reading.out_max:
        return controller.SATURATED_HIGH
    return controller.SATURATED_LOW if reading.limited < reading.out_min else None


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
    after, fires = old.grouped(value, band)
    return (old.fired(value) if fires and crossing else after), fires


def _without(held: tuple[PhaseId, ...], gone: str) -> tuple[PhaseId, ...]:
    """The set `held` less one slot. The slots of a family are numbered by position, so the last
    name of the family of `gone` goes; `open_at` finds the slot that has nothing left."""
    family = label(gone).family
    last = max(k for k, phase in enumerate(held) if phase.family == family)
    return held[:last] + held[last + 1 :]


def _not_opened(t: float, outcome: str) -> RunEndError:
    return RunEndError(Coded("reinitialisation_failed", {"outcome": outcome, "time": f"{t:.9g}"}))
