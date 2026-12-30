"""What a run in time carries from one accepted state to the next (design note F7-refresh 3.4's
checkpoint members: history, signature, assigned states, input segments, event states; and the
outlets' largest flows).

The rows hold s, the time since the last restart, and `t_r` the global time of that restart. The
global time is formed from the two for each use, and serves inputs, stops, events and output only
(`docs/design/TX-design.md` 2.1).

`RunState` is changed by the loop only at accepted states and at groups; a trial step reads it.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Collection, Mapping, Sequence
from typing import TYPE_CHECKING, Any, Final

import numpy as np

from openflowsheet.dynamic.formula import ROWS_KEPT, HistoryRow
from openflowsheet.dynamic.inputs import breakpoints, input_values, segments_at
from openflowsheet.dynamic.location import Memory
from openflowsheet.dynamic.reopening import rendered
from openflowsheet.dynamic.start import Origin, Start, StartRow
from openflowsheet.phase.labels import label
from openflowsheet.registry.tokens import Coded
from openflowsheet.units_v2 import controller

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.dynamic.corrector import Solved
    from openflowsheet.dynamic.events import Assigned
    from openflowsheet.dynamic.reader import Key, WatchReader
    from openflowsheet.dynamic.slope import Slope
    from openflowsheet.dynamic.stepper import RunProblem
    from openflowsheet.dynamic.watch import Watch

__all__ = ["RunEndError", "RunState", "refusal_of"]

#: The coordinates whose groups may keep the state that was solved in the set before.
_SETS: Final = ("phase_set", "phase_routing")
#: A flow held on its bound against its row by more than this part of the outlet's own largest flow
#: (of the column's scale for another column) has turned round. At the event that closes a valve it
#: is what tau_loc leaves.
_REVERSED: Final = 1e-6
#: The same for an outlet that never had a flow, in the column's scale: what rounding leaves.
_ROUNDING: Final = 1e-12


class RunEndError(Exception):
    """The typed end of a run before its horizon."""

    def __init__(self, coded: Coded) -> None:
        super().__init__(f"{coded.code}({', '.join(coded.params.values())})")
        self.coded = coded


def refusal_of(error: Exception) -> Coded | None:
    """The typed refusal in an error of the flowsheet itself: that of a point whose method does not
    answer (`StatePointRefusedError`), or the first one of a set that a unit does not run in, such
    as a second phase in a reactor (`V2RunRefusedError`, which has them as `refusals`)."""
    found = [getattr(error, "coded", None), *getattr(error, "refusals", ())]
    return next((coded for coded in found if isinstance(coded, Coded)), None)


class RunState:
    def __init__(
        self,
        given: RunProblem,
        reader: WatchReader,
        first: HistoryRow,
        entries: Sequence[tuple[str, str, str]],
        t_r: float,
    ) -> None:
        """At the row `first`, `first.s` after the restart at `t_r`."""
        self.problem, self.spec, self.reader = given.problem, given.spec, reader
        #: The (unit, port) that each outlet amount leaves by.
        self.outlets = given.outlets
        self._outlets = {name: self.problem.variable_ids.index(name) for name in self.outlets}
        #: Each outlet amount's largest accepted flow in the run, that before a checkpoint included.
        self.largest: dict[str, float] = {}
        self.flowed(first.x)
        spec = given.spec
        self.history = [first]
        #: The slope at a restart and the start step behind its state, until the first step from
        #: there is accepted.
        self.slope: Slope | None = None
        self.start: Start | None = None
        #: The start step that the newest row, a first accepted step, was made from.
        self.began: StartRow | None = None
        #: The state at t0, and the largest closure of each balance over the accepted steps
        #: (`Ledger.closures`).
        self.opened = first.x
        self.closure: npt.NDArray[np.float64] = np.zeros(len(given.balances))
        self._breaks = frozenset(breakpoints(spec.time_inputs))
        self._exchanges = frozenset(given.exchange.times[:-1] if given.exchange else ())
        self.stops = sorted(self._breaks | self._exchanges)
        self.t_r = t_r
        self.stop = self._stop_after(self.t_r)
        self.assigned: Assigned = spec.assigned
        self.segments = segments_at(spec.time_inputs, self.t_r)
        self.write_inputs(self.t_r)
        #: The held signature by (coordinate, subject), as `contract.solve` takes an opening.
        self.held: dict[tuple[str, str], Any] = self.signature(first.x, entries)
        #: The state at the last restart as it was solved.
        self.origin = Origin(first, self.sets())
        self.watches: Mapping[Key, Watch] = {}
        self.memory: dict[Key, Memory] = {}
        #: A point's slot that opened at the seed and has not been in an accepted step.
        self.newborn: dict[str, str] = {}
        #: Points whose set a group prescribed: the stability test judges them after one step.
        self.unproven: set[str] = set()
        #: The points open at a set that begins just past the present state and may refuse it, with
        #: the inputs they opened at, and the state there: the next step's iteration starts from it.
        self.past: dict[str, tuple[float, ...]] = {}
        self.beyond: npt.NDArray[np.float64] | None = None
        self.steps = 0
        #: By (coordinate, subject): firings in a row and the accepted steps at the last one, while
        #: the next may follow it (`Regroup.stepped`), and the time of the last one. No checkpoint
        #: is written while there is one.
        self.slides: dict[tuple[str, str], tuple[int, int]] = {}
        self.slid: dict[tuple[str, str], float] = {}
        #: Firings by (coordinate, subject) at the present instant.
        self.fired: dict[tuple[str, str], int] = {}
        #: Armed functions that are in their band since: a touch or an event will follow.
        self.touching: set[Key] = set()
        self._touched: list[Key] = []

    def _stop_after(self, t: float) -> float:
        """The first breakpoint or exchange after `t`, or the horizon."""
        after = bisect_right(self.stops, t)
        return min([self.spec.horizon.t_end, *self.stops[after : after + 1]])

    def rendered(self) -> list[tuple[str, str, str]]:
        """The held signature, as documents have it."""
        return [(*key, rendered(key[0], value)) for key, value in self.held.items()]

    def sets(self) -> dict[tuple[str, str], Any]:
        """The phase sets and the routings that are open."""
        return {key: held for key, held in self.held.items() if key[0] in _SETS}

    def restart(self, row: HistoryRow) -> None:
        """The history is `row` alone, at s = 0 of the present instant, solved in the present
        sets."""
        self.t_r = self.t
        self.stop, self.history = self._stop_after(self.t_r), [row]
        self.slope, self.start = None, None
        self.origin = Origin(row, self.sets())

    def drop_slope(self) -> None:
        """Before a further group and the first step: the slope and a start step were made in the
        set that is left. The state is the origin's again, and they are made anew (TX-design
        2.5)."""
        if self.start is not None:
            self.beyond = self.start.beyond
        if self.slope is not None:
            self.slope, self.start, self.history = None, None, [self.origin.row]

    def lay_slope(self, h: float) -> None:
        """Puts the slope row of a first step of length `h` in the history, in place of that of an
        attempt before it."""
        if self.slope is not None:
            self.history = [self.history[0], self.slope.row(self.history[0], h)]

    def accept(self, row: HistoryRow, lost: Collection[str] = ()) -> None:
        """`row` is the newest one. The differential columns `lost` to underflow are +0.0 in every
        row: a formula of order 2 would read 1e-307 from an older one and ask for an amount that
        cannot be held (TX-design section 3, rule 4)."""
        self.history = [row, *self.history][:ROWS_KEPT]
        self.slope, self.start, self.began = None, None, None
        if lost:
            pairs = self.spec.differential_map
            places = [k for k, pair in enumerate(pairs) if pair.column in lost]
            columns = [self.problem.variable_ids.index(pairs[k].column) for k in places]
            self.history = [old.without(columns, places) for old in self.history]

    @property
    def s_stop(self) -> float:
        """The s of the next stop."""
        return self.stop - self.t_r

    def time(self, s: float) -> float:
        """The global time at `s`. The stop is met at its own s and has its own time; an instant
        before it whose rounded time is not below the stop is at the stop."""
        return self.stop if s >= self.s_stop else min(self.t_r + s, self.stop)

    def at_break(self, t: float) -> bool:
        """Whether a step that ends at `t` ends at a breakpoint. After a restart there `t` may still
        round to the breakpoint that is past."""
        return t == self.stop and t in self._breaks

    def at_exchange(self, t: float) -> bool:
        """The same for an exchange with a co-simulated unit."""
        return t == self.stop and t in self._exchanges

    @property
    def t(self) -> float:
        return self.time(self.history[0].s)

    @property
    def x(self) -> npt.NDArray[np.float64]:
        return self.history[0].x

    def write_inputs(self, t: float) -> None:
        values = input_values(self.spec.time_inputs, self.segments, t)
        if values:
            self.problem.set_values(values)

    def write_assigned(self) -> None:
        """The parameters that events may write, at their present values."""
        if self.assigned.parameters:
            self.problem.set_values(self.assigned.parameters)

    def flowed(self, x: npt.NDArray[np.float64]) -> None:
        """Keeps the largest flows, at the accepted state `x`."""
        for name, at in self._outlets.items():
            self.largest[name] = max(self.largest.get(name, 0.0), float(x[at]))

    def turned(self, solved: Solved) -> tuple[str, ...]:
        """The columns that `solved` holds on their bound and whose flow has turned round."""
        return tuple(name for name, size in solved.held_back if size > self._still(name))

    def leaves(self, name: str, solved: Solved) -> bool:
        """Whether the flow of the outlet amount `name` is past 0 at `solved`. It does not turn
        round where a loop that tracks is past a limit: its valve shuts."""
        return name in dict(solved.held_back) and self._within(solved.x)

    def rests(self, name: str) -> bool:
        """Whether the flow of the outlet amount `name` is 0 at the present state."""
        return float(self.x[self._outlets[name]]) == 0.0

    def crosses(self, solved: Solved, watches: Mapping[Any, Watch]) -> bool:
        """Whether `solved` is past an instant that is located in its step: the reversal of an
        outlet's flow, or the limit at which a loop shuts the outlet's valve."""
        limits = (w for key, w in watches.items() if key[0] == controller.COORDINATE)
        if any(limit.state == "below" for limit in limits):
            return True
        turned = set(self.turned(solved)) & self.outlets.keys()
        return any(self.leaves(name, solved) for name in self.outlets) or (
            bool(turned) and self._within(solved.x)
        )

    def _within(self, x: npt.NDArray[np.float64]) -> bool:
        """Whether every loop that tracks has its unlimited output between its limits at `x`."""
        return all(
            reading.out_min <= reading.limited <= reading.out_max
            for name, reading in self.reader.readings(x).items()
            if self.held[controller.COORDINATE, name] == controller.TRACKING
        )

    def open_part(self, x: npt.NDArray[np.float64]) -> float:
        """The largest algebraic row at `x`, over its tolerance."""
        problem = self.problem
        balances = {pair.row for pair in self.spec.differential_map}
        rows = zip(problem.row_ids, problem.residual(x), strict=True)
        return float(max(abs(f) / problem.row_tolerance[r] for r, f in rows if r not in balances))

    def _still(self, name: str) -> float:
        if name not in self.outlets:
            return _REVERSED
        own = self.largest[name] / float(self.problem.scaling.column[name])
        return max(_REVERSED * own, _ROUNDING)

    def reversal(self, column: str) -> RunEndError:
        """The end of the run where the flow of the outlet amount `column` turns round."""
        unit, port = self.outlets[column]
        return RunEndError(Coded("outlet_flow_reversal", {"unit": unit, "port": port}))

    def witnessed(self, x: npt.NDArray[np.float64]) -> dict[str, tuple[float, ...]]:
        """The points whose set a group prescribed and the stability test refuses at `x`, the state
        that was solved in it, with their inputs there."""
        found = {point: self.problem.point_inputs(point, x) for point in sorted(self.unproven)}
        model = self.problem.model
        return {p: at for p, at in found.items() if model.stability(p, at).witness is not None}

    def signature(
        self, x: npt.NDArray[np.float64], entries: Sequence[tuple[str, str, str]]
    ) -> dict[tuple[str, str], Any]:
        """The value of every implied coordinate as the problem is opened now, at its state `x`;
        `entries` is the rendered signature of the solve that opened it (`ContractResult`)."""
        found: dict[tuple[str, str], Any] = {}
        for coordinate, subject, rendering in entries:
            value: Any = rendering
            if coordinate == "phase_set":
                signature = self.problem.model.signature(subject) or ()
                value = tuple(label(name) for name in signature)
            elif coordinate == "phase_routing":
                value = self.problem.phase_routing(subject, x).assignment
            found[coordinate, subject] = value
        return found

    def read(self, x: npt.NDArray[np.float64], t: float) -> Mapping[Key, Watch]:
        read = self.reader.read(x, t, self.held)
        return self.reader.with_totals(read, self.watches)

    def stepped(self, watches: Mapping[Key, Watch], fired: Collection[Key]) -> None:
        """The functions at the end of an accepted step, those that `fired` in it included."""
        self.steps += 1
        self.fired, self.newborn, self.unproven = {}, {}, set()
        self.past, self.beyond = {}, None
        self.watches, before = self.reader.with_totals(watches, watches), self.memory
        self.memory = {}
        for key, w in watches.items():
            if w.band is None or w.value is None:
                continue
            old = before.get(key) or Memory.first(w.value, w.band)
            new = old.fired(w.value) if key in fired else old.stepped(w.value, w.band)
            self.memory[key] = new
            self._note_touch(key, old.state, new.state)

    def _note_touch(self, key: Key, old: str, new: str) -> None:
        if (old, new) == ("armed", "in_band"):
            self.touching.add(key)
        elif new != "in_band" and key in self.touching:
            self.touching.remove(key)
            if new == "armed":
                self._touched.append(key)

    def touches(self, t: float) -> list[tuple[float, Key]]:
        found, self._touched = [(t, key) for key in self._touched], []
        return found

    def in_band(self) -> list[Coded]:
        """`event_in_band` of each declared event whose function is within its band at the present
        state: whether it happened cannot be said."""
        kept = {
            key[1]
            for key, memory in self.memory.items()
            if key[0] == "event" and memory.state == "in_band"
        }
        return [
            Coded("event_in_band", {"event": name}) for name in self.reader.events if name in kept
        ]

    def anchor(self) -> None:
        """Every opened point's opening at the accepted state (`MaterialModel.anchor`)."""
        for coordinate, subject in self.held:
            if coordinate == "phase_set":
                inputs = self.problem.point_inputs(subject, self.x)
                self.problem.model.anchor(subject, inputs)
