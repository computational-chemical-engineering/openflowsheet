"""F5-WO2b-4: the verifier's `phase_check` on a delegated face (design note F5-WO2b 5.5, G7).

A delegating composed method has no `face`; `phase_check` reads it through
`methods.delegated_face` with the face's Q4.R8 supports (pr-c1's LIQUID holds NH3 only). The
points are the solver's (`phase.flash.delegated_flash`) at G4's states: pr-c1 at 240 K, 5e5 Pa,
z_light 1e-5 (TP); wilson-ig-v2 at 350 K, 1e5 Pa, z (0.3, 0.3, 0.4) (TP, and PH at that TP
point's H). G7's four mutations each fail their row; unmutated, the six rows pass.

- pr-c1 LIQUID's light H set to 1e-30: outside the liquid's support, so `amounts` (tolerance
  exactly 0.0);
- pr-c1 VAPOR's NH3 x (1 + 1e-6): `equilibrium`;
- wilson VAPOR's CH3OH moved entirely to the liquid (z_CH3OH > 0, the balance kept):
  `equilibrium`, value inf;
- wilson PH: beta + 1e-6 with each phase's composition kept and the point's amounts following
  the phases (DECISION F5-WO2b4-2): `spec` alone, as at C = 1.
"""

from __future__ import annotations

import dataclasses
import math
import sys
from pathlib import Path
from typing import Any, Final

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from compose_support import composed  # noqa: E402

from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.material.state import EvaluationState  # noqa: E402
from openflowsheet.methods.compose import ComposedProvider  # noqa: E402
from openflowsheet.methods.delegated_face import DelegatedProvider, delegated_face  # noqa: E402
from openflowsheet.phase.flash import delegated_flash  # noqa: E402
from openflowsheet.phase.multiphase import FaceFlash  # noqa: E402
from openflowsheet.phase.types import FlashBasis  # noqa: E402
from openflowsheet.thermo import PropertyRequest  # noqa: E402
from openflowsheet.verify import CheckResult  # noqa: E402
from openflowsheet.verify.phase_check import LOCAL_LIMITATION, PhasePoint, phase_check  # noqa: E402
from openflowsheet.verify.phase_report import PhaseStabilityEntry, PointPhaseReport  # noqa: E402

TP: Final = (("T", "temperature"), ("P", "pressure"))
PH: Final = (("h", "enthalpy_flow"), ("P", "pressure"))
WILSON: Final = "composed.wilson-ig-v2"
PR_C1: Final = "composed.pr-c1-v1"
#: G4's states (design note section 7): (z, T, P, molar masses).
STATES: Final = {
    WILSON: ((0.3, 0.3, 0.4), 350.0, 1e5, (0.03204, 0.04607, 0.018015)),
    PR_C1: ((1e-5, 1e-5, 1 - 4e-5, 1e-5, 1e-5), 240.0, 5e5, (0.002, 0.028, 0.017, 0.04, 0.016)),
}
ROWS: Final = ("signature", "amounts", "balance", "equilibrium", "spec", "stability")


def _context(provider: ComposedProvider, identifier: str) -> EvaluationContext:
    return EvaluationContext(identifier, provider.describe().data_sha256)


def _flash(identifier: str, spec: Any, value: float) -> tuple[ComposedProvider, FaceFlash]:
    z, _, p, masses = STATES[identifier]
    provider = composed(identifier)
    face = delegated_face(provider)
    assert face is not None
    _, found = delegated_flash(
        (*z, value, p), spec, "method", DelegatedProvider(face), FlashBasis(masses)
    )
    assert found.stability.result == "pass"
    return provider, found


def _enthalpy(provider: ComposedProvider, identifier: str, found: FaceFlash) -> float:
    """Ḣ of the point `found` on the method's convention: Σ_p n_p h_p + Σ_c n_c Δ_c."""
    description = provider.describe_method()
    components = provider.describe().components
    total = 0.0
    for slot in found.slots:
        state = EvaluationState(slot.n, found.temperature, found.pressure)
        request = PropertyRequest(state, slot.model, ("h",), ("T", "P"))  # type: ignore[arg-type]
        result = provider.evaluate_phase(request, _context(provider, identifier))
        assert result.status == "ok", result.message
        total += sum(slot.n) * result.values["h"]
        for amount, c in zip(slot.n, components, strict=True):
            total += amount * description.shifts.get(c, 0.0)
    return total


def _point(
    name: str, found: FaceFlash, z: tuple[float, ...], spec: tuple[str, float] | None
) -> tuple[PhasePoint, PointPhaseReport]:
    labels = tuple(slot.phase.render() for slot in found.slots)
    point = PhasePoint(
        name,
        z,
        found.temperature,
        found.pressure,
        tuple((label, sum(slot.n)) for label, slot in zip(labels, found.slots, strict=True)),
        spec,
        None if spec is None else 1e-5 + 1e-8 * abs(spec[1]),
        compositions=tuple(slot.n for slot in found.slots),
    )
    stability = PhaseStabilityEntry(
        "stable", str(found.stability.claim_level), None, "", "stable", False, None
    )
    return point, PointPhaseReport(name, "+".join(labels), labels, (), stability)


@pytest.fixture(scope="module")
def prc1_tp() -> tuple[ComposedProvider, PhasePoint, PointPhaseReport]:
    z, t, _, _ = STATES[PR_C1]
    provider, found = _flash(PR_C1, TP, t)
    return provider, *_point("prc1-tp", found, z, None)


@pytest.fixture(scope="module")
def wilson_tp() -> tuple[ComposedProvider, PhasePoint, PointPhaseReport]:
    z, t, _, _ = STATES[WILSON]
    provider, found = _flash(WILSON, TP, t)
    return provider, *_point("wilson-tp", found, z, None)


@pytest.fixture(scope="module")
def wilson_ph() -> tuple[ComposedProvider, PhasePoint, PointPhaseReport]:
    z, t, _, _ = STATES[WILSON]
    provider, at_tp = _flash(WILSON, TP, t)
    flow = _enthalpy(provider, WILSON, at_tp)
    provider, found = _flash(WILSON, PH, flow)
    return provider, *_point("wilson-ph", found, z, ("h", flow))


def _judge(
    provider: ComposedProvider, identifier: str, point: PhasePoint, entry: PointPhaseReport
) -> dict[str, CheckResult]:
    assert getattr(provider, "face", None) is None  # read through the delegated face
    checks = phase_check(provider, point, entry, _context(provider, identifier))
    return {check.id.rsplit(".", 1)[1]: check for check in checks}


def _failed(found: dict[str, CheckResult]) -> set[str]:
    return {name for name, check in found.items() if check.result not in ("pass", "not_applicable")}


def _index(provider: ComposedProvider, component: str) -> int:
    return provider.describe().components.index(component)


def _slot(point: PhasePoint, family: str) -> int:
    return [label for label, _ in point.phases].index(family)


def _with(point: PhasePoint, compositions: list[list[float]]) -> PhasePoint:
    """`point` with these phase compositions, each phase's total following its amounts."""
    phases = tuple(
        (label, math.fsum(x)) for (label, _), x in zip(point.phases, compositions, strict=True)
    )
    return dataclasses.replace(
        point, phases=phases, compositions=tuple(tuple(x) for x in compositions)
    )


@pytest.mark.parametrize("which", ["prc1_tp", "wilson_tp", "wilson_ph"])
def test_the_unmutated_points_pass_all_six_rows(which: str, request: Any) -> None:
    provider, point, entry = request.getfixturevalue(which)
    identifier = PR_C1 if which.startswith("prc1") else WILSON
    found = _judge(provider, identifier, point, entry)
    assert tuple(found) == ROWS
    assert [label for label, _ in point.phases] == ["VAPOR", "LIQUID"]
    assert _failed(found) == set()
    assert found["amounts"].value == 0.0
    assert found["equilibrium"].result == "pass"
    assert (found["spec"].result == "pass") == (point.spec is not None)
    assert found["stability"].reason == LOCAL_LIMITATION


def test_prc1_liquid_holds_no_light(prc1_tp: Any) -> None:
    """The state's LIQUID lights are exactly +0.0 (pr-c1's support, Q4.R8)."""
    provider, point, _ = prc1_tp
    liquid = point.compositions[_slot(point, "LIQUID")]
    nh3 = _index(provider, "NH3")
    assert all(a == 0.0 and math.copysign(1.0, a) == 1.0 for i, a in enumerate(liquid) if i != nh3)


def test_g7_a_light_in_prc1_liquid_fails_amounts(prc1_tp: Any) -> None:
    """pr-c1 LIQUID's H at 1e-30: outside the support, |n| > 0.0 fails `amounts`."""
    provider, point, entry = prc1_tp
    compositions = [list(x) for x in point.compositions]
    compositions[_slot(point, "LIQUID")][_index(provider, "H2")] = 1e-30
    found = _judge(provider, PR_C1, _with(point, compositions), entry)
    print(f"\nlight 1e-30: failed {sorted(_failed(found))}, amounts {found['amounts'].value!r}")
    assert found["amounts"].result == "fail"
    assert found["amounts"].value == 1e-30
    assert found["amounts"].tolerance == 0.0
    # the delegate refuses a liquid holding a light (R-143): the rows that need its answer are
    # unsupported, not passed
    assert _failed(found) == {"amounts", "equilibrium", "spec", "stability"}
    for row in ("equilibrium", "spec", "stability"):
        assert found[row].result == "unsupported"
        assert "root_absent" in found[row].reason


def test_g7_vapour_nh3_scaled_fails_equilibrium(prc1_tp: Any) -> None:
    """pr-c1 VAPOR's NH3 x (1 + 1e-6): ln f_V,NH3 moves by about 1e-6 against the liquid's."""
    provider, point, entry = prc1_tp
    compositions = [list(x) for x in point.compositions]
    compositions[_slot(point, "VAPOR")][_index(provider, "NH3")] *= 1 + 1e-6
    found = _judge(provider, PR_C1, _with(point, compositions), entry)
    print(f"\nNH3 scaled: failed {sorted(_failed(found))}, eq {found['equilibrium'].value!r}")
    assert found["equilibrium"].result == "fail"
    # the liquid's NH3 now exceeds the vapour's fugacity: its trial is a witness as well
    assert _failed(found) == {"equilibrium", "stability"}


def test_g7_a_wilson_vapour_component_zeroed_fails_equilibrium(wilson_tp: Any) -> None:
    """wilson VAPOR's CH3OH (z = 0.3) moved to the liquid: n_V,CH3OH = 0.0 inside the vapour's
    support fails `equilibrium`, value inf; the balance holds."""
    provider, point, entry = wilson_tp
    compositions = [list(x) for x in point.compositions]
    i = _index(provider, "CH3OH")
    v, liquid = _slot(point, "VAPOR"), _slot(point, "LIQUID")
    compositions[liquid][i] += compositions[v][i]
    compositions[v][i] = 0.0
    found = _judge(provider, WILSON, _with(point, compositions), entry)
    print(f"\nCH3OH zeroed: failed {sorted(_failed(found))}, eq {found['equilibrium'].value!r}")
    assert found["equilibrium"].result == "fail"
    assert found["equilibrium"].value == math.inf
    assert found["balance"].result == "pass"
    assert _failed(found) == {"equilibrium", "stability"}


def test_g7_a_shifted_beta_at_a_ph_point_fails_spec(wilson_ph: Any) -> None:
    """beta + 1e-6 at the wilson PH point, each phase's composition kept and the point's amounts
    following the phases: only the enthalpy target can see it, so `spec` alone fails."""
    provider, point, entry = wilson_ph
    total = math.fsum(point.n)
    v, liquid = _slot(point, "VAPOR"), _slot(point, "LIQUID")
    delta = 1e-6 * total
    compositions = [list(x) for x in point.compositions]
    for p, sign in ((v, 1.0), (liquid, -1.0)):
        phase_total = math.fsum(point.compositions[p])
        compositions[p] = [a + sign * delta * a / phase_total for a in point.compositions[p]]
    n = tuple(math.fsum(x[i] for x in compositions) for i in range(len(point.n)))
    shifted = dataclasses.replace(_with(point, compositions), n=n)
    found = _judge(provider, WILSON, shifted, entry)
    print(f"\nbeta shifted: failed {sorted(_failed(found))}, spec {found['spec'].value!r}")
    assert _failed(found) == {"spec"}


def _heater_certificate(method_id: str, monkeypatch: pytest.MonkeyPatch) -> tuple[dict, list[Any]]:
    """The certificate of the matrix's heater case on `method_id`, and every OutputRequest the
    verifier's points asked for (ruling LINE07-F5-WO2b4-F2)."""
    from openflowsheet.application.v2_compiled_run import run_v2_compiled
    from openflowsheet.material.model import MaterialModel
    from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1

    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
    import coverage_matrix as cm

    requests: list[Any] = []
    original = MaterialModel.state_point

    def spy(self: Any, *args: Any, **kwargs: Any) -> Any:
        if str(args[0]).startswith("verify:"):  # the verifier's own points
            requests.append(args[-1])
        return original(self, *args, **kwargs)

    monkeypatch.setattr(MaterialModel, "state_point", spy)
    registry = cm._builtin_registry()
    (unit,) = [u for u in registry.descriptors(("unit_model",)) if u.id == "std.heater"]
    (method,) = [m for m in registry.descriptors(("property_method",)) if m.id == method_id]
    revision = cm.case_revision(unit, method, cm.load_bases()[method_id])
    found = run_v2_compiled(revision, cm._store(), F6_COMPILED_V1)
    return found.certificate.as_document(), requests


def test_a_prc1_heater_certificate_evaluates_its_phase_rows(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """pr-c1 has no `s`: its points ask for no entropy flow, so the phase rows are evaluated."""
    document, requests = _heater_certificate("composed.pr-c1-v1", monkeypatch)
    rows = [c for c in document["checks"] if c["id"].startswith("phase_admissibility.")]
    assert rows
    assert [c["result"] for c in rows if c["result"] == "unsupported"] == []
    assert {c["result"] for c in rows} <= {"pass", "dormant", "not_applicable"}
    # ADR 0081 D4 (WO-VS1-2): check (5) judges the claim; the verifier opens no point of its
    # own, so no request (before: each asked T and the enthalpy flow, no entropy flow)
    assert requests == []


def test_the_native_point_request_is_unchanged(monkeypatch: pytest.MonkeyPatch) -> None:
    """An iapws95 heater's verifier opens no point of its own (ADR 0081 D4, WO-VS1-2; before, it
    asked the full request, entropy flow included)."""
    document, requests = _heater_certificate("composed.iapws95-v1", monkeypatch)
    assert requests == []
    assert [c for c in document["checks"] if c["id"].startswith("phase_admissibility.")]
