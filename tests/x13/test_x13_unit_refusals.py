"""The equilibrium reactors against published values and in their refusals, through the v2 route
(X13-spec section 7, A15 and A16). The codes that need a record no committed file has
(`elements_unknown`, `charged_reaction_unsupported`, `condensed_phase_unsupported`) are held at
the binding (`test_x13_reactor_point.py`), whose answer the route passes on unchanged."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pytest
from flash_support import provider
from unit_support import SHIFT, UNIT, document, failing, outlet, refusals, run
from x13_support import RECORDS, REFERENCE

from openflowsheet.phase import reactive
from openflowsheet.reaction import ReactionEquilibriumNotConvergedError, standard_potentials

GIBBS, EQUILIBRIUM = "std.gibbs_reactor", "std.equilibrium_reactor"
SHIFT_SET = ("CO", "H2O", "CO2", "H2")
SHIFT_FEED = [({"CO": 1.0, "H2O": 3.0}, 700.0)]
LOOP = ("N2", "H2", "NH3")
LOOP_FEED = [({"N2": 1.0, "H2": 3.0}, 700.0)]
AMMONIA = {"N2": -1, "H2": -3, "NH3": 2}
ATM = 101325.0
REACTIONS = {
    "water_gas_shift": SHIFT,
    "methane_reforming": {"CH4": -1, "H2O": -1, "CO": 1, "H2": 3},
    "ammonia": AMMONIA,
}


# -- A15 -------------------------------------------------------------------------------------------


@pytest.mark.parametrize("name", sorted(REACTIONS))
def test_equilibrium_constants_against_janaf(name: str) -> None:
    """log10 K of the tool's method and records within 0.03 of NIST-JANAF, 600 to 1000 K."""
    nu = REACTIONS[name]
    h, s = ([float(RECORDS[c][k]) for c in nu] for k in ("formation_ig_h", "formation_ig_s"))
    face = provider(tuple(nu)).face
    for temperature, row in REFERENCE["published"]["log10_K"][name].items():
        g = standard_potentials(face, float(temperature), h, s)
        found = -float(np.dot(list(nu.values()), g)) / math.log(10.0)
        assert found == pytest.approx(float(row["registered"]), rel=0, abs=1e-6)
        assert abs(found - float(row["janaf"])) <= 0.03


@pytest.mark.parametrize("state", sorted(REFERENCE["published"]["haber_percent_nh3"]))
def test_ammonia_against_haber(state: str) -> None:
    """% NH3 from 1 N2 : 3 H2: 5 % of Haber's value to 100 atm, 10 % at 200 atm."""
    row = REFERENCE["published"]["haber_percent_nh3"][state]
    temperature, atmospheres = (float(part.split()[0]) for part in state.split(","))
    feed = [({"N2": 1.0, "H2": 3.0}, temperature)]
    found = run(document(GIBBS, LOOP, feed, atmospheres * ATM, temperature=temperature))
    assert failing(found) == [] and found.certificate.verification_status == "VERIFIED"
    amounts = outlet(found)
    percent = 100.0 * amounts["NH3"] / math.fsum(amounts.values())
    assert percent == pytest.approx(float(row["registered"]), rel=1e-7, abs=0)
    limit = 0.10 if atmospheres > 100.0 else 0.05
    assert percent == pytest.approx(float(row["haber_1914"]), rel=limit, abs=0)


# -- A16 -------------------------------------------------------------------------------------------


def _twice(nu: dict[str, int]) -> dict[str, int]:
    return {c: 2 * a for c, a in nu.items()}


def _capability(unit: str) -> list[tuple[str, dict[str, Any]]]:
    named = {"unit": unit, "method": "composed.pr-c1-v1", "capability": "vocab:s_ig:1"}
    return [("capability_missing", named)]


M01 = {"method": "composed.pr-c1-v1", "records": "benchmarks/m01/components.yaml"}
L01 = {"records": "benchmarks/l01/components.yaml"}
#: No positive weights conserve both: CO weighs as CO2, and CO2 as two CO.
GROWING = {"a": {"CO": -1, "CO2": 1}, "b": {"CO2": -1, "CO": 2}}
REFUSED: dict[str, tuple[dict[str, Any], list[tuple[str, dict[str, Any]]]]] = {
    "gibbs on a method without entropy": (
        document(GIBBS, LOOP, LOOP_FEED, 1e5, **M01), _capability(GIBBS),
    ),
    "equilibrium on a method without entropy": (
        document(EQUILIBRIUM, LOOP, LOOP_FEED, 1e5, reactions={"r": AMMONIA}, **M01),
        _capability(EQUILIBRIUM),
    ),
    "records without a standard entropy": (
        document(GIBBS, ("H2", "H2O", "O2"), [({"H2": 1.0, "O2": 0.2}, 700.0)], 1e5, **L01),
        [("component_not_reaction_consistent", {"component": c}) for c in ("H2", "H2O", "O2")],
    ),
    "dependent reactions": (
        document(EQUILIBRIUM, SHIFT_SET, SHIFT_FEED, 1e5,
                 reactions={"a": SHIFT, "b": _twice(SHIFT)}),
        [("reactions_dependent", {"instance": UNIT})],
    ),
    "reactions that conserve no amount": (
        document(EQUILIBRIUM, SHIFT_SET, SHIFT_FEED, 1e5, reactions=GROWING),
        [("reactions_not_conservative", {"instance": UNIT})],
    ),
    # nu = (1, 1, 1) of A16 does not reach the binding: ADR 0065's rule on every reaction is first
    "a reaction with products only": (
        document(EQUILIBRIUM, SHIFT_SET, SHIFT_FEED, 1e5,
                 reactions={"a": {"CO": 1, "H2O": 1, "CO2": 1}}),
        [("references_invalid", {"instance": UNIT, "reason": "one_sided"})],
    ),
    "no reaction": (
        document(EQUILIBRIUM, SHIFT_SET, SHIFT_FEED, 1e5),
        [("references_invalid", {"instance": UNIT, "reason": "count"})],
    ),
}  # fmt: skip


@pytest.mark.parametrize("name", sorted(REFUSED))
def test_the_route_refuses(name: str) -> None:
    revision, expected = REFUSED[name]
    assert refusals(revision) == expected


def test_no_convergence_is_the_runs_typed_refusal(monkeypatch: pytest.MonkeyPatch) -> None:
    def ends(*_: Any, **__: Any) -> None:
        raise ReactionEquilibriumNotConvergedError("newton")

    monkeypatch.setattr(reactive, "solved", ends)
    assert refusals(document(GIBBS, SHIFT_SET, SHIFT_FEED, 1e5, temperature=700.0)) == [
        ("reaction_equilibrium_not_converged", {"instance": UNIT, "stage": "newton"})
    ]
