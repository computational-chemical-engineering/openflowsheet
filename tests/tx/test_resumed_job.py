"""A run of kind `transient` that goes on from a checkpoint, through `submit_run` (TX-A12;
TX-design section 7; ADR 0066 D14)."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import transient_support as support  # type: ignore[import-not-found]
from document_support import bound as drum  # type: ignore[import-not-found]
from documents import CASES, bound  # type: ignore[import-not-found]
from test_dynamic_document import limits  # type: ignore[import-not-found]

from openflowsheet.application.jobs.run_host import JobRunHost
from openflowsheet.application.local import LocalApplication
from openflowsheet.dynamic.checkpoint import Envelope
from openflowsheet.dynamic.trajectory import TrajectoryReader
from openflowsheet.runs import transient

SHORT = 400.0
EVERY = {"rtol": 1e-6, "checkpoint_every": 20}


def _reference(app: LocalApplication, job: Any, place: int) -> tuple[dict[str, Any], Any]:
    """`resume_from` of the job's checkpoint `place`, and the document."""
    refs = [e.output for e in app.list_job_events(job.job_id, limit=500).items if e.output]
    found = [ref for ref in refs if ref.kind == "run_checkpoint"][place]
    document = json.loads(app.artifact_bytes(found.artifact_id))
    return found.as_document(), document


def _bits(app: LocalApplication, job: Any, ids: Any, earlier: dict[str, bytes]) -> list[Any]:
    made = support.files(app, job)
    manifest = json.loads(made["trajectory/manifest.json"])
    rows = TrajectoryReader(manifest, ids, lambda name: made.get(name) or earlier.get(name)).rows()
    return [(r.t, r.s, r.order, r.slope_length, r.x.tobytes()) for r in rows]


def _is_the_rest(app: LocalApplication, whole: Any, rest: Any, ids: Any) -> None:
    """Rows, events, counts, ledger, end and notices of `rest` are those of `whole`."""
    assert (rest.error, rest.status) == (None, "completed")
    earlier = support.files(app, whole)
    assert _bits(app, rest, ids, earlier) == _bits(app, whole, ids, {})
    one, other = support.result_of(app, whole), support.result_of(app, rest)
    for name in ("t_reached", "end", "statistics", "trajectory", "ledger", "notices", "events"):
        assert one[name] == other[name], name


# in the worker ------------------------------------------------------------------------------------


@pytest.mark.parametrize("case_id", CASES)
def test_a_registered_case_goes_on_in_a_worker(
    case_id: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    support.offer(monkeypatch)
    support.offer_to_workers(monkeypatch, tmp_path / "site")
    for app in support.project(tmp_path / "project", executor="process"):
        given = support.case(app, case_id)
        whole = support.submitted(app, support.request(given, "whole", options=EVERY))
        assert (whole.error, whole.status) == (None, "completed")
        listed = support.result_of(app, whole)["checkpoints"]
        assert len(listed) > 10 and listed[-1]["kind"] == "run_checkpoint"
        reference, _ = _reference(app, whole, len(listed) // 2)
        asked = support.request(given, "rest", options=EVERY, resume_from=reference)
        rest = support.submitted(app, asked)
        ids = bound(case_id).problem.variable_ids
        _is_the_rest(app, whole, rest, ids)
        certificate = support.result_of(app, rest)["certificate"]
        assert certificate["status"] == "UNVERIFIED"
        assert certificate["limitations"] == [
            {
                "code": "not_rechecked",
                "params": {"subject": "rows_before_checkpoint", "reason": "resumed"},
            }
        ]
        assert {item["outcome"] for item in certificate["items"]} == {"pass"}


# in the test's process ----------------------------------------------------------------------------


@pytest.fixture
def app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[LocalApplication]:
    support.offer(monkeypatch)
    yield from support.project(tmp_path / "project")


FIVE = {"checkpoint_every": 5}


def test_a_cancelled_job_leaves_a_checkpoint_to_go_on_from(
    app: LocalApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The chunk after the last checkpoint is the cancelled job's and is not read again. Up to the
    first event the run has one restart, so the whole of it is checked."""
    given = support.case(app, "TX-4", t_end=SHORT / 2, inputs=[])
    whole = support.submitted(app, support.request(given, "whole", options=FIVE))
    follow, seen = transient._Follow.__call__, []

    def cancelling(self: Any, state: Any) -> None:
        seen.append(state.t)
        if len(seen) == 14:
            app.cancel_job(self._host.job_id)
        follow(self, state)

    with monkeypatch.context() as patched:
        patched.setattr(transient._Follow, "__call__", cancelling)
        cut = support.submitted(app, support.request(given, "cut", options=FIVE))
    assert cut.status == "cancelled"
    names = support.files(app, cut)
    assert {"trajectory/chunk-000002.bin", "trajectory/manifest-000002.json"} <= names.keys()
    reference, document = _reference(app, cut, -1)
    assert document["trajectory_upto_chunk"] == 1
    rest = support.submitted(
        app, support.request(given, "rest", options=FIVE, resume_from=reference)
    )
    _is_the_rest(app, whole, rest, bound("TX-4").problem.variable_ids)
    certificate = support.result_of(app, rest)["certificate"]
    assert (certificate["status"], certificate["limitations"]) == ("VERIFIED", [])


def test_either_form_of_the_scenario_goes_on(app: LocalApplication) -> None:
    """The second request has the scenario as the first one had it, or as the job names it."""
    given = support.case(app, "TX-4", t_end=SHORT / 2, inputs=[])
    whole = support.submitted(app, support.request(given, "whole", options=FIVE))
    reference, _ = _reference(app, whole, 1)
    named = whole.as_document()["request"]["body"]["documents"]
    assert given["dynamic_scenario"].keys() == {"document"}
    assert named["dynamic_scenario"].keys() == {"artifact_id"}
    ids, results = bound("TX-4").problem.variable_ids, []
    for key, documents in (("document", given), ("artifact_id", named)):
        asked = support.request(documents, key, options=FIVE, resume_from=reference)
        rest = support.submitted(app, asked)
        _is_the_rest(app, whole, rest, ids)
        assert support.result_of(app, rest)["certificate"]["status"] == "VERIFIED"
        results.append(rest.as_document()["request"]["body"])
    assert results[0] == results[1]


def test_a_condition_of_the_scenario_goes_on(app: LocalApplication) -> None:
    """From a checkpoint before the event of a program and from one after it: the event has its
    instant, and the value before and after, of the run that was not interrupted."""
    event = {
        "id": "trip",
        "function": {"program": "limits", "output": "over"},
        "direction": "falling",
        "priority": 1,
        "actions": [{"set": {"specification": "q_drum"}, "value": 0.0}],
    }
    programs = limits({"kind": "pressure", "value": 9.9e5})
    members = {"t_end": 150.0, "record": "every_step", "events": [event], "programs": programs}
    given = support.drum(app, **members)
    whole = support.submitted(app, support.request(given, "whole", options=FIVE))
    (found,) = support.result_of(app, whole)["events"]
    assert (found["from"], found["to"]) == ({"q_drum~p": 1.7e6}, {"q_drum~p": 0.0})
    count, ids = len(support.result_of(app, whole)["checkpoints"]), drum().problem.variable_ids
    bodies = [_reference(app, whole, k)[1]["body"] for k in range(count)]
    times = [body["t_r"] + body["history"][0]["s"] for body in bodies]
    assert times[0] < found["t"] < times[-1]
    for place in (0, count - 1):
        reference, _ = _reference(app, whole, place)
        asked = support.request(given, f"rest-{place}", options=FIVE, resume_from=reference)
        _is_the_rest(app, whole, support.submitted(app, asked), ids)


def test_a_checkpoint_of_another_run_is_refused_by_field(
    app: LocalApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Each input by its role, and of two that differ the first."""
    given = support.case(app, "TX-4", t_end=20.0, inputs=[])
    made = support.submitted(app, support.request(given, "a", options=FIVE))
    reference, document = _reference(app, made, 0)
    roles = ["revision", "dynamic_scenario", "options", "policy", "data_lock", "program"]
    assert document["inputs"].keys() == {*roles, "time_files"}

    def refused(key: str, documents: Any, options: Any) -> Any:
        asked = support.request(documents, key, options=options, resume_from=reference)
        error = support.submitted(app, asked).error
        assert error.code == "unsupported"
        assert error.detail["pointer"] == "/body/resume_from"
        assert error.detail["code"] == "checkpoint_incompatible"
        return error.detail["field"]

    other = support.case(app, "TX-9B", t_end=20.0, inputs=[])
    scenario = {**given["dynamic_scenario"]["document"], "t_end": 21.0}
    longer = {**given, "dynamic_scenario": {"document": scenario}}
    assert refused("b", given, {**FIVE, "rtol": 1e-5}) == "options"
    assert refused("c", longer, FIVE) == "dynamic_scenario"
    assert refused("d", other, FIVE) == "revision"
    assert refused("e", longer, {**FIVE, "rtol": 1e-5}) == "dynamic_scenario"
    envelope = transient._envelope
    for places in (["policy"], ["data_lock"], ["program"], ["program", "policy"]):

        def of_another(*host: Any, places: Any = places) -> Envelope:
            found = envelope(*host)
            return replace(found, inputs={**found.inputs, **dict.fromkeys(places, "0" * 64)})

        monkeypatch.setattr(transient, "_envelope", of_another)
        assert refused("-".join(places), given, FIVE) == places[-1]


#: What the checkpoint pins, by file: the field that a refusal names.
PINNED = {
    "trajectory/manifest-000001.json": "trajectory",
    "trajectory/chunk-000000.bin": "trajectory",
    "decision-records/index-000001.json": "decisions",
    "decision-records/part-0000.json": "decisions",
}


def test_an_earlier_file_that_is_gone_or_changed_refuses_before_a_step(
    app: LocalApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    """D-3. Nothing is opened and nothing solved: `prepared` is not reached. Without the index the
    result would have no event from before the checkpoint."""
    given = support.case(app, "TX-4", t_end=60.0, inputs=[])
    made = support.submitted(app, support.request(given, "whole", options=FIVE))
    reference, document = _reference(app, made, 1)
    written = support.files(app, made)
    assert document["trajectory_upto_chunk"] == 1
    assert document["files"] == {
        "trajectory": hashlib.sha256(written["trajectory/manifest-000001.json"]).hexdigest(),
        "decisions": hashlib.sha256(written["decision-records/index-000001.json"]).hexdigest(),
    }
    solved: list[int] = []
    prepared, earlier = transient.prepared, JobRunHost.earlier

    def counted(*args: Any) -> Any:
        solved.append(1)
        return prepared(*args)

    monkeypatch.setattr(transient, "prepared", counted)

    def resumed(key: str) -> Any:
        asked = support.request(
            given, key.replace(" ", ":").replace("/", ":"), options=FIVE, resume_from=reference
        )
        return support.submitted(app, asked)

    def refused(key: str) -> Any:
        job = resumed(key)
        assert (job.status, job.outputs, solved) == ("failed", (), []), key
        assert job.error.detail["code"] == "checkpoint_incompatible"
        return job.error.detail["field"]

    for name, field in PINNED.items():
        row = app.store.artifact(f"{made.job_id}:run/{name}")
        assert row is not None
        path = app.files_root / row.relpath
        held = path.read_bytes()
        path.unlink()
        assert refused(f"gone {name}") == field
        other = bytearray(held)
        other[len(other) // 2] ^= 1
        path.write_bytes(bytes(other))
        assert refused(f"changed {name}") == field
        path.write_bytes(held)

        # a store that has the changed file as its own: the pin tells
        def another(self: Any, asked: str, name: str = name, data: bytes = bytes(other)) -> Any:
            return data if asked == name else earlier(self, asked)

        with monkeypatch.context() as patched:
            patched.setattr(JobRunHost, "earlier", another)
            assert refused(f"registered {name}") == field

    assert resumed("all there").status == "completed" and solved == [1]
