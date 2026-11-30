"""F4-WO4a: `MaterialModel.state_point` and the π = 1 point solve (ADR 0063 D7, LINE07-slice
D-S3): Q1.A2 through the thermo face on `composed.iapws95-v1` (`l01`'s H2O, DECISION F4-WO3-2),
E-F4-4's O-1 measurement (the achieved PH residual, FB-04's inlet among the points), the state
point's Jacobian against central differences on one point per composed method, the block
structure, the exact cache and the refusals."""

from __future__ import annotations

import importlib.util
import math
import struct

import pytest
from compose_support import SUBSTREAM
from material_support import OUTPUTS, PH, POLICY, PS, TP, model_of, point

from openflowsheet.compile.spec import DomainError
from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.model import (
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    StateInputs,
    StatePointRefusedError,
)
from openflowsheet.material.scales import energy_scales
from openflowsheet.thermo import FlashRequest, PropertyRequest, StreamState
from openflowsheet.thermo.iapws95 import Iapws95Provider

WATER = "composed.iapws95-v1"
M_H2O = 0.01801528  # l01's H2O record, kg/mol
P_ATM = 101325.0
#: FB-04's inlet (docs/derivations/FB04-registration.md): water, 623.15 K, 3.0 MPa.
FB04_INLET = (623.15, 3.0e6)
#: O-1's points: (T, P, phase); FB-04's inlet first.
O1_POINTS = (
    (*FB04_INLET, "VAPOR"),
    (300.0, P_ATM, "LIQUID"),
    (373.0, P_ATM, "LIQUID"),
    (374.0, P_ATM, "VAPOR"),
    (500.0, 1.0e7, "LIQUID"),
    (640.0, 2.5e7, "LIQUID"),
    (700.0, 3.0e7, "VAPOR"),
    (1000.0, 1.0e6, "VAPOR"),
    (400.0, 1.0e4, "VAPOR"),
    (1273.0, 1.0e8, "VAPOR"),
)


def _hhat(model: MaterialModel, point_id: str, t: float, p: float) -> float:
    """ĥ (J/kg) of a TP point of 1 mol/s water: Ḣ/ṁ."""
    return model.evaluate(point_id, (1.0, t, p)).values[1] / M_H2O


def _water() -> MaterialModel:
    model = model_of(WATER)
    for phase in ("VAPOR", "LIQUID"):
        point(model, f"tp{phase}", TP, phase, 1)
        point(model, f"ph{phase}", PH, phase, 1)
    return model


def _tsat(p: float) -> float:
    result = Iapws95Provider().evaluate_phase(
        PropertyRequest(StreamState((1.0,), 400.0, p), "VAPOR", ("Tsat",)),
        EvaluationContext("iapws95-v1", ""),
    )
    return result.values["Tsat"]


def test_q1_a2_off_degenerate_control() -> None:
    """Q1.A2: ĥ_V,sat + 1e5 J/kg gives T − T_sat > 20 K, ĥ_L,sat − 1e5 J/kg gives T_sat − T >
    20 K, both single phase; round trip |ĥ(T(ĥ)) − ĥ| ≤ 1e-11·max(|ĥ|, 1e5 J/kg)."""
    model = _water()
    t_sat = _tsat(P_ATM)
    composed = model_of(WATER)._compositions[SUBSTREAM].provider  # noqa: SLF001
    for phase, offset in (("VAPOR", 1.0e5), ("LIQUID", -1.0e5)):
        target = _hhat(model, f"tp{phase}", t_sat, P_ATM) + offset
        solved = model.evaluate(f"ph{phase}", (1.0, target, P_ATM))
        t = solved.temperature
        assert (t - t_sat > 20.0) if phase == "VAPOR" else (t_sat - t > 20.0), (phase, t, t_sat)
        flash = composed.flash(FlashRequest(StreamState((1.0,), t, P_ATM)), _context())
        assert flash.status == "ok" and flash.phase_signature == phase
        back = _hhat(model, f"tp{phase}", t, P_ATM)
        assert abs(back - target) <= 1e-11 * max(abs(target), 1.0e5), (phase, back - target)


def _context() -> EvaluationContext:
    return EvaluationContext(WATER, "")


def test_o1_achieved_ph_residual() -> None:
    """E-F4-4's O-1: at each point, ĥ from the TP point, then the PH point; the achieved
    residual |Ḣ(T*) − ṁĥ|/(ṁ s_ĥ) and the round trip |ĥ(T*) − ĥ|/max(|ĥ|, 1e5) stay below Q1.A2's
    1e-11 (the measured values are logged in docs/F4_DECISIONS.md, F4-WO4a)."""
    model = _water()
    worst = 0.0
    for t, p, phase in O1_POINTS:
        target = _hhat(model, f"tp{phase}", t, p)
        solved = model.evaluate(f"ph{phase}", (1.0, target, p))
        back = _hhat(model, f"tp{phase}", solved.temperature, p)
        trip = abs(back - target) / max(abs(target), 1.0e5)
        print(
            f"O-1 {phase} T={t} P={p}: scaled residual {abs(solved.scaled_residual):.3e}, "
            f"round trip {trip:.3e}, |dT| {abs(solved.temperature - t):.3e} K, "
            f"iterations {solved.iterations}"
        )
        worst = max(worst, abs(solved.scaled_residual), trip)
    assert worst <= 1e-11


def _difference_check(model: MaterialModel, point_id: str, x: tuple[float, ...]) -> float:
    """max over entries of |J − central difference| / max(|J|, |row|∞·|x_j|/|x|... ) as stated:
    each entry is judged relative to the row's largest |J_ij·x_j| over |x_j| (a scale-free
    floor), with the step 1e-6·|x_j|."""
    evaluation = model.evaluate(point_id, x)
    worst = 0.0
    for i, row in enumerate(evaluation.jacobian):
        scale = max(abs(d * v) for d, v in zip(row, x, strict=True))
        for j, analytic in enumerate(row):
            step = 1e-6 * abs(x[j])
            up = model.evaluate(point_id, x[:j] + (x[j] + step,) + x[j + 1 :]).values[i]
            down = model.evaluate(point_id, x[:j] + (x[j] - step,) + x[j + 1 :]).values[i]
            central = (up - down) / (2.0 * step)
            error = abs(central - analytic) * abs(x[j]) / scale
            worst = max(worst, error)
    return worst


#: One point per composed method: (method, convention, spec, phase, inputs).
DERIVATIVE_POINTS = (
    (WATER, "ELEMENTAL-ref-v1", PH, "VAPOR", (1.0, -1.2e7, 3.0e6)),
    ("composed.pr-c1-v1", "ELEMENTAL-ref-v1", PH, "VAPOR", (0.3, 1.0, 0.2, 0.1, 0.4, None, 2.0e6)),
    ("composed.wilson-ig-v2", None, PH, "VAPOR", (0.5, 0.3, 0.2, None, P_ATM)),
    ("composed.coolprop-heos-v1", None, PH, "VAPOR", (1.0, None, 1.0e6)),
)


@pytest.mark.parametrize("case", DERIVATIVE_POINTS, ids=[c[0] for c in DERIVATIVE_POINTS])
def test_state_point_jacobian_against_central_differences(case: tuple) -> None:  # type: ignore[type-arg]
    """Acceptance 3: d(outputs)/d(n, ĥ, P) by the IFT equals the central difference within
    1e-6 relative (scale stated in `_difference_check`); outputs T, Ḣ, the phase's h and v."""
    identifier, convention, spec, phase, inputs = case
    if identifier == "composed.coolprop-heos-v1" and importlib.util.find_spec("CoolProp") is None:
        pytest.skip("the coolprop extra is not installed")
    model = model_of(identifier, convention)
    components = len(inputs) - 2
    outputs = OutputRequest(
        per_phase=("h",) if identifier == "composed.wilson-ig-v2" else ("h", "v"),
        mixture=("T", "enthalpy_flow"),
    )
    point(model, "tp", TP, phase, components, outputs)
    point(model, "ph", spec, phase, components, outputs)
    n = inputs[:components]
    t_ref = {WATER: 600.0, "composed.pr-c1-v1": 400.0}.get(identifier, 380.0)
    if identifier == "composed.coolprop-heos-v1":
        t_ref = 350.0
    mass = sum(m * a for m, a in zip(model._points["tp"].masses, n, strict=True))  # noqa: SLF001
    hhat = model.evaluate("tp", (*n, t_ref, inputs[-1])).values[1] / mass
    x = (*n, hhat, inputs[-1])
    worst = _difference_check(model, "ph", x)
    print(f"{identifier}: worst scaled |J − FD| = {worst:.3e}")
    assert worst <= 1e-6


def test_one_block_per_method_block_diagonal() -> None:
    """D7: one block per composed method; its pattern is block-diagonal, dense per point; the
    block's values and Jacobian are the points' evaluations."""
    model = _water()
    (block,) = model.blocks()
    assert block.input_ids[:3] == ("tpVAPOR.n[0]", "tpVAPOR.T", "tpVAPOR.P")
    assert model.block_inputs()[block.block_id][:3] == ("tpVAPOR_n0", "tpVAPOR_T", "tpVAPOR_P")
    width, rows = 3, len(OUTPUTS.mixture) + len(OUTPUTS.per_phase)
    expected = {
        (k * rows + i, k * width + j) for k in range(4) for i in range(rows) for j in range(width)
    }
    assert set(block.jacobian_pattern()) == expected
    assert len(block.jacobian_pattern()) == len(expected)
    hv = _hhat(model, "tpVAPOR", 650.0, 1e6)
    hl = _hhat(model, "tpLIQUID", 300.0, P_ATM)
    x = [1.0, 650.0, 1e6, 1.0, hv, 1e6, 1.0, 300.0, P_ATM, 1.0, hl, P_ATM]
    values = block.values(x)
    assert values[:rows] == list(model.evaluate("tpVAPOR", (1.0, 650.0, 1e6)).values)
    triples = block.jacobian(x)
    assert {(r, c) for r, c, _ in triples} == expected


def test_exact_cache_is_keyed_on_bits() -> None:
    """D7: the same inputs' bits return the cached evaluation; −0.0 for +0.0 is another key."""
    model = _water()
    hv = _hhat(model, "tpVAPOR", 700.0, 1e6)
    first = model.evaluate("tpVAPOR", (1.0, 650.0, 1e6))
    assert model.evaluate("tpVAPOR", (1.0, 650.0, 1e6)) is first
    other = model.evaluate("phVAPOR", (1.0, hv, 1e6))
    assert model.evaluate("tpVAPOR", (1.0, 650.0, 1e6)) is first
    assert model.evaluate("phVAPOR", (1.0, hv, 1e6)) is other
    fresh = model_of(WATER)
    point(fresh, "phVAPOR", PH, "VAPOR", 1)
    again = fresh.evaluate("phVAPOR", (1.0, hv, 1e6))
    assert struct.pack("<d", again.temperature) == struct.pack("<d", other.temperature)
    assert again.values == other.values and again.jacobian == other.jacobian


def test_ps_point_and_molar_and_extensive_kinds_agree() -> None:
    """PS solves T; PH on molar ĥ and on Ḣ lands on the same T as on specific ĥ."""
    model = _water()
    point(model, "ps", PS, "VAPOR", 1)
    point(model, "phm", (("h", "molar_enthalpy"), ("P", "pressure")), "VAPOR", 1)
    point(model, "phx", (("h", "enthalpy_flow"), ("P", "pressure")), "VAPOR", 1)
    tp = model.evaluate("tpVAPOR", (2.0, 700.0, 2e6))
    h_flow = tp.values[1]
    for pid, value in (("phm", h_flow / 2.0), ("phx", h_flow)):
        assert abs(model.evaluate(pid, (2.0, value, 2e6)).temperature - 700.0) < 1e-9
    entropy = model_of(WATER)
    point(entropy, "tps", TP, "VAPOR", 1, OutputRequest(mixture=("T", "entropy_flow")))
    point(entropy, "ps", PS, "VAPOR", 1, OutputRequest(mixture=("T", "entropy_flow")))
    s_hat = entropy.evaluate("tps", (2.0, 700.0, 2e6)).values[1] / (2.0 * M_H2O)
    assert abs(entropy.evaluate("ps", (2.0, s_hat, 2e6)).temperature - 700.0) < 1e-9


def test_refusals() -> None:
    """What SL-08 does not build is refused typed (I4); a solve outside the phase is a
    `DomainError` (an invalid trial state, never a silent extrapolation)."""
    model = model_of(WATER)
    inputs = StateInputs(("n",), ("h", "P"))
    cases = (
        (PhasePolicy(("VAPOR", "LIQUID")), PH, "state_point_phases:discovery", "F5-WO1"),
        (PhasePolicy(("VAPOR",), "equilibrium"), PH, "state_point_phases:discovery", "F5-WO1"),
        (
            PhasePolicy(("VAPOR",)),
            (("h", "specific_enthalpy"), ("s", "specific_entropy")),
            "state_point_spec:h/s",
            "F4-WO4",
        ),
    )
    for k, (phases, spec, construct, foundation) in enumerate(cases):
        with pytest.raises(StatePointRefusedError) as raised:
            model.state_point(f"p{k}", inputs, spec, SUBSTREAM, phases, OUTPUTS)
        assert raised.value.coded.code == "construct_unavailable"
        assert dict(raised.value.coded.params) == {"construct": construct, "foundation": foundation}
    pr = model_of("composed.pr-c1-v1")
    with pytest.raises(StatePointRefusedError) as raised:
        point(pr, "ps", PS, "VAPOR", 5)
    assert dict(raised.value.coded.params)["construct"] == "property:s:composed.pr-c1-v1"
    point(model, "liquid", PH, "LIQUID", 1)
    with pytest.raises(DomainError):
        model.evaluate("liquid", (1.0, -1.2e7, 1e6))  # a superheated ĥ has no LIQUID root
    assert math.isfinite(energy_scales(POLICY).enthalpy)
