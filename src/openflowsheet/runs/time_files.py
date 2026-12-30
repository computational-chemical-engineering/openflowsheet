"""The files a run in time gives its job as it goes (ADR 0066 D12 to D14): trajectory chunks,
checkpoints and manifests, each an output event when it is written.

A route makes one `TimeFiles` and hands its `recorder` and `checkpoints` to the step loop, then
calls `finish`. A checkpoint closes the trajectory's chunk; the manifest of the chunks so far, not
complete, stands beside it. In a job that resumes, `body` is the checkpoint's, and the chunks go on
from it: the manifest names those of the earlier jobs too, which hold their files
(`RunHost.earlier`). The checkpoint pins the manifest and the index of the decision record beside
it, and these every chunk and part. Of a run with a co-simulated unit it also pins the newest part
of the exchange record, and that the one before it, and in its body the state that the unit
exported, a file of its own. All of them are read here before the run takes a step, and one
that is not there or is another refuses the checkpoint: the result promises the whole trajectory
and every event.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Any, Final

from openflowsheet.canonical import canonical_json, document_sha256
from openflowsheet.dynamic.checkpoint import CheckpointError, Envelope
from openflowsheet.dynamic.decisions import (
    DecisionLog,
    DecisionParts,
    RecordedGroup,
    events_in,
    first_signature,
    groups_in,
    read_entries,
)
from openflowsheet.dynamic.exchange_record import SCHEMA, ExchangeLog, exchanges_in
from openflowsheet.dynamic.record import Recorder
from openflowsheet.dynamic.resume import DEFAULT_EVERY, Checkpoints
from openflowsheet.dynamic.trajectory import (
    TrajectoryReader,
    TrajectoryRow,
    TrajectoryWriter,
    chunk_name,
)
from openflowsheet.schema_check import validate_document

if TYPE_CHECKING:
    from openflowsheet.dynamic.exchange import Exchange, Exchanged
    from openflowsheet.orchestrator.dynamic_policy import DynamicPolicy
    from openflowsheet.runs.route import RunHost

__all__ = ["DECISIONS", "EXCHANGES", "MANIFEST", "TimeFiles"]

#: The complete trajectory's manifest.
MANIFEST: Final = "trajectory/manifest.json"
#: The index of the whole decision record.
DECISIONS: Final = "decision-records/index.json"
#: The exchange record of a run with a co-simulated unit.
EXCHANGES: Final = "exchange-record.json"
#: The role in a checkpoint's inputs of what `TimeFiles` is given beside the envelope.
TIME_FILES: Final = "time_files"


def _part(chunk: int) -> str:
    return f"exchange-records/part-{chunk:06d}.json"


def _child(chunk: int) -> str:
    return f"exchange-records/state-{chunk:06d}.bin"


def _index(chunk: int) -> str:
    return f"decision-records/index-{chunk:06d}.json"


def _beside(chunk: int) -> str:
    return f"trajectory/manifest-{chunk:06d}.json"


class TimeFiles:
    def __init__(
        self,
        host: RunHost,
        envelope: Envelope,
        variable_ids: Sequence[str] | Mapping[str, str],
        policy: DynamicPolicy,
        every: int = DEFAULT_EVERY,
        optional: Sequence[str] = (),
    ) -> None:
        """`variable_ids` maps the columns to their kinds, for the manifest (`TrajectoryWriter`).
        `every` is the cadence (`Checkpoints`), `optional` the integrator's own trajectory
        fields (`TrajectoryWriter`). The three decide what the files hold, so they are an input of
        the run beside those of `envelope`, by the role `TIME_FILES`. Raises `CheckpointError` when
        the job resumes from a checkpoint of another run or one whose files are not all there."""
        own = {"every": every, "policy": policy.as_document(), "optional": list(optional)}
        inputs = {**envelope.inputs, TIME_FILES: document_sha256(own)}
        self._host, self._envelope = host, replace(envelope, inputs=inputs)
        found = host.checkpoint()
        #: The body to resume from; `None` in a job that starts at the beginning.
        self.body = None if found is None else self._envelope.body_of(found)
        #: The chunks and the exchange record of the run by name, for its own reader.
        self._data: dict[str, bytes] = {}
        earlier = [] if found is None else self._chunks(found)
        self._writer = TrajectoryWriter(
            self._chunk, host.job_id, envelope.model_version, variable_ids, optional, earlier
        )
        #: Of a run with a co-simulated unit (`exchange`): the exchanges of the whole run, how many
        #: of them the parts have, the newest part, what the unit exported for the checkpoint that
        #: the job resumes from, and for the one that is being written.
        self.exchanges: ExchangeLog | None = None
        self._in_parts = 0
        self._previous: dict[str, Any] | None = None
        self.child_state: bytes | None = None
        self._exported: bytes | None = None
        #: The last chunk that a manifest has, and the files that a checkpoint pins.
        self._named: int | None = None
        self._pins: dict[str, str | None] = {"trajectory": None, "decisions": None}
        #: This job's checkpoints as a result document lists them, oldest first.
        self.written: list[dict[str, Any]] = []
        #: The time of the checkpoint that the job resumes from: its state is the last row before.
        self.resumed_at = self._writer.last_time
        self._variable_ids = tuple(variable_ids)
        self._earlier: list[dict[str, Any]] = []
        #: What the run decides (`ErrorControl.log`), and the entries before the checkpoint.
        self.log = DecisionLog()
        parts = [] if found is None else self._decided(found, self.log)
        run = (host.job_id, envelope.route)
        self._decisions = DecisionParts(self.log, self._decision, *run, parts)
        self.recorder = Recorder(self._writer.append, policy, optional)
        self.checkpoints = Checkpoints(self._checkpoint, every, put_child=self._keep_child)

    def exchange(self, exchange: Exchange) -> None:
        """The run has `exchange`. Raises `CheckpointError` as the constructor does, for the parts
        of the exchange record before the checkpoint and for the state of the unit."""
        self.exchanges, found = ExchangeLog(exchange), self._host.checkpoint()
        if found is not None:
            self.exchanges.made += self._exchanged_before(found)
            self._in_parts = len(self.exchanges.made)
            upto, sha256 = found["trajectory_upto_chunk"], found["body"].get("child_state", "")
            self.child_state = self._read("child_state", _child(upto), sha256)

    @property
    def program(self) -> str:
        """`program_sha256()` as the checkpoints have it: read once, when the run began."""
        return self._envelope.inputs["program"]

    def finish(self) -> str:
        """Closes the trajectory; the artifact id of its manifest."""
        self.recorder.flush()
        self._writer.close_chunk()
        self._close_decisions(DECISIONS)
        self._close_exchanges()
        return self._manifest(MANIFEST, complete=True)

    def interrupted(self) -> None:
        """Gives the job what an interrupted run has: the rows up to its last state, and a manifest
        that says it is not complete."""
        self.recorder.flush()
        self._writer.close_chunk()
        upto = self._writer.last_chunk
        if upto is not None and upto != self._named:
            self._close_decisions(_index(upto))
            self._manifest(_beside(upto), complete=False)
            self._close_exchanges()

    def exchanged(self) -> dict[str, Any] | None:
        """The exchange record of the finished run, read back from its file."""
        data = self._data.get(EXCHANGES)
        return None if data is None else json.loads(data)

    def _close_exchanges(self) -> None:
        if self.exchanges is not None:
            document = self.exchanges.document()
            validate_document(SCHEMA, document)
            self._data[EXCHANGES] = data = canonical_json(document)
            self._host.output("exchange_record", EXCHANGES, data)

    def _keep_child(self, exported: bytes) -> None:
        self._exported = exported

    def _part_of_exchanges(self, upto: int) -> None:
        """Writes the exchanges since the last checkpoint and what the unit exported at this one."""
        if self.exchanges is None or self._exported is None:
            return
        self._host.output("exchange_record", _child(upto), self._exported)
        document = self.exchanges.document(self._in_parts)
        if self._previous is not None:
            document["previous"] = self._previous
        validate_document(SCHEMA, document)
        data = canonical_json(document)
        self._host.output("exchange_record", _part(upto), data)
        self._in_parts, self._exported = len(self.exchanges.made), None
        self._pins["exchanges"] = sha256 = hashlib.sha256(data).hexdigest()
        self._previous = {"part": upto, "sha256": sha256}

    def _exchanged_before(self, checkpoint: Mapping[str, Any]) -> list[Exchanged]:
        """The exchanges before `checkpoint`, from the newest part back to the first."""
        upto, sha256 = checkpoint["trajectory_upto_chunk"], checkpoint["files"].get("exchanges", "")
        at: dict[str, Any] | None = {"part": upto, "sha256": sha256}
        self._previous, parts = at, []
        while at is not None:
            part = json.loads(self._read("exchanges", _part(at["part"]), at["sha256"]))
            parts.append(exchanges_in(part))
            at = part.get("previous")
        return [one for part in reversed(parts) for one in part]

    def described(self) -> dict[str, Any]:
        """What a result document says of the finished trajectory: nothing of the job."""
        manifest = self._writer.manifest(complete=True)
        members = ("trajectory_format", "variable_count", "fields", "complete")
        chunks = [{n: c[n] for n in ("index", "rows", "sha256")} for c in manifest["chunks"]]
        found = {name: manifest[name] for name in members}
        return {"manifest": MANIFEST, **found, "chunks": chunks}

    def rows(self) -> list[TrajectoryRow]:
        """The finished trajectory, read back from its files."""
        manifest = self._writer.manifest(complete=True)
        return TrajectoryReader(manifest, self._variable_ids, self._data.get).rows()

    def events(self) -> list[dict[str, Any]]:
        """The events of the whole run, as a result document lists them."""
        return events_in(self._entries())

    def decided(self) -> tuple[list[tuple[str, str, str]], list[RecordedGroup]]:
        """The signature that the whole run opened with, and its groups."""
        entries = self._entries()
        return first_signature(entries), groups_in(entries)

    def _entries(self) -> list[dict[str, Any]]:
        return [*self._earlier, *self.log.entries]

    def _decided(self, checkpoint: Mapping[str, Any], log: DecisionLog) -> list[dict[str, Any]]:
        """Reads the decision record up to `checkpoint`, after which `log` goes on; its parts. A run
        without a control of its own has none."""
        pin = checkpoint["files"]["decisions"]
        if pin is None:
            return []
        upto = checkpoint["trajectory_upto_chunk"]
        index = json.loads(self._read("decisions", _index(upto), pin))
        try:
            self._earlier = read_entries(index, self._host.earlier)
        except ValueError as error:
            raise CheckpointError("decisions") from error
        body = checkpoint["body"]
        log.follow(self._earlier, body["events"]["groups"])
        log.states |= body["assigned"]["states"] | body["assigned"]["parameters"]
        parts: list[dict[str, Any]] = index["parts"]
        return parts

    def _decision(self, name: str, data: bytes) -> None:
        self._host.output("decision_record", name, data)

    def _close_decisions(self, name: str) -> None:
        """Writes the entries so far and the index of all parts, where there are any."""
        self._decisions.close()
        index = self._decisions.index()
        if index["parts"]:
            data = canonical_json(index)
            self._pins["decisions"] = hashlib.sha256(data).hexdigest()
            self._decision(name, data)

    def _read(self, field: str, name: str, sha256: str) -> bytes:
        """The file `name` of an earlier job, which had `sha256`."""
        data = self._host.earlier(name)
        if data is None or hashlib.sha256(data).hexdigest() != sha256:
            raise CheckpointError(field)
        return data

    def _chunks(self, checkpoint: Mapping[str, Any]) -> list[dict[str, Any]]:
        """Reads the trajectory up to `checkpoint`; the entries of its chunks."""
        upto, pins = checkpoint["trajectory_upto_chunk"], checkpoint["files"]
        if pins is None or upto is None:
            raise CheckpointError("trajectory")
        manifest = json.loads(self._read("trajectory", _beside(upto), pins["trajectory"]))
        chunks: list[dict[str, Any]] = manifest["chunks"]
        for entry in chunks:
            name = chunk_name(entry["index"])
            self._data[name] = self._read("trajectory", name, entry["sha256"])
        return chunks

    def _chunk(self, name: str, data: bytes) -> None:
        self._host.output("trajectory_chunk", name, data)
        self._data[name] = data

    def _manifest(self, name: str, *, complete: bool) -> str:
        data = canonical_json(self._writer.manifest(complete))
        self._pins["trajectory"] = hashlib.sha256(data).hexdigest()
        return self._host.output("trajectory_manifest", name, data)

    def _checkpoint(self, body: dict[str, Any]) -> None:
        self.recorder.flush()
        self._writer.close_chunk()
        upto = self._writer.last_chunk
        assert upto is not None  # the state of the checkpoint is a row
        self._close_decisions(_index(upto))
        self._part_of_exchanges(upto)
        self._manifest(_beside(upto), complete=False)
        self._named = upto
        document = self._envelope.document(body, upto, self._host.events(), self._pins)
        name = f"checkpoints/checkpoint-{upto:06d}.json"
        data = canonical_json(document)
        self._host.output("run_checkpoint", name, data)
        t, steps = self._writer.last_time, body["counters"]["accepted_steps"]
        self.written.append({"name": name, "t": t, "accepted_steps": steps})
