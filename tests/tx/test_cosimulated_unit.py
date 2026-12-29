"""A co-simulated unit in a revision, run by the route (ADR 0067 D9, D10; ADR 0083 D8; TX-A15): the
jacket of `jacket_unit` on the drum of TX-4, which stays full of liquid."""

from __future__ import annotations

import copy
import dataclasses
import functools
import json
import math
from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType
from typing import Any, Final

import documents  # type: ignore[import-not-found]
import numpy as np
import pytest
import transient_support as support  # type: ignore[import-not-found]
from event_cases import Drum, start  # type: ignore[import-not-found]
from jacket_unit import (  # type: ignore[import-not-found]
    NUMBERS,
    Jacket,
    JacketChild,
    offered,
    registry,
    revision,
    scenario,
)
from memory_host import Host  # type: ignore[import-not-found]
from scipy.integrate import solve_ivp
from synthetic_method import FLUID, store  # type: ignore[import-not-found]

from openflowsheet.application import v2_compiled_run, v2_time_route
from openflowsheet.application.v2_dynamic import bind_dynamic
from openflowsheet.application.v2_dynamic_run import run_problem
from openflowsheet.application.v2_time_run import prepared
from openflowsheet.dynamic.decisions import groups_in
from openflowsheet.dynamic.exchange import Exchange, Flow, joined
from openflowsheet.dynamic.ledger import ConnectionTerm
from openflowsheet.dynamic.options import options_of
from openflowsheet.dynamic.trajectory import TrajectoryReader
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.orchestrator.dynamic_policy import TX_DYNAMIC_V1
from openflowsheet.registry.tokens import Coded
from openflowsheet.schema_check import validate_document
from openflowsheet.verify.trajectory import certify_trajectory

__all__ = ["offered"]
pytestmark = pytest.mark.usefixtures("offered")

T_END: Final = 200.0
UNIT: Final = {"unit": "jacket"}


@dataclasses.dataclass(frozen=True)
class Ran:
    host: Host
    child: JacketChild
    #: What the certificate was made of.
    stored: Any

    @property
    def record(self) -> dict[str, Any]:
        found: dict[str, Any] = json.loads(self.host.files["exchange-record.json"])
        return found

    @property
    def interface(self) -> dict[str, Any]:
        (found,) = self.host.result["ledger"]["interfaces"]
        return dict(found)


def host(
    step: float = 10.0,
    names: tuple[str, ...] = ("jacket",),
    options: Mapping[str, Any] = MappingProxyType({"rtol": 1e-6}),
    **members: Any,
) -> Host:
    stack, records = store()
    revised = revision(records, names)
    asked = {**documents.scenario("TX-4", revised), **scenario(step), **members}
    given = {"revision": revised, "dynamic_scenario": asked}
    return Host(given, stack, dict(options))


def ran(asked: Host) -> Ran:
    kept = []

    def seen(stored: Any) -> Any:
        kept.append(stored)
        return certify_trajectory(stored)

    with pytest.MonkeyPatch.context() as patched:
        patched.setattr(v2_time_route, "certify_trajectory", seen)
        asked.ran()
    return Ran(asked, JacketChild.made[-1], kept[-1])


@functools.cache
def of(step: float, rtol: float = 1e-6) -> Ran:
    return ran(host(step, options={"rtol": rtol}))


# -- (a), (b): what the child did -----------------------------------------------------------------


def test_the_child_is_called_once_per_interval() -> None:
    child = of(10.0).child
    assert child.calls == [(10.0 * n, 10.0) for n in range(20)]
    assert (child.begun, child.closed) == (1, 1)


@pytest.mark.parametrize("step", [20.0, 10.0, 5.0])
def test_the_flowsheet_receives_what_the_child_gave_up(step: float) -> None:
    """`lost` is the child's own sum: power less what its content took."""
    found = of(step)
    assert found.interface["received"] == pytest.approx(found.child.lost, rel=1e-12, abs=0.0)
    assert found.child.lost > 1e7


def test_a_run_in_which_the_vapour_appears() -> None:
    """FINDING TX-WO8d-2: 9e-13 of the contents is vapour at the end of the start step, less than
    the kernel keeps on the way there from any later state."""
    certificate = host(330.0, t_end=990.0).ran().result["certificate"]
    assert {i["id"] for i in certificate["items"] if i["outcome"] != "pass"} == set()


# -- (c): the splitting error ---------------------------------------------------------------------


def _coupled(rtol: float) -> Any:
    """Drum and jacket as one system in (N_A, N_B, U, T_j), of the equations of TX-registration 3.4
    for a drum that is full of liquid. No part of the program is in it."""
    first, d = start("TX-4"), FLUID

    def drum(y: Any) -> Any:
        n = y[0] + y[1]
        over = (1.0 - d.V / (n * d.v_0)) / d.kappa
        lifted = d.v_0 * (over - 0.5 * d.kappa * over**2)
        t = d.T_r + ((y[2] + (over + d.P_r) * d.V) / n - lifted) / d.c_p
        found = Drum({"N_A": y[0], "N_B": y[1], "T": t, "P": over + d.P_r, "psi": 0.0})
        assert found.split(0.0) < 0.0  # no vapour
        return found

    def rate(t: float, y: Any) -> Any:
        found = drum(y)
        heat = NUMBERS["ua"] * (y[3] - d.T_r - found.h_liquid / d.c_p)
        rows = [sum(row) for row in found.flows(1.0, heat)]
        return [*rows, (NUMBERS["power"] - heat) / (NUMBERS["ua"] * NUMBERS["tau"])]

    begin = [first["N_A"], first["N_B"], first["U"], NUMBERS["start"]]
    given = {"method": "Radau", "rtol": rtol, "atol": rtol * np.array(begin)}
    return solve_ivp(rate, (0.0, T_END), begin, **given).y[:, -1]


def test_the_splitting_error_is_of_first_order() -> None:
    """Of the jacket's temperature and of the drum's internal energy at the end. At rtol 1e-6
    the integrator's own error of the energy, 1.7 kJ of 9.6 MJ, is seen beside that of the splitting
    (32 kJ at 20 s), so this is at 1e-8."""
    reference = _coupled(1e-10)
    assert _coupled(1e-9) == pytest.approx(reference, rel=1e-9)
    errors = []
    for step in (20.0, 10.0, 5.0):
        found = of(step, 1e-8)
        (energy,) = [v for v in found.stored.bind().problem.variable_ids if v.endswith("cv~U")]
        at = found.stored.bind().problem.variable_ids.index(energy)
        last = found.stored.rows[-1]
        assert last.t == T_END
        errors.append([found.child.temperature - reference[3], last.x[at] - reference[2]])
    for coarse, fine in zip(errors, errors[1:], strict=False):
        for one, other in zip(coarse, fine, strict=True):
            assert 1.8 <= one / other <= 2.2


# -- (d): the route adds nothing ------------------------------------------------------------------


def test_the_job_has_the_rows_of_a_run_on_the_problem() -> None:
    """The exchange is written out here by hand, without the binder's."""
    asked = host(10.0)
    given = asked.documents
    found = bind_dynamic(
        given["revision"], given["dynamic_scenario"], asked.records, policy=TX_DYNAMIC_V1
    )
    made = prepared(found, options_of({"rtol": 1e-6}), TX_DYNAMIC_V1, None)
    child = JacketChild(NUMBERS)
    flows = {"heat": Flow("jacket~z[heat]", ConnectionTerm(1, ("J~Q",), (1.0,)))}
    exchange = Exchange("jacket", 10.0, child, {"wall": "HT0~s"}, flows)
    alone = run_problem(dataclasses.replace(found, exchange=None))
    made = dataclasses.replace(made, given=joined(alone, exchange))
    result = made.run(lambda state: None)
    job = of(10.0)
    manifest = json.loads(job.host.files["trajectory/manifest.json"])
    rows = TrajectoryReader(manifest, found.problem.variable_ids, job.host.files.get).rows()
    kept = [row for row in rows if row.order or row.s == 0.0]
    assert len(kept) == len(result.rows) > 200
    for one, other in zip(kept, result.rows, strict=True):
        assert (one.t, one.s, one.order) == (other.t, other.s, other.order)
        assert one.x.tobytes() == other.x.tobytes()
    assert child.temperature == job.child.temperature


# -- (e): what the result says (TX-A15) -----------------------------------------------------------


def test_the_result_names_what_was_not_checked() -> None:
    found = of(10.0).host.result
    validate_document("transient-result.schema.json", found)
    assert found["cosimulation"] == {
        "unit": "jacket",
        "step": 10.0,
        "hold": "zero_order",
        "exchanges": 20,
        "child_at": T_END,
        "record": "exchange-record.json",
        "reproducibility_class": "R3",
    }
    certificate = found["certificate"]
    assert certificate["status"] == "UNVERIFIED"
    assert {item["outcome"] for item in certificate["items"]} == {"pass"}
    assert certificate["limitations"] == [
        {
            "code": "not_rechecked",
            "params": {"subject": "jacket", "reason": "cosimulated_interior"},
        },
        {
            "code": "splitting_error_uncontrolled",
            "params": {"unit": "jacket", "step": "10", "hold": "zero_order"},
        },
    ]
    said = " ".join(certificate["statements"])
    assert "co-simulated system, not of the coupled equations" in said
    assert "does not verify the interface" in said
    notices = [(notice["code"], notice["params"]) for notice in found["notices"]]
    assert notices == [("cache_bypassed", UNIT)]


def test_the_record_of_the_exchanges() -> None:
    found = of(10.0)
    validate_document("exchange-record.schema.json", found.record)
    made = found.record["exchanges"]
    assert [(one["t"], one["until"]) for one in made] == [
        (10.0 * n, 10.0 * (n + 1)) for n in range(20)
    ]
    kept = found.host.checkpoints
    assert [one["t"] for one in made if one["snapshot"]] == list(kept.values()) != []
    assert made[-1]["end"] == {"T_j": found.child.temperature}
    given = math.fsum(10.0 * one["mean"]["heat"] for one in made)
    assert given == pytest.approx(found.child.lost, rel=1e-13, abs=0.0)
    names = [n for n in found.host.files if n.startswith("decision-records/part")]
    entries = [e for n in names for e in json.loads(found.host.files[n])["entries"]]
    kinds = [e for e in entries if e["kind"] == "exchange"]
    assert [e["numeric"]["t"] for e in kinds] == [one["t"] for one in made]
    assert "values" not in kinds[0]["r0"]
    own = groups_in(entries)
    assert sum(group.exchanged for group in own) == 20


def _failed(certificate: Any) -> list[tuple[str, str | None]]:
    assert certificate.status == "FAILED"
    return [(item.id, item.subject) for item in certificate.items if item.outcome == "fail"]


def test_a_changed_record_fails() -> None:
    """One mean value 1e-6 too large. The certificate takes the value from the record, so the unit's
    row does not hold at the stored states, and the ledger has another sum."""
    stored = of(10.0).stored
    record = copy.deepcopy(stored.exchanges)
    record["exchanges"][7]["mean"]["heat"] *= 1.0 + 1e-6
    failed = _failed(certify_trajectory(dataclasses.replace(stored, exchanges=record)))
    assert ("algebraic_rows", "jacket.heat_given") in failed
    assert ("interface_closure", "heat") in failed


def test_a_record_without_an_exchange_fails() -> None:
    stored = of(10.0).stored
    record = copy.deepcopy(stored.exchanges)
    del record["exchanges"][7]
    assert "exchanges" in dict(
        _failed(certify_trajectory(dataclasses.replace(stored, exchanges=record)))
    )


def test_a_flux_from_the_start_of_the_interval_does_not_close(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """FINDING B: the flowsheet still receives what the child says it gives, and the certificate
    passes. Only the child's own sum shows the error."""

    class Sampled(JacketChild):
        def mean(self, before: float, lost: float, h: float, wall: float) -> float:
            return float(self.numbers["ua"] * (before - wall))

    monkeypatch.setattr(Jacket, "make", Sampled)
    found = ran(host(20.0))
    assert abs(found.interface["received"] / found.child.lost - 1.0) > 1e-3
    assert {item["outcome"] for item in found.host.result["certificate"]["items"]} == {"pass"}


# -- the ways out ---------------------------------------------------------------------------------


class Broken(JacketChild):
    def advance(self, t: float, h: float, received: Mapping[str, float]) -> Any:
        if t == 20.0:
            raise RuntimeError("no solution")
        return super().advance(t, h, received)


class Silent(JacketChild):
    def mean(self, before: float, lost: float, h: float, wall: float) -> float:
        return math.nan if len(self.calls) == 3 else super().mean(before, lost, h, wall)


@pytest.mark.parametrize(
    ("child", "reason"),
    [(Broken, "cosimulated_unit_failed"), (Silent, "exchange_values_invalid")],
)
def test_a_child_that_fails_ends_the_run(
    child: type[JacketChild], reason: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(Jacket, "make", child)
    found = ran(host(10.0))
    result = found.host.result
    end = result["end"]
    assert end["code"] == "time_step_refused"
    assert {**end["params"], "detail": ""} == {
        "reason": reason,
        "time": "20",
        "unit": "jacket",
        "detail": "",
    }
    assert result["t_reached"] == 20.0 and found.child.closed == 1
    assert len(found.record["exchanges"]) == 2
    items = {item["id"]: item["outcome"] for item in result["certificate"]["items"]}
    assert items["exchanges"] == items["interface_closure"] == "pass"


def test_a_child_that_cannot_be_made_ends_the_run(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(numbers: Any) -> Any:
        raise OSError("no such program")

    monkeypatch.setattr(Jacket, "make", refuse)
    asked = host(10.0)
    asked.ran()
    assert asked.result["end"]["params"]["reason"] == "cosimulated_unit_failed"


def test_a_run_that_ends_inside_an_interval() -> None:
    """FINDING C: the child is then ahead of the flowsheet. The ledger's `received` stops where the
    flowsheet did."""
    found = ran(host(10.0, options={"rtol": 1e-6, "max_steps": 120}))
    result = found.host.result
    last = result["t_reached"]
    assert result["end"]["params"]["reason"] == "step_limit" and last % 10.0 > 0.0
    assert result["cosimulation"]["child_at"] == 10.0 * math.ceil(last / 10.0)
    assert found.child.closed == 1
    assert found.interface["given"] - found.interface["received"] > 1e4
    items = {item["id"]: item["outcome"] for item in result["certificate"]["items"]}
    assert items["exchanges"] == items["interface_closure"] == "pass"
    assert "ended between two exchanges" in " ".join(result["certificate"]["statements"])


# -- (f): the refusals, and jobs ------------------------------------------------------------------


@pytest.fixture
def app(tmp_path: Path) -> Any:
    yield from support.project(tmp_path / "project")


def _asked(app: Any, names: tuple[str, ...] = ("jacket",), **members: Any) -> dict[str, Any]:
    records = {
        c: app._core.records.project.add(support._record(c))[0] for c in documents.COMPONENTS
    }
    given = {**scenario(20.0, 100.0), **members}
    found: dict[str, Any] = support.stored(
        app, revision(records, names), documents.scenario, "TX-4", given
    )
    return found


def _refused(app: Any, given: Mapping[str, Any], **members: Any) -> tuple[Any, Any, str]:
    """The code, its parameters and the pointer of the job's error."""
    job = support.submitted(app, support.request(given, "refused", **members))
    assert job.status == "failed"
    (detail,) = job.error.detail["refusals"]
    return detail["code"], detail["params"], detail["pointer"].removeprefix("/documents/")


EXCHANGES: Final = "dynamic_scenario/exchanges"
OTHER: Final = "not the co-simulated unit of the flowsheet"
WHOLE: Final = "the horizon of 100.0 s is not a whole number of steps 30.0 s"


def _broken(member: str, rule: str) -> dict[str, str]:
    return {"pointer": f"/exchanges/{member}", "rule": rule}


@pytest.mark.parametrize(
    ("exchanges", "expected"),
    [
        ({}, ("exchange_step_missing", {"instance": "jacket"}, "")),
        (
            {"drum": 20.0, "jacket": 20.0},
            (
                "schema_invalid",
                _broken("drum", "not the co-simulated unit of the flowsheet"),
                "/drum",
            ),
        ),
        (
            {"jacket": 30.0},
            ("schema_invalid", _broken("jacket/step", WHOLE), "/jacket/step"),
        ),
    ],
    ids=["no step", "another instance", "no whole number of steps"],
)
def test_the_refusals_of_a_scenario(app: Any, exchanges: Any, expected: Any) -> None:
    given = _asked(app, exchanges={name: {"step": step} for name, step in exchanges.items()})
    code, params, place = expected
    assert _refused(app, given) == (code, params, EXCHANGES + place)
    assert JacketChild.made == []


def test_a_scenario_without_the_member(app: Any) -> None:
    given = _asked(app)
    del given["dynamic_scenario"]["document"]["exchanges"]
    assert _refused(app, given)[0] == "exchange_step_missing"


def test_a_second_unit_is_refused(app: Any) -> None:
    params = {"construct": "cosimulation", "foundation": "one_unit_per_run"}
    found = _refused(app, _asked(app, ("jacket", "other")))
    assert found == ("construct_unavailable", params, "revision/instances/5/model")


def test_a_run_of_a_unit_without_a_state_is_not_resumed(
    app: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """It wrote no checkpoint, so the one given is of another run. The refusal of a unit that does
    export its state names what differs."""
    earlier = support.case(app, "TX-4", t_end=100.0, inputs=[])
    asked = support.request(earlier, "earlier", options={"checkpoint_every": 5})
    done = support.submitted(app, asked)
    events = app.list_job_events(done.job_id, limit=500).items
    kept = [e.output for e in events if e.output and e.output.kind == "run_checkpoint"]
    reference = kept[0].as_document()
    given = _asked(app)
    job = support.submitted(app, support.request(given, "exports", resume_from=reference))
    assert job.error.detail["code"] == "checkpoint_incompatible"
    assert job.error.detail["field"] == "revision"
    monkeypatch.setattr(JacketChild, "export_state", lambda self: None)
    found = _refused(app, given, resume_from=reference)
    assert found == ("cosimulation_state_not_exported", UNIT, "/body/resume_from")
    assert [(child.begun, child.calls, child.closed) for child in JacketChild.made] == [
        (0, [], 1),
        (0, [], 1),
    ]


def test_a_steady_run_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    asked = host()
    monkeypatch.setattr(v2_compiled_run, "default_registry", lambda: registry())
    with pytest.raises(v2_compiled_run.V2RunRefusedError) as caught:
        v2_compiled_run.run_v2_compiled(asked.documents["revision"], asked.records, F6_COMPILED_V1)
    params = {"mode": "steady", "instance": "jacket"}
    assert Coded("mode_unsupported", params) in caught.value.refusals


@pytest.mark.parametrize("raises", [False, True])
def test_a_job_that_stops_closes_the_child(
    raises: bool, app: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Cancelled, or an error in the program. The record then has the exchanges up to there."""
    follow = v2_time_route._Follow.__call__

    def stopping(self: Any, state: Any) -> None:
        if state.t > 50.0:
            if raises:
                raise RuntimeError("planted")
            app.cancel_job(self._host.job_id)
        follow(self, state)

    monkeypatch.setattr(v2_time_route._Follow, "__call__", stopping)
    job = support.submitted(app, support.request(_asked(app)))
    assert job.status == ("failed" if raises else "cancelled")
    (child,) = JacketChild.made
    assert child.closed == 1 and len(child.calls) == 3
    if not raises:
        record = json.loads(support.files(app, job)["exchange-record.json"])
        assert [one["t"] for one in record["exchanges"]] == [0.0, 20.0, 40.0]


def test_a_job_of_the_unit(app: Any) -> None:
    job = support.submitted(app, support.request(_asked(app), options={"rtol": 1e-6}))
    assert (job.error, job.status) == (None, "completed")
    assert support.result_of(app, job)["cosimulation"]["exchanges"] == 5
