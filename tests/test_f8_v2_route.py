"""LINE07-slice SL-18b (F8-WO6 and the public v2-compiled route; D-S5).

Item 1, the dispatch (`application.validation.v2_admission`): a v2 revision that lowers runs the
v1 path; one that does not and the v2 compiler admits is `compiled` (FB-04); otherwise it is
refused with F2's errors and the compiler's (DECISION F8-SL18b-1; the changed expectations are in
`tests/test_f2_amendment9.py`).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Final

from openflowsheet.application.validation import (
    V2_COMPILED_COUNTS_ABSENT,
    V2_COMPILED_MESSAGE,
    v2_admission,
    validate,
)
from openflowsheet.revision_v2 import parse

ROOT: Final = Path(__file__).resolve().parents[1]
FB04: Final = ROOT / "benchmarks/f5/fb04"


def _fb04() -> dict[str, Any]:
    document: dict[str, Any] = json.loads((FB04 / "revision.json").read_text(encoding="utf-8"))
    return document


def _now() -> str:
    return "2026-11-30T00:00:00Z"


def test_d_s5_fb04_is_compiled_with_no_refusal() -> None:
    admission = v2_admission(parse(_fb04()))
    assert admission.outcome == "compiled"
    assert admission.lowered is None
    assert admission.refusals == ()


def test_d_s5_validate_reports_a_compiled_revision_ready() -> None:
    report = validate(_fb04(), "simulation", now=_now)
    assert report.status == "READY_FOR_SIMULATION"
    (check,) = report.checks
    assert (check.id, check.result, check.message) == ("SCHEMA-01", "PASS", V2_COMPILED_MESSAGE)
    assert report.structural_counts is None
    assert report.structural_counts_absent_reason == V2_COMPILED_COUNTS_ABSENT


def test_d_s5_a_compiler_refusal_refuses_with_f2_and_the_compiler() -> None:
    """FB-04 under a default property method no registry holds does not lower and the compiler
    refuses it (`construct_unavailable(property_methods, F6-WO5)`): `refused`, the refusals
    F2's and the compiler's, unique and sorted."""
    document = _fb04()
    document["property_methods"] = {"default": "no-such-method", "overrides": []}
    admission = v2_admission(parse(document))
    assert admission.outcome == "refused"
    assert admission.lowered is None
    codes = {coded.code for coded in admission.refusals}
    assert "construct_unavailable" in codes
    keys = [coded.sort_key() for coded in admission.refusals]
    assert keys == sorted(set(keys))
