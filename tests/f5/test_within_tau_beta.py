"""X08-WO2d (part c2): a witness below τ_β closes the attempt as `stable` with reason
`within_tau_beta` (`docs/derivations/F6-X08-round3-rulings.md` item 2, acceptance c2-ii).

The face is the decanter's aqueous outlet (X08-WO2-F2), `cubic.pr-v1` on W, H. At 200 K and
101325 Pa the test stages the H-rich witness from `near_pure[H]` with tm* -8.2e22 at the case's
n_H 8.12e-17 mol/s; its slot, solved at TP, is dropped by τ_β (β 8.1e-17 < τ_β n), and before
c2 the stage-wise loop re-staged it until its iteration limit. c2-ii: below τ_β the point closes
on the aqueous slot alone (n = z bitwise), `pass` with reason `within_tau_beta`, claim `local`,
`tm_min` the witness's tm*; at n_H 1e-10 the H-rich slot holds and the point has two phases.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path
from typing import Final

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))

from compose_support import SUBSTREAM, method  # noqa: E402
from material_support import ELEMENTAL  # noqa: E402
from test_x08_lock import x08_lock  # noqa: E402

from openflowsheet.methods.native import NativeProvider, compose_method  # noqa: E402
from openflowsheet.phase.multiphase import FaceFlash, flash_face  # noqa: E402
from openflowsheet.phase.stability import (  # noqa: E402
    CLAIM_LOCAL,
    LOCAL_LIMITATION,
    TangentPlaneReport,
    Witness,
    within_tau_beta,
)
from openflowsheet.verify.phase_report import REASONS  # noqa: E402

CUBIC: Final = "cubic.pr-v1"
P_ATM: Final = 101325.0
#: the decanter case's heavy outlet (X08-WO2-F2): water amount, and the trace H it carries
N_W: Final = 36.05321583181188
N_H_CASE: Final = 8.124624488318845e-17
#: c2-ii: the witness's tm* at 200 K and the case's n_H (X08-WO2-F2's -8.2e22)
TM_CASE: Final = -8.20401129984443e22


def _tp(t: float, n_h: float) -> FaceFlash:
    provider = compose_method(method(CUBIC), x08_lock(("W", "H")), SUBSTREAM, convention=ELEMENTAL)
    assert isinstance(provider, NativeProvider)
    face = provider.face
    return flash_face(face, (N_W, n_h), "TP", P_ATM, t, face.molar_masses, keys=provider.keys)


def test_within_tau_beta_converts_the_report() -> None:
    """`within_tau_beta` turns a `fail` into the `pass` it closes on: reason, claim, limitation
    and witness change; every other field, `tm_min` included, stays as tested."""
    witness = Witness((0.0, 1.0), -2.0, "near_pure[H]", "FLUID", 0)
    tested = TangentPlaneReport(
        result="fail",
        claim_level=None,
        witness=witness,
        trial_set="F5-trials-v1",
        reason="witness",
        near_threshold=False,
        tm_min=-2.0,
        limitation=None,
        trials=(),
        solids=(),
        minima=(),
        iota=-2.0,
        lambda_min=0.5,
        c3=None,
        records=("WILSON_SKIPPED",),
    )
    closed = within_tau_beta(tested)
    assert closed == replace(
        tested,
        result="pass",
        reason="within_tau_beta",
        witness=None,
        claim_level=CLAIM_LOCAL,
        limitation=LOCAL_LIMITATION,
    )
    assert closed.tm_min == -2.0
    assert "within_tau_beta" in REASONS["stable"]


@pytest.mark.parametrize("n_h", [N_H_CASE, 3e-11])
def test_c2_ii_tp_below_tau_beta(n_h: float) -> None:
    """c2-ii: at 200 K the H-rich witness's slot is dropped by τ_β; the point is one FLUID with
    n = z bitwise, `pass` with reason `within_tau_beta`, and the record names FLUID.2 from
    `near_pure[H]` (before c2 the stage-wise flash did not settle)."""
    found = _tp(200.0, n_h)
    assert [(s.phase.render(), s.model, s.n) for s in found.slots] == [
        ("FLUID", "FLUID", (N_W, n_h))
    ]
    report = found.stability
    assert (report.result, report.reason, report.claim_level) == (
        "pass",
        "within_tau_beta",
        CLAIM_LOCAL,
    )
    assert report.witness is None
    assert report.limitation == LOCAL_LIMITATION
    closing = [r for r in found.records if r.startswith("stable_within_tau_beta(")]
    assert len(closing) == 1, found.records
    assert closing[0].startswith(
        f"stable_within_tau_beta(point, FLUID.2: near_pure[H], tm* {report.tm_min!r}, "
    ), closing
    assert "removed FLUID.2: beta " in " ".join(found.records)


def test_c2_ii_tm_min_is_the_witness_tm() -> None:
    """c2-ii: at the case's n_H the report keeps the witness's tm* (X08-WO2-F2: -8.2e22)."""
    assert _tp(200.0, N_H_CASE).stability.tm_min == TM_CASE


def test_c2_ii_two_phases_above_tau_beta() -> None:
    """c2-ii: at n_H = 1e-10 the H-rich slot holds: two FLUID slots, the organic (H-rich) one
    carrying n_H within 1e-9 relative of 1e-10, and the test is a plain `stable`."""
    found = _tp(200.0, 1e-10)
    assert [(s.phase.render(), s.model) for s in found.slots] == [
        ("FLUID", "FLUID"),
        ("FLUID.2", "FLUID"),
    ]
    organic = max(found.slots, key=lambda s: s.n[1] / sum(s.n))
    assert abs(organic.n[1] - 1e-10) <= 1e-9 * 1e-10, organic.n
    assert found.stability.reason == "stable"
    assert not any(r.startswith("stable_within_tau_beta(") for r in found.records)
