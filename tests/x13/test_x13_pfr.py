"""`std.pfr` through the v2 route: X13-spec section 7, A20 (PF1), A21 and A22 (PF2), A23 (PF3), A24
and A29, A30 (PF4), A36 (PF5), A48 (PF5 through the service), A49 (PF7), and the refusal
`discretisation_unresolved`."""

from __future__ import annotations

import json
import math
from dataclasses import replace
from typing import Any

import numpy as np
import pytest
from flash_support import RECORDS
from flash_support import provider as method
from unit_support import (
    ROOT,
    SHIFT,
    UNIT,
    document,
    failing,
    outlet,
    power_law,
    quantity,
    rate,
    refusals,
    run,
)
from x13_support import REFERENCE

from openflowsheet.application import v2_compiled_run, v2_run_report
from openflowsheet.application import v2_plug_flow_start as start
from openflowsheet.material import model as model_module
from openflowsheet.std import pfr as unit
from openflowsheet.units_v2.nodes import point_node
from openflowsheet.units_v2.points import handle
from openflowsheet.verify import plug_flow_check
from openflowsheet.verify.plug_flow_check import PlugUnit
from openflowsheet.verify.rate_check import RateTerms

FLOW = 3.1e-8
SPECIES = ("CO", "H2O", "CO2", "H2")
FORWARD = {"CO": 1, "H2O": 1}


def pfr(
    elements: int,
    volume: float,
    pressure: float,
    feed: tuple[float, ...],
    inlet: float,
    law: dict[str, Any],
    *,
    thermal: str = "uniform_flux",
    driving: str = "fugacity",
    nu: dict[str, Any] | None = None,
    **given: Any,
) -> dict[str, Any]:
    return document(
        "std.pfr", SPECIES, [(dict(zip(SPECIES, feed, strict=True)), inlet)], pressure,
        reactions={"r1": nu or SHIFT},
        kinetics=power_law({"r1": law}, driving),
        parameters={
            "volume": quantity("volume", "m3", volume),
            "elements": quantity("dimensionless", "1", elements),
            "thermal": thermal,
        },
        **given,
    )  # fmt: skip


def pf1(elements: int, **given: Any) -> dict[str, Any]:
    law = rate(2.0, 700.0, 80e3, {"CO": 1})
    return pfr(
        elements, 1.5, 2e5, (1.0, 1.0, 0.0, 0.0), 700.0, law,
        **{"thermal": "isothermal", "driving": "partial_pressure", "temperature": 700.0, **given},
    )  # fmt: skip


def closed_form(elements: int) -> float:
    """1 - R_3(-Da/N)^N with Da = 3, R_3 the stability function of the scheme."""
    y = 3.0 / elements
    ratio = (1 - 2 * y / 5 + y**2 / 20) / (1 + 3 * y / 5 + 3 * y**2 / 20 + y**3 / 60)
    return 1.0 - ratio**elements


@pytest.mark.parametrize("elements", [1, 2, 4, 8, 16])
def test_a20_the_outlet_is_the_closed_form_of_the_scheme(elements: int) -> None:
    found = run(pf1(elements))
    assert found.result.outcome == "CONVERGED"
    assert outlet(found)["CO2"] == pytest.approx(closed_form(elements), abs=FLOW, rel=0)


def pf2(elements: int, volume: float = 1.0, **given: Any) -> dict[str, Any]:
    law = rate(10.0, 700.0, 60e3, FORWARD, True)
    return pfr(elements, volume, 1e5, (1.0, 3.0, 0.0, 0.0), 600.0, law, **given)


def check(found: Any, name: str = f"discretisation.{UNIT}") -> Any:
    return next(c for c in found.certificate.checks if c.id == name)


def told(found: Any) -> list[str]:
    return sorted(n.code for n in found.notices)


CASES = REFERENCE["plug_flow"]
ERROR = 1.34e-7


def test_a21_a22_pf2_at_16_elements_is_the_scheme_s_value_and_verified() -> None:
    found = run(pf2(16))
    assert (found.certificate.verification_status, failing(found)) == ("VERIFIED", [])
    assert outlet(found)["CO2"] == pytest.approx(0.785208383202501, abs=FLOW, rel=0)
    row = check(found)
    assert 1.0 <= row.value / ERROR <= 1.5
    assert row.tolerance == pytest.approx(7.85e-7, rel=1e-3)
    assert "reaction_at_rest" not in told(found)
    assert "steady_state_not_unique_checked" in told(found)


def test_a23_a_long_reactor_is_the_gibbs_reactor() -> None:
    found = run(pf2(40, volume=5.0))
    assert (found.certificate.verification_status, failing(found)) == ("VERIFIED", [])
    equilibrium = REFERENCE["adiabatic"]["AD1"]["n"][2]
    assert outlet(found)["CO2"] == pytest.approx(float(equilibrium), abs=FLOW, rel=0)


def test_a22_pf2_at_4_elements_fails_the_check_with_its_estimate() -> None:
    found = run(pf2(4))
    row = check(found)
    assert found.certificate.verification_status == "FAILED"
    assert failing(found) == [(row.id, row.reason)]
    assert row.value == pytest.approx(1.54e-4, rel=0.01)
    assert row.reason.startswith(f"discretisation_unresolved({UNIT}, 4)")


def test_a25_a_defect_in_the_solver_s_coefficients_fails_v7(monkeypatch: Any) -> None:
    """a_11 of the unit and of its start 1 % too large; the verifier's own are computed."""
    a = [list(row) for row in unit.RADAU_A]
    a[0][0] *= 1.01
    monkeypatch.setattr(unit, "RADAU_A", a)
    monkeypatch.setattr(start, "_A", np.array(a))
    found = run(pf2(8))
    assert [name for name, _ in failing(found)] == [f"discretisation.{UNIT}"]
    assert check(found).value > 2 * 5.571e-6


def test_an_outlet_at_another_temperature_than_t_r_fails_its_row(monkeypatch: Any) -> None:
    """M1 of the review: `iso` reads the enthalpy of node 1. The solver, the fresh compile and V7's
    marches then agree at a T_R of 590 K beside an outlet of 700 K."""
    row = f"isothermal.{UNIT}"
    right = check(run(pf1(4)), row)
    assert right.result == "pass" and right.value < 1e-7

    def iso_of_node_1(rows: Any) -> list[Any]:
        first, out = point_node(rows.unit.point, 1), rows.side.out

        def iso(x: Any, o: Any, p: Any, a: Any) -> Any:
            return out.mass_flow(x) * x[out.h] - handle(o, first).point_output("enthalpy_flow")

        return [unit._row("iso", iso, "heat_rate")]

    monkeypatch.setattr(unit._Rows, "isothermal", iso_of_node_1)
    found = run(pf1(4))
    assert found.result.outcome == "CONVERGED"
    assert found.state()[f"{UNIT}~x[t_reactor]"] == pytest.approx(589.947, abs=0.01)
    assert found.certificate.verification_status == "FAILED"
    assert [name for name, _ in failing(found)] == [row]
    assert check(found, row).value > 1e3


def formation(record: Any) -> dict[str, Any]:
    """The entry the verifier reads of a record."""
    h, s = float(record["formation_ig_h"]), float(record["formation_ig_s"])
    return {"formation": [{"phase": "ig", "h": {"value": h}, "s": {"value": s}}]}


def march(case: dict[str, Any], ideal: bool, nu: dict[str, float], isothermal: bool) -> Any:
    """The verifier's reactor of a registered case and its method; the outlet is filled in later."""
    provider = method(SPECIES, ideal=ideal)
    k_ref, e_a, t_ref = case["law"]
    orders = dict(FORWARD) if isothermal is False else {"CO": 1.5, "H2O": 1.5}
    law = RateTerms("r1", "xi", nu, "fugacity", k_ref, t_ref, e_a, orders, True)
    feed = tuple(case["feed"])
    t = float(case["T" if isothermal else "T_in"])
    held = t if isothermal else None
    one = PlugUnit(UNIT, 1, 1.0, (law,), feed, 0.0, 0.0, 1e5, held, t, (0.0,))
    records = [(c, formation(RECORDS[c])) for c in SPECIES]
    at = plug_flow_check._March(one, provider, records, "FLUID", "m")._fluid(t, np.array(feed))
    return replace(one, enthalpy=at.enthalpy_flow), provider, records


def judged(one: Any, provider: Any, records: Any, elements: int) -> tuple[Any, float]:
    (own,) = plug_flow_check.outlets(one, provider, records, "FLUID", "m", [elements])
    at = replace(one, elements=elements, outlet=tuple(own))
    return plug_flow_check.discretisation_check(at, provider, records, "FLUID", "m"), own[0]


FALSE = json.loads((ROOT / "docs/derivations/scripts/x13_ignition.json").read_text("utf-8"))[
    "false_outlets"
]


def a_false_end(name: str, own: float, row: Any, size: float = 1.0) -> str:
    """`row` fails on the order alone, at the end of grids 4, 8 and 16 that belongs to `own`, the
    outlet of N = 4: HHH or CHH. The last element of each grid has two ignited outlets; rounding
    decides which one the solver's start reaches, and the check's marches take the all-hot one
    (X13-rulings 13; X13-WO13). Returns the kind of `own`."""
    outlets = [size * float(x) for x in FALSE[name]["outlets"]["4"]]
    which = 0 if abs(own - outlets[0]) < abs(own - outlets[1]) else 1
    assert own == pytest.approx(outlets[which], rel=0, abs=1e-10 * size)
    assert row.result == "fail" and row.value < row.tolerance
    order = float(row.reason.split("observed order ")[1].split(",")[0])
    epsilon, expected = map(float, FALSE[name]["ends_eps_order"][4 * which])
    assert row.value == pytest.approx(size * epsilon, rel=0.005)
    assert order == pytest.approx(expected, rel=0, abs=0.01)
    return "HC"[which]


def test_a36_pf5_agrees_on_three_grids_and_fails_on_the_order() -> None:
    row, own = judged(*march(CASES["PF5"], True, dict(SHIFT), False), 4)
    assert a_false_end("A36", own, row) == "H"


UNRESOLVED = ("rate_beyond_resolution", {"instance": UNIT, "reaction": "r1"})


def false_ignition(size: float, k_ref: float) -> Any:
    """The run of PF5 on `cubic.pr-v1` with its feed and its volume times `size`."""
    law = rate(k_ref, 500.0, 300e3, FORWARD, True)
    return run(pfr(4, size, 1e5, (size, 3.0 * size, 0.0, 0.0), 500.0, law))


def reverse_flow(found: Any) -> float:
    (one,) = (u for u in found.problem.units if u.binding.instance == UNIT)
    ((flow, _),) = v2_run_report.reverse_flows(found.problem, one, found.result.x).values()
    return float(flow)


#: The part of an element's reverse flow that its row 3 holds: all of it, or without a_31, where
#: stage 1 is cold.
HOT = (1.0, 1.0 - (16.0 - math.sqrt(6.0)) / 36.0)


def notices(found: Any) -> list[tuple[str, dict[str, Any]]]:
    return [(n.code, dict(n.params)) for n in found.notices]


def test_a48_pf5_through_the_service_fails_and_says_why() -> None:
    """The solve can meet its tolerance by rounding, rarely (X13-rulings 15, X13-A48-CONVERGES). In
    both ends the run is FAILED and says why; in a converged one V7 sees the false outlet."""
    found = false_ignition(1.0, 0.13375)
    assert found.certificate.verification_status == "FAILED"
    if found.result.converged:
        assert check(found).result == "fail"
    else:
        assert v2_compiled_run.converged_states(found) == {}
    assert UNRESOLVED in notices(found)
    assert any(reverse_flow(found) == pytest.approx(part * 6.96e6, rel=0.01) for part in HOT)


def test_a49_the_order_rule_through_the_service() -> None:
    """PF7: rounding does not stop the solve, and only the order of V7 sees the false outlet."""
    found, size = false_ignition(0.001, 0.13543), 0.001
    assert found.result.outcome == "CONVERGED"
    assert outlet(found)["CO2"] == pytest.approx(9.32541181960211e-4, rel=0, abs=1e-9)
    row = check(found)
    assert failing(found) == [(row.id, row.reason)]
    a_false_end("A49", outlet(found)["CO2"], row, size)
    assert row.tolerance == pytest.approx(9.3e-7 * size, rel=0.01)
    assert found.certificate.verification_status == "FAILED"
    assert UNRESOLVED not in notices(found)
    assert any(reverse_flow(found) == pytest.approx(part * 7.05e3, rel=0.01) for part in HOT)


def test_a48_a_resolved_reactor_has_no_notice() -> None:
    """PF2 at N = 16; PF6 is in `test_x13_second_start.py`."""
    assert UNRESOLVED not in notices(run(pf2(16)))


HALF = {c: 1.5 * nu for c, nu in SHIFT.items()}


def test_a30_pf4_has_the_order_of_its_reverse_rate() -> None:
    one, provider, records = march(CASES["PF4"], False, HALF, True)
    row, own = judged(one, provider, records, 8)
    assert own == pytest.approx(0.24685424201137, abs=1e-9)
    assert 1.0 <= row.value / 5.85e-9 <= 1.5
    grids = plug_flow_check.outlets(one, provider, records, "FLUID", "m", (32, 64, 128))
    first, second = abs(grids[0] - grids[1])[0], abs(grids[1] - grids[2])[0]
    assert math.log2(first / second) == pytest.approx(2.5, abs=0.2)


def test_a30_pf4_through_the_service() -> None:
    nu = {c: (3 * v, 2) for c, v in SHIFT.items()}
    law = rate(8.0, 700.0, 0.0, {"CO": 1.5, "H2O": 1.5}, True)
    found = run(
        pfr(
            8, 1.0, 1e5, (1.0, 1.0, 0.5, 0.0), 700.0, law,
            thermal="isothermal", nu=nu, temperature=700.0,
        )
    )  # fmt: skip
    assert found.certificate.verification_status == "VERIFIED"
    assert outlet(found)["H2"] / 1.5 == pytest.approx(0.24685424201137, abs=1e-9)


@pytest.mark.parametrize("thermal", ["uniform_flux", "isothermal"])
def test_a24_a29_a_reaction_at_rest_returns_the_feed_and_says_so(thermal: str) -> None:
    law = rate(1.0, 700.0, 0.0, {"CO": 2, "H2O": 1}, True)
    given = pfr(2, 1.0, 1e5, (0.0, 0.0, 1.0, 1.0), 700.0, law, thermal=thermal)
    found = run(given)
    assert (found.certificate.verification_status, failing(found)) == ("VERIFIED", [])
    assert outlet(found) == {"CO": 0.0, "H2O": 0.0, "CO2": 1.0, "H2": 1.0}
    assert all(v == 0.0 for k, v in found.state().items() if "~xi[" in k)
    assert "reaction_at_rest" in told(found)


def pinned(revision: dict[str, Any]) -> dict[str, Any]:
    """The duty's specification replaced by one of T_R."""
    q = next(s for s in revision["specifications"] if s["id"] == "q")
    q.update(target={"variable": f"{UNIT}~x[t_reactor]"}, kind="temperature", unit="K", value=700.0)
    return revision


@pytest.mark.parametrize("closed", ["duty", "outlet", "T_R"])
@pytest.mark.parametrize("thermal", ["uniform_flux", "isothermal"])
def test_a24_zero_flow(thermal: str, closed: str) -> None:
    if (thermal, closed) == ("uniform_flux", "T_R"):
        pytest.skip("no T_R")
    law = rate(10.0, 700.0, 60e3, FORWARD, True)
    aim = {"temperature": 700.0} if closed == "outlet" else {}
    given = pfr(2, 1.0, 1e5, (0.0, 0.0, 0.0, 0.0), 600.0, law, thermal=thermal, **aim)
    found = run(pinned(given) if closed == "T_R" else given)
    assert (found.certificate.verification_status, failing(found)) == ("VERIFIED", [])
    state = found.state()
    still = [v for k, v in state.items() if "~xi[" in k or k.startswith("S@")]
    assert len(still) == 10 and all(v == 0.0 and math.copysign(1.0, v) == 1.0 for v in still)
    assert state["S~h"] == state["F1~h"]
    assert state[f"{UNIT}~Q[duty]"] == 0.0


def test_t_r_as_a_specification_is_t_of_the_outlet() -> None:
    law = rate(2.0, 700.0, 80e3, {"CO": 1})
    given = pfr(
        16, 1.5, 2e5, (1.0, 1.0, 0.0, 0.0), 650.0, law,
        thermal="isothermal", driving="partial_pressure",
    )  # fmt: skip
    found = run(pinned(given))
    assert (found.certificate.verification_status, failing(found)) == ("VERIFIED", [])
    assert outlet(found)["CO2"] == pytest.approx(closed_form(16), abs=FLOW, rel=0)


def test_a16_a_negative_stage_is_discretisation_unresolved() -> None:
    """k V/N = 30 in one element, above the limit 5.14892565 of the scheme."""
    law = rate(20.0, 700.0, 80e3, {"CO": 1})
    given = pfr(
        1, 1.5, 2e5, (1.0, 1.0, 0.0, 0.0), 700.0, law,
        thermal="isothermal", driving="partial_pressure", temperature=700.0,
    )  # fmt: skip
    assert refusals(given) == [("discretisation_unresolved", {"instance": UNIT, "elements": 1})]


def _worst(found: Any) -> float:
    """The largest error of a `colloc` entry against central differences with Richardson's step,
    relative to the largest entry."""
    problem, x = found.problem, np.array(found.result.x)
    rows = [i for i, r in enumerate(problem.row_ids) if ".colloc[" in r]
    exact = problem.jacobian(x).toarray()[rows]
    worst = 0.0
    for j, vid in enumerate(problem.variable_ids):
        if not vid.startswith((f"{UNIT}~", "F1@", "F1~")) or x[j] == 0.0:
            continue
        size, slopes = 1e-4 * abs(x[j]), []
        for h in (size, size / 2):
            up, down = x.copy(), x.copy()
            up[j], down[j] = x[j] + h, x[j] - h
            at = [np.array(problem.residual(v))[rows] for v in (up, down)]
            slopes.append((at[0] - at[1]) / (up[j] - down[j]))
        error = np.abs(exact[:, j] - (4 * slopes[1] - slopes[0]) / 3) * abs(x[j])
        worst = max(worst, float(error.max()))
    return worst


def test_e_x13_6_the_jacobian_of_the_collocation(monkeypatch: Any) -> None:
    found = run(pf2(2))
    assert _worst(found) < 1e-8
    whole = model_module.widened

    def without_nu(evaluation: Any, width: int, inlets: int, extents: Any) -> Any:
        return whole(
            evaluation, width, inlets, tuple(replace(e, stoichiometry=()) for e in extents)
        )

    monkeypatch.setattr(model_module, "widened", without_nu)
    found.problem.model._cache.clear()
    assert _worst(found) > 1e-3
