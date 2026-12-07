"""LINE07-X08-R8: the verifier's phase check on a degenerate (zero-amount) support (ruling 9,
finding F6-W5b2b-F4).

The sheet method (C = 3, SYN-001's face, `split`, composition-free K) is judged on its face at
every support size: pure B at 359 K (the heater's TP point, one component, π = 1), pure B in
FLS-B75's drum (PH, π = 2) and the 2-of-3 support (A, C) in a drum at 350 K (PH, π = 2) grade
`VERIFIED`; the scalar test at a one-component support records tm* = ln φ_trial − ln φ_ref;
pure B claimed `LIQUID` above B's saturation temperature at P_r (360 K) fails `stability` (the
`VAPOR` candidate is a witness). Each certificate is taken under `np.errstate(all="raise")`
(the verifier's `math.log` raises on 0.0 by itself): no ln 0 is evaluated.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Final

import numpy as np
import pytest
from sheet_method import RUN_POLICY, closed_state, evidence, fresh
from test_std_flash import P, _q_for, _ref, flash_revision
from test_std_flash import sheet_route as _sheet_route
from test_std_heater import P_R
from test_std_heater_modes import PURE_B, SPEC, run_t_mode

from openflowsheet.application.v2_compiled_run import run_v2_compiled
from openflowsheet.compiled import EvaluationContext
from openflowsheet.verify import CheckResult
from openflowsheet.verify.phase_check import CLAIM_EXACT, PhasePoint, phase_check
from openflowsheet.verify.phase_report import PhaseStabilityEntry, PointPhaseReport
from openflowsheet.verify.v2_certificate import Certified, certify

ROWS: Final = ("signature", "amounts", "balance", "equilibrium", "spec", "stability")
#: A, C present, B absent: two phases at 350 K and P_r (`sheet_method.split`).
A_AND_C: Final = (1.0, 0.0, 1.0)
#: B's saturation temperature at P_r (`sheet_method.BOILING`).
T_SAT_B: Final = 360.0


def _rows(found: Certified, point: str) -> dict[str, CheckResult]:
    """The six `phase_admissibility.<point>.*` rows of a certificate, by row name."""
    prefix = f"phase_admissibility.{point}."
    return {
        c.id.removeprefix(prefix): c for c in found.certificate.checks if c.id.startswith(prefix)
    }


def _run(n: tuple[float, ...], t: float) -> tuple[Certified, str]:
    """The heater's T mode at (n, t), certified; and the XP point's stability claim."""
    sheet, problem, result = run_t_mode(n, t)
    assert result.outcome == "CONVERGED", result.message
    run = evidence(sheet, problem, result)
    assert run.phase_report is not None
    (entry,) = (e for e in run.phase_report.points if e.point_id == f"{SPEC}#xp")
    with np.errstate(all="raise"):  # the verifier evaluates no ln 0 (math.log(0.0) raises too)
        return certify(run), entry.phase_stability.claim_level


def test_pure_b_at_359_k_is_verified() -> None:
    """F6-W5b2b-F4's case: one component of three, one liquid phase; the face's scalar test."""
    found, claim = _run(PURE_B, 359.0)
    assert claim == CLAIM_EXACT
    rows = _rows(found, f"{SPEC}#xp")
    print(
        f"\npure B, 359 K: {found.certificate.verification_status}; "
        + "; ".join(f"{row} {rows[row].result} {rows[row].value!r}" for row in ROWS)
    )
    assert [rows[row].result for row in ROWS] == [
        "pass",
        "pass",
        "pass",
        "not_applicable",  # π = 1
        "not_applicable",  # a TP point
        "pass",
    ]
    assert rows["stability"].reason == "stable"
    assert rows["stability"].value is not None and rows["stability"].value > 0.0
    assert found.certificate.verification_status == "VERIFIED"


@pytest.fixture
def sheet_route(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """`test_std_flash`'s route on the sheet method (`std.flash` by its factory)."""
    return _sheet_route.__wrapped__(monkeypatch)  # type: ignore[no-any-return]


def _drum(n: tuple[float, ...], h_drum: Decimal) -> Any:
    """feed (n, 300 K, P_r) -> flash at the duty that puts the drum at `h_drum`, through the
    route; the certificate taken with no floating-point error tolerated."""
    with np.errstate(all="raise"):
        found = run_v2_compiled(
            flash_revision(n, 300.0, _q_for(n, 300.0, h_drum)), None, RUN_POLICY
        )  # type: ignore[arg-type]
    assert found.result.outcome == "CONVERGED", found.result.message
    return found


def test_pure_b_two_phase_drum_is_verified(sheet_route: dict[str, Any]) -> None:
    """FLS-B75's drum (one component, π = 2, a PH point): `equilibrium` and `spec` evaluated;
    both models active, so the scalar test has no inactive candidate."""
    found = _drum(PURE_B, _ref("cases", "FLS-B75", "h"))
    rows = _rows(found.certified, "flash#drum")
    print(
        f"\nFLS-B75 drum: {found.certificate.verification_status}; "
        + "; ".join(f"{row} {rows[row].result} {rows[row].value!r}" for row in ROWS)
    )
    assert [rows[row].result for row in ROWS] == ["pass"] * 6
    assert rows["stability"].reason == "no inactive candidate answered"
    assert found.certificate.verification_status == "VERIFIED"


def test_two_of_three_support_is_verified(sheet_route: dict[str, Any]) -> None:
    """A and C present, B absent, two phases at 350 K: `_many` on the support."""
    closed = closed_state(A_AND_C, 350.0, P)
    assert set(closed.amounts) == {"VAPOR", "LIQUID"}
    found = _drum(A_AND_C, closed.h)
    rows = _rows(found.certified, "flash#drum")
    print(
        f"\nA+C drum, 350 K: {found.certificate.verification_status}; "
        + "; ".join(f"{row} {rows[row].result} {rows[row].value!r}" for row in ROWS)
    )
    assert [rows[row].result for row in ROWS] == ["pass"] * 6
    assert rows["stability"].reason == "stable"
    assert found.certificate.verification_status == "VERIFIED"


def _judge(t: float, label: str) -> dict[str, CheckResult]:
    """Pure B at (t, P_r) held as one `label` phase, the claim `exact` and stable (a TP point)."""
    _, provider = fresh()
    point = PhasePoint("pure_b", PURE_B, t, P_R, ((label, 1.0),), compositions=(PURE_B,))
    entry = PointPhaseReport(
        "pure_b",
        label,
        (label,),
        (),
        PhaseStabilityEntry("stable", CLAIM_EXACT, None, "scalar", "stable", False, None),
    )
    context = EvaluationContext("sheet", provider.describe().data_sha256)
    with np.errstate(all="raise"):
        checks = phase_check(provider, point, entry, context)
    return {c.id.rsplit(".", 1)[1]: c for c in checks}


@pytest.mark.parametrize(("t", "label"), [(359.0, "LIQUID"), (361.0, "VAPOR")])
def test_pure_b_held_on_its_stable_side_passes(t: float, label: str) -> None:
    found = _judge(t, label)
    assert [found[row].result for row in ROWS] == [
        "pass",
        "pass",
        "pass",
        "not_applicable",
        "not_applicable",
        "pass",
    ]
    assert found["stability"].value is not None and found["stability"].value > 0.0


def test_pure_b_liquid_above_saturation_fails_stability() -> None:
    """The mutation: pure B claimed `LIQUID` at T_sat(P_r) + 1 K; `VAPOR` is the witness."""
    found = _judge(T_SAT_B + 1.0, "LIQUID")
    print(f"\npure B LIQUID at 361 K: {found['stability'].reason}")
    assert found["stability"].result == "fail"
    assert found["stability"].reason.startswith("witness VAPOR (tm* = -")
    assert {row for row in ROWS if found[row].result == "fail"} == {"stability"}
