"""A run in time repeated with its recorded decisions (ADR 0067 D8, `forced_replay`; TX-design
section 7).

The recorded lengths, orders and start steps are imposed and nothing is tested for accuracy, so on
another platform the difference stays at rounding. Inside each step the events are looked for as in
the run itself. The replay writes a decision record of its own; the first entry in which the two do
not agree is `forced_replay_divergence(<seq>)`.

Of a run with a co-simulated unit the replay makes no child. `Recorded` stands in its place and
gives the values of the exchange record, after it has compared the time, the length and what it
receives exactly. At the first that differs the replay ends
`time_step_refused(exchange_differs_from_record)`, whose detail names the exchange.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from itertools import zip_longest
from typing import TYPE_CHECKING, Any, Final

from openflowsheet.dynamic.control import ControlSettings, Imposed, ImposedControl
from openflowsheet.dynamic.decisions import DecisionLog
from openflowsheet.dynamic.exchange import Exchanged, Given, RecordDiffersError
from openflowsheet.dynamic.exchange_record import exchanges_in
from openflowsheet.dynamic.stepper import Along, RunProblem, RunResult, StepSettings, run
from openflowsheet.registry.tokens import Coded

if TYPE_CHECKING:
    from openflowsheet.dynamic.opening import Opening

__all__ = ["Recorded", "Replayed", "divergence", "forced_replay", "imposed", "recorded"]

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


class Recorded:
    """The child whose exchanges are `made`; it has no state of its own."""

    def __init__(self, made: Sequence[Exchanged]) -> None:
        self._made, self._count = made, 0

    def start(self, t0: float, received: Mapping[str, float]) -> None: ...

    def advance(self, t: float, h: float, received: Mapping[str, float]) -> Given:
        """Raises `RecordDiffersError` where the record has another exchange here."""
        at = self._count
        if at == len(self._made):
            raise RecordDiffersError(f"exchange {at} at t = {t!r} s is not in the record")
        one, self._count = self._made[at], at + 1
        asked = {"t": t, "h": h, **{f"received {name}": v for name, v in received.items()}}
        had = {"t": one.t, "h": one.until - one.t}
        had |= {f"received {name}": v for name, v in one.received.items()}
        for name in [*had, *asked]:
            if had.get(name) != asked.get(name):
                raise RecordDiffersError(
                    f"exchange {at} at t = {t!r} s differs from the record: {name} is "
                    f"{asked.get(name)!r}, recorded {had.get(name)!r}"
                )
        return Given(one.mean, one.end)

    def export_state(self) -> bytes | None:
        return None

    def restore(self, state: bytes) -> None:
        raise ValueError("the child of a replay has no state")

    def close(self) -> None: ...


def recorded(given: RunProblem, exchanges: Mapping[str, Any]) -> RunProblem:
    """`given` with the values of the whole exchange record `exchanges` in place of its child. It
    serves one run."""
    assert given.exchange is not None  # the record is of such a run
    child = Recorded(exchanges_in(exchanges))
    return replace(given, exchange=replace(given.exchange, child=child))


def forced_replay(
    given: RunProblem,
    opening: Opening,
    settings: StepSettings,
    control: ControlSettings,
    entries: Sequence[Entry],
) -> Replayed:
    """The run whose whole decision record is `entries`, from its start. `settings` and `control`
    are the run's. Of a run with a co-simulated unit `given` is what `recorded` gives, else this
    raises `ValueError`: a replay never makes the unit's own child."""
    if given.exchange is not None and not isinstance(given.exchange.child, Recorded):
        raise ValueError("a replay takes the exchanges from their record")
    log = DecisionLog(given.spec.assigned.values)
    along = Along(control=ImposedControl(imposed(entries), control, log))
    found = run(given, opening, settings, along)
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
