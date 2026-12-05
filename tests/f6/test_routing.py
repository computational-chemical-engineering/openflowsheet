"""X08.A19 (E-F6-10 (g)): Q4.A16's routing vectors (1) to (10) and its mutation controls, verbatim,
against the pure router `units_v2.routing.route` (ADR 0065 D9, Q4.R13; F6-W4b2 task 1), plus the
router-level pieces of E-F6-10 (c) (a lone FLUID phase, Q4.R9) and the adjacency.

Phases (q* = 1): a = FLUID, liquid_like, q 0.2, rho 990 kg/m3; b = FLUID.2, liquid_like, q 0.3,
rho 660; c = FLUID.3, vapour_like, q 3, rho 4; d = FLUID.4, vapour_like, q 1.5, rho 1100;
e = FLUID.5, vapour_like, q 2, rho 30. Units: F `{vapor: vapor, light_to_heavy: [liquid]}`;
T3 `{vapor: vapor, light_to_heavy: [light, heavy]}`; D `{vapor: null, light_to_heavy: [light,
heavy]}`. Exact.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Final

import pytest

from openflowsheet.units_v2 import routing
from openflowsheet.units_v2.routing import Phase, Routing, distance, route, toward

F: Final = Routing("drum", "vapor", ("liquid",))
T3: Final = Routing("drum", "vapor", ("light", "heavy"))
D: Final = Routing("drum", None, ("light", "heavy"))
UNITS: Final = {"F": F, "T3": T3, "D": D}

FLUID: Final = {
    "a": Phase("FLUID", "FLUID", "liquid_like", 0.2, 990.0),
    "b": Phase("FLUID.2", "FLUID", "liquid_like", 0.3, 660.0),
    "c": Phase("FLUID.3", "FLUID", "vapour_like", 3.0, 4.0),
    "d": Phase("FLUID.4", "FLUID", "vapour_like", 1.5, 1100.0),
    "e": Phase("FLUID.5", "FLUID", "vapour_like", 2.0, 30.0),
}
#: (9)'s `split` mirror: c, d -> VAPOR; a, b -> LIQUID slots, same densities.
SPLIT: Final = {
    "a": Phase("LIQUID", "LIQUID", None, None, 990.0),
    "b": Phase("LIQUID.2", "LIQUID", None, None, 660.0),
    "c": Phase("VAPOR", "VAPOR", None, None, 4.0),
    "d": Phase("VAPOR", "VAPOR", None, None, 1100.0),
}

#: Q4.A16's expected port -> phases, cases (1) to (8).
CASES: Final = {
    "1": ("F", "ab", {"vapor": "", "liquid": "ab"}),
    "2": ("F", "ac", {"vapor": "c", "liquid": "a"}),
    "3": ("T3", "abc", {"vapor": "c", "light": "b", "heavy": "a"}),
    "4": ("D", "abc", {"light": "cb", "heavy": "a"}),
    "5": ("D", "ab", {"light": "b", "heavy": "a"}),
    "6": ("T3", "abd", {"vapor": "d", "light": "b", "heavy": "a"}),
    "7": ("F", "ace", {"vapor": "ce", "liquid": "a"}),
    "8F{b}": ("F", "b", {"vapor": "", "liquid": "b"}),
    "8F{c}": ("F", "c", {"vapor": "c", "liquid": ""}),
    "8D{c}": ("D", "c", {"light": "c", "heavy": ""}),
    "8D{a}": ("D", "a", {"light": "a", "heavy": ""}),
}
MIRRORED: Final = ("1", "2", "3", "4", "5", "6", "8F{b}", "8F{c}", "8D{c}", "8D{a}")


def _phases(letters: str, table: dict[str, Phase]) -> list[Phase]:
    """The phases in canonical order (family, then ordinal) as the flash's signature lists them."""
    found = [table[k] for k in letters]
    family = {"VAPOR": 0, "LIQUID": 1, "FLUID": 2}
    return sorted(found, key=lambda p: (family[p.family], p.id))


def _ports(unit: Routing, phases: Sequence[Phase], table: dict[str, Phase]) -> dict[str, set[str]]:
    letter = {p.id: k for k, p in table.items() if p in phases}
    found = route(unit, phases).assignment
    return {port: {letter[p] for p in ids} for port, ids in found.ports}


def _expected(ports: dict[str, str]) -> dict[str, set[str]]:
    return {port: set(letters) for port, letters in ports.items()}


@pytest.mark.parametrize("case", list(CASES))
def test_q4_a16_cases_1_to_8(case: str) -> None:
    unit, letters, ports = CASES[case]
    phases = _phases(letters, FLUID)
    assert _ports(UNITS[unit], phases, FLUID) == _expected(ports)
    assert route(UNITS[unit], phases).near_threshold == ()  # "no other case flags"


@pytest.mark.parametrize("case", MIRRORED)
def test_q4_a16_case_9_the_split_mirror_gives_the_same_sets(case: str) -> None:
    unit, letters, ports = CASES[case]
    phases = _phases(letters, SPLIT)
    assert _ports(UNITS[unit], phases, SPLIT) == _expected(ports)


def _t3_with_b_prime(rho: float) -> list[Phase]:
    b_prime = Phase("FLUID.2", "FLUID", "liquid_like", 0.3, rho)
    return [FLUID["a"], b_prime, FLUID["c"]]


def test_q4_a16_case_10_the_density_flag() -> None:
    near = route(T3, _t3_with_b_prime(990.0 * math.exp(-5e-6)))
    assert near.near_threshold == ("rho(FLUID.2|FLUID)",)
    far = route(T3, _t3_with_b_prime(990.0 * math.exp(-1e-3)))
    assert far.near_threshold == ()
    tie = route(T3, _t3_with_b_prime(990.0))
    assert tie.assignment.port("light") == ("FLUID",)  # a by ordinal
    assert tie.assignment.port("heavy") == ("FLUID.2",)  # b'
    assert tie.near_threshold == ("rho(FLUID|FLUID.2)",)


@pytest.mark.parametrize(("q_c", "flagged"), [(1 + 5e-6, True), (1 + 1e-3, False)])
@pytest.mark.parametrize("case", ["2", "3", "4"])
def test_q4_a16_case_10_the_q_flag(case: str, q_c: float, flagged: bool) -> None:
    table = {**FLUID, "c": Phase("FLUID.3", "FLUID", "vapour_like", q_c, 4.0)}
    unit, letters, ports = CASES[case]
    phases = _phases(letters, table)
    found = route(UNITS[unit], phases)
    assert found.near_threshold == (("q(FLUID.3)",) if flagged else ())
    assert _ports(UNITS[unit], phases, table) == _expected(ports)  # the flag never moves a phase


# -- mutation controls (Q4.A16, verbatim) -------------------------------------------------------


def test_mutation_sq_f6_5_default_for_vapor_null_gives_4_light_c_heavy_b_a(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """SQ-F6-5's default for `vapor: null`: the vapour group joins the liquid order as lightest."""
    honest = routing.assign

    def mutant(unit, vapour, liquid, solid, order=()):  # type: ignore[no-untyped-def]
        if unit.vapor is None:
            return honest(unit, (), (*vapour, *liquid), solid, order)
        return honest(unit, vapour, liquid, solid, order)

    monkeypatch.setattr(routing, "assign", mutant)
    found = _ports(D, _phases("abc", FLUID), FLUID)
    assert found == {"light": {"c"}, "heavy": {"b", "a"}}
    assert found != _expected(CASES["4"][2])  # case (4) catches it


def test_mutation_a_density_only_rule_sends_b_to_vapor_in_1_and_d_to_heavy_in_6(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A density-only rule: the lightest fluid phase is the vapour group, whatever its character."""

    def mutant(phases):  # type: ignore[no-untyped-def]
        ordered = sorted(phases, key=lambda p: p.rho)
        return (ordered[0].id,), tuple(p.id for p in ordered[1:]), ()

    monkeypatch.setattr(routing, "_groups", mutant)
    one = _ports(F, _phases("ab", FLUID), FLUID)
    assert "b" in one["vapor"]
    assert one != _expected(CASES["1"][2])
    six = _ports(T3, _phases("abd", FLUID), FLUID)
    assert "d" in six["heavy"]
    assert six != _expected(CASES["6"][2])


# -- E-F6-10 (c) at the router (Q4.R9) and the adjacency ----------------------------------------


@pytest.mark.parametrize(
    ("character", "port"), [("liquid_like", "liquid"), ("vapour_like", "vapor")]
)
def test_a_lone_fluid_phase_routes_as_its_character_names(character: str, port: str) -> None:
    lone = Phase("FLUID", "FLUID", character, 2.0 if character == "liquid_like" else 0.5, 500.0)
    found = route(F, [lone]).assignment
    assert found.port(port) == ("FLUID",)
    other = "vapor" if port == "liquid" else "liquid"
    assert found.port(other) == ()  # dormant: the zero-flow form applies


def test_the_inversion_is_one_transposition_and_the_rendering_is_injective() -> None:
    oil = Phase("FLUID", "FLUID", "liquid_like", 13.0, 840.0)
    water = Phase("FLUID.2", "FLUID", "liquid_like", 14.0, 847.0)
    before = route(T3, [oil, water]).assignment
    after = route(T3, [oil, Phase("FLUID.2", "FLUID", "liquid_like", 14.0, 810.0)]).assignment
    assert before.render(T3) == "vapor=-;light=FLUID;heavy=FLUID.2"
    assert after.render(T3) == "vapor=-;light=FLUID.2;heavy=FLUID"
    assert distance(before, after) == 1
    assert toward(T3, before, after) == after
    # D: a vapour-group member in a liquid port is marked, so groups stay readable
    assert route(D, _phases("abc", FLUID)).assignment.render(D) == (
        "light=FLUID.3*+FLUID.2;heavy=FLUID"
    )


def test_toward_takes_one_step_of_a_reversed_three_liquid_order() -> None:
    unit = Routing("drum", "vapor", ("l1", "l2", "l3"))
    p = [
        Phase(f"FLUID{s}", "FLUID", "liquid_like", 5.0, r)
        for s, r in (("", 1.0), (".2", 2.0), (".3", 3.0))
    ]
    frozen = route(unit, p).assignment
    target = route(unit, [replace_rho(x, 4.0 - x.rho) for x in p]).assignment
    assert distance(frozen, target) == 2
    one = toward(unit, frozen, target)
    assert distance(frozen, one) == 1
    assert one.liquid == ("FLUID.2", "FLUID", "FLUID.3")
    # a phase moved between the groups: one step
    moved = route(unit, [p[0], p[1], Phase("FLUID.3", "FLUID", "vapour_like", 0.5, 3.0)]).assignment
    assert distance(frozen, moved) == 1


def replace_rho(phase: Phase, rho: float) -> Phase:
    return Phase(phase.id, phase.family, phase.character, phase.q, rho)
