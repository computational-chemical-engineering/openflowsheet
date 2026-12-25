"""F7-WO7b, item 7 (R-1315): a trial state a block refuses is an answer, not an error report. CasADi
prints the traceback of an exception that leaves a callback, so a refusal must not leave it; a
defect of a block must, and is still reported."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
import pytest

from openflowsheet.compile.casadi_backend import (
    TwinEvaluationError,
    compile_parametric_twin,
    compile_problem,
)
from openflowsheet.compile.spec import DomainError, EquationSpec, ProblemSpec
from openflowsheet.compiled import EvaluationContext

GOOD, REFUSED, DEFECT = np.array([2.0, 3.0]), np.array([-1.0, 3.0]), np.array([99.0, 3.0])


class Square:
    """`y = u**2` of one variable; refuses u < 0, and has a defect at u = 99."""

    output_ids = ("y",)

    def __init__(self, block_id: str, column: str) -> None:
        self.block_id = block_id
        self.input_ids = (column,)

    def jacobian_pattern(self) -> tuple[tuple[int, int], ...]:
        return ((0, 0),)

    def _check(self, u: float) -> None:
        if u < 0.0:
            raise DomainError(f"u = {u} is below 0")
        if u == 99.0:
            raise ArithmeticError("a defect of the block")

    def values(self, inputs: Sequence[float]) -> Sequence[float]:
        self._check(inputs[0])
        return [inputs[0] ** 2]

    def jacobian(self, inputs: Sequence[float]) -> Sequence[tuple[int, int, float]]:
        self._check(inputs[0])
        return [(0, 0, 2.0 * inputs[0])]


def _spec() -> ProblemSpec:
    """Two rows, each of its own block, in the order CasADi evaluates them."""
    rows = tuple(
        EquationSpec(f"r{at}", lambda x, o, p, a, at=at: o[f"b{at}.y"] - p["k"], "algebraic")
        for at in (0, 1)
    )
    return ProblemSpec(
        label="f7-quiet",
        variable_ids=("u0", "u1"),
        equations=rows,
        parameter_ids=("k",),
        parameters={"k": 1.0},
        blocks=(Square("b0", "u0"), Square("b1", "u1")),
        block_inputs={"b0": ("u0",), "b1": ("u1",)},
    )


def test_a_refused_trial_of_the_twin_prints_nothing(capfd: pytest.CaptureFixture[str]) -> None:
    """The dynamic path: `residual` and `jacobian_x` refuse with the block's own words, count the
    calls an abort would have made, and leave nothing behind for the next trial."""
    twin = compile_parametric_twin(_spec(), ("k",))
    values = {"k": 1.0}
    assert twin.residual(GOOD, values) == (3.0, 8.0)
    before = {block: dict(calls) for block, calls in twin.block_calls().items()}
    for evaluate in (twin.residual, twin.jacobian_x):
        with pytest.raises(TwinEvaluationError, match=r"^b0: u = -1.0 is below 0$"):
            evaluate(REFUSED, values)
    assert twin.block_calls()["b1"] == before["b1"]  # not called after b0's refusal
    assert twin.residual(GOOD, values) == (3.0, 8.0)
    assert capfd.readouterr() == ("", "")


def test_a_refused_trial_of_the_steady_problem_prints_nothing(
    capfd: pytest.CaptureFixture[str],
) -> None:
    problem = compile_problem(_spec())
    meta = problem.metadata
    context = EvaluationContext(meta.model_version, meta.constants_sha256)
    results: list[Any] = [
        problem.residual(REFUSED, context),
        problem.jacobian(REFUSED, context),
    ]
    for result in results:
        assert (result.status, result.message) == ("invalid_trial_state", "b0: u = -1.0 is below 0")
        assert result.counters["b1"] == {"value_calls": 0, "jacobian_calls": 0}
    for product in (problem.jvp, problem.vjp):
        with pytest.raises(RuntimeError):  # never NaN
            product(REFUSED, GOOD, context)
    assert problem.residual(GOOD, context).values == (3.0, 8.0)
    assert capfd.readouterr() == ("", "")


def test_a_defect_of_a_block_is_still_reported(capfd: pytest.CaptureFixture[str]) -> None:
    twin = compile_parametric_twin(_spec(), ("k",))
    with pytest.raises(TwinEvaluationError):
        twin.residual(DEFECT, {"k": 1.0})
    printed = capfd.readouterr()
    assert "ArithmeticError: a defect of the block" in printed.err + printed.out
