"""The state of a held solve and of a start under `bdf.variable` (`docs/design/TX-design.md` 2.5,
rule 1): Newton's updates go on until one is at most 0.1 weights."""

from __future__ import annotations

import dataclasses
import json
from typing import Any

import documents  # type: ignore[import-not-found]
import pytest
from cases import (  # type: ignore[import-not-found]
    Case,
    chosen,
    control_settings,
    corrector_settings,
    finished,
)
from documents import opened  # type: ignore[import-not-found]
from event_cases import drum, drum_with_loop  # type: ignore[import-not-found]
from loop_support import opened as start_of  # type: ignore[import-not-found]
from synthetic_method import registered as method  # type: ignore[import-not-found]

from openflowsheet.application import v2_time_run
from openflowsheet.application.v2_dynamic_run import run_problem
from openflowsheet.application.v2_time_start import opened as product_opened
from openflowsheet.canonical import canonical_json
from openflowsheet.compile.spec import DomainError
from openflowsheet.dynamic.control import ErrorControl
from openflowsheet.dynamic.corrector import CorrectorSettings
from openflowsheet.dynamic.held_state import refined
from openflowsheet.dynamic.index import BlockCondition, IndexGuard, IndexRefusedError
from openflowsheet.dynamic.options import flowsheet_norm, options_of
from openflowsheet.dynamic.resume import Checkpoints
from openflowsheet.dynamic.stepper import Along, StepSettings, resume, run
from openflowsheet.registry.tokens import Coded

RTOL = 1e-8
#: Pa: what a residual of 5e-11 of the volume leaves in P at the registered kappa, 1e-9 /Pa.
LEFT = 0.05

#: The tolerances within 1 % at which the held solve at 2417.9 s left such a P, and one of each size
#: at which it did not.
TOLERANCES = [1e-8 * (1.0 + j / 1000.0) for j in (-10, -8, 0, 7)]
TOLERANCES += [1e-9 * (1.0 + j / 1000.0) for j in (-5, -4, -3, -1, 0, 2, 3)]


@pytest.mark.parametrize("rtol", TOLERANCES)
def test_the_drum_runs_on_after_the_vapour_has_gone(rtol: float) -> None:
    """Ended `step_too_short` at 2417.8958 s, but for the two at j = 0."""
    made = chosen(drum_with_loop(), 4000.0, rtol)
    assert made.result.end is None and made.result.rows[-1].t == 4000.0
    assert made.control.rejected <= 5


# -- the function ----------------------------------------------------------------------------------


def _start(case: Case, more: float = 0.0) -> Any:
    """The start of `case` with P moved by `more`, and P's place."""
    at = case.problem.variable_ids.index("P")
    opening = start_of(case.problem, case.start)
    x = opening.x.copy()
    x[at] += more
    return dataclasses.replace(opening, x=x), at


def _refined(case: Case, x: Any) -> Any:
    return refined(case.problem, case.problem.pairs, x, case.settings(RTOL))


def _held(case: Case) -> list[int]:
    return [case.problem.variable_ids.index(pair.column) for pair in case.problem.pairs]


def test_a_state_within_the_limit_stays_as_it_was() -> None:
    """The very array: at the start, and with P off by so little that the norm is below 0.1."""
    case = drum_with_loop()
    x = _start(case)[0].x
    p = case.problem.variable_ids.index("P")
    assert _refined(case, x) is x
    weight = case.settings(RTOL).norm.weights(x)[p]
    near = _start(case, 0.2 * weight)[0].x
    assert _refined(case, near) is near
    far = _start(case, 0.4 * weight)[0].x
    assert _refined(case, far) is not far


def test_the_signed_corrector_has_no_weights() -> None:
    case = drum_with_loop()
    x = _start(case, LEFT)[0].x
    assert refined(case.problem, case.problem.pairs, x, CorrectorSettings()) is x


@pytest.mark.parametrize("more", [LEFT, 500.0])
def test_the_updates_go_on_and_the_held_columns_stay(more: float) -> None:
    case = drum_with_loop()
    opening, p = _start(case)
    x = _start(case, more)[0].x
    found = _refined(case, x)
    weight = case.settings(RTOL).norm.weights(x)[p]
    assert abs(found[p] - opening.x[p]) <= 0.1 * weight < abs(x[p] - opening.x[p])
    assert found[_held(case)].tobytes() == x[_held(case)].tobytes()


def test_an_update_that_cannot_be_made_is_not(monkeypatch: pytest.MonkeyPatch) -> None:
    """A bound between the state and its update, or an update to a state that does not evaluate."""
    case = drum_with_loop()
    x, p = _start(case, LEFT)[0].x, case.problem.variable_ids.index("P")
    residual = case.problem.residual

    def refusing(at: Any) -> Any:
        if at[p] < x[p]:
            raise DomainError("planted")
        return residual(at)

    with monkeypatch.context() as planted:
        planted.setattr(case.problem, "residual", refusing)
        assert _refined(case, x) is x
    bounds = {**case.problem.lower_bounds, "P": x[p] - 0.5 * LEFT}
    monkeypatch.setattr(case.problem, "lower_bounds", bounds)
    assert _refined(case, x) is x


# -- at t0 -----------------------------------------------------------------------------------------


@pytest.mark.parametrize("maker", [drum, drum_with_loop])
def test_a_start_that_is_a_little_off_runs(maker: Any) -> None:
    """Ended `step_too_short` at 0 s."""
    rows, ends = [], []
    for more in (0.0, LEFT):
        case = maker()
        given, norm = case.posed(4000.0), case.norm(rtol=RTOL)
        opening, p = _start(case, more)
        control = ErrorControl(control_settings(norm))
        loop = finished(given, opening, corrector_settings(norm), control)
        rows.append(loop.result.rows[0].x)
        ends.append((loop.result.end, loop.state.t))
    assert ends == [(None, 4000.0)] * 2
    assert abs(rows[1][p] - rows[0][p]) <= 0.1 * norm.weights(rows[0])[p]


def _off(monkeypatch: pytest.MonkeyPatch, more: float) -> None:
    """The flowsheets start with P off by `more`, and their opening has a notice, planted."""

    def off(found: Any, given: Any) -> Any:
        opening = product_opened(found, given)
        x = opening.x.copy()
        x[given.problem.variable_ids.index("drum~x[p]")] += more
        planted = BlockCondition(1e-9, 1.0)
        record = dataclasses.replace(opening.record, algebraic=planted)
        return dataclasses.replace(opening, x=x if more else opening.x, record=record)

    monkeypatch.setattr(v2_time_run, "opened", off)


@pytest.mark.parametrize("more", [0.0, LEFT])
def test_the_index_is_judged_at_the_state_after_it(
    monkeypatch: pytest.MonkeyPatch, more: float
) -> None:
    """A start that is moved does not carry the opening's notice, which is of the state before."""
    _off(monkeypatch, more)
    with method():
        made = documents.flowsheet(documents.bound("TX-4"), "TX-4", RTOL, max_steps=1)
    assert (made.result.opened_near_singular is None) == (more != 0.0)


def test_a_start_whose_block_is_singular_after_it_ends_typed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def refused(self: IndexGuard, x: Any) -> Any:
        raise IndexRefusedError(Coded("dae_index_unsupported", {"rows": "drum.volume_state"}))

    _off(monkeypatch, LEFT)
    monkeypatch.setattr(IndexGuard, "check_restart", refused)
    with method():
        made = documents.flowsheet(documents.bound("TX-4"), "TX-4", RTOL)
    assert made.result.end is not None and made.result.end.code == "dae_index_unsupported"
    assert made.result.steps == 0


# -- a checkpoint ----------------------------------------------------------------------------------


def test_a_resumed_run_goes_on_from_the_state_after_it() -> None:
    """Fixed steps of 20 s with the corrector that has weights, from a start with P off: a run
    resumed from any of its first checkpoints or its last has the rows of the whole one, bit for
    bit. The held solve of the duty's step at 2000 s is behind the earlier ones."""
    bodies: list[Any] = []

    def every() -> Checkpoints:
        return Checkpoints(lambda body: bodies.append(canonical_json(body)), 40)

    with method():
        found = documents.bound("TX-4")
        given, opening = opened(found)
        x, at = opening.x.copy(), given.problem.variable_ids.index("drum~x[p]")
        x[at] += LEFT
        norm = flowsheet_norm(options_of({"rtol": RTOL}), found.problem, found.revision.document)
        settings = StepSettings(20.0, corrector=corrector_settings(norm))
        whole = run(given, dataclasses.replace(opening, x=x), settings, Along(checkpoints=every()))
        written = [json.loads(text) for text in bodies]
        assert whole.end is None and whole.rows[0].x[at] != x[at] and len(written) > 3
        for body in (*written[:2], written[-1]):
            rest = resume(run_problem(found), body, settings, Along(checkpoints=every()))
            assert rest.end is None and rest.rows[0].t > 0.0
            assert _bits(rest.rows) == _bits(whole.rows[-len(rest.rows) :])


def _bits(rows: Any) -> list[Any]:
    return [(row.t, row.x.tobytes(), row.q.tobytes()) for row in rows]
