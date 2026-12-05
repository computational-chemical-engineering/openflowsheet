"""F5-W2b: TV, PBETA, TBETA on the face; the binary PH at π = C + 1; the PH sweep; near-pure
(ADR 0064 D1, E-F5-10; registration X08 §6 A10 to A13, foundation rulings Q1.A3, Q1.A4).

All on X08's MG (`x08_methods.mg`) through `phase.multiphase.flash_face`; Ref is
`benchmarks/x08/reference.json`. X08.A13's verifier half (Q1.A7: no `temperature_degenerate`,
the verifier's independent PH split) is F5-W4's (DECISION F5-W2c-2): a strict xfail
`not_yet_built(F5-W4)` here, beside its solver half.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import x08_methods as xm  # noqa: E402
from test_flash_cgt1 import MG_BOX, TOL, _f, _mg_vlle, _rel  # noqa: E402

from openflowsheet.phase.multiphase import FaceFlash, flash_face, implicit_rows  # noqa: E402
from openflowsheet.phase.types import FlashRefusedError  # noqa: E402

#: X08.A10's feed (MG-PBETA, MG-TBETA, MG-TV): z_A = 0.1, n = 1 mol.
FEED: Final = (0.1, 0.9)
#: Q1.A3: one T at π = C + 1 (K); Q1.A3's enthalpy closure (relative).
SAME_T: Final = 1e-9
CLOSURE: Final = 1e-11
SWEEP_POINTS: Final = 200


def _y(slot_n: tuple[float, ...]) -> float:
    return slot_n[0] / sum(slot_n)


def _beta(result: FaceFlash, model: str) -> float:
    total = sum(sum(s.n) for s in result.slots)
    return sum(sum(s.n) for s in result.slots if s.model == model) / total


def _pbeta(poynting: bool = True) -> FaceFlash:
    return flash_face(
        xm.mg(poynting=poynting), FEED, "PBETA", _f("MG_PBETA", "P"), 0.0, xm.MG_M,
        phase="VAPOR", t_box=MG_BOX,
    )  # fmt: skip


def test_x08_a10_pbeta_bubble() -> None:
    """PBETA(VAPOR) β = 0 at 1.5e5 Pa: T and the incipient y_A within 1e-8 relative."""
    found = _pbeta()
    assert [s.model for s in found.slots] == ["LIQUID"]
    assert found.incipient is not None and found.incipient.phase.render() == "VAPOR"
    _rel(found.temperature, _f("MG_PBETA", "T"))
    _rel(_y(found.incipient.n), _f("MG_PBETA", "yA"))


def test_x08_a10_pbeta_poynting_mutation() -> None:
    """The mutation control: MG without the liquid's Poynting term gives the generator's
    T = 347.66421698080627 K, 1.9e-4 relative off the registered T (≈ 1.9e4 tolerances)."""
    found = _pbeta(poynting=False)
    _rel(found.temperature, _f("MG_PBETA", "mutation_T_without_poynting"))
    ref = _f("MG_PBETA", "T")
    assert abs(found.temperature - ref) > 1e4 * TOL * ref


def test_x08_a10_tbeta_dew() -> None:
    """TBETA(VAPOR) β = 1 at 370 K: P and the incipient liquid's x_A within 1e-8 relative."""
    found = flash_face(
        xm.mg(), FEED, "TBETA", None, 1.0, xm.MG_M, phase="VAPOR",
        temperature=_f("MG_TBETA", "T"),
    )  # fmt: skip
    assert [s.model for s in found.slots] == ["VAPOR"]
    assert found.incipient is not None and found.incipient.phase.render() == "LIQUID"
    _rel(found.pressure, _f("MG_TBETA", "P"))
    _rel(_y(found.incipient.n), _f("MG_TBETA", "xA"))


def test_x08_a10_tv() -> None:
    """TV at 365 K, V = 0.00830155668272007 m³ for 1 mol: P, x_A, y_A, β_V within 1e-8
    relative."""
    found = flash_face(
        xm.mg(), FEED, "TV", None, _f("MG_TV", "V"), xm.MG_M, temperature=_f("MG_TV", "T")
    )
    assert found.incipient is None
    by_model = {s.model: s for s in found.slots}
    assert sorted(by_model) == ["LIQUID", "VAPOR"]
    _rel(found.pressure, _f("MG_TV", "P"))
    _rel(_y(by_model["LIQUID"].n), _f("MG_TV", "xA"))
    _rel(_y(by_model["VAPOR"].n), _f("MG_TV", "yA"))
    _rel(_beta(found, "VAPOR"), _f("MG_TV", "beta_V"))


def test_x08_a10_implicit_rows_refused() -> None:
    """The new forms have no implicit rows yet: a typed refusal naming F5-W2c."""
    found = _pbeta()
    for form in ("TV", "PBETA", "TBETA"):
        with pytest.raises(FlashRefusedError) as refused:
            implicit_rows(
                xm.mg(), found.slots, np.asarray(FEED), found.pressure, found.temperature, form
            )
        assert refused.value.coded.code == "construct_unavailable"
        assert dict(refused.value.coded.params) == {
            "construct": f"implicit_rows:{form}",
            "foundation": "F5-W2c",
        }


def _enthalpy_closure(found: FaceFlash, target: float) -> float:
    """|Σ_p n_p h_p − H| / |H| (Σ_p ṁ_p ĥ_p = ṁĥ on a molar basis)."""
    face = xm.mg()
    total = 0.0
    for s in found.slots:
        values = face.evaluate(
            s.model, np.array([found.temperature]), np.array([found.pressure]), np.array([s.n])
        )
        total += sum(s.n) * float(values.h.value[s.root, 0])
    return abs(total - target) / abs(target)


def test_x08_a11_binary_ph_pi_c_plus_1() -> None:
    """Q1.A3 on X08.A3's two MG-VLLE points: one T within 1e-9 K, β_V differing by the
    registered 0.22607 (> 1e-3), Σ_p ṁ_p ĥ_p = ṁĥ within 1e-11 relative at each."""
    points = ("third", "two_thirds")
    found = {point: _mg_vlle(point) for point in points}
    for point in points:
        assert len(found[point].slots) == 3
        target = _f("MG_VLLE", "points", point, "h_mass") * _f("MG_VLLE", "M_feed")
        assert _enthalpy_closure(found[point], target) <= CLOSURE
    assert abs(found["third"].temperature - found["two_thirds"].temperature) <= SAME_T
    step = _beta(found["two_thirds"], "VAPOR") - _beta(found["third"], "VAPOR")
    ref = _f("MG_VLLE", "points", "two_thirds", "beta_V") - _f(
        "MG_VLLE", "points", "third", "beta_V"
    )
    assert step > 1e-3
    assert abs(step - ref) <= TOL, (step, ref)


def test_x08_a12_sweep_monotone() -> None:
    """Q1.A4: 200 PH points linear in ĥ over the registered range at MG-VLLE's (z, P), each a
    cold flash: T_{k+1} ≥ T_k − 1e-9 K, at least two consecutive T equal within 1e-9 K (the
    plateau; the generator claims ≥ 3 points), at least one step > 1 K."""
    mass = _f("MG_VLLE", "M_feed")
    start = _f("MG_VLLE", "sweep", "h_mass_start")
    end = _f("MG_VLLE", "sweep", "h_mass_end")
    face = xm.mg()
    temperatures = np.array(
        [
            flash_face(
                face, (0.5, 0.5), "PH", _f("MG_VLLE", "P"), float(h) * mass, xm.MG_M,
                t_box=MG_BOX,
            ).temperature
            for h in np.linspace(start, end, SWEEP_POINTS)
        ]
    )  # fmt: skip
    steps = np.diff(temperatures)
    assert float(steps.min()) >= -SAME_T
    assert int(np.count_nonzero(np.abs(steps) <= SAME_T)) >= 1
    assert float(steps.max()) > 1.0
    plateau = np.abs(temperatures - _f("MG_VLLE", "T3")) <= SAME_T
    assert int(np.count_nonzero(plateau)) >= 3


def test_x08_a13_near_pure_solver_half() -> None:
    """MG-NP (z_A = 1e-7, 1e5 Pa, ĥ = −61 175.03987097674 J/kg): T, β_V, x_A, y_A within 1e-8
    relative of Ref (X08.A13's solver half; the Q1.A7 verifier half: F5-W4, DECISION F5-W2c-2)."""
    z = (_f("MG_NEARPURE", "zA"), 1.0 - _f("MG_NEARPURE", "zA"))
    mass = sum(a * m for a, m in zip(z, xm.MG_M, strict=True))
    found = flash_face(
        xm.mg(), z, "PH", _f("MG_NEARPURE", "P"), _f("MG_NEARPURE", "h_mass") * mass, xm.MG_M,
        t_box=MG_BOX,
    )  # fmt: skip
    by_model = {s.model: s for s in found.slots}
    assert sorted(by_model) == ["LIQUID", "VAPOR"]
    _rel(found.temperature, _f("MG_NEARPURE", "T"))
    _rel(_beta(found, "VAPOR"), _f("MG_NEARPURE", "beta_V"))
    _rel(_y(by_model["LIQUID"].n), _f("MG_NEARPURE", "xA"))
    _rel(_y(by_model["VAPOR"].n), _f("MG_NEARPURE", "yA"))


@pytest.mark.xfail(
    strict=True,
    reason=(
        "not_yet_built(F5-W4): the verifier's independent split at C > 1 is phase_check at C > 1 "
        "(X08 §12 row 5); today a C = 2 point's six rows are `unsupported` (DECISION F5-W2c-2)"
    ),
)
def test_x08_a13_near_pure_verifier_half() -> None:
    """X08.A13's verifier half (Q1.A7 on MG-NP): the verifier's rows on the solver's answer report
    no `temperature_degenerate`, and its independent PH split (equilibrium, spec, stability)
    passes on the solver's split, with no substitution. MG is a face, not a composition: the
    verifier sees it through the provider shape `phase_check` reads (components, description)."""
    from types import SimpleNamespace

    from openflowsheet.compiled import EvaluationContext
    from openflowsheet.verify.phase_check import PhasePoint, phase_check
    from openflowsheet.verify.phase_report import PhaseStabilityEntry, PointPhaseReport

    face = xm.mg()
    z = (_f("MG_NEARPURE", "zA"), 1.0 - _f("MG_NEARPURE", "zA"))
    mass = sum(a * m for a, m in zip(z, xm.MG_M, strict=True))
    flow = _f("MG_NEARPURE", "h_mass") * mass
    found = flash_face(face, z, "PH", _f("MG_NEARPURE", "P"), flow, xm.MG_M, t_box=MG_BOX)
    method = SimpleNamespace(
        describe=lambda: SimpleNamespace(components=face.components, data_sha256=""),
        describe_method=lambda: SimpleNamespace(
            fluid_model=face.fluid_model,
            phase_models=tuple(SimpleNamespace(phase=p) for p in face.phase_models),
            shifts={},
            entropy_shifts={},
        ),
    )
    labels = tuple(slot.phase.render() for slot in found.slots)
    point = PhasePoint(
        "mg-np",
        z,
        found.temperature,
        _f("MG_NEARPURE", "P"),
        tuple((label, sum(slot.n)) for label, slot in zip(labels, found.slots, strict=True)),
        ("h", flow),
        1e-5 + 1e-8 * abs(flow),
    )
    entry = PointPhaseReport(
        "mg-np",
        "+".join(labels),
        labels,
        (),
        PhaseStabilityEntry("stable", "local", None, "", "stable", False, None),
    )
    checks = phase_check(method, point, entry, EvaluationContext("mg", ""))  # type: ignore[arg-type]
    assert not [c.id for c in checks if "temperature_degenerate" in (c.reason or "")]
    assert [c.result for c in checks] == ["pass"] * 6, [(c.id, c.result, c.reason) for c in checks]
