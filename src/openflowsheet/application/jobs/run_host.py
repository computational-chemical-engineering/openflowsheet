"""The host of a `run` job's route (ADR 0066 D11, D12): `runs.route.RunHost` over a job.

Files go under `<job dir>/run/` and are the artifacts `<job_id>:run/<name>`, registered and emitted
as output events as they are written, so an interrupted run keeps the outputs it made.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from contextlib import suppress
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, Final

from openflowsheet.application.errors import ApiError, ApiErrorCode
from openflowsheet.application.job_records import ArtifactRef
from openflowsheet.application.job_requests import RunBody
from openflowsheet.application.jobs.model import ARTIFACT_FILE_NAMES
from openflowsheet.application.store import ProjectStore
from openflowsheet.application.store_records import ArtifactRow
from openflowsheet.canonical import file_sha256
from openflowsheet.dynamic.checkpoint import CheckpointError
from openflowsheet.records.stack import StoreStack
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
    _records: Callable[[], StoreStack]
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
        try:
            found = stored_document(self._store, self._root, reference)
        except CheckpointReferenceError as error:
            raise ValueError(f"the document {role!r} of {self.job_id}: {error}") from error
        if found is None:
            raise ValueError(f"the document {role!r} of {self.job_id} is no longer stored")
        return found

    @property
    def records(self) -> StoreStack:
        return self._records()

    def checkpoint(self) -> dict[str, Any] | None:
        reference = self._body.resume_from
        if reference is None:
            return None
        return stored_checkpoint(self._store, self._root, reference)

    def earlier(self, name: str) -> bytes | None:
        found = earlier_row(self._store, self._body, name)
        if found is not None:
            with suppress(CheckpointReferenceError):
                return checked_bytes(self._root, found)
        return None

    def events(self) -> int:
        with self._store.reading() as connection:
            return self._store.next_sequence(connection, self.job_id)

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


class CheckpointReferenceError(Exception):
    """`resume_from` names no checkpoint this project can resume from, or the file of a stored
    artifact is not the registered one. `code` is an API error code."""

    def __init__(self, code: ApiErrorCode, message: str) -> None:
        super().__init__(message)
        self.code: ApiErrorCode = code


#: What a job that cannot resume raises.
RESUME_ERRORS: Final = (CheckpointError, CheckpointReferenceError)


def resume_refusal(error: CheckpointError | CheckpointReferenceError) -> ApiError:
    """A job's error where it cannot resume: `checkpoint_incompatible` with the field that
    differs, or the reference's."""
    if isinstance(error, CheckpointReferenceError):
        return ApiError(error.code, str(error), False, {"pointer": "/body/resume_from"})
    return ApiError(
        "unsupported",
        str(error),
        False,
        {"code": error.coded.code, **error.coded.params, "pointer": "/body/resume_from"},
    )


def earlier_row(store: ProjectStore, body: Any, name: str) -> ArtifactRow | None:
    """The output `name` of the job whose checkpoint the request body `body` resumes from, or of
    one that this job resumed, from the newest back."""
    while isinstance(body, RunBody) and body.resume_from is not None:
        source = store.artifact(body.resume_from["artifact_id"])
        if source is None or source.job_id is None:
            return None
        found = store.artifact(f"{source.job_id}:{RUN_DIR}/{name}")
        if found is not None:
            return found
        job = store.get_job(source.job_id)
        body = None if job is None else job.request.body
    return None


def checked_bytes(root: Path, row: ArtifactRow) -> bytes:
    """The file of `row`, inside the project and as it was registered (ADR 0020 D7). Raises
    `CheckpointReferenceError`."""
    path = (root / row.relpath).resolve()
    if not path.is_relative_to(root.resolve()):
        raise CheckpointReferenceError("invalid_request", "the artifact is outside the project")
    if not path.is_file() or file_sha256(path) != row.sha256:
        raise CheckpointReferenceError("invalid_request", "the artifact's file has changed")
    return path.read_bytes()


def stored_checkpoint(
    store: ProjectStore, root: Path, reference: Mapping[str, Any]
) -> dict[str, Any]:
    """The checkpoint that the `artifact_ref` `reference` names. Raises
    `CheckpointReferenceError`."""
    row = store.artifact(reference["artifact_id"])
    if row is None:
        raise CheckpointReferenceError("not_found", "no such artifact")
    if row.kind != "run_checkpoint":
        raise CheckpointReferenceError("invalid_request", f"a {row.kind} is no run_checkpoint")
    if row.sha256 != reference["sha256"]:
        raise CheckpointReferenceError("invalid_request", "sha256 is not the artifact's")
    document: dict[str, Any] = json.loads(checked_bytes(root, row))
    return document


def stored_document(
    store: ProjectStore, root: Path, reference: Mapping[str, str]
) -> dict[str, Any] | None:
    """The document a `{revision_id}` or `{artifact_id}` names in the project; `None` when the
    project has none. Raises as `checked_bytes`."""
    if "revision_id" in reference:
        with store.reading() as connection:
            revision = store.get_revision(connection, reference["revision_id"])
        return None if revision is None else revision.as_document()
    row = store.artifact(reference["artifact_id"])
    if row is None:
        return None
    document: dict[str, Any] = json.loads(checked_bytes(root, row))
    return document
