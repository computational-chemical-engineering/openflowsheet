"""ADR 0064 Amendment 11 (F6-SAT ruling 1, item 4), SAT.A8: a signature opened again only when its
opening shows progress.

`TurbineToy` (`test_contract_v2`) with a routing and a `labelled` set, its solve stopped where
`decide` has just ended `ACTIVE_SET_CYCLING`: frozen {VAPOR, LIQUID}, the conversion back to the
attempted {VAPOR}. The norm r the re-opened state has is the toy's own; the norm r0 at {VAPOR}'s
last opening is set, so that each ratio r / r0 is the registered one: 1.352 / 0.659 (T03's PHS-05)
and 0.11 end the solve with today's message and every opening as it was, 0.09 opens the attempt.
"""

from __future__ import annotations

import dataclasses
import sys
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_contract_v2 import (  # type: ignore[import-not-found]  # noqa: E402
    INSTANCE,
    LIQUID,
    P_OUT,
    POINT,
    POLICY,
    VAPOR,
    TurbineToy,
    _start,
)

import openflowsheet.phase.contract as contract  # noqa: E402
from openflowsheet.orchestrator.phase_contract import (  # noqa: E402
    Conversion,
    Decision,
    OpeningRefusal,
)
from openflowsheet.phase.contract import (  # noqa: E402
    PHASE_ROUTING,
    PHASE_SET,
    ZERO_FLOW_FORM,
    Slot,
    core_signature,
)
from openflowsheet.units_v2.routing import Assignment, Routed  # noqa: E402

PROGRESS: Final = dataclasses.replace(POLICY, cycle_rule=contract.WITHOUT_PROGRESS)
UNIT: Final = "drum"


class RoutedToy(TurbineToy):  # type: ignore[misc]
    """The toy with a routing whose assignment follows the pressure and a re-seed that unmarks."""

    def __init__(self) -> None:
        super().__init__(P_OUT)
        self.coordinates = (*self.coordinates, (PHASE_ROUTING, UNIT))
        self.labelled = frozenset({"nL_O"})
        self.assignments: dict[str, Any] = {}

    def phase_routing(self, instance: str, x: Any) -> Routed:
        found = tuple(self.model.signature(POINT) or ())
        return Routed(Assignment(found, (), (), (("vapor", found),)), near_threshold=found)

    def open_routing(self, instance: str, assignment: Any) -> None:
        self.assignments[instance] = assignment

    def reopen(self, x: Any, present: frozenset[str]) -> Any:
        self.labelled = frozenset()
        return x

    def mark_labelled(self, labelled: frozenset[str]) -> None:
        self.labelled = labelled


def _cycled(policy: Any = PROGRESS) -> tuple[Any, Decision, float]:
    """The run at the cycling decision, that decision and the norm r of the re-opened state."""
    toy = RoutedToy()
    run = contract._Run(toy, policy)  # noqa: SLF001
    x = np.array(_start())
    run.frozen, x = contract._open(run, x)  # noqa: SLF001
    vapour = run.remember(run.frozen)
    r = run.scaled_norm(toy.residual(x))
    two = x.copy()
    two[0] = P_OUT
    target = tuple(
        dataclasses.replace(s, value=(VAPOR, LIQUID)) if s.coordinate == PHASE_SET else s
        for s in run.frozen
    )
    run.frozen, _ = contract._reopen(run, target, two)  # noqa: SLF001
    toy.labelled = frozenset({"nL_O"})
    # the conversion keeps every other coordinate as frozen, the routing included
    back = tuple(
        dataclasses.replace(s, value=(VAPOR,)) if s.coordinate == PHASE_SET else s
        for s in run.frozen
    )
    core = run.remember(back)
    assert core_signature(back) != vapour  # the routing followed the set at this opening
    conversion = Conversion(signature=core, opening=x, source="phase_rejected_trial", cause="test")
    return run, contract._cycling(conversion), r  # noqa: SLF001


def _held(run: Any) -> tuple[Any, ...]:
    toy = run.problem
    return (
        run.model.signature(POINT),
        run.model.openings([POINT]),
        dict(toy.assignments),
        toy.labelled,
        dict(run.near_threshold),
        run.forms,
        run.frozen,
    )


@pytest.mark.parametrize("ratio", [1.352 / 0.659, 0.11])
def test_sat_a8_a_return_without_progress_ends_the_solve_and_undoes_the_opening(
    ratio: float,
) -> None:
    run, cycling, r = _cycled()
    run.opened_at[cycling.conversion.signature] = r / ratio
    before = _held(run)
    opened, decision = contract._recurrence(run, cycling)  # noqa: SLF001
    assert opened is None and decision is cycling
    assert (decision.outcome, decision.kind) == ("ACTIVE_SET_CYCLING", "terminal")
    assert decision.message.startswith("active_set_cycling(") and decision.message.endswith("test)")
    assert _held(run) == before


def test_sat_a8_a_return_with_progress_opens_the_attempt() -> None:
    run, cycling, r = _cycled()
    run.opened_at[cycling.conversion.signature] = r / 0.09
    before = _held(run)
    opened, decision = contract._recurrence(run, cycling)  # noqa: SLF001
    assert opened is not None
    assert (decision.kind, decision.message) == ("restart", "phase_update(test)")
    assert run.model.signature(POINT) == ("VAPOR",) and _held(run) != before
    assert next(s.value for s in opened[0] if s.coordinate == PHASE_SET) == (VAPOR,)


def test_the_other_ends_of_the_rule(monkeypatch: pytest.MonkeyPatch) -> None:
    """The declared rule only; the controllers' exhaustion first; `phase_set` entries only; a
    refused opening check; a signature with no recorded opening."""

    def refused(run: Any, cycling: Decision) -> bool:
        before = _held(run)
        found = contract._recurrence(run, cycling)  # noqa: SLF001
        return found[0] is None and found[1] is cycling and _held(run) == before

    run, cycling, r = _cycled(POLICY)
    run.opened_at[cycling.conversion.signature] = 1e3 * r
    assert POLICY.cycle_rule == "no_repeated_signature" and refused(run, cycling)

    run, cycling, r = _cycled()
    assert refused(run, cycling)  # nothing recorded: no progress to show
    signature = cycling.conversion.signature
    run.opened_at[signature] = 1e3 * r
    run.exhausted = signature
    assert refused(run, cycling)
    run.exhausted = None
    target = run.signatures[signature]
    run.signatures[signature] = tuple(
        Slot(ZERO_FLOW_FORM, INSTANCE, "present") if s.coordinate == ZERO_FLOW_FORM else s
        for s in target
    )
    assert refused(run, cycling)
    run.signatures[signature] = target
    with monkeypatch.context() as patch:
        patch.setattr(run, "opening_check", lambda conversion: OpeningRefusal("finite", "P_O"))
        assert refused(run, cycling)
    assert contract._recurrence(run, cycling)[0] is not None  # noqa: SLF001
