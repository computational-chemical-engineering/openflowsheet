"""E-X13-3, E-X13-4: the conserved-basis slot of the phase service (ADR 0082 D2). Every state here
is `phase.flash.flash`'s; the reference values and tolerances are those of the kernel's tests."""

from __future__ import annotations

import importlib
import json
import math
from collections.abc import Sequence
from typing import Any, cast

import numpy as np
import pytest
from flash_support import (
    DOMAIN,
    PH,
    SPECIFIC,
    TP,
    flashed,
    ideal_face,
    masses,
    provided,
    provider,
    service_solver,
    sweep_solver,
)
from x13_support import (
    REFERENCE,
    SCRIPTS,
    elements,
    face,
    gibbs_system,
    largest_error,
    oracle,
)

from openflowsheet.methods.phase_model import Array
from openflowsheet.phase import reactive
from openflowsheet.phase.flash import flash, reactive_flash
from openflowsheet.phase.types import (
    EquilibriumResult,
    FlashBasis,
    FlashError,
    FlashRefusedError,
    Spec,
)
from openflowsheet.reaction import (
    ReactingSystem,
    ReactionEquilibriumNotConvergedError,
    SlotLimitError,
)

AD: dict[str, Any] = REFERENCE["adiabatic"]
JOINT: dict[str, Any] = REFERENCE["joint"]
PHASES: dict[str, Any] = {**REFERENCE["two_phase"], **REFERENCE["phase_changes"]}
VL1: dict[str, Any] = PHASES["VL1"]
EQ3: dict[str, Any] = REFERENCE["equilibrium"]["EQ3"]
HJ1: dict[str, Any] = REFERENCE["specified_enthalpy"]["HJ1"]
COLUMNS: dict[str, Any] = REFERENCE["specified_enthalpy"]


def at_t(case: dict[str, Any], t: float | None = None) -> EquilibriumResult:
    return flashed(case["species"], [case["feed"]], TP, t or case["T"], case["P"])


def at_h(case: dict[str, Any]) -> EquilibriumResult:
    return flashed(case["species"], [case["feed"]], PH, float(case["enthalpy_flow_W"]), case["P"])


def total(found: EquilibriumResult) -> Array:
    return np.asarray(np.sum([o.n for o in found.phases], axis=0))


# -- the states --------------------------------------------------------------------------------


def test_a10_the_signature_changes_between_the_two_temperatures() -> None:
    found = [at_t(VL1, t) for t in (460.8, 459.8)]
    assert [len(f.signature) for f in found] == [1, 2]
    assert [[o.character for o in f.phases] for f in found] == [
        ["vapour_like"],
        ["liquid_like", "vapour_like"],
    ]


@pytest.mark.parametrize("name", ["AD1", "AD2"])
def test_a13_adiabatic(name: str) -> None:
    case = AD[name]
    found = at_h(case)
    assert abs(found.temperature - float(case["T"])) <= 1e-8
    assert np.abs(total(found) - [float(x) for x in case["n"]]).max() <= 1e-7


def test_a13_the_enthalpy_of_vl1_gives_back_its_state() -> None:
    found = at_h(VL1)
    assert abs(found.temperature - 440.0) <= 1e-8
    assert (len(found.phases), found.route) == (2, "fixed_set")


def test_a28_the_state_has_the_largest_entropy() -> None:
    """The entropy of the flash's own outlet, on the convention."""
    case, names = AD["AD1"], tuple(AD["AD1"]["species"])
    (outlet,) = at_h(case).phases
    read = provider(names).evaluate_root("FLUID", outlet.T, outlet.P, outlet.n, ("s",), 0)
    assert not isinstance(read, str)
    shifts = provider(names).describe_method().entropy_shifts
    entropy = sum(outlet.n) * read.values["s"] + sum(
        a * shifts[c] for a, c in zip(outlet.n, names, strict=True)
    )
    assert abs(entropy - float(COLUMNS["AD1_entropy_W_per_K"])) <= 1e-6


def test_a28_a_pure_fluid_in_its_jump() -> None:
    found = at_h({**HJ1, "species": ["NH3"]})
    amounts = {o.character: o.n[0] for o in found.phases}
    assert abs(found.temperature - float(HJ1["T"])) <= 1e-8
    assert abs(amounts["vapour_like"] - 0.25) <= 1e-8
    assert abs(amounts["liquid_like"] - 0.75) <= 1e-8
    assert found.temperature_row[-1] == pytest.approx(3.22934669671e-5, rel=1e-6)


@pytest.mark.parametrize("name", ["HJ2", "HJ3", "HJ4"])
def test_a32_joint_states(name: str) -> None:
    case = JOINT[name]
    found = at_h(case)
    assert abs(found.temperature - float(case["T"])) <= 1e-8
    assert len(found.phases) == 2
    for outlet in found.phases:
        assert largest_error(outlet.n, case[str(outlet.character)]) <= 1e-8
    if "dT_dP_K_per_Pa" in case:
        assert found.temperature_row[-1] == pytest.approx(float(case["dT_dP_K_per_Pa"]), rel=1e-6)


@pytest.mark.parametrize("name", ["H1", "H2"])
def test_a33_a_part_of_each_sweep(name: str) -> None:
    oracle()  # puts the scripts on the path
    sweeps = importlib.import_module("x13_sweeps")
    rows = json.loads((SCRIPTS / "x13_sweeps.json").read_text())["sets"][name]
    for row in rows[:: len(rows) // 6]:
        args = (row["species"], row["feed"], None, row["P"], row["H"])
        assert sweeps.judge(*args, sweep_solver(*args))[0] is None


def test_s8_the_registered_boundary_states() -> None:
    """All 24, with the mark `near_threshold` where a phase was left unopened (B5); such a state
    has no witness in the stability report either, so the closure takes it."""
    oracle()
    boundary = importlib.import_module("x13_boundary")
    rows = json.loads((SCRIPTS / "x13_boundary.json").read_text())["states"]
    assert len(rows) == 24
    assert [f"{r['id']}: {why}" for r in rows for why in boundary.problems(r, service_solver)] == []
    unopened = [r for r in rows if r.get("phases", 9) < len(r.get("shares", ())) and r["T"]]
    assert unopened
    for row in unopened:
        assert at_t(row).stability.witness is None


# -- slot limits (2.6) ---------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["VL1", "VL2", "VL3", "TP3"])
def test_a8_a31_phases_within_the_limit(name: str) -> None:
    case = PHASES[name]
    found = at_t(case)
    rank = np.linalg.matrix_rank(np.array(elements(case["species"]), dtype=float))
    assert len(found.phases) == (3 if name == "TP3" else 2) <= rank
    assert found.stability.witness is None


def test_a_fixed_set_above_the_limit_is_refused() -> None:
    """HJ1's two phases (E = 1) hold at (h, P); at (T, P) the same set is refused, unsolved."""
    spec_h, names = PH, ("NH3",)
    basis = FlashBasis(masses(names), gibbs_system(names))
    on = provider(names)
    level = (float(HJ1["feed"][0]), float(HJ1["enthalpy_flow_W"]), HJ1["P"])
    _, opened = reactive_flash(level, spec_h, "method", on, basis)
    assert len(opened.slots) == 2
    again = reactive.solve_at(reactive.reactive_point(on, level, spec_h, basis), opened)
    assert again is not None and len(again.slots) == 2
    at = reactive.reactive_point(on, (level[0], opened.temperature, level[2]), TP, basis)
    with pytest.raises(FlashError, match=r"reaction_slot_limit\(2 > 1\)"):
        reactive.solve_at(at, opened)
    assert issubclass(SlotLimitError, ValueError)


# -- the derivatives -------------------------------------------------------------------------------

A11 = {
    "EQ3": (EQ3, TP, float(EQ3["T"])),
    "AD1": (AD["AD1"], PH, float(AD["AD1"]["enthalpy_flow_W"])),
    "VL1": (VL1, PH, float(VL1["enthalpy_flow_W"])),
}


def rows_of(found: EquilibriumResult) -> Array:
    return np.array([found.temperature_row, *found.amount_rows])


def differences(name: str, relative: float = 1e-5) -> Array:
    """`rows_of` by central differences at h and 2h with Richardson's extrapolation; an amount of
    0 steps to one side (the service refuses a negative one)."""
    case, spec, level = A11[name]
    at = np.array([*(float(a) for a in case["feed"]), level, case["P"]])
    size = [math.fsum(at[:-2])] * (len(at) - 2) + [abs(level), case["P"]]

    def values(k: int, step: float) -> Array:
        moved = at.copy()
        moved[k] += step
        found = flashed(case["species"], [moved[:-2]], spec, moved[-2], moved[-1])
        return np.array([found.temperature, *(sum(o.n) for o in found.phases)])

    columns = []
    for k, whole in enumerate(size):
        h = relative * whole
        if at[k] == 0.0:  # one-sided, second order, extrapolated once
            low, mid, high = (values(k, m * h) for m in (0.0, 1.0, 2.0))
            columns.append((-3.0 * low + 4.0 * mid - high) / (2.0 * h))
            continue
        near, far = ((values(k, m * h) - values(k, -m * h)) / (2.0 * m * h) for m in (1.0, 2.0))
        columns.append((4.0 * near - far) / 3.0)
    return np.array(columns).T


@pytest.mark.parametrize("name", sorted(A11))
def test_a11_the_rows_are_the_central_differences(name: str) -> None:
    case, spec, level = A11[name]
    rows = rows_of(flashed(case["species"], [case["feed"]], spec, level, case["P"]))
    found = differences(name)
    scale = np.abs(rows).max(axis=0)
    fed = [k for k, a in enumerate([*case["feed"], 1.0, 1.0]) if float(a) > 0.0]
    assert (np.abs(found - rows)[:, fed] / scale[fed]).max() <= 1e-6
    absent = [k for k in range(len(scale)) if k not in fed]
    if absent:  # the one-sided difference has a floor of its own
        assert (np.abs(found - rows)[:, absent] / scale[absent]).max() <= 1e-4


@pytest.mark.parametrize("name", ["AD1", "VL1"])
def test_a11_against_the_50_digit_columns(name: str) -> None:
    case, spec, level = A11[name]
    found = flashed(case["species"], [case["feed"]], spec, level, case["P"])
    want = COLUMNS[f"{name}_columns_at_fixed_enthalpy_flow"]
    whole = np.sum(found.amount_rows, axis=0)
    for k, key in enumerate([*case["species"], "H", "P"]):
        assert whole[k] == pytest.approx(math.fsum(float(x) for x in want[key]["dn"]), rel=1e-9)
        assert found.temperature_row[k] == pytest.approx(float(want[key]["dT"]), rel=1e-10)


def test_every_inlet_has_the_column_of_the_sum_and_the_specific_enthalpy_its_terms() -> None:
    """A specific enthalpy is held per mass of all inlets: its value's column is that of Ḣ times
    the mass, and an amount adds M_j ĥ of it."""
    case, names = AD["AD1"], tuple(AD["AD1"]["species"])
    feed = [float(a) for a in case["feed"]]
    half = [a / 2.0 for a in feed]
    mass = math.fsum(m * a for m, a in zip(masses(names), feed, strict=True))
    flow = float(case["enthalpy_flow_W"])
    one = flashed(names, [feed], PH, flow, case["P"])
    two = flashed(names, [half, half], SPECIFIC, flow / mass, case["P"])
    a, b, count = rows_of(one), rows_of(two), len(names)
    assert two.temperature == pytest.approx(one.temperature, rel=1e-12)
    assert np.array_equal(b[:, :count], b[:, count : 2 * count])
    expected = a[:, :count] + a[:, count, None] * np.array(masses(names)) * (flow / mass)
    assert np.allclose(b[:, :count], expected, rtol=1e-9, atol=1e-9)
    assert np.allclose(b[:, 2 * count], a[:, count] * mass, rtol=1e-9)
    assert np.allclose(b[:, -1], a[:, -1], rtol=1e-9)


# -- the inlets are summed exactly (2.2) -----------------------------------------------------------


@pytest.mark.parametrize("name", ["ST9", "ST10"])
def test_a26_two_inlets_and_the_control_of_their_binary64_sum(name: str) -> None:
    case = REFERENCE["near_stoichiometric"][name]
    found = flashed(case["species"], case["inlets"], TP, case["T"], case["P"], ideal=True)
    assert largest_error(total(found).tolist(), case["n"]) <= 1e-10
    rounded = [sum(float(a) for a in column) for column in zip(*case["inlets"], strict=True)]
    control = flashed(case["species"], [rounded], TP, case["T"], case["P"], ideal=True)
    assert largest_error(total(control).tolist(), case["n"]) > 1e-6


# -- refusals --------------------------------------------------------------------------------

SPECS: dict[str, Spec] = {
    "PS": (("s", "entropy_flow"), ("P", "pressure")),
    "TV": (("T", "temperature"), ("v", "molar_volume")),
    "PBETA": (("beta", "dimensionless"), ("P", "pressure")),
}


def refused(on: Any, spec: Spec, values: Sequence[float], names: tuple[str, ...]) -> dict[str, Any]:
    basis = FlashBasis(masses(names), gibbs_system(names))
    with pytest.raises(FlashRefusedError) as caught:
        reactive_flash(values, spec, "method", on, basis, point="R1#rx")
    with pytest.raises(FlashRefusedError) as plain:
        flash(values, spec, "method", on, basis)
    assert plain.value.coded.code == caught.value.coded.code
    assert caught.value.coded.code == "capability_missing"
    return dict(caught.value.coded.params)


@pytest.mark.parametrize("form", sorted(SPECS))
def test_other_specs_are_refused(form: str) -> None:
    names = tuple(VL1["species"])
    got = refused(provider(names), SPECS[form], [*VL1["feed"], 1.0, 1e5], names)
    assert got == {"unit": "R1", "method": "cubic.pr-v1", "capability": "conserved_basis"}


def test_a_method_without_entropy_names_the_clause() -> None:
    names = tuple(VL1["species"])
    on = provided(names, face(names), entropy=False)
    got = refused(on, TP, [*VL1["feed"], 440.0, 1e5], names)
    assert got["capability"] == "vocab:s_ig:1"


def test_a_method_without_a_fluid_face_lacks_the_basis() -> None:
    names = tuple(VL1["species"])

    class Split:
        phase_models = ("VAPOR", "LIQUID")
        fluid_model = "split"

    on = provided(names, face(names))
    on.face = cast(Any, Split())
    assert refused(on, TP, [*VL1["feed"], 440.0, 1e5], names)["capability"] == "conserved_basis"


@pytest.mark.parametrize(("flow", "side"), [(-2e6, "below"), (1e6, "above")])
def test_an_enthalpy_outside_the_domain_names_it(flow: float, side: str) -> None:
    with pytest.raises(FlashError, match=rf"is {side} that of every state.*\[200.0, 1010.0\] K"):
        at_h({**AD["AD1"], "enthalpy_flow_W": flow})


def test_a_temperature_outside_the_domain_names_it() -> None:
    with pytest.raises(FlashError, match=r"outside the method's domain \[200.0, 1010.0\] K"):
        at_t(VL1, DOMAIN[1] + 1.0)


def test_no_convergence_is_typed_with_the_instance_and_the_stage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def ends(*_: Any) -> None:
        raise ReactionEquilibriumNotConvergedError("newton")

    monkeypatch.setattr(reactive, "solved", ends)
    names = tuple(VL1["species"])
    basis = FlashBasis(masses(names), gibbs_system(names))
    with pytest.raises(FlashRefusedError) as caught:
        reactive_flash(
            [*VL1["feed"], 440.0, 1e5], TP, "method", provider(names), basis, point="R1#rx"
        )
    assert caught.value.coded.code == "reaction_equilibrium_not_converged"
    assert caught.value.coded.params == {"instance": "R1", "stage": "newton"}


# -- the set held at other inputs ------------------------------------------------------------------


@pytest.mark.parametrize("name", ["VL1", "TP3", "AD1"])
def test_the_fixed_set_gives_the_flash_beside_the_opening(name: str) -> None:
    """`solve_at` from an opening gives the unrestricted answer at other inputs with as many
    phases, each under its own id."""
    case = AD[name] if name == "AD1" else PHASES[name]
    spec = PH if name == "AD1" else TP
    level = float(case["enthalpy_flow_W"]) if name == "AD1" else float(case["T"])
    names = tuple(case["species"])
    kept = FlashBasis(masses(names), gibbs_system(names))
    feed = [float(a) for a in case["feed"]]
    _, opened = reactive_flash([*feed, level, case["P"]], spec, "method", provider(names), kept)
    moved = [*(a * (1.0 + 1e-3 * k) for k, a in enumerate(feed)), level * 1.0005, case["P"] * 1.001]
    _, want = reactive_flash(moved, spec, "method", provider(names), kept)
    got = reactive.solve_at(reactive.reactive_point(provider(names), moved, spec, kept), opened)
    assert got is not None
    assert got.signature == want.signature == opened.signature
    assert got.temperature == pytest.approx(want.temperature, rel=1e-11)
    for a, b in zip(got.slots, want.slots, strict=True):
        assert np.abs(np.array(a.n) - b.n).max() <= 1e-10 * sum(feed)


def test_the_set_that_changes_says_so() -> None:
    names = tuple(VL1["species"])
    basis = FlashBasis(masses(names), gibbs_system(names))
    feed = [float(a) for a in VL1["feed"]]
    for t, other in ((440.0, 470.0), (470.0, 440.0)):
        _, opened = reactive_flash([*feed, t, VL1["P"]], TP, "method", provider(names), basis)
        at = reactive.reactive_point(provider(names), [*feed, other, VL1["P"]], TP, basis)
        got = reactive.solve_at(at, opened)
        # two phases become one: the set changed; one phase stays its own set, untested
        assert got is None if t < other else (got is not None and len(got.slots) == 1)


def test_the_declared_reactions_alone() -> None:
    """`of_reactions`: with the shift reaction only, methane of the feed stays what it was."""
    names = ("CO", "H2O", "CO2", "H2", "CH4")
    system = ReactingSystem.of_reactions([[-1.0, -1.0, 1.0, 1.0, 0.0]], elements(names))
    found = flashed(names, [[1.0, 2.0, 0.0, 0.0, 0.25]], TP, 600.0, 1e5, system=system)
    assert total(found)[4] == 0.25
    assert ideal_face(names).phase_models == ("FLUID",)
