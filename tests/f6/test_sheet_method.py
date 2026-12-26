"""F6-W5b1 task 1 (C1): the sheet method (`sheet_method.py`, sheet §2) against §2's closed forms.

At three states of (1, 1, 1) mol/s, liquid (300 K, P_r: FEED-1), vapour (420 K, 6e4 Pa: VLV-3's
outlet) and two-phase (350 K, P_r: HTR-T's outlet), an equilibrium TP point on the method gives ĥ
and ŝ within 1e-12 relative of the closed forms (and the closed forms agree with the sheet's
registered values, `docs/derivations/scripts/f6_std_seed_reference.json`); pure B boils at
exactly 360 K at P_r: K_B(360 K, P_r) = 1 within 1e-14. Run with `-s` for the numbers.
"""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Final

import numpy as np
import pytest
from sheet_method import ROOT, SUBSTREAM, closed_state, fresh, material

from openflowsheet.material.model import OutputRequest, PhasePolicy, StateInputs

REFERENCE: Final = json.loads(
    (ROOT / "docs/derivations/scripts/f6_std_seed_reference.json").read_text(encoding="utf-8")
)["cases"]
N: Final = (1.0, 1.0, 1.0)
#: (T, P, the registered case and its ĥ key, the expected signature).
STATES: Final = {
    "liquid": (300.0, 1e5, ("FEED-1", "h"), ("LIQUID",)),
    "vapour": (420.0, 6e4, None, ("VAPOR",)),
    "two_phase": (350.0, 1e5, ("HTR-T", "h_out"), ("VAPOR", "LIQUID")),
}


def _tp(name: str, t: float, p: float) -> tuple[tuple[str, ...], float, float, float]:
    """(signature, ĥ J/kg, ŝ J/(kg K), β) of an equilibrium TP point at (N, T, P)."""
    model = material()
    model.state_point(
        name,
        StateInputs((("n",) * len(N),), ("T", "P")),
        (("T", "temperature"), ("P", "pressure")),
        SUBSTREAM,
        PhasePolicy("method", "equilibrium"),
        OutputRequest(per_phase=("n",), mixture=("enthalpy_flow", "entropy_flow")),
    )
    inputs = (*N, t, p)
    model.open(name, inputs)
    found = model.evaluate(name, inputs)
    signature = model.signature(name) or ()
    mass = 0.1 * sum(N)
    vapour = found.values[2 + signature.index("VAPOR")] if "VAPOR" in signature else 0.0
    return signature, found.values[0] / mass, found.values[1] / mass, vapour / sum(N)


@pytest.mark.parametrize("state", sorted(STATES))
def test_c1_the_method_at_the_closed_form(state: str) -> None:
    t, p, registered, expected = STATES[state]
    signature, h, s, beta = _tp(state, t, p)
    closed = closed_state(N, t, p)
    rel_h = abs((Decimal(h) - closed.h) / closed.h)
    rel_s = abs((Decimal(s) - closed.s) / closed.s)
    print(
        f"\n{state}: {signature} h {h!r} (closed {closed.h:.20e}, rel {rel_h:.2e}) s {s!r} "
        f"(closed {closed.s:.20e}, rel {rel_s:.2e}) beta {beta!r} (closed {closed.beta:.20e})"
    )
    assert signature == expected
    assert set(closed.amounts) == set(expected)
    assert rel_h <= Decimal("1e-12")
    assert rel_s <= Decimal("1e-12")
    assert abs(Decimal(beta) - closed.beta) <= Decimal("1e-12")
    if registered is not None:
        case, key = registered
        # the closed forms here against the sheet's own generator (50 digits)
        assert abs(closed.h - Decimal(REFERENCE[case][key])) <= Decimal("1e-20") * abs(closed.h)
    if state == "two_phase":
        assert abs(closed.beta - Decimal(REFERENCE["HTR-T"]["beta"])) <= Decimal("1e-24")


def test_c1_pure_b_boils_at_exactly_360_k_at_p_r() -> None:
    """K_B = φ_B^L / φ_B^V at (360 K, P_r) on the method's face (VAPOR ideal: ln φ^V = 0)."""
    _, provider = fresh()
    t, p, n = np.array([360.0]), np.array([1e5]), np.array([[0.0, 1.0, 0.0]])
    liquid = provider.face.evaluate("LIQUID", t, p, n).ln_phi.value[0, 0]
    vapour = provider.face.evaluate("VAPOR", t, p, n).ln_phi.value[0, 0]
    k_b = float(np.exp(liquid[1] - vapour[1]))
    print(f"\nK_B(360 K, P_r) = {k_b!r} (|K - 1| {abs(k_b - 1.0):.1e})")
    assert abs(k_b - 1.0) <= 1e-14
