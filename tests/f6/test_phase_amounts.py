"""The per-slot amounts channel (F6-W4b2b task 1, DECISION F6-W4b2b-2): an opened native point's
`PointEvaluation.phase_amounts` are the flash's `PhaseOutlet.n` bitwise for every slot (the chain's
second slot included), and `phase_amount_rows` agree with central differences of the face."""

from __future__ import annotations

import struct

import pytest
from routed_support import P, Z, pr_inv

from openflowsheet.material.model import OutputRequest, PhasePolicy, StateInputs

POINT = "pt"
TP = (("T", "temperature"), ("P", "pressure"))
#: Central-difference steps per input: amounts (mol/s), T (K), P (Pa).
H = (1e-6, 1e-6, 1e-3, 1.0)


def _model():  # type: ignore[no-untyped-def]
    model = pr_inv()
    model.state_point(
        POINT, StateInputs((("nW", "nHO"),), ("T", "P")), TP, "mixed",
        PhasePolicy("method", "equilibrium"), OutputRequest(per_phase=("n",), mixture=("T",)),
    )  # fmt: skip
    return model


def _bits(values) -> bytes:  # type: ignore[no-untyped-def]
    return struct.pack(f"<{len(values)}d", *values)


@pytest.mark.parametrize("t", [300.0, 360.0])
def test_phase_amounts_are_the_flash_s_outlets_bitwise(t: float) -> None:
    model = _model()
    inputs = (*Z, t, P)
    result = model.open(POINT, inputs)
    assert model.signature(POINT) == ("FLUID", "FLUID.2")
    found = model.evaluate(POINT, inputs)
    assert len(found.phase_amounts) == 2
    for outlet, amounts in zip(result.phases, found.phase_amounts, strict=True):
        assert _bits(amounts) == _bits(outlet.n)


def test_phase_amount_rows_agree_with_central_differences() -> None:
    model = _model()
    base = (*Z, 300.0, P)
    model.open(POINT, base)
    at = (0.5, 0.5, 301.0, P)  # off the opening: the face's set solve
    rows = model.evaluate(POINT, at).phase_amount_rows
    worst = 0.0
    for j, h in enumerate(H):
        up = list(at)
        down = list(at)
        up[j] += h
        down[j] -= h
        plus = model.evaluate(POINT, tuple(up)).phase_amounts
        minus = model.evaluate(POINT, tuple(down)).phase_amounts
        for slot in range(2):
            for c in range(2):
                fd = (plus[slot][c] - minus[slot][c]) / (2.0 * h)
                worst = max(worst, abs(rows[slot][c][j] - fd) / max(abs(fd), 1e-3))
    print(f"\nworst relative difference {worst:.2e}")
    assert worst <= 1e-5
