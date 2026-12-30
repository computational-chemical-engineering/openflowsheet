"""A job with a co-simulated unit that goes on from a checkpoint (TX-A12, TX-A15; TX-design sections
6 and 15.2): the jacket of `jacket_unit` on the drum of TX-4."""

from __future__ import annotations

import functools
import hashlib
import json
from collections.abc import Callable, Mapping
from typing import Any, Final

import pytest
import transient_support as support  # type: ignore[import-not-found]
from jacket_unit import Jacket, JacketChild, offered  # type: ignore[import-not-found]
from memory_host import Host  # type: ignore[import-not-found]
from test_cosimulated_unit import _asked, app, host  # type: ignore[import-not-found]
from test_resumed_job import _reference  # type: ignore[import-not-found]

from openflowsheet.canonical import canonical_json
from openflowsheet.dynamic.checkpoint import CheckpointError
from openflowsheet.schema_check import validate_document

__all__ = ["app", "offered"]
pytestmark = pytest.mark.usefixtures("offered")

EVERY: Final = {"rtol": 1e-6, "checkpoint_every": 20}
NOTICE: Final = "cosimulation_state_not_exported"


@functools.cache
def whole() -> tuple[Host, list[tuple[float, float]]]:
    """A job with a checkpoint at about every second exchange, and its child's calls."""
    found = host(10.0, options=EVERY).ran()
    return found, JacketChild.made[-1].calls


def _of_the_run(result: Mapping[str, Any]) -> dict[str, Any]:
    """A result without the checkpoints, which are the job's own, and with the one statement of the
    certificate that a resumed run has more taken out."""
    found: dict[str, Any] = json.loads(json.dumps(result))
    del found["checkpoints"]
    said = found["certificate"]["statements"]
    found["certificate"]["statements"] = [s for s in said if "went on from a checkpoint" not in s]
    assert len(said) - len(found["certificate"]["statements"]) <= 1
    return found


def _is_the_rest(one: Mapping[str, bytes], other: Mapping[str, bytes]) -> None:
    """The files of the resumed job `other` are those that the job `one` wrote after the checkpoint,
    the exchange record and the result those of the whole run."""
    assert one["exchange-record.json"] == other["exchange-record.json"]
    assert _of_the_run(json.loads(one["result.json"])) == _of_the_run(
        json.loads(other["result.json"])
    )
    own = [n for n in other if n.startswith(("trajectory/chunk", "exchange-records/"))]
    assert own != [] and [n for n in own if one[n] != other[n]] == []


# (b), (g) ----------------------------------------------------------------------------------------


@pytest.mark.parametrize("place", [0, 4, -1])
def test_a_job_goes_on(place: int) -> None:
    first, calls = whole()
    name, t = list(first.checkpoints.items())[place]
    rest = first.resumed(name)
    _is_the_rest(first.files, rest.files)
    child = JacketChild.made[-1]
    assert (child.begun, child.closed) == (0, 1)
    assert child.calls == [call for call in calls if call[0] >= t] and child.calls[0][0] == t
    certificate = rest.result["certificate"]
    assert certificate["status"] == "UNVERIFIED"
    assert {item["outcome"] for item in certificate["items"]} == {"pass"}
    assert "went on from a checkpoint" in certificate["statements"][-1]


def test_a_submitted_job_goes_on_and_again(app: Any) -> None:
    given = _asked(app, exchanges={"jacket": {"step": 10.0}})
    first = support.submitted(app, support.request(given, "whole", options=EVERY))
    earlier, before = first, support.files(app, first)
    for key in ("rest", "rest-of-the-rest"):
        reference, _ = _reference(app, earlier, 1)
        asked = support.request(given, key, options=EVERY, resume_from=reference)
        job = support.submitted(app, asked)
        assert (job.error, job.status) == (None, "completed")
        _is_the_rest(before, support.files(app, job))
        assert support.named_columns(app, job) == support.named_columns(app, first)
        earlier = job
    assert len(JacketChild.made) == 3


def test_the_files_of_a_checkpoint() -> None:
    """Each pins the part of the exchange record that was written with it, and that the one before;
    together the parts are the record up to there. The child's state is a file."""
    first, _ = whole()
    record = json.loads(first.files["exchange-record.json"])
    parts: list[Any] = []
    previous = None
    for name, t in first.checkpoints.items():
        document, place = json.loads(first.files[name]), name[-11:-5]
        data = first.files[f"exchange-records/part-{place}.json"]
        state = first.files[f"exchange-records/state-{place}.bin"]
        assert document["files"]["exchanges"] == hashlib.sha256(data).hexdigest()
        assert document["body"]["child_state"] == hashlib.sha256(state).hexdigest()
        part = json.loads(data)
        validate_document("exchange-record.schema.json", part)
        assert part.get("previous") == previous
        previous = {"part": int(place), "sha256": document["files"]["exchanges"]}
        parts += part["exchanges"]
        assert [one["t"] for one in parts] == [e["t"] for e in record["exchanges"] if e["t"] < t]
        assert next(e for e in record["exchanges"] if e["t"] == t)["snapshot"] == {
            "sha256": document["body"]["child_state"]
        }
    assert parts == record["exchanges"][: len(parts)] and len(parts) > 10


# (d): a unit without a state ----------------------------------------------------------------------


def _raises(self: Any) -> bytes:
    raise RuntimeError("no state " * 50)


@pytest.mark.parametrize(
    ("export", "detail"),
    [
        (lambda self: None, {}),
        (_raises, {"detail": ("RuntimeError: " + "no state " * 50)[:200]}),
        (lambda self: "text", {"detail": "str"}),
    ],
    ids=["none", "raises", "no bytes"],
)
def test_a_unit_that_gives_no_state(
    export: Callable[[Any], Any], detail: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The run goes on, has no checkpoint and says so once, with what the unit raised or gave."""
    asked = []

    def counted(self: Any) -> Any:
        asked.append(self)
        return export(self)

    monkeypatch.setattr(JacketChild, "export_state", counted)
    found = host(10.0, options=EVERY).ran()
    result = found.result
    assert (result["end"], result["t_reached"], len(asked)) == (None, 200.0, 1)
    said = [(one["code"], one["params"]) for one in result["notices"] if one["code"] == NOTICE]
    assert said == [(NOTICE, {"unit": "jacket", **detail})]
    assert not [n for n in found.files if n.startswith(("checkpoints/", "exchange-records/"))]
    record = json.loads(found.files["exchange-record.json"])
    assert {one["snapshot"] for one in record["exchanges"]} == {None}
    assert JacketChild.made[-1].closed == 1


def test_a_unit_that_exports_has_no_notice() -> None:
    first, _ = whole()
    assert NOTICE not in [one["code"] for one in first.result["notices"]]
    assert len(first.checkpoints) > 5


# (e): the refusals --------------------------------------------------------------------------------


def _place(kind: str, which: int) -> str:
    found = sorted(n for n in whole()[0].files if n.startswith(f"exchange-records/{kind}-"))
    return found[which]


@pytest.mark.parametrize("gone", [True, False], ids=["gone", "changed"])
@pytest.mark.parametrize(
    ("kind", "which", "field"),
    [("part", 0, "exchanges"), ("part", 4, "exchanges"), ("state", 4, "child_state")],
)
def test_a_file_that_is_not_the_one_it_was(kind: str, which: int, field: str, gone: bool) -> None:
    """Refused before a child is made: the first part, the newest, and the unit's state."""
    first, _ = whole()
    files, name = dict(first.files), _place(kind, which)
    if gone:
        del files[name]
    else:
        files[name] = files[name][:-1] + bytes([files[name][-1] ^ 1])
    children = len(JacketChild.made)
    with pytest.raises(CheckpointError) as caught:
        first.resumed(list(first.checkpoints)[4], files)
    assert caught.value.coded.params == {"field": field}
    assert len(JacketChild.made) == children + 1  # asked whether it exports a state, and closed
    child = JacketChild.made[-1]
    assert (child.begun, child.calls, child.closed) == (0, [], 1)


@pytest.mark.parametrize(
    ("member", "field"), [("files", "exchanges"), ("body", "child_state")], ids=["record", "state"]
)
def test_a_checkpoint_without_the_unit(member: str, field: str) -> None:
    first, _ = whole()
    name = list(first.checkpoints)[4]
    document = json.loads(first.files[name])
    del document[member][field]
    with pytest.raises(CheckpointError) as caught:
        first.resumed(name, {**first.files, name: canonical_json(document)})
    assert caught.value.coded.params == {"field": field}


def test_a_unit_that_cannot_be_restored_ends_the_run(monkeypatch: pytest.MonkeyPatch) -> None:
    """At the checkpoint, with what was there before and the unit's own words."""

    class Broken(JacketChild):
        def restore(self, state: bytes) -> None:
            raise ValueError("another version")

    first, _ = whole()
    name, t = list(first.checkpoints.items())[4]
    monkeypatch.setattr(Jacket, "make", Broken)
    found = first.resumed(name).result
    assert found["end"]["code"] == "time_step_refused"
    assert found["end"]["params"] == {
        "reason": "cosimulated_unit_failed",
        "time": f"{t:g}",
        "unit": "jacket",
        "detail": "ValueError: another version",
    }
    assert found["t_reached"] == found["cosimulation"]["child_at"] == t
    assert found["cosimulation"]["exchanges"] == round(t / 10.0)
    assert {item["outcome"] for item in found["certificate"]["items"]} == {"pass"}
    child = JacketChild.made[-1]
    assert (child.calls, child.closed) == ([], 1)


def test_a_cancelled_job_goes_on(app: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    """It ends between two exchanges, after its last checkpoint."""
    from openflowsheet.application import v2_time_route  # noqa: PLC0415

    given = _asked(app, exchanges={"jacket": {"step": 10.0}})
    first = support.submitted(app, support.request(given, "whole", options=EVERY))
    follow = v2_time_route._Follow.__call__

    def stopping(self: Any, state: Any) -> None:
        if state.t > 65.0:
            app.cancel_job(self._host.job_id)
        follow(self, state)

    with monkeypatch.context() as patched:
        patched.setattr(v2_time_route._Follow, "__call__", stopping)
        cut = support.submitted(app, support.request(given, "cut", options=EVERY))
    assert cut.status == "cancelled" and JacketChild.made[-1].closed == 1
    reference, _ = _reference(app, cut, -1)
    asked = support.request(given, "rest", options=EVERY, resume_from=reference)
    job = support.submitted(app, asked)
    assert (job.error, job.status) == (None, "completed")
    _is_the_rest(support.files(app, first), support.files(app, job))


def test_what_is_written_grows_with_the_number_of_exchanges() -> None:
    """No part repeats another: together they are not larger than the record and their heads."""
    first, _ = whole()
    parts = sum(len(first.files[n]) for n in first.files if n.startswith("exchange-records/part"))
    assert parts < len(first.files["exchange-record.json"]) + 700 * len(first.checkpoints)
