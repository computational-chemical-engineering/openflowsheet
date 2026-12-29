"""`TrajectoryService`: named values of a run in time against time (ADR 0066 Amendment 5, E-2).

`LocalApplication.get_trajectory` delegates here. The manifest names the columns and the chunks; the
chunks of the jobs that a resumed job goes on from are theirs. An answer holds stored rows only, and
no more than the 64 KiB of every other view.
"""

from __future__ import annotations

import difflib
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Final, NoReturn

from openflowsheet.application.contract import TrajectoryView
from openflowsheet.application.job_records import Job
from openflowsheet.application.jobs.model import TERMINAL_STATUSES
from openflowsheet.application.jobs.run_host import (
    RUN_DIR,
    CheckpointReferenceError,
    checked_bytes,
    earlier_row,
)
from openflowsheet.application.projection import (
    SIZE_CAP,
    bounded_size,
    decode_offset,
    encode_offset,
)
from openflowsheet.application.service_core import ServiceCore
from openflowsheet.dynamic.thinning import HEAD, Kept, summary, thinned
from openflowsheet.dynamic.trajectory import TrajectoryError, TrajectoryReader

if TYPE_CHECKING:
    import numpy as np
    import numpy.typing as npt

__all__ = ["MAX_ROWS", "MAX_VARIABLES", "TrajectoryQuery", "TrajectoryService"]

OPERATION: Final = "get_trajectory"
#: E-2: the most rows of an answer, the fewest that can be asked for, the most variables.
MAX_ROWS: Final = 2000
MIN_ROWS: Final = 2
MAX_VARIABLES: Final = 100
#: How many of the nearest ids a refusal names.
_NEAREST: Final = 3
#: The shortest a number is in an answer, with its comma: more rows than this allows never fit.
_NUMBER: Final = 2


@dataclass(frozen=True)
class TrajectoryQuery:
    """What one request asks for; the facade documents it."""

    variables: Sequence[str]
    t_from: float | None
    t_to: float | None
    max_rows: int
    every: bool
    cursor: str | None


class TrajectoryService:
    """The operation over one caller's `ServiceCore`; `job` is the lookup of a job, or its
    refusal."""

    def __init__(self, core: ServiceCore, job: Callable[[str, str], Job]) -> None:
        self._core = core
        self._job = job

    def get_trajectory(self, job_id: str, query: TrajectoryQuery) -> TrajectoryView:
        self._core.authorize(OPERATION)
        offset = self._checked(query)
        job = self._job(job_id, OPERATION)
        manifest = self._manifest(job)
        columns = manifest["variables"]
        chunks = manifest["chunks"]
        whole = TrajectoryView(
            job_id=job_id,
            complete=manifest["complete"],
            span=(chunks[0]["t_first"], chunks[-1]["t_last"]),
            variables=columns,
            fields=[],
            rows=[],
            summary=None,
            thinned=None,
            stored=sum(chunk["rows"] for chunk in chunks),
            next_cursor=None,
        )
        if not query.variables:
            return _listed(whole, offset, query.max_rows)
        by_id = {column["id"]: column for column in columns}
        for place, name in enumerate(query.variables):
            if name not in by_id:
                self._unknown(name, place, list(by_id))
        asked = replace(
            whole,
            variables=[by_id[name] for name in query.variables],
            fields=["t", "order", *query.variables],
        )
        reader = TrajectoryReader(manifest, list(by_id), lambda name: self._chunk(job, name))
        try:
            return self._answer(asked, reader, query, offset)
        except TrajectoryError as error:
            self._core.refuse(
                "internal_error",
                f"a chunk of the trajectory of job {job_id} is not the one that was stored",
                operation=OPERATION,
                job_id=job_id,
                code=error.coded.code,
                **error.coded.params,
            )

    # -- the request -------------------------------------------------------------------------------

    def _checked(self, query: TrajectoryQuery) -> int:
        """The offset of the cursor. The rules that a Python caller can break, and those between
        members."""
        rows = query.max_rows
        if isinstance(rows, bool) or not isinstance(rows, int) or not MIN_ROWS <= rows <= MAX_ROWS:
            self._invalid("/max_rows", f"max_rows is an integer from {MIN_ROWS} to {MAX_ROWS}")
        if isinstance(query.variables, str) or len(query.variables) > MAX_VARIABLES:
            self._invalid("/variables", f"variables is a list of at most {MAX_VARIABLES} ids")
        if None not in (query.t_from, query.t_to) and query.t_from > query.t_to:  # type: ignore[operator]
            self._invalid("/t_to", "t_to is before t_from")
        if query.cursor is None:
            return 0
        if query.variables and not query.every:
            self._invalid("/cursor", 'a cursor pages rows with "every": true only')
        offset = decode_offset(query.cursor)
        if offset is None:
            self._invalid("/cursor", "cursor is not one this view issued")
        return offset

    def _invalid(self, pointer: str, message: str) -> NoReturn:
        self._core.refuse("invalid_request", message, operation=OPERATION, pointer=pointer)

    def _unknown(self, name: str, place: int, ids: Sequence[str]) -> NoReturn:
        nearest = difflib.get_close_matches(name, ids, _NEAREST, 0.0)
        self._core.refuse(
            "invalid_request",
            f"the run has no variable {name!r}; the nearest: {', '.join(nearest)}",
            operation=OPERATION,
            pointer=f"/variables/{place}",
            nearest=nearest,
        )

    # -- the files ---------------------------------------------------------------------------------

    def _manifest(self, job: Job) -> dict[str, Any]:
        """The job's newest manifest, of at least one chunk and with the names of its columns."""
        found = [ref for ref in job.outputs if ref.kind == "trajectory_manifest"]
        if not found and job.operation == "run" and job.status not in TERMINAL_STATUSES:
            self._core.refuse(
                "not_ready",
                f"job {job.job_id} is {job.status} and has no rows yet; they come with its first "
                "checkpoint or its end",
                operation=OPERATION,
                retryable=True,
                job_id=job.job_id,
                status=job.status,
            )
        row = self._core.store.artifact(found[-1].artifact_id) if found else None
        if row is None:
            self._core.refuse(
                "not_found",
                f"job {job.job_id} has no trajectory: only a run in time (submit_run, run kind "
                "transient) that took a step has one",
                operation=OPERATION,
                job_id=job.job_id,
                output="trajectory_manifest",
            )
        try:
            manifest: dict[str, Any] = json.loads(checked_bytes(self._core.files_root, row))
        except CheckpointReferenceError as error:
            self._core.refuse(
                "internal_error", str(error), operation=OPERATION, artifact_id=row.artifact_id
            )
        if "variables" not in manifest:
            self._core.refuse(
                "unsupported",
                f"the trajectory of job {job.job_id} does not name its columns: a development "
                "version wrote it. Submit the run again",
                operation=OPERATION,
                job_id=job.job_id,
            )
        return manifest

    def _chunk(self, job: Job, name: str) -> bytes | None:
        """The bytes as they are; the reader checks them."""
        store = self._core.store
        row = store.artifact(f"{job.job_id}:{RUN_DIR}/{name}")
        row = row or earlier_row(store, job.request.body, name)
        path = None if row is None else self._core.files_root / row.relpath
        return path.read_bytes() if path is not None and path.is_file() else None

    # -- the answer --------------------------------------------------------------------------------

    def _answer(
        self, asked: TrajectoryView, reader: TrajectoryReader, query: TrajectoryQuery, offset: int
    ) -> TrajectoryView:
        low, high = asked.span
        first, stop = reader.between(
            low if query.t_from is None else query.t_from,
            high if query.t_to is None else query.t_to,
        )
        room = min(query.max_rows, SIZE_CAP // (_NUMBER * len(asked.fields)))
        begin = min(first + offset, stop)
        end = min(begin + room, stop) if query.every else stop
        table = reader.table((begin, end), query.variables)
        whole = reader.table((first, stop), query.variables) if offset == 0 < end < stop else table
        asked = replace(asked, stored=stop - first)
        if offset == 0 < len(whole):
            asked = replace(asked, summary=_summary(whole, query.variables))
        while room:
            if query.every:
                answer = _page(asked, table[:room], offset)
            else:
                answer = _thinned(asked, table, thinned(table, room))
            size = bounded_size(answer.as_document())
            if size <= SIZE_CAP:
                return answer
            room = min(room - 1, len(answer.rows) * SIZE_CAP // size)
        self._invalid("/variables", "one row of so many variables is too long; ask for fewer")


def _listed(whole: TrajectoryView, offset: int, room: int) -> TrajectoryView:
    """A page of the columns."""
    count = len(whole.variables)
    while True:
        end = offset + room
        cursor = encode_offset(end) if end < count else None
        page = replace(whole, variables=whole.variables[offset:end], next_cursor=cursor)
        if room == 1 or bounded_size(page.as_document()) <= SIZE_CAP:
            return page
        room //= 2


def _summary(table: npt.NDArray[np.float64], names: Sequence[str]) -> list[dict[str, Any]]:
    return [{"id": name, **summary(table, HEAD + k)} for k, name in enumerate(names)]


def _numbers(table: npt.NDArray[np.float64]) -> list[list[float]]:
    """`t`, the order as an integer, the values."""
    return [[float(row[0]), int(row[1]), *map(float, row[HEAD:])] for row in table]


def _page(asked: TrajectoryView, table: npt.NDArray[np.float64], offset: int) -> TrajectoryView:
    end = offset + len(table)
    cursor = encode_offset(end) if len(table) and end < asked.stored else None
    return replace(asked, rows=_numbers(table), next_cursor=cursor)


def _thinned(asked: TrajectoryView, table: npt.NDArray[np.float64], kept: Kept) -> TrajectoryView:
    left: Mapping[str, int] = {
        "restarts_left_out": kept.restarts_left_out,
        "extremes_left_out": kept.extremes_left_out,
    }
    whole = len(kept.rows) == len(table)
    return replace(asked, rows=_numbers(table[kept.rows]), thinned=None if whole else dict(left))
