"""`bdf.variable` with its own steps on the registered cases without events
(`docs/derivations/TX-registration.md` section 8; `docs/design/TX-design.md` section 9, WO1b)."""

from __future__ import annotations

import dataclasses
import functools
import json
import zlib
from typing import Any

import numpy as np
import pytest
from cases import (  # type: ignore[import-not-found]
    SCRIPTS,
    Chosen,
    chain,
    chosen,
    dimer,
    heated,
    robertson,
)
from loop_support import SpecProblem  # type: ignore[import-not-found]

from openflowsheet.dynamic import control
from openflowsheet.dynamic.corrector import Solved, StepRefusedError
from openflowsheet.dynamic.inputs import TimeInput
from openflowsheet.dynamic.row_corrector import RowCorrector
from openflowsheet.dynamic.run_state import RunState
from openflowsheet.dynamic.weights import WeightedNorm, blocks_of
from openflowsheet.units_v2.binding import owner_of

GROSS = 1e-10  # TX-A7
ROBERTSON_END = 4e10
NO_TEST = 1e300
IDAS = json.loads((SCRIPTS / "tx_idas_probe.json").read_text(encoding="utf-8"))
CASES = {"TX-1": (heated, 2000.0), "TX-3": (dimer, 200.0), "TX-6": (robertson, ROBERTSON_END)}
#: Accepted steps of the design's probe (TX-design section 1).
PROBE = {
    "TX-1": {1e-4: 54, 1e-6: 99, 1e-8: 171},
    "TX-3": {1e-4: 33, 1e-6: 64, 1e-8: 123},
    "TX-6": {1e-4: 267, 1e-6: 444, 1e-8: 869},
}


@functools.cache
def registered(case_id: str, rtol: float) -> Chosen:
    case, t_end = CASES[case_id]
    return chosen(case(), t_end, rtol)


@pytest.mark.parametrize("rtol", [1e-4, 1e-6, 1e-8])
@pytest.mark.parametrize("case_id", CASES)
def test_a_registered_case(case_id: str, rtol: float) -> None:
    """TX-A1 or A5 (the band), A6 (IDAS's steps), A7 on TX-1 and TX-6, and gate G2's check of the
    control: the registered bands alone pass a wrong one."""
    made = registered(case_id, rtol)
    assert made.result.end is None
    assert made.error(case_id) <= 100.0 * rtol
    assert made.result.steps <= 5 * IDAS["cases"][case_id][f"{rtol:g}"]["steps"]
    assert made.result.steps <= 1.5 * PROBE[case_id][rtol]
    assert made.closure() <= GROSS
    assert made.state.closure.max() <= GROSS
    if rtol == 1e-8:
        assert made.orders[4] > 0 and made.orders[5] > 0


@pytest.mark.parametrize("case_id", CASES)
def test_the_error_follows_the_tolerance(case_id: str) -> None:
    """TX-A5."""
    loose, tight = (registered(case_id, rtol).error(case_id) for rtol in (1e-4, 1e-8))
    assert loose >= 100.0 * tight


def test_robertson_at_the_default_tolerance() -> None:
    """The deciding number of the integrator: 1.5 times IDAS's 586 steps, TX-A7 at every accepted
    step and TX-A1. The loop's own closure, over the product's gross, is the same one."""
    made = registered("TX-6", 1e-6)
    assert made.result.end is None
    assert made.result.steps <= 880
    assert made.closure() <= GROSS
    assert made.error("TX-6") <= 1e-4
    assert made.state.closure.max() == pytest.approx(made.closure(), rel=1e-3)


def test_doubling_without_a_wait_loses_the_closure(monkeypatch: pytest.MonkeyPatch) -> None:
    """Control: the growth of rounding under repeated doubling at orders 3 to 5."""
    assert chosen(robertson(), 1.0, 1e-4).closure() <= 0.1 * GROSS
    monkeypatch.setattr(control, "_WAITS", 9)
    assert chosen(robertson(), 1.0, 1e-4).closure() > 10.0 * GROSS


def test_a_run_ends_at_its_limit_of_steps() -> None:
    made = chosen(robertson(), ROBERTSON_END, 1e-4, max_steps=50)
    assert made.result.steps == 50
    assert made.result.end.code == "time_step_refused"
    assert made.result.end.params["reason"] == "step_limit"


# -- controls that must fail -----------------------------------------------------------------------


def _judged_as(monkeypatch: pytest.MonkeyPatch, change: Any) -> None:
    """`change(solved, columns)` in place of what the corrector gives."""
    judged = RowCorrector._judged

    def other(self: RowCorrector, *given: Any) -> tuple[Solved | None, str | None]:
        solved, row = judged(self, *given)
        return (None if solved is None else change(solved, self.columns)), row

    monkeypatch.setattr(RowCorrector, "_judged", other)


def test_the_signed_rule_does_not_get_there(monkeypatch: pytest.MonkeyPatch) -> None:
    """Control (ADR 0066 A-8 as signed): the state taken from the balance row loses the radical."""

    def signed(solved: Solved, columns: Any) -> Solved:
        if np.any(solved.own < 0.0):
            raise StepRefusedError("below_bound", "own")
        x = solved.x.copy()
        x[columns] = solved.own
        return dataclasses.replace(solved, x=x)

    _judged_as(monkeypatch, signed)
    case = robertson()
    corrector = case.settings(1e-6, row_test=NO_TEST)
    made = chosen(case, ROBERTSON_END, 1e-6, corrector=corrector, max_steps=880)
    assert made.result.end is not None and made.result.rows[-1].t < ROBERTSON_END


def test_one_value_without_the_row_test_loses_the_closure(monkeypatch: pytest.MonkeyPatch) -> None:
    """Control: psi from x, and what the weights let pass stays in the ledger."""
    _judged_as(monkeypatch, lambda solved, at: dataclasses.replace(solved, own=solved.x[at]))
    case = robertson()
    corrector = case.settings(1e-6, row_test=NO_TEST)
    assert chosen(case, ROBERTSON_END, 1e-6, corrector=corrector).closure() > 100.0 * GROSS


def test_a_rate_constant_one_per_cent_low() -> None:
    """Control: the registration's mutation, E = 2.286e-3."""
    made = chosen(robertson(k3=0.99e4), ROBERTSON_END, 1e-6)
    assert made.error("TX-6") == pytest.approx(2.286e-3, rel=2e-3)


# -- a jump of an input with a slow restart (M1) ---------------------------------------------------

JUMP = TimeInput("k1", "piecewise_constant", (1.0,), (1.0, 10.0))


def test_a_first_step_below_the_rounding_of_t() -> None:
    made = chosen(chain(1e7, JUMP), 20.0, 1e-10)
    assert made.result.end is None and made.closure() <= GROSS
    first = next(row for row in made.result.rows if row.t == 1.0 and 0.0 < row.s < 1.0)
    assert first.s < 1e-17 and 1.0 + first.s == 1.0


def test_with_the_global_time_in_the_rows_it_cannot_leave(monkeypatch: pytest.MonkeyPatch) -> None:
    """Control: the rows go on from s = 1 s after the jump."""

    def restart(self: RunState, row: Any) -> None:
        self.stop = self._stop_after(self.t)
        self.history, self.slope = [dataclasses.replace(row, s=self.history[0].s)], None

    monkeypatch.setattr(RunState, "restart", restart)
    made = chosen(chain(1e7, JUMP), 20.0, 1e-10)
    assert dict(made.result.end.params) == {"reason": "step_too_short", "time": "1"}


# -- a rate computed in its balance row ------------------------------------------------------------


class _NoisyRates(SpecProblem):  # type: ignore[misc]
    """The two rates have a relative noise, a function of the bits of x."""

    noise = 0.0

    def residual(self, x: Any) -> tuple[float, ...]:
        a, b, c = super().residual(x)
        bits = np.asarray(x, dtype=np.float64).tobytes()
        first, second = (
            self.noise * (zlib.crc32(bits + end) / 2.0**31 - 1.0) for end in (b"1", b"2")
        )
        first, second = first * self.parameters["k1"] * x[0], second * self.parameters["k2"] * x[1]
        return (a - first, b + first - second, c + second)


class _Noise9(_NoisyRates):
    noise = 1e-9


class _Noise12(_NoisyRates):
    noise = 1e-12


def test_a_noisy_rate_in_a_balance_ends_the_run_by_name() -> None:
    end = chosen(chain(1e6, problem=_Noise9), 20.0, 1e-6, max_steps=2500).result.end
    assert end is not None and end.code == "time_step_refused"
    assert (end.params["reason"], end.params["row"]) == ("balance_row_not_closed", "b_hold")


def test_a_little_noise_does_not() -> None:
    made = chosen(chain(1e6, problem=_Noise12), 20.0, 1e-6)
    assert made.result.end is None and made.closure() <= GROSS


# -- the norm per block (M3) -----------------------------------------------------------------------

QUIET = 1000


def test_quiet_columns_change_nothing_as_a_block_of_their_own() -> None:
    alone = registered("TX-1", 1e-6).result
    blocks = np.repeat([0, 1], [4, QUIET])
    beside = chosen(heated(QUIET), 2000.0, 1e-6, blocks=blocks).result
    assert [row.t for row in beside.rows] == [row.t for row in alone.rows]
    diluted = chosen(heated(QUIET), 2000.0, 1e-6).result
    assert diluted.steps < 0.8 * alone.steps


def test_the_norm_is_that_of_the_worst_block() -> None:
    error, ones = np.array([3.0, 4.0, 1.0, 1.0, 1.0]), np.ones(5)
    whole = WeightedNorm(0.0, ones)
    assert whole.size(error, ones) == pytest.approx((28.0 / 5.0) ** 0.5)
    for blocks, size in ([0, 0, 1, 1, 1], 12.5**0.5), ([1, 0, 0, 0, 1], 6.0**0.5):
        assert WeightedNorm(0.0, ones, np.array(blocks)).size(error, ones) == pytest.approx(size)


def test_the_block_of_a_connection_is_where_it_leaves() -> None:
    columns = ["drum~holdup[A]", "feed~x", "S1~n[A]", "S2~n[A]", "S2@h", "loose"]
    found = blocks_of(columns, owner_of, {"S1": "feed", "S2": "drum"})
    assert found.tolist() == [0, 1, 1, 0, 0, 2]
