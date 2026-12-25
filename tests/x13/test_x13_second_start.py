"""The second start of the kinetic reactors after a failed solve (X13-spec 3.2 and 3.3; D08-X13-R5,
ruling 7): X13.A42 (KC6), A43 (KC7), A44 (KC8) and A46 (PF6), tanks in series and in a recycle
(the third start: `test_x13_recycle.py`).
A45, that no converged run changes, holds by A19 and the cases of `test_x13_cstr.py` with the count
of `test_a_converged_run_has_no_second_start`."""

from __future__ import annotations

import json
import math
from collections.abc import Mapping
from typing import Any

import numpy as np
import pytest
from unit_support import (
    ROOT,
    SHIFT,
    UNIT,
    document,
    failing,
    instance,
    outlet,
    power_law,
    quantity,
    rate,
    refusals,
    run,
    specification,
)

from openflowsheet.application import v2_compiled_run, v2_plug_flow_start, v2_reactor_start
from openflowsheet.application.v2_start_march import STEADY, ExhaustedError, settled
from openflowsheet.compile.spec import DomainError
from openflowsheet.verify import plug_flow_check

CASES = json.loads((ROOT / "docs/derivations/scripts/x13_ignition.json").read_text("utf-8"))
FLOW, KELVIN = 3.1e-8, 1e-4
FORWARD = {"CO": 1, "H2O": 1}
METHANATION = {"CO": -1, "H2": -3, "CH4": 1, "H2O": 1}
NOT_FOUND = "steady_state_not_found"


def tank(
    case: Mapping[str, Any],
    laws: Mapping[str, Any],
    species: tuple[str, ...] = tuple(SHIFT),
    driving: str = "fugacity",
    **given: Any,
) -> dict[str, Any]:
    return document(
        "std.cstr", species, [(case["feed"], case.get("T_in", case.get("T")))], case["P"],
        kinetics=power_law(laws, driving),
        parameters={"volume": quantity("volume", "m3", case["V_m3"])},
        **{"reactions": {"r1": SHIFT}, **given},
    )  # fmt: skip


def kc6(k_ref: float) -> dict[str, Any]:
    case = CASES["KC6"]
    _, e_a, t_ref = case["law"]
    return tank(case, {"r1": rate(k_ref, t_ref, e_a, case["orders"], True)})


def kc8() -> dict[str, Any]:
    case = CASES["KC8"]
    k_ref, e_a, t_ref = case["law"]
    law = {"r1": rate(k_ref, t_ref, e_a, case["orders"])}
    return tank(case, law, driving="partial_pressure", temperature=case["T"])


def verified(revision: dict[str, Any]) -> Any:
    found = run(revision)
    assert (found.result.outcome, failing(found)) == ("CONVERGED", [])
    assert found.certificate.verification_status == "VERIFIED"
    return found


def temperature(found: Any, connection: str = "S") -> float:
    points = found.certified.stream_points
    return float(next(p.temperature for p in points if p.connection == connection))


def told(found: Any) -> list[tuple[str, str]]:
    """(instance, reason) of each `steady_state_not_found`."""
    notices = [dict(n.params) for n in found.notices if n.code == NOT_FOUND]
    return [(n["instance"], n["reason"]) for n in notices]


def without_the_march(monkeypatch: pytest.MonkeyPatch) -> None:
    """The control: a run has its first start only."""
    monkeypatch.setattr(v2_compiled_run, "CSTR", "none")


# -- one tank --------------------------------------------------------------------------------------


@pytest.mark.parametrize("k_ref", [0.42, 3.0, 4.2, 42.0])
def test_a42_kc6_is_found_ignited(k_ref: float) -> None:
    case = CASES["KC6"] if k_ref == 4.2 else CASES["KC6"]["by_k_ref"][str(k_ref)]
    found = verified(kc6(k_ref))
    assert found.state()[f"{UNIT}~xi[r1]"] == pytest.approx(float(case["extents"][0]), abs=FLOW)
    assert temperature(found) == pytest.approx(float(case["temperature_K"]), rel=0, abs=KELVIN)
    assert found.start_source == ("initializer" if k_ref == 0.42 else "initializer_repropagated")
    assert told(found) == []


@pytest.mark.parametrize("k_ref", [3.0, 4.2])
def test_a42_control_without_the_second_start(k_ref: float, monkeypatch: Any) -> None:
    without_the_march(monkeypatch)
    found = run(kc6(k_ref))
    assert (found.result.outcome, found.start_source) == ("BOUND_BLOCKED", "initializer")


def kc7(feed: Mapping[str, float]) -> tuple[Any, list[float]]:
    """The verified run of KC7 with this `feed`, and its extents."""
    case = {**CASES["KC7"], "feed": feed}
    laws = {
        name: rate(law["law"][0], law["law"][2], law["law"][1], law["orders"], True)
        for name, law in case["reactions"].items()
    }
    found = verified(
        tank(case, laws, tuple(case["species"]), reactions={"r1": SHIFT, "r2": METHANATION})
    )
    return found, [found.state()[f"{UNIT}~xi[{r}]"] for r in ("r1", "r2")]


def test_reactions_in_series_start_without_the_intermediate() -> None:
    """KC7 fed with CO and water alone: at the start methanation can move neither way."""
    found, extents = kc7({"CO": 1.0, "H2O": 1.9})
    assert found.start_source == "initializer_repropagated"
    assert extents[0] > 0.5 and extents[1] > 1e-3


def test_a43_kc7_marches_on_two_extents() -> None:
    case = CASES["KC7"]
    found, extents = kc7(case["feed"])
    assert extents == pytest.approx([float(x) for x in case["extents"]], rel=0, abs=FLOW)
    assert temperature(found) == pytest.approx(float(case["temperature_K"]), rel=0, abs=KELVIN)


def test_a44_kc8_has_no_steady_state_and_says_so() -> None:
    found = run(kc8())
    assert not found.result.converged and found.start_source == "initializer"
    assert told(found) == [(UNIT, "exhausted")]
    assert found.certificate.verification_status == "FAILED"
    assert v2_compiled_run.converged_states(found) == {}


def test_a_tank_that_becomes_too_hot_is_told_as_domain() -> None:
    """KC6's rate without its reverse term, fed at 800 K: hotter than the records' 1000 K."""
    case = {**CASES["KC6"], "T_in": 800.0}
    k_ref, e_a, t_ref = case["law"]
    found = run(tank(case, {"r1": rate(k_ref, t_ref, e_a, case["orders"])}))
    assert found.result.outcome == "BOUND_BLOCKED" and told(found) == [(UNIT, "domain")]


def test_a_failed_second_solve_is_the_flowsheets(monkeypatch: Any) -> None:
    """The march of KC6 ends steady; a start away from there fails and is told as `flowsheet`."""
    exact = v2_reactor_start.settled

    def moved(*given: Any) -> Any:
        end = exact(*given)
        assert end.reason == STEADY
        return type(end)(end.extents * 1e-3, STEADY)

    monkeypatch.setattr(v2_reactor_start, "settled", moved)
    found = run(kc6(4.2))
    assert found.result.outcome == "BOUND_BLOCKED" and told(found) == [(UNIT, "flowsheet")]


def test_a_converged_run_has_no_second_start(monkeypatch: Any) -> None:
    """A45: no march, no second composition and so no evaluation more than the first solve's."""

    def never(*_: Any) -> Any:
        raise AssertionError("a second start of a converged run")

    monkeypatch.setattr(v2_reactor_start, "settled", never)
    monkeypatch.setattr(v2_compiled_run.V2Compilation, "again", never)
    assert verified(kc6(0.42)).start_source == "initializer"


# -- the march itself ------------------------------------------------------------------------------


def _line(f: Any, slope: Any) -> Any:
    return lambda xi: (np.array([f(xi[0])]), np.array([[slope(xi[0])]]))


def test_the_march_ends_at_the_first_root() -> None:
    """f = 40 (x - 0.1)(0.5 - x)(x - 0.8) has the stable root 0.1 below the unstable 0.5; from
    beyond 0.5 it ends at 0.8."""

    def f(x: float) -> float:
        return 40.0 * (x - 0.1) * (0.5 - x) * (x - 0.8)

    def slope(x: float) -> float:
        return (f(x + 1e-6) - f(x - 1e-6)) / 2e-6

    for start, root in ((0.0, 0.1), (0.49, 0.1), (0.51, 0.8), (1.0, 0.8)):
        end = settled(_line(f, slope), [start], 1.0)
        assert end.reason == STEADY and end.extents[0] == pytest.approx(root, abs=1e-9)


def test_a_step_is_never_longer_than_half_the_growth_time() -> None:
    """S2 of the review: a tank whose rate, 0.02 at the feed, reaches 750 as it heats itself.
    Without the cap the step outgrows the ignition, is refused and restarted, and the march ends in
    `steps` at 0.077."""

    def f(x: float) -> float:
        heat = math.exp(9.61799636546251 * (x - 1.0) / (0.7 + 0.3 * x))
        held = 2284.200997631059 * math.exp(-5.770797819277506 * (x - 1.0))
        return 20165.615512737604 * heat * (1.0 - x - x**2 / held) - x

    def slope(x: float) -> float:
        h = 1e-7 if x < 0.5 else -1e-7
        return (f(x + h) - f(x)) / h

    def rates(xi: Any) -> tuple[Any, Any]:
        if not 0.0 <= xi[0] <= 1.0:
            raise ExhaustedError("beyond")
        return _line(f, slope)(xi)

    end = settled(rates, [0.0], 2.0)
    assert end.reason == STEADY
    root = float(end.extents[0])
    assert f(root - 1e-6) > 0.0 > f(root + 1e-6)
    assert all(f(x) > 0.0 for x in np.linspace(0.0, root - 1e-6, 2001))


def test_a_line_of_rest_states_is_an_end() -> None:
    """f = (1 - ξ1 - ξ2) (a, b): the march ends on ξ1 + ξ2 = 1, where the slope is singular."""
    for a, b in ((1.0, 1.0), (0.3, 0.7), (1e3, 1e-2)):
        k = np.array([a, b])

        def rates(xi: Any, k: Any = k) -> tuple[Any, Any]:
            return (1.0 - xi.sum()) * k, -np.outer(k, np.ones(2))

        end = settled(rates, [0.0, 0.0], 1.0)
        assert end.reason == STEADY and end.extents.sum() == pytest.approx(1.0, abs=1e-9)
        assert end.extents[0] / end.extents[1] == pytest.approx(a / b, rel=1e-6)


def test_the_ends_of_a_march_without_a_steady_state() -> None:
    def blocked(error: type[Exception]) -> Any:
        def rates(xi: Any) -> Any:
            if xi[0] > 0.7:
                raise error("beyond")
            return np.array([1.0]), np.array([[0.0]])

        return rates

    assert settled(blocked(ExhaustedError), [0.0], 1.0).reason == "exhausted"
    assert settled(blocked(DomainError), [0.0], 1.0).reason == "domain"
    assert settled(blocked(DomainError), [0.9], 1.0).reason == "domain"
    turning = np.array([[0.0, 1.0], [-1.0, 0.0]])
    circle = settled(lambda xi: (turning @ xi, turning), [0.5, 0.0], 1.0)
    assert circle.reason in ("steps", STEADY) and np.isfinite(circle.extents).all()
    nan = settled(_line(lambda x: math.nan, lambda x: 0.0), [0.0], 1.0)
    assert nan.reason == "domain"


# -- tanks in a flowsheet --------------------------------------------------------------------------


def with_a_second_tank(revision: dict[str, Any]) -> dict[str, Any]:
    """`revision` with the tank R2, the same as R, between R and the product."""
    first = next(i for i in revision["instances"] if i["id"] == UNIT)
    revision["instances"].append({**first, "id": "R2"})
    stream = next(c for c in revision["connections"] if c["id"] == "S")
    revision["connections"].append(
        {**stream, "id": "S2", "from": {**stream["from"], "instance": "R2"}}
    )
    stream["to"] = {"instance": "R2", "port": "inlet"}
    q = next(s for s in revision["specifications"] if s["id"] == "q")
    revision["specifications"].append({**q, "id": "q2", "target": {"variable": "R2~Q[duty]"}})
    return revision


def test_two_ignited_tanks_in_series() -> None:
    found = verified(with_a_second_tank(kc6(4.2)))
    first, second = (found.state()[f"{name}~xi[r1]"] for name in (UNIT, "R2"))
    assert first == pytest.approx(float(CASES["KC6"]["extents"][0]), rel=0, abs=FLOW)
    assert 1e-3 < second < 0.1
    assert found.start_source == "initializer_repropagated"


def with_a_recycle(revision: dict[str, Any], part: float, t_recycle: float) -> dict[str, Any]:
    """`revision` with a splitter behind the tank R that returns `part` of its outlet to its inlet;
    the recycle S4 is the tear and starts at `part` of the feed at `t_recycle`."""
    feed = {s["id"].removeprefix("n_1_"): s["value"] for s in revision["specifications"][:4]}
    pressure = next(i for i in revision["instances"] if i["id"] == UNIT)["parameters"]["p_spec"]
    split = {"split_fraction": quantity("dimensionless", "1", part)}
    revision["instances"].append(instance("sp", "std.splitter", "splitter", split))
    stream = next(c for c in revision["connections"] if c["id"] == "S")
    stream["to"] = {"instance": "sp", "port": "inlet"}
    out = {"instance": "sp", "port": "outlet"}
    hint = {f"S4@fluid~n[{c}]": quantity("molar_flow", "mol/s", part * n) for c, n in feed.items()}
    hint |= {"S4~T": quantity("temperature", "K", t_recycle), "S4~P": pressure}
    back = {"instance": UNIT, "port": "inlet"}
    recycle = {**stream, "id": "S4", "from": out, "to": back, "initialization_hint": hint}
    product = {**stream, "id": "S5", "from": out, "to": {"instance": "product", "port": "inlet"}}
    revision["connections"] += [recycle, product]
    return revision


def with_a_preheater(revision: dict[str, Any], t_in: float) -> dict[str, Any]:
    """`revision` with its feed at `t_in` and a heater that brings it to its own temperature."""
    feed = next(i for i in revision["instances"] if i["id"] == "f1")["parameters"]
    target = {"derived": "T", "version": "1.0.0", "stream": "F0"}
    revision["specifications"].append(
        specification("t_heated", target, "temperature", "K", feed["t_spec"]["value"])
    )
    feed["t_spec"] = quantity("temperature", "K", t_in)
    drop = {"pressure_drop": quantity("pressure", "Pa", 0.0)}
    revision["instances"].append(instance("H", "std.heater", "heater", drop))
    stream = next(c for c in revision["connections"] if c["id"] == "F1")
    heated = {**stream, "id": "F0", "from": {"instance": "H", "port": "outlet"}}
    stream["to"] = {"instance": "H", "port": "inlet"}
    revision["connections"].append(heated)
    return revision


def test_an_ignited_tank_with_a_preheated_feed_in_a_recycle() -> None:
    """A part of the outlet returned to a mixed tank changes nothing: the state is KC6's."""
    found = verified(with_a_preheater(with_a_recycle(kc6(4.2), 0.2, 640.0), 500.0))
    extent, case = found.state()[f"{UNIT}~xi[r1]"], CASES["KC6"]
    assert extent == pytest.approx(float(case["extents"][0]), rel=0, abs=FLOW)
    assert temperature(found) == pytest.approx(float(case["temperature_K"]), rel=0, abs=KELVIN)
    assert found.start_source == "initializer_repropagated"


# -- an element of the plug-flow reactor -----------------------------------------------------------


def pf6(elements: int, parts: int = 1, reversible: bool = True) -> dict[str, Any]:
    """PF6, its reaction declared `parts` times with an equal share of the rate."""
    case = CASES["PF6"]
    k_ref, e_a, t_ref = case["law"]
    law = rate(k_ref / parts, t_ref, e_a, case["orders"], reversible)
    laws = {f"r{k}": law for k in range(1, parts + 1)}
    return document(
        "std.pfr", tuple(SHIFT), [(case["feed"], case["T_in"])], case["P"],
        reactions=dict.fromkeys(laws, SHIFT),
        kinetics=power_law(laws, "fugacity"),
        parameters={
            "volume": quantity("volume", "m3", case["V_m3"]),
            "elements": quantity("dimensionless", "1", elements),
            "thermal": "uniform_flux",
        },
    )  # fmt: skip


def test_a46_pf6_ignites_inside_an_element() -> None:
    case = CASES["PF6"]
    found = verified(pf6(case["elements"]))
    assert outlet(found)["CO2"] == pytest.approx(float(case["extent"]), rel=0, abs=FLOW)
    assert temperature(found) == pytest.approx(float(case["temperature_K"]), rel=0, abs=KELVIN)
    assert "rate_beyond_resolution" not in {n.code for n in found.notices}  # A48


def test_a46_control_without_the_element_s_second_start(monkeypatch: Any) -> None:
    monkeypatch.setattr(v2_plug_flow_start._March, "_spent", lambda *_: None)
    unresolved = ("discretisation_unresolved", {"instance": UNIT, "elements": 8})
    assert refusals(pf6(8)) == [unresolved]


def test_two_reactions_that_stop_together_ignite_inside_an_element() -> None:
    """M2 of the review: the far states of an element are a line, where the slope is singular."""
    found = verified(pf6(8, parts=2))
    assert outlet(found)["CO2"] == pytest.approx(float(CASES["PF6"]["extent"]), rel=0, abs=FLOW)


def test_two_irreversible_reactions_of_one_feed_are_refused_as_one_is() -> None:
    unresolved = ("discretisation_unresolved", {"instance": UNIT, "elements": 8})
    for parts in (1, 2):
        assert refusals(pf6(8, parts, reversible=False)) == [unresolved]


def test_a_singular_element_is_no_solution_in_either_march(monkeypatch: Any) -> None:
    """Newton's step in an element does not exist: the start and the verifier say so, typed."""
    singular = np.ones(3), np.zeros((3, 3))
    start = object.__new__(v2_plug_flow_start._March)
    monkeypatch.setattr(v2_plug_flow_start._March, "_residual", lambda *_: singular)
    assert start._newton(0, np.zeros(1), np.zeros(1), [0.0] * 3) is None
    check: Any = object.__new__(plug_flow_check._March)
    check.scale = 1.0
    monkeypatch.setattr(plug_flow_check._March, "_slope", lambda *_: np.zeros((6, 6)))
    monkeypatch.setattr(plug_flow_check._March, "_off", lambda *_: np.ones((3, 2)))
    with pytest.raises(plug_flow_check.MarchError, match="singular"):
        check._newton(np.zeros((3, 2)), np.zeros(1), np.zeros(3), 1.0)
