"""How V2, V6 and V7 read ln φ and v at the claim (`verify/claimed_phase.py`): X13.A47, and a root
or a property that cannot be read is no pass (D08-X13-R5, rulings 3 and 8a)."""

from __future__ import annotations

import dataclasses
from typing import Any

import pytest
from flash_support import provider as method
from unit_support import UNIT, document, failing, power_law, quantity, rate, run
from x13_support import REFERENCE

from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.model import ClaimedSlot, ClaimedState
from openflowsheet.verify.claimed_phase import LN_PHI, VOLUME, read_claim
from openflowsheet.verify.rate_check import KineticUnit, RateTerms, rate_checks
from openflowsheet.verify.reaction_check import (
    claimed_mixture,
    conserved_law,
    equilibrium_checks,
)
from openflowsheet.verify.v2_certificate import certify

SPECIES = ("CO", "H2O", "CO2", "H2")
SHIFT = {"CO": -1, "H2O": -1, "CO2": 1, "H2": 1}
LOOP = ("H2", "N2", "NH3", "Ar", "CH4")
M01 = {"method": "composed.pr-c1-v1", "records": "benchmarks/m01/components.yaml"}
ROW = f"rate.{UNIT}.r1"


def shift(inlet: float) -> dict[str, Any]:
    """A47's tank: the claim holds root 2, and near saturation the fresh face has root 0 alone."""
    law = rate(1.0, 640.0, 70e3, {"CO": 1, "H2O": 1}, True)
    return document(
        "std.cstr", SPECIES, [({"CO": 1.0, "H2O": 3.0}, inlet)], 1e5, reactions={"r1": SHIFT},
        kinetics=power_law({"r1": law}, "fugacity"),
        parameters={"volume": quantity("volume", "m3", 1.0)},
    )  # fmt: skip


def ammonia(model: str, driving: str, **given: Any) -> dict[str, Any]:
    """KC4 on the PR-C1 method, which has no phase face."""
    case = REFERENCE["stirred_tank"]["KC4"]
    law = rate(2.0 if driving == "fugacity" else 0.1, 700.0, 80e3, {"N2": 1})
    feed = dict(zip(case["species"], case["feed"], strict=True))
    volume = {"volume": quantity("volume", "m3", case["V_m3"])}
    return document(
        model, LOOP, [(feed, case["T"])], case["P"], temperature=case["T"],
        reactions={"r1": {"N2": -1, "H2": -3, "NH3": 2}},
        kinetics=power_law({"r1": law}, driving), parameters={**volume, **given}, **M01,
    )  # fmt: skip


def rows(found: Any, change: float = 0.0) -> dict[str, Any]:
    """The certificate's checks by id where the claimed extent is `change` larger."""
    at = found.evidence.variable_ids.index(f"{UNIT}~xi[r1]")
    x = tuple(v + change * (i == at) for i, v in enumerate(found.evidence.x))
    checks = certify(dataclasses.replace(found.evidence, x=x)).certificate.checks
    return {c.id: c for c in checks}


@pytest.mark.parametrize("inlet", [489.6, 495.0])
def test_a47_v6_reads_the_claimed_root_on_its_branch(inlet: float) -> None:
    found = run(shift(inlet))
    assert (found.certificate.verification_status, failing(found)) == ("VERIFIED", [])
    (slot,) = found.evidence.solver_model.evaluate(
        f"{UNIT}#rx", found.problem.point_inputs(f"{UNIT}#rx", found.result.x)
    ).roots
    assert slot == 2  # as claimed; the face at the claim's T and P has index 0 alone
    assert rows(found, 1e-6)[ROW].result == "fail"


@pytest.mark.parametrize("driving", ["fugacity", "concentration"])
def test_a47_v6_on_a_method_without_a_face(driving: str) -> None:
    found = run(ammonia("std.cstr", driving))
    assert found.result.outcome == "CONVERGED"
    assert rows(found)[ROW].result == "pass"
    assert rows(found, 1e-6)[ROW].result == "fail"


def test_v7_on_a_method_without_a_face() -> None:
    given = {"elements": quantity("dimensionless", "1", 4), "thermal": "isothermal"}
    found = run(ammonia("std.pfr", "fugacity", **given))
    row = next(c for c in found.certificate.checks if c.id == f"discretisation.{UNIT}")
    assert row.result == "pass" and row.value > 0.0


# -- what cannot be read ---------------------------------------------------------------------------


def vapour(root: int) -> tuple[Any, EvaluationContext, ClaimedState]:
    provider = method(SPECIES, ideal=False)
    slot = ClaimedSlot("FLUID", root, (0.5, 2.5, 0.5, 0.5))
    state = ClaimedState(("FLUID",), 700.0, 1e5, (slot,))
    return provider, EvaluationContext("m", provider.describe().data_sha256), state


def test_the_root_of_a_lone_vapour_is_read_on_its_branch() -> None:
    lone, held = (read_claim(*vapour(root), {LN_PHI, VOLUME}) for root in (0, 2))
    assert lone == held and lone[0].refused == ""
    (absent,) = read_claim(*vapour(1), {LN_PHI, VOLUME})
    assert (absent.ln_phi, absent.volume) == (None, None) and absent.refused


def test_an_unread_phase_is_unsupported_and_no_pass() -> None:
    provider, context, state = vapour(1)
    records = [
        (c, {"elements": e, "formation": [{"phase": "ig", "h": {"value": 0}, "s": {"value": 0}}]})
        for c, e in zip(
            SPECIES, ({"C": 1, "O": 1}, {"H": 2, "O": 1}, {"C": 1, "O": 2}, {"H": 2}), strict=True
        )
    ]
    reads = read_claim(provider, context, state, {LN_PHI})
    mixture = claimed_mixture(provider.face, records, state, reads)
    law = RateTerms("r1", "xi", SHIFT, "fugacity", 1.0, 700.0, 0.0, {"CO": 1}, False)
    (rated,) = rate_checks(KineticUnit(UNIT, 1.0, (law,), {"xi": 0.5}, 1e-9), mixture)
    assert (rated.id, rated.result, rated.reason) == (
        f"rate.{UNIT}",
        "unsupported",
        reads[0].refused,
    )
    feeds = [(1.0, 3.0, 0.0, 0.0)]
    found = equilibrium_checks(UNIT, conserved_law("elements", records, ()), feeds, mixture)
    assert [(c.id, c.result) for c in found[-1:]] == [
        (f"reaction_equilibrium.{UNIT}", "unsupported")
    ]
