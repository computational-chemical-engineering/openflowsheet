"""D9 in the last start (ADR 0065 Amendment 15; X28F-WO4; `docs/design/X28F-bound.md` 4.4): the open
assignment stands where the routed point's flash finds a proper part of the set that the point
holds, and its tm is below -1e-12 and within its tolerance. Everywhere else the answer is that of
the flash, as in every other start.

The problem is the solved one of `test_cold_recycle` at 35554.664 W, just above the bubble point:
the drum holds two phases (4.3e-8 mol/s of vapour), its flash finds the liquid alone at tm -9.58e-9.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import Any

import pytest
from probe_cold_recycle import doc, document

from openflowsheet.application import v2_compiled_run as v2
from openflowsheet.material.phase_id import PhaseId
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.units_v2.routing import Assignment, assign

DUTY = 35554.664
DRUM, POINT = "drum", "drum#drum"
BOTH = ("FLUID", "FLUID.2")


@pytest.fixture(scope="module")
def solved() -> Any:
    run = v2.run_v2_compiled(document(DUTY), doc.stack({}), F6_COMPILED_V1)
    assert run.problem.last_start
    assert run.problem.model.signature(POINT) == BOTH
    return run


class Asked:
    """The routing of the solved problem with parts of what it reads replaced."""

    def __init__(self, run: Any, patch: pytest.MonkeyPatch) -> None:
        self.problem, self.x, self.patch = run.problem, run.result.x, patch
        inputs = self.problem.point_inputs(POINT, self.x)
        self.flash = self.problem.model.discover(POINT, inputs)
        self.opened: Assignment = self.problem._assignments[DRUM]  # noqa: SLF001
        patch.setattr(self.problem, "within", {})

    def given(
        self,
        *,
        tm: float | None = -9.58e-9,
        near: bool = True,
        found: Sequence[str] = ("FLUID",),
        holds: Sequence[str] = BOTH,
        opened: Sequence[str] | None = BOTH,
        q: float = 0.5,
    ) -> Asked:
        (phase,) = self.flash.phases
        flash = replace(
            self.flash,
            phases=tuple(replace(phase, phase=_phase(name), q=q) for name in found),
            stability=replace(self.flash.stability, tm_min=tm, near_threshold=near),
        )
        routing = self.opened.routing
        assert routing is not None
        assignments = (
            {} if opened is None else {DRUM: assign(routing, opened[1:], opened[:1], (), opened)}
        )
        self.patch.setattr(self.problem.model, "discover", lambda *_: flash)
        self.patch.setattr(self.problem.model, "signature", lambda _: tuple(holds))
        self.patch.setattr(self.problem, "_assignments", assignments)
        return self

    def routed(self) -> Any:
        return self.problem.phase_routing(DRUM, self.x)

    def todays(self) -> Any:
        """The routing with the last start's flag off."""
        with pytest.MonkeyPatch.context() as off:
            off.setattr(self.problem, "last_start", False)
            return self.routed()

    def stands(self) -> bool:
        """Whether the open assignment is the answer; `within` must say the same."""
        today, ours = self.todays(), self.routed()
        stands = POINT in self.problem.within
        expected = self.problem._assignments[DRUM] if stands else today.assignment  # noqa: SLF001
        assert ours.assignment == expected
        assert ours.near_threshold == today.near_threshold
        return stands


def _phase(name: str) -> PhaseId:
    family, _, ordinal = name.partition(".")
    return PhaseId(family, None, int(ordinal or 1))


@pytest.fixture
def asked(solved: Any, monkeypatch: pytest.MonkeyPatch) -> Asked:
    return Asked(solved, monkeypatch)


#: What the routing reads, and whether the open assignment stands.
CASES: dict[str, tuple[dict[str, Any], bool]] = {
    "the flash drops a phase within its tolerance": ({}, True),
    "tm just beyond rounding": ({"tm": -1.1e-12}, True),
    "tm at the limit of rounding": ({"tm": -1e-12}, False),
    "tm is rounding": ({"tm": -4e-16}, False),
    "tm is 0": ({"tm": 0.0}, False),
    "tm is above 0 and within the tolerance": ({"tm": 9e-9}, False),
    "the flash is sure of one phase": ({"tm": 0.11, "near": False}, False),
    "tm is beyond the tolerance": ({"tm": -2e-8, "near": False}, False),
    "the flash has no tm": ({"tm": None}, False),
    "the flash finds the held set": ({"found": BOTH}, False),
    "the flash finds a phase more": ({"found": BOTH, "holds": BOTH[:1], "opened": BOTH[:1]}, False),
    "one phase against another": (
        {"found": ("LIQUID",), "holds": ("VAPOR",), "opened": ("VAPOR",)},
        False,
    ),
    "one phase that is not of the set": ({"found": ("LIQUID",)}, False),
    "a part of the set and another phase": ({"found": ("FLUID", "LIQUID")}, False),
    "the open assignment is of a smaller set": ({"opened": BOTH[:1]}, False),
    "the open assignment is of a larger set": ({"opened": (*BOTH, "FLUID.3")}, False),
    "no assignment is open": ({"opened": None}, False),
}  # fmt: skip


@pytest.mark.parametrize(("read", "stands"), CASES.values(), ids=CASES)
def test_when_the_open_assignment_stands(read: dict[str, Any], stands: bool, asked: Asked) -> None:
    assert asked.given(**read).stands() is stands


def test_at_the_solved_state_the_held_set_stands(solved: Any, asked: Asked) -> None:
    """No part replaced: the flash at the answer leaves the vapour out."""
    assert asked.todays().assignment.port("vapor") == ()
    assert asked.stands()
    assert asked.routed().assignment.port("vapor") != ()
    assert asked.problem.within == {POINT: asked.flash.stability.tm_min}
    assert asked.flash.stability.tm_min == pytest.approx(-9.585e-9, abs=1e-12)


def test_within_holds_the_last_call_only(asked: Asked) -> None:
    asked.given(tm=-3e-9).routed()
    assert asked.problem.within == {POINT: -3e-9}
    asked.given(tm=3e-9).routed()
    assert asked.problem.within == {}


def test_the_flags_are_those_of_the_flash(asked: Asked) -> None:
    routed = asked.given(q=1.0).routed()
    assert POINT in asked.problem.within
    assert routed.near_threshold == ("q(FLUID)",)


def test_without_the_flag_nothing_stands(asked: Asked) -> None:
    """Every other start: the flash's one phase, whatever is open."""
    today = asked.given().todays()
    assert asked.problem.within == {}
    assert today.assignment.order == ("FLUID",)
    assert today.assignment != asked.problem._assignments[DRUM]  # noqa: SLF001


type Rule = Callable[[Assignment, Sequence[str], Any], bool]


def _found(flash: Any) -> set[str]:
    return {p.phase.render() for p in flash.phases}


def _tm(flash: Any) -> float:
    return 1.0 if flash.stability.tm_min is None else flash.stability.tm_min


def _without(part: str) -> Rule:
    """The rule without one of its conditions, or with a looser one in its place."""

    def rule(opened: Assignment, holds: Sequence[str], flash: Any) -> bool:
        tests = {
            "open set": set(opened.order) == set(holds),
            "proper part": _found(flash) < set(holds),
            "tolerance": flash.stability.near_threshold,
            "sign": _tm(flash) < -1e-12,
        }
        looser = {
            "open set": set(opened.order) >= set(holds),
            "proper part, or equal": _found(flash) <= set(holds),
            "proper part, or any other set": _found(flash) != set(holds),
            "proper part, or fewer phases": len(_found(flash)) < len(holds),
            "sign, rounding too": _tm(flash) < 0.0,
            "sign, the limit too": _tm(flash) <= -1e-12,
            "sign, either one": abs(_tm(flash)) > 1e-12,
        }
        name = part.partition(",")[0]
        return all({**tests, name: looser.get(part, True)}.values())

    return rule


def _revision_1(opened: Assignment, holds: Sequence[str], flash: Any) -> bool:
    return set(opened.order) == set(holds) != _found(flash)


WRONG: dict[str, Rule] = {
    "Revision 1, every disagreement": _revision_1,
    "never": lambda *_: False,
    **{
        part: _without(part)
        for part in (
            "open set",
            "proper part, or equal",
            "proper part, or any other set",
            "proper part, or fewer phases",
            "tolerance",
            "sign",
            "sign, rounding too",
            "sign, the limit too",
            "sign, either one",
        )
    },
}


def _failing(asked: Asked, rule: Rule) -> list[str]:
    asked.patch.setattr(v2, "_held_set_stands", rule)
    return [
        name for name, (read, stands) in CASES.items() if asked.given(**read).stands() != stands
    ]


@pytest.mark.parametrize("rule", WRONG.values(), ids=WRONG)
def test_control_a_wrong_rule_fails_a_case(rule: Rule, asked: Asked) -> None:
    assert _failing(asked, rule)


def test_control_the_rule_written_again_fails_none(asked: Asked) -> None:
    """The controls' own copy of the rule, no condition taken out, is the built one."""
    assert _failing(asked, _without("nothing")) == []
