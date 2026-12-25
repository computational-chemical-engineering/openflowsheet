"""How a job's operation body ends (§6.2's `worker_result`): the record the worker writes and the
executor reads, and the ends that need no stage of the body."""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Self

from openflowsheet.application.errors import ApiError
from openflowsheet.application.job_records import JobEnding
from openflowsheet.application.jobs.interrupt import JobInterrupted
from openflowsheet.application.jobs.model import EndingReason, Interruption, TerminalStatus

__all__ = ["WorkerResult", "defect_result", "interrupted_result"]


@dataclass(frozen=True)
class WorkerResult:
    """§6.2's `worker_result`: how the body intends the job to end, and — for a solve — the
    resolution and run facts `RunResult` is read from (`run`, `None` before `resolve` ended)."""

    status: TerminalStatus
    reason: EndingReason
    interruption: Interruption | None
    error: ApiError | None
    run: Mapping[str, Any] | None = None
    #: A `surrogate_study` job's answer (M04 spec §10.3), written only when the study ended; the
    #: member is absent from the document otherwise, so the other operations' are unchanged.
    study: Mapping[str, Any] | None = None
    #: A `run` job's answer (ADR 0066 D11), as `study`: `{result, verification_status}`.
    answer: Mapping[str, Any] | None = None

    @property
    def ending(self) -> JobEnding:
        return JobEnding(status=self.status, reason=self.reason, interruption=self.interruption)

    def as_document(self) -> dict[str, Any]:
        document = {
            "status": self.status,
            "reason": self.reason,
            "interruption": self.interruption,
            "error": self.error.as_document() if self.error is not None else None,
            "run": dict(self.run) if self.run is not None else None,
        }
        if self.study is not None:
            document["study"] = dict(self.study)
        if self.answer is not None:
            document["answer"] = dict(self.answer)
        return document

    @classmethod
    def from_document(cls, document: Mapping[str, Any]) -> Self:
        error = document["error"]
        return cls(
            status=document["status"],
            reason=document["reason"],
            interruption=document["interruption"],
            error=ApiError._build(error) if error is not None else None,
            run=document["run"],
            study=document.get("study"),
            answer=document.get("answer"),
        )


def defect_result(error: Exception) -> WorkerResult:
    """An exception that escaped the operation body: `failed`, with no text of it in the error
    (D9 (4): the traceback goes to the log)."""
    store = isinstance(error, sqlite3.Error)
    return WorkerResult(
        status="failed",
        reason="store_error" if store else "operation_error",
        interruption=None,
        error=ApiError(
            code="internal_error",
            message=f"the job runner raised {type(error).__name__}; see the log",
            retryable=store,
            detail={"exception": type(error).__name__},
        ),
    )


def interrupted_result(interrupted: JobInterrupted, run: Mapping[str, Any] | None) -> WorkerResult:
    """§8.1: a cooperative stop is `timed_out` for the deadline, `cancelled` otherwise."""
    status: TerminalStatus = (
        "timed_out" if interrupted.reason == "wall_time_exhausted" else "cancelled"
    )
    return WorkerResult(
        status=status, reason=interrupted.reason, interruption="cooperative", error=None, run=run
    )
