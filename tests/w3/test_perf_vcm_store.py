"""PERF-VCM-a (DECISIONs PERF-VCM-2, PERF-VCM-3): the provider-wide P1-2 store is a no-op on VCM.

The Seider VCM case (`benchmarks/w3/revision.json`) run by `run_v2_compiled` under F6-compiled-v1
twice in one process: with exact reuse off (`exact_reuse_disabled()`: no store, every face call
computes) and on (the provider's store, read by every native flash and by the model's own reads).
`x`, the certificate document and the outcome are bitwise equal; with reuse on the solver's
provider store holds entries, and every fresh composition the verifier makes (I2) is a different
provider whose store is born empty.
"""

from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import coverage_matrix as cm  # type: ignore[import-not-found]  # noqa: E402

from benchmarks.perf.run import certificate_sha256, x_sha256  # noqa: E402
from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.phase.reuse import exact_reuse_disabled  # noqa: E402

REVISION: Final = ROOT / "benchmarks" / "w3" / "revision.json"


def _run(monkeypatch: pytest.MonkeyPatch, born: list[tuple[Any, int]]) -> Any:
    """One VCM run; `born` gets each verifier composition's provider and its store size at birth."""
    real = route.certify

    def certify(evidence: Any, policy: Any = None) -> Any:
        fresh = evidence.fresh_material

        def watched(*arguments: Any, **keywords: Any) -> Any:
            built = fresh(*arguments, **keywords)
            born.append((built[1], len(getattr(built[1], "exact_store", {}))))
            return built

        return real(dataclasses.replace(evidence, fresh_material=watched), policy)

    with monkeypatch.context() as patched:
        patched.setattr(route, "certify", certify)
        document = json.loads(REVISION.read_text(encoding="utf-8"))
        return route.run_v2_compiled(document, cm._store(), F6_COMPILED_V1)


def test_vcm_reuse_off_and_on_are_bitwise_equal_and_the_verifier_stores_start_empty(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    off_born: list[tuple[Any, int]] = []
    on_born: list[tuple[Any, int]] = []
    with exact_reuse_disabled():
        off = _run(monkeypatch, off_born)
    on = _run(monkeypatch, on_born)
    assert (on.result.outcome, on.certificate.verification_status) == ("CONVERGED", "VERIFIED")
    assert on.result.outcome == off.result.outcome
    assert x_sha256(off.result.x) == x_sha256(on.result.x)
    assert certificate_sha256(off.certificate) == certificate_sha256(on.certificate)
    solver = {id(c.provider): c.provider for c in on.problem.model._compositions.values()}
    assert any(len(getattr(p, "exact_store", {})) > 0 for p in solver.values())
    assert on_born and all(size == 0 for _, size in on_born)
    assert all(id(provider) not in solver for provider, _ in on_born)
    assert all(len(getattr(p, "exact_store", {})) == 0 for p, _ in off_born)
