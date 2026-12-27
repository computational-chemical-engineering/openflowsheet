"""F5-W2a2: the C > 1 flash wired into `phase.flash` and `MaterialModel` (ADR 0064 D1, ADR 0063 D7).

PR-VLLE's drum (registration X08 §3: water, hexane at 101325 Pa, three phases) as a test-only PH
point of `cubic.pr-v1` composed from the X08 records through a lock: `MaterialModel.open` equals
`flash_face` on the composition's face bitwise (slots, T), and the point's rows (the
implicit-function theorem on the converged augmented Jacobian) match central differences; at
π = C + 1 the drum's T does not move with ĥ. A delegating method at C > 1 keeps its refusal,
and the native method's frozen-protocol flash answers `unsupported` (DECISIONS F5-W2a2-1, -2).
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))

from compose_support import SUBSTREAM, method  # noqa: E402
from material_support import ELEMENTAL, PH, POLICY  # noqa: E402
from test_stability_cgt1 import VALUES  # noqa: E402
from test_x08_lock import x08_lock  # noqa: E402

from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.material.model import (  # noqa: E402
    Composition,
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    StateInputs,
)
from openflowsheet.material.phase_id import PhaseId  # noqa: E402
from openflowsheet.material.scales import energy_scales  # noqa: E402
from openflowsheet.material.state import EvaluationState  # noqa: E402
from openflowsheet.methods.native import NativeProvider, compose_method  # noqa: E402
from openflowsheet.phase.flash import flash, native_target  # noqa: E402
from openflowsheet.phase.multiphase import flash_face  # noqa: E402
from openflowsheet.phase.types import FlashBasis  # noqa: E402
from openflowsheet.thermo import FlashRequest  # noqa: E402

CUBIC: Final = "cubic.pr-v1"
OUT: Final = OutputRequest(per_phase=("n", "h", "v"), mixture=("T", "enthalpy_flow"))
ONE: Final = PhaseId("FLUID", None, 1)
EPS: Final = float(np.finfo(float).eps)


def _provider() -> NativeProvider:
    provider = compose_method(method(CUBIC), x08_lock(("W", "H")), SUBSTREAM, convention=ELEMENTAL)
    assert isinstance(provider, NativeProvider)
    return provider


def _drum() -> tuple[MaterialModel, NativeProvider, tuple[float, ...]]:
    lock = x08_lock(("W", "H"))
    descriptor = method(CUBIC)
    provider = compose_method(descriptor, lock, SUBSTREAM, convention=ELEMENTAL)
    assert isinstance(provider, NativeProvider)
    composition = Composition(SUBSTREAM, descriptor.id, descriptor.version, provider)
    model = MaterialModel(lock, [composition], energy_scales(POLICY))
    model.state_point(
        "drum",
        StateInputs((("nW", "nH"),), ("h", "P")),
        PH,
        SUBSTREAM,
        PhasePolicy("method", "equilibrium"),
        OUT,
    )
    feed = VALUES["PR_DECANTER"]["feed"]
    n = (float(feed["n_W"]), float(feed["n_H"]))
    mass = sum(a * m for a, m in zip(n, provider.face.molar_masses, strict=True))
    # the drum's ĥ on the composition's convention: the registration's native ĥ plus Σ n_c Δ_c / ṁ
    shifts = provider.describe_method().shifts
    shift = sum(a * shifts.get(c, 0.0) for a, c in zip(n, ("W", "H"), strict=True))
    h = float(VALUES["PR_DECANTER"]["drum"]["h_mass"]) + shift / mass
    return model, provider, (*n, h, 101325.0)


@pytest.fixture(scope="module")
def drum() -> tuple[MaterialModel, NativeProvider, tuple[float, ...]]:
    model, provider, inputs = _drum()
    model.open("drum", inputs)
    return model, provider, inputs


def test_the_drum_through_material_model_is_flash_face_bitwise(
    drum: tuple[MaterialModel, NativeProvider, tuple[float, ...]],
) -> None:
    model, provider, inputs = drum
    n = inputs[:2]
    basis = FlashBasis(provider.face.molar_masses)
    target, _ = native_target(provider, "h", "specific_enthalpy", inputs[2], n, basis)
    expected = flash_face(
        provider.face, n, "PH", inputs[3], target, basis.molar_masses,
        t_box=provider.describe().domain["T"], keys=provider.keys, point="drum",
    )  # fmt: skip
    assert model.signature("drum") == ("FLUID", "FLUID.2", "FLUID.3")
    evaluation = model.evaluate("drum", inputs)
    assert evaluation.temperature.hex() == expected.temperature.hex()
    assert abs(evaluation.temperature - float(VALUES["PR_VLLE"]["T3"])) <= 1e-8 * 400.0
    head = expected.slots[0]
    assert head.phase == ONE
    shown = dict(zip(model._points["drum"].outputs, evaluation.values, strict=True))
    # the chain's `FLUID.n` is the family's pooled amount over its three slots, from +0.0 in
    # signature order (LINE07-X08 round 2, ruling 1; the head's alone before X08-R10)
    pooled = 0.0
    for s in expected.slots:
        pooled += float(np.float64(sum(s.n)))
    assert shown["FLUID.n"].hex() == pooled.hex()
    assert [s.hex() for s in evaluation.amounts] == [
        float(np.float64(sum(s.n))).hex() for s in expected.slots
    ]
    assert abs(evaluation.scaled_residual) <= 1e-12


def test_the_drum_rows_match_central_differences(
    drum: tuple[MaterialModel, NativeProvider, tuple[float, ...]],
) -> None:
    model, _, inputs = drum
    evaluation = model.evaluate("drum", inputs)
    outputs = model._points["drum"].outputs
    worst = 0.0
    for column in range(len(inputs)):
        step = 1e-6 * abs(inputs[column])
        plus, minus = list(inputs), list(inputs)
        plus[column] += step
        minus[column] -= step
        high = model.evaluate("drum", tuple(plus)).values
        low = model.evaluate("drum", tuple(minus)).values
        for k, _ in enumerate(outputs):
            numeric = (high[k] - low[k]) / (2.0 * step)
            exact = evaluation.jacobian[k][column]
            # the difference quotient's rounding floor: 1e3 ulp of the output over the step
            floor = 1e3 * EPS * abs(evaluation.values[k]) / step
            worst = max(worst, (abs(exact - numeric) - floor) / max(abs(exact), abs(numeric)))
    assert worst <= 1e-6, worst
    # π = C + 1: T is fixed by equilibrium at fixed P (ADR 0063 D7, dT/dĥ = 0)
    t_row = evaluation.jacobian[outputs.index("T")]
    assert abs(t_row[2]) <= 1e-12 * evaluation.temperature
    assert abs(t_row[3]) > 0.0


def test_native_tp_flash_through_phase_flash() -> None:
    """TP through `phase.flash.flash` on the native method (X08's PR-LL: two liquids)."""
    provider = _provider()
    basis = FlashBasis(provider.face.molar_masses)
    result = flash((0.5, 0.5, 300.0, 5e5), (("T", "temperature"), ("P", "pressure")), "method",
                   provider, basis)  # fmt: skip
    assert result.signature == (ONE, PhaseId("FLUID", None, 2))
    assert result.route == "tp_flash"
    assert result.temperature_row == (0.0, 0.0, 1.0, 0.0)
    total = [sum(row[j] for row in result.amount_rows) for j in range(4)]
    assert total == pytest.approx([1.0, 1.0, 0.0, 0.0], abs=1e-12)


def test_the_frozen_protocol_flash_is_unsupported() -> None:
    provider = _provider()
    context = EvaluationContext(CUBIC, provider.describe().data_sha256)
    found = provider.flash(FlashRequest(EvaluationState((0.5, 0.5), 300.0, 5e5)), context)
    assert found.status == "unsupported"
    assert "phase.flash" in found.message
