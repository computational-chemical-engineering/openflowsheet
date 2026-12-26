"""F6-SAT ruling 1 (ADR 0064 Amendment 11): a unit inlet on a phase boundary, SAT.A1 to A7, A10.

The documents are the ruling's own (`docs/derivations/scripts/f6_sat_probe.py`): TH-R1 from two
starts in two conventions, and its drum feeding a pump without the recycle on three methods. The
expectations are not the solver's: a drum's liquid at its own (T, P) is one liquid phase, and
SAT.A6's slope is the closed form -beta lambda^2 / (R T^2 c_p,L). SAT.A7 leaves out one item of the
rule at a time; the first two at a planted vapour fraction, since TH-R1's own amount at the landing
is round-off, whose sign differs between platforms. SAT.A8 is `tests/f5/test_recurrence.py`'s.
"""

from __future__ import annotations

import importlib
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [
    str(ROOT / part) for part in ("scripts", "docs/derivations/scripts", "tests", "tests/f4")
]

import f6_sat_probe as probe  # type: ignore[import-not-found]  # noqa: E402
from compose_support import SUBSTREAM  # noqa: E402
from material_support import model_of  # noqa: E402
from s07_coolprop_support import require_coolprop  # noqa: E402

import openflowsheet.material.model as mm  # noqa: E402
import openflowsheet.phase.contract as contract  # noqa: E402
import openflowsheet.verify.v2_certificate as vc  # noqa: E402

#: The package binds both names to its functions.
flash: Any = importlib.import_module("openflowsheet.phase.flash")
stability: Any = importlib.import_module("openflowsheet.phase.stability")

PATH: Final = ["LIQUID", "VAPOR+LIQUID", "LIQUID"]
TH_R1: Final = ("TH-R1 n1", "TH-R1 e1", "TH-R1 n2", "TH-R1 e2")
XP: Final = (("beta", "dimensionless"), ("P", "pressure"))


def _solved(document: Any, name: str = "") -> dict[str, Any]:
    found: dict[str, Any] = probe.solved(document)
    print(probe.line(name, found), found["failing"])
    return found


def _coolprop(name: str) -> None:
    if name.startswith("FP2"):
        require_coolprop()


@pytest.mark.parametrize("name", TH_R1)
def test_sat_a1_th_r1_from_both_starts_in_both_conventions(name: str) -> None:
    found = _solved(probe.th_r1_legs()[name], name)
    assert (found["outcome"], found["status"], found["sets"]) == ("CONVERGED", "VERIFIED", PATH)
    assert found["failing"] == []


@pytest.mark.parametrize("name", list(probe.CASES))
def test_sat_a3_a_drum_whose_liquid_is_pumped(name: str) -> None:
    _coolprop(name)
    found = _solved(probe.flash_pump(name), name)
    assert (found["outcome"], found["status"], found["sets"]) == ("CONVERGED", "VERIFIED", PATH)
    assert found["failing"] == []


@pytest.mark.parametrize("name", ["FP0", "FP0e", "FP1", "FP2", "FP2e"])
def test_sat_a4_the_outcome_does_not_follow_round_off(name: str) -> None:
    """The duty times 1 + k 1e-13, k = -4 to 4: 9 of 9 (FP1 since F6-SAT-F2)."""
    _coolprop(name)
    ends = [_solved(probe.flash_pump(name, ulp=k), f"{name} {k}") for k in range(-4, 5)]
    assert [(e["status"], e["sets"][-1]) for e in ends] == [("VERIFIED", "LIQUID")] * 9


@pytest.mark.parametrize("beta", [0.0, 1e-13])
def test_sat_a5_a_vapour_fraction_below_tau_beta_is_liquid(beta: float) -> None:
    document = probe.control(beta)
    run = probe.fe.run_std(document)
    checks = {c.id: c for c in run.certificate.checks}
    row = checks["phase_admissibility.P#in.stability"]
    assert run.certificate.verification_status == "VERIFIED"
    assert row.result == "pass" and row.near_threshold
    found = _solved(document, f"beta {beta}")
    assert found["sets"][-1] == "LIQUID"
    if beta:  # SAT.A6
        slope, _, _ = probe.slope()
        assert abs(found["stability"] / (-slope * beta) - 1.0) <= 0.05


@pytest.mark.parametrize("beta", [1e-11, 1e-6])
def test_sat_a5_a_real_vapour_fraction_at_a_pump_inlet_fails(beta: float) -> None:
    found = _solved(probe.control(beta), f"beta {beta}")
    assert (found["outcome"], found["status"]) == ("CONVERGED", "FAILED")
    assert found["sets"][-1] == "VAPOR+LIQUID"
    assert found["failing"] == ["phase_admissibility.P.inlet"]


def test_f2_a_work_of_the_wrong_sign_fails() -> None:
    """F6-SAT-F2's control: FP0's pump asked for half the drum's pressure has W < 0 far above the
    work row's tolerance."""
    document = probe.flash_pump("FP0")
    (pump,) = [i for i in document["instances"] if i["id"] == "P"]
    pump["parameters"]["p_spec"]["value"] = 1.0e5
    found = _solved(document, "FP0 down")
    assert found["x"]["P~W[work]"] < -1.0
    assert (found["outcome"], found["status"]) == ("CONVERGED", "FAILED")
    assert "bounds_and_domain.P.work" in found["failing"]


@pytest.mark.parametrize(
    ("work", "result", "near"),
    [(0.0, "pass", False), (-2.4e-11, "pass", True), (-1.0e-6, "pass", True)]
    + [(-2.0e-6, "fail", True), (-1.0, "fail", False), (1.0, "pass", False)],
)
def test_f2_the_sign_is_judged_at_the_work_rows_tolerance(
    monkeypatch: pytest.MonkeyPatch, work: float, result: str, near: bool
) -> None:
    """The row's tolerance is `residual.P.mch_work`'s, 1e-6 W; an excess inside it is flagged."""
    monkeypatch.setattr(vc._Verifier, "works", lambda self, unit: (work,))  # noqa: SLF001
    certificate = probe.fe.run_std(probe.flash_pump("FP0", duty=1000.0, drum=False)).certificate
    rows = {c.id: c for c in certificate.checks}
    row = rows["bounds_and_domain.P.work"]
    assert row.tolerance == rows["residual.P.mch_work"].tolerance == 1e-6
    assert (row.value, row.result, row.near_threshold) == (max(0.0, -work), result, near)


def _without_tie(patch: pytest.MonkeyPatch) -> None:
    patch.setattr(flash, "TAU_BETA", 0.0)
    patch.setattr(mm, "TAU_BETA", 0.0)


def _without_witness(patch: pytest.MonkeyPatch) -> None:
    patch.setattr(stability, "TAU_TM", 0.0)


def _without_recurrence(patch: pytest.MonkeyPatch) -> None:
    patch.setattr(contract, "WITHOUT_PROGRESS", "left out")


@pytest.mark.parametrize(
    ("leave_out", "document", "end"),
    [
        (
            _without_tie,
            lambda: probe.control(1e-13),
            ("CONVERGED", "FAILED", ["phase_admissibility.P.inlet"]),
        ),
        (_without_witness, lambda: probe.control(1e-13), ("ACTIVE_SET_CYCLING", None, None)),
        (_without_recurrence, probe.th_r1, ("ACTIVE_SET_CYCLING", None, None)),
    ],
    ids=["tie", "witness", "recurrence"],
)
def test_sat_a7_each_item_is_needed(
    monkeypatch: pytest.MonkeyPatch,
    leave_out: Callable[[pytest.MonkeyPatch], None],
    document: Callable[[], Any],
    end: tuple[str, str | None, list[str] | None],
) -> None:
    built = document()
    leave_out(monkeypatch)
    found = _solved(built, "ablation")
    outcome, status, failing = end
    if leave_out is _without_tie:
        assert found["sets"][-1] == "VAPOR+LIQUID"
    assert found["outcome"] == outcome and found["status"] != "VERIFIED"
    if status is not None:
        assert (found["status"], found["failing"]) == (status, failing)


@pytest.mark.parametrize("beta", [0.0, 1e-13, 1.0])
def test_sat_a10_a_beta_p_point_keeps_its_pair(beta: float) -> None:
    model = model_of("composed.iapws95-v1")
    model.state_point(
        "xp",
        mm.StateInputs((("n0",),), ("beta", "P")),
        XP,
        SUBSTREAM,
        mm.PhasePolicy("method", "equilibrium"),
        mm.OutputRequest(per_phase=("n",), mixture=("T",)),
    )
    inputs = (1.0, beta, 2.0e5)
    model.open("xp", inputs)
    assert model.signature("xp") == ("VAPOR", "LIQUID")
    assert model.evaluate("xp", inputs).amounts == pytest.approx((beta, 1.0 - beta), abs=1e-15)
