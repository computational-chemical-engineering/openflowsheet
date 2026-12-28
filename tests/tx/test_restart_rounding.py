"""What rounding does to the ledger of a run with many restarts (TX-design section 16, R10-A1 to
A8; A4 is in `test_resumed_exchange.py`, A6 a comparison of whole test runs)."""

from __future__ import annotations

import itertools
import subprocess
import sys
from collections.abc import Sequence
from fractions import Fraction
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest
from cases import Case, chosen  # type: ignore[import-not-found]
from jacket import DUTY, cosimulated  # type: ignore[import-not-found]
from jacket_unit import offered  # type: ignore[import-not-found]
from loop_support import SpecProblem  # type: ignore[import-not-found]
from test_cosimulated_unit import host  # type: ignore[import-not-found]
from test_exchange import LEVEL, _step_at  # type: ignore[import-not-found]
from test_resumed_exchange import _event  # type: ignore[import-not-found]

from openflowsheet.dynamic.formula import BDF_VARIABLE, HistoryRow, combined
from openflowsheet.dynamic.inputs import TimeInput
from openflowsheet.dynamic.ledger import Interface, Ledger
from openflowsheet.dynamic.stepper import _Loop

__all__ = ["offered"]

U: Final = 2.0**-53
#: Of an interface, over what was given: 1/100 of the certificate's limit.
CLOSES: Final = 1e-14
SCRIPT: Final = Path(__file__).parents[2] / "benchmarks" / "tx" / "restart_rounding.py"


def _off(rows: Sequence[Any], exchanges: Sequence[Any]) -> list[float]:
    """At every exchange, and at each row there, how far the received integral is from the exact
    sum of what the record says was given, over the sum of the sizes."""
    received: dict[float, list[float]] = {}
    for row in rows:
        received.setdefault(row.t, []).append(float(row.q[0, -1]))
    given, gross, found = Fraction(0), Fraction(0), []
    for made in exchanges:
        part = Fraction(made.mean["duty"]) * Fraction(made.until - made.t)
        given, gross = given + part, gross + abs(part)
        found += [abs(float((Fraction(q) - given) / gross)) for q in received[made.until]]
    return found


def test_an_interface_closes_after_a_thousand_exchanges() -> None:
    """R10-A1. An integral that runs on over the restarts is off by 4.4e-11 at the end."""
    result = cosimulated(1.0, 1e-6, t_end=1000.0, max_steps=10**6).result
    assert result.end is None and len(result.exchanges) == 1000
    off = _off(result.rows, result.exchanges)
    assert len(off) == 1999  # before and after each restart; one row at the end
    assert max(off) <= CLOSES
    (interface,) = result.ledger_document()["interfaces"]
    assert abs(interface["closure"]) <= CLOSES * abs(interface["given"])


def test_every_restart_keeps_the_whole_integral(monkeypatch: pytest.MonkeyPatch) -> None:
    """R10-A2: at an exchange, at a breakpoint and at an event with an action, both of them inside
    an interval. The integral of the history begins at 0 there."""
    begun, recorded = [], _Loop._recorded

    def seen(self: _Loop, row: HistoryRow) -> None:
        begun.extend([] if row.order else [row.q[:, -1].tolist()])
        recorded(self, row)

    monkeypatch.setattr(_Loop, "_recorded", seen)
    made = cosimulated(10.0, 1e-6, case=_event(LEVEL, "T", _step_at(505.0)))
    result, rows = made.result, made.result.rows
    assert result.end is None
    pairs = [(old, new) for old, new in itertools.pairwise(rows) if not new.order]
    inside = [new.t for _, new in pairs if new.t % 10.0]
    assert 505.0 in inside and len(inside) == 2 and len(pairs) == 102
    assert begun == [[0.0, 0.0]] * len(pairs)
    for old, new in pairs:
        assert abs(new.q[0, -1] - old.q[0, -1]) <= 2.0 * U * abs(old.q[0, -1])
        assert new.q[:, :-1].tobytes() == old.q[:, :-1].tobytes()
    assert max(_off(rows, result.exchanges)) <= CLOSES


def test_the_sums_are_compensated() -> None:
    """R10-A3. A plain sum of so many tenths is off by 1.9e-12 of it."""
    count, tenth = 10**5, 0.1
    ledger = Ledger((), (), (), None, [Interface("jacket", "duty", DUTY)])
    part = np.array([[tenth], [0.0]])
    for _ in range(count):
        ledger.gave({"duty": tenth}, 1.0)
        assert not ledger.restarted(part).any()
    exact = count * Fraction(tenth)
    for total in (ledger.given.sum(), ledger.whole(np.zeros((2, 1)))[0, 0]):
        assert abs(Fraction(float(total)) - exact) <= 2 * Fraction(U) * exact


@pytest.mark.usefixtures("offered")
def test_a_sound_job_with_short_exchanges_does_not_fail() -> None:
    """R10-A5: the drum with the jacket, 200 exchanges of 0.2 s."""
    found = host(0.2, t_end=40.0).ran().result
    assert found["cosimulation"]["exchanges"] == 200
    (item,) = [i for i in found["certificate"]["items"] if i["id"] == "interface_closure"]
    assert item["outcome"] == "pass" and item["value"] <= CLOSES
    assert {i["outcome"] for i in found["certificate"]["items"]} == {"pass"}


def test_the_claim_by_the_formula_alone() -> None:
    asked = [sys.executable, str(SCRIPT), "--check"]
    found = subprocess.run(asked, capture_output=True, text=True, check=False)
    assert found.returncode == 0, found.stdout + found.stderr
    assert "FAILS" not in found.stdout and found.stdout.count("holds") == 6


# the step formula itself --------------------------------------------------------------------------


@pytest.mark.parametrize("order", [2, 3, 4, 5])
def test_the_past_of_a_constant_is_that_constant(order: int) -> None:
    """R10-A7. The plain sum of the stored weights is not -a c."""
    ages = [0.0, *itertools.accumulate((0.3, 0.7, 0.45, 1.9, 1.1)[:order])]
    formula = BDF_VARIABLE.formula(0.37, ages)
    c = np.array([1.0, 1.0 / 3.0, 7.7e8, -2.3e-9])
    rows = [c] * (order + 1)
    assert formula.order == order
    assert formula.past(rows).tobytes() == (-formula.a * c).tobytes()
    assert combined(formula.w, rows).tobytes() != (-formula.a * c).tobytes()


@pytest.mark.parametrize("length", [15.0, 50.0, 100.0])
def test_a_quiet_content_keeps_its_balance(length: float) -> None:
    """R10-A8: a tank with a residence time of 1e5 s whose feed steps 40 times. With the plain sum
    its closure is 1.1e-12 to 1.5e-12."""
    flow, held, count = 2.0, 2e5, 40
    scales = {"m": 1.5 * held, "F_out": 3.0}
    problem = SpecProblem(
        list(scales),
        [
            ("mass", lambda x, p: p["F"] - x["F_out"], "m"),
            ("outflow", lambda x, p: x["F_out"] - flow / held * x["m"], None),
        ],
        {"F": 1.05 * flow},
        lower={"m": 0.0},
        scales=scales,
    )
    times = tuple(k * length for k in range(1, count + 1))
    values = tuple(flow * (0.95 if k % 2 else 1.05) for k in range(count + 1))
    feed = TimeInput("F", "piecewise_constant", times, values)

    def fluxes(x: Any) -> list[tuple[float, ...]]:
        return [(problem.parameters["F"], -x[1])]

    case = Case(problem, {"m": held, "F_out": flow}, scales, fluxes, (feed,))
    result = chosen(case, (count + 1) * length, 1e-6, max_steps=10**6).result
    assert result.end is None
    (balance,) = result.ledger_document()["balances"]
    assert balance["closure_worst"] <= 4e-13
