"""F5-W2a3 ruling R2: `MaterialModel.settle` makes a native opened point's values at a state the
flash's there, a function of the inputs alone (`docs/F5_DECISIONS.md`, "F5-W2a3 ruling").

Two native points of `cubic.pr-v1` on the X08 records: PR-VLLE's drum (PH, water and hexane,
three FLUID slots; `test_flash_wiring`'s point) and Q9's turbine outlet (PS on X08's water at
FB-04's Ṡ and P_out, two FLUID slots). Each is opened at A, evaluated at a nearby B (the
fixed-set solve from the opening's slots, a path-dependent last bit), then settled at B: its
signature, values, rows and amounts at B equal a fresh model's opened at B bitwise, and the
settle runs exactly one flash. A point that is not a native opened one settles to `None`."""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from compose_support import SUBSTREAM, method  # noqa: E402
from material_support import ELEMENTAL, POLICY, TP  # noqa: E402
from test_fb04_probe import P_IN, P_OUT, PS_FLOW, T_IN, N  # noqa: E402
from test_flash_wiring import _drum  # noqa: E402
from test_x08_lock import x08_lock  # noqa: E402

import openflowsheet.material.model as material  # noqa: E402
from openflowsheet.material.model import (  # noqa: E402
    Composition,
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    PointEvaluation,
    StateInputs,
)
from openflowsheet.material.scales import energy_scales  # noqa: E402
from openflowsheet.methods.native import compose_method  # noqa: E402

CUBIC: Final = "cubic.pr-v1"
OUT: Final = OutputRequest(per_phase=("n", "h"), mixture=("T", "enthalpy_flow", "entropy_flow"))
METHOD: Final = PhasePolicy("method", "equilibrium")
#: The relative move from A to B on the point's first spec value (ĥ or Ṡ).
MOVE: Final = 1e-7


def _q9_outlet() -> tuple[MaterialModel, str, tuple[float, ...]]:
    """X08's water on `cubic.pr-v1`: the inlet (TP at FB-04's T_in, P_in) gives Ṡ; the outlet
    is PS at that Ṡ and P_out."""
    lock = x08_lock(("W",))
    descriptor = method(CUBIC)
    provider = compose_method(descriptor, lock, SUBSTREAM, convention=ELEMENTAL)
    composition = Composition(SUBSTREAM, descriptor.id, descriptor.version, provider)
    model = MaterialModel(lock, [composition], energy_scales(POLICY))
    for point, spec in (("feed", TP), ("isen", PS_FLOW)):
        inputs = StateInputs(((f"{point}_n",),), (f"{point}_a", f"{point}_b"))
        model.state_point(point, inputs, spec, SUBSTREAM, METHOD, OUT)
    model.open("feed", (N, T_IN, P_IN))
    feed = model.evaluate("feed", (N, T_IN, P_IN))
    entropy = feed.values[model._points["feed"].outputs.index("entropy_flow")]
    return model, "isen", (N, entropy, P_OUT)


def _drum_point() -> tuple[MaterialModel, str, tuple[float, ...]]:
    model, _, inputs = _drum()
    return model, "drum", inputs


BUILDS: Final[dict[str, Callable[[], tuple[MaterialModel, str, tuple[float, ...]]]]] = {
    "PR-VLLE drum PH": _drum_point,
    "Q9 outlet PS": _q9_outlet,
}


def _bits(evaluation: PointEvaluation) -> tuple[Any, ...]:
    return (
        [v.hex() for v in evaluation.values],
        [[d.hex() for d in row] for row in evaluation.jacobian],
        [a.hex() for a in evaluation.amounts],
        evaluation.temperature.hex(),
    )


@pytest.mark.parametrize("name", list(BUILDS))
def test_open_at_a_settle_at_b_is_a_fresh_open_at_b(
    name: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    model, point, a = BUILDS[name]()
    b = (*a[:-2], a[-2] * (1.0 + MOVE), a[-1])
    model.open(point, a)
    signature = model.signature(point)
    assert signature is not None and len(signature) >= 2  # a multiphase face
    model.evaluate(point, b)  # the fixed-set solve from the opening at A
    flashes: list[str] = []
    real = material.native_flash

    def counted(*args: Any, **kwargs: Any) -> Any:
        flashes.append(str(kwargs.get("point")))
        return real(*args, **kwargs)

    monkeypatch.setattr(material, "native_flash", counted)
    settled = model.settle(point, b)
    assert flashes == [point]  # exactly one flash per point per settle
    monkeypatch.setattr(material, "native_flash", real)
    assert settled is not None
    assert tuple(p.render() for p in settled.signature) == signature
    fresh, _, _ = BUILDS[name]()
    fresh.open(point, b)
    assert model.signature(point) == fresh.signature(point) == signature
    assert _bits(model.evaluate(point, b)) == _bits(fresh.evaluate(point, b))
    # the point's other states still solve from the settled face's slots
    assert model.evaluate(point, a).values is not None


def test_settle_skips_a_point_that_is_not_a_native_opened_one() -> None:
    model, point, inputs = _q9_outlet()
    assert model.settle(point, inputs) is None  # registered, not opened
    assert model.signature(point) is None


def test_tp_on_one_slot_sets_n_to_z_bitwise() -> None:
    """F5-W2a3-3: TP at π = 1 on the Q9 inlet (X08's water, FB-04's T_in, P_in): the slot's amounts
    are the feed's bitwise (before: 100.00000000000004 for z = 100, the ln n round trip)."""
    model, _, _ = _q9_outlet()
    _, face = model._faces["feed"]
    assert [s.n for s in face.slots] == [(N,)]
    assert [a.hex() for a in model.evaluate("feed", (N, T_IN, P_IN)).amounts] == [N.hex()]
