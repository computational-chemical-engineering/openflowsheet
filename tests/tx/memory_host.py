"""A `run` job's route without a job: the files stay in memory, so that a test can alter those of an
earlier job and make every hash again (TX-WO11). Not collected."""

from __future__ import annotations

import dataclasses
import hashlib
import json
from collections.abc import Callable, Mapping
from typing import Any

import numpy as np

from openflowsheet.application import v2_time_route as transient
from openflowsheet.canonical import canonical_json, encode_doubles
from openflowsheet.dynamic.decisions import part_name
from openflowsheet.dynamic.trajectory import chunk_name
from openflowsheet.runs.route import RunAnswer


@dataclasses.dataclass
class Host:
    """`runs.route.RunHost`. `before` are the files of the jobs that it goes on from."""

    documents: Mapping[str, Any]
    records: Any
    options: Mapping[str, Any]
    before: Mapping[str, bytes] = dataclasses.field(default_factory=dict)
    resume_from: str | None = None
    job_id: str = "job"
    files: dict[str, bytes] = dataclasses.field(default_factory=dict)
    answer: RunAnswer | None = None

    @property
    def request(self) -> Mapping[str, Any]:
        return {"options": self.options}

    def document(self, role: str) -> Any:
        return self.documents[role]

    def checkpoint(self) -> Any:
        return None if self.resume_from is None else json.loads(self.before[self.resume_from])

    def earlier(self, name: str) -> bytes | None:
        return self.before.get(name)

    def events(self) -> int:
        return len(self.files)

    def check(self) -> None: ...

    def progress(self, **_: Any) -> None: ...

    def output(self, kind: str, name: str, data: bytes) -> str:
        assert name not in self.files
        self.files[name] = data
        return name

    # -- what a test asks --------------------------------------------------------------------------

    def ran(self) -> Host:
        self.answer = transient.route(self)
        return self

    def resumed(self, checkpoint: str, before: Mapping[str, bytes] | None = None) -> Host:
        """The next job, which goes on from `checkpoint` of this one."""
        files = {**self.before, **self.files} if before is None else before
        job = f"{self.job_id}-next"
        return Host(self.documents, self.records, self.options, files, checkpoint, job).ran()

    @property
    def result(self) -> dict[str, Any]:
        found: dict[str, Any] = json.loads(self.files["result.json"])
        return found

    @property
    def checkpoints(self) -> dict[str, float]:
        """The time of each by its name, in order."""
        found = {}
        for name in sorted(n for n in self.files if n.startswith("checkpoints/")):
            body = json.loads(self.files[name])["body"]
            found[name] = body["t_r"] + body["history"][0]["s"]
        return found


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def altered(
    files: Mapping[str, bytes],
    checkpoint: str,
    row: Callable[[int, Any], None] = lambda index, x: None,
    entries: Callable[[list[Any]], None] = lambda entries: None,
) -> dict[str, bytes]:
    """The files up to `checkpoint` with their rows and decisions changed in place, and every hash
    of the chain made again: chunks and parts, manifest and index, the checkpoint's `files`.
    `row(index, x)` gets each row's columns by its place in the run."""
    found, place = dict(files), checkpoint[-11:-5]
    manifest = json.loads(found[f"trajectory/manifest-{place}.json"])
    at, lead = 0, len(manifest["fields"]) - 1
    for entry in manifest["chunks"]:
        name = chunk_name(entry["index"])
        table = np.frombuffer(found[name], dtype=">f8").astype(np.float64)
        table = table.reshape(entry["rows"], -1)
        for values in table:
            row(at, values[lead:])
            at += 1
        found[name] = encode_doubles(np.ravel(table))
        entry["sha256"] = sha256(found[name])
    index = json.loads(found[f"decision-records/index-{place}.json"])
    parts = [json.loads(found[part_name(entry["index"])]) for entry in index["parts"]]
    together = [entry for part in parts for entry in part["entries"]]
    entries(together)  # what it takes out of the list goes from its part
    kept = set(map(id, together))
    for entry, part in zip(index["parts"], parts, strict=True):
        part["entries"] = [e for e in part["entries"] if id(e) in kept]
        name = part_name(entry["index"])
        found[name] = canonical_json(part)
        entry |= {"sha256": sha256(found[name]), "entries": len(part["entries"])}
    document = json.loads(found[checkpoint])
    for name, pinned, field in (
        (f"trajectory/manifest-{place}.json", manifest, "trajectory"),
        (f"decision-records/index-{place}.json", index, "decisions"),
    ):
        found[name] = canonical_json(pinned)
        document["files"][field] = sha256(found[name])
    found[checkpoint] = canonical_json(document)
    return found
