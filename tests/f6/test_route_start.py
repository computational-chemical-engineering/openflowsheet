"""F6-W5b6b tasks 1-2: the route's start and its text parameters (ADR 0065 D8, D16; E-F6-4).

- CYC (finding F6-W5b1-F5; DECISION F6-W5b6b-1): `_start` seeds a `unit_code` outlet from the
  unit's own `reseed`, so `std.mixer` and `std.heater` run through `run_v2_compiled`: their D16
  cases on `composed.coolprop-heos-v1` and `composed.iapws95-v1` are `VERIFIED` in one attempt,
  and the heater's start outlet is ĥ_in + Q/ṁ_in bitwise with Q at its specification's value.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import coverage_matrix as cm  # type: ignore[import-not-found]  # noqa: E402
from s07_coolprop_support import require_coolprop  # noqa: E402

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.std import stream  # noqa: E402

METHODS: Final = ("composed.coolprop-heos-v1", "composed.iapws95-v1")


def _case(unit_id: str, method_id: str) -> tuple[dict[str, Any], str]:
    registry = cm._builtin_registry()  # noqa: SLF001
    unit = registry.resolve("unit_model", unit_id)
    method = registry.resolve("property_method", method_id)
    return cm.run_case(unit, method, cm.load_bases())


@pytest.mark.parametrize("method_id", METHODS)
@pytest.mark.parametrize("unit_id", ["std.mixer", "std.heater"])
def test_a_unit_code_outlet_starts_and_the_case_is_verified(unit_id: str, method_id: str) -> None:
    if method_id == "composed.coolprop-heos-v1":
        require_coolprop()  # the coolprop extra (S07 spec §17.4); CI installs it on Linux only
    outcome, _ = _case(unit_id, method_id)
    assert outcome == {"status": "VERIFIED", "outcome": "CONVERGED", "attempts": 1, "failing": []}


def test_the_heater_starts_at_its_own_reseed(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[tuple[Any, np.ndarray]] = []
    start = route._start  # noqa: SLF001

    def recorded(problem: Any) -> np.ndarray:
        x0 = start(problem)
        seen.append((problem, x0))
        return x0

    monkeypatch.setattr(route, "_start", recorded)
    outcome, _ = _case("std.heater", "composed.iapws95-v1")
    assert outcome["status"] == "VERIFIED"
    problem, x0 = seen[0]
    values = dict(zip(problem.variable_ids, (float(v) for v in x0), strict=True))
    (terms,) = (t for t in problem.topology.terms if t.model_id == "std.heater")
    (inlet,), (outlet,) = terms.inlets, terms.outlets
    into, out = stream(problem.topology.layouts[inlet]), stream(problem.topology.layouts[outlet])
    (duty,) = terms.duties
    assert values[duty] == 1000.0
    assert values[out.h] == values[into.h] + 1000.0 / into.mass_flow(values)
    assert values[out.pressure] == values[into.pressure]
    assert [values[a] for a in out.amounts] == [values[a] for a in into.amounts]
