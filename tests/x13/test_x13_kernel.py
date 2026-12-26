"""X13 kernel at (T, P) against 50-digit states: assertions A1, A2, A4 to A9, A26, A27, A31, A34
(`docs/derivations/X13-spec.md` section 7; the kernel's part of A7)."""

from __future__ import annotations

import importlib
import math
from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import Any

import numpy as np
import pytest
from x13_support import (
    REFERENCE,
    elements,
    face,
    gibbs_system,
    largest_error,
    one_phase_starts,
    solve,
    standard,
    two_phase_starts,
)

from openflowsheet.methods.convention import P_STD
from openflowsheet.reaction import EquilibriumState, ReactionEquilibriumNotConvergedError, descent
from openflowsheet.reaction import equilibrium as solve_equilibrium
from openflowsheet.reaction.conserved import ConservedAmounts
from openflowsheet.reaction.controls import CONTROLS, Controls
from openflowsheet.reaction.descent import Course, Descent, Landing
from openflowsheet.reaction.equilibrium import _Search
from openflowsheet.reaction.state import GibbsPoint
from openflowsheet.reaction.steps import newton, stiffness

#: The module; the package's attribute of this name is the function.
KERNEL = importlib.import_module("openflowsheet.reaction.equilibrium")
EQ: dict[str, Any] = REFERENCE["equilibrium"]
VL: dict[str, Any] = REFERENCE["two_phase"]
CHANGES: dict[str, Any] = REFERENCE["phase_changes"]
NEAR: dict[str, Any] = {
    k: v for k, v in REFERENCE["near_stoichiometric"].items() if isinstance(v, dict)
}
SPLITS = (0.05, 0.2, 0.5)
OM1_KIJ = (("NH3", "H2O", -0.5),)


def descends(state: EquilibriumState, most: int) -> None:
    """A27: within a descent G/RT rises on no accepted step by more than ε_G; at most `most`."""
    before = None
    for entry in state.log:
        if entry.is_step and before is not None:
            assert entry.gibbs <= before + entry.floor
        before = entry.gibbs if entry.is_step else None
    assert 0 < state.steps <= most


def starts_of(case: Mapping[str, Any], names: Sequence[str]) -> list[Any]:
    count = len(solve(case).reachable)
    every = {**one_phase_starts(case, count), **two_phase_starts(case, count)}
    return [every[name] for name in names]


ONE = ("cap", "uniform", "spread", "spread_reversed")
TWO = ("two", "two_reversed")


def amounts_match(case: Mapping[str, Any], tolerance: float, names: Sequence[str]) -> None:
    for start in starts_of(case, names):
        state = solve(case, starts=start)
        assert largest_error(state.amounts, case["n"]) <= tolerance
        descends(state, 20)


@pytest.mark.parametrize("name", ["EQ1", "EQ2", "EQ5", "EQ6"])
def test_a1_ideal_face(name: str) -> None:
    amounts_match(EQ[name], 1e-10, ONE)


def test_a2_forced_and_absent_species_are_bitwise() -> None:
    case = EQ["EQ7"]
    assert np.array(solve(case).amounts).tobytes() == np.array(case["feed"]).tobytes()
    argon = solve(EQ["EQ5"]).amounts[EQ["EQ5"]["species"].index("Ar")]
    assert (argon, math.copysign(1.0, argon)) == (0.0, 1.0)


@pytest.mark.parametrize("name", ["EQ3", "EQ4"])
def test_a4_cubic_face(name: str) -> None:
    amounts_match(EQ[name], 1e-9, (*ONE, *TWO))


@pytest.mark.parametrize("mutation", ["s", "h", "phi", "P"])
def test_a5_each_mutation_of_eq3_fails_a4(mutation: str) -> None:
    case = EQ["EQ3"]
    species = tuple(case["species"])
    drop = mutation if mutation in "sh" else ""
    g0 = standard(species, case["T"], drop)
    if mutation == "P":  # P° = 1 atm as the reference forms it: ln(P/P°), and φ at that P
        case = {**case, "P": case["P"] * P_STD / 101325.0}
    got = solve(case, g0=g0, ideal=mutation == "phi").amounts
    assert max(abs(a - float(b)) for a, b in zip(got, case["n"], strict=True)) >= 8.2e-3


def test_a6_element_balances_are_relative() -> None:
    case = EQ["EQ5"]
    rows = np.array(elements(case["species"]), dtype=float)
    got, fed = np.array(solve(case).amounts), np.array(case["feed"])
    have, want = rows @ got, rows @ fed
    assert (np.abs(have - want) <= 1e-10 * want).all()
    nitrogen = [i for i, c in enumerate(case["species"]) if c in ("N2", "NH3")]
    got[nitrogen] = 0.0  # the control: an absolute row does not see that all nitrogen is gone
    assert (np.abs(rows @ got - want) <= 3.1e-8).all()
    assert not (np.abs(rows @ got - want) <= 1e-10 * want).all()


def test_a7_declared_reaction() -> None:
    case = EQ["EQ8"]
    state = solve(case)
    i = {c: k for k, c in enumerate(case["species"])}
    extent = state.amounts[i["CO2"]] - case["feed"][i["CO2"]]
    assert extent == pytest.approx(float(case["extent"]), rel=1e-9)
    assert state.amounts[i["CH4"]] == 0.5
    assert largest_error(state.amounts, case["n"]) <= 1e-9
    descends(state, 20)
    free = solve({k: v for k, v in case.items() if k != "reactions"})
    assert free.amounts[i["CH4"]] == pytest.approx(float(case["n_unrestricted"][i["CH4"]]))


def phases_match(state: EquilibriumState, case: Mapping[str, Any], tolerance: float) -> None:
    want = case.get("phases") or [case["vapour_like"], case["liquid_like"]]
    got = [phase.amounts for phase in state.phases]
    assert len(got) == len(want)
    for have, need in zip(got, want, strict=True):
        assert largest_error(have, need) <= tolerance


def split_start(case: Mapping[str, Any], share: float) -> list[list[float]]:
    """Two slots of the registered compositions, `share` of all matter in the liquid."""
    vapour, liquid = (np.array([float(x) for x in case[k]]) for k in ("vapour_like", "liquid_like"))
    whole = vapour.sum() + liquid.sum()
    return [
        np.log((1 - share) * whole * vapour / vapour.sum()).tolist(),
        np.log(share * whole * liquid / liquid.sum()).tolist(),
    ]


@pytest.mark.parametrize("name", ["VL1", "VL2", "VL3"])
def test_a8_two_phases(name: str) -> None:
    case = VL[name]
    starts = starts_of(case, (*ONE, *TWO)) + [split_start(case, s) for s in SPLITS]
    for start in starts:
        state = solve(case, starts=start)
        phases_match(state, case, 1e-9)
        descends(state, 20)


def test_a9_the_ascent_point() -> None:
    case, control = VL["VL3"], REFERENCE["globalization_controls"]
    start = np.log(np.array(control["vl3_ascent_start"], dtype=float))
    state = solve(case, starts=start)
    assert state.log[0].kind == "substitution"
    descends(state, 20)
    phases_match(state, case, 1e-9)
    # the control: Newton without the Cholesky test climbs there
    species = tuple(case["species"])
    amounts = ConservedAmounts(gibbs_system(species), [case["feed"]], CONTROLS)
    point = GibbsPoint(
        face(species), case["T"], case["P"], standard(species, case["T"]), amounts.species, 1e-14
    )
    at = point.look(start)
    assert stiffness(at) is None
    q = np.sqrt(at.n)
    k = np.eye(q.shape[1]) + q[:, :, None] * at.slope * q[:, None, :]
    step = newton(amounts, at, k)
    assert step is not None
    assert -step.fall == pytest.approx(float(control["vl3_newton_slope"]), rel=1e-6)


@pytest.mark.parametrize("name", sorted(NEAR))
def test_a26_near_stoichiometric_and_trace_feeds(name: str) -> None:
    case = NEAR[name]
    for start in one_phase_starts(case, len(solve(case).reachable)).values():
        state = solve(case, starts=start)
        assert largest_error(state.amounts, case["n"]) <= 1e-10
        descends(state, 20)


@pytest.mark.parametrize("name", REFERENCE["near_stoichiometric"]["fails_with_the_feed_basis"])
def test_a26_control_a_basis_kept_from_the_feed(name: str) -> None:
    case, kept = NEAR[name], replace(CONTROLS, basis_slack=math.inf)
    try:
        state = solve(case, controls=kept)
    except ReactionEquilibriumNotConvergedError:
        return
    # ST5 is a miss of the registered control: (2.2)'s symmetric scaling carries the wrong basis to
    # 6.5e-11 there, 3000 times the error with the right one (X13_DECISIONS, X13-WO2-ST5)
    assert largest_error(state.amounts, case["n"]) > (1e-11 if name == "ST5" else 1e-10)


def stage_of(case: Mapping[str, Any], controls: Controls) -> str:
    with pytest.raises(ReactionEquilibriumNotConvergedError) as caught:
        solve(case, controls=controls)
    assert str(caught.value) == f"reaction_equilibrium_not_converged({caught.value.stage})"
    return caught.value.stage


def test_a27_exits_are_typed() -> None:
    assert stage_of(EQ["EQ3"], replace(CONTROLS, balance_limit=1)) == "balance"
    assert stage_of(EQ["EQ3"], replace(CONTROLS, steps=2)) == "steps"
    assert stage_of(VL["VL1"], replace(CONTROLS, openings=0)) == "phases"


@pytest.mark.parametrize("name", ["VL4", "TP3", "IS1"])
def test_a31_slots_open_leave_and_are_replaced(name: str) -> None:
    case = CHANGES[name]
    for start in starts_of(case, ONE if name == "IS1" else (*ONE, *TWO)):
        state = solve(case, starts=start)
        phases_match(state, case, 1e-9)
        descends(state, 60)
        kinds = {entry.kind for entry in state.log}
        if name == "VL4":
            assert "slot removed" in kinds
        if name == "TP3":
            assert len(state.phases) == 3


def test_a31_strong_interaction_needs_a_shorter_substitution_step() -> None:
    """The default start opens on a lower witness than the reference's and needs no cut; a start
    with half the water in a liquid of the reference's witness does."""
    case = CHANGES["OM1"]
    state = solve(case, kij=OM1_KIJ)
    phases_match(state, case, 1e-9)
    descends(state, 60)
    liquid = 1.75 * np.array([2.5e-07, 1.7e-06, 0.04375, 0.95625])
    start = [np.log(np.array([0.2, 0.6, 1.6, 3.5]) - liquid), np.log(liquid)]
    state = solve(case, kij=OM1_KIJ, starts=start)
    phases_match(state, case, 1e-9)
    descends(state, 60)
    assert 0.5 in [e.length for e in state.log if e.kind == "substitution"]


def test_a31_controls(monkeypatch: pytest.MonkeyPatch) -> None:
    is1, vl4 = CHANGES["IS1"], CHANGES["VL4"]
    with monkeypatch.context() as patch:  # no stability test, so no replacement at E = 1
        patch.setattr(KERNEL, "find_witness", lambda *_: None)
        other = solve(is1).amounts[is1["species"].index("IsoB")]
    assert other == pytest.approx(0.869327683436, abs=1e-9)
    descend = _Search._descend

    def never_leaves(
        self: _Search, point: GibbsPoint, ln: Any, stop: float, hold: int | None
    ) -> Landing:
        return descend(self, point, ln, stop, None)

    with monkeypatch.context() as patch:  # without 4 (b) and without the stretch
        patch.setattr(_Search, "_descend", never_leaves)
        assert stage_of(vl4, replace(CONTROLS, stretch=0.0)) == "steps"


def test_a34_accuracy_and_the_floor_of_the_split(monkeypatch: pytest.MonkeyPatch) -> None:
    """No state meets the limits of -1, as M and |mu - B'lambda| are not negative; 0 is met where
    rounding makes them 0 (X13-rulings 15). So no state is returned: the fourth step that does not
    contract is the exit `newton`. Only a step of exactly 0 after one of 0 contracts (0 <= 0/2) and
    is repeated until the exit `steps`."""
    cases = [*(EQ[name] for name in ("EQ3", "EQ4", "EQ5")), *VL.values()]
    cases += [CHANGES[name] for name in ("VL4", "TP3", "IS1")]
    for case in cases:
        assert 0.0 <= solve(case).accuracy <= 1e-5
    pairs: list[tuple[float, float]] = []
    contracted = descent.contracted

    def told(size: float, last: float) -> bool:
        pairs.append((size, last))
        return contracted(size, last)

    monkeypatch.setattr(descent, "contracted", told)
    never = replace(CONTROLS, newton_stop=-1.0, affinity=-1.0)
    for case in cases:
        pairs.clear()
        stage = stage_of(case, never)
        assert stage == ("steps" if pairs[-1] == (0.0, 0.0) else "newton")


def test_a_restored_slot_is_moved_by_cut_newton_steps() -> None:
    """At three phases of CO2, a CH4 trace and H2O the slot that 4 (b) removes is rightly restored,
    and then every Newton step has a reach above 100. Refused, they leave the substitution step,
    which moves the slot by 5e-6 of itself: the 400 steps of the whole solve end it."""
    names = ("CO2", "CH4", "H2O")
    case = {"species": names, "feed": [1.0, 1.6773934713039192e-09, 0.31889], "face": "cubic"}
    case |= {"T": 275.30522528976996, "P": 3641987.3390095523}
    state = solve(case)
    assert len(state.phases) == 2
    assert state.steps <= 60
    assert stage_of(case, replace(CONTROLS, restored_reach=100.0)) == "steps"


def test_no_matter_is_refused() -> None:
    species = tuple(EQ["EQ1"]["species"])
    with pytest.raises(ValueError, match="no matter"):
        solve_equilibrium(gibbs_system(species), [[0.0] * 4], 700.0, 1e5, standard(species, 700.0))


def test_an_underflowed_trace_is_zero_with_its_notice() -> None:
    """Section 2.7: oxygen over CO at 250 K is far below the least normal double."""
    case = {**EQ["EQ6"], "T": 200.0, "feed": [1.0, 1e-200, 0.0]}
    state = solve(case)
    assert state.amounts[2] == 0.0
    assert state.underflowed == (2,)
    assert state.phases[0].ln_amounts[2] < math.log(2.3e-308)


def test_a_descent_that_may_not_ask_gives_the_metastable_state() -> None:
    """`hold` None never asks for a change of slots."""
    case = VL["VL1"]
    species = tuple(case["species"])
    amounts = ConservedAmounts(gibbs_system(species), [case["feed"]], CONTROLS)
    point = GibbsPoint(
        face(species), case["T"], case["P"], standard(species, case["T"]), amounts.species, 1e-14
    )
    landing = Descent(point, amounts, CONTROLS, Course(CONTROLS.refused_reach), 1e-12).run(
        amounts.start()
    )
    assert landing.ask == "none"
    want = [float(x) for x in case["n_metastable_one_phase"]]
    assert np.exp(landing.state.ln[0]) == pytest.approx(want, rel=1e-9)
