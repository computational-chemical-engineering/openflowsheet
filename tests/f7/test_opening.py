"""F7-WO5 group 4: the opening of a run at t0 (ADR 0066 D7, A-6; F7-absent section 2)."""

from __future__ import annotations

import sys
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import numpy as np
import pytest

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1] / "f6")]

from drum_runs import drum, drum_run, feed  # type: ignore[import-not-found]  # noqa: E402
from loop_support import SpecProblem  # type: ignore[import-not-found]  # noqa: E402
from tank_support import POLICY, VOLUME, TankCase  # type: ignore[import-not-found]  # noqa: E402
from test_entering import _at, _evaluated, _model  # type: ignore[import-not-found]  # noqa: E402
from test_index import ValveTank  # type: ignore[import-not-found]  # noqa: E402
from test_probe_tank import _rest, _tank  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.dynamic import index  # noqa: E402
from openflowsheet.dynamic.opening import (  # noqa: E402
    OpeningFailedError,
    OpeningRecord,
    OpeningRefusedError,
    no_derivatives,
    open_run,
)
from openflowsheet.dynamic.stepper import StepSettings  # noqa: E402

CASE = ("C5", 1)


def _case(unit: Any, *pins: str) -> tuple[TankCase, np.ndarray, Mapping[str, float]]:
    rest = _rest(*CASE)
    state, at = rest.state, rest.dynamic
    feed = ([state[v] for v in at.into.amounts], state[at.into.h], state[at.into.pressure])
    values = {"duty": state[at.duty], "flow": state[at.flow], "pressure": state[at.p]}
    case = TankCase(unit, feed, {name: values[name] for name in pins})
    return case, case.vector(state), state


def _valve() -> ValveTank:
    rest = _rest(*CASE)
    return ValveTank(VOLUME, rest.state[rest.dynamic.flow] / rest.state[rest.dynamic.p])


def _pairs(case: TankCase) -> Any:
    return case.compiled.spec.differential_map or ()


def _refused(unit: Any, *pins: str) -> tuple[TankCase, OpeningRefusedError]:
    case, start, _ = _case(unit, *pins)
    with pytest.raises(OpeningRefusedError) as refused:
        open_run(case.problem, _pairs(case), POLICY, start)
    assert refused.value.record.refusal == refused.value.coded
    return case, refused.value


def test_a_tank_with_a_valve_opens_steady() -> None:
    case, start, state = _case(_valve(), "duty")
    found = open_run(case.problem, _pairs(case), POLICY, start)
    record = found.record
    assert (record.kind, record.outcome, record.refusal) == ("steady_at_t0", "CONVERGED", None)
    assert record.steady is not None
    assert record.algebraic is not None
    assert not record.steady.near_singular
    assert not record.algebraic.near_singular
    assert record.no_derivative == ()
    held = [pair.column for pair in _pairs(case)]
    assert [case.state(found.x)[v] for v in held] == pytest.approx(
        [state[v] for v in held], rel=1e-9
    )


def test_a_tank_with_a_constant_outlet_flow_is_undetermined() -> None:
    case, error = _refused(_tank(), "duty", "flow")
    state = _rest(*CASE).state
    assert error.coded.code == "initial_state_undetermined"
    named = error.coded.params["columns"].split(", ")
    present = {v for v in case.amounts if state[v] > 0.0}
    assert present <= set(named) <= {pair.column for pair in _pairs(case)}


def test_a_tank_with_its_pressure_given_has_a_higher_index() -> None:
    """It has one steady state, so only the structural check sees it."""
    _, error = _refused(_tank(), "duty", "pressure")
    assert error.coded.code == "dae_index_unsupported"
    assert "V1." in error.coded.params["rows"]


def _absent(case: TankCase, state: Mapping[str, float]) -> dict[str, float]:
    held = {pair.column: state[pair.column] for pair in _pairs(case)}
    return {**held, case.amounts[0]: 0.0}


def test_a_specified_start_keeps_what_is_held() -> None:
    case, start, state = _case(_tank(), "duty", "flow")
    held = {pair.column: state[pair.column] for pair in _pairs(case)}
    found = open_run(case.problem, _pairs(case), POLICY, start, held)
    assert found.record.kind == "specified"
    assert found.record.steady is None
    after = case.state(found.x)
    assert {v: after[v].hex() for v in held} == {v: a.hex() for v, a in held.items()}


@pytest.mark.parametrize("entering", [True, False])
def test_an_absent_component_without_a_derivative_is_listed(entering: bool) -> None:
    """The point's evaluation says which column is none; the record names point and component. With
    `entering` on (h, P) has every derivative (F7-absent section 1); the list is then empty."""
    case, start, state = _case(_tank(), "duty", "flow")
    if not entering:
        evaluate = case.model.evaluate

        def without(point: str, inputs: Any) -> Any:
            found = evaluate(point, inputs)
            zeros = tuple(i for i, n in enumerate(inputs[:-2]) if n == 0.0)
            object.__setattr__(found, "no_derivative", zeros)
            return found

        case.model.evaluate = without
    found = open_run(case.problem, _pairs(case), POLICY, start, _absent(case, state))
    after = case.state(found.x)
    components = case.model.point_composition("V1#cv").provider.describe().components
    absent = [c for c, v in zip(components, case.amounts, strict=True) if after[v] == 0.0]
    assert components[0] in absent
    expected = () if entering else tuple(("V1#cv", c) for c in absent)
    assert found.record.no_derivative == expected


def test_a_point_at_a_given_entropy_lists_its_absent_components() -> None:
    """The real case of the list (F7-absent section 1): the entropy row has no derivative there."""
    held = _at("A2", "PS")
    model = _model()
    _evaluated(model, "PS", held)
    point = SimpleNamespace(
        amounts=tuple(f"n{c}" for c in range(len(held) - 2)), spec_inputs=("s", "p"), inlets=1
    )
    problem = SimpleNamespace(
        compiled=SimpleNamespace(points={"p": point}),
        model=model,
        point_inputs=lambda point_id, x: tuple(x),
    )
    components = model.point_composition("p").provider.describe().components
    absent = [("p", c) for c, n in zip(components, held[:-2], strict=True) if n == 0.0]
    assert ("p", "HCl") in absent
    assert no_derivatives(problem, np.array(held)) == tuple(absent)
    empty = np.array([0.0] * len(components) + list(held[-2:]))
    assert no_derivatives(problem, empty) == ()


def test_a_point_with_two_inlets_and_an_extent_names_each_column() -> None:
    """X13's points (ADR 0082 D1, D3): one column per component and inlet, then the extents. An
    extent is not material: with it alone the point has no state."""
    evaluated = SimpleNamespace(no_derivative=(1, 3, 4, 5))
    described = SimpleNamespace(components=("A", "B"))
    provider = SimpleNamespace(describe=lambda: described)
    problem = SimpleNamespace(
        compiled=SimpleNamespace(
            points={
                "p": SimpleNamespace(
                    amounts=("F1.A", "F1.B", "F2.A", "F2.B", "R~xi[r]"),
                    spec_inputs=("s", "p"),
                    inlets=2,
                )
            }
        ),
        model=SimpleNamespace(
            point_composition=lambda point: SimpleNamespace(provider=provider),
            evaluate=lambda point, inputs: evaluated,
        ),
        point_inputs=lambda point_id, x: tuple(x),
    )
    found = no_derivatives(problem, np.array([1.0, 0.0, 1.0, 0.0, 0.0, 2.0, 3.0]))
    assert found == (("p", "B"), ("p", "B"), ("p", "R~xi[r]"), ("p", "s"))
    assert no_derivatives(problem, np.array([0.0, 0.0, 0.0, 0.0, 1.0, 2.0, 3.0])) == ()


def test_a_rank_at_a_bad_state_says_how_the_solve_ended() -> None:
    """FINDING F7-WO5-D: this tank has a steady state, but its solve ends at a singular one; the
    rank there is not the cause of a refusal, only a possible one. Whether the last matrix is
    singular or the solve stands still beside it is rounding: it differs between OpenBLAS's
    kernels."""
    case, start, _ = _case(_valve(), "duty")
    start[case.problem.variable_ids.index(case.p)] = -1.0
    with pytest.raises(OpeningRefusedError, match="the solve ended ") as refused:
        open_run(case.problem, _pairs(case), POLICY, start)
    coded = refused.value.coded
    assert coded.code == "initial_solve_not_converged"
    assert coded.params["outcome"] in ("LINEAR_SOLVE_FAILED", "STAGNATION")
    assert str(refused.value).endswith(f"the solve ended {coded.params['outcome']}")
    assert set(coded.params["columns"].split(", ")) <= set(case.problem.variable_ids)
    assert refused.value.record.refusal == coded


def test_a_start_with_an_exactly_singular_block_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DECISION LINE08-F7-A5, at the opening. No start of these tanks has such a block, so the
    estimate is replaced; that the estimate and the rows are right is `test_index.py`'s."""
    case, start, state = _case(_tank(), "duty", "flow")
    held = {pair.column: state[pair.column] for pair in _pairs(case)}
    monkeypatch.setattr(index, "_condition", lambda block: index.BlockCondition(None, None))
    with pytest.raises(OpeningRefusedError) as refused:
        open_run(case.problem, _pairs(case), POLICY, start, held)
    assert refused.value.coded.code == "dae_index_unsupported"
    assert refused.value.record.outcome == "CONVERGED"
    # the block that ends a solve has no such meaning
    start[case.problem.variable_ids.index(case.p)] *= 1.5
    once = replace(POLICY, max_iterations_per_attempt=1)
    with pytest.raises(OpeningFailedError) as failed:
        open_run(case.problem, _pairs(case), once, start, held)
    assert failed.value.record.outcome != "CONVERGED"


def test_a_refusal_shows_the_list() -> None:
    from openflowsheet.registry.tokens import Coded

    coded = Coded("initial_state_undetermined", {"columns": "a"})
    record = OpeningRecord("steady_at_t0", "CONVERGED", (), (("V1#cv", "HCl"),), refusal=coded)
    text = str(OpeningRefusedError(coded, record))
    assert text == "initial_state_undetermined(a); no derivative: V1#cv HCl"


def test_a_start_that_no_point_opens_at_fails() -> None:
    case, start, _ = _case(_valve(), "duty")
    start[case.problem.variable_ids.index(case.p)] = 1.0e12
    with pytest.raises(OpeningFailedError) as failed:
        open_run(case.problem, _pairs(case), POLICY, start)
    assert failed.value.record.outcome == "EVALUATION_ERROR"


# -- F7 rulings R4-6: a small flow ----------------------------------------------------------------


@pytest.mark.parametrize("flow", [1e-12, 1e-9, 1e-6])
def test_a_start_at_a_small_flow_opens_and_runs(flow: float) -> None:
    """The drum with its feed at `flow`, mol/s, from the first instant. The algebraic block is
    sound; in the fixed scales its estimate is as small as the flow, and that is the notice."""
    found = drum(0.5, [feed((2.0,), (flow, flow))], 4.0)
    _, result = drum_run(found, StepSettings(1.0))
    assert result.end is None and result.rows[-1].t == 4.0
    at, notice = result.limitations[0]
    assert (at, notice.code) == (0.0, "dae_index_near_singular")
    assert float(notice.params["rcond"]) == pytest.approx(8.8e-4 * flow, rel=1e-2)
    parts = [e["closure"] / e["throughput"] for e in result.ledger_document()["balances"]]
    print(f"\n{flow:.0e} mol/s: {notice.params['rcond']}, closure {max(map(abs, parts)):.1e}")
    assert max(map(abs, parts)) <= 1e-13


@pytest.mark.parametrize("flow", [1e-12, 1.0])
def test_a_steady_start_at_a_small_flow_is_undetermined(flow: float) -> None:
    """T' = n (300 K - T) with n = `flow`, T in units of 100 K. At 1e-12 every T passes the solve's
    tolerance, so the state would be the guess: F is judged in the fixed scales, those of the
    solve."""
    problem = SpecProblem(
        ["T", "n"],
        [
            ("heat", lambda x, p: x["n"] * (300.0 - x["T"]), "T"),
            ("flow", lambda x, p: x["n"] - p["flow"], None),
        ],
        {"flow": flow},
        scales={"T": 100.0},
    )
    guard = index.IndexGuard(cast(Any, problem), problem.pairs)
    x = np.array([300.0, flow])
    if flow == 1.0:
        assert not guard.check_steady_start((), x).near_singular
        return
    with pytest.raises(index.IndexRefusedError) as refused:
        guard.check_steady_start((), x)
    assert refused.value.coded.code == "initial_state_undetermined"
    assert dict(refused.value.coded.params) == {"columns": "T"}
