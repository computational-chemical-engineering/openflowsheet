"""W3 rulings §16 (HR1-3, W3-HR1-WO part B): the verifier reads a held root on its density branch.

Since §12 a core flash can hold 2 at a state with one root: equimolar CH4 + Ar on the M01 face
(`cubic.pr-v1`'s C1 records, `composed.pr-c1-v1`), PH to the largest root's h at 300 K, opens at
the 150 K box end on three roots (least Gibbs: index 2) and carries the integer to the one-root
answer (§12 rule 3), where `held_root` reads index 0, branch 2 (§16.1, probe p6).

- HR1.A5: `phase_check` at C > 1 gives the same `stability` row for roots (2,) and (0,), bitwise in
  result, reason and value, result `pass` (before HR1: `unsupported` against `pass`).
- HR1.A6: `audit_checks`' `audit.stability` row the same for roots (2,) and (0,), result `pass`.
- HR1.A7: ADR 0081 D6's `match` after `on_branches`: held 2 pairs with held 0 at the one-root state,
  held 1 (reads nothing) is unmatched, and held 0 against held 2 at a three-root state (NH3 300 K,
  10 Pa) is unmatched.
"""

from __future__ import annotations

import dataclasses
import sys
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "f4"))
sys.path.insert(0, str(ROOT / "tests" / "f5"))

from compose_support import legacy_lock  # noqa: E402
from test_phase_check_cgt1 import _entry, _method, _stable  # noqa: E402

from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.material.model import ClaimedSlot, ClaimedState  # noqa: E402
from openflowsheet.methods.cubic_pr import CubicPR, parameters_from_records  # noqa: E402
from openflowsheet.phase.multiphase import FaceFlash, flash_face  # noqa: E402
from openflowsheet.verify import CheckResult  # noqa: E402
from openflowsheet.verify.audit import match, on_branches  # noqa: E402
from openflowsheet.verify.phase_check import PhasePoint, audit_checks, phase_check  # noqa: E402

T_IN: Final = 300.0  # K, the largest root's h is taken here
PAIR: Final = ("CH4", "Ar")


@pytest.fixture(scope="module")
def face() -> CubicPR:
    lock = legacy_lock("composed.pr-c1-v1")
    return CubicPR(
        parameters_from_records([(i, lock.record(s)) for i, s in lock.components("mixed")])
    )


def _one_root_held_2(face: CubicPR, p: float) -> tuple[FaceFlash, tuple[float, ...], float]:
    """The core's PH answer for equimolar CH4 + Ar, asserted to hold 2 at one root (read 0)."""
    z = tuple(0.5 if c in PAIR else 0.0 for c in face.components)
    values = face.evaluate("FLUID", np.array([T_IN]), np.array([p]), np.array([z]))
    largest = int(np.count_nonzero(values.present[:, 0])) - 1
    h = float(values.h.value[largest, 0]) * sum(z)
    found = flash_face(face, list(z), "PH", p, h, face.molar_masses)
    (slot,) = found.slots
    x = np.array([slot.n], dtype=float) / sum(slot.n)
    at = face.evaluate(slot.model, np.array([found.temperature]), np.array([p]), x)
    assert (slot.root, int(np.count_nonzero(at.present[:, 0]))) == (2, 1)
    return found, z, h


def _point(found: FaceFlash, z: tuple[float, ...], h: float, root: int) -> PhasePoint:
    (slot,) = found.slots
    return PhasePoint(
        "hr1",
        z,
        found.temperature,
        found.pressure,
        ((slot.phase.render(), sum(slot.n)),),
        ("h", h),
        1e-5 + 1e-8 * abs(h),
        roots=(root,),
        compositions=(slot.n,),
    )


def _bits(check: CheckResult) -> tuple[str, str, str | None]:
    value = check.value
    return check.result, check.reason, None if value is None else float(value).hex()


def _stability(face: CubicPR, found: FaceFlash, z: Any, h: float, root: int) -> CheckResult:
    point = _point(found, z, h, root)
    (label,) = (label for label, _ in point.phases)
    entry = _entry("hr1", (label,), _stable(str(found.stability.claim_level)))
    checks = phase_check(_method(face), point, entry, EvaluationContext("x08", ""))
    (row,) = (c for c in checks if c.id.endswith(".stability"))
    return row


@pytest.mark.parametrize("p", [1e5, 1e6])
def test_hr1_a5_phase_check_reads_the_held_root_on_its_branch(face: CubicPR, p: float) -> None:
    found, z, h = _one_root_held_2(face, p)
    held, read = _stability(face, found, z, h, 2), _stability(face, found, z, h, 0)
    print(f"\nHR1.A5 {p!r} Pa: held 2 {_bits(held)}; read 0 {_bits(read)}")
    assert _bits(held) == _bits(read)
    assert held.result == "pass"


def test_hr1_a6_audit_stability_reads_the_held_root_on_its_branch(face: CubicPR) -> None:
    found, z, h = _one_root_held_2(face, 1e5)
    rows = [audit_checks(_method(face), _point(found, z, h, root))[0] for root in (2, 0)]
    print(f"\nHR1.A6: held 2 {_bits(rows[0])}; read 0 {_bits(rows[1])}")
    assert rows[0].id == "audit.stability.hr1"
    assert _bits(rows[0]) == _bits(rows[1])
    assert rows[0].result == "pass"


def _state(signature: tuple[str, ...], t: float, p: float, *slots: ClaimedSlot) -> ClaimedState:
    return ClaimedState(signature, t, p, slots)


def test_hr1_a7_matching_compares_read_branches(face: CubicPR) -> None:
    found, _, _ = _one_root_held_2(face, 1e5)
    (slot,) = found.slots
    signature = (slot.phase.render(),)
    t, p = found.temperature, found.pressure
    claim = _state(signature, t, p, ClaimedSlot(slot.model, 2, slot.n))
    fresh = _state(signature, t, p, ClaimedSlot(slot.model, 0, slot.n))
    assert match(fresh.slots, claim.slots) == ((), (0,), (0,))  # the stored integers differ
    mapped = on_branches(face, claim)
    assert match(on_branches(face, fresh).slots, mapped.slots) == (((0, 0),), (), ())
    absent = on_branches(
        face, dataclasses.replace(claim, slots=(ClaimedSlot(slot.model, 1, slot.n),))
    )
    assert absent.slots[0].root == -1
    assert match(on_branches(face, fresh).slots, absent.slots) == ((), (0,), (0,))
    # three roots (index = branch): held 0 and held 2 of one composition are different branches
    n = tuple(1.0 if c == "NH3" else 0.0 for c in face.components)
    values = face.evaluate("FLUID", np.array([300.0]), np.array([10.0]), np.array([n]))
    assert int(np.count_nonzero(values.present[:, 0])) == 3
    bottom = on_branches(face, _state(("FLUID",), 300.0, 10.0, ClaimedSlot("FLUID", 0, n)))
    top = on_branches(face, _state(("FLUID",), 300.0, 10.0, ClaimedSlot("FLUID", 2, n)))
    assert (bottom.slots[0].root, top.slots[0].root) == (0, 2)
    assert match(bottom.slots, top.slots) == ((), (0,), (0,))
    assert on_branches(None, claim) is claim
