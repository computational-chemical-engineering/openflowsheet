"""The certificate of a run in time (`verify/trajectory.py`; TX-design section 7): a sound run is
`VERIFIED`, and each of these faults fails the item that is there for it."""

from __future__ import annotations

import ast
import dataclasses
import functools
import itertools
import json
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any

import documents  # type: ignore[import-not-found]
import numpy as np
import pytest
import stored_runs  # type: ignore[import-not-found]
from flow_cases import with_events  # type: ignore[import-not-found]

import openflowsheet.verify as verify
from openflowsheet.application.v2_dynamic_run import run_problem
from openflowsheet.canonical import canonical_json
from openflowsheet.dynamic.decisions import DecisionLog, groups_in
from openflowsheet.dynamic.formula import BDF_VARIABLE, StepFormula
from openflowsheet.dynamic.spec import Horizon
from openflowsheet.dynamic.weights import WeightedNorm
from openflowsheet.material.model import MaterialModel
from openflowsheet.orchestrator.dynamic_policy import TX_DYNAMIC_V1
from openflowsheet.registry.tokens import Coded
from openflowsheet.schema_check import validate_document
from openflowsheet.verify import trajectory_checks
from openflowsheet.verify.trajectory import (
    NOT_RECHECKED,
    StoredRun,
    TrajectoryCertificate,
    certify_trajectory,
)
from openflowsheet.verify.trajectory_state import StoredStates
from openflowsheet.verify.trajectory_steps import polynomial, step_formula

HOLDUP = "drum@mixed#cv~N[A]"
VAPOUR = "drum~x[flow_vapor]"


@functools.cache
def tx4() -> Any:
    return stored_runs.flowsheet("TX-4", 1e-6)


@functools.cache
def trace() -> Any:
    return stored_runs.trace()


def items(found: TrajectoryCertificate) -> dict[str, Any]:
    return {item.id: item for item in found.items}


def failed(stored: StoredRun) -> dict[str, str | None]:
    """The items that fail, with the subject of each."""
    found = certify_trajectory(stored)
    assert found.status == "FAILED"
    return {item.id: item.subject for item in found.items if item.outcome == "fail"}


# sound runs --------------------------------------------------------------------------------------

SOUND = {
    "TX-4": tx4,
    "TX-9B": functools.cache(functools.partial(stored_runs.flowsheet, "TX-9B", 1e-6)),
    "the drum that floods": functools.cache(functools.partial(stored_runs.drum, 1e-6)),
    "F7's drum": functools.cache(functools.partial(stored_runs.drum, 1e-6, 0.2, 60.0)),
    "a trace": trace,
}


@pytest.mark.parametrize("name", SOUND)
def test_a_sound_run_is_verified(name: str) -> None:
    made = SOUND[name]()
    assert made.result.end is None
    found = certify_trajectory(made.stored)
    assert {i.id: (i.outcome, i.value, i.subject) for i in found.items if i.outcome != "pass"} == {}
    assert found.status == "VERIFIED" and found.clean
    assert any("global error in time is not bounded" in line for line in found.statements)
    steps = items(found)["balance_rows"]
    assert steps.checked == made.result.steps + len(made.result.starts)
    assert found.as_document()["certificate_class"] == "trajectory"


def test_a_sound_run_at_the_loosest_rtol_is_verified() -> None:
    """R-1453. The row `drum.energy_state` of the last step was 29.3 times its tolerance."""
    found = certify_trajectory(stored_runs.drum(1e-3).stored)
    assert found.clean, [item for item in found.items if item.outcome != "pass"]


@pytest.mark.parametrize("name", ["TX-4", "TX-9B", "the drum that floods", "a trace"])
def test_s_increases_between_restarts(name: str) -> None:
    rows = SOUND[name]().stored.rows
    assert all(new.s > old.s for old, new in itertools.pairwise(rows) if new.s)
    assert all(new.t >= old.t for old, new in itertools.pairwise(rows))


# a stop soon after a phase appears (FINDING TX-WO8d-2) -------------------------------------------


def _duty(*times: float) -> list[dict[str, Any]]:
    """The duty of TX-4 5 % lower and higher in turn from each of `times` on."""
    values = [1e5, *(1e5 * (1.05 if k % 2 else 0.95) for k in range(len(times)))]
    trajectory = {"kind": "piecewise_constant", "times": list(times), "values": values}
    return [{"target": {"specification": "q_drum"}, "trajectory": trajectory}]


#: The vapour appears at 357.85 to 357.86 s; the flash does not name it before about 0.3 s later.
STOPPED: dict[str, dict[str, Any]] = {
    "the horizon": {"t_end": 358.0, "inputs": []},
    "a breakpoint": {"t_end": 365.0, "inputs": _duty(357.9)},
    "a breakpoint on either side": {"t_end": 359.0, "inputs": _duty(357.8, 358.0, 358.2)},
}


@functools.cache
def _stopped(name: str, rtol: float = 1e-6) -> Any:
    return stored_runs.flowsheet("TX-4", rtol, **STOPPED[name])


@pytest.mark.parametrize(
    ("name", "rtol"),
    [
        *((name, 1e-6) for name in STOPPED),
        *(("a breakpoint on either side", r) for r in (1e-4, 1e-8)),
    ],
)
def test_a_stop_soon_after_a_phase_appears(name: str, rtol: float) -> None:
    """The vapour of the start step is 1e-12 of the contents, and no state of its segment has so
    much that the flash names it: the certificate opens it as the run did, from the restart. Claimed
    at the state itself it had the seed's 1e-9 of the contents, 1.9e3 tolerances off."""
    made = _stopped(name, rtol)
    row = made.stored.rows[_start_row(made)]
    assert 0.0 < row.x[made.names.index(VAPOUR)] < 1e-8
    found = certify_trajectory(made.stored)
    assert {i.id for i in found.items if i.outcome != "pass"} == set()
    assert found.status == "VERIFIED"


@pytest.mark.parametrize("wrong", [lambda flow: flow + 1.1e-9, lambda flow: 1.9406e-6])
def test_the_flow_of_a_phase_that_appears_is_wrong(wrong: Any) -> None:
    """By 1.1 tolerances of its row, and what a seed that is not solved would give."""
    made = _stopped("the horizon")
    assert failed(made.changed(_start_row(made), VAPOUR, wrong)) == {
        "algebraic_rows": "drum.flow_vapor"
    }


def test_the_run_s_own_opening_is_enough(monkeypatch: pytest.MonkeyPatch) -> None:
    """Followed through the nearest states the vapour of TX-4's start step is below what the kernel
    keeps, and it is dropped."""
    monkeypatch.setattr(trajectory_checks, "_SKIPS", (0,))
    assert certify_trajectory(tx4().stored).status == "VERIFIED"


# faults ------------------------------------------------------------------------------------------


def _middle(rows: Sequence[Any]) -> int:
    """A step of order above 1 with one of its history after it."""
    return next(k for k in range(len(rows) // 3, len(rows)) if rows[k].order > 1)


def test_an_altered_holdup() -> None:
    """The row in time, and the volume that the amounts fill at the same step (R-1454)."""
    made = tx4()
    altered = made.changed(_middle(made.stored.rows), HOLDUP, lambda held: held * (1.0 + 1e-6))
    assert failed(altered) == {"balance_rows": HOLDUP, "algebraic_rows": "drum.volume_state"}


def test_an_altered_holdup_at_the_end() -> None:
    altered = tx4().changed(-1, HOLDUP, lambda held: held * (1.0 + 1e-6))
    found = failed(altered)
    assert found["holdups"] == found["balance_rows"] == HOLDUP


def test_a_step_without_the_rows_before_it_fails_and_can_be_written() -> None:
    """FINDING TX-WO7-E: its defect is infinite, which no document can hold."""
    rows = list(tx4().stored.rows)
    at = next(k for k in range(2, len(rows)) if rows[k].order == 2)
    rows[at] = dataclasses.replace(rows[at], order=5)
    found = certify_trajectory(dataclasses.replace(tx4().stored, rows=rows))
    item = items(found)["balance_rows"]
    assert (item.outcome, item.value, item.subject, item.t) == ("fail", None, "s", rows[at].t)
    assert [i.reason for i in found.items if i.reason] == [item.reason] == ["not_finite"]
    assert [i.id for i in found.items if i.outcome == "fail"] == ["balance_rows"]
    document = found.as_document()
    assert document["status"] == "FAILED"
    assert json.loads(canonical_json(document))["items"] == document["items"]
    validate_document("transient-result.schema.json#/properties/certificate", document)


def test_an_integrator_whose_coefficients_are_too_large() -> None:
    """a and every w 1 % too large: x' = F / 1.01. The ledger obeys the same recurrence and closes,
    and every event state is a solved one."""

    def formula(h: float, ages: Sequence[float]) -> StepFormula:
        right = BDF_VARIABLE.formula(h, ages)
        return StepFormula(right.order, h, 1.01 * right.a, tuple(1.01 * w for w in right.w))

    wrong = dataclasses.replace(BDF_VARIABLE, formula=formula)
    found = failed(stored_runs.drum(1e-6, 0.2, 60.0, integrator=wrong).stored)
    assert set(found) == {"balance_rows"}


def test_a_moved_s() -> None:
    """Of a step of its length, by the formula, the estimate of the error and the row's own t."""
    made = tx4()
    rows = list(made.stored.rows)
    k = _middle(rows)
    s = rows[k].s + 0.01 * (rows[k].s - rows[k - 1].s)
    rows[k] = dataclasses.replace(rows[k], s=s)
    assert set(failed(dataclasses.replace(made.stored, rows=rows))) == {
        "balance_rows",
        "step_errors",
        "instants",
    }


def _start_row(made: Any) -> int:
    return next(k for k, row in enumerate(made.stored.rows) if not row.order and row.s)


@pytest.mark.parametrize(
    ("column", "item"), [("V~h", "algebraic_rows"), ("drum~x[p]", "phase_sets")]
)
def test_an_altered_algebraic_column_in_a_start_row(column: str, item: str) -> None:
    """At another pressure the vapour that has just appeared is not there."""
    made = tx4()
    altered = made.changed(_start_row(made), column, lambda value: value * (1.0 + 1e-3))
    found = failed(altered)
    assert (found.get(item) or "").startswith("drum")


@functools.cache
def _drum_with(level: float | None, value: float | str = -1.3e4, stop: float | None = None) -> Any:
    """The cubic drum up to 12 s; with `level` an event ends the step in which its pressure falls
    below it, after the appearance of the liquid, and gives the duty `value`, `low` for that of its
    own function. At `stop` the feed of ethylene gets the value that it has."""
    from cubic_drum import (  # type: ignore[import-not-found]  # noqa: PLC0415
        DRUM,
        P_OUT,
        documents,
        duty,
        filled,
        molar_volume,
        opened,
        outlet_pressures,
    )

    volume = (f"{DRUM}/volume/value", 100.0 * molar_volume())
    revision = outlet_pressures(documents([volume]), P_OUT)

    def given() -> Any:
        given = [duty([40.0], [-1.4e4, 1.0e4])]
        if stop is not None:
            (fed,) = [s for s in revision["specifications"] if s["id"] == "n_C2H4"]
            held = {"kind": "piecewise_constant", "times": [stop], "values": [fed["value"]] * 2}
            given.append({"target": {"specification": "n_C2H4"}, "trajectory": held})
        problem, opening = opened(filled(revision, given, 80.0))
        inputs = tuple(one for one in problem.spec.time_inputs if one.target != "q_drum~p")
        spec = dataclasses.replace(problem.spec, time_inputs=inputs, horizon=Horizon(0.0, 12.0))
        problem = dataclasses.replace(problem, spec=spec, policy=TX_DYNAMIC_V1)
        write = ("q_drum~p", value)
        declared = (
            []
            if level is None
            else [("low", lambda x: x["drum~x[p]"] - level, "pressure", "falling", write)]
        )
        return with_events(problem, declared), opening

    problem, opening = given()
    names = problem.problem.variable_ids
    atol = 1e-6 * np.array([problem.problem.scaling.column[name] for name in names])
    posed = stored_runs.Posed(problem, opening, WeightedNorm(1e-6, atol))
    return stored_runs.made(posed, lambda: given()[0])


def _first_step(made: Any) -> tuple[Any, Any, Any]:
    """The restart row of the first start step, that row, and the first accepted one."""
    at = _start_row(made)
    return tuple(made.stored.rows[at - 1 : at + 2])  # type: ignore[return-value]


@functools.cache
def _ended_early() -> Any:
    """The event lies between one and two lengths of the start step after the appearance."""
    _, start, first = _first_step(_drum_with(None))
    k = _drum_with(None).names.index("drum~x[p]")
    part = 0.5 * start.s / (first.s - start.s)
    return _drum_with(float(start.x[k] + part * (first.x[k] - start.x[k])))


def test_an_event_may_end_the_step_after_a_start_step() -> None:
    made = _ended_early()
    _, start, first = _first_step(made)
    assert start.s < first.s < 1.9 * start.s
    assert made.stored.groups[1].events[0][0] == "low_event"
    found = certify_trajectory(made.stored)
    assert found.status == "VERIFIED", items(found)["start_steps"]


@pytest.mark.parametrize("group", ["none", "breakpoint"])
def test_a_long_start_step_without_an_event_fails(group: str) -> None:
    """The same rows, whose first step no event ended: the run stops there, or an input breaks."""
    made = _ended_early()
    if group == "none":
        end = _start_row(made) + 2
        rows, groups = made.stored.rows[:end], made.stored.groups[:1]
    else:
        rows = made.stored.rows
        groups = [
            dataclasses.replace(g, solves=(), breakpoint=True) if k == 1 else g
            for k, g in enumerate(made.stored.groups)
        ]
    found = certify_trajectory(dataclasses.replace(made.stored, rows=rows, groups=groups))
    assert items(found)["start_steps"].outcome == "fail"
    too_short = Coded("time_step_refused", {"reason": "step_too_short", "time": "9"})
    ended = dataclasses.replace(made.stored, rows=rows, groups=groups, end=too_short)
    assert items(certify_trajectory(ended))["start_steps"].outcome == "fail"


def test_a_loss_in_a_column_judged_on_the_floor() -> None:
    """2e-10 of the usual size, in the stored end and in the ledger's."""
    made = trace()
    column = certify_trajectory(made.stored).floored[0]
    norm, k = made.stored.norm, made.names.index(column)
    loss = 2e-10 * float(norm.atol[k] / norm.rtol)
    ledger = {**made.stored.ledger, "balances": [dict(b) for b in made.stored.ledger["balances"]]}
    (entry,) = [b for b in ledger["balances"] if b["column"] == column]
    assert entry["floored"]
    entry["end"] -= loss
    altered = dataclasses.replace(made.changed(-1, column, lambda x: x - loss), ledger=ledger)
    assert failed(altered)["ledger_closure"] == column


def test_a_phase_set_that_is_not_the_stable_one() -> None:
    """The vapour that appears at 357.86 s is left out of the record."""
    made = tx4()
    groups = [
        dataclasses.replace(g, changes=()) if k == 0 else g
        for k, g in enumerate(made.stored.groups)
    ]
    assert made.stored.groups[0].changes
    found = failed(dataclasses.replace(made.stored, groups=groups))
    assert found["phase_sets"] == documents.POINT


def test_a_value_that_an_event_wrote_is_another() -> None:
    """The groups are read from a decision record: as written they are the run's, and with the duty
    that the event set 1 % off the state after it does not hold."""
    made = _ended_early()
    log = DecisionLog()
    for group in made.result.groups:
        log.group(group)
    entries = json.loads(canonical_json(log.entries))
    read = dataclasses.replace(made.stored, groups=groups_in(entries))
    assert certify_trajectory(read) == certify_trajectory(made.stored)
    (event,) = [entry for entry in entries if entry["r0"].get("id") == "low_event"]
    event["r0"]["to"]["q_drum~p"] *= 1.01
    found = failed(dataclasses.replace(made.stored, groups=groups_in(entries)))
    assert found["algebraic_rows"] == "q_drum#spec"


def test_an_event_that_is_not_in_the_record() -> None:
    made = tx4()
    assert (
        failed(dataclasses.replace(made.stored, groups=made.stored.groups[1:]))["phase_sets"]
        == "events"
    )


# what could not be checked -----------------------------------------------------------------------


def test_without_the_accepted_steps() -> None:
    found = certify_trajectory(stored_runs.drum(1e-6, 0.2, 60.0, interval=10.0).stored)
    assert [(c.code, dict(c.params)) for c in found.limitations] == [
        ("not_rechecked", {"subject": "balance_rows", "reason": "steps_not_stored"})
    ]
    assert found.status == "UNVERIFIED" and not found.clean
    assert NOT_RECHECKED in found.statements
    assert NOT_RECHECKED not in certify_trajectory(trace().stored).statements


# independence ------------------------------------------------------------------------------------


def test_a_run_made_second_on_a_binding() -> None:
    """R7-6: a run leaves its last inputs in the problem. The second run and the certificate's
    reading of it start as the first."""
    binding = stored_runs.drum_binding(0.2, 60.0)
    runs = [
        stored_runs.made(
            stored_runs.documented(binding, stored_runs.opened_drum, 1e-6),
            lambda: run_problem(binding),
        )
        for _ in range(2)
    ]
    first, second = (made.stored.rows for made in runs)
    assert [row.x.tobytes() for row in first] == [row.x.tobytes() for row in second]
    found = certify_trajectory(runs[1].stored)
    assert found.clean and found == certify_trajectory(stored_runs.drum(1e-6, 0.2, 60.0).stored)


def test_the_verifier_s_own_flashes_are_made_once(monkeypatch: pytest.MonkeyPatch) -> None:
    """By exact inputs; without the store some are made again, and the document has the same
    bytes."""
    stored, asked = tx4().stored, list[Any]()
    flash = MaterialModel._flash

    def counted(self: MaterialModel, point: str, inputs: Any) -> Any:
        asked.append((point, tuple(float(value).hex() for value in inputs)))
        return flash(self, point, inputs)

    monkeypatch.setattr(MaterialModel, "_flash", counted)
    found = []
    for repeats in (False, True):
        asked.clear()
        found.append(canonical_json(certify_trajectory(stored).as_document()))
        assert (len(asked) > len(set(asked))) == repeats
        monkeypatch.setattr(
            StoredStates, "_flashed", lambda self, *point: self.problem.model.open(*point)
        )
    assert found[0] == found[1]


def test_the_verifier_takes_nothing_from_the_integrator_s_formula() -> None:
    (directory,) = verify.__path__
    for path in Path(directory).glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom):
                assert node.module != "openflowsheet.dynamic.formula", path.name
                names = {alias.name for alias in node.names}
                assert not (node.module == "openflowsheet.dynamic" and "formula" in names)
            if isinstance(node, ast.Import):
                assert "openflowsheet.dynamic.formula" not in {alias.name for alias in node.names}


#: What the modules of the certificate may read of `dynamic` (TX-design 14.3): the scenario's
#: inputs at a time, the opening of rows in a recorded set and the scenario's programs. None reaches
#: the integrator.
READ_OF_DYNAMIC = {
    "openflowsheet.dynamic.inputs",
    "openflowsheet.dynamic.reopening",
    "openflowsheet.dynamic.functional",
}


def _at_run_time(tree: ast.AST) -> Iterator[str]:
    """The modules that `tree` imports when it runs: every import outside `if TYPE_CHECKING:`."""
    pending = [tree]
    while pending:
        node = pending.pop()
        if isinstance(node, ast.If) and ast.unparse(node.test) == "TYPE_CHECKING":
            pending.extend(node.orelse)
            continue
        if isinstance(node, ast.ImportFrom) and node.module == "openflowsheet.dynamic":
            yield from (f"{node.module}.{alias.name}" for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            yield node.module
        elif isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        pending.extend(ast.iter_child_nodes(node))


def test_of_dynamic_the_certificate_reads_the_documents_and_the_reopening_only() -> None:
    (directory,) = verify.__path__
    paths = sorted(Path(directory).glob("trajectory*.py"))
    assert paths
    for path in paths:
        read = set(_at_run_time(ast.parse(path.read_text(encoding="utf-8"))))
        dynamic = {name for name in read if name.startswith("openflowsheet.dynamic")}
        assert dynamic <= READ_OF_DYNAMIC, (path.name, dynamic - READ_OF_DYNAMIC)


@pytest.mark.parametrize("order", [1, 2, 3, 4, 5])
def test_its_formula_is_exact_for_a_polynomial_of_the_order(order: int) -> None:
    nodes = [3.0, 2.2, 1.9, 0.7, 0.4, -0.3][: max(order, 1) + 1]
    values = np.array([[node**order - node] for node in nodes])
    formula = step_formula(order, nodes, values, 3.6)
    x = 3.6**order - 3.6
    slope = order * 3.6 ** (order - 1) - 1.0
    assert formula.a * x + formula.psi[0] == pytest.approx(slope, rel=1e-12, abs=1e-11)
    value, rate = polynomial(nodes, values, 3.6)
    assert (value[0], rate[0]) == pytest.approx((x, slope), rel=1e-12, abs=1e-11)
