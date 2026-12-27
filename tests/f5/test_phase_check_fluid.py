"""F5-W2c: the verifier's phase check at C = 1 on a `single` method (ADR 0064 D7 at FLUID,
DECISION F5-W2c-1).

`cubic.pr-v1` on X08's W at 101 325 Pa, around PR-WSAT's T_sat (registration X08 §3), where the
face has three real roots (liquid-like 0, middle 1, vapour-like 2). The points are opened by a
`MaterialModel` (the phase service) and judged by `verify.phase_check` on a **fresh** composition,
as `verify/v2_certificate.py` does: the state gives the labels, the slots' amounts and their held
roots; the verifier enumerates the face's roots at (T, P) itself.

- One FLUID slot (TP, T_sat ∓ 5 K) and two (PH, the wet midpoint): every row passes.
- *Independent catch*: the point opened at T_sat − 5 K on the liquid-like root and evaluated at
  T_sat + 5 K holds that root (Q4.R6); the verifier finds the vapour-like root more stable and
  `stability` fails although the state claims `exact` and stable.
- *Mutations*: an inactive root made more stable (its ln φ lowered by 1) fails `stability`;
  amount moved between the two slots fails `spec` alone.
"""

from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compose_support import SUBSTREAM, method  # noqa: E402
from material_support import ELEMENTAL, PH, POLICY, TP  # noqa: E402
from test_x08_lock import x08_lock  # noqa: E402

from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.material.model import (  # noqa: E402
    Composition,
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    StateInputs,
)
from openflowsheet.material.scales import energy_scales  # noqa: E402
from openflowsheet.methods.native import NativeProvider, compose_method  # noqa: E402
from openflowsheet.methods.phase_model import Field, PhaseModelValues  # noqa: E402
from openflowsheet.verify import CheckResult  # noqa: E402
from openflowsheet.verify.phase_check import PhasePoint, phase_check  # noqa: E402
from openflowsheet.verify.phase_report import PhaseStabilityEntry, PointPhaseReport  # noqa: E402

ROOT: Final = Path(__file__).resolve().parents[2]
REFERENCE: Final = json.loads((ROOT / "benchmarks" / "x08" / "reference.json").read_text("utf-8"))
T_SAT: Final = float(REFERENCE["values"]["PR_WATER_SAT"]["T_sat"])
M_W: Final = float(REFERENCE["inputs"]["PR"]["M"]["W"])
P: Final = 101325.0
N: Final = 1.0
METHOD: Final = "cubic.pr-v1"
OUTPUTS: Final = OutputRequest(per_phase=("n",), mixture=("T", "enthalpy_flow"))
ROWS: Final = ("signature", "amounts", "balance", "equilibrium", "spec", "stability")
LIQUID_ROOT, MIDDLE_ROOT, VAPOUR_ROOT = 0, 1, 2
#: Each point's output names, in the model's order.
NAMES: Final[dict[str, tuple[str, ...]]] = {}


def _provider() -> NativeProvider:
    provider = compose_method(method(METHOD), x08_lock(("W",)), SUBSTREAM, convention=ELEMENTAL)
    assert isinstance(provider, NativeProvider)
    return provider


def _model() -> MaterialModel:
    descriptor = method(METHOD)
    provider = _provider()
    lock = x08_lock(("W",))
    composition = Composition(SUBSTREAM, descriptor.id, descriptor.version, provider)
    model = MaterialModel(lock, [composition], energy_scales(POLICY))
    for point, spec in (("tp", TP), ("ph", PH)):
        NAMES[point] = model.state_point(
            point,
            StateInputs(((f"{point}_n",),), (f"{point}_a", f"{point}_b")),
            spec,
            SUBSTREAM,
            PhasePolicy("method", "equilibrium"),
            OUTPUTS,
        ).outputs
    return model


def _state(
    model: MaterialModel,
    point: str,
    opened_at: tuple[float, ...],
    inputs: tuple[float, ...] | None = None,
) -> tuple[PhasePoint, PointPhaseReport, dict[str, float]]:
    """The point opened at `opened_at`, evaluated at `inputs` (default: there), as
    `v2_certificate` hands it to `phase_check`; the entry carries the opening's claim."""
    opened = model.open(point, opened_at)
    inputs = opened_at if inputs is None else inputs
    evaluation = model.evaluate(point, inputs)
    labels = model.signature(point) or ()
    out = dict(zip(NAMES[point], evaluation.values, strict=True))
    spec, tolerance = None, None
    if point == "ph":
        flow = inputs[1] * M_W * N
        spec, tolerance = ("h", flow), 1e-5 + 1e-8 * abs(flow)
    state = PhasePoint(
        point,
        (N,),
        out["T"],
        inputs[-1],
        tuple(zip(labels, evaluation.amounts, strict=True)),
        spec,
        tolerance,
        evaluation.roots,
    )
    stability = opened.stability
    assert stability is not None
    entry = PointPhaseReport(
        point,
        "+".join(labels),
        labels,
        (),
        PhaseStabilityEntry(
            "stable",
            stability.claim,
            None,
            stability.trial_set,
            stability.reason,
            stability.near_threshold,
            stability.tm_min,
        ),
    )
    return state, entry, out


def _judge(provider: Any, point: PhasePoint, entry: PointPhaseReport) -> dict[str, CheckResult]:
    context = EvaluationContext(METHOD, provider.describe().data_sha256)
    checks = phase_check(provider, point, entry, context)
    assert [check.id.rsplit(".", 1)[1] for check in checks] == list(ROWS)
    return {check.id.rsplit(".", 1)[1]: check for check in checks}


def _results(found: dict[str, CheckResult]) -> list[str]:
    return [found[row].result for row in ROWS]


ONE_SLOT: Final = ["pass", "pass", "pass", "not_applicable", "not_applicable", "pass"]


@pytest.mark.parametrize(("t", "root"), [(T_SAT - 5.0, LIQUID_ROOT), (T_SAT + 5.0, VAPOUR_ROOT)])
def test_one_fluid_slot_passes(t: float, root: int) -> None:
    point, entry, _ = _state(_model(), "tp", (N, t, P))
    assert point.roots == (root,) and [label for label, _ in point.phases] == ["FLUID"]
    found = _judge(_provider(), point, entry)
    assert _results(found) == ONE_SLOT, found
    # both other roots answered; tm* of the least is positive
    assert found["stability"].value is not None and found["stability"].value > 0.0


def _wet() -> tuple[PhasePoint, PointPhaseReport]:
    model = _model()
    _, _, liquid = _state(model, "tp", (N, T_SAT - 5.0, P))
    _, _, vapour = _state(model, "tp", (N, T_SAT + 5.0, P))
    h = 0.5 * (liquid["enthalpy_flow"] + vapour["enthalpy_flow"]) / (M_W * N)
    point, entry, _ = _state(model, "ph", (N, h, P))
    return point, entry


def test_two_fluid_slots_pass() -> None:
    point, entry = _wet()
    assert [label for label, _ in point.phases] == ["FLUID", "FLUID.2"]
    assert sorted(point.roots) == [LIQUID_ROOT, VAPOUR_ROOT]
    found = _judge(_provider(), point, entry)
    assert _results(found) == ["pass"] * 6, found
    assert found["equilibrium"].value is not None and abs(found["equilibrium"].value) <= 1e-10
    assert found["stability"].reason == "stable" and found["stability"].value > 0.0


def test_the_held_metastable_root_fails_stability() -> None:
    """Opened on the liquid-like root, evaluated 10 K higher: the held root is metastable."""
    model = _model()
    point, entry, _ = _state(model, "tp", (N, T_SAT - 5.0, P), (N, T_SAT + 5.0, P))
    assert point.roots == (LIQUID_ROOT,)
    assert entry.phase_stability.claim_level == "exact"
    found = _judge(_provider(), point, entry)
    assert found["stability"].result == "fail"
    assert f"witness root[{VAPOUR_ROOT}]" in found["stability"].reason
    assert {row for row in ROWS if found[row].result == "fail"} == {"stability"}


class _Lowered:
    """A fresh composition whose face answers ln φ at `root` lowered by `by` (a more stable
    inactive root); everything else is the composition's."""

    def __init__(self, provider: NativeProvider, root: int, by: float) -> None:
        self._provider = provider
        self._root = root
        self._by = by
        self.face = self

    def __getattr__(self, name: str) -> Any:
        return getattr(self._provider, name)

    @property
    def components(self) -> tuple[str, ...]:
        return self._provider.face.components

    def evaluate(self, phase: str, t: Any, p: Any, n: Any) -> PhaseModelValues:
        values = self._provider.face.evaluate(phase, t, p, n)
        value = np.array(values.ln_phi.value, copy=True)
        value[self._root] -= self._by
        return dataclasses.replace(
            values, ln_phi=Field(value, values.ln_phi.d_t, values.ln_phi.d_p, values.ln_phi.d_n)
        )


def test_an_inactive_root_made_more_stable_fails_stability() -> None:
    point, entry, _ = _state(_model(), "tp", (N, T_SAT - 5.0, P))
    control = _judge(_Lowered(_provider(), VAPOUR_ROOT, 0.0), point, entry)
    assert _results(control) == ONE_SLOT
    found = _judge(_Lowered(_provider(), VAPOUR_ROOT, 1.0), point, entry)
    assert found["stability"].result == "fail"
    assert f"witness root[{VAPOUR_ROOT}]" in found["stability"].reason
    wet, wet_entry = _wet()
    found = _judge(_Lowered(_provider(), MIDDLE_ROOT, 10.0), wet, wet_entry)
    assert {row for row in ROWS if found[row].result == "fail"} == {"stability"}


def test_amount_moved_between_the_slots_fails_spec_alone() -> None:
    point, entry = _wet()
    (a, n_a), (b, n_b) = point.phases
    shifted = dataclasses.replace(point, phases=((a, n_a - 1e-3), (b, n_b + 1e-3)))
    found = _judge(_provider(), shifted, entry)
    assert {row for row in ROWS if found[row].result == "fail"} == {"spec"}
