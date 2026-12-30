"""TX-A4: the registration's order table, orders 1 to 5 (`TX-registration.md` section 6).

dm/dt = F_0 - k m of TX-1 with the exact m(t) as history, 1000 s in constant steps of 50 and 25 s
and in alternating steps of 60 and 40 s, in the product's loop. The registered values are 28 digits
of the same recurrence, solved in closed form."""

from __future__ import annotations

import dataclasses
from typing import Any

import numpy as np
import pytest
from cases import RATE, REFERENCE, imposed, tank, tank_mass  # type: ignore[import-not-found]
from loop_support import bdf  # type: ignore[import-not-found]

from openflowsheet.dynamic.formula import BDF_VARIABLE, HistoryRow

BAND = 1e-12
TABLE = REFERENCE["bdf"]
LENGTHS = {"h=50": [50.0] * 20, "h=25": [25.0] * 40, "alternating": [60.0, 40.0] * 10}
ENTRIES = [(order, steps) for order in range(1, 6) for steps in LENGTHS]


def _registered(order: int, steps: str) -> float:
    if steps == "alternating":
        return float(TABLE["alternating_step"][str(order)]["y"])
    return float(TABLE["constant_step"][str(order)][steps])


def _end(order: int, steps: str, *, rows: int | None = None, **given: Any) -> float:
    """m after 1000 s, from `rows` exact rows (k + 1)."""
    lengths = LENGTHS[steps]
    back = 25.0 if steps == "h=25" else 50.0
    history = []
    for j in range(order + 1 if rows is None else rows):
        mass = tank_mass(-back * j)
        x = np.array([mass, RATE * mass])
        history.append(HistoryRow(-back * j, order, x, x[:1], np.zeros((2, 1))))
    case = tank()
    made = imposed(
        case, [(h, order) for h in lengths], case.settings(1e-6), history=history, **given
    )
    assert len(made.rows) == len(lengths) + 1
    return float(made.rows[-1].x[0])


def _off(order: int, steps: str, **given: Any) -> float:
    return abs(_end(order, steps, **given) / _registered(order, steps) - 1.0)


@pytest.mark.parametrize(("order", "steps"), ENTRIES)
def test_the_order_table(order: int, steps: str) -> None:
    assert _off(order, steps) <= BAND


@pytest.mark.parametrize(("order", "steps"), ENTRIES)
def test_the_time_of_the_restart_changes_no_bit(order: int, steps: str) -> None:
    """The right side does not read t, and no length, age or weight is formed from it."""
    assert _end(order, steps, t0=6e5) == _end(order, steps)


@pytest.mark.parametrize("order", [2, 3, 4, 5])
def test_a_variable_leading_coefficient_fails(order: int) -> None:
    """Control: the derivative of the interpolant through the new state and k rows."""
    integrator = dataclasses.replace(bdf(order), order=5)
    differs = float(TABLE["alternating_step"][str(order)]["variable_coefficient_differs_by"])
    assert _off(order, "alternating", integrator=integrator) == pytest.approx(differs, rel=1e-3)
    assert _off(order, "h=50", integrator=integrator) <= BAND


@pytest.mark.parametrize(("order", "steps"), [e for e in ENTRIES if e[0] > 1])
def test_one_row_less_fails(order: int, steps: str) -> None:
    """Control: the first step without the oldest row it needs, and every step without it."""
    assert _off(order, steps, rows=order) > 1e3 * BAND
    short = dataclasses.replace(BDF_VARIABLE, extra_rows=0)
    assert _off(order, steps, integrator=short) > 1e3 * BAND


def test_a_row_more_changes_no_bit() -> None:
    assert _end(3, "alternating", rows=7) == _end(3, "alternating")
