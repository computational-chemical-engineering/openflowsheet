"""TX-4 and TX-9B through `submit_run` in the job worker, a process of its own, against the direct
run of `documents.flowsheet`; and one request over the four surfaces (TX-WO6)."""

from __future__ import annotations

import json
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import numpy as np
import pytest
import transient_support as support  # type: ignore[import-not-found]
from documents import CASES, Flowsheet, with_checkpoints  # type: ignore[import-not-found]
from registered import events_of  # type: ignore[import-not-found]
from t07_transport_support import CliClient, HttpClient, McpClient, PythonProcess, ThreadStream

from openflowsheet.application.authz import grant
from openflowsheet.application.local import LocalApplication
from openflowsheet.dynamic.trajectory import TrajectoryReader


@pytest.fixture
def workers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    support.offer(monkeypatch)
    support.offer_to_workers(monkeypatch, tmp_path / "site")


def _same(app: LocalApplication, job: Any, direct: Flowsheet) -> dict[str, Any]:
    """The job's result, every stored row, event and count of it equal to the direct run's."""
    made, result = support.files(app, job), support.result_of(app, job)
    problem, own = direct.found.problem, direct.result
    manifest = json.loads(made["trajectory/manifest.json"])
    rows = TrajectoryReader(manifest, problem.variable_ids, made.get).rows()
    starts = [(row.t, row.s, row.x) for row in own.starts]
    kept = [row for row in rows if row.order or row.s == 0.0]
    assert [(r.t, r.s, r.x.tolist()) for r in rows if r.order == 0 and r.s] == [
        (t, s, x.tolist()) for t, s, x in starts
    ]
    assert len(kept) == len(own.rows)
    for stored, row in zip(kept, own.rows, strict=True):
        assert (stored.t, stored.s, stored.order) == (row.t, row.s, row.order)
        assert np.array_equal(stored.x, row.x)
    assert result["ledger"] == json.loads(json.dumps(own.ledger_document()))
    assert result["end"] == (None if own.end is None else own.end.as_document())
    changes = [
        (g.t, f"{coordinate}:{subject}", {subject: old}, {subject: new})
        for g in own.groups
        for coordinate, subject, old, new in g.changes
    ]
    found = [(e["t"], e["id"], e["from"], e["to"]) for e in result["events"]]
    assert found == changes and [g.events for g in own.groups] == [()] * len(own.groups)
    counts, control = result["statistics"], direct.control
    assert (counts["steps"], counts["solves"]) == (own.steps, own.solves)
    refused = {"error_test": control.rejected, "no_solution": control.unsolved}
    assert counts["rejected"] == refused
    return result


def _in_the_bands(result: dict[str, Any], direct: Flowsheet, rtol: float) -> None:
    """E-TX-4: TX-A1 and TX-A2 on the job, whose rows and events are `direct`'s (`_same`)."""
    expected = events_of(direct.case_id)
    assert direct.error <= 100.0 * rtol, direct.errors
    assert [name for name, _, _ in direct.events] == [event["id"] for event in expected]
    changed = [e["t"] for e in result["events"] if not e["id"].startswith("phase_routing:")]
    assert len(changed) == len(expected)
    for t, event in zip(changed, expected, strict=True):
        assert abs(t - float(event["t"])) <= 100.0 * rtol * float(event["tau_e"])


@pytest.mark.parametrize("case_id", CASES)
def test_a_registered_case_in_the_worker(case_id: str, workers: None, tmp_path: Path) -> None:
    for app in support.project(tmp_path / "project", executor="process"):
        given = support.case(app, case_id)
        job = support.submitted(app, support.request(given, options={"rtol": 1e-6}))
        assert (job.error, job.status) == (None, "completed")
        result = _same(app, job, with_checkpoints(case_id, 1e-6, 100)[0])
        assert result["t_reached"] == 4000.0 and result["notices"] == []
        certificate = result["certificate"]
        assert (certificate["status"], certificate["limitations"]) == ("VERIFIED", [])
        _in_the_bands(result, with_checkpoints(case_id, 1e-6, 100)[0], 1e-6)


def test_the_jump_of_a_flooded_vessel(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """D08-TX-R7, row 4: at rtol 1e-8 the pressure moves by 453 weights, 0.5 Pa, when the last
    vapour goes; at 1e-6 by 2.2, which is no notice (the case above)."""
    support.offer(monkeypatch)
    for app in support.project(tmp_path / "project"):
        given = support.case(app, "TX-4", t_end=2600.0)
        job = support.submitted(app, support.request(given, options={"rtol": 1e-8}))
        (notice,) = support.result_of(app, job)["notices"]
        params = notice["params"]
        assert (notice["code"], params["point"]) == ("state_jump", "drum#contents")
        assert (params["variable"], params["unit"]) == ("drum~x[p]", "Pa")
        assert notice["t"] == pytest.approx(2490.82, abs=0.05)
        assert 100.0 < float(params["weights"]) < 1000.0
        assert 0.1 < abs(float(params["size"])) < 1.0


@pytest.fixture
def surfaces(workers: None, tmp_path: Path) -> Iterator[tuple[Path, dict[str, Any], Any, str]]:
    pytest.importorskip("mcp")
    pytest.importorskip("httpx")
    project = tmp_path / "project"
    for app in support.project(project):
        given = support.case(app, "TX-4", t_end=60.0, inputs=[])
    capability, token = grant(
        project, principal_id="tx", rights=("draft", "execute", "read"), capability_id="tx-1"
    )
    yield project, given, capability, token


def _clients(project: Path, raw: Path, capability: Any, token: str) -> dict[str, Any]:
    out, err = ThreadStream(sys.stdout), ThreadStream(sys.stderr)
    return {
        "python": lambda: PythonProcess(project, capability),
        "cli": lambda: CliClient(project, raw, out, err),
        "http": lambda: HttpClient(project, token),
        "mcp": lambda: McpClient(project, capability),
    }


def _over(client: Any, asked: dict[str, Any]) -> tuple[bool, Any]:
    """(whether refused, the job at its end or the error)."""
    refused, job = client.call("submit_run", asked)
    while not refused and job["status"] not in ("completed", "failed", "cancelled"):
        wait = {"job_id": job["job_id"], "timeout_s": 10.0}
        refused, _ = client.call("wait_job", wait)
        _, job = client.call("get_job", {"job_id": job["job_id"]})
    return refused, job


def test_one_scenario_in_both_forms_over_every_surface(
    surfaces: tuple[Path, dict[str, Any], Any, str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project, given, capability, token = surfaces
    monkeypatch.setattr(sys, "stdout", ThreadStream(sys.stdout))
    monkeypatch.setattr(sys, "stderr", ThreadStream(sys.stderr))
    results = {}
    clients = _clients(project, tmp_path / "raw", capability, token)
    for name, opened in clients.items():
        client = opened()
        if name == "cli":
            client.out, client.err = sys.stdout, sys.stderr
        try:
            made = [_over(client, support.request(given, name))]
            named = made[0][1]["request"]["body"]["documents"]
            made.append(_over(client, support.request(named, f"{name}-2")))
        finally:
            client.close()
        assert named["dynamic_scenario"].keys() == {"artifact_id"}
        for form, (refused, job) in zip(("document", "artifact_id"), made, strict=True):
            assert not refused and job["status"] == "completed", (name, form, job)
            with LocalApplication.open(project) as app:
                results[name, form] = app.artifact_bytes(f"{job['job_id']}:run/result.json")
    assert len(results) == 2 * len(clients) and len(set(results.values())) == 1


def test_no_surface_offers_a_declared_kind(
    surfaces: tuple[Path, dict[str, Any], Any, str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import openflowsheet.registry

    project, given, capability, token = surfaces
    monkeypatch.setattr(openflowsheet.registry, "_process_registry", None)
    monkeypatch.setattr(sys, "stdout", ThreadStream(sys.stdout))
    monkeypatch.setattr(sys, "stderr", ThreadStream(sys.stderr))
    for name, opened in _clients(project, tmp_path / "raw", capability, token).items():
        client = opened()
        if name == "cli":
            client.out, client.err = sys.stdout, sys.stderr
        try:
            asked = {**support.request(given, name), "run_kind": {"id": "synthesis"}}
            refused, error = _over(client, asked)
        finally:
            client.close()
        assert refused and error["detail"]["code"] == "run_kind_unavailable", (name, error)
        assert error["detail"]["package"] == "X24"
