"""What a run in time carries from one accepted state to the next (design note F7-refresh 3.4's
checkpoint members: history, signature, assigned states, input segments, event states, slide
counters).

`RunState` is changed by the loop only at accepted states and at groups; a trial step reads it.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from typing import TYPE_CHECKING, Any, Final

from openflowsheet.dynamic.events import Assigned
from openflowsheet.dynamic.inputs import input_values, segments_at
from openflowsheet.dynamic.location import Memory
from openflowsheet.phase.labels import label
from openflowsheet.registry.tokens import Coded

if TYPE_CHECKING:
    import numpy as np
    import numpy.typing as npt

    from openflowsheet.dynamic.corrector import Solved
    from openflowsheet.dynamic.formula import HistoryRow
    from openflowsheet.dynamic.reader import Key, WatchReader
    from openflowsheet.dynamic.stepper import RunProblem
    from openflowsheet.dynamic.watch import Watch

__all__ = ["RunEndError", "RunState"]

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


class RunState:
    def __init__(
        self,
        given: RunProblem,
        reader: WatchReader,
        first: HistoryRow,
        entries: Sequence[tuple[str, str, str]],
    ) -> None:
        self.problem, self.spec, self.reader = given.problem, given.spec, reader
        #: The (unit, port) that each outlet amount leaves by.
        self.outlets = given.outlets
        self._outlets = {name: self.problem.variable_ids.index(name) for name in self.outlets}
        #: Each outlet amount's largest accepted flow in the run (`checkpointed`).
        self.largest: dict[str, float] = {}
        self.flowed(first.x)
        spec = given.spec
        self.history = [first]
        states = spec.discrete_states
        self.assigned = Assigned(
            {s.id: int(s.initial) for s in states if s.values is not None},
            {s.id: float(s.initial) for s in states if s.values is None},
        )
        self.segments = segments_at(spec.time_inputs, first.t)
        self.write_inputs(first.t)
        #: The held signature by (coordinate, subject), as `contract.solve` takes an opening.
        self.held: dict[tuple[str, str], Any] = self.signature(first.x, entries)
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

    @property
    def t(self) -> float:
        return self.history[0].t

    @property
    def x(self) -> npt.NDArray[np.float64]:
        return self.history[0].x

    def write_inputs(self, t: float) -> None:
        values = input_values(self.spec.time_inputs, self.segments, t)
        if values:
            self.problem.set_values(values)

    def write_assigned(self) -> None:
        """The parameters that are real-valued states, at their assigned values."""
        real = {s.id for s in self.spec.discrete_states if s.values is None}
        written = {k: v for k, v in self.assigned.parameters.items() if k in real}
        if written:
            self.problem.set_values(written)

    def flowed(self, x: npt.NDArray[np.float64]) -> None:
        """Keeps the largest flows, at the accepted state `x`."""
        for name, at in self._outlets.items():
            self.largest[name] = max(self.largest.get(name, 0.0), float(x[at]))

    def checkpointed(self) -> None:
        """The largest flows again from the present state, all that a resumed run knows of them."""
        self.largest = {}
        self.flowed(self.x)

    def turned(self, solved: Solved) -> tuple[str, ...]:
        """The columns that `solved` holds on their bound and whose flow has turned round."""
        return tuple(name for name, size in solved.held_back if size > self._still(name))

    def _still(self, name: str) -> float:
        if name not in self.outlets:
            return _REVERSED
        own = self.largest[name] / float(self.problem.scaling.column[name])
        return max(_REVERSED * own, _ROUNDING)

    def reversal(self, column: str) -> RunEndError:
        """The end of the run where the flow of the outlet amount `column` turns round."""
        unit, port = self.outlets[column]
        return RunEndError(Coded("outlet_flow_reversal", {"unit": unit, "port": port}))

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
            new = old.fired(w.value) if key in fired else old.stepped(w.value)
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

    def anchor(self) -> None:
        """Every opened point's opening at the accepted state (`MaterialModel.anchor`)."""
        for coordinate, subject in self.held:
            if coordinate == "phase_set":
                inputs = self.problem.point_inputs(subject, self.x)
                self.problem.model.anchor(subject, inputs)
