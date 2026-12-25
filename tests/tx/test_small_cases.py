"""`bdf.variable` with its own steps on the registered cases without events
(`docs/derivations/TX-registration.md` section 8; `docs/design/TX-design.md` section 9, WO1b)."""

from __future__ import annotations

import pytest
from cases import chosen, robertson  # type: ignore[import-not-found]

from openflowsheet.dynamic import control

GROSS = 1e-10  # TX-A7
ROBERTSON_END = 4e10


def test_robertson_at_the_default_tolerance() -> None:
    """The deciding number of the integrator: 1.5 times IDAS's 586 steps, TX-A7 at every accepted
    step and TX-A1. The loop's own closure, over the product's gross, is the same one."""
    made = chosen(robertson(), ROBERTSON_END, 1e-6)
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
