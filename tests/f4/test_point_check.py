"""F4-WO2, E-F4-8 at the point level (ADR 0063 D8): a fresh composition evaluated at a solver's
states equals the solver-side values bitwise.

One registered v1 run per delegated provider is solved as F0 solves it (`corpus_identity.solve`)
while every call of the legacy provider class is recorded with its result: the solver-side
values. After the solve a fresh composition (`compose_support.composed`, no shared cache) is
asked each recorded request, its state given as an `EvaluationState` (the v2 route through the
adapter), and each result must equal the recorded one field by field, floats by bit pattern,
`provider_id` apart (D2). The count of floats compared is printed.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from compose_support import Bitwise, composed, results_equal
from s07_coolprop_support import require_coolprop

from openflowsheet.material.state import EvaluationState
from openflowsheet.thermo.coolprop_heos import CoolPropHeosProvider
from openflowsheet.thermo.iapws95 import Iapws95Provider
from openflowsheet.thermo.pr_c1 import PrC1Provider
from openflowsheet.thermo.wilson_ig_v2 import WilsonIdealGasProviderV2

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))  # collection order must not decide this import

import corpus_identity  # noqa: E402

pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")

#: (run set, run, composed method, the legacy provider class the run evaluates).
RUNS = [
    ("m02", "C1-FLASH-F1-M02-v1", "composed.pr-c1-v1", PrC1Provider),
    ("s11-gp", "GP-C1", "composed.wilson-ig-v2", WilsonIdealGasProviderV2),
    ("s11-th", "TH-C1", "composed.iapws95-v1", Iapws95Provider),
    ("s11-th", "TH-C2", "composed.coolprop-heos-v1", CoolPropHeosProvider),
]


@pytest.mark.parametrize(
    ("run_set", "name", "identifier", "legacy"), RUNS, ids=[r[1] for r in RUNS]
)
def test_e_f4_8_point_level_fresh_composition_equals_the_solver_side_values(
    run_set: str,
    name: str,
    identifier: str,
    legacy: type,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    if legacy is CoolPropHeosProvider:
        require_coolprop()  # the coolprop extra (S07 spec §17.4); CI installs it on Linux only
    recorded: list[tuple[str, Any, Any, Any]] = []
    for method in ("evaluate_phase", "flash"):
        original = getattr(legacy, method)

        def recording(
            self: Any, request: Any, context: Any, *, _o: Any = original, _m: str = method
        ) -> Any:
            result = _o(self, request, context)
            recorded.append((_m, request, context, result))
            return result

        monkeypatch.setattr(legacy, method, recording)
    with corpus_identity.pinned_threads():
        corpus_identity.solve(run_set, name, tmp_path / "bundle")
    monkeypatch.undo()
    assert recorded, f"{name} evaluated no {legacy.__name__}"
    provider = composed(identifier)
    check = Bitwise()
    for position, (method, request, context, expected) in enumerate(recorded):
        state = EvaluationState.from_stream_state(request.state)
        found = getattr(provider, method)(replace(request, state=state), context)
        results_equal(check, found, expected, identifier, f"{name}#{position}:{method}")
    ok = sum(result.status == "ok" for *_, result in recorded)
    print(
        f"E-F4-8 point {name} ({identifier}): {len(recorded)} solver-side results ({ok} ok), "
        f"{check.floats} floats bitwise equal"
    )
    assert ok >= 1 and check.floats >= 1
