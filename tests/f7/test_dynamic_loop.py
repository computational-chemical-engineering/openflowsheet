"""`std.pid.dynamic` in the application's loops (`docs/derivations/F7-rulings.md` R1): the
reading, the rows of its regimes, its refusals, and a saturated run."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest
from document_support import REVISION, SCENARIO, bound, changed
from drum_runs import INTEGRAL, at_rest, drum, drum_run, feed

from openflowsheet.application.v2_controllers import Loops, controller_refusals, loop_refusals
from openflowsheet.application.v2_scenario import DynamicRefusedError
from openflowsheet.dynamic.stepper import StepSettings
from openflowsheet.units_v2.controller import MODELS, REGIMES, closes

INDEX = {"c.integral": 0, "c.pid": 1}
TAU_I, R, LOW, HIGH = 40.0, 4.0, 0.1, 0.9
LIC = "/instances/2/parameters"

#: Section 1.6's registered states: sigma, sp, pv, tau_t, u, regimes that close, out, dr/dt.
STATES = {
    "S1": (1, 1.0, 0.8, 10.0, 0.58, ("tracking",), 0.58, 0.2),
    "S2": (1, 1.0, 0.2, 10.0, 0.94, ("saturated_high",), 0.9, 8 / 15),
    "S3": (1, 1.0, 1.6, 10.0, 0.1, ("tracking", "saturated_low"), 0.1, -0.6),
    "S4": (1, 1.0, 2.0, 10.0, -0.14, ("saturated_low",), 0.1, 0.6),
    "S5": (-1, 1.0, 0.2, 10.0, -0.14, ("saturated_low",), 0.1, -0.8),
    "S6": (1, 1.0, 0.2, 40.0, 0.94, ("saturated_high",), 0.9, 11 / 15),
    "S7": (1, 0.0, 0.2, 10.0, 0.34, ("tracking",), 0.34, -0.2),
    "S8": (1, -0.6, 0.2, 10.0, -0.02, ("saturated_low",), 0.1, 0.0),
}


def _loops(sigma: int, tau_t: float, law: str = "pi") -> Loops:
    model = SimpleNamespace(
        model_id=MODELS[1], sigma=sigma, law=law, gain=1.5, tau_i=TAU_I, tau_t=tau_t,
        out_min=LOW, out_max=HIGH, out_bias=0.4, pv_span=2.0,
    )  # fmt: skip
    wiring = SimpleNamespace(
        variables={"pv": ("p~s",), "out": ("o~s",)},
        kinds={"p~s": ("dimensionless", ()), "o~s": ("dimensionless", ())},
    )
    unit: Any = SimpleNamespace(model=model, wiring=wiring, binding=SimpleNamespace(instance="c"))
    return Loops([unit], (), INDEX, lambda kind: 1e-9)


@pytest.mark.parametrize("name", STATES)
def test_a_registered_state(name: str) -> None:
    sigma, sp, pv, tau_t, u, regimes, out, rate = STATES[name]
    loops, e = _loops(sigma, tau_t), sp - pv
    k = sigma * 0.6
    declared = (e, out - 0.4 - k * (e + R / TAU_I))
    reading = loops.reading("c", np.array([out]), {"o~s": 0}, declared)
    assert reading.unclamped == pytest.approx(u, abs=1e-15)
    assert reading.error == e
    assert tuple(sorted(r for r in REGIMES if closes(r, reading))) == tuple(sorted(regimes))
    for regime in regimes:
        rows = loops.open("c", regime)
        if regime == "tracking":
            assert rows == {} and loops.rates == {}
            assert e == pytest.approx(rate, abs=1e-15)
            continue
        assert rows[1].value({"o~s": out}) == 0.0
        assert loops.rates[0].value(e, R) == pytest.approx(rate, abs=1e-15)
    loops.open("c", "tracking")
    assert loops.rows == {} and loops.rates == {}


def test_a_proportional_controller_has_no_rate() -> None:
    loops = _loops(1, 10.0, "p")
    reading = loops.reading("c", np.array([0.9]), {"o~s": 0}, (0.0, 0.9 - 0.4 - 0.6 * 1.5))
    assert reading.unclamped == pytest.approx(1.3)
    assert reading.error == pytest.approx(1.5)
    loops.open("c", "saturated_high")
    assert loops.rates == {} and set(loops.rows) == {1}


@pytest.mark.parametrize(
    ("changes", "wrong"),
    [
        ([], []),
        ([(f"{LIC}/law", "p")], []),
        ([(f"{LIC}/gain/value", 0.0)], ["gain"]),
        ([(f"{LIC}/tau_i/value", 0.0)], ["tau_i"]),
        ([(f"{LIC}/pv_span/value", -1.0)], ["pv_span"]),
        ([(f"{LIC}/out_min/value", 1.0)], ["out_min"]),
    ],
)
def test_what_the_dynamic_controller_refuses(changes: Any, wrong: list[str]) -> None:
    document = changed(REVISION, changes)
    found = [(c.code, c.params["parameter"]) for c in controller_refusals(document["instances"][2])]
    assert found == [("parameter_quantity_invalid", name) for name in wrong]
    assert [c.params["parameter"] for c in loop_refusals(document)] == wrong
    if wrong:
        with pytest.raises(DynamicRefusedError) as refused:
            bound(document)
        codes = [(r.coded.code, r.coded.params.get("parameter")) for r in refused.value.refusals]
        assert ("parameter_quantity_invalid", wrong[0]) in codes


def test_a_loop_without_its_probe_is_refused() -> None:
    document = changed(REVISION, [("/connections/3", None)])
    assert [(c.code, c.params["port"]) for c in loop_refusals(document)] == [
        ("port_unconnected", "pv")
    ]


@pytest.mark.parametrize("regime", ["saturated_low", "saturated_high"])
def test_the_rows_of_a_saturated_regime(regime: str) -> None:
    """The Jacobian against the residual's differences in every column the two rows are linear in,
    and the pattern; `tracking` after it gives the declared rows back."""
    found = bound(REVISION, SCENARIO)
    problem: Any = found.problem
    assert ("controller_regime", "lic") in problem.coordinates
    state = at_rest(found) | {INTEGRAL: 7.0, "LT~s": 0.3}
    x = np.array([state[v] for v in problem.variable_ids])
    problem.model.open("drum#contents", problem.point_inputs("drum#contents", x))
    before, entries = problem.residual(x), problem.pattern()
    problem.open_regime("lic", regime)
    row = problem.row_ids.index("lic.integral")
    r = problem.variable_ids.index(INTEGRAL)
    value = {"saturated_low": -0.5, "saturated_high": 0.5}[regime] / -2.0 - 7.0 / 200.0
    assert problem.residual(x)[row] == pytest.approx(value, abs=1e-16)
    found_row = problem.jacobian(x).toarray()[row]
    expected = np.zeros(len(x))
    expected[r] = -1.0 / 200.0
    assert found_row.tolist() == expected.tolist()
    assert [v for name, v in problem.pattern() if name == "lic.integral"] == [INTEGRAL]
    problem.open_regime("lic", "tracking")
    assert problem.residual(x) == before and problem.pattern() == entries


def test_the_integral_relaxes_while_the_output_is_at_its_limit() -> None:
    """At order 1 and tau_t = tau_i the saturated rate has the closed form
    r1 = (r0 + h (limit - bias)/K) / (1 + h/tau_i), whatever the level does."""
    _, result = run = drum_run(drum(0.2, [feed([5.0], [100.0, 200.0])], 60.0), StepSettings(2.0))
    problem = run[0]
    (up,) = [g for g in result.groups if g.changes]
    assert up.changes[0][2:] == ("tracking", "saturated_high")
    column = problem.variable_ids.index(INTEGRAL)
    later = [row for row in result.rows if row.t >= up.t]
    count = 0
    for a, b in zip(later, later[1:], strict=False):
        if b.order == 0:
            continue
        h, count = b.t - a.t, count + 1
        expected = (a.x[column] - h * 0.25) / (1.0 + h / 200.0)
        assert b.x[column] == pytest.approx(expected, rel=1e-12)
    assert result.end is None and count == 14
