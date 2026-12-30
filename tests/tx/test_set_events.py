"""An event of the scenario that sets a parameter sets it (ADR 0066 D5; FINDING TX-WO11-A).

A tank of V = 1 m3, at first full of liquid: the feed gives F, a pump takes L = 60 mol/s and no
vapour leaves.
Whatever happens in the tank, its total amount is N(t) = N(0) + (F - L) t, a line for each F, and an
event on N less a limit has its instant on that line. So the whole curve follows from the numbers
of the documents. The liquid's molar volume is v_0 (1 - kappa (P - P_r)), the same for both
components (TX-registration 3.4), and the vapour holds about 1 mol in 1000, so the level follows N
with the slope v_0/V to that part."""

from __future__ import annotations

import functools
import json
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any, Final

import documents  # type: ignore[import-not-found]
import numpy as np
import pytest
import stored_runs  # type: ignore[import-not-found]
import transient_support as support  # type: ignore[import-not-found]
from document_support import changed  # type: ignore[import-not-found]
from memory_host import Host, altered  # type: ignore[import-not-found]
from synthetic_method import store  # type: ignore[import-not-found]

from openflowsheet.application.v2_dynamic import bind_dynamic
from openflowsheet.application.v2_dynamic_run import run_problem
from openflowsheet.application.v2_time_run import prepared
from openflowsheet.canonical import canonical_json
from openflowsheet.dynamic.decisions import DecisionLog
from openflowsheet.dynamic.forced_replay import forced_replay
from openflowsheet.dynamic.options import options_of
from openflowsheet.dynamic.trajectory import TrajectoryReader
from openflowsheet.orchestrator.dynamic_policy import TX_DYNAMIC_V1
from openflowsheet.verify.trajectory import certify_trajectory

OUT, FEED_A, FEED_B, T_END = 60.0, 5.0, 5.0, 60.0
AMOUNTS: Final = ("drum@mixed#cv~N[A]", "drum@mixed#cv~N[B]")
V_0, KAPPA, P_R, P_FILL, VOLUME = 1e-4, 1e-9, 1e5, 1.5e5, 1.0
OPTIONS: Final = {"rtol": 1e-6, "checkpoint_every": 5}
FEED: Final = {"set": {"specification": "n_A"}}


def tank(records: Mapping[str, str]) -> dict[str, Any]:
    drum = "/instances/1/parameters"
    found: dict[str, Any] = changed(
        documents.revision("TX-4", records),
        [
            ("/revision_id", "tank"),
            (f"{drum}/vapor_opening/value", 0.0),
            (f"{drum}/liquid_outlet", "pump"),
            (f"{drum}/liquid_capacity/value", OUT),
        ],
    )
    assert found["instances"][1]["id"] == "drum"
    return found


def _expression(kind: str, body: Any) -> dict[str, Any]:
    form = "openflowsheet-expression-v1"
    return {"expression_format": form, "quantity_kind": kind, "body": body}


def _output(name: str, role: str, kind: str, body: Any) -> dict[str, Any]:
    return {
        "id": name,
        "role": role,
        "quantity_kind": kind,
        "expression": _expression(kind, body),
    }


def programs(limits: Sequence[float]) -> dict[str, Any]:
    """The outputs `below<k>`, N less limit k, and `tenfold`, ten times the feed of A."""
    total = {"op": "add", "args": [{"v": "A"}, {"v": "B"}]}
    outputs = [
        _output(f"below{k}", "event", "amount", {"op": "sub", "args": [total, {"p": f"n{k}"}]})
        for k in range(len(limits))
    ]
    tenfold = {"op": "mul", "args": [{"c": 10.0}, {"v": "F"}]}
    outputs.append(_output("tenfold", "report", "molar_flow", tenfold))
    given = {f"n{k}": {"kind": "amount", "value": limit} for k, limit in enumerate(limits)}
    names = {"A": AMOUNTS[0], "B": AMOUNTS[1], "F": "I@mixed~n[A]"}
    return {
        "tank": {
            "program_format": "openflowsheet-functional-v1",
            "names": {"variables": names, "parameters": given},
            "outputs": outputs,
            "parameters_from": [],
        }
    }


def members(*events: tuple[float, str, Any]) -> dict[str, Any]:
    """The scenario of `events`: each a limit of N, the direction and the feed of A from then on."""
    return {
        "t_end": T_END,
        "inputs": [],
        "programs": programs([limit for limit, _, _ in events]),
        "events": [
            {
                "id": f"e{k}",
                "function": {"program": "tank", "output": f"below{k}"},
                "direction": direction,
                "priority": 1,
                "actions": [{**FEED, "value": value}],
            }
            for k, (_, direction, value) in enumerate(events)
        ],
    }


TENFOLD: Final = {"program": "tank", "output": "tenfold"}
CASES: Final[dict[str, tuple[tuple[float, str, Any], ...]]] = {
    "none": (),
    "to 65": ((9000.0, "falling", 65.0),),
    "to 75": ((9000.0, "falling", 75.0),),
    "tenfold": ((9000.0, "falling", TENFOLD),),
    "twice": ((9000.0, "falling", 95.0), (9400.0, "rising", 45.0)),
}
#: The feed of A after each event.
FEEDS: Final = {
    "none": (),
    "to 65": (65.0,),
    "to 75": (75.0,),
    "tenfold": (50.0,),
    "twice": (95.0, 45.0),
}


def line(name: str) -> tuple[list[float], list[float]]:
    """The corners of N(t), by hand: the instants and the amounts there. At t = 0 the liquid of the
    fill, at 1.5 bar, has all the volume."""
    times, amounts, feed = [0.0], [VOLUME / (V_0 * (1.0 - KAPPA * (P_FILL - P_R)))], FEED_A
    for (limit, _, _), after in zip(CASES[name], FEEDS[name], strict=True):
        times.append(times[-1] + (limit - amounts[-1]) / (feed + FEED_B - OUT))
        amounts.append(limit)
        feed = after
    rate = feed + FEED_B - OUT
    return [*times, T_END], [*amounts, amounts[-1] + rate * (T_END - times[-1])]


@pytest.fixture(scope="module", autouse=True)
def offered() -> Iterator[None]:
    with pytest.MonkeyPatch.context() as patched:
        support.offer(patched)
        yield


def papers(name: str) -> tuple[dict[str, Any], Any]:
    stack, records = store()
    revision = tank(records)
    scenario = {**documents.scenario("TX-4", revision), **members(*CASES[name])}
    return {"revision": revision, "dynamic_scenario": scenario}, stack


@functools.cache
def ran(name: str) -> Host:
    given, stack = papers(name)
    return Host(given, stack, OPTIONS).ran()


def curve(host: Host) -> tuple[Any, Any, Any]:
    """The time, the total amount and the level of every row of the whole run."""
    found = bind_dynamic(
        host.documents["revision"],
        host.documents["dynamic_scenario"],
        host.records,
        policy=TX_DYNAMIC_V1,
    )
    ids = found.problem.variable_ids
    files = {**host.before, **host.files}
    manifest = json.loads(files["trajectory/manifest.json"])
    rows = TrajectoryReader(manifest, ids, files.get).rows()
    a, b, level = (ids.index(name) for name in (*AMOUNTS, "drum~x[level]"))
    x = np.array([row.x for row in rows])
    return np.array([row.t for row in rows]), x[:, a] + x[:, b], x[:, level]


def happened(host: Host) -> list[dict[str, Any]]:
    """The events of the scenario; the others are the phases that come and go."""
    return [event for event in host.result["events"] if event["id"] in ("e0", "e1")]


def _is_on_its_line(name: str, host: Host) -> None:
    result = host.result
    assert (result["end"], result["certificate"]["status"]) == (None, "VERIFIED")
    t, amount, _ = curve(host)
    times, amounts = line(name)
    assert [e["t"] for e in happened(host)] == pytest.approx(times[1:-1], abs=1e-6)
    assert amount == pytest.approx(np.interp(t, times, amounts), rel=1e-9)
    feeds = [FEED_A, *FEEDS[name]]
    writes = [(e["from"], e["to"]) for e in happened(host)]
    assert writes == [
        ({"n_A~p": old}, {"n_A~p": new}) for old, new in zip(feeds, feeds[1:], strict=False)
    ]


@pytest.mark.parametrize("name", CASES)
def test_the_amount_is_on_the_line_of_the_documents(name: str) -> None:
    """One event, another value, a value that a program computes, two events one after the other;
    and the control without one."""
    _is_on_its_line(name, ran(name))


def _submitted(root: Path, **own: Any) -> tuple[Any, dict[str, bytes]]:
    """The job of the tank with those members of the scenario, and its files."""
    for app in support.project(root / "project"):
        store_of = app._core.records.project
        records = {c: store_of.add(support._record(c))[0] for c in documents.COMPONENTS}
        given = support.stored(app, tank(records), documents.scenario, "TX-4", own)
        job = support.submitted(app, support.request(given, options=OPTIONS))
        return job, support.files(app, job)
    raise AssertionError


def test_the_same_through_a_job_and_the_level_with_it(tmp_path: Path) -> None:
    job, files = _submitted(tmp_path, **members(*CASES["to 75"]))
    assert (job.error, job.status) == (None, "completed")
    host = Host(*papers("to 75"), OPTIONS, files=files)
    _is_on_its_line("to 75", host)
    t, _, level = curve(host)
    (event,), end = happened(host), t[-1]
    after = t > event["t"] + 1.0
    slope = np.polyfit(t[after], level[after], 1)[0]
    assert end == T_END and after.sum() > 2
    assert slope == pytest.approx((75.0 + FEED_B - OUT) * V_0 / VOLUME, rel=5e-3)


def test_two_values_give_two_curves() -> None:
    hosts = [ran(name) for name in ("to 65", "to 75", "none")]
    assert {host.result["certificate"]["status"] for host in hosts} == {"VERIFIED"}
    (_, low, _), (_, high, _), (_, none, _) = map(curve, hosts)
    after = T_END - line("to 65")[0][1]
    found = [low[-1] - 9000.0, high[-1] - 9000.0, none[-1] - 9000.0]
    assert found == pytest.approx([10.0 * after, 20.0 * after, -50.0 * after], rel=1e-6)


def test_a_resumed_run_has_the_values_of_the_whole_one() -> None:
    """From before the first event, from between the two, from after both, and twice in a row."""
    whole = ran("twice")
    first, second = (e["t"] for e in happened(whole))
    times = whole.checkpoints
    places = [
        next(n for n, t in times.items() if low < t < high)
        for low, high in ((0.0, first), (first, second), (second, T_END))
    ]
    feeds = (FEED_A, 95.0, 45.0)
    for place, feed in zip(places, feeds, strict=True):
        body = json.loads(whole.files[place])["body"]
        assert body["assigned"] == {"states": {}, "parameters": {"n_A~p": feed}}
        _is_the_whole(whole, whole.resumed(place))
    early = whole.resumed(places[0])
    _is_the_whole(whole, early.resumed(places[1]))


def _is_the_whole(whole: Host, rest: Host) -> None:
    _is_on_its_line("twice", rest)
    for member in ("events", "ledger", "statistics"):
        assert rest.result[member] == whole.result[member]
    for one, other in zip(curve(rest), curve(whole), strict=True):
        assert one.tobytes() == other.tobytes()


def test_a_write_of_another_value_or_another_target_fails_the_certificate() -> None:
    """The certificate takes each write from the record, at its group."""
    whole = ran("twice")
    place = list(whole.checkpoints)[-1]

    def of(change: Any) -> dict[str, Any]:
        def entries(found: list[Any]) -> None:
            change(next(e for e in found if e["r0"].get("id") == "e0")["r0"])

        rest = whole.resumed(place, altered(whole.files, place, entries=entries))
        certificate = rest.result["certificate"]
        assert certificate["status"] == "FAILED"
        return {i["id"]: i["subject"] for i in certificate["items"] if i["outcome"] == "fail"}

    assert "n_A" in of(lambda r0: r0["to"].update({"n_A~p": 94.0}))["algebraic_rows"]
    found = of(lambda r0: r0.update({"to": {"n_B~p": 95.0}, "from": {"n_B~p": 5.0}}))
    assert found["phase_sets"] == "n_B~p"


def test_a_binding_is_run_and_certified_again() -> None:
    """The second run on one binding starts at the first values, and so does a certificate that is
    given the problem as the run left it."""
    given, stack = papers("twice")
    found = bind_dynamic(*given.values(), stack, policy=TX_DYNAMIC_V1)
    runs = []
    for _ in range(2):
        posed = stored_runs.documented(found, documents.opened, OPTIONS["rtol"])
        made = stored_runs.made(posed, lambda posed=posed: posed.given)
        assert found.problem.values["n_A~p"] == 45.0
        assert certify_trajectory(made.stored).status == "VERIFIED"
        rows = np.array([[row.t, *row.x] for row in made.stored.rows])
        columns = [1 + made.names.index(name) for name in AMOUNTS]
        amount = rows[:, columns].sum(axis=1)
        assert amount == pytest.approx(np.interp(rows[:, 0], *line("twice")), rel=1e-9)
        runs.append((rows.tobytes(), canonical_json(made.stored.ledger)))
    assert runs[0] == runs[1]
    assert run_problem(found).problem.values["n_A~p"] == FEED_A


def test_the_forced_replay_has_the_value_before_the_first_set() -> None:
    given, stack = papers("to 65")

    def posed() -> Any:
        found = bind_dynamic(*given.values(), stack, policy=TX_DYNAMIC_V1)
        return prepared(found, options_of({"rtol": 1e-6}), TX_DYNAMIC_V1)

    made, again = posed(), posed()
    made.control.log = DecisionLog({"n_A~p": FEED_A})
    result = made.run()
    entries = made.control.log.entries
    replayed = forced_replay(
        again.given, again.opening, again.settings, again.control.settings, entries
    )
    assert replayed.divergence is None
    assert [r.x.tobytes() for r in replayed.result.rows] == [r.x.tobytes() for r in result.rows]


def test_a_time_input_and_an_event_on_one_parameter_are_refused(tmp_path: Path) -> None:
    held = {"kind": "piecewise_constant", "times": [30.0], "values": [5.0, 6.0]}
    both = {"inputs": [{"target": FEED["set"], "trajectory": held}]}
    error = _submitted(tmp_path, **{**members(*CASES["to 75"]), **both})[0].error
    assert error.detail["code"] == "parameter_binding_conflict"
    assert error.detail["target"] == "specification:n_A"
    assert error.detail["pointer"] == "/documents/dynamic_scenario/events/0/actions/0/set"
