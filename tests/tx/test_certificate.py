"""The certificate of a run in time (`verify/trajectory.py`; TX-design section 7): a sound run is
`VERIFIED`, and each of these faults fails the item that is there for it."""

from __future__ import annotations

import ast
import dataclasses
import functools
import itertools
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import documents  # type: ignore[import-not-found]
import numpy as np
import pytest
import stored_runs  # type: ignore[import-not-found]

import openflowsheet.verify as verify
from openflowsheet.application.v2_dynamic_run import run_problem
from openflowsheet.dynamic.formula import BDF_VARIABLE, StepFormula
from openflowsheet.verify.trajectory import (
    NOT_RECHECKED,
    StoredRun,
    TrajectoryCertificate,
    certify_trajectory,
)
from openflowsheet.verify.trajectory_steps import polynomial, step_formula

HOLDUP = "drum@mixed#cv~N[A]"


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


@pytest.mark.parametrize("name", ["TX-4", "TX-9B", "the drum that floods", "a trace"])
def test_s_increases_between_restarts(name: str) -> None:
    rows = SOUND[name]().stored.rows
    assert all(new.s > old.s for old, new in itertools.pairwise(rows) if new.s)
    assert all(new.t >= old.t for old, new in itertools.pairwise(rows))


# faults ------------------------------------------------------------------------------------------


def _middle(rows: Sequence[Any]) -> int:
    """A step of order above 1 with one of its history after it."""
    return next(k for k in range(len(rows) // 3, len(rows)) if rows[k].order > 1)


def test_an_altered_holdup() -> None:
    made = tx4()
    altered = made.changed(_middle(made.stored.rows), HOLDUP, lambda held: held * (1.0 + 1e-6))
    assert failed(altered) == {"balance_rows": HOLDUP}


def test_an_altered_holdup_at_the_end() -> None:
    altered = tx4().changed(-1, HOLDUP, lambda held: held * (1.0 + 1e-6))
    found = failed(altered)
    assert found["holdups"] == found["balance_rows"] == HOLDUP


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
    made = tx4()
    rows = list(made.stored.rows)
    k = _middle(rows)
    s = rows[k].s + 0.01 * (rows[k].s - rows[k - 1].s)
    rows[k] = dataclasses.replace(rows[k], s=s)
    assert set(failed(dataclasses.replace(made.stored, rows=rows))) == {"balance_rows"}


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
