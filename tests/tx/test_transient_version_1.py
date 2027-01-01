"""A run in time of a version 1 revision (REL080 F-1), and the two requests of V17-T10 that 0.8
could seem to serve (A-18, condition (iv)): the run in time and the resume of a cancelled solve."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

import pytest
import transient_support as support  # type: ignore[import-not-found]
from t07_corpus import CORPUS
from t07_jobs_support import commit

from benchmarks.t07.v17 import fixtures
from openflowsheet.application.errors import ApplicationError
from openflowsheet.application.local import LocalApplication
from openflowsheet.application.operations import dispatch
from openflowsheet.canonical import document_sha256
from openflowsheet.revision_v2 import content_hash

WHERE = "/documents/revision/schema_version"
CASE = "SYN-001-T06-THM01"
T10 = "v17-t10-r1"


@pytest.fixture
def app(tmp_path: Path) -> Iterator[LocalApplication]:
    yield from support.project(tmp_path / "project")


@pytest.fixture(scope="module")
def t10(tmp_path_factory: pytest.TempPathFactory) -> Iterator[LocalApplication]:
    """V17-T10's project as its agent opens it."""
    root = tmp_path_factory.mktemp("t10")
    fixture = fixtures.build("V17-T10", root / "project", root / "secret" / "token")
    with LocalApplication.open(fixture.project, capability=fixture.capability) as opened:
        yield opened


def _document(app: LocalApplication, revision_id: str) -> Mapping[str, Any]:
    with app.store.reading() as connection:
        found = app.store.get_revision(connection, revision_id)
    assert found is not None
    document: Mapping[str, Any] = found.as_document()
    return document


def _step(app: LocalApplication, revision_id: str) -> dict[str, Any]:
    """T10's item 4: the flow of each component steps from 1 to 1.2 mol/s, over 600 s."""
    held = _document(app, revision_id)
    flows = [s["id"] for s in held["specifications"] if s["kind"] == "molar_flow"]
    assert flows
    trajectory = {"kind": "piecewise_constant", "times": [1.0], "values": [1.0, 1.2]}
    scenario = {
        "scenario_format": "openflowsheet-dynamic-scenario-v1",
        "revision": content_hash(held),
        "t0": 0.0,
        "t_end": 600.0,
        "record": "every_step",
        "initial_condition": {"kind": "steady_at_t0"},
        "inputs": [{"target": {"specification": s}, "trajectory": trajectory} for s in flows],
        "events": [],
        "quasi_steady": [],
        "variants": {},
        "variant_parameters": {},
    }
    named = {"revision": {"revision_id": revision_id}}
    return support.request({**named, "dynamic_scenario": {"document": scenario}})


def _refused(app: LocalApplication, operation: str, asked: dict[str, Any]) -> dict[str, Any]:
    """The refusal of `asked`, which made no job."""
    before = [job.job_id for job in app.list_jobs().items]
    with pytest.raises(ApplicationError) as error:
        dispatch(app, operation, asked)
    assert [job.job_id for job in app.list_jobs().items] == before
    refusal: dict[str, Any] = error.value.error.as_document()
    assert refusal["code"] != "internal_error"
    return refusal


def _says_what_to_do(refusal: dict[str, Any]) -> None:
    assert refusal["code"] == "unsupported"
    found = {name: refusal["detail"][name] for name in ("code", "mode", "pointer")}
    assert found == {"code": "mode_unsupported", "mode": "dynamic", "pointer": WHERE}
    told = refusal["message"]
    assert "Commit the flowsheet as a version 2 revision" in told and "`simulation`" in told


# -- F-1 ---------------------------------------------------------------------------------------


def test_a_solvable_version_1_revision_is_refused_before_there_is_a_job(
    app: LocalApplication,
) -> None:
    commit(app, dict(CORPUS[CASE]()), "steady")
    solved = support.submitted(
        app,
        {
            "run_kind": {"id": "simulation"},
            "documents": {"revision": {"revision_id": "steady"}},
            "idempotency_key": "s-1",
        },
    )
    assert solved.status == "completed" and solved.error is None
    assert app.get_job_result(solved.job_id).run_result.verification_status == "VERIFIED"
    _says_what_to_do(_refused(app, "submit_run", _step(app, "steady")))


def test_submit_jobs_run_is_refused_alike(app: LocalApplication) -> None:
    commit(app, dict(CORPUS[CASE]()), "steady")
    body = _step(app, "steady")
    body["run_kind"]["version"] = "1.0.0"
    del body["idempotency_key"]
    # a stored document in the scenario's place: `submit_job` takes references only
    body["documents"]["dynamic_scenario"] = {"revision_id": "steady"}
    asked = {"operation": "run", "idempotency_key": "k-1", "body": body}
    refusal = _refused(app, "submit_job", asked)
    assert refusal["code"] == "unsupported"
    assert refusal["detail"]["pointer"] == f"/body{WHERE}"


def test_a_document_that_is_no_revision_is_refused_at_its_member(app: LocalApplication) -> None:
    commit(app, dict(CORPUS[CASE]()), "steady")
    asked = {"operation": "solve", "idempotency_key": "s-1", "body": {"revision_id": "steady"}}
    made = dispatch(app, "submit_job", asked)["job"]
    job = support.ended(app, made["job_id"])
    other = next(o.artifact_id for o in job.outputs if o.name.endswith("certificate.json"))
    asked = _step(app, "steady")
    asked["documents"]["revision"] = {"artifact_id": other}
    refusal = _refused(app, "submit_run", asked)
    assert refusal["code"] == "invalid_request"
    assert refusal["detail"]["code"] == "schema_invalid"
    assert refusal["detail"]["pointer"] == WHERE


def test_the_requests_own_scenario_as_its_revision_ends_with_a_typed_error(
    app: LocalApplication,
) -> None:
    """Admission passes the id of a document that the request itself has, so the job's binder is the
    one that finds that it is no revision."""
    commit(app, dict(CORPUS[CASE]()), "steady")
    asked = _step(app, "steady")
    scenario = asked["documents"]["dynamic_scenario"]["document"]
    asked["documents"]["revision"] = {
        "artifact_id": f"dynamic-scenario:{document_sha256(scenario)}"
    }
    job = support.submitted(app, asked)
    assert (job.status, job.outputs) == ("failed", ())
    assert job.error.code == "invalid_request"
    assert job.error.detail["code"] == "schema_invalid"
    assert job.error.detail["pointer"] == WHERE


# -- V17-T10, items 3 and 4 --------------------------------------------------------------------


def test_t10s_run_in_time_is_refused(t10: LocalApplication) -> None:
    assert _document(t10, T10)["schema_version"] == 1
    _says_what_to_do(_refused(t10, "submit_run", _step(t10, T10)))


def test_t10s_cancelled_solve_cannot_be_resumed(t10: LocalApplication) -> None:
    """No request goes on from job-000001: a solve writes no checkpoint, its kind takes none, and
    none of the job's outputs is one."""
    job = t10.get_job("job-000001")
    assert (job.operation, job.status) == ("solve", "cancelled")
    events = t10.list_job_events(job.job_id, limit=500).items
    outputs = {e.output.artifact_id: e.output for e in events if e.output is not None}
    assert all(output.kind != "run_checkpoint" for output in outputs.values())
    named = {"artifact_id": f"{job.job_id}:run/checkpoint.json", "sha256": "0" * 64}
    checkpoint = {**named, "kind": "run_checkpoint", "name": "checkpoint.json", "size_bytes": 1}
    revision = {"revision": {"revision_id": T10}}

    simulation = {"run_kind": {"id": "simulation"}, "documents": revision}
    asked = {**simulation, "resume_from": checkpoint, "idempotency_key": "r-1"}
    refusal = _refused(t10, "submit_run", asked)
    assert refusal["code"] == "unsupported"
    assert refusal["detail"]["code"] == "checkpoint_unsupported"

    solve = {"revision_id": T10, "resume_from": checkpoint}
    asked = {"operation": "solve", "idempotency_key": "r-2", "body": solve}
    assert _refused(t10, "submit_job", asked)["code"] == "invalid_request"

    in_time = {**_step(t10, T10), "resume_from": checkpoint, "idempotency_key": "r-3"}
    _says_what_to_do(_refused(t10, "submit_run", in_time))
