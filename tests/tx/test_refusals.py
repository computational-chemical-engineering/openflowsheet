"""A refusal of the flowsheet itself that is met in a run is its typed end (F7-MRG-A, TX-MRG-A)."""

from __future__ import annotations

from typing import Any

import pytest
from documents import bound, flowsheet  # type: ignore[import-not-found]
from drum_runs import drum  # type: ignore[import-not-found]
from flow_cases import gas_into_liquid  # type: ignore[import-not-found]
from stored_runs import opened_drum  # type: ignore[import-not-found]

from openflowsheet.application import v2_compiled_run
from openflowsheet.dynamic import entering
from openflowsheet.dynamic.stepper import Along, StepSettings, run
from openflowsheet.material.model import MaterialModel, StatePointRefusedError
from openflowsheet.registry.tokens import Coded


def test_a_second_phase_in_a_unit_with_rates_ends_the_run(monkeypatch: pytest.MonkeyPatch) -> None:
    """TX-4, whose liquid gets a vapour at 357.86 s, with the drum read as a unit with rates: 0.8
    has none that holds amounts. The refusal is the product's, and names the unit."""
    monkeypatch.setattr(v2_compiled_run, "is_kinetic", lambda binding: binding.instance == "drum")
    result = flowsheet(bound("TX-4"), "TX-4", 1e-6).result
    assert result.end is not None
    assert result.end.code == "reaction_phase_ambiguous"
    assert result.end.params["instance"].startswith("drum")
    assert result.rows[-1].t == pytest.approx(357.8583, abs=1e-3)


_REFUSED = Coded("anchor_unavailable", {"point": "planted"})


def _refusing(*given: Any) -> Any:
    raise StatePointRefusedError(_REFUSED)


def test_a_kernel_that_refuses_a_point_names_no_set(monkeypatch: pytest.MonkeyPatch) -> None:
    """Nitrogen enters liquid ammonia: the kernel is asked for the set with it."""
    monkeypatch.setattr(MaterialModel, "discover", _refusing)
    result = gas_into_liquid(1e-4, 0.0).result
    assert result.end is None or isinstance(result.end, Coded)
    problem: Any = type("Problem", (), {"model": type("Model", (), {"discover": _refusing})()})()
    assert entering.kernel_set(problem, "p", ()) is None


def test_a_point_that_is_refused_in_a_step_ends_the_run(monkeypatch: pytest.MonkeyPatch) -> None:
    given, opening = opened_drum(drum(0.2, [], 5.0))
    seen: list[float] = []

    def after(state: Any) -> None:
        seen.append(state.t)
        if state.t >= 2.0:
            monkeypatch.setattr(MaterialModel, "evaluate", _refusing)

    result = run(given, opening, StepSettings(1.0), Along(after))
    assert result.end == _REFUSED and result.rows[-1].t == seen[-1] == 2.0


def test_another_error_is_not_swallowed(monkeypatch: pytest.MonkeyPatch) -> None:
    given, opening = opened_drum(drum(0.2, [], 5.0))

    def broken(state: Any) -> None:
        if state.t >= 2.0:
            raise ValueError("a fault of the program")

    with pytest.raises(ValueError, match="a fault of the program"):
        run(given, opening, StepSettings(1.0), Along(broken))
