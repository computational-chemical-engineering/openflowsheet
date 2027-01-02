"""The last start of a v2 run (X28F-WO3; ADR 0065 Amendment 15; `docs/design/X28F-bound.md` 4.1 step
5): the first start's state again, with K03 §5.3 (f) and (g) on, after every other start has failed.

The case is a reactor of given conversion whose two reactants run out together, with a part of its
outlet returned. Its answer is the same reactor without the loop: what leaves the plant is the same.
"""

from __future__ import annotations

import json
from typing import Any

import pytest
from test_x13_second_start import SHIFT, with_a_recycle
from unit_support import document, quantity, run

from openflowsheet.application import v2_compiled_run as route
from openflowsheet.application.v2_repropagation import REPROPAGATED

LAST = "last_start_used"


def shift_reactor(h2o: float, returned: float | None = None, h2o_hint: float | None = None) -> Any:
    """CO 1 mol/s and `h2o` at 500 K, all CO converted; `returned`: the part that comes back."""
    feed = {"CO": 1.0, "H2O": h2o, "CO2": 0.05, "H2": 0.05}
    made = document(
        "std.conversion_reactor",
        tuple(SHIFT),
        [(feed, 500.0)],
        2.0e5,
        reactions={"r1": SHIFT},
        parameters={"key": "CO", "conversion": quantity("dimensionless", "1", 1.0)},
    )
    if returned is None:
        return made
    made = with_a_recycle(made, returned, 500.0)
    if h2o_hint is not None:
        (tear,) = (c for c in made["connections"] if "initialization_hint" in c)
        tear["initialization_hint"]["S4@fluid~n[H2O]"]["value"] = h2o_hint
    return made


def flows(found: Any, connection: str) -> dict[str, float]:
    return {c: found.state()[f"{connection}@fluid~n[{c}]"] for c in SHIFT}


def later(found: Any) -> int:
    return sum(a.opening_source == REPROPAGATED for a in found.result.attempts)


@pytest.fixture(scope="module")
def alone() -> dict[str, float]:
    found = run(shift_reactor(1.0))
    assert found.certificate.verification_status == "VERIFIED"
    assert LAST not in {n.code for n in found.notices}
    return flows(found, "S")


def _the_loop_is_the_reactor(found: Any, alone: dict[str, float]) -> None:
    assert (found.result.outcome, found.certificate.verification_status) == (
        "CONVERGED",
        "VERIFIED",
    )
    assert flows(found, "S5") == pytest.approx(alone, rel=0, abs=1e-8)
    assert alone == pytest.approx({"CO": 0.0, "H2O": 0.0, "CO2": 1.05, "H2": 1.05}, abs=1e-8)


def _last_start_only(monkeypatch: pytest.MonkeyPatch) -> None:
    always = property(lambda _: True, lambda *_: None)
    monkeypatch.setattr(route.V2Problem, "last_start", always, raising=False)


@pytest.mark.parametrize("hint", [None, 5.0])
def test_a_stoichiometric_reactor_in_a_loop_is_solved(
    hint: float | None, alone: dict[str, float]
) -> None:
    """Which start gets there depends on the processor's rounding; the notice says which it was."""
    found = run(shift_reactor(1.0, 0.5, hint))
    _the_loop_is_the_reactor(found, alone)
    codes = [n.code for n in found.notices]
    if found.problem.last_start:
        assert codes == [LAST]
        assert found.result.attempts[0].core_outcome == "BOUND_BLOCKED"
    else:
        assert codes in ([], ["empty_start_used"])


@pytest.mark.parametrize("hint", [None, 5.0])
def test_a_stoichiometric_reactor_in_a_loop_is_found_by_the_last_start(
    hint: float | None, alone: dict[str, float], monkeypatch: pytest.MonkeyPatch
) -> None:
    _last_start_only(monkeypatch)
    _the_loop_is_the_reactor(run(shift_reactor(1.0, 0.5, hint)), alone)


def test_control_tolerances_of_0_refuse_it(monkeypatch: pytest.MonkeyPatch) -> None:
    """The next step at the answer is rounding: judged against 0, the last start gives no result.
    On some processors an earlier start solves this case; the last one is not asked then."""
    given = route.V2Problem.hold_blocked.fget
    assert given is not None
    monkeypatch.setattr(
        route.V2Problem,
        "hold_blocked",
        property(lambda self: None if given(self) is None else dict.fromkeys(given(self), 0.0)),
    )
    found = run(shift_reactor(1.0, 0.5))
    assert not (found.problem.last_start and found.result.converged)


def _told(found: Any) -> str:
    codes = [n.code for n in found.notices]
    return json.dumps([found.artifacts, codes], sort_keys=True, default=str)


def test_too_little_water_reports_the_first_result_unchanged(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """No state without a negative flow: the last start runs and fails."""
    with monkeypatch.context() as patch:
        patch.setattr(route, "repropagated", lambda *_: None)
        today = run(shift_reactor(0.9, 0.5, 5.0))
    lasts, solved = [], route._solved_from  # noqa: SLF001

    def recorded(problem: Any, start: Any) -> Any:
        found = solved(problem, start)
        lasts.append((problem.last_start, start.tobytes(), found.outcome))
        return found

    monkeypatch.setattr(route, "_solved_from", recorded)
    ours = run(shift_reactor(0.9, 0.5, 5.0))
    assert ours.result.outcome == "BOUND_BLOCKED"
    assert [last for last, *_ in lasts] == [False] * (len(lasts) - 1) + [True]
    assert lasts[-1][1] == lasts[0][1]  # the first start's state
    assert lasts[-1][2] != "CONVERGED"
    assert ours.result.x.tobytes() == today.result.x.tobytes()
    assert ours.result.render() == today.result.render()
    assert ours.result.counters == today.result.counters
    assert _told(ours) == _told(today)
    assert later(ours) == 0
