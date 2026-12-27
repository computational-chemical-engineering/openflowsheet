"""A run in time repeated with its recorded decisions (ADR 0067 D8, `forced_replay`; TX-design
section 7).

The recorded lengths, orders and start steps are imposed and nothing is tested for accuracy, so on
another platform the difference stays at rounding. Inside each step the events are looked for as in
the run itself. The replay writes a decision record of its own; the first entry in which the two do
not agree is `forced_replay_divergence(<seq>)`.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import zip_longest
from typing import TYPE_CHECKING, Any, Final

from openflowsheet.dynamic.control import ControlSettings, Imposed, ImposedControl
from openflowsheet.dynamic.decisions import DecisionLog
from openflowsheet.dynamic.stepper import RunProblem, RunResult, StepSettings, run
from openflowsheet.registry.tokens import Coded

if TYPE_CHECKING:
    from openflowsheet.dynamic.opening import Opening

__all__ = ["Replayed", "divergence", "forced_replay", "imposed"]

#: The refused attempts that gave another opening, and are made again.
_REOPENED: Final = ("kernel", "rejected")
#: How far a step's length may be from the recorded one, over that of its attempt: what the location
#: of an event leaves is far below it.
_LENGTH: Final = 1e-6

type Entry = Mapping[str, Any]


@dataclass(frozen=True)
class Replayed:
    result: RunResult
    entries: Sequence[Entry]
    divergence: Coded | None


def forced_replay(
    given: RunProblem,
    opening: Opening,
    settings: StepSettings,
    control: ControlSettings,
    entries: Sequence[Entry],
) -> Replayed:
    """The run whose whole decision record is `entries`, from its start. `settings` and `control`
    are the run's."""
    states = {s.id: s.initial for s in given.spec.discrete_states}
    log = DecisionLog(states)
    found = run(given, opening, settings, control=ImposedControl(imposed(entries), control, log))
    return Replayed(found, log.entries, divergence(entries, log.entries))


def imposed(entries: Sequence[Entry]) -> list[Imposed]:
    """The attempts to repeat: those that gave a step, and those that gave another opening."""
    found = []
    for entry in entries:
        numeric = entry["numeric"]
        step = entry["kind"] == "step"
        if step or (entry["kind"] == "step_rejected" and entry["r0"]["reason"] in _REOPENED):
            h = numeric["tried" if step else "h"]
            found.append(Imposed(h, numeric["order"], numeric["smallest"], numeric.get("start")))
    return found


def divergence(recorded: Sequence[Entry], replayed: Sequence[Entry]) -> Coded | None:
    """The first entry of `recorded` that the replay does not repeat. Refused attempts are not
    compared."""
    one, other = (
        [entry for entry in entries if entry["kind"] != "step_rejected"]
        for entries in (recorded, replayed)
    )
    for old, new in zip_longest(one, other):
        if old is None or new is None or not _same(old, new):
            seq = recorded[-1]["seq"] + 1 if old is None else old["seq"]
            return Coded("forced_replay_divergence", {"seq": str(seq)})
    return None


def _same(old: Entry, new: Entry) -> bool:
    if (old["kind"], old["r0"]) != (new["kind"], new["r0"]):
        return False
    if old["kind"] != "step":
        return True
    was, now = old["numeric"], new["numeric"]
    apart = abs(was["h"] - now["h"])
    return bool(was["order"] == now["order"] and apart <= _LENGTH * was["tried"])
