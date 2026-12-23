"""LINE07 F6-WO7b: Q5.R9's `controller_regime` closure and transitions (`units_v2.controller`).

The regime search is run here on Q5.A11's closed form (sheet HTR-L*: T_out = 300 K +
Q/(300 W/K); sp = 320 K, out_min = 0 W), each regime's row solved exactly: `tracking` Q = 6000 W,
`saturated_high` Q = out_max, `saturated_low` Q = out_min. The compiled route's search (the
contract's coordinate) is F6-WO7b's next step; these pin the rule it applies.
"""

from __future__ import annotations

import pytest

from openflowsheet.units_v2 import controller
from openflowsheet.units_v2.controller import (
    SATURATED_HIGH,
    SATURATED_LOW,
    TRACKING,
    Reading,
    closes,
    exhausted,
    near_threshold,
    notice,
    step,
    transition,
)

SP = 320.0
OUT_MIN = 0.0
TAU_PV = 1e-6
TAU_OUT = 1e-3


def _q(regime: str, out_max: float) -> float:
    return {TRACKING: 300.0 * (SP - 300.0), SATURATED_HIGH: out_max, SATURATED_LOW: OUT_MIN}[regime]


def _reading(action: str, q: float, out_max: float) -> Reading:
    pv = 300.0 + q / 300.0
    return Reading(controller.ACTIONS[action], SP - pv, q, OUT_MIN, out_max, TAU_PV, TAU_OUT)


def search(action: str, out_max: float) -> tuple[list[str], Reading | None]:
    """Q5.R9's attempt sequence on the closed form; the closing reading, or `None` at a cycle."""
    visited: list[str] = []
    regime = controller.REGIMES[0]
    while True:
        visited.append(regime)
        reading = _reading(action, _q(regime, out_max), out_max)
        following = transition(regime, reading, visited)
        if following is None:
            return visited, reading
        if exhausted(following, visited):
            return visited, None
        regime = following


def test_q5_a11_a_tracking() -> None:
    sequence, reading = search("reverse", 1e4)
    assert sequence == [TRACKING] and reading is not None
    assert reading.out == 6000.0 and reading.error == 0.0
    assert not near_threshold(TRACKING, reading) and notice(TRACKING) is None


def test_q5_a11_b_saturated_high() -> None:
    sequence, reading = search("reverse", 3000.0)
    assert sequence == [TRACKING, SATURATED_HIGH] and reading is not None
    assert reading.out == 3000.0 and reading.error == 10.0
    assert notice(SATURATED_HIGH) == "controller_saturated"


def test_q5_a11_c_wrong_action_reaches_saturated_low() -> None:
    """The visited case: `saturated_high` has the wrong sign and `tracking` was visited, so the
    other saturated regime opens (non-adjacent, `step` 2)."""
    sequence, reading = search("direct", 3000.0)
    assert sequence == [TRACKING, SATURATED_HIGH, SATURATED_LOW] and reading is not None
    assert reading.out == 0.0 and reading.signed == -20.0
    assert step(SATURATED_HIGH, SATURATED_LOW) == 2


def test_q5_a11_d_limit_equal_is_flagged() -> None:
    sequence, reading = search("reverse", 6000.0)
    assert sequence == [TRACKING] and reading is not None
    assert reading.out == 6000.0 and near_threshold(TRACKING, reading)


def test_q5_r9_wrong_sign_saturated_start_opens_tracking() -> None:
    """A saturated regime with the wrong sign opens `tracking` when this solve has not visited
    it (here a solve that opened at `saturated_low`)."""
    reading = _reading("reverse", OUT_MIN, 3000.0)  # sigma e = +20 K: wrong for saturated_low
    assert transition(SATURATED_LOW, reading, [SATURATED_LOW]) == TRACKING
    assert transition(SATURATED_LOW, reading, [SATURATED_LOW, TRACKING]) == SATURATED_HIGH


def test_q5_r9_near_threshold_saturated() -> None:
    reading = Reading(1, 5e-6, 3000.0, OUT_MIN, 3000.0, TAU_PV, TAU_OUT)
    assert closes(SATURATED_HIGH, reading) and near_threshold(SATURATED_HIGH, reading)
    assert not near_threshold(SATURATED_HIGH, _reading("reverse", 3000.0, 3000.0))


def test_q5_r9_exhausted_is_a_cycle() -> None:
    reading = _reading("reverse", OUT_MIN, 3000.0)
    following = transition(SATURATED_LOW, reading, [TRACKING, SATURATED_HIGH, SATURATED_LOW])
    assert following == SATURATED_HIGH
    assert exhausted(following, [TRACKING, SATURATED_HIGH, SATURATED_LOW])


def test_q5_r9_tracking_below_out_min_opens_saturated_low() -> None:
    reading = Reading(1, -3.0, -900.0, OUT_MIN, 3000.0, TAU_PV, TAU_OUT)
    assert transition(TRACKING, reading, [TRACKING]) == SATURATED_LOW


def test_adjacency() -> None:
    assert step(TRACKING, TRACKING) == 0
    assert step(TRACKING, SATURATED_LOW) == step(SATURATED_HIGH, TRACKING) == 1


@pytest.mark.parametrize(
    ("action", "out_max", "regime"),
    [("direct", 3000.0, SATURATED_LOW), ("reverse", 3000.0, SATURATED_HIGH)],
)
def test_q5_a11_mutation_sigma_flipped(action: str, out_max: float, regime: str) -> None:
    """Q5.A11's mutation control: sigma flipped closes (b) at `saturated_low`, (c) at
    `saturated_high`."""
    sequence, reading = search(action, out_max)
    assert sequence[-1] == regime and reading is not None


def test_q5_a11_mutation_without_closure_condition() -> None:
    """Without the closure condition (b) would stay at `tracking` with Q = 6000 W > out_max."""
    assert not closes(TRACKING, _reading("reverse", 6000.0, 3000.0))


def test_decision_1_tolerant_reading() -> None:
    """DECISION F6-WO7b-1: out a rounding above out_max still closes `tracking`; the exact test
    (tolerance 0) would not."""
    reading = Reading(1, -1e-12, 6000.0 + 1e-9, OUT_MIN, 6000.0, TAU_PV, TAU_OUT)
    assert closes(TRACKING, reading)
    exact = Reading(1, -1e-12, 6000.0 + 1e-9, OUT_MIN, 6000.0, 0.0, 0.0)
    assert not closes(TRACKING, exact) and not closes(SATURATED_HIGH, exact)


def test_unknown_regime() -> None:
    with pytest.raises(ValueError, match="controller_regime"):
        closes("saturated", _reading("reverse", 0.0, 1.0))
