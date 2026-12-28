"""F7-WO8 (ADR 0066 D13, D14, Amendment 1 A-9; exits E-F7-9, E-F7-10): a run resumed from a
checkpoint, in a process of its own, writes byte for byte what the run that was not interrupted
writes after it. No tolerance stands in for the bytes."""

from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import pytest
import resume_runs
from drum_runs import drum, drum_run, feed
from resume_runs import TOUCH, Probe, differing

from openflowsheet.application.v2_dynamic_run import run_problem
from openflowsheet.canonical import canonical_json
from openflowsheet.dynamic import resume as resuming
from openflowsheet.dynamic.checkpoint import CheckpointError, Envelope, decoded, encoded
from openflowsheet.dynamic.record import interpolated
from openflowsheet.dynamic.resume import Checkpoints
from openflowsheet.dynamic.stepper import Along, StepSettings, resume
from openflowsheet.dynamic.trajectory import TrajectoryReader
from openflowsheet.schema_check import DocumentSchemaError, validate_document

#: The drum's: the first after liquid has appeared, one by the cadence, the first after it has left.
CHOSEN = {"drum": (0, 1, 4), "tank": (0, 4, 7)}


@pytest.fixture(scope="module")
def whole(tmp_path_factory: pytest.TempPathFactory) -> Callable[[str, int], tuple[Probe, Any]]:
    """The uninterrupted run of a case at an order, made once."""
    made: dict[tuple[str, int], tuple[Probe, Any]] = {}

    def of(case: str, order: int) -> tuple[Probe, Any]:
        if (case, order) not in made:
            probe = Probe(case, order, tmp_path_factory.mktemp(f"{case}{order}"))
            made[case, order] = probe, probe.run()
        return made[case, order]

    return of


@pytest.mark.parametrize("order", [1, 2])
@pytest.mark.parametrize("case", ["tank", "drum"])
def test_a_resumed_run_writes_the_same_bytes(
    whole: Any, tmp_path: Path, case: str, order: int
) -> None:
    probe, result = whole(case, order)
    assert result.end is None
    for index in CHOSEN[case]:
        name = f"checkpoint-{index:06d}.json"
        assert name in probe.checkpoints
        made = tmp_path / str(index)
        command = [sys.executable, resume_runs.__file__, case, str(order)]
        subprocess.run([*command, str(probe.directory / name), str(made)], check=True)
        assert differing(probe.directory, made, name) == []
        assert len(list(made.glob("trajectory/*.bin"))) == len(probe.checkpoints) - index
    if case == "drum":
        first = json.loads((probe.directory / "checkpoint-000000.json").read_bytes())["body"]
        born = next(group for group in result.groups if group.changes)
        rows = [row.t for row in result.rows]
        steps = rows.index(_time(first)) - rows.index(born.t)
        assert steps <= 3  # the event's step, the state after the group, one step


def _time(body: Any) -> float:
    """The time of the checkpoint's state."""
    return float(body["t_r"] + body["history"][0]["s"])


def _dropped_rows(body: Any) -> None:
    del body["history"][1:]


def _dropped_memory(body: Any) -> None:
    body["events"]["watches"] = []


def _dropped_steps(body: Any) -> None:
    body["counters"]["accepted_steps"] = 0


def _dropped_segment(body: Any) -> None:
    body["inputs"]["feed"] = 0


def _dropped_assignment(body: Any) -> None:
    body["assigned"]["parameters"]["k"] = 1.0


@pytest.mark.parametrize(
    ("index", "change"),
    [
        (4, _dropped_rows),
        (0, _dropped_memory),
        (4, _dropped_steps),
        (4, _dropped_segment),
        (0, _dropped_assignment),
    ],
)
def test_what_is_dropped_from_the_body_is_seen(
    whole: Any, tmp_path: Path, index: int, change: Any
) -> None:
    """The control of the test above: each member is needed."""
    probe, _ = whole("tank", 2)
    name = f"checkpoint-{index:06d}.json"
    Probe("tank", 2, tmp_path / "same").resume(probe.directory / name)
    assert differing(probe.directory, tmp_path / "same", name) == []
    Probe("tank", 2, tmp_path / "other").resume(probe.directory / name, change)
    assert differing(probe.directory, tmp_path / "other", name) != []


@pytest.mark.parametrize("order", [1, 2])
def test_a_touch_that_a_checkpoint_divides_is_reported(
    whole: Any, tmp_path: Path, order: int
) -> None:
    """F7-REVIEW-C, C-15: a function came into its band before the checkpoint and leaves it
    after."""
    probe, result = whole("tank", order)
    ((after, key),) = result.touched
    assert after > TOUCH
    bodies = {
        name: json.loads((probe.directory / name).read_bytes())["body"]
        for name in probe.checkpoints
    }
    (name,) = [n for n, body in bodies.items() if _time(body) == TOUCH]
    watches = bodies[name]["events"]["watches"]
    assert [watch[-1] for watch in watches if tuple(watch[:3]) == key] == [True]
    assert Probe("tank", order, tmp_path).resume(probe.directory / name).touched == [(after, key)]


def test_a_checkpoint_near_a_boundary_waits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Where the points do not open at the held values nothing is written and the next step tries
    again; the run itself is the one that was never asked."""
    asked: list[float] = []
    actual = resuming._reopen

    def refusing(state: Any, signature: Any) -> bool:
        asked.append(state.t)
        return len(asked) > 2 and actual(state, signature)

    monkeypatch.setattr(resuming, "_reopen", refusing)
    probe = Probe("tank", 1, tmp_path)
    result = probe.run()
    first = json.loads((tmp_path / probe.checkpoints[0]).read_bytes())["body"]
    assert _time(first) == asked[2]
    rows = [row.t for row in result.rows]
    at = rows.index(asked[0])
    assert rows[at : at + 3] == asked[:3]


def test_a_stored_signature_that_does_not_open_is_refused(whole: Any, tmp_path: Path) -> None:
    probe, _ = whole("drum", 1)

    def change(body: Any) -> None:
        (entry,) = [e for e in body["signature"] if e[:2] == ["phase_set", "drum#contents"]]
        entry[2] = "FLUID"  # two phases are held there

    with pytest.raises(CheckpointError, match=r"checkpoint_incompatible\(signature\)"):
        Probe("drum", 1, tmp_path).resume(probe.directory / "checkpoint-000000.json", change)

    def other(body: Any) -> None:
        body["integrator"]["h_next"] = 1.0

    with pytest.raises(CheckpointError, match=r"checkpoint_incompatible\(integrator\)"):
        Probe("drum", 1, tmp_path).resume(probe.directory / "checkpoint-000000.json", other)


# -- the envelope, E-F7-10 -------------------------------------------------------------------------

OWN: dict[str, Any] = {
    "run_kind": ("transient", "1.0.0"),
    "route": ("dae-bdf", "1.0.0"),
    "inputs": {"revision": "a" * 64, "dynamic_scenario": "b" * 64},
    "model_version": "m-1",
    "extensions": [("run_kind", "transient", "1.0.0")],
    "body_schema": resuming.BODY_SCHEMA,
}


def _body(whole: Any) -> Any:
    probe, _ = whole("tank", 1)
    return json.loads((probe.directory / "checkpoint-000004.json").read_bytes())["body"]


def test_the_envelope_comes_back(whole: Any) -> None:
    body = _body(whole)
    document = Envelope(**OWN).document(body, 4, 17)
    assert Envelope(**OWN).body_of(json.loads(json.dumps(document))) == body
    assert (document["trajectory_upto_chunk"], document["job_sequence"]) == (4, 17)


@pytest.mark.parametrize(
    ("member", "value", "field"),
    [
        ("inputs", {**OWN["inputs"], "dynamic_scenario": "c" * 64}, "dynamic_scenario"),
        ("inputs", dict.fromkeys(OWN["inputs"], "c" * 64), "revision"),
        ("inputs", {**OWN["inputs"], "program": "c" * 64}, "program"),
        ("inputs", {"dynamic_scenario": "b" * 64}, "revision"),
        ("model_version", "m-2", "model_version"),
        ("extensions", [("run_kind", "transient", "1.0.1")], "extensions_used_sha256"),
        ("run_kind", ("transient", "1.1.0"), "run_kind"),
        ("route", ("other", "1.0.0"), "route"),
        ("body_schema", "run-checkpoint.schema.json", "body_schema"),
    ],
)
def test_another_run_refuses_the_checkpoint_by_field(
    whole: Any, member: str, value: Any, field: str
) -> None:
    document = Envelope(**OWN).document(_body(whole), 4, 17)
    with pytest.raises(CheckpointError) as caught:
        Envelope(**{**OWN, member: value}).body_of(document)
    assert str(caught.value) == f"checkpoint_incompatible({field})"
    assert dict(caught.value.coded.params) == {"field": field}


def test_another_format_and_a_broken_body_are_refused(whole: Any) -> None:
    document = Envelope(**OWN).document(_body(whole), None, 0)
    for given, field in (
        ({**document, "checkpoint_format": "v0"}, "checkpoint_format"),
        ({**document, "body": {}}, "body"),
        ({k: v for k, v in document.items() if k != "inputs"}, "revision"),
        ([], "checkpoint_format"),
    ):
        with pytest.raises(CheckpointError, match=rf"\({field}\)"):
            Envelope(**OWN).body_of(given)


# -- F7 rulings R4-8 and R4-9: the largest flows and the notices -----------------------------------


@pytest.mark.parametrize("order", [1, 2])
def test_the_largest_flows_are_those_of_every_accepted_row_so_far(whole: Any, order: int) -> None:
    """R4-8, bit for bit, at the later checkpoints too."""
    probe, result = whole("drum", order)
    given = resume_runs.drum()[1]()[0]
    columns = {name: given.problem.variable_ids.index(name) for name in given.outlets}
    assert columns and len(probe.checkpoints) > 2
    earlier = 0
    for name in probe.checkpoints:
        body = json.loads((probe.directory / name).read_bytes())["body"]
        rows = [row.x for row in result.rows if row.t <= _time(body)]
        assert body["largest"] == {v: max(0.0, *(x[at] for x in rows)) for v, at in columns.items()}
        now = [rows[-1][at] for at in columns.values()]
        earlier += any(
            kept > flow for kept, flow in zip(body["largest"].values(), now, strict=True)
        )
    assert earlier > 1  # not only the present flows


def test_a_resumed_run_has_the_notices_before_its_checkpoint() -> None:
    """R4-8. The drum at a small flow has one at t0 and one at the breakpoint of its feed."""
    found = drum(0.5, [feed((2.0,), (1e-9, 1e-9))], 8.0)
    settings, bodies = StepSettings(1.0), []

    def cadence() -> Checkpoints:
        return Checkpoints(lambda body: bodies.append(canonical_json(body)), 2)

    _, result = drum_run(found, settings, cadence())
    written = list(bodies)
    assert [t for t, _ in result.limitations] == [0.0, 2.0] and len(written) > 2
    for index, text in enumerate(written):
        bodies.clear()
        body = json.loads(text)
        validate_document(resuming.BODY_SCHEMA, body)
        resumed = resume(run_problem(found), body, settings, Along(checkpoints=cadence()))
        assert resumed.limitations == result.limitations
        assert bodies == written[index + 1 :]


def _without_largest(body: Any) -> None:
    del body["largest"]


def _without_notices(body: Any) -> None:
    del body["events"]["notices"]


def _with_slides(body: Any) -> None:
    body["events"]["slides"] = []


def _with_another_outlet(body: Any) -> None:
    body["largest"]["other"] = body["largest"].popitem()[1]


@pytest.mark.parametrize(
    "change", [_without_largest, _without_notices, _with_slides, _with_another_outlet]
)
def test_a_body_without_a_member_or_with_another_is_refused(
    whole: Any, tmp_path: Path, change: Any
) -> None:
    """R4-9. The names of the outlets are checked against the problem's."""
    probe, _ = whole("drum", 1)
    name = "checkpoint-000001.json"
    document = json.loads((probe.directory / name).read_bytes())
    change(document["body"])
    (tmp_path / name).write_bytes(canonical_json(document))
    beside = name.replace("checkpoint", "manifest")
    (tmp_path / beside).write_bytes((probe.directory / beside).read_bytes())
    with pytest.raises(CheckpointError, match=r"checkpoint_incompatible\(body\)"):
        Probe("drum", 1, tmp_path / "part").resume(tmp_path / name)


def test_a_vector_comes_back_bitwise() -> None:
    given = np.array([[np.pi, 5e-324], [-0.0, -1e300]])
    assert decoded(encoded(given)).tobytes() == (given + 0.0).tobytes()


# -- the record interval ---------------------------------------------------------------------------


def _recorded(probe: Probe, problem: Any) -> list[Any]:
    manifest = json.loads((probe.directory / "manifest.json").read_bytes())

    def read(name: str) -> bytes:
        return (probe.directory / name).read_bytes()

    return TrajectoryReader(manifest, problem.variable_ids, read).rows()


@pytest.mark.parametrize("order", [1, 2])
def test_an_interval_records_between_the_steps_and_changes_none(
    whole: Any, tmp_path: Path, order: int
) -> None:
    every, result = whole("tank", order)
    probe = Probe("tank", order, tmp_path / "whole", interval=0.7)
    sampled = probe.run()
    assert [r.x.tobytes() for r in sampled.rows] == [r.x.tobytes() for r in result.rows]
    rows = _recorded(probe, resume_runs.tank().problem)
    grid = [0.0 + n * 0.7 for n in range(29)]
    assert set(grid) <= {row.t for row in rows} and rows[-1].t == 20.0
    assert probe.interpolated == []
    accepted = {(row.t, row.order): row.x for row in result.rows}
    between = [row for row in rows if (row.t, row.order) not in accepted]
    assert len(between) > 20
    for row in between:
        assert row.x[1] == pytest.approx(2.0 * row.x[0], rel=1e-14)  # the algebraic row holds
        if order == 1:
            old, new = (
                max(k for k in accepted if k[0] < row.t),
                min(k for k in accepted if k[0] > row.t),
            )
            part = (row.t - old[0]) / (new[0] - old[0])
            line = accepted[old][0] + part * (accepted[new][0] - accepted[old][0])
            assert row.x[0] == pytest.approx(line, rel=1e-14)
    name = probe.checkpoints[3]
    Probe("tank", order, tmp_path / "part", interval=0.7).resume(probe.directory / name)
    assert differing(probe.directory, tmp_path / "part", name) == []


def test_the_drum_between_its_steps(whole: Any, tmp_path: Path) -> None:
    """The held solve between the steps leaves the run as it was, bit for bit, and its states
    satisfy the algebraic rows."""
    _, result = whole("drum", 1)
    probe = Probe("drum", 1, tmp_path, interval=3.0)
    sampled = probe.run()
    assert [r.x.tobytes() for r in sampled.rows] == [r.x.tobytes() for r in result.rows]
    assert sampled.solves == result.solves
    assert probe.interpolated == []


def test_the_polynomial_goes_through_its_rows() -> None:
    times = (3.0, 2.0, 0.5)
    rows = [np.array([t**2 - t, 4.0]) for t in times]
    assert interpolated(times, rows, 1.1) == pytest.approx([1.1**2 - 1.1, 4.0], rel=1e-14)
    assert list(interpolated(times, rows, 2.0)) == list(rows[1])


def test_the_programs_hash_is_of_its_version_and_every_module(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """F7-REVIEW-C, C-1: the version alone is the same for two development builds."""
    from openflowsheet.dynamic import checkpoint  # noqa: PLC0415

    seen: list[list[str]] = []

    def hashed(content: str) -> str:
        def self_sha256(_root: Path, modules: list[str]) -> str:
            seen.append(list(modules))
            return content

        monkeypatch.setattr(checkpoint, "self_sha256", self_sha256)
        return checkpoint.program_sha256()

    first = hashed("a")
    assert {
        "openflowsheet/__init__.py",
        "openflowsheet/studies/nlp/formulation.py",
    } <= set(seen[0])
    assert hashed("b") != first
    monkeypatch.setattr(checkpoint, "__version__", "0.0.0")
    assert hashed("a") != first


def test_a_body_has_the_largest_closure_per_balance() -> None:
    """F7-REVIEW-C, C-11: base64, and `ledger` stays closed otherwise. A resumed run goes on from it
    (TX-design, section 3), so a body without it is refused."""
    fixture = Path(__file__).parent / "fixtures" / "transient_checkpoint" / "with_closure.json"
    body = json.loads(fixture.read_bytes())
    assert decoded(body["ledger"]["closure"]).tolist() == [2.5e-13]
    validate_document(resuming.BODY_SCHEMA, body)
    for ledger in ({"closure": [2.5e-13]}, {"closures": ""}):
        with pytest.raises(DocumentSchemaError):
            validate_document(resuming.BODY_SCHEMA, {**body, "ledger": body["ledger"] | ledger})
    del body["ledger"]["closure"]
    with pytest.raises(DocumentSchemaError):
        validate_document(resuming.BODY_SCHEMA, body)
