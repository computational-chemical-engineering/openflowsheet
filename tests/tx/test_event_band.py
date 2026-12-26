"""The band of an event that reads algebraic columns (`docs/design/TX-design.md` 2.6, "Band";
R2 of `docs/derivations/F7-rulings.md`): ten times its scale times what the state is known to."""

from __future__ import annotations

import dataclasses
from typing import Any

import pytest
from cases import opened  # type: ignore[import-not-found]
from event_cases import drum, robertson_recorded  # type: ignore[import-not-found]

from openflowsheet.dynamic.corrector import CorrectorSettings
from openflowsheet.dynamic.reader import WatchReader
from openflowsheet.orchestrator.dynamic_policy import F7_DYNAMIC_V1

#: Without the floors of the kinds the band is that of the state alone.
BARE = dataclasses.replace(F7_DYNAMIC_V1, event_floors=dict.fromkeys(F7_DYNAMIC_V1.event_floors, 0))


def _bands(case: Any, noise: float, policy: Any = BARE) -> dict[str, float]:
    problem, start = case.problem, opened(case.problem, case.start).x
    reader = WatchReader(problem, case.posed(1.0).spec, policy, (), noise, (start, 0.0))
    return {key[1]: w.band for key, w in reader.read(start, 0.0, {}).items() if w.band is not None}


@pytest.mark.parametrize(
    ("rtol", "noise"), [(1e-10, 1e-11), (1e-6, 1e-11), (4e-5, 1e-11), (1e-4, 6e-11), (1e-3, 6e-9)]
)
def test_the_band_of_the_drums_events(rtol: float, noise: float) -> None:
    case = drum()
    found = _bands(case, case.settings(rtol).event_noise)
    assert found == pytest.approx(dict.fromkeys(("vapour_appears", "vapour_vanishes"), 10 * noise))


def test_with_a_jacobian_per_iteration_it_is_the_corrector_s_own() -> None:
    assert set(_bands(drum(), CorrectorSettings().event_noise).values()) == {1e-12}


def test_a_function_of_a_differential_column_has_its_floor_only() -> None:
    case = robertson_recorded()
    noise = case.settings(1e-3).event_noise
    assert _bands(case, noise) == {"C_rises": 0.0}
    floor = F7_DYNAMIC_V1.event_floor("amount")
    assert _bands(case, noise, F7_DYNAMIC_V1) == {"C_rises": 10.0 * floor}
