"""`std.gibbs_reactor` and `std.equilibrium_reactor` through the v2 route: X13-spec section 7,
A7, A12, A13, A14 and A24, with the evidence of ADR 0082 and the notice `trace_underflow`."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import pytest
from unit_support import SHIFT, UNIT, document, failing, outlet, quantity, run
from x13_support import REFERENCE

GIBBS, EQUILIBRIUM = "std.gibbs_reactor", "std.equilibrium_reactor"
FLOW = 3.1e-8
CMP_R12 = Path(__file__).resolve().parents[2] / "benchmarks" / "cmp" / "r12_registration.json"


def _feed(case: dict[str, Any]) -> dict[str, float]:
    return dict(zip(case["species"], case["feed"], strict=True))


def _verified(revision: dict[str, Any]) -> Any:
    found = run(revision)
    assert (found.result.outcome, failing(found)) == ("CONVERGED", [])
    assert found.certificate.verification_status == "VERIFIED"
    return found


def _amounts_within(found: Any, case: dict[str, Any], tolerance: float) -> None:
    expected = dict(zip(case["species"], map(float, case["n"]), strict=True))
    assert outlet(found) == pytest.approx(expected, rel=0, abs=tolerance)


def _outlet_temperature(found: Any) -> float:
    return next(p.temperature for p in found.certified.stream_points if p.connection == "S")


def test_declared_reaction_keeps_its_spectator() -> None:
    """X13.A7 through the service: EQ8's extent within 1e-9 relative; CH4 bitwise 0.5."""
    case = REFERENCE["equilibrium"]["EQ8"]
    found = _verified(
        document(
            EQUILIBRIUM, case["species"], [(_feed(case), case["T"])], case["P"],
            temperature=case["T"], reactions={"shift": SHIFT},
        )
    )  # fmt: skip
    extent = float(case["extent"])
    assert found.state()[f"{UNIT}~xi[shift]"] == pytest.approx(extent, rel=1e-9, abs=0)
    assert outlet(found)["CH4"] == 0.5


def test_duty_at_a_given_temperature() -> None:
    """X13.A12: EQ3 from 1000 K: Q = 102424.022345101 W within 1e-2 W."""
    case = REFERENCE["equilibrium"]["EQ3"]
    found = _verified(
        document(GIBBS, case["species"], [(_feed(case), 1000.0)], case["P"], temperature=case["T"])
    )
    _amounts_within(found, case, FLOW)
    expected = float(case["duty_W_from_the_feed_at_the_same_T_and_P"])
    assert found.state()[f"{UNIT}~Q[duty]"] == pytest.approx(expected, rel=0, abs=1e-2)


def test_eq4_ammonia_with_an_inert() -> None:
    """CMP.A12: EQ4 from 600 K: Q = -33272.504624 W within 4e-3 W, a tenth of the registered
    tolerance; the amounts within X13.A12's bound. ln phi dropped errs by 2975 W."""
    case = REFERENCE["equilibrium"]["EQ4"]
    found = _verified(
        document(GIBBS, case["species"], [(_feed(case), 600.0)], case["P"], temperature=case["T"])
    )
    _amounts_within(found, case, FLOW)
    registered = json.loads(CMP_R12.read_text(encoding="utf-8"))["cases"]["EQ4"]
    assert (float(registered["P"]), float(registered["T_out"])) == (case["P"], case["T"])
    expected = float(registered["expected"]["Q"])
    assert found.state()[f"{UNIT}~Q[duty]"] == pytest.approx(expected, rel=0, abs=4e-3)


@pytest.mark.parametrize("name", ["AD1", "AD2"])
def test_adiabatic(name: str) -> None:
    """X13.A13: T within 1e-4 K, amounts within 1e-7 mol/s."""
    case = REFERENCE["adiabatic"][name]
    found = _verified(document(GIBBS, case["species"], [(_feed(case), case["T_in"])], case["P"]))
    _amounts_within(found, case, 1e-7)
    assert _outlet_temperature(found) == pytest.approx(float(case["T"]), rel=0, abs=1e-4)


def test_two_phase_outlet() -> None:
    """X13.A14: VL1; the outlet has the phase set and the vapour amount of `rx`."""
    case = REFERENCE["two_phase"]["VL1"]
    found = _verified(
        document(
            GIBBS, case["species"], [(_feed(case), case["T"])], case["P"], temperature=case["T"]
        )
    )
    _amounts_within(found, case, FLOW)
    state = found.artifacts["solution-state.json"]
    (signature,) = [p["signature"] for p in state["state_points"] if p["point"] == f"{UNIT}#rx"]
    stream = next(p for p in found.certified.stream_points if p.connection == "S")
    assert len(stream.signature) == 2 and "+".join(stream.signature) == signature
    expected = sorted(math.fsum(map(float, case[k])) for k in ("vapour_like", "liquid_like"))
    point = found.problem.point_inputs(f"{UNIT}#rx", found.result.x)
    slots = found.problem.model.evaluate(f"{UNIT}#rx", point).phase_amounts
    amounts = sorted(math.fsum(n) for n in slots)
    assert amounts == pytest.approx(expected, rel=0, abs=FLOW)


@pytest.mark.parametrize("model", [GIBBS, EQUILIBRIUM])
def test_zero_flow(model: str) -> None:
    """X13.A24: every outlet amount and extent +0.0, the outlet's enthalpy the first inlet's."""
    reactions = {"shift": SHIFT} if model == EQUILIBRIUM else None
    found = _verified(
        document(model, ["CO", "H2O", "CO2", "H2"], [({}, 600.0)], 1e5, reactions=reactions)
    )
    state = found.state()
    moving = [a for v, a in state.items() if v.startswith(("S@", f"{UNIT}~xi"))]
    assert len(moving) == 4 + (model == EQUILIBRIUM)
    assert all(a == 0.0 and math.copysign(1.0, a) == 1.0 for a in moving)
    assert state["S~h"] == state["F1~h"]


def test_two_inlets_are_one_feed() -> None:
    """AD1 with its feed over two inlets at one temperature: the same state."""
    case = REFERENCE["adiabatic"]["AD1"]
    parts = [({"CO": 1.0, "H2O": 1.0}, 600.0), ({"H2O": 2.0}, 600.0)]
    found = _verified(document(GIBBS, case["species"], parts, case["P"]))
    # PR's heat of mixing at 1 bar moves T by a few mK: the split feed is mixed at the feeds' ĥ
    assert _outlet_temperature(found) == pytest.approx(float(case["T"]), rel=0, abs=0.1)


def test_evidence_of_the_reacting_point_only() -> None:
    """ADR 0082: `reaction_equilibrium` on the points with a `basis` and on no other."""
    case = REFERENCE["adiabatic"]["AD1"]
    found = _verified(document(GIBBS, case["species"], [(_feed(case), case["T_in"])], case["P"]))
    points = {p["point_id"]: p for p in _points(found.artifacts["solution-certificate.json"])}
    assert {k for k, p in points.items() if "reaction_equilibrium" in p} == {f"{UNIT}#rx"}
    entry = points[f"{UNIT}#rx"]["reaction_equilibrium"]
    assert set(entry) == {"basis_species", "accuracy", "near_threshold"}
    assert len(entry["basis_species"]) == 3 and entry["accuracy"] < 1e-8
    assert found.notices == ()


def _points(document: Any) -> list[dict[str, Any]]:
    if isinstance(document, dict):
        report = document.get("phase_report")
        if isinstance(report, dict):
            return list(report["points"])
        return next((p for v in document.values() if (p := _points(v))), [])
    return []


def test_underflow_is_told() -> None:
    """CH4 from 1e-250 mol/s of carbon in an excess of O2 is below the least normal double:
    +0.0, `trace_underflow`, and the certificate still passes."""
    species = ["CH4", "H2O", "CO2", "O2"]
    feed = {"H2O": 1.0, "CO2": 1e-250, "O2": 1.0}
    found = _verified(document(GIBBS, species, [(feed, 600.0)], 1e5, temperature=600.0))
    assert outlet(found)["CH4"] == 0.0
    assert [(n.code, dict(n.params)) for n in found.notices] == [
        ("trace_underflow", {"instance": UNIT, "component": "CH4"})
    ]


@pytest.mark.parametrize("model", ["std.heater", GIBBS])
def test_a_flowing_hint_on_a_dormant_outlet_leaves_the_point_out_of_the_report(model: str) -> None:
    """X13-rulings 8b: a point opened flowing that closes dormant has no entry; T is specified."""
    revision = document(model, ["CO", "H2O", "CO2", "H2"], [({}, 600.0)], 1e5, temperature=700.0)
    if model == "std.heater":
        unit = next(i for i in revision["instances"] if i["id"] == UNIT)
        unit["semantic_role"] = "heater"
        unit["parameters"] = {"pressure_drop": quantity("pressure", "Pa", 0.0)}
    stream = next(c for c in revision["connections"] if c["id"] == "S")
    flowing = {"CO": 1.0, "H2O": 1.0, "CO2": 0.0, "H2": 0.0}
    stream["initialization_hint"] = {
        **{f"S@fluid~n[{c}]": quantity("molar_flow", "mol/s", n) for c, n in flowing.items()},
        "S~T": quantity("temperature", "K", 700.0),
        "S~P": quantity("pressure", "Pa", 1e5),
    }
    found = _verified(revision)
    resting = {p for p, report in found.result.closure if report.reason == "zero_flow"}
    assert resting
    entries = {p["point_id"] for p in _points(found.artifacts["solution-certificate.json"])}
    assert not entries & resting
