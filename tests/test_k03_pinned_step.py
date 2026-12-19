"""K03 §5.3 (e) (W3 rulings §22, W3S4.A1): a component pinned by a closed singleton row stays put.

A row `r` whose only nonzero Jacobian entry is `J_rk`, with `F_r(x) == 0.0` bitwise, fixes the exact
Newton step on `k` at zero; the factorization's rounding there is discarded before `α_max`. The
synthetic problem isolates the core from thermodynamics: three unknowns, the row `x0 − c` and two
coupled rows with the unique root `x1 = 1`, `x2 = 2` (`x1 + x2 + (x0 − c) − 3` and `x1³ + x1 − x2`;
substituting gives `x1³ + 2 x1 − 3`, strictly increasing). The evaluator refuses any `x0` that is
not bitwise `c`, as `_edge_solve` refuses a β off its edge (`material/model.py`). `solve_linear` is
patched to add `δ` to entry 0 of the step, the LU rounding measured on the VCM case (§22.1):

- `(0.0, −7.802565477547003e-19)`: beta_12's entry; any nonzero moves a zero, so every trial moves.
- `(1.0, −1.543940671868855e-16)`: beta_11's entry; above half an ulp below 1.0 at `α = 1, 1/2`.
- `(1.0, +1.0e-18)`: below half an ulp above 1.0, so it changes no trial point: the rule's firing
  and a trial's change are told apart.

(i) With (e): `CONVERGED`, every evaluated `x0` bitwise `c`, every trial's and accepted step's
`step_inf_scaled` equal to the run without `δ`, and the helper names index 0 at the first
iteration (`x0` is the problem's one exact column, §22.5's S4-a′). (ii) Without it (the helper
patched to `()`): at `c = 0.0`, `LINE_SEARCH_FAILED` with `step_halvings_max + 1`
`invalid_trial` events (WO6b's failure); at `(1.0, −1.54e-16)` the trials at `α = 1, 1/2` of
every iteration are refused and the attempt exhausts its iterations; at `(1.0, +1e-18)`
`CONVERGED`, no trial refused; with no exact column the helper is never called. (iii) The
helper's controls: a subnormal residual, a second nonzero, a stored zero, cancelling duplicates,
a `−0.0` step, a non-unit entry.
"""

from __future__ import annotations

import struct
from collections.abc import Callable
from typing import Any

import numpy as np
import pytest
import scipy.sparse as sp

from openflowsheet.numerics import newton
from openflowsheet.numerics.newton import Evaluation, NewtonResult, Problem, solve_newton
from openflowsheet.numerics.scaling import Scaling
from openflowsheet.numerics.solve_record import SolvePolicy, Trace

POLICY = SolvePolicy(policy_id="K03-pinned-step", residual_tolerances={}, scales={})
IDS = ("x0", "x1", "x2")
ROWS = ("pin", "sum", "cubic")
#: The measured LU entries (W3 rulings §22.1) and the control that changes no trial point.
CASES = (
    (0.0, -7.802565477547003e-19),
    (1.0, -1.543940671868855e-16),
    (1.0, +1.0e-18),
)


def _bits(value: float) -> bytes:
    return struct.pack("<d", value)


def _problem(c: float, seen: list[float], exact: frozenset[str]) -> Problem:
    def evaluate(x: np.ndarray) -> Evaluation:
        x0, x1, x2 = (float(value) for value in x)
        seen.append(x0)
        if x0 != c:
            return Evaluation(status="invalid_trial_state", message=f"x0 = {x0!r} is not {c!r}")
        return Evaluation(status="ok", values=(x0 - c, x1 + x2 + (x0 - c) - 3.0, x1**3 + x1 - x2))

    def jacobian(x: np.ndarray) -> sp.csc_matrix:
        x1 = float(x[1])
        return sp.csc_matrix(
            np.array([[1.0, 0.0, 0.0], [1.0, 1.0, 1.0], [0.0, 3.0 * x1**2 + 1.0, -1.0]])
        )

    return Problem(
        variable_ids=IDS,
        row_ids=ROWS,
        residual=evaluate,
        jacobian=jacobian,
        scaling=Scaling(column=dict.fromkeys(IDS, 1.0), row=dict.fromkeys(ROWS, 1.0)),
        row_tolerance=dict.fromkeys(ROWS, 1e-12),
        exact_columns=exact,
    )


def _solve(
    monkeypatch: pytest.MonkeyPatch,
    c: float,
    delta: float,
    *,
    helper: Callable[..., tuple[int, ...]] | None = None,
    exact: frozenset[str] = frozenset({"x0"}),
) -> tuple[NewtonResult, Trace, list[float], list[tuple[int, ...]]]:
    real_solve = newton.solve_linear
    real_helper = newton._pinned_components if helper is None else helper
    named: list[tuple[int, ...]] = []

    def rounded(matrix: Any, rhs: Any) -> Any:
        step, record = real_solve(matrix, rhs)
        step = np.array(step, dtype=np.float64)
        step[0] += delta
        return step, record

    def spy(*arguments: Any) -> tuple[int, ...]:
        found = real_helper(*arguments)
        named.append(found)
        return found

    monkeypatch.setattr(newton, "solve_linear", rounded)
    monkeypatch.setattr(newton, "_pinned_components", spy)
    seen: list[float] = []
    trace = Trace()
    result = solve_newton(_problem(c, seen, exact), [c, 2.0, 0.5], POLICY, trace=trace)
    return result, trace, seen, named


def _steps(trace: Trace) -> list[float]:
    return [
        event.step_inf_scaled
        for kind in ("trial", "step_accepted")
        for event in trace.of_kind(kind)
    ]


@pytest.mark.parametrize(("c", "delta"), CASES)
def test_i_a_pinned_component_stays_bitwise_at_every_evaluate(
    monkeypatch: pytest.MonkeyPatch, c: float, delta: float
) -> None:
    clean, clean_trace, _, _ = _solve(monkeypatch, c, 0.0)
    monkeypatch.undo()
    result, trace, seen, named = _solve(monkeypatch, c, delta)

    assert clean.outcome == "CONVERGED"
    assert result.outcome == "CONVERGED"
    assert len(seen) >= 2
    assert all(_bits(x0) == _bits(c) for x0 in seen)
    assert named[0] == (0,)
    assert _steps(trace) == _steps(clean_trace)
    assert result.x.tobytes() == clean.x.tobytes()


def test_ii_without_the_rule_a_rounding_entry_at_a_zero_edge_fails_every_trial(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, delta = CASES[0]
    result, trace, _, _ = _solve(monkeypatch, c, delta, helper=lambda *_: ())

    assert result.outcome == "LINE_SEARCH_FAILED"
    trials = trace.of_kind("trial")
    assert len(trials) == POLICY.step_halvings_max + 1
    assert {trial.rejection_reason for trial in trials} == {"invalid_trial"}


def test_ii_without_the_rule_beta_11s_entry_refuses_the_trials_it_moves(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`1 − α·1.54e-16` is `0.9999999999999999` at `α = 1` and `1/2` and rounds back to `1.0` from
    `α = 1/4` on (§22.1: "changes the trials at α = 1 and 0.5"), so every iteration refuses
    exactly its first two trials and accepts a quarter step: the attempt never converges.
    DECISION W3-S4-WO-1: §22.7's (ii) expects `LINE_SEARCH_FAILED` with `step_halvings_max + 1`
    refusals here, which this arithmetic excludes; the refusals asserted are the ones it allows."""
    c, delta = CASES[1]
    result, trace, seen, _ = _solve(monkeypatch, c, delta, helper=lambda *_: ())

    assert result.outcome == "BUDGET_EXHAUSTED"
    assert result.budget == "newton_iterations"
    iterations = POLICY.max_iterations_per_attempt
    trials = trace.of_kind("trial")
    assert [(trial.alpha, trial.rejection_reason) for trial in trials] == [
        (1.0, "invalid_trial"),
        (0.5, "invalid_trial"),
    ] * iterations
    assert [step.alpha for step in trace.of_kind("step_accepted")] == [0.25] * iterations
    assert any(_bits(x0) != _bits(c) for x0 in seen)


def test_ii_without_the_rule_a_sub_ulp_entry_changes_no_trial(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, delta = CASES[2]
    result, trace, seen, _ = _solve(monkeypatch, c, delta, helper=lambda *_: ())

    assert result.outcome == "CONVERGED"
    assert all(_bits(x0) == _bits(c) for x0 in seen)
    assert "invalid_trial" not in {trial.rejection_reason for trial in trace.of_kind("trial")}


def test_s4a_prime_an_unlisted_column_is_never_pinned_and_the_helper_never_called(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """W3 rulings §22.5 (S4-a′): (e) applies only to `Problem.exact_columns`; with none listed the
    core is the one without (e), so beta_12's entry fails every trial as in WO6b."""
    c, delta = CASES[0]
    result, trace, _, named = _solve(monkeypatch, c, delta, exact=frozenset())

    assert named == []
    assert result.outcome == "LINE_SEARCH_FAILED"
    trials = trace.of_kind("trial")
    assert len(trials) == POLICY.step_halvings_max + 1
    assert {trial.rejection_reason for trial in trials} == {"invalid_trial"}


# ------------------------------------------------------------------------ (iii) the helper itself

#: Row 0 reads only column 0, row 1 reads both: the closed singleton row is row 0.
JACOBIAN = [[2.5, 0.0], [1.0, 1.0]]
DIRECTION = np.array([1e-17, -0.5])


def _pinned(
    residual: tuple[float, ...],
    jacobian: sp.spmatrix | list[list[float]] = JACOBIAN,
    direction: np.ndarray = DIRECTION,
) -> tuple[int, ...]:
    matrix = jacobian if sp.issparse(jacobian) else sp.csc_matrix(np.array(jacobian))
    return newton._pinned_components(direction, residual, matrix)


def test_iii_a_non_unit_entry_on_a_closed_row_is_named() -> None:
    assert _pinned((0.0, 0.5)) == (0,)


def test_iii_a_subnormal_residual_is_not_closed() -> None:
    assert _pinned((5e-324, 0.5)) == ()


def test_iii_a_second_nonzero_in_the_row_is_not_a_singleton() -> None:
    assert _pinned((0.0, 0.5), [[2.5, 1e-300], [1.0, 1.0]]) == ()


def test_iii_a_stored_zero_is_not_an_entry() -> None:
    stored = sp.csc_matrix(
        (np.array([2.5, 1.0, 0.0, 1.0]), (np.array([0, 1, 0, 1]), np.array([0, 0, 1, 1]))),
        shape=(2, 2),
    )
    assert stored.nnz == 4  # the explicit zero is kept in the structure
    assert _pinned((0.0, 0.5), stored) == (0,)


def test_iii_cancelling_duplicates_are_summed_before_counting() -> None:
    duplicated = sp.csc_matrix(
        (np.array([2.5, 1.0, 0.75, -0.75, 1.0]), np.array([0, 1, 0, 0, 1]), np.array([0, 2, 5])),
        shape=(2, 2),
    )
    assert not duplicated.has_canonical_format  # row 0 holds `+a` and `−a` at column 1, unsummed
    assert _pinned((0.0, 0.5), duplicated) == (0,)


def test_iii_a_negative_zero_step_is_not_named() -> None:
    assert _pinned((0.0, 0.5), direction=np.array([-0.0, -0.5])) == ()
