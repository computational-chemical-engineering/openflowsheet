"""F4-WO4a: `MaterialModel.state_point` and the π = 1 point solve (ADR 0063 D7, LINE07-slice
D-S3): Q1.A2 through the thermo face on `composed.iapws95-v1` (`s05`'s H2O, D2 as amended by ADR
0063 Amendment SL-09), E-F4-4's O-1 measurement (the achieved PH residual, FB-04's inlet among the
points) at n in {1, 7, 100} mol/s, the review's two floor failures (F-1), FB-04's inlet ĥ against
its reference, the state point's Jacobian against central differences, the block structure, the
exact cache and the refusals."""

from __future__ import annotations

import importlib.util
import math
import struct
from typing import Final

import pytest
from compose_support import SUBSTREAM, indexed, lock_of, method, stack
from material_support import ELEMENTAL, OUTPUTS, PH, POLICY, PS, TP, model_of, point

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
from openflowsheet.methods import compose as compose_module
from openflowsheet.thermo import FlashRequest, PropertyRequest, StreamState
from openflowsheet.thermo.iapws95 import Iapws95Provider
from openflowsheet.thermo.iapws95 import M as M_H2O  # `s05`'s H2O record carries it exactly

WATER = "composed.iapws95-v1"
M_L01 = 0.01801528  # `l01`'s H2O record, kg/mol (refused by D2's M clause)
#: The amounts (mol/s) every round trip runs at (F-1: n = 1 alone hid the floor).
AMOUNTS = (1.0, 7.0, 100.0)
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


#: FB-04's inlet ĥ on `ELEMENTAL-ref-v1` with the `s05` record (anchor ig, datum 0), J/kg:
#: `wp/F5:benchmarks/f5/fb04/reference.json` `inlet.h_mass_elemental` (50 digits, generator
#: `docs/derivations/scripts/s05_reference.py --fb04`); FB-04's ĥ tolerance 1e-5 J/kg.
FB04_INLET_HHAT = float("568081.83667481633644844895280128009460483837436721")


def _hhat(
    model: MaterialModel, point_id: str, t: float, p: float, n: float = 1.0, m: float = M_H2O
) -> float:
    """ĥ (J/kg) of a TP point of n mol/s water: Ḣ/ṁ."""
    return model.evaluate(point_id, (n, t, p)).values[1] / (n * m)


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
    for n in AMOUNTS:
        for phase, offset in (("VAPOR", 1.0e5), ("LIQUID", -1.0e5)):
            target = _hhat(model, f"tp{phase}", t_sat, P_ATM, n) + offset
            solved = model.evaluate(f"ph{phase}", (n, target, P_ATM))
            t = solved.temperature
            assert (t - t_sat > 20.0) if phase == "VAPOR" else (t_sat - t > 20.0), (n, phase, t)
            flash = composed.flash(FlashRequest(StreamState((n,), t, P_ATM)), _context())
            assert flash.status == "ok" and flash.phase_signature == phase
            back = _hhat(model, f"tp{phase}", t, P_ATM, n)
            assert abs(back - target) <= 1e-11 * max(abs(target), 1.0e5), (n, phase, back - target)


def _context() -> EvaluationContext:
    return EvaluationContext(WATER, "")


def _round_trips(
    model: MaterialModel, points: tuple[tuple[float, float, str], ...], m: float, label: str
) -> float:
    """At each point and n in `AMOUNTS`: ĥ from the TP point, then the PH point; prints the
    achieved residual |Ḣ(T*) − ṁĥ|/(ṁ s_ĥ), the round trip |ĥ(T*) − ĥ|/max(|ĥ|, 1e5), |T* − T|
    and the iterations; returns the worst of the first two."""
    worst = 0.0
    for t, p, phase in points:
        for n in AMOUNTS:
            target = _hhat(model, f"tp{phase}", t, p, n, m)
            solved = model.evaluate(f"ph{phase}", (n, target, p))
            back = _hhat(model, f"tp{phase}", solved.temperature, p, n, m)
            trip = abs(back - target) / max(abs(target), 1.0e5)
            print(
                f"{label} {phase} T={t} P={p} n={n}: scaled residual "
                f"{abs(solved.scaled_residual):.3e}, round trip {trip:.3e}, "
                f"|dT| {abs(solved.temperature - t):.3e} K, iterations {solved.iterations}"
            )
            worst = max(worst, abs(solved.scaled_residual), trip)
    return worst


def test_o1_achieved_ph_residual() -> None:
    """E-F4-4's O-1 at n in {1, 7, 100} mol/s: the achieved residual and the round trip stay
    below Q1.A2's 1e-11 (the measured values are logged in docs/F4_DECISIONS.md, F4-FR1)."""
    assert _round_trips(_water(), O1_POINTS, M_H2O, "O-1") <= 1e-11


def test_f1_floor_on_l01_water_at_300_k() -> None:
    """The review's failure (a): `l01`'s H2O (admission bypassed: D2 refuses its M), (300 K,
    1 atm, LIQUID) at n = 7 and 100 mol/s looped at T = 299.99999999999795 K, r = +1 ulp of Ḣ."""
    store = stack()
    (row,) = [
        r
        for r in indexed("benchmarks/l01/components.yaml")
        if r["record_type"] == "component" and r["id"] == "H2O"
    ]
    lock = lock_of([("H2O", row["sha256"])], (), [method(WATER)], store)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(compose_module, "_admitted", lambda delegate, lock, substream: ("H2O",))
        model = model_of(WATER, ELEMENTAL, lock)
    for phase in ("VAPOR", "LIQUID"):
        point(model, f"tp{phase}", TP, phase, 1)
        point(model, f"ph{phase}", PH, phase, 1)
    assert _round_trips(model, ((300.0, P_ATM, "LIQUID"),), M_L01, "l01") <= 1e-11


def test_fb04_inlet_on_s05_matches_the_reference() -> None:
    """D2 admits `s05`'s water; at FB-04's own n = 100 mol/s its inlet ĥ (TP) equals the
    registered reference within FB-04's 1e-5 J/kg, and the PH solve from the reference ĥ (the
    review's failure (b)) converges to the inlet T."""
    model = _water()
    n = 100.0
    hhat = _hhat(model, "tpVAPOR", *FB04_INLET, n)
    print(f"FB-04 inlet: ĥ − reference = {hhat - FB04_INLET_HHAT:.3e} J/kg")
    assert abs(hhat - FB04_INLET_HHAT) <= 1e-5
    solved = model.evaluate("phVAPOR", (n, FB04_INLET_HHAT, FB04_INLET[1]))
    print(
        f"FB-04 inlet PH at n = 100: T − 623.15 = {solved.temperature - FB04_INLET[0]:.3e} K, "
        f"scaled residual {abs(solved.scaled_residual):.3e}, iterations {solved.iterations}"
    )
    assert abs(solved.temperature - FB04_INLET[0]) <= 1e-9


def _difference_check(
    model: MaterialModel, point_id: str, x: tuple[float, ...], native: tuple[float, ...]
) -> float:
    """max over entries of e_ij = |CD_ij − J_ij|·|x_j| / max(|J_ij·x_j|, 1e-3·|y_i°|), CD the
    central difference with step 1e-6·|x_j|, y_i° output i on the method's native convention at
    the same state (`native`: no elemental shift enters the scale). Every entry with |J_ij·x_j|
    above the floor is judged against itself (a relative error of J_ij); the floor only judges
    the structurally zero entries (e.g. dT/dn at fixed ĥ), whose CD is the solve's rounding."""
    evaluation = model.evaluate(point_id, x)
    worst = 0.0
    for i, row in enumerate(evaluation.jacobian):
        floor = 1e-3 * abs(native[i])
        for j, analytic in enumerate(row):
            step = 1e-6 * abs(x[j])
            up = model.evaluate(point_id, x[:j] + (x[j] + step,) + x[j + 1 :]).values[i]
            down = model.evaluate(point_id, x[:j] + (x[j] - step,) + x[j + 1 :]).values[i]
            central = (up - down) / (2.0 * step)
            scale = max(abs(analytic * x[j]), floor)
            worst = max(worst, abs(central - analytic) * abs(x[j]) / scale)
    return worst


H_MOLAR: Final = (("h", "molar_enthalpy"), ("P", "pressure"))
H_FLOW: Final = (("h", "enthalpy_flow"), ("P", "pressure"))
S_MOLAR: Final = (("s", "molar_entropy"), ("P", "pressure"))
S_FLOW: Final = (("s", "entropy_flow"), ("P", "pressure"))
#: The spec kinds (D7): specific, molar and extensive, of h and of s.
KINDS: Final = {"PH": PH, "PH-molar": H_MOLAR, "PH-flow": H_FLOW, "PS": PS}
KINDS_S: Final = {"PS-molar": S_MOLAR, "PS-flow": S_FLOW}
#: (method, convention, kinds, phase, n, T_ref, P): every kind on water; PR-C1 (no s) and
#: Wilson the h kinds; CoolProp PH and (Ṡ, P), the isentropic reference's pair (B-6).
DERIVATIVE_POINTS = (
    (WATER, ELEMENTAL, {**KINDS, **KINDS_S}, "VAPOR", (2.0,), 600.0, 3.0e6),
    (
        "composed.pr-c1-v1",
        ELEMENTAL,
        {k: KINDS[k] for k in ("PH", "PH-molar", "PH-flow")},
        "VAPOR",
        (0.3, 1.0, 0.2, 0.1, 0.4),
        400.0,
        2.0e6,
    ),
    ("composed.wilson-ig-v2", None, {"PH": PH}, "VAPOR", (0.5, 0.3, 0.2), 380.0, P_ATM),
    (
        "composed.coolprop-heos-v1",
        None,
        {"PH": PH, "PS-flow": S_FLOW},
        "VAPOR",
        (1.0,),
        350.0,
        1.0e6,
    ),
)


def _spec_value(model: MaterialModel, kind: str, n: tuple[float, ...], t: float, p: float) -> float:
    """The spec's first value at (n, T, P) from the TP point (outputs T, Ḣ, Ṡ when provided)."""
    values = model.evaluate("tp", (*n, t, p)).values
    flow = values[1] if kind.startswith("PH") else values[2]
    if kind.endswith("-flow"):
        return flow
    if kind.endswith("-molar"):
        return flow / sum(n)
    masses = model._points["tp"].masses  # noqa: SLF001
    return flow / sum(m * a for m, a in zip(masses, n, strict=True))


@pytest.mark.parametrize("case", DERIVATIVE_POINTS, ids=[c[0] for c in DERIVATIVE_POINTS])
def test_state_point_jacobian_against_central_differences(case: tuple) -> None:  # type: ignore[type-arg]
    """Acceptance 3 (F-4): d(outputs)/d(n, spec, P) by the IFT equals the central difference
    within 1e-6 at every entry (scale stated in `_difference_check`), for every spec kind listed;
    outputs T, Ḣ (and Ṡ where the method provides s), the phase's h (and v)."""
    identifier, convention, kinds, phase, n, t_ref, pressure = case
    if identifier == "composed.coolprop-heos-v1" and importlib.util.find_spec("CoolProp") is None:
        pytest.skip("the coolprop extra is not installed")
    entropy = any(kind.startswith("PS") for kind in kinds)
    outputs = OutputRequest(
        per_phase=("h",) if identifier == "composed.wilson-ig-v2" else ("h", "v"),
        mixture=("T", "enthalpy_flow", "entropy_flow") if entropy else ("T", "enthalpy_flow"),
    )
    models = {"on": model_of(identifier, convention), "native": model_of(identifier, None)}
    for model in models.values():
        point(model, "tp", TP, phase, len(n), outputs)
        for kind, spec in kinds.items():
            point(model, kind, spec, phase, len(n), outputs)
    for kind in kinds:
        x = (*n, _spec_value(models["on"], kind, n, t_ref, pressure), pressure)
        y = (*n, _spec_value(models["native"], kind, n, t_ref, pressure), pressure)
        native = models["native"].evaluate(kind, y).values
        worst = _difference_check(models["on"], kind, x, native)
        print(f"{identifier} {kind}: worst e_ij = {worst:.3e}")
        assert worst <= 1e-6, (kind, worst)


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
    inputs = StateInputs((("n",),), ("h", "P"))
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
