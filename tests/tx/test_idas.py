"""TX-A16: "agrees with IDAS" (`docs/derivations/TX-registration.md` section 5). IDAS runs on the
rows of the registration's own scripts, the owned integrator on those of `event_cases.py`."""

from __future__ import annotations

import functools
import sys
from typing import Any

import pytest
from cases import SCRIPTS  # type: ignore[import-not-found]
from registered import CASES, events_of, registered  # type: ignore[import-not-found]

sys.path.append(str(SCRIPTS))
import tx_cases  # type: ignore[import-not-found]  # noqa: E402
import tx_idas_probe  # type: ignore[import-not-found]  # noqa: E402

pytestmark = pytest.mark.filterwarnings("ignore::FutureWarning")
C = 100.0
TIGHT = 1e-10
#: TX-5 is judged up to its drain; what IDAS does after it is X26's.
LAST = {"TX-5": 120.0}


@functools.cache
def _idas(case_id: str) -> dict[str, Any]:
    """IDAS's run at 1e-10: the columns by name on the grid, and the instants of the events."""
    case = tx_cases.CASES[case_id]
    found = tx_idas_probe.Runner(case, TIGHT).run()
    last = LAST.get(case_id, float("inf"))
    grid = {
        t: dict(zip(case.columns, map(float, x), strict=True))
        for t, x in found["grid"].items()
        if t <= last
    }
    return {"grid": grid, "events": found["events"]}


def _apart(case_id: str, other: Any) -> float:
    """E of IDAS's run against `other(t)`, the columns by name."""
    scales = {name: float(s) for name, s in tx_cases.CASES[case_id].scales.items()}
    return max(
        abs(x[name] - other(t)[name]) / scale
        for t, x in _idas(case_id)["grid"].items()
        for name, scale in scales.items()
    )


@pytest.mark.parametrize("case_id", CASES)
def test_idas_meets_the_reference(case_id: str) -> None:
    """Condition 1: without it the comparison is invalid."""
    grid = tx_idas_probe.REF["cases"][case_id]["grid"]
    reference = {float(t): {k: float(v or 0.0) for k, v in x.items()} for t, x in grid.items()}
    assert _apart(case_id, reference.__getitem__) <= C * TIGHT


@pytest.mark.parametrize("rtol", (1e-6, 1e-8))
@pytest.mark.parametrize("case_id", CASES)
def test_the_owned_integrator_agrees(case_id: str, rtol: float) -> None:
    """Conditions 2 and 3."""
    made = registered(case_id, rtol)
    names = made.case.problem.variable_ids
    own = functools.cache(lambda t: dict(zip(names, map(float, made.at(t)), strict=True)))
    assert _apart(case_id, own) <= C * rtol

    expected, instants = events_of(case_id), _idas(case_id)["events"]
    found = [t for _, t, _ in made.events] or [made.result.rows[-1].t] * len(instants)
    if made.events:
        assert [name for name, _, _ in made.events] == [event["id"] for event in expected]
        case = tx_cases.CASES[case_id]
        assigned = {event.id: event.assign for event in case.events}
        for name, _, states in made.events:
            assert {k: states[k] for k in assigned[name]} == assigned[name]
    for t, other, event in zip(found, instants, expected, strict=True):
        assert abs(t - other) <= C * rtol * float(event["tau_e"])
