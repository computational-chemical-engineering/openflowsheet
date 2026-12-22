"""The F6 review's S3, S4 and S5 (`docs/reviews/F6-review.md`; LINE07 F6-FIX): refusals that were
missing or untyped."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "w3"))

from sheet_method import RUN_POLICY  # noqa: E402
from test_review_fixes import _second  # noqa: E402
from test_route_derived import flash_t_revision, sheet_route  # noqa: E402, F401
from test_std_flash import FEED_1  # noqa: E402
from test_w3_signals import _signal  # noqa: E402

from openflowsheet.application.v2_compiled_run import run_v2_compiled  # noqa: E402
from openflowsheet.phase.types import FlashError  # noqa: E402


def test_s5_a_vapour_t_into_a_second_drum_ends_typed(
    sheet_route: dict[str, Any],  # noqa: F811
) -> None:
    """FINDING F6-WO7e-F1's case: the drum at 340 K, its vapour's T into the second drum's T
    specification, whose X input starts at 0.0. It raised `LinAlgError`, from `phase.trials`."""
    document = flash_t_revision(FEED_1, 340.0)
    for part, entries in _second(flash_t_revision(FEED_1, 350.0), "2").items():
        document[part] = [*document[part], *entries]
    probe = {"derived": "T", "version": "1.0.0", "stream": "V"}
    signal = _signal("C1", probe, {"specification": "fls_t2"}, "temperature")
    document["connections"].append(signal)
    run = run_v2_compiled(document, None, RUN_POLICY)  # type: ignore[arg-type]
    print(f"\n{run.result.outcome} {run.certificate.verification_status}: {run.result.message}")
    assert run.result.outcome == "EVALUATION_ERROR"
    assert run.certificate.verification_status != "VERIFIED"
    assert "Eigenvalues did not converge" in str(run.result.message)


def test_s5_the_stability_matrix_without_eigenvalues_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The other call, `stability_matrix`'s: a planted `LinAlgError`."""
    from types import SimpleNamespace

    def failing(_: Any) -> Any:
        raise np.linalg.LinAlgError("Eigenvalues did not converge")

    # the package exports a function of the module's name
    stability = importlib.import_module("openflowsheet.phase.stability")
    point = SimpleNamespace(d_ln_phi=np.zeros((2, 2)), root=0)
    monkeypatch.setattr(stability, "evaluate_point", lambda *_: point)
    monkeypatch.setattr(np.linalg, "eigh", failing)
    with pytest.raises(FlashError, match="LIQUID at T 300.0 K, P 100000.0 Pa refused"):
        stability.stability_matrix(None, "LIQUID", 300.0, 1e5, np.array([0.5, 0.5]), 0)  # type: ignore[arg-type]
