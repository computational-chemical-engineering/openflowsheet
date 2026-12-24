"""Q5.A11, *Steady PI* (E-F6-14; Q5.R9; sheet §4.9's F6S.A12): the sheet method at C = 3, liquid
(1, 1, 1) mol/s at 300 K, P_r -> `std.heater` (no drop) whose duty is `std.pid`'s `out`; `pv` the
outlet's derived T; sp = 320 K; out_min = 0 W.

Closed form (sheet cases HTR-L*): T_out = 300 K + Q/(300 W/K). Each case is solved from the same
start (Q = 0 W, ĥ_O = 0 J/kg, T = sp), `VERIFIED`, and compared with it at the registered bounds:
T within 3.4e-6 K, Q within 1.01e-3 W. The regimes alone, on the closed form, are
`test_controller_regime.py`'s. Run with `-s` for the measured numbers.
"""

from __future__ import annotations

from typing import Any, Final

import pytest
from sheet_method import (
    Sheet,
    certified,
    closed_state,
    ids,
    pin,
    pins,
    solve_from,
    start,
)

from openflowsheet.application.v2_controllers import regime_notices
from openflowsheet.std import owned_id
from openflowsheet.std.heater import Heater
from openflowsheet.std.sink import Sink
from openflowsheet.units_v2 import controller

N: Final = (1.0, 1.0, 1.0)
T_I: Final = 300.0
P_R: Final = 1.0e5
SP: Final = 320.0
#: Q5.A11's registered bounds.
T_BOUND: Final = 3.4e-6
Q_BOUND: Final = 1.01e-3
DUTY: Final = owned_id("heater", "Q", "duty")
REGIME: Final = "phase_admissibility.tic.controller_regime"


class Case:
    """The loop `tic` solved at `action`, `out_max`: its regimes, Q and T_out, the certificate's
    status and checks, and the notices."""

    def __init__(self, action: str, out_max: float) -> None:
        sheet = Sheet()
        sheet.add(Heater(0.0), "heater", {"inlet": ["I"], "outlet": ["O"]})
        sheet.add(Sink(), "sink", {"inlet": ["O"]})
        i, o = (ids(sheet.connections[c]) for c in ("I", "O"))
        h_in = float(closed_state(N, T_I, P_R).h)
        sheet.specifications += [
            *pins(sheet.connections["I"], N),
            pin(i["h"], "specific_enthalpy", h_in),
            pin(i["P"], "pressure", P_R),
        ]
        duty = pin(DUTY, "heat_rate", 0.0)
        sheet.loop("tic", "O", duty, sp=SP, out_min=0.0, out_max=out_max, action=action)
        problem = sheet.problem()
        values = {
            **dict(zip(i["n"], N, strict=True)), i["h"]: h_in, i["P"]: P_R,
            **dict.fromkeys(o["n"], 0.5), o["P"]: P_R, "tic_pv~s": SP, "tic_pv~x[T]": SP,
        }  # fmt: skip
        result = solve_from(problem, start(problem, values))
        found = certified(sheet, problem, result)
        self.outcome = result.outcome
        self.regimes = [_regime(a.signature) for a in result.attempts]
        self.q = problem.at(DUTY, result.x)
        self.pv = problem.at("tic_pv~s", result.x)
        #: The verifier's own flash of the outlet.
        self.t = {p.connection: p for p in found.stream_points}["O"].temperature
        self.status = found.certificate.verification_status
        self.checks: dict[str, Any] = {c.id: c for c in found.certificate.checks}
        self.failed = [c for c, check in self.checks.items() if check.result == "fail"]
        self.notices = [
            n.as_document() for n in regime_notices(result.outcome, result.attempts[-1].signature)
        ]


def _regime(signature: Any) -> str:
    (regime,) = [r for c, s, r in signature if (c, s) == ("controller_regime", "tic")]
    return str(regime)


def _closed(case: Case, label: str, q: float, t: float) -> None:
    """`case` converged, `VERIFIED` and within the registered bounds of (q, t)."""
    dq, dt, dpv = case.q - q, case.t - t, case.pv - t
    print(f"\n({label}) {case.regimes} {case.status}: dQ {dq:.3e} W, dT {dt:.3e} K, dpv {dpv:.3e}")
    assert (case.outcome, case.status, case.failed) == ("CONVERGED", "VERIFIED", [])
    assert abs(dq) <= Q_BOUND
    assert max(abs(dt), abs(dpv)) <= T_BOUND
    assert abs(case.t - (T_I + case.q / 300.0)) <= T_BOUND


def _saturated(regime: str) -> list[dict[str, Any]]:
    return [{"code": "controller_saturated", "params": {"instance": "tic", "regime": regime}}]


def test_q5_a11_a_tracking() -> None:
    case = Case("reverse", 1.0e4)
    assert case.regimes == ["tracking"]
    _closed(case, "a", 6000.0, 320.0)
    assert case.notices == []
    assert not case.checks[REGIME].near_threshold


def test_q5_a11_b_saturated_high() -> None:
    case = Case("reverse", 3000.0)
    assert case.regimes == ["tracking", "saturated_high"]
    _closed(case, "b", 3000.0, 310.0)
    assert abs((SP - case.pv) - 10.0) <= T_BOUND
    assert case.notices == _saturated("saturated_high")


def test_q5_a11_c_direct_reaches_saturated_low() -> None:
    case = Case("direct", 3000.0)
    assert case.regimes == ["tracking", "saturated_high", "saturated_low"]
    _closed(case, "c", 0.0, 300.0)
    assert abs(-(SP - case.pv) - -20.0) <= T_BOUND  # sigma e, sigma = -1
    assert case.notices == _saturated("saturated_low")


def test_q5_a11_d_limit_equal_is_near_threshold() -> None:
    case = Case("reverse", 6000.0)
    _closed(case, "d", 6000.0, 320.0)
    assert case.checks[REGIME].near_threshold


@pytest.mark.parametrize(
    ("action", "closes_at"), [("reverse", "saturated_low"), ("direct", "saturated_high")]
)
def test_q5_a11_mutation_sigma_flipped(
    monkeypatch: pytest.MonkeyPatch, action: str, closes_at: str
) -> None:
    """The unit's sigma flipped: (b) closes at `saturated_low`, (c) at `saturated_high`; the
    verifier, which reads the declared `action` itself, fails the regime check of either."""
    from openflowsheet.std import pid

    monkeypatch.setattr(pid, "ACTIONS", {"reverse": -1, "direct": 1})
    case = Case(action, 3000.0)
    print(f"\nsigma flipped, {action}: {case.regimes} {case.status} {case.failed}")
    assert (case.outcome, case.regimes[-1]) == ("CONVERGED", closes_at)
    assert (case.status, case.failed) == ("FAILED", [REGIME])


def test_q5_a11_mutation_without_the_closure_condition(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every regime closed: (b) stays at `tracking` with Q = 6000 W > out_max = 3000 W, and the
    verifier's regime check fails it by Q - out_max."""
    monkeypatch.setattr(controller, "closes", lambda regime, reading: True)
    case = Case("reverse", 3000.0)
    print(f"\nno closure: {case.regimes} {case.status} Q {case.q!r} {case.failed}")
    assert (case.outcome, case.regimes) == ("CONVERGED", ["tracking"])
    assert abs(case.q - 6000.0) <= Q_BOUND
    assert (case.status, case.failed) == ("FAILED", [REGIME])
    assert case.checks[REGIME].reason == "controller_regime_open(tracking)"
    assert abs(case.checks[REGIME].value - 3000.0) <= Q_BOUND
