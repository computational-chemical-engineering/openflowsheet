"""The decision record of a run in time (ADR 0067 D8; `schemas/decision-record.schema.json`).

A `DecisionLog` is given to the run's control (`ErrorControl.log`). The loop writes to it, in the
order in which they happen: `step` for each accepted step, `step_rejected` for each attempt that was
not, and at each instant that ends in a group its `event` entries, then `segment` and `reinit` where
the integrator starts again. The `r0` members are the run's facts, which every platform repeats; the
`numeric` ones are records of this run.

It is a record only: a run with a log has the bits of a run without one.

An event entry's id is the event's, or `<coordinate>:<subject>` where a discrete state changed by
itself. `read_entries` reads the record back.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Final

from openflowsheet.canonical import canonical_json
from openflowsheet.schema_check import validate_document

if TYPE_CHECKING:
    from openflowsheet.dynamic.control import Proposal
    from openflowsheet.dynamic.regroup import GroupRecord
    from openflowsheet.dynamic.trials import Trial

__all__ = [
    "DECISION_FORMAT",
    "PART_ENTRIES",
    "DecisionLog",
    "DecisionParts",
    "events_in",
    "part_name",
    "read_entries",
]

DECISION_FORMAT: Final = "openflowsheet-decision-record-v1"
SCHEMA: Final = "decision-record.schema.json"
#: D8: the most entries of a part.
PART_ENTRIES: Final = 10_000

type Entry = dict[str, Any]
type Signature = Sequence[tuple[str, str, str]]


def part_name(index: int) -> str:
    """The file of part `index` under the run's directory."""
    return f"decision-records/part-{index:04d}.json"


@dataclass
class DecisionLog:
    """`states` are the discrete states as the run has them where the log begins. A resumed run's
    log goes on from the counters of the one before (`follow`)."""

    states: dict[str, Any] = field(default_factory=dict)
    entries: list[Entry] = field(default_factory=list)
    #: The entries, the instants and the segments before this log.
    earlier: tuple[int, int, int] = (0, 0, 0)
    _groups: int = 0
    _segments: int = 0

    def follow(self, entries: Sequence[Mapping[str, Any]], groups: int) -> None:
        """Goes on after `entries`, those of the whole run before, which had `groups` instants."""
        segments = sum(entry["kind"] == "segment" for entry in entries)
        self.earlier = (len(entries), groups, segments)

    def _add(self, kind: str, r0: Mapping[str, Any], numeric: Mapping[str, Any]) -> None:
        seq = self.earlier[0] + len(self.entries)
        self.entries.append({"seq": seq, "kind": kind, "r0": dict(r0), "numeric": dict(numeric)})

    def began(self, t: float, signature: Signature) -> None:
        """The integrator starts at `t` in `signature`."""
        index = self.earlier[2] + self._segments
        self._segments += 1
        self._add("segment", {"index": index, "specification_set": None}, {"t": t})
        self._add("reinit", {"signature": [list(entry) for entry in signature]}, {})

    def step(self, trial: Trial, proposed: Proposal, start: float | None) -> None:
        """`trial` is the accepted step of the attempt `proposed`, `start` the length of the start
        step whose state it was made from."""
        numeric = {
            "t": trial.t,
            "h": trial.h,
            "order": trial.formula.order,
            "iterations": trial.solved.iterations,
            "tried": proposed.h,
            "smallest": proposed.smallest,
        }
        if start is not None:
            numeric["start"] = start
        self._add("step", {}, numeric)

    def rejected(self, t: float, proposed: Proposal, reason: str, start: float | None) -> None:
        """The attempt `proposed` from `t` gave no step."""
        numeric = {"t": t, "h": proposed.h, "order": proposed.order}
        if start is not None:
            numeric["start"] = start
        numeric["smallest"] = proposed.smallest
        self._add("step_rejected", {"reason": reason}, numeric)

    def group(self, group: GroupRecord) -> None:
        """What happened at an instant."""
        instant = self.earlier[1] + self._groups
        self._groups += 1
        for name, writes in group.events:
            before = {target: self.states.get(target) for target, _ in writes}
            self.states.update(writes)
            self._event(instant, group.t, name, before, dict(writes))
        for coordinate, subject, old, new in group.changes:
            self._event(instant, group.t, f"{coordinate}:{subject}", {subject: old}, {subject: new})

    def _event(
        self, instant: int, t: float, name: str, old: Mapping[str, Any], new: Mapping[str, Any]
    ) -> None:
        r0 = {"instant": instant, "id": name, "from": dict(old), "to": dict(new)}
        self._add("event", r0, {"t": t})


class DecisionParts:
    """Writes the entries of `log` in parts. `emit(name, data)` gets each when it closes; `earlier`
    are the index entries of the parts that a resumed run follows."""

    def __init__(
        self,
        log: DecisionLog,
        emit: Callable[[str, bytes], None],
        run_id: str,
        route: tuple[str, str],
        earlier: Sequence[Mapping[str, Any]] = (),
    ) -> None:
        self._log, self._emit = log, emit
        self._head = {
            "decision_format": DECISION_FORMAT,
            "run_id": run_id,
            "route": list(route),
        }
        self._parts = [dict(part) for part in earlier]
        self._written = 0

    def close(self) -> None:
        """Writes what was logged since the last part; nothing when that is nothing."""
        while self._written < len(self._log.entries):
            entries = self._log.entries[self._written : self._written + PART_ENTRIES]
            document = {**self._head, "entries": entries}
            validate_document(SCHEMA, document)
            index, data = len(self._parts), canonical_json(document)
            self._emit(part_name(index), data)
            sha256 = hashlib.sha256(data).hexdigest()
            self._parts.append({"index": index, "entries": len(entries), "sha256": sha256})
            self._written += len(entries)

    def index(self) -> dict[str, Any]:
        """The parts of the whole run so far, each with its SHA-256."""
        return {**self._head, "parts": [dict(part) for part in self._parts]}


def read_entries(index: Mapping[str, Any], read: Callable[[str], bytes | None]) -> list[Entry]:
    """The entries of every part that `index` names. Raises `ValueError` where a part is not there
    or is not the one it was."""
    found: list[Entry] = []
    for part in index["parts"]:
        name = part_name(part["index"])
        data = read(name)
        if data is None or hashlib.sha256(data).hexdigest() != part["sha256"]:
            raise ValueError(f"{name} is not the part of its index")
        found += json.loads(data)["entries"]
    return found


def events_in(entries: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The events as a result document lists them."""
    return [
        {
            "seq": entry["r0"]["instant"],
            "t": entry["numeric"]["t"],
            **{name: entry["r0"][name] for name in ("id", "from", "to")},
        }
        for entry in entries
        if entry["kind"] == "event"
    ]
