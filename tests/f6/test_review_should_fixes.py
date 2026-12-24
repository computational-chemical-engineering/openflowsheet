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
from test_w3_signals import _signal, _two_trains  # noqa: E402

from openflowsheet.application.v2_compiled_run import run_v2_compiled  # noqa: E402
from openflowsheet.phase.types import FlashError  # noqa: E402
from openflowsheet.revision_v2 import parse  # noqa: E402
from openflowsheet.units_v2.binding import _multiplicity_refusals, admit, v2_units  # noqa: E402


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


def _rendered(refusals: Any) -> list[str]:
    return [f"{r.code}({', '.join(r.params.values())})" for r in refusals]


def _refusals(document: dict[str, Any]) -> list[str]:
    return _rendered(admit(parse(document)))


def test_s3_two_material_streams_on_an_inlet_are_refused() -> None:
    """`std.heater.inlet` has multiplicity 1; the run raised `ValueError` after `compiled`."""
    document = _two_trains()
    assert _refusals(document) == []
    (feed,) = [c for c in document["connections"] if c["id"] == "S7"]
    feed["to"] = {"instance": "E-101", "port": "inlet"}
    assert "port_multiplicity_unsupported(S7, E-101.inlet)" in _refusals(document)


def test_s3_a_port_of_many_takes_two_streams() -> None:
    units = v2_units()
    ((model, version),) = [key for key in units if key[0] == "std.mixer"]
    instances = [{"id": "M", "model": {"id": model, "version": version}}]
    connections = [
        {
            "id": f"S{k}",
            "kind": "material",
            "from": {"instance": f"F{k}", "port": "outlet"},
            "to": {"instance": "M", "port": "inlet"},
        }
        for k in (1, 2)
    ]
    document = {"instances": instances, "connections": connections}
    assert _multiplicity_refusals(document, units) == []
    connections[1]["from"], connections[0]["from"] = ({"instance": "M", "port": "outlet"},) * 2
    assert _rendered(_multiplicity_refusals(document, units)) == [
        "port_multiplicity_unsupported(S2, M.outlet)"
    ]
