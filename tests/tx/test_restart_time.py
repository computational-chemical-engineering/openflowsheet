"""The time since the restart in the rows (`docs/design/TX-design.md` 2.1): stops are met exactly,
and steps far below one ulp of the global time are steps."""

from __future__ import annotations

import math
from typing import Any

import pytest
from cases import FEED, RATE, imposed, tank  # type: ignore[import-not-found]

from openflowsheet.dynamic.inputs import TimeInput

START = 6e5
#: One ulp there is 1.2e-10 s. In binary, stop - START is not 0.1.
STOP = START + 0.1


def _run(steps: Any, t_end: float) -> Any:
    case = tank()
    inflow = TimeInput("F_in", "piecewise_constant", (STOP,), (FEED, 3.0))
    return imposed(case, steps, case.settings(1e-6), t0=START, t_end=t_end, inputs=[inflow])


def test_a_stop_is_met_at_its_own_time_and_restarts() -> None:
    made = _run([(0.05, 1), (0.05, 1), (1.0, 1), (1.0, 2)], STOP + 2.0).result
    assert made.end is None
    assert [(row.t, row.s, row.order) for row in made.rows] == [
        (START, 0.0, 0),
        (START + 0.05, 0.05, 1),
        (STOP, STOP - START, 1),
        (STOP, 0.0, 0),
        (STOP + 1.0, 1.0, 1),
        (STOP + 2.0, STOP + 2.0 - STOP, 1),
    ]
    assert [group.t for group in made.groups] == [STOP]


def test_steps_below_an_ulp_of_the_time() -> None:
    tiny = [(1e-14 * 2.0**k, min(k + 1, 2)) for k in range(16)]
    left = 1e-9  # the step that is left is about as long as the last one
    made = _run([(0.1, 1), *tiny, (left, 2)], STOP + left)
    assert made.result.end is None
    after = made.rows[2:]
    assert after[0].s == 1e-14 and made.result.rows[3].t == STOP
    first = made.rows[1]
    for row in after:
        assert row.x[0] - row.q.sum() == pytest.approx(first.x[0] - first.q.sum(), rel=1e-13)
        moved = (3.0 - RATE * float(row.x[0])) * row.s
        assert row.q.sum() - first.q.sum() == pytest.approx(moved, abs=1e-13)
    assert after[-1].s == made.result.rows[-1].s and made.result.rows[-1].t == STOP + left
    assert math.isclose(after[-1].s, left, rel_tol=0.1)
