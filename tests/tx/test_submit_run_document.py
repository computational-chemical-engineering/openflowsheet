"""The scenario in a `submit_run` request (ADR 0066 Amendment 3, C-1; TX-design 14.1): what is
stored and when, what the job names, and the refusals. Most scenarios here are of another revision,
so their jobs end at the binder's first check."""

from __future__ import annotations

import hashlib
import json
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import transient_support as support  # type: ignore[import-not-found]
from document_support import ROOT  # type: ignore[import-not-found]

from openflowsheet.application import run_documents, validation_service
from openflowsheet.application.authz import grant
from openflowsheet.application.errors import ApplicationError, api_error
from openflowsheet.application.local import LocalApplication
from openflowsheet.application.operations import dispatch
from openflowsheet.canonical import canonical_json, document_sha256

ROLE = "dynamic_scenario"
WHERE = f"/documents/{ROLE}"
STALE = "0" * 64


@pytest.fixture
def app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[LocalApplication]:
    support.offer(monkeypatch)
    yield from support.project(tmp_path / "project")


@pytest.fixture
def given(app: LocalApplication) -> dict[str, Any]:
    """The documents of the drum, its scenario of another revision."""
    documents: dict[str, Any] = support.drum(app, revision=STALE)
    return documents


def _stored(app: LocalApplication) -> int:
    rows = app.store.artifacts_of_kind(ROLE)
    files = list((app.files_root / "run-documents").glob("*"))
    assert len(files) == len(rows)
    return len(rows)


def _with(given: dict[str, Any], **members: Any) -> dict[str, Any]:
    return {**given, ROLE: {"document": {**given[ROLE]["document"], **members}}}


def _refused(app: LocalApplication, asked: dict[str, Any]) -> Any:
    before = app.store.job_ids()
    with pytest.raises(ApplicationError) as refused:
        dispatch(app, "submit_run", asked)
    assert app.store.job_ids() == before
    return refused.value.error


def test_the_job_names_what_was_stored(app: LocalApplication, given: dict[str, Any]) -> None:
    document = given[ROLE]["document"]
    job = dispatch(app, "submit_run", support.request(given))
    sha = document_sha256(document)
    named = job["request"]["body"]["documents"][ROLE]
    assert named == {"artifact_id": f"dynamic-scenario:{sha}"} and len(named["artifact_id"]) == 81
    (row,) = app.store.artifacts_of_kind(ROLE)
    assert (row.job_id, row.name, row.sha256) == (None, f"{sha}.json", sha)
    assert app.artifact_bytes(row.artifact_id) == canonical_json(document)
    ended = support.ended(app, job["job_id"])
    assert ended.error.detail["code"] == "scenario_revision_mismatch"
    assert ended.error.detail["pointer"] == f"{WHERE}/revision"


def test_both_forms_under_one_key_are_one_request(
    app: LocalApplication, given: dict[str, Any]
) -> None:
    first = dispatch(app, "submit_run", support.request(given))
    named = first["request"]["body"]["documents"]
    for documents in (given, named):
        assert dispatch(app, "submit_run", support.request(documents))["job_id"] == first["job_id"]
    assert len(app.store.job_ids()) == 1 and _stored(app) == 1
    # control: one number of the document changed, under that key; nor is it stored
    error = _refused(app, support.request(_with(given, t_end=1801.0)))
    assert error.code == "idempotency_key_reused" and _stored(app) == 1
    # and first by its id: the document under that key is the same request
    second = dispatch(app, "submit_run", support.request(named, "other"))
    again = dispatch(app, "submit_run", support.request(given, "other"))
    assert second["job_id"] == again["job_id"] != first["job_id"]


def test_a_look_at_the_job_does_not_return_the_document(
    app: LocalApplication, given: dict[str, Any]
) -> None:
    times = [k * 1799.0 / 12_500 + 1.0 / 3.0 for k in range(12_500)]
    trajectory = {
        "kind": "piecewise_linear",
        "times": times,
        "values": [100.0 + t / 7.0 for t in times],
    }
    inputs = [{"target": {"specification": "n_feed"}, "trajectory": trajectory}]
    large = _with(given, inputs=inputs)
    job = dispatch(app, "submit_run", support.request(large))
    answer = dispatch(app, "get_job", {"job_id": job["job_id"]})
    assert len(json.dumps(answer)) < 20_000
    # control: with the document in the request
    answer["request"]["body"]["documents"] = large
    assert len(json.dumps(answer)) > 450_000


def test_what_makes_no_job_stores_nothing(
    app: LocalApplication,
    given: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    broken = _refused(app, support.request(_with(given, t_end="600")))
    assert broken.detail["pointer"] == f"{WHERE}/document/t_end"
    absent = {**given, "revision": {"revision_id": "absent"}}
    error = _refused(app, support.request(absent))
    assert (error.code, error.detail["pointer"]) == ("not_found", "/documents/revision")
    with monkeypatch.context() as patched:
        over = api_error("budget_exceeds_ceiling", "budget_exceeds_ceiling(wall_time_s)")
        patched.setattr(validation_service, "admit_budgets", lambda *_: over.error)
        assert _refused(app, support.request(given)).code == "budget_exceeds_ceiling"
    capability, _ = grant(tmp_path / "project", principal_id="reader", rights=("read",))
    with LocalApplication.open(tmp_path / "project", capability=capability) as reader:
        assert _refused(reader, support.request(given)).code == "forbidden"
    assert _stored(app) == 0
    # control: the same request with none of these faults
    dispatch(app, "submit_run", support.request(given))
    assert _stored(app) == 1


def _at_once(count: int, act: Any) -> list[Any]:
    barrier, found = threading.Barrier(count), []

    def run(k: int) -> None:
        barrier.wait()
        try:
            found.append(act(k))
        except Exception as error:
            found.append(error)

    threads = [threading.Thread(target=run, args=(k,)) for k in range(count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return found


def test_one_document_under_two_keys_is_stored_once(
    app: LocalApplication, given: dict[str, Any]
) -> None:
    one, two = (dispatch(app, "submit_run", support.request(given, key)) for key in "ab")
    assert one["job_id"] != two["job_id"] and _stored(app) == 1
    other = _with(given, t_end=1700.0)
    made = _at_once(2, lambda k: dispatch(app, "submit_run", support.request(other, f"t{k}")))
    assert len({job["job_id"] for job in made}) == 2 and _stored(app) == 2


def test_a_document_is_registered_once_from_many_threads(app: LocalApplication) -> None:
    data = b"{}"
    sha = hashlib.sha256(data).hexdigest()
    row = run_documents.ArtifactRow(
        artifact_id=f"dynamic-scenario:{sha}",
        job_id=None,
        kind=ROLE,
        name=f"{sha}.json",
        sha256=sha,
        size_bytes=len(data),
        relpath=f"run-documents/{sha}.json",
    )
    store, root = app.store, app.files_root
    assert _at_once(8, lambda _: run_documents.register(store, root, row, data)) == [None] * 8
    assert _stored(app) == 1 and app.artifact_bytes(row.artifact_id) == data


NAMED = {"artifact_id": "dynamic-scenario:absent"}


@pytest.mark.parametrize(
    ("changed", "code", "pointer"),
    [
        ({ROLE: {**NAMED, "document": {}}}, "invalid_request", WHERE),
        ({ROLE: {}}, "invalid_request", WHERE),
        ({ROLE: {"revision_id": "drum"}}, "invalid_request", WHERE),
        ({ROLE: {"document": []}}, "invalid_request", f"{WHERE}/document"),
        ({ROLE: {"document": {}}}, "invalid_request", f"{WHERE}/document"),
        ({"revision": {"document": {}}}, "invalid_request", "/documents/revision"),
        ({"recipe": {"document": {}}}, "invalid_request", "/documents/recipe"),
        ({ROLE: NAMED}, "not_found", WHERE),
    ],
)
def test_the_refusals_of_a_document(
    app: LocalApplication, given: dict[str, Any], changed: dict[str, Any], code: str, pointer: str
) -> None:
    asked = support.request({**given, **changed})
    error = _refused(app, asked)
    assert (error.code, error.detail["pointer"]) == (code, pointer)
    if "revision_id" in changed.get(ROLE, {}):
        return  # `run_body`, which alone judges the Python class's caller, has that form
    # a caller of the Python class, who does not pass `dispatch`, has the same answer
    with pytest.raises(ApplicationError) as direct:
        app.submit_run(**asked)
    assert direct.value.error.code == code
    assert direct.value.error.detail["pointer"].startswith(WHERE if ROLE in changed else pointer)
    assert _stored(app) == 0


def test_a_kind_without_a_scenario(app: LocalApplication, given: dict[str, Any]) -> None:
    asked = {**support.request(given), "run_kind": {"id": "simulation"}, "policy_id": "default"}
    error = _refused(app, asked)
    assert (error.code, error.detail["pointer"]) == ("invalid_request", WHERE)
    assert _stored(app) == 0


def test_a_fault_in_a_program_has_its_place_in_the_request(
    app: LocalApplication, given: dict[str, Any]
) -> None:
    error = _refused(app, support.request(_with(given, programs={"limits": {"outputs": []}})))
    assert error.code == "invalid_request"
    assert error.detail["pointer"].startswith(f"{WHERE}/document/programs/limits")


def test_a_stored_document_that_was_changed_on_disk(
    app: LocalApplication, given: dict[str, Any]
) -> None:
    named = dispatch(app, "submit_run", support.request(given))["request"]["body"]["documents"]
    (row,) = app.store.artifacts_of_kind(ROLE)
    (app.files_root / row.relpath).write_bytes(b"{}")
    error = _refused(app, support.request(named, "again"))
    assert (error.code, error.detail["pointer"]) == ("invalid_request", WHERE)
    assert "the artifact's file has changed" in error.message
    # the document itself puts the file right
    dispatch(app, "submit_run", support.request(given, "document"))
    dispatch(app, "submit_run", support.request(named, "again"))


def test_the_smallest_scenario_of_the_served_text(app: LocalApplication) -> None:
    """`docs/design/TX-WO9-submit_run.md`: what it calls the smallest scenario runs as it stands,
    under the policy that the text's default names."""
    text = (ROOT / "docs/design/TX-WO9-submit_run.md").read_text("utf-8")
    start = text.index('{"scenario_format"')
    scenario, _ = json.JSONDecoder().raw_decode(text[start:].replace("<content_hash>", '""'))
    given = support.drum(app)
    held = given["dynamic_scenario"]["document"]["revision"]
    given["dynamic_scenario"] = {"document": {**scenario, "revision": held}}
    asked = {k: v for k, v in support.request(given).items() if k != "policy_id"}
    job = support.submitted(app, asked)
    assert (job.error, job.status) == (None, "completed")
    result = support.result_of(app, job)
    assert (result["t_reached"], result["end"]) == (600.0, None)
    assert result["certificate"]["status"] == "VERIFIED"
