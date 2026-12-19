"""W3-WO2c (ADR 0065 Amendment 9-5, row 2 (1) to (3)): reacting units in the v2 certificate.

Check (3), `material_balance.<unit>.<c>`, is `math.fsum` of Σ_out n_c, −Σ_in n_c and −ν_c,r ξ_r,
ν read from the revision's reaction sets (`v2_instances.reaction_terms`, the `UnitTerms`
builder's), ξ_r = x[`<U>~xi[<r>]`]; check (7), `bounds_and_domain.<unit>.outlet_amounts`, is
max(0, −min) over the unit's outlet carried amounts. Both are judged at W3.1a's registered doubles
(`benchmarks/w3/reference.json`): R-100 (streams 1, 2 in, 3 out; C2H4 + Cl2 -> EDC) and F-100
(stream 6 in, 7 out; EDC -> VC + HCl), ξ = 201.59660888888889 mol/s, on the verifier's own
`material_checks` and `outlet_checks` (`std.conversion_reactor` is W3-WO2b's; the stream slots
and the state are built here). The route's builder and a run go through the test-only
`x.probe_reactor` (`probe_reactor.py`) at F-100's feed with X = 0.6.

A unit without reactions keeps its terms, their order and its value (the surface suites and F0
hold the rest of acceptance (2)).

W3-RV2 M1 (DECISION LINE07-W3-RV2-M1, the erratum to 9-5 on the W3 card): a check (7) miss is a
`fail` in `bounds_and_domain` and grades the run FAILED, `false_success_detected` on a CONVERGED
one; the run is `std.conversion_reactor`'s R-100 (`test_conversion_reactor.reactor_revision`).
"""

from __future__ import annotations

import math
import sys
from collections.abc import Mapping, Sequence
from dataclasses import fields, replace
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "f4"))
sys.path.insert(0, str(ROOT / "tests"))

from compose_support import stack  # type: ignore[import-not-found]  # noqa: E402
from test_conversion_reactor import reactor_revision  # noqa: E402
from test_w3_pr_states import STREAMS  # noqa: E402
from test_w3s1_grammar import (  # noqa: E402
    COMPONENTS,
    PYROLYSIS,
    _document,
    _fraction,
    _registry,
)

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.application.v2_instances import reaction_terms  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.registry import Registry  # noqa: E402
from openflowsheet.revision_v2 import parse  # noqa: E402
from openflowsheet.units_v2 import binding as unit_binding  # noqa: E402
from openflowsheet.verify import FAILING_CATEGORIES  # noqa: E402
from openflowsheet.verify.kind_tolerance import KIND_TOLERANCE  # noqa: E402
from openflowsheet.verify.v2_certificate import (  # noqa: E402
    StreamSlots,
    UnitTerms,
    V2Evidence,
    _Verifier,
    certify,
)
from openflowsheet.verify.verdict import CheckPolicy, grade  # noqa: E402

#: ξ at R-100 and F-100 (W3.1a: 1600 lbmol/h; streams 3 and 7's EDC formed, VC and HCl).
XI: Final = 201.59660888888889
#: W3.1a's chlorination C2H4 + Cl2 -> EDC (R-100) and pyrolysis (F-100), ADR 0062 D11's [p, q].
CHLORINATION: Final = {"C2H4": [-1, 1], "Cl2": [-1, 1], "EDC": [1, 1]}
FLOW: Final = KIND_TOLERANCE["molar_flow"]
pytestmark = pytest.mark.usefixtures("served")


@pytest.fixture(scope="module")
def registry() -> Registry:
    return _registry()


@pytest.fixture
def served(registry: Registry, monkeypatch: pytest.MonkeyPatch) -> None:
    """The probe's registry, served to the route and to admission (`test_w3s1_grammar`)."""
    monkeypatch.setattr(route, "default_registry", lambda: registry)
    monkeypatch.setattr(unit_binding, "_registry", lambda _=None: registry)


def _slots(connection: str) -> StreamSlots:
    return StreamSlots(
        connection,
        COMPONENTS,
        tuple(f"{connection}@mixed~n[{c}]" for c in COMPONENTS),
        f"{connection}~h",
        f"{connection}~P",
        (1.0,) * len(COMPONENTS),
        "mixed",
    )


def _registered(stream: int) -> dict[str, float]:
    return {c: float(STREAMS[stream]["n_mol_s"][c]) for c in COMPONENTS}


def _verifier(
    unit: UnitTerms, amounts: Mapping[str, Mapping[str, float]], xi: float = XI
) -> _Verifier:
    """The verifier over `unit` alone at the stream `amounts` (connection -> component -> mol/s)
    and ξ; the fields checks (3) and (7) do not read are left out."""
    state = {f"{s}@mixed~n[{c}]": v for s, found in amounts.items() for c, v in found.items()}
    for xi_id, _ in unit.reactions:
        state[xi_id] = xi
    given = {
        "variable_ids": tuple(state),
        "x": tuple(state.values()),
        "units": (unit,),
        "streams": tuple(_slots(s) for s in amounts),
    }
    unread: dict[str, Any] = {f.name: None for f in fields(V2Evidence) if f.name not in given}
    return _Verifier(V2Evidence(**given, **unread))


def _unit(
    instance: str,
    inlets: Sequence[str],
    outlets: Sequence[str],
    stoichiometry: Mapping[str, list[int]] | None,
) -> UnitTerms:
    reactions = [] if stoichiometry is None else [{"id": "r", "stoichiometry": stoichiometry}]
    return UnitTerms(
        instance,
        "std.conversion_reactor",
        tuple(inlets),
        tuple(outlets),
        reactions=reaction_terms(instance, reactions),
    )


def _values(checks: Sequence[Any], prefix: str) -> dict[str, float]:
    return {c.id.removeprefix(prefix): c.value for c in checks if c.id.startswith(prefix)}


R100: Final = {"S1": _registered(1), "S2": _registered(2), "S3": _registered(3)}
F100: Final = {"S6": _registered(6), "S7": _registered(7)}


# -- (1) check (3) at the registered doubles ---------------------------------------------------


def test_the_builder_reads_nu_from_the_revision() -> None:
    """The route's `UnitTerms` carry the extent's id and ν from the revision's reaction set: a
    coefficient [-2, 1] there is -2.0 here."""
    base = route._topology(parse(_document()), _material(_document()))
    (reactor,) = (t for t in base.terms if t.instance == "R")
    assert reactor.reactions == (("R~xi[r]", {"EDC": -1.0, "VC": 1.0, "HCl": 1.0}),)
    doubled = _document(
        reaction_sets=[{"id": "rs", "reactions": [_reaction({**PYROLYSIS, "EDC": [-2, 1]})]}]
    )
    moved = route._topology(parse(doubled), _material(doubled))
    (reactor,) = (t for t in moved.terms if t.instance == "R")
    assert reactor.reactions[0][1]["EDC"] == -2.0
    assert all(t.reactions == () for t in base.terms if t.instance != "R")
    # ν is the double nearest p / q
    assert reaction_terms("U", [_reaction({"A": [-1, 3], "B": [1, 3]})]) == (
        ("U~xi[r]", {"A": -1 / 3, "B": 1 / 3}),
    )


def test_check_3_at_r100_is_exactly_zero() -> None:
    unit = _unit("R-100", ("S1", "S2"), ("S3",), CHLORINATION)
    found = _verifier(unit, R100).material_checks()
    values = _values(found, "material_balance.R-100.")
    assert values == dict.fromkeys(COMPONENTS, 0.0)
    assert all(c.result == "pass" and c.tolerance == FLOW for c in found)


def test_check_3_at_f100_within_1e_12() -> None:
    unit = _unit("F-100", ("S6",), ("S7",), PYROLYSIS)
    found = _verifier(unit, F100).material_checks()
    values = _values(found, "material_balance.F-100.")
    assert set(values) == set(COMPONENTS)
    assert max(abs(v) for v in values.values()) <= 1e-12, values
    assert all(c.result == "pass" for c in found)


def test_check_3_without_the_reaction_term_misses_by_xi() -> None:
    """The mutation: ν ξ dropped (Σ_out − Σ_in, today's form) misses by ξ on C2H4, Cl2, EDC."""
    unit = _unit("R-100", ("S1", "S2"), ("S3",), None)
    found = _verifier(unit, R100).material_checks()
    values = _values(found, "material_balance.R-100.")
    assert {c: abs(v) for c, v in values.items()} == {
        "C2H4": XI,
        "Cl2": XI,
        "EDC": XI,
        "VC": 0.0,
        "HCl": 0.0,
    }
    failed = {c.id.rsplit(".", 1)[1] for c in found if c.result == "fail"}
    assert failed == {"C2H4", "Cl2", "EDC"}


def test_check_3_without_reactions_keeps_its_terms() -> None:
    """(2) A unit without reactions: the value is `math.fsum(outlets + −inlets)` bitwise, and no
    check (7) row is written."""
    amounts = {"S6": _registered(6), "S7": _registered(7)}
    unit = _unit("V", ("S6",), ("S7",), None)
    verifier = _verifier(unit, amounts)
    found = verifier.material_checks()
    for check, c in zip(found, COMPONENTS, strict=True):
        expected = math.fsum([amounts["S7"][c], -amounts["S6"][c]])
        assert math.copysign(1.0, check.value) == math.copysign(1.0, expected)
        assert check.value == expected
    assert verifier.outlet_checks() == []


def test_check_3_is_unsupported_without_the_extent() -> None:
    unit = _unit("R-100", ("S1", "S2"), ("S3",), CHLORINATION)
    verifier = _verifier(unit, R100)
    del verifier.at["R-100~xi[r]"]
    found = verifier.material_checks()
    assert {(c.result, c.reason) for c in found} == {("unsupported", "no extent R-100~xi[r]")}


# -- (3) check (7) -----------------------------------------------------------------------------


def test_check_7_at_r100_outlet_is_zero() -> None:
    unit = _unit("R-100", ("S1", "S2"), ("S3",), CHLORINATION)
    (check,) = _verifier(unit, R100).outlet_checks()
    assert (check.id, check.category, check.value, check.tolerance, check.result) == (
        "bounds_and_domain.R-100.outlet_amounts",
        "bounds_and_domain",
        0.0,
        FLOW,
        "pass",
    )


def test_check_7_fails_on_half_the_chlorine() -> None:
    """Cl2 fed at 100.798304444444445 mol/s, key C2H4, X = 1: ξ = n_in[C2H4], the outlet's Cl2
    n_in + ν ξ < 0 (§2.1's rows), the value its magnitude; check (3) still holds."""
    fed = {**_registered(2), "Cl2": float("100.798304444444445")}
    inlets = {"S1": _registered(1), "S2": fed}
    xi = 1.0 * inlets["S1"]["C2H4"] / 1.0
    nu = {c: p / q for c, (p, q) in CHLORINATION.items()}
    outlet = {
        c: math.fsum([inlets["S1"][c], inlets["S2"][c], nu.get(c, 0.0) * xi]) for c in COMPONENTS
    }
    unit = _unit("R-100", ("S1", "S2"), ("S3",), CHLORINATION)
    verifier = _verifier(unit, {**inlets, "S3": outlet}, xi)
    (check,) = verifier.outlet_checks()
    assert check.result == "fail"
    assert math.isclose(check.value, 100.79830444444444, rel_tol=1e-12, abs_tol=0.0)
    assert all(abs(c.value) <= 1e-12 for c in verifier.material_checks())


#: W3-RV2 M1: R-100's Cl2 fed at half the registered 201.5966088888889 mol/s (as above).
HALF_CL2: Final = float("100.798304444444445")


def test_check_7_miss_on_a_converged_run_grades_failed() -> None:
    """W3-RV2 M1: R-100 (key C2H4, X = 1) at duty 0 W with Cl2 fed at half. Every row of the
    run holds at an outlet Cl2 of -100.79830444444444 mol/s, and the run stops
    CHECKPOINT_INCOMPATIBLE (S3's point is refused); no run ends CONVERGED there (the solver
    bounds amounts at 0, `BOUND_BLOCKED`, and in T mode the reactor start raises `DomainError`
    on the negative outlet), so its evidence is relabelled CONVERGED, the false success check
    (7) is there to catch. The row is `bounds_and_domain.R-100.outlet_amounts` with value
    max(0, -min) of S3's amounts, the run grades FAILED with `false_success_detected`, and
    graded without S3's point row (the only other failing row) it is still FAILED."""
    document = reactor_revision("R-100", duty=0.0)
    (fed,) = (s for s in document["specifications"] if s["id"] == "n_2_Cl2")
    fed["value"] = HALF_CL2
    run = route.run_v2_compiled(document, stack(), F6_COMPILED_V1)
    assert run.result.outcome == "CHECKPOINT_INCOMPATIBLE"
    stopped = run.certificate
    assert (stopped.verification_status, stopped.false_success_detected) == ("FAILED", False)
    certificate = certify(replace(run.evidence, outcome="CONVERGED")).certificate
    state = dict(zip(run.evidence.variable_ids, run.evidence.x, strict=True))
    outlet = [state[f"S3@mixed~n[{c}]"] for c in COMPONENTS]
    checks = {c.id: c for c in certificate.checks}
    row = checks["bounds_and_domain.R-100.outlet_amounts"]
    assert (row.category, row.result, row.value, row.tolerance) == (
        "bounds_and_domain",
        "fail",
        max(0.0, -min(outlet)),
        FLOW,
    )
    assert row.value is not None
    assert math.isclose(row.value, 100.79830444444444, rel_tol=1e-12, abs_tol=0.0)
    failing = {
        c.id for c in checks.values() if c.result == "fail" and c.category in FAILING_CATEGORIES
    }
    assert failing == {"stream_point.S3", row.id}
    assert (certificate.verification_status, certificate.false_success_detected) == ("FAILED", True)
    alone = [c for c in certificate.checks if c.id != "stream_point.S3"]
    status, _ = grade(alone, policy=CheckPolicy(), regularity_status=certificate.regularity.status)
    assert status == "FAILED"


# -- the route: a reacting run ------------------------------------------------------------------


def _reaction(stoichiometry: Mapping[str, list[int]]) -> dict[str, Any]:
    return {"id": "r", "stoichiometry": dict(stoichiometry), "scope": ["mixed"]}


def _material(document: Mapping[str, Any]) -> Any:
    parsed = parse(document)
    return route._material(parsed, stack(), route.energy_scales(F6_COMPILED_V1.as_document()))


def probe_document() -> dict[str, Any]:
    """Feed 6 -> the probe `R` (EDC -> VC + HCl, X = 0.6 on EDC, 26 atm) -> sink."""
    return _document(split={**{c: _fraction(1.0) for c in COMPONENTS}, "EDC": _fraction(0.6)})


def test_a_reacting_run_writes_checks_3_and_7() -> None:
    """Through `run_v2_compiled`: the probe's check (3) rows within K04's flow tolerance and its
    check (7) row exactly 0.0; no notice code in any check."""
    run = route.run_v2_compiled(probe_document(), stack(), F6_COMPILED_V1)
    assert run.result.outcome == "CONVERGED"
    checks = {c.id: c for c in run.certificate.checks}
    for c in COMPONENTS:
        check = checks[f"material_balance.R.{c}"]
        assert check.result == "pass" and abs(check.value) <= FLOW, check
    outlet = checks["bounds_and_domain.R.outlet_amounts"]
    assert (outlet.value, outlet.result) == (0.0, "pass")
    assert not any("reaction_heat_datum" in f"{c.id} {c.reason}" for c in checks.values())
