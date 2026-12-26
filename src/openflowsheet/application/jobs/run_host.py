"""The host of a `run` job's route (ADR 0066 D11, D12): `runs.route.RunHost` over a job.

Files go under `<job dir>/run/` and are the artifacts `<job_id>:run/<name>`, registered and emitted
as output events as they are written, so an interrupted run keeps the outputs it made.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, Final

from openflowsheet.application.job_records import ArtifactRef
from openflowsheet.application.job_requests import RunBody
from openflowsheet.application.jobs.model import ARTIFACT_FILE_NAMES
from openflowsheet.application.store import ProjectStore
from openflowsheet.application.store_records import ArtifactRow
from openflowsheet.canonical import file_sha256
from openflowsheet.runs.route import RunAnswer

#: A `run` job's file directory under the job's, and its artifact id prefix.
RUN_DIR: Final[str] = "run"


@dataclass
class JobRunHost:
    """See the module docstring. `check` is the job's interruption check, `_step` emits one
    progress event of the stage `run` after it, `_emit` one output event."""

    _store: ProjectStore
    _root: Path
    _directory: Path
    _body: RunBody
    check: Callable[[], None]
    _step: Callable[..., None]
    _emit: Callable[[ArtifactRow], None]
    _outputs: dict[str, ArtifactRef] = field(default_factory=dict)

    @property
    def job_id(self) -> str:
        return self._directory.name

    @property
    def request(self) -> Mapping[str, Any]:
        return self._body.as_document()

    def document(self, role: str) -> dict[str, Any] | None:
        reference = self._body.documents.get(role)
        if reference is None:
            return None
        found = stored_document(self._store, self._root, reference)
        if found is None:
            raise ValueError(f"the document {role!r} of {self.job_id} is no longer stored")
        return found

    def progress(
        self,
        *,
        time_s: float | None = None,
        time_end_s: float | None = None,
        segment: int | None = None,
    ) -> None:
        self._step(time_s=time_s, time_end_s=time_end_s, segment=segment)

    def output(self, kind: str, name: str, data: bytes) -> str:
        relative = PurePosixPath(name)
        fixed = ARTIFACT_FILE_NAMES[kind]
        if relative.is_absolute() or ".." in relative.parts or fixed not in (None, relative.name):
            raise ValueError(f"producer defect: {name!r} is no file name of a {kind}")
        path = self._directory / RUN_DIR / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as handle:  # an emitted artifact never changes
            handle.write(data)
        row = ArtifactRow(
            artifact_id=f"{self.job_id}:{RUN_DIR}/{relative.as_posix()}",
            job_id=self.job_id,
            kind=kind,
            name=relative.name,
            sha256=file_sha256(path),
            size_bytes=len(data),
            relpath=path.relative_to(self._root).as_posix(),
        )
        self._emit(row)
        self._outputs[row.artifact_id] = row.as_ref()
        return row.artifact_id

    def answer(self, answer: RunAnswer) -> dict[str, Any]:
        """`answer` as the worker result holds it: its result is one of this job's outputs."""
        result = None if answer.result is None else self._outputs[answer.result].as_document()
        return {"result": result, "verification_status": answer.verification_status}


def stored_document(
    store: ProjectStore, root: Path, reference: Mapping[str, str]
) -> dict[str, Any] | None:
    """The document a `{revision_id}` or `{artifact_id}` names in the project; `None` when the
    project has none."""
    if "revision_id" in reference:
        with store.reading() as connection:
            revision = store.get_revision(connection, reference["revision_id"])
        return None if revision is None else revision.as_document()
    row = store.artifact(reference["artifact_id"])
    if row is None:
        return None
    document: dict[str, Any] = json.loads((root / row.relpath).read_bytes())
    return document
