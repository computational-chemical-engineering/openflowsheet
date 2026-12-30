"""Where F7's rules for a run in time meet error control (`docs/TX_DECISIONS.md`, TX-MRG)."""

from __future__ import annotations

import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parents[1] / "f7"))

import numpy as np
import pytest
import test_zero_passing as passing  # type: ignore[import-not-found]
from cases import tank  # type: ignore[import-not-found]
from drum_runs import feed  # type: ignore[import-not-found]
from flow_cases import as_controlled, gas_into_liquid  # type: ignore[import-not-found]
from loop_support import loop_problem, opened  # type: ignore[import-not-found]

from openflowsheet.dynamic import corrector, row_corrector
from openflowsheet.dynamic.checkpoint import CheckpointError
from openflowsheet.dynamic.control import ImposedControl
from openflowsheet.dynamic.resume import Checkpoints
from openflowsheet.dynamic.stepper import Along, StepSettings, run


def _behind_a_stopped_feed(
    monkeypatch: pytest.MonkeyPatch, listed: Sequence[str], size: float
) -> tuple[Any, Any, np.ndarray]:
    """The run whose feed goes to 0 at 5 s, and the flows after it."""
    (made,) = [as_controlled(monkeypatch, passing, 1e-6)]
    ramp = feed([1.0, 5.0, 10.0], [size, 0.0, 0.0], "piecewise_linear")
    problem, result = passing._run(listed, ramp, 1)
    flows = passing._flows(problem, result, listed)
    return made[0], result, flows[[row.t > 5.0 for row in result.rows]]


@pytest.mark.parametrize("size", [100.0, 1e-2])
@pytest.mark.parametrize("listed", passing.CHAINS.values(), ids=passing.CHAINS)
def test_the_exact_zero_passes_heaters_under_error_control(
    monkeypatch: pytest.MonkeyPatch, listed: Sequence[str], size: float
) -> None:
    """R-1340 is a rule of every step in time, whichever corrector solves it."""
    _, result, after = _behind_a_stopped_feed(monkeypatch, listed, size)
    assert result.end is None and len(after) > 0
    for name in ("feed", *listed):
        assert passing._forms(result, name) == [(5.0, "present")]
    assert after.tobytes() == bytes(after.nbytes)


def test_the_pass_takes_what_rounding_leaves(monkeypatch: pytest.MonkeyPatch) -> None:
    """The rounding is planted: 1e-25 mol/s behind each heater whose feed is exactly 0, at the end
    of every solve, as the factorization left it before R-1391. No run is known in which a solve
    still leaves any (`docs/TX_DECISIONS.md`, TX-FIX-A)."""
    passed, planted = row_corrector.zeros_passed, []

    def rounded(problem: Any, x: np.ndarray) -> np.ndarray:
        found = x.copy()
        for passage in problem.without_flow:
            if not np.any(x[passage.inlets]):
                found[passage.outlets] = 1e-25
                planted.append(passage.unit)
        return passed(problem, found)

    monkeypatch.setattr(row_corrector, "zeros_passed", rounded)
    _, result, after = _behind_a_stopped_feed(monkeypatch, ("h2", "h1"), 1e-2)
    assert set(planted) == {"h1", "h2"}
    assert result.end is None and len(after) > 0
    assert after.tobytes() == bytes(after.nbytes)
    assert passing._forms(result, "h1") == passing._forms(result, "h2") == [(5.0, "present")]


def test_a_run_with_imposed_steps_takes_no_checkpoints() -> None:
    """What the control remembers is in no body: refused by name, before the first step."""
    case, bodies = tank(), []
    given = loop_problem(case.problem, 1.0, balances=case.balances)
    start = opened(case.problem, case.start)
    with pytest.raises(CheckpointError) as refused:
        run(
            given,
            start,
            StepSettings(1.0),
            Along(checkpoints=Checkpoints(bodies.append, 1), control=ImposedControl([(1.0, 1)])),
        )
    assert refused.value.coded.params == {"field": "integrator"} and bodies == []


@pytest.mark.parametrize("size", [1e-7, 1.506e-7, 1e-4])
def test_a_trace_opens_its_bubble_under_error_control(size: float) -> None:
    """R-1391 is a rule of both correctors: the factorization's rounding of an absent component is
    no flow. Without it 78 of 188 such feeds were refused (LINE08-F7-FIX-F)."""
    result = gas_into_liquid(size, 0.0).result
    assert result.end is None and result.rows[-1].t == 5.0
    assert [group.t for group in result.groups if group.changes] == [0.0]


def test_without_the_released_set_some_trace_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """Control."""
    monkeypatch.setattr(corrector, "_released", lambda *given: ())
    sizes = [1e-7 * (1.0 + 1e-3 * step) for step in range(-10, 11)]
    assert any(gas_into_liquid(size, 0.0).result.end is not None for size in sizes)
