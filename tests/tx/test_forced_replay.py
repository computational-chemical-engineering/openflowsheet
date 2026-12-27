"""The decision record of a run in time and its repetition (`dynamic/decisions.py`,
`dynamic/forced_replay.py`; ADR 0067 D8)."""

from __future__ import annotations

import functools
import json
from collections.abc import Callable
from typing import Any

import documents  # type: ignore[import-not-found]
import pytest

from openflowsheet.application.v2_time_run import TimedRun, prepared
from openflowsheet.canonical import canonical_json
from openflowsheet.dynamic.decisions import (
    DecisionLog,
    DecisionParts,
    events_in,
    groups_in,
    read_entries,
)
from openflowsheet.dynamic.forced_replay import Replayed, forced_replay
from openflowsheet.dynamic.formula import BDF_VARIABLE
from openflowsheet.dynamic.options import options_of
from openflowsheet.dynamic.regroup import GroupRecord
from openflowsheet.dynamic.stepper import RunResult, StepSettings, run
from openflowsheet.orchestrator.dynamic_policy import TX_DYNAMIC_V1

RTOL = 1e-6
ROUTE = ("dae-bdf", "1.0.0")


def _prepared(case_id: str) -> TimedRun:
    return prepared(documents.bound(case_id), options_of({"rtol": RTOL}), TX_DYNAMIC_V1)


@functools.cache
def _recorded(case_id: str) -> tuple[RunResult, tuple[Any, ...]]:
    """The run and its decision record, as documents have it."""
    made = _prepared(case_id)
    made.control.log = DecisionLog({s.id: s.initial for s in made.binding.spec.discrete_states})
    result = made.run()
    return result, tuple(json.loads(canonical_json(made.control.log.entries)))


def _bits(result: RunResult) -> list[Any]:
    return [(r.t, r.s, r.order, r.x.tobytes(), r.q.tobytes()) for r in result.rows]


def _replayed(case_id: str, change: Callable[[Any], None] = lambda entries: None) -> Replayed:
    entries = json.loads(json.dumps(_recorded(case_id)[1]))
    change(entries)
    made = _prepared(case_id)
    return forced_replay(
        made.given, made.opening, made.settings, made.control.settings, entries  # type: ignore[arg-type]
    )  # fmt: skip


@pytest.mark.parametrize("case_id", documents.CASES)
def test_a_record_changes_no_bit_and_its_replay_has_every_one(case_id: str) -> None:
    result, entries = _recorded(case_id)
    assert _bits(result) == _bits(documents.flowsheet_run(case_id, RTOL).result)
    assert sum(entry["kind"] == "step" for entry in entries) == result.steps
    assert result.starts and [entry["seq"] for entry in entries] == list(range(len(entries)))
    again = _replayed(case_id)
    assert again.divergence is None and again.result.end is None
    assert _bits(again.result) == _bits(result)
    assert again.result.ledger_document() == result.ledger_document()
    assert [repr(g) for g in again.result.groups] == [repr(g) for g in result.groups]


def test_the_record_has_the_instants_in_order() -> None:
    result, entries = _recorded("TX-4")
    kinds = [entry["kind"] for entry in entries if not entry["kind"].startswith("step")]
    one = ["segment", "reinit"]
    two = ["group", "event", "event", *one]
    assert kinds == [*one, *two, "group", *one, *two]
    found = events_in(entries)
    assert [event["seq"] for event in found] == [0, 0, 2, 2]
    assert [(e["t"], e["id"]) for e in found] == [
        (g.t, f"{coordinate}:{subject}")
        for g in result.groups
        for coordinate, subject, *_ in g.changes
    ]


def read_back(found: Any) -> list[Any]:
    """Of `GroupRecord`s, or of the groups of a record, what a certificate reads."""
    return [
        (
            g.t,
            (g.breakpoint, g.located, g.recorded),
            [(name, dict(writes)) for name, writes in g.events],
            [tuple(change) for change in g.changes],
        )
        for g in found
    ]


@functools.cache
def _recorded_drum() -> tuple[RunResult, tuple[Any, ...]]:
    """The cubic drum with an event on its pressure, and one that is only recorded."""
    import test_resumed  # type: ignore[import-not-found]  # noqa: PLC0415
    from flow_cases import cubic_given, numbers  # type: ignore[import-not-found]  # noqa: PLC0415

    level = test_resumed._level()
    declared = [
        ("low", lambda x: x["drum~x[p]"] - level, "pressure", "falling", ("q_drum~p", -1.3e4)),
        ("seen", lambda x: x["drum~x[p]"] - 1.0001 * level, "pressure", "falling", None),
    ]
    given, opening, blocks = cubic_given((), declared, 20.0)
    corrector, control = numbers(given, test_resumed.RTOL, blocks)
    control.log = DecisionLog()
    settings = StepSettings(1.0, corrector=corrector, integrator=BDF_VARIABLE)
    result = run(given, opening, settings, control=control)
    return result, tuple(json.loads(canonical_json(control.log.entries)))


@pytest.mark.parametrize("case_id", [*documents.CASES, "the cubic drum"])
def test_the_groups_come_back(case_id: str) -> None:
    """E-1: what a `GroupRecord` says of the sets and the parameters is in the record."""
    drum = case_id == "the cubic drum"
    result, entries = _recorded_drum() if drum else _recorded(case_id)
    assert result.groups and read_back(groups_in(entries)) == read_back(result.groups)
    kinds = [entry["kind"] for entry in entries]
    assert kinds.count("group") == len(result.groups)
    # each case has what an `event` entry alone does not tell apart
    if case_id == "TX-4":
        assert any(g.breakpoint and not (g.events or g.changes) for g in result.groups)
    if drum:
        assert any(g.recorded for g in result.groups)
        assert any(g.located and not g.recorded for g in result.groups)


def test_a_set_changed_at_the_same_history_comes_back() -> None:
    """`Regroup.reopened`: neither located nor at a breakpoint; and a change of a set is told from
    an event of the user's whose id reads like one."""
    change = ("phase_routing", "drum", "V:vapour", "V:liquid")
    groups = [
        GroupRecord(1.0, (), (change,)),
        GroupRecord(2.0, (("phase_routing:drum", (("drum", 3.0),)),), solves=(("e", 4),)),
        GroupRecord(2.0, (("seen", ()),), solves=(("seen", 1),), recorded=True),
        GroupRecord(3.0, (), breakpoint=True),
    ]
    log = DecisionLog()
    for group in groups:
        log.group(group)
    entries = json.loads(canonical_json(log.entries))
    assert read_back(groups_in(entries)) == read_back(groups)
    assert not (groups[0].located or groups[0].breakpoint)


def _altered(name: str, factor: float) -> Callable[[Any], None]:
    def change(entries: Any) -> None:
        steps = [entry for entry in entries if entry["kind"] == "step"]
        steps[len(steps) // 2]["numeric"][name] *= factor

    return change


def _no_event(entries: Any) -> None:
    next(e for e in entries if e["kind"] == "event")["r0"]["id"] = "phase_set:another"


@pytest.mark.parametrize(
    "change", [_altered("tried", 1.01), _altered("h", 1.0 + 1e-5), _no_event], ids=str
)
def test_an_altered_record_is_a_divergence_at_its_entry(change: Any) -> None:
    entries = json.loads(json.dumps(_recorded("TX-4")[1]))
    change(entries)
    seq = next(
        k for k, (a, b) in enumerate(zip(entries, _recorded("TX-4")[1], strict=True)) if a != b
    )
    found = _replayed("TX-4", change).divergence
    assert found is not None
    assert (found.code, found.params) == ("forced_replay_divergence", {"seq": str(seq)})


def test_a_record_that_ends_early_is_a_divergence() -> None:
    def cut(entries: Any) -> None:
        del entries[100:]

    again = _replayed("TX-4", cut)
    assert again.result.end is not None
    assert again.result.end.params["reason"] == "recorded_steps_end"
    # what the replay did is a prefix: nothing of the record disagrees, the end does
    assert again.divergence is None


def test_without_its_start_steps_the_replay_has_other_digits() -> None:
    """Control: the start step of an imposed run is needed."""

    def without(entries: Any) -> None:
        for entry in entries:
            entry["numeric"].pop("start", None)

    again = _replayed("TX-4", without)
    assert _bits(again.result) != _bits(_recorded("TX-4")[0])


def test_the_parts_come_back() -> None:
    entries = _recorded("TX-4")[1]
    log, files = DecisionLog(entries=[]), {}
    parts = DecisionParts(log, files.__setitem__, "job", ROUTE)
    log.entries += entries[:50]
    parts.close()
    log.entries += entries[50:]
    parts.close()
    parts.close()
    index = parts.index()
    assert [part["entries"] for part in index["parts"]] == [50, len(entries) - 50]
    assert read_entries(index, files.get) == list(entries)
    files["decision-records/part-0001.json"] += b" "
    with pytest.raises(ValueError, match="part-0001"):
        read_entries(index, files.get)
