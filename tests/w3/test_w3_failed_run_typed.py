"""W3-WO6b step 2 (FINDING W3-WO6-F1; DECISION W3-WO6b-1): a failed solve ends in its typed outcome.

With the start before W3-WO6b step 1 (reactors and T-mode heaters through `_unit_code_start`:
ξ = 0, ĥ_O = ĥ_I) the VCM case's solve fails `LINE_SEARCH_FAILED` and the certificate's capture
then evaluates `P-100#isen` (PS, FLUID + FLUID.2) at pure EDC, where the fixed-set Newton's
system is singular. That raised an untyped `numpy.linalg.LinAlgError` out of `run_v2_compiled`;
now the Newton raises its `FlashError`, the material model its `DomainError`, the capture records
the point's claim as absent, and the run returns the solve's outcome uncertified.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import coverage_matrix as cm  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402

CASE: Final = ROOT / "benchmarks" / "w3" / "revision.json"


def test_the_pre_step_1_start_fails_typed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(route, "_STARTS", {route.SEPARATOR: route._separator_start})  # noqa: SLF001
    found = route.run_v2_compiled(
        json.loads(CASE.read_text("utf-8")),
        cm._store(),  # noqa: SLF001
        F6_COMPILED_V1,
    )
    assert found.result.outcome == "LINE_SEARCH_FAILED"
    document = found.certificate.as_document()
    assert document["verification_status"] != "VERIFIED"
    assert "P-100#isen: fixed-set Newton: singular step" in json.dumps(document)
