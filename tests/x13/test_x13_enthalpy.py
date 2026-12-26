"""X13 kernel at (h, P) and the derivatives: assertions A10, A11, A13, A28, A32 (the kernel's part)
and the sweeps H1 and H2 in part (`docs/derivations/X13-spec.md` section 7)."""

from __future__ import annotations

import importlib
import json
import math
from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Any

import numpy as np
import pytest
from x13_support import (
    REFERENCE,
    SCRIPTS,
    at_enthalpy,
    datum,
    face,
    gibbs_system,
    largest_error,
    oracle,
    solve,
    solver,
    standard,
)

from openflowsheet.methods.cubic_pr import R
from openflowsheet.methods.phase_model import Array
from openflowsheet.reaction import (
    EquilibriumDerivatives,
    EquilibriumDerivativeSingularError,
    EquilibriumState,
    FormationDatum,
    ReactionEquilibriumNotConvergedError,
    derivatives,
    enthalpy,
    equilibrium,
    equilibrium_at_enthalpy,
)
from openflowsheet.reaction.conserved import ConservedAmounts
from openflowsheet.reaction.controls import CONTROLS
from openflowsheet.reaction.response import HeatState, evaluated, point_at, respond

AD: dict[str, Any] = REFERENCE["adiabatic"]
SPECIFIED: dict[str, Any] = REFERENCE["specified_enthalpy"]
JOINT: dict[str, Any] = REFERENCE["joint"]
VL1: dict[str, Any] = REFERENCE["two_phase"]["VL1"]
EQ3: dict[str, Any] = REFERENCE["equilibrium"]["EQ3"]
STARTS = (250.0, 600.0, 950.0)
DOMAIN = (200.0, 1000.0)


def test_a10_condensation_starts_between_the_two_temperatures() -> None:
    assert [len(solve({**VL1, "T": t}).phases) for t in (460.8, 459.8)] == [1, 2]


# -- the derivatives -------------------------------------------------------------------------


@dataclass(frozen=True)
class Case:
    """A state whose derivatives are checked: `level` is T (held) or the enthalpy flow."""

    species: tuple[str, ...]
    feed: tuple[float, ...]
    level: float
    pressure: float
    held: Any
    near: float = 600.0
    ideal: bool = False

    def state(self, feed: Sequence[float], level: float, pressure: float) -> EquilibriumState:
        system, on = gibbs_system(self.species), None if self.ideal else face(self.species)
        if self.held == "temperature":
            g0 = standard(self.species, level)
            return equilibrium(system, [feed], level, pressure, g0, on)
        return equilibrium_at_enthalpy(
            system, [feed], level, pressure, datum(self.species), on, domain=DOMAIN, start=self.near
        ).state

    def analytic(self) -> EquilibriumDerivatives:
        return derivatives(
            gibbs_system(self.species),
            [self.feed],
            self.state(self.feed, self.level, self.pressure),
            datum(self.species),
            None if self.ideal else face(self.species),
            held=self.held,
        )

    def heat(self) -> tuple[ConservedAmounts, Any, HeatState]:
        """What `derivatives` hands to `respond`."""
        state = self.state(self.feed, self.level, self.pressure)
        amounts = ConservedAmounts(gibbs_system(self.species), [self.feed], CONTROLS)
        on, t = datum(self.species), state.temperature
        point = point_at(amounts, on, face(self.species), t, self.pressure, CONTROLS)
        return amounts, point, evaluated(point, on, state)


def flow(case: dict[str, Any]) -> float:
    return float(case["enthalpy_flow_W"])


def case_of(source: dict[str, Any], held: str, level: float, **more: Any) -> Case:
    return Case(tuple(source["species"]), tuple(source["feed"]), level, source["P"], held, **more)


CASES = {
    "EQ3": case_of(EQ3, "temperature", EQ3["T"]),
    "AD1": case_of(AD["AD1"], "enthalpy", flow(AD["AD1"]), near=826.0),
    "VL1": case_of(VL1, "enthalpy", flow(VL1), near=440.0),
}


def table(d: EquilibriumDerivatives) -> Array:
    """Rows: the inlets, T or Ḣ, P; columns: every amount of every phase, then T."""
    amounts = np.concatenate([d.inlets, d.level[:, :, None], d.pressure[:, :, None]], axis=2)
    warm = np.array([*d.temperature_inlets, d.temperature_level, d.temperature_pressure])
    rows = np.concatenate([amounts.reshape(-1, amounts.shape[2]), warm[None]])
    return np.asarray(rows.T)


def differences(case: Case, relative: float = 1e-5) -> Array:
    """`table` by central differences at the steps h and 2h with Richardson's extrapolation. An
    inlet steps by its share of all matter, below 0 too: S+ and the balances take it."""
    count = len(case.feed)
    at = np.array([*case.feed, case.level, case.pressure])
    steps = relative * np.array(
        [math.fsum(case.feed)] * count + [abs(case.level), case.pressure]
    )  # fmt: skip

    def values(k: int, step: float) -> Array:
        moved = at.copy()
        moved[k] += step
        feed = [float(x) for x in moved[:count]]
        state = case.state(feed, float(moved[-2]), float(moved[-1]))
        return np.array([*(a for phase in state.phases for a in phase.amounts), state.temperature])

    def central(k: int, step: float) -> Array:
        return np.asarray((values(k, step) - values(k, -step)) / (2.0 * step))

    rows = [(4.0 * central(k, h) - central(k, 2.0 * h)) / 3.0 for k, h in enumerate(steps)]
    return np.array(rows)


def worst(got: Array, want: Array) -> float:
    """The largest relative error over the entries that are not 0 in `want`."""
    on = want != 0.0
    return float(np.abs(got[on] / want[on] - 1.0).max())


@pytest.mark.parametrize("name", sorted(CASES))
def test_a11_derivatives_are_the_central_differences(name: str) -> None:
    analytic = table(CASES[name].analytic())
    assert worst(differences(CASES[name]), analytic) <= 1e-6


@pytest.mark.parametrize("name", ["AD1", "VL1"])
def test_a11_against_the_50_digit_columns(name: str) -> None:
    case, d = CASES[name], CASES[name].analytic()
    want = SPECIFIED[f"{name}_columns_at_fixed_enthalpy_flow"]
    whole = table(d)[:, :-1].reshape(len(case.feed) + 2, -1, len(case.feed)).sum(axis=1)
    warm = table(d)[:, -1]
    for k, key in enumerate([*case.species, "H", "P"]):
        assert largest_error(whole[k].tolist(), want[key]["dn"]) <= 1e-10
        assert warm[k] == pytest.approx(float(want[key]["dT"]), rel=1e-10)


def test_a11_carbon_dioxide_absent_from_the_feed_has_a_column() -> None:
    """CO2 that enters at 600 K; the control, a zero column, is wrong by 0.95."""
    case, d = CASES["AD1"], CASES["AD1"].analytic()
    ideal, _, _ = face(case.species).ideal_gas(np.array([600.0]))
    pure = face(case.species).evaluate(
        "FLUID", np.array([600.0]), np.array([1e5]), np.array([[1.0, 3.0, 0.0, 0.0]])
    )
    own = pure.h.value[0, 0] + 4.0 * pure.h.d_n[0, 0, 2] + datum(case.species).enthalpy[2]
    assert abs(ideal[0, 2] + datum(case.species).enthalpy[2] - own) < 100.0
    column = d.inlets[:, :, 2].sum(axis=0) + own * d.level.sum(axis=0)
    assert abs(column[2] - 0.95113366) <= 1e-6
    assert d.temperature_inlets[2] + own * d.temperature_level == pytest.approx(-82.168694, 1e-6)


@pytest.mark.parametrize("name", sorted(CASES))
def test_a11_control_without_the_property_terms(name: str) -> None:
    """Without m_p (h̄θ + v̄ dP/(RT)) the columns of the level and of P fail."""
    amounts, point, heat = CASES[name].heat()
    want = table(CASES[name].analytic())
    kept = table(respond(amounts, point, heat, CASES[name].held))
    assert worst(kept, want) <= 1e-12
    without = replace(heat, enthalpy=0.0 * heat.enthalpy, volume=0.0 * heat.volume)
    dropped = table(respond(amounts, point, without, CASES[name].held))
    assert worst(dropped, want) > 0.5


def test_a11_a_component_outside_the_reachable_set_has_the_zero_column() -> None:
    case = replace(CASES["EQ3"], species=(*CASES["EQ3"].species, "Ar"), feed=(1, 3, 0, 0, 0, 0.0))
    d = case.analytic()
    zero = np.zeros_like(d.inlets[:, :, -1])
    assert d.inlets[:, :, -1].tobytes() == zero.tobytes()
    assert d.inlets[:, -1, :].tobytes() == zero.tobytes()
    assert np.abs(d.inlets[:, :-1, :-1]).min() > 0.0


@pytest.mark.parametrize("held", ["temperature", "enthalpy"])
def test_derivatives_of_the_ideal_gas(held: str) -> None:
    species, feed = ("CO", "H2O", "CO2", "H2"), (1.0, 3.0, 0.0, 0.0)
    level = 700.0 if held == "temperature" else -7.9e5
    case = Case(species, feed, level, 1e5, held, ideal=True)
    want = table(case.analytic())
    # this reaction does not see P: its column is 0
    assert np.abs(want[-1]).max() * case.pressure <= 1e-9
    assert worst(differences(case)[:-1], want[:-1]) <= 1e-6


def test_more_phases_than_conserved_rows_have_no_derivative_at_fixed_t() -> None:
    state = at_enthalpy(("NH3",), [1.0], SPECIFIED["HJ1"]["enthalpy_flow_W"], 1e6, 250.0).state
    on = gibbs_system(("NH3",)), [[1.0]], state, datum(("NH3",)), face(("NH3",))
    assert derivatives(*on, held="enthalpy").temperature_pressure > 0.0
    with pytest.raises(EquilibriumDerivativeSingularError):
        derivatives(*on, held="temperature")


# -- the state -------------------------------------------------------------------------------


@pytest.mark.parametrize("start", STARTS)
@pytest.mark.parametrize("name", ["AD1", "AD2"])
def test_a13_adiabatic(name: str, start: float) -> None:
    case = AD[name]
    found = at_enthalpy(tuple(case["species"]), case["feed"], flow(case), case["P"], start)
    assert not found.joint
    assert abs(found.state.temperature - float(case["T"])) <= 1e-8
    want = [float(x) for x in case["n"]]
    assert np.abs(np.array(found.state.amounts) - want).max() <= 1e-7


@pytest.mark.parametrize("start", STARTS)
def test_a13_the_enthalpy_of_vl1_gives_back_its_state(start: float) -> None:
    found = at_enthalpy(tuple(VL1["species"]), VL1["feed"], flow(VL1), VL1["P"], start)
    assert abs(found.state.temperature - 440.0) <= 1e-8
    assert len(found.state.phases) == 2


def on_the_line(extent: float) -> tuple[float, float, float]:
    """(T, G, S) at the extent and AD1's enthalpy flow and pressure."""
    species, h = tuple(AD["AD1"]["species"]), flow(AD["AD1"])
    n = np.array([1.0 - extent, 3.0 - extent, extent, extent])
    on, t = datum(species), 800.0
    for _ in range(30):
        at = face(species).evaluate("FLUID", np.array([t]), np.array([1e5]), n[None])
        have = n.sum() * at.h.value[0, 0] + n @ on.enthalpy
        t += (h - have) / (n.sum() * at.h.d_t[0, 0])
    entropy = float(n.sum() * at.s.value[0, 0] + n @ on.entropy)
    return t, h - t * entropy, entropy


def test_a28_the_state_has_the_largest_entropy_not_the_least_gibbs_energy() -> None:
    case = AD["AD1"]
    state = at_enthalpy(tuple(case["species"]), case["feed"], flow(case), case["P"], 600.0).state
    extent = state.amounts[2]
    t, gibbs, entropy = on_the_line(extent)
    assert abs(t - state.temperature) <= 1e-8
    assert abs(entropy - float(SPECIFIED["AD1_entropy_W_per_K"])) <= 1e-6
    assert state.gibbs * R * t == pytest.approx(gibbs, rel=1e-10)
    gap = min(entropy - on_the_line(extent + d)[2] for d in (0.01, -0.01))
    registered = float(SPECIFIED["AD1_least_entropy_gap_at_extent_plus_minus_0.01"])
    assert abs(gap - registered) <= 1e-6
    _, far_gibbs, far_entropy = on_the_line(0.999999)
    assert far_entropy < entropy - 1.0
    assert far_gibbs < gibbs - 2e4


@pytest.mark.parametrize("start", STARTS)
def test_a28_a_pure_fluid_in_its_jump(start: float) -> None:
    case = SPECIFIED["HJ1"]
    found = at_enthalpy(("NH3",), case["feed"], case["enthalpy_flow_W"], case["P"], start)
    assert found.joint
    assert abs(found.state.temperature - float(case["T"])) <= 1e-8
    vapour, liquid = (phase.amounts[0] for phase in found.state.phases)
    assert abs(vapour - 0.25) <= 1e-8
    assert abs(liquid - 0.75) <= 1e-8
    assert slope_in_pressure(case, found.state) == pytest.approx(3.22934669671e-5, rel=1e-6)


def slope_in_pressure(case: dict[str, Any], state: EquilibriumState) -> float:
    names = tuple(case["species"])
    return derivatives(
        gibbs_system(names), [case["feed"]], state, datum(names), face(names), held="enthalpy"
    ).temperature_pressure


@pytest.mark.parametrize("name", ["HJ2", "HJ3", "HJ4"])
def test_a32_joint_states(name: str) -> None:
    case = JOINT[name]
    for start in (*STARTS, 352.0):
        found = at_enthalpy(
            tuple(case["species"]), case["feed"], case["enthalpy_flow_W"], case["P"], start
        )
        assert abs(found.state.temperature - float(case["T"])) <= 1e-8
        assert len(found.state.phases) == 2
        for phase, key in zip(found.state.phases, ("vapour_like", "liquid_like"), strict=True):
            assert largest_error(phase.amounts, case[key]) <= 1e-8
        if "dT_dP_K_per_Pa" in case:
            want = float(case["dT_dP_K_per_Pa"])
            assert slope_in_pressure(case, found.state) == pytest.approx(want, rel=1e-6)


def test_a32_control_the_lever_rule_alone(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without (2.5) the bracket closes without a state, and the lever rule of its ends has 31
    times too much argon in the liquid."""
    case, mixtures = JOINT["HJ3"], []

    def given_up(_self: Any, start: Any, _lo: float, _hi: float) -> None:
        mixtures.append(start)

    monkeypatch.setattr(enthalpy._Search, "_joint", given_up)
    with pytest.raises(ReactionEquilibriumNotConvergedError, match="enthalpy"):
        at_enthalpy(("NH3", "Ar"), case["feed"], case["enthalpy_flow_W"], case["P"], 600.0)
    last = mixtures[-1]
    argon = math.exp(last.ln[~last.high][0, 1])
    assert argon / float(case["liquid_like"][1]) == pytest.approx(
        float(case["lever_rule_error_of_the_liquid_trace"]), rel=1e-3
    )


@pytest.mark.parametrize("enthalpy_flow", [-2e6, 1e6])
def test_an_enthalpy_outside_the_domain_is_typed(enthalpy_flow: float) -> None:
    case = AD["AD1"]
    with pytest.raises(ReactionEquilibriumNotConvergedError, match="enthalpy"):
        at_enthalpy(tuple(case["species"]), case["feed"], enthalpy_flow, case["P"], 600.0)


@pytest.mark.parametrize("name", ["H1", "H2"])
def test_a33_a_part_of_each_sweep(name: str) -> None:
    oracle()  # puts the scripts on the path
    sweeps = importlib.import_module("x13_sweeps")
    rows = json.loads((SCRIPTS / "x13_sweeps.json").read_text())["sets"][name]
    for row in rows[:: len(rows) // 6]:
        args = (row["species"], row["feed"], None, row["P"], row["H"])
        got = solver(*args)
        assert sweeps.judge(*args, got)[0] is None
        assert got[2] <= 60


def test_newton_that_jumps_across_a_kink_is_stopped() -> None:
    """A state of H2 where the second phase appears between 409 and 543 K: Newton alone goes from
    side to side 32 times (35 solves)."""
    row = json.loads((SCRIPTS / "x13_sweeps.json").read_text())["sets"]["H2"][35]
    found = at_enthalpy(tuple(row["species"]), row["feed"], row["H"], row["P"], 600.0)
    assert abs(found.state.temperature - row["T_found"]) <= 1e-6
    assert found.solves <= 12


@pytest.mark.parametrize("start", (200.0, 600.0, 1000.0))
def test_a_vapour_share_of_1e_10_beside_the_bubble_point(start: float) -> None:
    """The one-phase states up to 3e-8 K above this bubble point have no witness (tm* > -1e-9), so
    the bracket's lower end lies above the state. Without the slack no start finds it."""
    names, feed, p, h = (
        ("NH3", "Ar"),
        (1.0, 6.80380425386231e-08),
        669865.006927574,
        -68172.62062437722,
    )
    found = at_enthalpy(names, feed, h, p, start)
    assert found.joint
    assert 1e-11 < sum(found.state.phases[0].amounts) < 1e-9
    got = found.state.temperature, [phase.amounts for phase in found.state.phases], found.solves
    oracle()  # puts the scripts on the path
    assert importlib.import_module("x13_sweeps").judge(names, feed, None, p, h, got)[0] is None
    with pytest.raises(ReactionEquilibriumNotConvergedError, match="enthalpy"):
        equilibrium_at_enthalpy(
            gibbs_system(names), [feed], h, p, datum(names), face(names),
            domain=DOMAIN, start=start, controls=replace(CONTROLS, bracket_slack=0.0),
        )  # fmt: skip


def test_the_datum_is_the_one_of_the_potentials() -> None:
    names = tuple(EQ3["species"])
    assert isinstance(datum(names), FormationDatum)
    assert datum(names).potentials(700.0) == standard(names, 700.0)
