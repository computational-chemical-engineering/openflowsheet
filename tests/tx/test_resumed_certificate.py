"""The certificate of a run that goes on from a checkpoint is that of the whole run (ADR 0066
Amendment 4 D-4; TX-design 15.2): it reads the earlier jobs' rows and decisions, and a fault in them
fails it."""

from __future__ import annotations

import functools
import json
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import documents  # type: ignore[import-not-found]
import pytest
import transient_support as support  # type: ignore[import-not-found]
from memory_host import Host, altered  # type: ignore[import-not-found]
from test_submit_run_cubic import cubic_drum  # type: ignore[import-not-found]

from openflowsheet.application.jobs.runner import record_stack
from openflowsheet.application.v2_dynamic import bind_dynamic
from openflowsheet.dynamic.trajectory import TrajectoryReader
from openflowsheet.orchestrator.dynamic_policy import TX_DYNAMIC_V1
from openflowsheet.verify.trajectory import RESUMED

TRIP = {
    "id": "trip",
    "function": {"program": "limits", "output": "over"},
    "direction": "falling",
    "priority": 1,
    "actions": [{"set": {"specification": "q_drum"}, "value": 0.0}],
}


def _tripped(app: Any) -> Any:
    """The steam drum with an event of the scenario at about 97 s."""
    from test_dynamic_document import limits  # type: ignore[import-not-found]  # noqa: PLC0415

    programs = limits({"kind": "pressure", "value": 9.9e5})
    return support.drum(app, t_end=150.0, record="every_step", events=[TRIP], programs=programs)


#: The documents, and the accepted steps from one checkpoint to the next.
CASES: dict[str, tuple[Callable[[Any], Any], int]] = {
    "TX-4": (lambda app: support.case(app, "TX-4"), 20),
    "TX-9B": (lambda app: support.case(app, "TX-9B"), 20),
    "the cubic drum": (lambda app: cubic_drum(app, 80.0), 5),
    "an event of the scenario": (_tripped, 5),
}


@pytest.fixture(scope="module")
def whole(tmp_path_factory: Any) -> Iterator[Callable[[str], Host]]:
    """The run of a case that nothing stopped."""

    @functools.cache
    def run(name: str) -> Host:
        given, every = CASES[name]
        path: Path = tmp_path_factory.mktemp("project") / "project"
        for app in support.project(path):
            asked = given(app)
            with app.store.reading() as connection:
                stored = app.store.get_revision(connection, asked["revision"]["revision_id"])
            papers = {
                "revision": stored.as_document(),
                "dynamic_scenario": asked["dynamic_scenario"]["document"],
            }
            records = record_stack(app.store.directory, app.store)
            options = {"rtol": 1e-6, "checkpoint_every": every}
            return Host(papers, records, options).ran()
        raise AssertionError

    with pytest.MonkeyPatch.context() as patched:
        support.offer(patched)
        yield run


def _places(host: Host) -> tuple[str, str]:
    """A checkpoint in the middle of those before the last event, and the first one after it."""
    last = host.result["events"][-1]["t"]
    before = [name for name, t in host.checkpoints.items() if t < last]
    after = [name for name, t in host.checkpoints.items() if t > last]
    return before[len(before) // 2], after[0]


def _is_that_of(whole: Host, rest: Host, t: float) -> None:
    """`VERIFIED`, and the document of `whole` but for the statement of the checkpoint at `t`."""
    one, other = whole.result, rest.result
    assert other["certificate"]["status"] == "VERIFIED"
    assert other["certificate"]["limitations"] == one["certificate"]["limitations"]
    statement = other["certificate"]["statements"].pop()
    assert statement == RESUMED.format(t=t) and f"t = {t:g} s" in statement
    assert other["certificate"] == one["certificate"]
    for name in ("events", "ledger", "notices", "statistics", "trajectory", "end"):
        assert other[name] == one[name], name


@pytest.mark.parametrize("name", CASES)
def test_the_certificate_is_that_of_the_run_that_was_not_stopped(name: str, whole: Any) -> None:
    host = whole(name)
    assert host.result["certificate"]["status"] == "VERIFIED"
    assert not any("checkpoint" in line for line in host.result["certificate"]["statements"])
    for place in _places(host):
        _is_that_of(host, host.resumed(place), host.checkpoints[place])


@pytest.mark.parametrize("name", CASES)
def test_and_after_two_resumes(name: str, whole: Any) -> None:
    host = whole(name)
    middle, after = _places(host)
    second = host.resumed(middle)
    assert after in second.checkpoints
    third = second.resumed(after)
    assert third.files.keys() < second.files.keys()
    _is_that_of(host, third, host.checkpoints[after])


# controls: every hash is made again, so only the certificate can see the fault -------------------


def _failed(host: Host, place: str, **changes: Any) -> dict[str, Any]:
    """The items that fail in the run from `place` with the earlier files altered."""
    found = host.resumed(place, altered(host.files, place, **changes)).result["certificate"]
    assert found["status"] == "FAILED"
    return {i["id"]: i["subject"] for i in found["items"] if i["outcome"] == "fail"}


def test_the_files_made_again_without_a_change_are_the_files(whole: Any) -> None:
    host = whole("TX-4")
    _, place = _places(host)
    again = altered(host.files, place)
    assert again == host.files
    assert host.resumed(place, again).result["certificate"]["status"] == "VERIFIED"


def test_a_holdup_of_an_earlier_row(whole: Any) -> None:
    """1e-6 off, before the first event."""
    host, column = whole("TX-4"), "drum@mixed#cv~N[A]"
    at = documents.bound("TX-4").problem.variable_ids.index(column)

    def row(index: int, x: Any) -> None:
        if index == 40:
            x[at] *= 1.0 + 1e-6

    assert _failed(host, _places(host)[1], row=row) == {
        "balance_rows": column,
        "algebraic_rows": "drum.volume_state",
    }


def test_an_earlier_group_without_its_events(whole: Any) -> None:
    host = whole("TX-4")

    def entries(found: list[Any]) -> None:
        first = next(k for k, entry in enumerate(found) if entry["kind"] == "event")
        assert found[first - 1]["kind"] == "group"
        while found[first]["kind"] == "event":
            del found[first]

    assert _failed(host, _places(host)[1], entries=entries)["phase_sets"] == documents.POINT


def test_the_duty_that_an_event_set_is_in_the_rows(whole: Any) -> None:
    """FINDING TX-WO11-A: 1.7 MW up to the event at 96.747 s, and 0 in every row after it."""
    host = whole("an event of the scenario")
    (event,) = [e for e in host.result["events"] if e["id"] == "trip"]
    assert event["t"] == pytest.approx(96.747, abs=2e-3)
    papers = (host.documents["revision"], host.documents["dynamic_scenario"], host.records)
    ids = bind_dynamic(*papers, policy=TX_DYNAMIC_V1).problem.variable_ids
    manifest = json.loads(host.files["trajectory/manifest.json"])
    rows = TrajectoryReader(manifest, ids, host.files.get).rows()
    duty = ids.index("drum~Q[duty]")
    before = {float(row.x[duty]) for row in rows if row.t < event["t"]}
    after = {float(row.x[duty]) for row in rows if row.t > event["t"]}
    assert before == {1.7e6} and after == {0.0}
    assert host.result["certificate"]["status"] == "VERIFIED"


def test_a_value_that_an_earlier_event_wrote(whole: Any) -> None:
    host = whole("an event of the scenario")

    def entries(found: list[Any]) -> None:
        (event,) = [e for e in found if e["kind"] == "event" and e["r0"]["id"] == "trip"]
        assert event["r0"]["to"] == {"q_drum~p": 0.0}
        event["r0"]["to"]["q_drum~p"] = 1e4

    found = _failed(host, _places(host)[1], entries=entries)
    assert found["algebraic_rows"] and "q_drum" in found["algebraic_rows"]
