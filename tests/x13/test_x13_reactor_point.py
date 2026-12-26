"""E-X13-1 and the compiled part of E-X13-3: a state point with a `basis` (ADR 0082 D1), its rules
at registration, its refusals at binding, and an unregistered reactor over it."""

from __future__ import annotations

import copy
import json
from collections.abc import Callable, Mapping, Sequence
from fractions import Fraction
from pathlib import Path
from typing import Any

import jsonschema
import numpy as np
import pytest
from flash_support import masses
from reactor_support import POINT, Reactor, owned
from x13_support import REFERENCE, elements, largest_error

from openflowsheet.application.v2_run_report import _phase_report
from openflowsheet.material.model import StatePointRefusedError
from openflowsheet.methods.cubic_pr import R
from openflowsheet.phase.labels import label
from openflowsheet.std.flash import MANIFEST
from openflowsheet.units_v2.compile import CompileRefusedError
from openflowsheet.units_v2.manifest import manifest_problem
from openflowsheet.verify.phase_report import PhaseReport

SCHEMAS = Path(__file__).resolve().parents[2] / "schemas"
VL1: dict[str, Any] = REFERENCE["two_phase"]["VL1"]
AD1: dict[str, Any] = REFERENCE["adiabatic"]["AD1"]
SHIFT = {"wgs": {"CO": Fraction(-1), "H2O": Fraction(-1), "CO2": Fraction(1), "H2": Fraction(1)}}

# -- registration ----------------------------------------------------------------------------------


def with_basis(change: Callable[[dict[str, Any]], None] = lambda p: None) -> dict[str, Any]:
    """`std.flash`'s manifest with `basis: "elements"` on its point, then `change`d."""
    manifest: dict[str, Any] = copy.deepcopy(dict(MANIFEST))
    manifest["state_points"][0]["basis"] = "elements"
    change(manifest["state_points"][0])
    return manifest


def test_a_point_with_a_basis_is_valid() -> None:
    assert manifest_problem(dict(MANIFEST)) is None
    assert manifest_problem(with_basis()) is None


INVALID: dict[str, tuple[Callable[[dict[str, Any]], Any], str]] = {
    "amounts of no port": (lambda p: p.update(amounts={"rows": ["a"]}), "amounts"),
    "an outlet": (lambda p: p.update(amounts={"port": "vapor"}), "amounts/port"),
    "no inputs": (lambda p: p.pop("inputs"), "inputs"),
    "declared candidates": (lambda p: p.update(candidates=["FLUID"]), "candidates"),
    "spec PS": (lambda p: p.update(spec=[["s", "specific"], ["P", "molar"]]), "spec"),
    "molar enthalpy": (lambda p: p.update(spec=[["h", "molar"], ["P", "molar"]]), "spec"),
    "no reactions": (lambda p: p.update(basis="references"), "basis"),
}


@pytest.mark.parametrize("name", sorted(INVALID))
def test_each_rule_has_its_own_pointer(name: str) -> None:
    change, pointer = INVALID[name]
    assert manifest_problem(with_basis(change)) == f"/state_points/0/{pointer}"


# -- binding ---------------------------------------------------------------------------------------


def refusals(
    basis: str = "elements",
    reactions: Mapping[str, Mapping[str, Fraction]] | None = None,
    change: Mapping[str, Mapping[str, Any]] | None = None,
) -> list[tuple[str, dict[str, Any]]]:
    names = VL1["species"]
    with pytest.raises(CompileRefusedError) as caught:
        Reactor(names, [VL1["feed"]], "TP", 440.0, 1e5, basis=basis, reactions=reactions,
                change=change)  # fmt: skip
    return [(coded.code, dict(coded.params)) for coded in caught.value.refusals]


def named(component: str) -> dict[str, str]:
    return {"instance": "R1", "component": component}


def test_the_refusals_at_binding() -> None:
    no_entropy = {"formation": [{"phase": "ig", "h": -1.0, "s": None}]}
    assert refusals(change={"CO": {"elements": None}}) == [("elements_unknown", named("CO"))]
    assert refusals(change={"CO": {"charge": 1}}) == [("charged_reaction_unsupported", named("CO"))]
    assert refusals(change={"CO": {"anchor_phase": "s:graphite"}}) == [
        ("condensed_phase_unsupported", named("CO"))
    ]
    assert refusals(change={"CO": no_entropy}) == [
        ("component_not_reaction_consistent", {"component": "CO"})
    ]
    twice = {**SHIFT, "again": {c: 2 * nu for c, nu in SHIFT["wgs"].items()}}
    assert refusals("references", twice) == [("reactions_dependent", {"instance": "R1"})]
    makes = {"makes": {"CO": Fraction(1)}}
    assert refusals("references", makes) == [("reactions_not_conservative", {"instance": "R1"})]


def test_an_inert_needs_no_reaction_data() -> None:
    """Argon does not react: neither its formation nor, beside declared reactions, its elements."""
    names, feed = [*VL1["species"], "Ar"], [*VL1["feed"], 0.5]
    bare = {"Ar": {"formation": None}}
    Reactor(names, [feed], "TP", 700.0, 1e5, change=bare)
    whole = Reactor(names, [feed], "TP", 700.0, 1e5, basis="references", reactions=SHIFT)
    bare = {"Ar": {"formation": None, "elements": None}}
    part = Reactor(
        names, [feed], "TP", 700.0, 1e5, basis="references", reactions=SHIFT, change=bare
    )
    ends = [r.solve().x.tolist() for r in (whole, part)]
    assert ends[0] == pytest.approx(ends[1], rel=1e-12)


# -- the compiled reactor --------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["ST9", "ST10"])
def test_a26_two_connections_of_one_port(name: str) -> None:
    """The compiled point, opened and evaluated at the inlets' own doubles, sums them exactly; the
    control, one connection with the binary64 sum, is wrong by the whole excess. Not the end of a
    solve: Newton's step moves a specified 2.0 mol/s by one ulp, 2e4 times the excess (FINDING
    X13-WO3b-ULP), and the point then answers the inlets it is given."""
    case = REFERENCE["near_stoichiometric"][name]

    def outlet(inlets: Sequence[Sequence[float]]) -> list[float]:
        reactor = Reactor(case["species"], inlets, "TP", case["T"], case["P"], ideal=True)
        x = np.array([reactor.start[v] for v in reactor.problem.variable_ids])
        at = reactor.problem.point_inputs(POINT, x)
        reactor.model.open(POINT, at)
        found = reactor.model.evaluate(POINT, at)
        return [sum(column) for column in zip(*found.phase_amounts, strict=True)]

    inlets = [[float(a) for a in inlet] for inlet in case["inlets"]]
    assert largest_error(outlet(inlets), case["n"]) <= 1e-10
    summed = [[a + b for a, b in zip(*inlets, strict=True)]]
    assert largest_error(outlet(summed), case["n"]) > 1e-6


def solved(form: str) -> tuple[Reactor, np.ndarray]:
    """VL1, two phases, from two unequal inlets, at (T, P) and at its enthalpy."""
    feed = [float(a) for a in VL1["feed"]]
    inlets = [[0.25 * a for a in feed], [0.75 * a for a in feed]]
    mass = sum(m * a for m, a in zip(masses(VL1["species"]), feed, strict=True))
    level = 440.0 if form == "TP" else float(VL1["enthalpy_flow_W"]) / mass
    reactor = Reactor(VL1["species"], inlets, form, level, VL1["P"])
    end = reactor.solve()
    assert end.outcome == "CONVERGED", end.message
    return reactor, np.asarray(end.x, dtype=float)


@pytest.mark.parametrize("form", ["TP", "PH"])
def test_the_solve_closes_the_balances(form: str) -> None:
    reactor, x = solved(form)
    at, names = reactor.state(x), reactor.names
    into = np.sum([[at[v] for v in s.amounts] for s in reactor.into], axis=0)
    out = np.array([at[v] for v in reactor.out.amounts])
    assert largest_error(out.tolist(), VL1["n"]) <= 1e-9
    gap = np.array(elements(names), dtype=float) @ (out - into)
    assert np.abs(gap).max() <= 1e-10
    if form == "PH":
        mass = np.array(masses(names))
        flows = sum(at[s.h] * (mass @ [at[v] for v in s.amounts]) for s in reactor.into)
        assert abs(flows - at[reactor.out.h] * (mass @ out)) <= 1e-9 * R * 440.0 * out.sum()
        found = reactor.model.evaluate(POINT, reactor.problem.point_inputs(POINT, x))
        assert abs(found.temperature - 440.0) <= 1e-6


def differences(
    reactor: Reactor, x: np.ndarray, step: float, columns_of: Sequence[int]
) -> np.ndarray:
    """The Jacobian's columns `columns_of` by central differences, a step `step` of their size."""
    columns = []
    for k in columns_of:
        size = 1.0 if x[k] == 0.0 else abs(x[k])
        ends = []
        for way in (1.0, -1.0):
            moved = x.copy()
            moved[k] += way * step * size
            ends.append(np.array(reactor.problem.residual(moved)))
        columns.append((ends[0] - ends[1]) / (2.0 * step * size))
    return np.array(columns).T


@pytest.mark.parametrize("form", ["TP", "PH"])
def test_the_jacobian_against_differences(form: str) -> None:
    reactor, x = solved(form)
    ids = reactor.problem.variable_ids
    fed = {v for s in reactor.into for v in s.amounts if reactor.start[v] == 0.0}
    kept = [k for k, v in enumerate(ids) if v not in fed]
    size = np.where(x == 0.0, 1.0, np.abs(x))
    exact = (reactor.problem.jacobian(x).toarray() * size)[:, kept]
    row = np.abs(exact).max(axis=1)[:, None]
    row[row == 0.0] = 1.0  # the specification of a column left out

    def worst(a: np.ndarray, b: np.ndarray) -> float:
        return float((np.abs(a - b) / row).max())

    wide, near = (differences(reactor, x, h, kept) * size[kept] for h in (2e-5, 1e-5))
    best = (4.0 * near - wide) / 3.0
    floor, error = worst(best, near), worst(best, exact)
    print(f"\n{form}: differences among themselves {floor:.1e}, against the Jacobian {error:.1e}")
    assert error <= 1e-6
    # the control: the derivatives of the second slot dropped
    evaluated = reactor.model.evaluate(POINT, reactor.problem.point_inputs(POINT, x))
    dropped = np.array(evaluated.phase_amount_rows[1])
    level = kept.index(ids.index(owned("T" if form == "TP" else "h")))
    slots = [kept.index(ids.index(v)) for v in reactor.out.amounts]
    wrong = exact.copy()
    for c, at in enumerate(slots):
        rows = [r for r in range(len(exact)) if exact[r, at] != 0.0 and exact[r, level] != 0.0]
        for r in rows:
            wrong[r, level] += dropped[c, -2] * size[kept[level]]
    assert worst(best, wrong) > 1e-3


def test_a_claim_opens_the_reacting_point_as_it_is() -> None:
    """ADR 0081 D2 at a point with a basis: the anchor's claim reads back T and the slots bitwise,
    without a solve; a changed phase set is not built (package TX)."""
    reactor, x = solved("TP")
    inputs = reactor.problem.point_inputs(POINT, x)
    before = reactor.model.evaluate(POINT, inputs)
    signature = reactor.model.signature(POINT)
    assert signature is not None and len(signature) == 2
    reactor.model.anchor(POINT, inputs)
    after = reactor.model.evaluate(POINT, inputs)
    assert (after.temperature, after.phase_amounts) == (before.temperature, before.phase_amounts)
    assert after.values == before.values
    with pytest.raises(StatePointRefusedError) as raised:
        reactor.model.open_at(POINT, inputs, (label(signature[0]),))
    assert raised.value.coded.code == "construct_unavailable"
    assert raised.value.coded.params["construct"] == "open_at:conserved_basis"


def test_the_adiabatic_shift_reaches_the_registered_temperature() -> None:
    names = tuple(AD1["species"])
    feed = [float(a) for a in AD1["feed"]]
    mass = sum(m * a for m, a in zip(masses(names), feed, strict=True))
    reactor = Reactor(names, [feed], "PH", float(AD1["enthalpy_flow_W"]) / mass, AD1["P"])
    end = reactor.solve()
    assert end.outcome == "CONVERGED", end.message
    found = reactor.model.evaluate(POINT, reactor.problem.point_inputs(POINT, end.x))
    assert abs(found.temperature - float(AD1["T"])) <= 1e-4


def test_the_evidence_member_of_the_point() -> None:
    """`phase_report.points[]` has `reaction_equilibrium` at a point with a basis (ADR 0082)."""
    reactor = Reactor(VL1["species"], [VL1["feed"]], "TP", 440.0, VL1["P"])
    report = _phase_report(reactor.problem, reactor.solve())
    assert report is not None
    (entry,) = report.as_document()["points"]
    found = entry["reaction_equilibrium"]
    assert found["basis_species"] == ["H2O", "CO2", "H2"]
    assert 0.0 <= found["accuracy"] <= 1e-9 and found["near_threshold"] is False
    schema = json.loads((SCHEMAS / "solution-certificate.schema.json").read_text())
    shape = schema["properties"]["phase_report"]["properties"]["points"]["items"]["properties"]
    jsonschema.validate(found, shape["reaction_equilibrium"])
    assert PhaseReport.from_document(report.as_document()) == report
