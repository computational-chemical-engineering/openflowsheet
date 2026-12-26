"""Checkpoints of an optimisation, one per start whose optimiser has ended, and the way back
(ADR 0066 D14, Amendment 1 A-9; design note F7-refresh 3.4).

A start's files are its two bundles and its record members, under `starts/<k>/` of the record. The
checkpoint's body names each ended start with the directory hash of those files, and the start that
is next. A resumed job reads what Ipopt gave from `optimizer.json`, after the hash has been checked,
and does not run it again. It makes the production solves at the start and at the candidate again,
since the report reads their certificates and their held systems, which no file holds; they are
functions of the documents and the policy.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, Final

from openflowsheet.canonical import directory_hash
from openflowsheet.dynamic.checkpoint import CheckpointError, Envelope

__all__ = ["BODY_SCHEMA", "StartCheckpoints"]

BODY_SCHEMA: Final = "optimization-checkpoint.schema.json"


class StartCheckpoints:
    """`write(start, document)` stores the checkpoint after `start`, whose job has had `events()`
    events. `checkpoint` is the document to resume from and `source` the record directory of the
    job that wrote it."""

    def __init__(
        self,
        write: Callable[[int, dict[str, Any]], None],
        events: Callable[[], int],
        checkpoint: Mapping[str, Any] | None = None,
        source: Path | None = None,
    ) -> None:
        self._write, self._events = write, events
        self._checkpoint, self._source = checkpoint, source
        self._envelope: Envelope | None = None
        self._completed: list[dict[str, Any]] = []
        self._stored: dict[int, dict[str, Any]] = {}

    def begin(self, envelope: Envelope) -> None:
        """The run is `envelope`'s. Raises `CheckpointError` when the checkpoint is not, or when
        the files of one of its starts are not those it was written with."""
        self._envelope = envelope
        if self._checkpoint is None:
            return
        for entry in envelope.body_of(self._checkpoint)["completed"]:
            index = entry["start"]
            files = None if self._source is None else self._source / f"starts/{index}"
            if files is None or not files.is_dir():
                raise CheckpointError("bundle_sha256")
            if directory_hash(files) != entry["bundle_sha256"]:
                raise CheckpointError("bundle_sha256")
            stored = json.loads((files / "optimizer.json").read_bytes())
            self._stored[index] = {**stored, "wall_time_s": entry["wall_time_s"]}

    def stored(self, start: int) -> Mapping[str, Any] | None:
        """What Ipopt gave from `start` in the job that is resumed; `None` for a start to run."""
        return self._stored.get(start)

    def ended(self, start: int, files: Path, wall_time_s: float | None) -> None:
        """`start` has ended, with its `files` written."""
        assert self._envelope is not None
        entry = {"start": start, "bundle_sha256": directory_hash(files), "wall_time_s": wall_time_s}
        self._completed.append(entry)
        body = {"completed": list(self._completed), "next_start": start + 1}
        self._write(start, self._envelope.document(body, None, self._events()))
