"""The checkpoints of an `optimize` job (ADR 0066 D14): `<job_id>:checkpoints/<start>.json`, one per
start that has ended, each an output event when it is written."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final

from openflowsheet.application.jobs.run_host import stored_checkpoint
from openflowsheet.application.store_records import ArtifactRow
from openflowsheet.canonical import canonical_json, file_sha256
from openflowsheet.studies.nlp.resume import StartCheckpoints

if TYPE_CHECKING:
    from openflowsheet.application.job_requests import OptimizeBody
    from openflowsheet.application.jobs.runner import RunContext

__all__ = ["CHECKPOINT_DIR", "start_checkpoints"]

#: Beside the record's directory, whose manifest does not know them.
CHECKPOINT_DIR: Final[str] = "checkpoints"


def start_checkpoints(
    context: RunContext, directory: Path, body: OptimizeBody, emit: Callable[[ArtifactRow], None]
) -> StartCheckpoints:
    """The checkpoints of the job whose files are in `directory`, and the one that `body` resumes
    from. Raises `run_host.CheckpointReferenceError`."""
    store, root, resume_from = context.store, context.root, body.resume_from
    job_id = directory.name

    def write(start: int, document: dict[str, Any]) -> None:
        path = directory / CHECKPOINT_DIR / f"{start}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(canonical_json(document))
        row = ArtifactRow(
            artifact_id=f"{job_id}:{CHECKPOINT_DIR}/{path.name}",
            job_id=job_id,
            kind="run_checkpoint",
            name=path.name,
            sha256=file_sha256(path),
            size_bytes=path.stat().st_size,
            relpath=path.relative_to(root).as_posix(),
        )
        emit(row)

    def events() -> int:
        with store.reading() as connection:
            return store.next_sequence(connection, job_id)

    if resume_from is None:
        return StartCheckpoints(write, events)
    checkpoint = stored_checkpoint(store, root, resume_from)
    row = store.artifact(resume_from["artifact_id"])
    assert row is not None  # `stored_checkpoint` has read it
    source = (root / row.relpath).parent.parent / "optimization"
    return StartCheckpoints(write, events, checkpoint, source)
