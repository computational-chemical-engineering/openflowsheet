"""F7-WO8 (ADR 0066 Amendment 1 A-9; design note F7-refresh 3.4): an `optimize` job killed after two
of its four starts, resumed by another job: Ipopt runs from exactly the two that are left, and the
report is the uninterrupted job's but for run ids and running times."""

from __future__ import annotations

import json
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from test_opt_job_nlp import _request, _seed

from openflowsheet.application.errors import ApplicationError
from openflowsheet.application.job_records import Job
from openflowsheet.application.local import LocalApplication
from openflowsheet.application.operations import dispatch
from openflowsheet.studies.nlp import revision as revision_module

pytestmark = pytest.mark.nlp

CASE = "OPT-A2"


class _Killed(BaseException):
    """The process is gone: nothing in the runner may answer it."""


@pytest.fixture
def app(tmp_path: Path) -> Iterator[LocalApplication]:
    with LocalApplication.create(tmp_path / "project", project_id="f7-wo8") as application:
        yield application


@pytest.fixture
def solved(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """The starts Ipopt ran from."""
    from openflowsheet.studies.nlp import greybox  # noqa: PLC0415 - the audited environment only

    calls: list[int] = []
    original = greybox.solve_start

    def counted(host: Any, formulation: Any, readiness: Any, index: int, **options: Any) -> Any:
        calls.append(index)
        return original(host, formulation, readiness, index, **options)

    monkeypatch.setattr(greybox, "solve_start", counted)
    return calls


def _four_starts() -> dict[str, Any]:
    request = _request(CASE)
    request["starts"]["halton"] = 2  # beside the revision's and the explicit one
    return request


def _submit(
    app: LocalApplication, revision: str, key: str, max_iter: int | None = None, **more: Any
) -> Job:
    """`max_iter` in place of the request's own."""
    asked = _four_starts()
    if max_iter is not None:
        asked["options"] = {**asked.get("options", {}), "max_iter": max_iter}
    request = {
        "run_kind": {"id": "optimization"},
        "documents": {"revision": {"revision_id": revision}},
        "options": {"request": asked},
        "idempotency_key": key,
        **more,
    }
    return app.get_job(dispatch(app, "submit_run", request)["job_id"])


def _masked(value: Any) -> Any:
    """Without the running times and the hashes of files that hold them or a run id."""
    if isinstance(value, dict):
        return {k: _masked(v) for k, v in value.items() if k != "wall_time_s"}
    return [_masked(v) for v in value] if isinstance(value, list) else value


def _output(app: LocalApplication, job: Job, name: str) -> Any:
    found = next(o for o in job.outputs if o.artifact_id.endswith(name))
    return json.loads(app.artifact_bytes(found.artifact_id))


def test_killed_after_two_starts_it_computes_the_other_two(
    app: LocalApplication, solved: list[int], monkeypatch: pytest.MonkeyPatch
) -> None:
    from openflowsheet.studies.nlp import greybox  # noqa: PLC0415 - the audited environment only

    revision = _seed(app, CASE)
    whole = _submit(app, revision, "whole")
    assert whole.status == "completed", whole.error
    assert solved == [0, 1, 2, 3]
    assert [o.kind for o in whole.outputs].count("run_checkpoint") == 4
    report = _output(app, whole, "optimization-report.json")

    solved.clear()
    counted = greybox.solve_start

    def killed(host: Any, formulation: Any, readiness: Any, index: int, **options: Any) -> Any:
        if index == 2:
            raise _Killed
        return counted(host, formulation, readiness, index, **options)

    with monkeypatch.context() as patch:
        patch.setattr(greybox, "solve_start", killed)
        with pytest.raises(_Killed):
            _submit(app, revision, "killed")
    assert solved == [0, 1]
    lost = next(j for j in app.list_jobs().items if j.job_id != whole.job_id)
    last = [o for o in app.get_job(lost.job_id).outputs if o.kind == "run_checkpoint"][-1]
    assert _output(app, app.get_job(lost.job_id), last.artifact_id)["body"]["next_start"] == 2

    solved.clear()
    resumed = _submit(app, revision, "resumed", resume_from=last.as_document())
    assert resumed.status == "completed", resumed.error
    assert solved == [2, 3]
    again = _output(app, resumed, "optimization-report.json")
    assert _masked(again) == _masked(report)
    assert again["starts"][0]["wall_time_s"] is not None

    # a finished job's last checkpoint has every start, and its files are unchanged
    solved.clear()
    end = [o for o in whole.outputs if o.kind == "run_checkpoint"][-1].as_document()
    repeated = _submit(app, revision, "repeated", resume_from=end)
    assert repeated.status == "completed", repeated.error
    assert solved == []
    assert _masked(_output(app, repeated, "optimization-report.json")) == _masked(report)

    # the verification of a completed start raises in the resumed job (F7-REVIEW-C, C-7)
    def broken(*_: Any, **__: Any) -> Any:
        raise OSError("no such library")

    with monkeypatch.context() as patch:
        patch.setattr(greybox, "verify_candidate", broken)
        unread = _submit(app, revision, "unread", resume_from=last.as_document())
    told = json.dumps(_output(app, unread, "optimization-report.json"))
    assert told.count("verification raised OSError: no such library") == 4

    # another program or another Ipopt wrote the checkpoint (F7-REVIEW-C, C-1)
    solved.clear()
    for place, name, role in (
        (revision_module, "program_sha256", "program"),
        (greybox, "ipopt_version", "solver"),
    ):
        with monkeypatch.context() as patch:
            patch.setattr(place, name, lambda: "0" * 64)
            other = _submit(app, revision, name, resume_from=last.as_document())
        assert (other.status, solved) == ("failed", []), name
        assert other.error is not None
        assert other.error.message == f"checkpoint_incompatible({role})"

    # another environment made its starts (X07B-MRG, R-1407): the report names one
    record = greybox.read_record(Path(sys.prefix))
    assert record is not None
    with monkeypatch.context() as patch:
        patch.setattr(greybox, "read_record", lambda _: {**record, "platform": "another"})
        other = _submit(app, revision, "environment", resume_from=last.as_document())
    assert (other.status, solved) == ("failed", [])
    assert other.error is not None
    assert other.error.message == "checkpoint_incompatible(inputs_sha256)"

    # another request or another policy (F7-REVIEW-C, C-3)
    for key, change, role in (
        ("iterations", {"max_iter": 77}, "request_sha256"),
        ("policy", {"policy_id": "T08-ptc-v1"}, "solve_policy_sha256"),
    ):
        other = _submit(app, revision, key, resume_from=last.as_document(), **change)
        assert (other.status, solved) == ("failed", []), key
        assert other.error is not None
        assert other.error.message == f"checkpoint_incompatible({role})"

    # a file of a completed start changed: refused by name, and nothing runs
    solved.clear()
    found = sorted(app.files_root.rglob(f"{lost.job_id}*/optimization/starts/1/optimizer.json"))
    assert len(found) == 1
    found[0].write_bytes(found[0].read_bytes() + b" ")
    refused = _submit(app, revision, "refused", resume_from=last.as_document())
    assert refused.status == "failed" and refused.error is not None
    assert refused.error.message == "checkpoint_incompatible(bundle_sha256)"
    assert solved == []

    with pytest.raises(ApplicationError) as caught:
        _submit(app, revision, "no", resume_from={**last.as_document(), "artifact_id": "none"})
    assert caught.value.error.code == "not_found"
