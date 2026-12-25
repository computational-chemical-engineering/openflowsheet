"""X08-WO2c part c1: `multiphase._rachford_rice` with Jacobi scaling and the per-slot 4-ulp move
stop (`docs/derivations/F6-X08-round3-rulings.md` item 1, acceptance c1-i and c1-iii).

c1-i is the operand falsifier of the diagnosis (`docs/design/X08-WO2-F2-diagnosis.md`): the
decanter's aqueous outlet, `cubic.pr-v1` on W, H at 335.17 K. The reference is an independent
50-digit two-slot Rachford-Rice at the same fixed φ, computed here (mpmath). Before the repair
the trace slot stopped at β_0 = 4.08e-17, eleven decades low (the absolute move stop and the
unscaled lstsq). c1-iii is the TP/PH table on the same face: the two-phase points the old RR
refused below n_H ≈ 1e-7, and the trace point whose aqueous n_H independently confirms that the
case outlet is saturated (at fixed T, P a binary's coexisting compositions are fixed).

X08-WO2c2 (`docs/derivations/F6-X08-round4-rulings.md` section 6) adds the falsifiers of the
round 4 termination: F1 bounds c1-i's passes; F2 (a bulk slot near a boundary, MG-TBETA's call
43807), F3 (a slot held at zero) and F4 (a flat direction lstsq truncates) fail at 6b3683f9's RR.
Passes are counted as `np.linalg.lstsq` calls (passes plus hold re-solves); KKT is evaluated at 40
digits on the binary64 operands. X08-CID ruling 1: the coordinate pass (C) is tested on a
constructed pass state of `_rr_direction`, the one-ulp pair on the method's promises.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Final

import mpmath
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))

from compose_support import SUBSTREAM, method  # noqa: E402
from material_support import ELEMENTAL, PH, POLICY  # noqa: E402
from test_x08_lock import x08_lock  # noqa: E402

from openflowsheet.compile.spec import DomainError  # noqa: E402
from openflowsheet.material.model import (  # noqa: E402
    Composition,
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    StateInputs,
    StatePointRefusedError,
)
from openflowsheet.material.scales import energy_scales  # noqa: E402
from openflowsheet.methods.native import NativeProvider, compose_method  # noqa: E402
from openflowsheet.phase.multiphase import flash_face  # noqa: E402
from openflowsheet.phase.rachford_rice import _rachford_rice, _rr_direction  # noqa: E402

CUBIC: Final = "cubic.pr-v1"
P_ATM: Final = 101325.0
#: the decanter case's heavy outlet (X08-WO2-F2): water amount, and the trace H it carries
N_W: Final = 36.05321583181188
N_H_CASE: Final = 8.124624488318845e-17
#: the verifier's ĥ (J/kg) on that outlet (the diagnosis's repro)
H_CASE: Final = -2371749.474742852
#: c1-i's operands (ruling item 1): the SS call at which the diagnosis saw the trace slot removed
LN_PHI: Final = ((4.640350003565635, -0.254828502729767), (-1.6320628519178406, 40.37730666383858))
Z: Final = (36.05321583181188, 1e-6)


def _reference(ln_phi: tuple[tuple[float, float], ...], z: tuple[float, float]) -> list[float]:
    """Two-slot Rachford-Rice at 50 digits on the binary64 operands: K_i = φ_{0,i}/φ_{1,i},
    b solving Σ z_i (K_i − 1)/(1 + b(K_i − 1)) = 0 by bisection between its poles,
    β = (b Σz, (1 − b) Σz)."""
    with mpmath.workdps(50):
        k = [mpmath.exp(mpmath.mpf(ln_phi[1][i]) - mpmath.mpf(ln_phi[0][i])) for i in range(2)]
        zz = [mpmath.mpf(v) for v in z]

        def f(b: mpmath.mpf) -> mpmath.mpf:
            return sum(zz[i] * (k[i] - 1) / (1 + b * (k[i] - 1)) for i in range(2))

        low, high = 1 / (1 - max(k)), 1 / (1 - min(k))  # f: +inf at low, -inf at high
        for _ in range(400):
            middle = (low + high) / 2
            if f(middle) > 0:
                low = middle
            else:
                high = middle
        total = zz[0] + zz[1]
        return [float(low * total), float((1 - low) * total)]


def test_c1_i_operand_falsifier() -> None:
    """c1-i: β to 1e-12 relative per slot of the 50-digit reference (which is the ruling's
    (1.0018912383624956e-06, 36.053215829920645)); the old stop at 4.08e-17 is gone."""
    reference = _reference(LN_PHI, Z)
    assert reference == pytest.approx([1.0018912383624956e-06, 36.053215829920645], rel=1e-15)
    beta = _rachford_rice(np.array(LN_PHI), np.array(Z))
    assert beta[0] > 1e-7
    for p in range(2):
        assert abs(beta[p] - reference[p]) <= 1e-12 * reference[p], (p, beta[p], reference[p])


def test_c1_i_slot_order() -> None:
    """The same operands with the slots swapped give the swapped fractions (to 1e-12)."""
    reference = _reference(LN_PHI, Z)
    beta = _rachford_rice(np.array(LN_PHI[::-1]), np.array(Z))
    assert beta[1] == pytest.approx(reference[0], rel=1e-12)
    assert beta[0] == pytest.approx(reference[1], rel=1e-12)


def _lstsq_calls(monkeypatch: pytest.MonkeyPatch) -> dict[str, int]:
    """Count `np.linalg.lstsq` calls from here on (the RR's passes plus its hold re-solves)."""
    calls = {"n": 0}
    original = np.linalg.lstsq

    def counted(*args: object, **kwargs: object) -> object:
        calls["n"] += 1
        return original(*args, **kwargs)  # type: ignore[call-overload]

    monkeypatch.setattr(np.linalg, "lstsq", counted)
    return calls


def _spread(ln_phi: np.ndarray, z: np.ndarray) -> float:
    """Λ: the largest spread of the finite ln φ_{p,i} over components with z_i > 0."""
    return max(
        float(np.ptp(ln_phi[np.isfinite(ln_phi[:, i]), i]))
        for i in range(ln_phi.shape[1])
        if z[i] > 0.0
    )


def _kkt_units(ln_phi: np.ndarray, z: np.ndarray, beta: np.ndarray) -> float:
    """The worst KKT violation in units of (π+S)ε r_p, g_p = 1 − r_p at 40 digits on the
    binary64 operands: |g_p| where β_p > 0, max(−g_p, 0) where β_p = 0."""
    pi, components = ln_phi.shape
    unit = (pi + components) * float(np.finfo(float).eps)
    worst = 0.0
    with mpmath.workdps(40):
        a = [[mpmath.exp(-mpmath.mpf(float(v))) for v in row] for row in ln_phi]
        e = [
            sum(mpmath.mpf(float(beta[q])) * a[q][i] for q in range(pi)) for i in range(components)
        ]
        for p in range(pi):
            r = sum(mpmath.mpf(float(z[i])) * a[p][i] / e[i] for i in range(components) if z[i])
            units = float((1 - r) / (unit * r))
            worst = max(worst, abs(units) if beta[p] > 0.0 else max(-units, 0.0))
    return worst


def test_f1_c1_i_passes(monkeypatch: pytest.MonkeyPatch) -> None:
    """F1: c1-i's operands take at most 20 + 2Λ = 101 lstsq calls (probe: 42 passes)."""
    ln_phi, z = np.array(LN_PHI), np.array(Z)
    assert int(20 + 2 * _spread(ln_phi, z)) == 101
    calls = _lstsq_calls(monkeypatch)
    _rachford_rice(ln_phi, z)
    assert calls["n"] <= 20 + 2 * _spread(ln_phi, z), calls


def test_f2_bulk_slot_near_a_boundary(monkeypatch: pytest.MonkeyPatch) -> None:
    """F2 (MG-TBETA call 43807): β within 1e-13 (slot 0) and 1e-6 (slot 1) relative of the
    reference, KKT within 3(π+S)εr, at most 25 lstsq calls. At 6b3683f9: β_1 2.77e-4 relative,
    KKT 3.4e3 units (the 4-ulp stop after an F-only line search halved to a tie)."""
    ln_phi = np.array([[0.0, 0.0], [2.78567482092393, -0.09917286482936576]])
    z = np.array([0.1, 0.8999982])
    reference = (0.99999809474373651467, 1.0525626346132457959e-07)
    calls = _lstsq_calls(monkeypatch)
    beta = _rachford_rice(ln_phi, z)
    assert abs(beta[0] - reference[0]) <= 1e-13 * reference[0], beta
    assert abs(beta[1] - reference[1]) <= 1e-6 * reference[1], beta
    assert _kkt_units(ln_phi, z, beta) <= 3.0
    assert calls["n"] <= 25, calls


def test_f3_hold(monkeypatch: pytest.MonkeyPatch) -> None:
    """F3 (H): slot 2 is held at zero (its Newton component points out); β_0, β_1 within 1e-12
    relative of the two-slot reference on slots 0, 1 (g_2 = 0.0463 there), KKT within
    3(π+S)εr, at most 22 lstsq calls. At 6b3683f9: β = (0, 1.4622, 0.1401), g_0 = −0.110."""
    ln_phi = np.array(
        [
            [0.9272864046196614, 5.399904454914001, -1.9719239487374889],
            [0.41043319720469396, 5.232952798380362, -1.7198012038932988],
            [-0.43746996183785025, 5.224944586659083, -0.7901590186767615],
        ]
    )
    z = np.array([0.20029800489564664, 0.5893017607866802, 0.8634929589805538])
    reference = (1.054311140042972799186, 0.5987815846199077979225)
    calls = _lstsq_calls(monkeypatch)
    beta = _rachford_rice(ln_phi, z)
    assert beta[2] == 0.0, beta
    for p in range(2):
        assert abs(beta[p] - reference[p]) <= 1e-12 * reference[p], beta
    assert _kkt_units(ln_phi, z, beta) <= 3.0
    assert calls["n"] <= 22, calls


def test_f4_flat(monkeypatch: pytest.MonkeyPatch) -> None:
    """F4 (Fl): the trace component gives the only curvature along β_0 − β_1, which rcond
    truncates; β_0 within 1e-9 and β_1 within 1e-14 relative of the reference, KKT within
    3(π+S)εr, at most 73 lstsq calls. At 6b3683f9: the start split (0.24255, 0.24255)."""
    ln_phi = np.array(
        [[2.213806881023844, 12.001082653873862], [2.2137411254925934, 38.635416739311026]]
    )
    z = np.array([0.485108879253016, 9.5360146531793e-17])
    reference = (1.359689230462559021348e-13, 0.4851088792528801163224)
    calls = _lstsq_calls(monkeypatch)
    beta = _rachford_rice(ln_phi, z)
    assert abs(beta[0] - reference[0]) <= 1e-9 * reference[0], beta
    assert abs(beta[1] - reference[1]) <= 1e-14 * reference[1], beta
    assert _kkt_units(ln_phi, z, beta) <= 3.0
    assert calls["n"] <= 73, calls


def _pass_state(g_0: float) -> tuple[np.ndarray, ...]:
    """X08-CID ruling 1's constructed pass state (π = S = 3, τ = 12ε): C has singular values
    (2.377, 0.622, 7.29e-4), h = outer(dg, dg) ∘ C exactly (dg powers of two), β_0 = 0 with
    g = (g_0, 6ε, −6ε) and r = 1 − g. The first Newton step on (0, 1, 2) is (−100.34, −17416.46,
    2201.34)ε: slot 0 points out and is held, on = (1, 2) with |q| at half the bound and |ρ| ≈ 0,
    so (N) and (Fl) do not apply on any LAPACK (margins ≥ 2×)."""
    eps = float(np.finfo(float).eps)
    c = np.array([[1.0, 0.5, 0.52], [0.5, 1.0, 0.999], [0.52, 0.999, 1.0]])
    dg = np.array([2.0, 0.5, 4.0])
    beta = np.array([0.0, 0.4, 0.6])
    g = np.array([g_0, 6.0 * eps, -6.0 * eps])
    r = 1.0 - g
    free = np.flatnonzero((beta > 0.0) | (g < 0.0))
    return beta, g, r, np.outer(dg, dg) * c, free, 2.0 * (3 + 3) * eps


def test_f5_coordinate_pass() -> None:
    """F5 (C), review F-4, X08-CID ruling 1: on the constructed pass state the held slot 0 has
    g_0 = −48ε = −4 τ r_0, so `_rr_direction` takes the coordinate step into it, bitwise
    (−g_0/h_00, 0, 0) = (12ε, 0, 0), not flat. Whether `_rachford_rice` reaches (C) from an input
    is decided below τ (X08-CID), so (C) is tested on the pass."""
    eps = float(np.finfo(float).eps)
    direction = _rr_direction(*_pass_state(-48.0 * eps))
    assert direction is not None
    step, flat = direction
    assert flat is False
    assert step.tobytes() == np.array([12.0 * eps, 0.0, 0.0]).tobytes(), step / eps


def test_f5_coordinate_pass_control() -> None:
    """The control of `test_f5_coordinate_pass`: at g_0 = −6ε (−0.5 τ r_0) slot 0 is still held
    (s_0 = −119.8ε) and the (C) threshold rejects it: converged (None)."""
    assert _rr_direction(*_pass_state(-6.0 * float(np.finfo(float).eps))) is None


def test_f5_one_ulp_pair_certificate(monkeypatch: pytest.MonkeyPatch) -> None:
    """X08-WO6's one-ulp pair (review F-4's first input): slots 0 and 1 differ by about one ulp,
    so the Jacobi-scaled h has a singular value 3.5e-17 that rcond truncates (direction
    β_0 − β_1), and both sit at zero beside the minimiser on slots 2, 3 with g_p near −τ r_p. The
    method's promises only: KKT within 3(π+S)εr (probe: 0.234 units), at most 20 + 2Λ = 23
    lstsq calls (probe: 11). Whether the coordinate pass (C) is taken here is decided below τ and
    differs by BLAS kernel (X08-CID ruling 1, `docs/F6_DECISIONS.md`); (C) is tested by
    `test_f5_coordinate_pass`."""
    ln_phi = np.array(
        [
            [-0.11791342738728672, 0.7556798421309793, -0.07746232934646502, 0.25539577403925684],
            [-0.11791342738728681, 0.7556798421309792, -0.07746232934646512, 0.25539577403925673],
            [0.1748421854853095, -0.8748175056612801, -0.22272772122040463, 0.15579914428498554],
            [0.782976185691562, -0.811838919883263, -0.1429151191121325, -0.6796932303882575],
        ]
    )
    z = np.array([0.31311756219468534, 0.11169755887455693, 0.265180782707635, 0.3100040962231228])
    calls = _lstsq_calls(monkeypatch)
    beta = _rachford_rice(ln_phi, z)
    assert _kkt_units(ln_phi, z, beta) <= 3.0
    assert int(20 + 2 * _spread(ln_phi, z)) == 23
    assert calls["n"] <= 20 + 2 * _spread(ln_phi, z), calls


def _provider() -> NativeProvider:
    provider = compose_method(method(CUBIC), x08_lock(("W", "H")), SUBSTREAM, convention=ELEMENTAL)
    assert isinstance(provider, NativeProvider)
    return provider


def _tp(t: float, n_h: float) -> list[tuple[str, str, tuple[float, ...]]]:
    provider = _provider()
    face = provider.face
    found = flash_face(face, (N_W, n_h), "TP", P_ATM, t, face.molar_masses, keys=provider.keys)
    return [(s.phase.render(), s.model, s.n) for s in found.slots]


def test_c1_iii_trace_point_is_saturated() -> None:
    """c1-iii: TP at the case outlet's T with n_H = 1e-8 settles with two FLUID slots; the
    aqueous (water-rich) slot carries n_H within 1e-8 relative of the case outlet's."""
    slots = _tp(335.1677757530086, 1e-8)
    assert [(label, model) for label, model, _ in slots] == [
        ("FLUID", "FLUID"),
        ("FLUID.2", "FLUID"),
    ]
    aqueous = max(slots, key=lambda slot: slot[2][0])[2]
    assert abs(aqueous[1] - N_H_CASE) <= 1e-8 * N_H_CASE, aqueous


@pytest.mark.parametrize("t", [200.0, 300.0, 335.0, 360.0])
@pytest.mark.parametrize("n_h", [1e-10, 1e-8, 1e-6])
def test_c1_iii_tp_two_phases(t: float, n_h: float) -> None:
    """c1-iii: TP over T ∈ {200, 300, 335, 360} K and n_H ∈ {1e-10, 1e-8, 1e-6} gives two
    phases (W and H are nearly immiscible; before the repair the trace slot was removed by SS
    at every T below 360 K and the point refused)."""
    assert len(_tp(t, n_h)) == 2


def _ph(n_h: float) -> str:
    """The diagnosis's repro: the verifier's fresh PH point on the decanter's heavy outlet."""
    lock = x08_lock(("W", "H"))
    descriptor = method(CUBIC)
    provider = compose_method(descriptor, lock, SUBSTREAM, convention=ELEMENTAL)
    composition = Composition(SUBSTREAM, descriptor.id, descriptor.version, provider)
    model = MaterialModel(lock, [composition], energy_scales(POLICY))
    model.state_point(
        "sp",
        StateInputs((("sp.n0", "sp.n1"),), ("h", "P")),
        PH,
        SUBSTREAM,
        PhasePolicy("method", "equilibrium"),
        OutputRequest(per_phase=("n",), mixture=("T",)),
    )
    inputs = (N_W, n_h, H_CASE, P_ATM)
    try:
        model.open("sp", inputs)
        model.evaluate("sp", inputs)
    except (DomainError, StatePointRefusedError):
        return "REFUSED"
    return "SETTLED"


def test_c1_iii_ph_repro_settles() -> None:
    """c1-iii: the repro's PH point at n_H = 1e-10 is SETTLED (REFUSED before the repair)."""
    assert _ph(1e-10) == "SETTLED"


def test_c1_iii_ph_repro_case_point() -> None:
    """The repro at the case's n_H settles (X08-WO2-F2 defect 2: REFUSED after c1 alone, the
    200 K box end's TP flash did not settle; X08-WO2d's stage-wise `within_tau_beta` closes it)."""
    assert _ph(N_H_CASE) == "SETTLED"
