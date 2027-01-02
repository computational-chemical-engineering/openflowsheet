"""CMP-R12, part D: this project's values for the six registered cases.

Authority: `docs/derivations/CMP-R12-registration.md`, sections 2 and 7 (rule 3). Each case is
solved by the route that its tests use, from a revision, and carries the outcome of the solve and
the status of its certificate:

* TH-C1: `benchmarks/s11/thermal/TH-C1.json`, as `tests/test_s11_thermal_solve.py`;
* FB-04: `benchmarks/f5/fb04/revision.json`, as `tests/f6/test_fb04_verified.py`. The route of
  `tests/f6/test_std_turbine.py` has no certificate, which rule 3 asks for;
* EQ3, AD2, AD1, EQ4: `std.gibbs_reactor`, as `tests/x13/test_x13_units.py`.

It reads no tool record and no expectation. `scripts/cmp_r12_comparison.py --ours` writes the
result; the revisions of the reactors are built by the tests' own support modules.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for folder in ("tests", "tests/x13"):
    sys.path.insert(0, str(ROOT / folder))

import unit_support  # type: ignore[import-not-found]  # noqa: E402
from s11_thermal_support import (  # type: ignore[import-not-found]  # noqa: E402
    committed_case,
    solve,
)

from openflowsheet.orchestrator.policies import T06_REVISION_V2  # noqa: E402
from openflowsheet.orchestrator.revision import plan_revision  # noqa: E402
from openflowsheet.verify.certificate import verify_revision  # noqa: E402

INPUTS = ROOT / "benchmarks" / "cmp" / "r12_inputs.json"
TURBINE = ROOT / "benchmarks" / "f5" / "fb04" / "revision.json"


def cycle() -> dict[str, Any]:
    """TH-C1: pump P, boiler B, turbine T, condenser C; streams S1 to S5 along the flow."""
    document = committed_case("TH-C1")
    binding, run = solve(document)
    plan, _ = plan_revision(binding, T06_REVISION_V2)
    certificate = verify_revision(binding, document, run, solve_plan=plan.steps[-1].solve_plan)
    x = dict(run.state)
    return {
        "route": "benchmarks/s11/thermal/TH-C1.json, policy T06_REVISION_V2",
        "outcome": run.outcome,
        "verification": certificate.verification_status,
        "quantities": {
            "W_pump": x["P.W"],
            "Q_boiler": x["B.Q"],
            "W_turbine": x["T.W"],
            "Q_condenser": x["C.Q"],
            "efficiency": (-x["T.W"] - x["P.W"]) / x["B.Q"],
            "T_pump_outlet": x["S2.T"],
            "T_turbine_outlet": x["S4.T"],
            "beta_turbine_outlet": x["S4.sat.V"] / x["S4.n.H2O"],
            "T_condenser_outlet": x["S5.T"],
        },
    }


def _verified(found: Any, route: str, quantities: dict[str, float]) -> dict[str, Any]:
    return {
        "route": route,
        "outcome": found.result.outcome,
        "verification": found.certificate.verification_status,
        "quantities": quantities,
    }


def turbine() -> dict[str, Any]:
    """FB-04: the outlet is stream S2."""
    found = unit_support.run(json.loads(TURBINE.read_text(encoding="utf-8")))
    state = found.state()
    (outlet,) = [s for s in found.certified.stream_points if s.connection == "S2"]
    return _verified(
        found,
        "benchmarks/f5/fb04/revision.json, v2 route, policy F6_COMPILED_V1",
        {
            "W_turbine": state["turbine~W[work]"],
            "T_turbine_outlet": outlet.temperature,
            "beta_turbine_outlet": dict(outlet.amounts)["VAPOR"] / state["S2@mixed~n[H2O]"],
        },
    )


def reactor(case: dict[str, Any]) -> dict[str, Any]:
    """A row 2 case: its duty at a given outlet temperature, or its temperature at Q = 0."""
    feed = dict(zip(case["species"], map(float, case["feed"]), strict=True))
    given = None if case["T_out"] is None else float(case["T_out"])
    revision = unit_support.document(
        "std.gibbs_reactor",
        case["species"],
        [(feed, float(case["T_in"]))],
        float(case["P"]),
        temperature=given,
    )
    found = unit_support.run(revision)
    amounts = {f"n_{c}": n for c, n in unit_support.outlet(found).items()}
    if given is None:
        (outlet,) = [s for s in found.certified.stream_points if s.connection == "S"]
        last = {"T_outlet": outlet.temperature}
    else:
        last = {"Q": found.state()[f"{unit_support.UNIT}~Q[duty]"]}
    route = "std.gibbs_reactor from a revision, v2 route, policy F6_COMPILED_V1"
    return _verified(found, route, {**amounts, **last})


def values() -> dict[str, Any]:
    """Every registered case, solved now."""
    cases = json.loads(INPUTS.read_text(encoding="utf-8"))["cases"]
    solved = {"TH-C1": cycle, "FB-04": turbine}
    return {name: solved[name]() if name in solved else reactor(c) for name, c in cases.items()}
