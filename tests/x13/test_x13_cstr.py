"""`std.cstr` through the v2 route: X13-spec section 7, A17 (KC1, KC4), A18 (KC2), A19 (KC3),
A24 and A29 (KC5), with the notices of the kinetic units."""

from __future__ import annotations

import math
from dataclasses import replace
from typing import Any

import pytest
from unit_support import (
    SHIFT,
    UNIT,
    document,
    failed_solves,
    failing,
    outlet,
    power_law,
    quantity,
    rate,
    refusals,
    run,
)
from x13_support import REFERENCE

from openflowsheet.application import v2_run_report
from openflowsheet.application.v2_start_march import STEADY
from openflowsheet.material import point_eval
from openflowsheet.std import cstr as unit

CSTR = "std.cstr"
FLOW = 3.1e-8
CASES = REFERENCE["stirred_tank"]
LOOP = ("H2", "N2", "NH3", "Ar", "CH4")
SHIFT_SPECIES = ("CO", "H2O", "CO2", "H2")
HABER = {"N2": -1, "H2": -3, "NH3": 2}
FORWARD = {"CO": 1, "H2O": 1}
M01 = {"method": "composed.pr-c1-v1", "records": "benchmarks/m01/components.yaml"}
NOT_UNIQUE = ("steady_state_not_unique_checked", {"instance": UNIT})
AT_REST = ("reaction_at_rest", {"instance": UNIT, "reaction": "r1"})


def cstr(
    case: dict[str, Any],
    volume: float,
    orders: dict[str, float],
    *,
    nu: dict[str, int] | None = None,
    reversible: bool = False,
    driving: str = "partial_pressure",
    law: tuple[float, float, float] | None = None,
    **given: Any,
) -> dict[str, Any]:
    k_ref, e_a, t_ref = law or case["law"]
    named = case.get("species", SHIFT_SPECIES)
    feed = dict(zip(named, case["feed"], strict=True))
    # the PR-C1 method has its own five components
    species = LOOP if given.get("method") == "composed.pr-c1-v1" else named
    inlet = case.get("T", case.get("T_in"))
    return document(
        CSTR, species, [(feed, inlet)], case["P"],
        reactions={"r1": nu or SHIFT},
        kinetics=power_law({"r1": rate(k_ref, t_ref, e_a, orders, reversible)}, driving),
        parameters={"volume": quantity("volume", "m3", volume)},
        **{"temperature": case.get("T"), **given},
    )  # fmt: skip


def verified(revision: dict[str, Any]) -> Any:
    found = run(revision)
    assert (found.result.outcome, failing(found)) == ("CONVERGED", [])
    assert found.certificate.verification_status == "VERIFIED"
    return found


def unjudged(found: Any, given: dict[str, Any]) -> list[tuple[str, str | None]]:
    """`failing`, on the PR-C1 method without the checks its delegate cannot serve at absent
    components, on any unit: the stability search and what rests on it."""
    left = failing(found)
    if not given:
        return left
    return [c for c in left if c[1] != "trial_search_refused" and "unsourced" not in str(c[1])]


def extent(found: Any) -> float:
    return float(found.state()[f"{UNIT}~xi[r1]"])


def temperature(found: Any) -> float:
    return float(next(p.temperature for p in found.certified.stream_points if p.connection == "S"))


def notices(found: Any) -> list[tuple[str, dict[str, Any]]]:
    return [(n.code, dict(n.params)) for n in found.notices]


def test_a17_kc1_is_the_closed_form() -> None:
    case = CASES["KC1"]
    found = verified(cstr(case, case["V_m3"], {"CO": 1}))
    assert extent(found) == pytest.approx(0.75, rel=0, abs=FLOW)
    assert NOT_UNIQUE in notices(found) and AT_REST not in notices(found)
    checked = {c.id for c in found.certificate.checks}
    assert f"rate.{UNIT}.r1" in checked and f"rate_direction.{UNIT}.r1" not in checked


@pytest.mark.parametrize("given", [{}, M01], ids=["cubic.pr-v1", "composed.pr-c1-v1"])
def test_a17_kc4_changes_the_moles(given: dict[str, Any]) -> None:
    case = CASES["KC4"]
    found = run(cstr(case, case["V_m3"], {"N2": 1}, nu=HABER, **given))
    assert (found.result.outcome, unjudged(found, given)) == ("CONVERGED", [])
    assert extent(found) == pytest.approx(float(case["extent"]), rel=0, abs=FLOW)


NOT_FOUND = "steady_state_not_found"
UNRESOLVED = ("rate_beyond_resolution", {"instance": UNIT, "reaction": "r1"})
#: V6's two checks of KC2, and the solver's own row of the same rate.
V6 = (f"rate.{UNIT}.r1", f"rate_direction.{UNIT}.r1")
RATE_ROW = f"residual.{UNIT}.rate[r1]"
#: What rounding can make of the two rows of the rate at V = 1e6 m3, mol/s: 100 units in the last
#: place of the outlet's h, each 3.1e-9. Measured 2.0e-8; a K 1 % off makes it 3.2e3.
ROUNDED = 3.1e-7


def kc2_at(volume: float) -> dict[str, Any]:
    return cstr(CASES["KC2"], volume, FORWARD, reversible=True, driving="fugacity")


def kc2(volume: float) -> Any:
    return run(kc2_at(volume))


def at_the_registered_extent(found: Any, volume: str) -> None:
    expected = float(CASES["KC2"]["extent_by_V_m3"][volume])
    assert extent(found) == pytest.approx(expected, rel=0, abs=FLOW)


@pytest.mark.parametrize("volume", ["0.1", "10.0"])
def test_a18_kc2_tends_to_the_equilibrium(volume: str) -> None:
    found = verified(kc2_at(float(volume)))
    at_the_registered_extent(found, volume)
    assert AT_REST not in notices(found) and UNRESOLVED not in notices(found)


@pytest.mark.parametrize("failed", [False, True], ids=["as served", "failed by hand"])
def test_a18_kc2_where_rounding_decides_the_end_of_the_run(failed: bool, monkeypatch: Any) -> None:
    """V = 1e6 m3 (X13-rulings 15): rounding moves the row of the rate beyond its tolerance, and so
    the run converges or not by rounding. In both ends the extent is right, the notice is there, the
    run is not VERIFIED, and what is beyond a tolerance is the rate alone, by rounding alone. V6
    judges a converged run; a failed one has no V6."""
    if failed:
        failed_solves(monkeypatch, 3)
    found = kc2(1e6)
    at_the_registered_extent(found, "1000000.0")
    assert UNRESOLVED in notices(found) and AT_REST not in notices(found)
    assert NOT_FOUND not in {code for code, _ in notices(found)}
    certificate = found.certificate
    assert certificate.verification_status != "VERIFIED"
    regularity = certificate.regularity
    assert regularity is not None
    assert (regularity.status, regularity.ill_conditioned_reason) == ("ILL_CONDITIONED", "relative")
    checks = {c.id: c for c in certificate.checks}
    assert {name for name, c in checks.items() if c.result == "fail"} <= {RATE_ROW, V6[0]}
    assert abs(checks[RATE_ROW].value) <= ROUNDED
    if found.result.converged:
        assert abs(checks[V6[0]].value) <= ROUNDED and checks[V6[1]].result == "pass"
        assert {name for name, _ in failing(found)} <= {RATE_ROW, V6[0]}
    else:
        assert found.result.outcome == ("STAGNATION" if failed else "LINE_SEARCH_FAILED")
        assert not checks.keys() & set(V6)


#: Where a solver whose K is 1 % off is judged, m3: its row resolves the rate (one unit in the last
#: place of h moves it by 3.1e-12) and the tank is near enough to equilibrium for the sign test.
JUDGED_AT = 1e3


def v6_alone_fails(found: Any, factor: float) -> None:
    """The run converges, and V6 is all that fails: by the row, and by the sign if K is too high."""
    assert found.result.outcome == "CONVERGED"
    assert {name for name, _ in failing(found)} == set(V6 if factor > 1.0 else V6[:1])
    assert found.certificate.verification_status == "FAILED"


@pytest.mark.parametrize("factor", [1.01, 0.99])
def test_a18_control_a_solver_k_one_percent_off_fails_v6(
    monkeypatch: pytest.MonkeyPatch, factor: float
) -> None:
    exact = unit.rate_of

    def wrong(reaction: Any, state: Any, a: Any) -> Any:
        def mean(output: str) -> Any:
            moved = math.log(factor) if output == "g_ig_CO2" else 0.0
            return state.mean(output) - moved

        return exact(reaction, replace(state, mean=mean), a)

    monkeypatch.setattr(unit, "rate_of", wrong)
    v6_alone_fails(kc2(JUDGED_AT), factor)


def test_the_notice_of_an_unresolved_rate_is_given_for_a_failed_run_too(monkeypatch: Any) -> None:
    """KC2 at 1e7 m3: rounding decides whether the row comes within its tolerance. The notice is
    there in both cases and the run is not VERIFIED; the second run is failed by hand."""
    served = kc2(1e7)
    assert UNRESOLVED in notices(served)
    assert served.certificate.verification_status != "VERIFIED"
    failed_solves(monkeypatch, 3)
    found = kc2(1e7)
    assert not found.result.converged
    assert UNRESOLVED in notices(found)
    assert NOT_FOUND not in {code for code, _ in notices(found)}


def test_an_unresolved_rate_leaves_out_the_reason_flowsheet_alone() -> None:
    """X13-TWO-NOTICES: `flowsheet` advises a better start of the other units, which is no help
    where rounding decides. The other tanks keep it, and so does every other reason."""

    def told(settling: dict[str, str]) -> list[dict[str, Any]]:
        return [dict(n.params) for n in v2_run_report._unsettled(settling, {"R1"})]

    assert told({"R1": STEADY, "R2": STEADY}) == [{"instance": "R2", "reason": "flowsheet"}]
    assert told({"R1": "steps", "R2": STEADY}) == [{"instance": "R1", "reason": "steps"}]


def test_a_resolved_rate_has_no_notice() -> None:
    """KC2 at 1e4 m3, and where V6 is tried, with the right K; KC1 at 1e6 m3, which has no reverse
    term."""
    assert UNRESOLVED not in notices(verified(kc2_at(JUDGED_AT)))
    assert UNRESOLVED not in notices(kc2(1e4))
    case = CASES["KC1"]
    assert UNRESOLVED not in notices(run(cstr(case, 1e6, {"CO": 1})))


def test_a19_kc3_default_start() -> None:
    case = CASES["KC3"]
    found = verified(cstr(case, case["V_m3"], {"CO": 1}))
    assert temperature(found) == pytest.approx(float(case["temperatures_K"][0]), rel=0, abs=1e-4)
    assert NOT_UNIQUE in notices(found)


def test_a19_kc3_reaches_the_hot_state_from_a_start_there() -> None:
    """The start is the `initialization_hint` of the outlet, which gives the extent too."""
    case = CASES["KC3"]
    hot, xi = float(case["temperatures_K"][2]), float(case["extents"][2])
    revision = cstr(case, case["V_m3"], {"CO": 1})
    amounts = {"CO": 1.0 - xi, "H2O": 3.0 - xi, "CO2": xi, "H2": xi}
    stream = next(c for c in revision["connections"] if c["id"] == "S")
    stream["initialization_hint"] = {
        **{f"S@fluid~n[{c}]": quantity("molar_flow", "mol/s", n) for c, n in amounts.items()},
        "S~T": quantity("temperature", "K", hot),
        "S~P": quantity("pressure", "Pa", case["P"]),
    }
    found = verified(revision)
    assert temperature(found) == pytest.approx(hot, rel=0, abs=1e-4)
    assert NOT_UNIQUE in notices(found)


def test_a29_kc5_rests_away_from_equilibrium() -> None:
    case = CASES["KC5"]
    found = verified(
        cstr(
            case, 2.0, case["orders"], reversible=True, driving="fugacity",
            law=(2.0, 80000.0, 700.0),
        )
    )  # fmt: skip
    assert extent(found).hex() == "0x0.0p+0"
    assert AT_REST in notices(found)


def test_a24_a_dormant_cstr_has_every_amount_and_extent_zero() -> None:
    case = {**CASES["KC2"], "feed": [0.0] * 4}
    found = verified(
        cstr(case, 1.0, FORWARD, reversible=True, driving="fugacity", temperature=None)
    )
    assert [a.hex() for a in outlet(found).values()] == ["0x0.0p+0"] * 4
    assert extent(found).hex() == "0x0.0p+0"
    state = found.state()
    assert state["S~h"].hex() == state["F1~h"].hex()


# -- other driving forces, several reactions, A25 --------------------------------------------------


@pytest.mark.parametrize("driving", ["fugacity", "concentration"])
@pytest.mark.parametrize("given", [{}, M01], ids=["cubic.pr-v1", "composed.pr-c1-v1"])
def test_every_driving_force_is_judged_by_the_verifier(driving: str, given: dict[str, Any]) -> None:
    case = CASES["KC4"]
    law = (2.0, 80000.0, 700.0) if driving == "fugacity" else (0.1, 80000.0, 700.0)
    found = run(cstr(case, 1.5, {"N2": 1, "H2": 1.5}, nu=HABER, driving=driving, law=law,
                     **given))  # fmt: skip
    assert (found.result.outcome, unjudged(found, given)) == ("CONVERGED", [])
    assert next(c.result for c in found.certificate.checks if c.id == f"rate.{UNIT}.r1") == "pass"
    assert 0.01 < extent(found) < 0.99


def test_dependent_reactions_have_their_own_extents() -> None:
    """The same reaction twice, with k and 2 k: the extents are 1 : 2 and sum to KC1's at 3 k."""
    case = CASES["KC1"]
    revision = cstr(case, case["V_m3"], {"CO": 1})
    (listed,) = revision["reaction_sets"]
    listed["reactions"].append({**listed["reactions"][0], "id": "r2"})
    k_ref, e_a, t_ref = case["law"]
    listed["kinetics"]["rates"]["r2"] = rate(2 * k_ref, t_ref, e_a, {"CO": 1})
    found = verified(revision)
    second = float(found.state()[f"{UNIT}~xi[r2]"])
    assert second == pytest.approx(2 * extent(found), rel=1e-9)
    assert extent(found) + second == pytest.approx(0.9, rel=0, abs=FLOW)


@pytest.mark.parametrize("factor", [1.01, 0.99])
def test_a25_a_solver_with_a_wrong_equilibrium_constant_fails_v6(
    factor: float, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The solver's K 1 % off by its g° of CO; the verifier has its own."""
    honest = point_eval._ideal_potential

    def wrong(provider: Any, component: str, temperature: float) -> Any:
        value, *rest = honest(provider, component, temperature)
        return (value + math.log(factor) * (component == "CO"), *rest)

    monkeypatch.setattr(point_eval, "_ideal_potential", wrong)
    v6_alone_fails(kc2(JUDGED_AT), factor)


# -- A16: the kinetic codes ------------------------------------------------------------------------

KC1, KC2 = CASES["KC1"], CASES["KC2"]
#: Water at 300 K and 1 bar beside CO: two phases.
WET = {**KC1, "T": 300.0, "P": 1e5}


@pytest.mark.parametrize(
    ("revision", "expected"),
    [
        (
            cstr(KC1, 1.0, {"CO": 0.5}),
            [("rate_order_unsupported", {"set": "rs", "reaction": "r1", "component": "CO"})],
        ),
        (  # the reverse order of H2O is -1
            cstr(KC2, 1.0, {"CO": 1}, reversible=True, driving="fugacity"),
            [("rate_order_unsupported", {"set": "rs", "reaction": "r1", "component": "H2O"})],
        ),
        (
            cstr(KC2, 1.0, FORWARD, reversible=True),
            [("rate_equilibrium_inconsistent", {"set": "rs", "reaction": "r1"})],
        ),
        (
            cstr(CASES["KC4"], 1.0, {"N2": 1, "H2": 3}, nu=HABER, reversible=True,
                 driving="fugacity", **M01),
            [("capability_missing",
              {"unit": CSTR, "method": "composed.pr-c1-v1", "capability": "vocab:s_ig:1"})],
        ),
        (
            cstr(WET, 1.0, {"CO": 1}),
            [("reaction_phase_ambiguous", {"instance": UNIT, "signature": "FLUID+FLUID.2"})],
        ),
    ],
    ids=["order", "reverse order", "driving", "method", "two phases"],
)  # fmt: skip
def test_a16_kinetic_codes(revision: dict[str, Any], expected: list[Any]) -> None:
    assert refusals(revision) == expected


def test_a16_a_reversible_reaction_needs_the_formation_data() -> None:
    species = ("H2", "O2", "H2O")
    case = {"species": species, "feed": [1.0, 1.0, 0.0], "T": 700.0, "P": 1e5,
            "law": KC1["law"]}  # fmt: skip
    nu = {"H2": -2, "O2": -1, "H2O": 2}
    given = {"nu": nu, "driving": "fugacity", "records": "benchmarks/l01/components.yaml"}
    revision = cstr(case, 1.0, {"H2": 2, "O2": 1}, reversible=True, **given)
    codes = [("component_not_reaction_consistent", {"component": c}) for c in sorted(species)]
    assert refusals(revision) == codes


def test_a16_a_unit_with_rates_needs_a_set_that_states_them() -> None:
    revision = cstr(KC1, 1.0, {"CO": 1})
    del revision["reaction_sets"][0]["kinetics"]
    missing = ("references_invalid", {"instance": UNIT, "reason": "kinetics"})
    assert refusals(revision) == [missing]
