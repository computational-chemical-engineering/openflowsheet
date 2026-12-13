"""F5-W4a: the verifier's `phase_check` at C > 1 (ADR 0064 D7; Q5.R3, Q5.R4, Q5.A3).

The points are the solver's (`phase.multiphase.flash_face`, `phase.stability.tangent_plane`) on
X08's test-only faces (`x08_methods`); the verifier sees each through the provider shape
`phase_check` reads (components, description, a fresh `face`) and the state through each slot's
component amounts (`PhasePoint.compositions`). MG-NP (z_A = 1e-7, PH) carries the mutations
(DECISION F5-W4a-4): a component amount moved between phases fails `equilibrium`, a phase total
scaled by 1 + 1e-6 fails `balance`, a negative amount with the balance kept fails `amounts`. The
witness recheck (Q5.A3) runs on MG's unstable liquid feed F2; the π = 3 point is MG-VLLE.
"""

from __future__ import annotations

import dataclasses
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import x08_methods as xm  # noqa: E402
from test_flash_cgt1 import MG_BOX, VALUES, _f, _mg_vlle  # noqa: E402

from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.phase.multiphase import FaceFlash, flash_face  # noqa: E402
from openflowsheet.phase.stability import ActivePhase, tangent_plane  # noqa: E402
from openflowsheet.verify import CheckResult  # noqa: E402
from openflowsheet.verify.phase_check import (  # noqa: E402
    LOCAL_LIMITATION,
    PhasePoint,
    phase_check,
)
from openflowsheet.verify.phase_report import (  # noqa: E402
    PhaseStabilityEntry,
    PointPhaseReport,
    StabilityWitness,
)

MG_MODELS = ("VAPOR", "LIQUID")


def _method(face: Any) -> Any:
    """`face` (a fresh one) seen through the provider shape `phase_check` reads."""
    return SimpleNamespace(
        face=face,
        describe=lambda: SimpleNamespace(components=face.components, data_sha256=""),
        describe_method=lambda: SimpleNamespace(
            fluid_model=face.fluid_model,
            phase_models=tuple(SimpleNamespace(phase=p) for p in face.phase_models),
            shifts={},
            entropy_shifts={},
        ),
    )


def _entry(name: str, labels: tuple[str, ...], stability: PhaseStabilityEntry) -> PointPhaseReport:
    return PointPhaseReport(name, "+".join(labels), labels, (), stability)


def _stable(claim: str) -> PhaseStabilityEntry:
    return PhaseStabilityEntry("stable", claim, None, "", "stable", False, None)


def _judge(face: Any, point: PhasePoint, entry: PointPhaseReport) -> dict[str, CheckResult]:
    checks = phase_check(_method(face), point, entry, EvaluationContext("x08", ""))
    return {check.id.rsplit(".", 1)[1]: check for check in checks}


def _failed(found: dict[str, CheckResult]) -> set[str]:
    return {name for name, check in found.items() if check.result not in ("pass", "not_applicable")}


def _flash_point(
    name: str, found: FaceFlash, z: tuple[float, ...], flow: float
) -> tuple[PhasePoint, PointPhaseReport]:
    labels = tuple(slot.phase.render() for slot in found.slots)
    point = PhasePoint(
        name,
        z,
        found.temperature,
        found.pressure,
        tuple((label, sum(slot.n)) for label, slot in zip(labels, found.slots, strict=True)),
        ("h", flow),
        1e-5 + 1e-8 * abs(flow),
        compositions=tuple(slot.n for slot in found.slots),
    )
    assert found.stability.result == "pass"
    return point, _entry(name, labels, _stable(str(found.stability.claim_level)))


@pytest.fixture(scope="module")
def near_pure() -> tuple[PhasePoint, PointPhaseReport]:
    z = (_f("MG_NEARPURE", "zA"), 1.0 - _f("MG_NEARPURE", "zA"))
    mass = sum(a * m for a, m in zip(z, xm.MG_M, strict=True))
    flow = _f("MG_NEARPURE", "h_mass") * mass
    found = flash_face(xm.mg(), z, "PH", _f("MG_NEARPURE", "P"), flow, xm.MG_M, t_box=MG_BOX)
    return _flash_point("mg-np", found, z, flow)


def _moved(point: PhasePoint, moves: dict[tuple[int, int], float]) -> PhasePoint:
    """`point` with amount `moves[(p, i)]` added to phase p's component i, the phases' totals
    following their component amounts."""
    compositions = [list(x) for x in point.compositions]
    for (p, i), delta in moves.items():
        compositions[p][i] += delta
    phases = tuple(
        (label, sum(x)) for (label, _), x in zip(point.phases, compositions, strict=True)
    )
    return dataclasses.replace(
        point, phases=phases, compositions=tuple(tuple(x) for x in compositions)
    )


def test_the_control_passes(near_pure: Any) -> None:
    point, entry = near_pure
    found = _judge(xm.mg(), point, entry)
    assert [c.result for c in found.values()] == ["pass"] * 6
    assert found["stability"].reason == LOCAL_LIMITATION


def test_an_amount_moved_between_phases_fails_equilibrium(near_pure: Any) -> None:
    """1e-10 mol/s of A from the vapour to the liquid, every component total kept."""
    point, entry = near_pure
    found = _judge(xm.mg(), _moved(point, {(0, 0): -1e-10, (1, 0): 1e-10}), entry)
    print(f"\nmoved A: equilibrium {found['equilibrium'].value!r}, spec {found['spec'].value!r}")
    assert _failed(found) == {"equilibrium"}


def test_a_scaled_phase_total_fails_balance(near_pure: Any) -> None:
    """The vapour's total × (1 + 1e-6), its component amounts kept (DECISION F5-W4a-4)."""
    point, entry = near_pure
    (vapour, n_v), liquid = point.phases
    scaled = dataclasses.replace(point, phases=((vapour, n_v * (1 + 1e-6)), liquid))
    found = _judge(xm.mg(), scaled, entry)
    print(
        f"\nscaled total: balance {found['balance'].value!r} (tol {found['balance'].tolerance!r})"
    )
    assert _failed(found) == {"balance"}
    # the vapour's component amounts scaled with it: balance and spec, as at C = 1
    both = _moved(point, {(0, i): a * 1e-6 for i, a in enumerate(point.compositions[0])})
    assert _failed(_judge(xm.mg(), both, entry)) == {"balance", "spec"}


def test_a_negative_amount_fails_amounts(near_pure: Any) -> None:
    """The liquid's A made negative by moving it (and 1e-15 more) to the vapour, the same amount
    of B the other way: every component total and phase total kept. The lever rule moves x_B in
    both phases by ~1e-8, so `equilibrium` fails with it (DECISION F5-W4a-4)."""
    point, entry = near_pure
    a = point.compositions[1][0] + 1e-15
    found = _judge(xm.mg(), _moved(point, {(1, 0): -a, (0, 0): a, (0, 1): -a, (1, 1): a}), entry)
    print(
        f"\nnegative: amounts {found['amounts'].value!r}, balance {found['balance'].value!r}, "
        f"equilibrium {found['equilibrium'].value!r}, spec {found['spec'].value!r}"
    )
    assert _failed(found) == {"amounts", "equilibrium"}


def test_a_witness_is_rechecked() -> None:
    """Q5.A3 on MG's feed F2 (an unstable liquid, C = 2, TP): the solver's witness is reproduced
    within 1e-12 and fails the row (the point is unstable); one W component perturbed so that
    tm* > 0 is not reproduced."""
    feed = next(f for f in VALUES["MG_FEEDS"] if f["id"] == "F2_liquid_splits")
    z_a, t, p = float(feed["zA"]), float(feed["T"]), float(feed["P"])
    z = (z_a, 1.0 - z_a)
    report = tangent_plane(xm.mg(), t, p, [ActivePhase("LIQUID", z)], MG_MODELS)
    witness = report.witness
    assert report.result == "fail" and witness is not None
    point = PhasePoint("mg-f2", z, t, p, (("LIQUID", 1.0),), compositions=(z,))

    def judged(w: tuple[float, ...]) -> dict[str, CheckResult]:
        stated = StabilityWitness(w, witness.tm, witness.model)
        entry = PhaseStabilityEntry(
            "witness", str(report.claim_level), stated, "", "witness", False, witness.tm
        )
        return _judge(xm.mg(), point, _entry("mg-f2", ("LIQUID",), entry))

    control = judged(tuple(witness.w))
    row = control["stability"]
    print(f"\nwitness: tm* {row.value!r} against {witness.tm!r}")
    assert _failed(control) == {"stability"} and "reproduced" in row.reason
    assert "not reproduced" not in row.reason
    assert row.value is not None and abs(row.value - witness.tm) <= 1e-12
    for factor in (10.0, 0.1, 100.0, 0.01):
        bad = judged((witness.w[0] * factor, witness.w[1]))["stability"]
        if bad.value is not None and bad.value > 0.0:
            break
    print(f"perturbed witness: tm* {bad.value!r}")
    assert bad.result == "fail" and "not reproduced" in bad.reason


def test_the_claim_level(near_pure: Any) -> None:
    """Q5.R4: `exact` at C > 1 only with composition-free K. MG's `exact` fails; SYN-001's
    `exact` is judged by its closed forms: the stable liquid at 330 K passes, the boiling one at
    380 K claimed stable fails."""
    point, entry = near_pure
    exact = dataclasses.replace(entry, phase_stability=_stable("exact"))
    assert _failed(_judge(xm.mg(), point, exact)) == {"stability"}
    z = (1 / 3, 1 / 3, 1 / 3)
    for t, verdict in ((330.0, "pass"), (380.0, "fail")):
        syn = PhasePoint("syn", z, t, 1e5, (("LIQUID", 1.0),), compositions=(z,))
        found = _judge(xm.syn001(), syn, _entry("syn", ("LIQUID",), _stable("exact")))
        print(f"\nSYN-001 {t} K: stability {found['stability'].result} {found['stability'].reason}")
        assert found["stability"].result == verdict
        assert _failed(found) == (set() if verdict == "pass" else {"stability"})


@pytest.mark.parametrize("which", ["third", "two_thirds"])
def test_a_three_phase_point_passes(which: str) -> None:
    """MG-VLLE (π = 3: VAPOR, LIQUID, LIQUID.2) at PH: the six rows pass."""
    found = _mg_vlle(which)
    flow = _f("MG_VLLE", "points", which, "h_mass") * _f("MG_VLLE", "M_feed")
    point, entry = _flash_point(f"mg-vlle-{which}", found, (0.5, 0.5), flow)
    assert len(point.phases) == 3
    rows = _judge(xm.mg(), point, entry)
    print(
        f"\nMG-VLLE {which}: equilibrium {rows['equilibrium'].value!r}, spec "
        f"{rows['spec'].value!r}, stability {rows['stability'].value!r}"
    )
    assert [c.result for c in rows.values()] == ["pass"] * 6, rows


def test_without_compositions_the_rows_are_unsupported(near_pure: Any) -> None:
    point, entry = near_pure
    found = _judge(xm.mg(), dataclasses.replace(point, compositions=()), entry)
    assert {c.result for c in found.values()} == {"unsupported"}
    assert "per-phase compositions" in found["balance"].reason
